import logging
from typing import List, Dict
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from db_connector import DBConnector

logger = logging.getLogger(__name__)

class SchemaDiscovery:
    """Discovers schemas, tables, and views in the database."""
    
    def __init__(self, engine: Engine = None):
        self.engine = engine or DBConnector().get_engine()
        self.inspector = inspect(self.engine)
        
    def get_schemas(self) -> List[str]:
        """Returns a list of schema names."""
        from config import Config
        try:
            db_type = Config.DB_TYPE.lower()
            if db_type == 'mysql':
                # For MySQL, schema and database are synonymous. Just return the selected DB.
                return [Config.DB_NAME]
                
            schemas = self.inspector.get_schema_names()
            # Filter out some common system schemas depending on DB type
            ignore_schemas = {'information_schema', 'pg_catalog', 'pg_toast', 'sys', 'guest'}
            return [s for s in schemas if s.lower() not in ignore_schemas]
        except Exception as e:
            logger.error(f"Failed to get schemas: {str(e)}")
            # Fallback to default schema if get_schema_names fails
            return [self.inspector.default_schema_name]
            
    def get_tables(self, schema: str) -> List[str]:
        """Returns a list of table names in a schema."""
        try:
            return self.inspector.get_table_names(schema=schema)
        except Exception as e:
            logger.error(f"Failed to get tables for schema {schema}: {str(e)}")
            return []
            
    def get_views(self, schema: str) -> List[str]:
        """Returns a list of view names in a schema."""
        try:
            return self.inspector.get_view_names(schema=schema)
        except Exception as e:
            logger.error(f"Failed to get views for schema {schema}: {str(e)}")
            return []
            
    def discover_all(self) -> Dict[str, List[str]]:
        """Returns a dictionary of schema -> [table1, table2...]."""
        logger.info("Starting schema and table discovery...")
        result = {}
        schemas = self.get_schemas()
        
        for schema in schemas:
            tables = self.get_tables(schema)
            if tables:
                result[schema] = tables
                logger.info(f"Discovered {len(tables)} tables in schema '{schema}'.")
                
        return result
