import logging
from sqlalchemy.engine import Engine
from sqlalchemy import text
from typing import Dict

from config import Config
from db_connector import DBConnector

logger = logging.getLogger(__name__)

class QueryStatistics:
    """Gathers query execution statistics if supported by the database dialect."""
    
    def __init__(self, engine: Engine = None, catalog=None):
        self.engine = engine or DBConnector().get_engine()
        self.catalog = catalog
        
    def _get_postgres_stats(self) -> Dict[str, float]:
        """Tries to query pg_stat_user_tables or pg_stat_statements."""
        stats = {}
        try:
            with self.engine.connect() as conn:
                # Fallback to pg_stat_user_tables for basic activity if pg_stat_statements is unavailable
                res = conn.execute(text("SELECT schemaname, relname, seq_scan + idx_scan as total_scans FROM pg_stat_user_tables"))
                for row in res:
                    stats[f"{row[0]}.{row[1]}"] = float(row[2] or 0)
        except Exception as e:
            logger.debug(f"Could not fetch Postgres stats: {str(e)}")
        return stats

    def _get_mysql_stats(self) -> Dict[str, float]:
        """Tries to query performance_schema or table_statistics."""
        # MySQL stats can be complex depending on performance_schema configuration
        stats = {}
        try:
            with self.engine.connect() as conn:
                res = conn.execute(text("SELECT OBJECT_SCHEMA, OBJECT_NAME, COUNT_STAR FROM performance_schema.table_io_waits_summary_by_table WHERE OBJECT_TYPE = 'TABLE'"))
                for row in res:
                    stats[f"{row[0]}.{row[1]}"] = float(row[2] or 0)
        except Exception as e:
            logger.debug(f"Could not fetch MySQL stats: {str(e)}")
        return stats
        
    def _normalize(self, raw_stats: Dict[str, float]) -> Dict[str, float]:
        if not raw_stats:
            return {}
        max_val = max(raw_stats.values())
        if max_val == 0:
            return {k: 0.0 for k in raw_stats}
        return {k: min(100.0, (v / max_val) * 100) for k, v in raw_stats.items()}

    def collect(self) -> Dict[str, float]:
        """Returns normalized query frequency scores for tables."""
        logger.info("Collecting query statistics...")
        raw_stats = {}
        
        db_type = Config.DB_TYPE.lower()
        if db_type == "postgresql":
            raw_stats = self._get_postgres_stats()
        elif db_type == "mysql":
            raw_stats = self._get_mysql_stats()
        else:
            logger.debug(f"Query statistics not fully implemented for {db_type}")
            
        # If we couldn't get stats (e.g. lack of permissions or unsupported DB),
        # we return a default score of 0 for all tables in the catalog.
        normalized = self._normalize(raw_stats)
        
        final_stats = {}
        if self.catalog:
            for full_name in self.catalog.tables.keys():
                final_stats[full_name] = normalized.get(full_name, 0.0)
                
        return final_stats
