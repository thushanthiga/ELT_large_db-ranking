import logging
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from typing import Dict, Any, List

from db_connector import DBConnector
from models import TableMetadata, ColumnMetadata, MetadataCatalog

logger = logging.getLogger(__name__)

class MetadataCollector:
    """Collects deep metadata for tables and columns."""
    
    def __init__(self, engine: Engine = None):
        self.engine = engine or DBConnector().get_engine()
        self.inspector = inspect(self.engine)
        self.catalog = MetadataCatalog()
        
    def _is_numeric(self, type_str: str) -> bool:
        return any(t in type_str for t in ['int', 'float', 'double', 'numeric', 'decimal', 'real'])
        
    def _is_text(self, type_str: str) -> bool:
        return any(t in type_str for t in ['char', 'text', 'string'])
        
    def _is_date(self, type_str: str) -> bool:
        return any(t in type_str for t in ['date', 'time'])
        
    def _is_lob(self, type_str: str) -> bool:
        return any(t in type_str for t in ['lob', 'bytea', 'binary', 'image'])

    def collect_table_metadata(self, schema: str, table: str) -> TableMetadata:
        """Collects all metadata for a single table."""
        logger.debug(f"Collecting metadata for {schema}.{table}")
        
        # Primary Keys
        pk_constraint = self.inspector.get_pk_constraint(table, schema=schema)
        pks = pk_constraint.get('constrained_columns', []) if pk_constraint else []
        
        # Foreign Keys
        fks = self.inspector.get_foreign_keys(table, schema=schema)
        
        # Unique Keys
        unique_constraints = self.inspector.get_unique_constraints(table, schema=schema)
        uks = []
        for uc in unique_constraints:
            uks.extend(uc.get('column_names', []))
            
        # Indexes
        indexes = self.inspector.get_indexes(table, schema=schema)
        idx_cols = []
        for idx in indexes:
            idx_cols.extend(idx.get('column_names', []))
            
        # Columns
        columns = self.inspector.get_columns(table, schema=schema)
        col_models = []
        for col in columns:
            col_name = col['name']
            type_str = str(col['type']).lower()
            
            is_fk = any(col_name in fk.get('constrained_columns', []) for fk in fks)
            
            col_model = ColumnMetadata(
                name=col_name,
                data_type=type_str,
                is_nullable=col.get('nullable', True),
                is_primary_key=(col_name in pks),
                is_foreign_key=is_fk,
                is_unique=(col_name in uks),
                is_indexed=(col_name in idx_cols),
                is_identity=col.get('autoincrement', False) == 'auto',
                is_auto_increment=col.get('autoincrement', False) is True or col.get('autoincrement', False) == 'auto',
                is_numeric=self._is_numeric(type_str),
                is_text=self._is_text(type_str),
                is_date=self._is_date(type_str),
                is_lob=self._is_lob(type_str),
                comment=col.get('comment')
            )
            col_models.append(col_model)

        # Basic table metadata (approximate counts for performance)
        row_count = 0
        try:
            # We use a fast count approximation if possible, fallback to exact count
            # This is a generic exact count which can be slow, but works everywhere.
            # In production, specific dialect implementations (e.g. pg_class) are preferred.
            with self.engine.connect() as conn:
                res = conn.execute(text(f"SELECT COUNT(*) FROM {schema}.{table}")).scalar()
                row_count = res if res else 0
        except Exception as e:
            logger.warning(f"Could not get row count for {schema}.{table}: {str(e)}")

        # Table comment
        table_comment = self.inspector.get_table_comment(table, schema=schema)
        t_comment = table_comment.get('text') if table_comment else None

        table_meta = TableMetadata(
            schema_name=schema,
            table_name=table,
            columns=col_models,
            row_count=row_count,
            primary_keys=pks,
            foreign_keys=fks,
            unique_keys=uks,
            indexes=[idx.get('name') for idx in indexes],
            comments=t_comment
        )
        return table_meta

    def collect_all(self, schemas_tables: Dict[str, List[str]]) -> MetadataCatalog:
        """Iterates through schemas and tables to populate the catalog."""
        logger.info("Starting metadata collection...")
        for schema, tables in schemas_tables.items():
            for table in tables:
                try:
                    meta = self.collect_table_metadata(schema, table)
                    self.catalog.add_table(meta)
                except Exception as e:
                    logger.error(f"Error collecting metadata for {schema}.{table}: {str(e)}")
        
        logger.info(f"Finished collecting metadata for {len(self.catalog.tables)} tables.")
        return self.catalog
