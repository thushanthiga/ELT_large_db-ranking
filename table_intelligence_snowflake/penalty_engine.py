import re
import logging
from typing import Dict, Tuple
from models import TableMetadata

logger = logging.getLogger(__name__)

class PenaltyEngine:
    """Detects tables that should be heavily penalized (logs, temps, backups)."""
    
    PENALTY_KEYWORDS = [
        'log', 'logs', 'audit', 'history', 'trace', 'debug', 'cache',
        'queue', 'notification', 'session', 'temp', 'tmp', 'backup',
        'migration', 'failed_jobs', 'activity_log', 'password_reset',
        'token', 'scheduler', 'jobs', 'telescope', 'sys', 'system'
    ]
    
    def __init__(self, catalog):
        self.catalog = catalog
        
    def _evaluate(self, table: TableMetadata) -> Tuple[float, str]:
        """Returns a penalty score and a reason string."""
        table_name_lower = table.table_name.lower()
        
        for kw in self.PENALTY_KEYWORDS:
            # Match word boundaries or underscores
            if re.search(r'(^|_)' + kw + r'(_|$)', table_name_lower):
                return -80.0, f"Matches penalty keyword: {kw}"
                
        # Also check schema for temp/sys
        schema_lower = table.schema_name.lower()
        if schema_lower in ['temp', 'tmp', 'sys', 'system']:
             return -80.0, f"In penalized schema: {table.schema_name}"
             
        return 0.0, ""

    def evaluate_all(self) -> Dict[str, Dict]:
        """Evaluates all tables."""
        logger.info("Applying penalty rules...")
        results = {}
        for full_name, table in self.catalog.tables.items():
            penalty, reason = self._evaluate(table)
            results[full_name] = {
                'penalty': penalty,
                'reason': reason
            }
        return results
