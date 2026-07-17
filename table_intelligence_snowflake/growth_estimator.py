import logging
from typing import Dict
from models import TableMetadata

logger = logging.getLogger(__name__)

class GrowthEstimator:
    """Estimates the growth score of tables based on row count and physical size indicators."""
    
    def __init__(self, catalog):
        self.catalog = catalog
        
    def _estimate(self, table: TableMetadata) -> float:
        """Returns a growth score 0-100."""
        score = 0.0
        
        # Absolute row count heuristic
        if table.row_count > 10_000_000:
            score += 50
        elif table.row_count > 1_000_000:
            score += 30
        elif table.row_count > 100_000:
            score += 15
            
        # Average row length proxy (number of columns + LOBs)
        # Wide tables with LOBs grow faster in storage
        if len(table.columns) > 50:
            score += 20
        elif len(table.columns) > 20:
            score += 10
            
        lob_cols = sum(1 for c in table.columns if c.is_lob)
        if lob_cols > 0:
            score += min(30, lob_cols * 10)
            
        return min(100.0, score)

    def estimate(self) -> Dict[str, float]:
        """Evaluates all tables."""
        logger.info("Estimating table growth...")
        results = {}
        for full_name, table in self.catalog.tables.items():
            results[full_name] = self._estimate(table)
        return results
