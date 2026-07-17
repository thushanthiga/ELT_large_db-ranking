import logging
from typing import Dict
from models import TableMetadata

logger = logging.getLogger(__name__)

class UpdateFrequencyDetector:
    """Estimates how frequently a table is updated based on schema signals."""
    
    def __init__(self, catalog):
        self.catalog = catalog
        
    def _detect(self, table: TableMetadata) -> float:
        """Returns a score 0-100 indicating likelihood of high update frequency."""
        score = 0.0
        
        col_names = [c.name.lower() for c in table.columns]
        
        # Direct CDC/audit indicators
        if any(c in col_names for c in ['updated_at', 'modified_at', 'last_updated']):
            score += 40
            
        if any(c in col_names for c in ['created_at', 'inserted_at', 'timestamp']):
            score += 20
            
        # Identity / Sequences
        if any(c.is_identity or c.is_auto_increment for c in table.columns):
            score += 20
            
        # Change tracking specific (SQL Server RowVersion, timestamp type)
        type_names = [c.data_type.lower() for c in table.columns]
        if any('rowversion' in t or 'timestamp' in t for t in type_names):
            score += 20
            
        return min(100.0, score)

    def evaluate(self) -> Dict[str, float]:
        """Evaluates all tables."""
        logger.info("Evaluating update frequencies...")
        results = {}
        for full_name, table in self.catalog.tables.items():
            results[full_name] = self._detect(table)
        return results
