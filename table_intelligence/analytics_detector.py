import logging
from typing import Dict
from models import TableMetadata

logger = logging.getLogger(__name__)

class AnalyticsDetector:
    """Scores a table on its analytical value (0-100)."""
    
    def __init__(self, catalog):
        self.catalog = catalog
        
    def _evaluate(self, table: TableMetadata) -> float:
        score = 0.0
        
        # Date fields (historical data)
        date_cols = sum(1 for c in table.columns if c.is_date)
        if date_cols >= 2:
            score += 25
        elif date_cols == 1:
            score += 15
            
        # Metrics and measures (numeric columns not PK/FK)
        measures = sum(1 for c in table.columns if c.is_numeric and not c.is_primary_key and not c.is_foreign_key)
        if measures >= 5:
            score += 30
        elif measures >= 2:
            score += 15
            
        # Business KPIs in names
        kpi_keywords = ['revenue', 'sales', 'profit', 'margin', 'count', 'total', 'active', 'conversion', 'rate']
        for kpi in kpi_keywords:
            if any(kpi in c.name.lower() for c in table.columns):
                score += 5
                
        # FKs to other tables (aggregation capability)
        if len(table.foreign_keys) >= 2:
            score += 15
            
        return min(100.0, score)

    def detect(self) -> Dict[str, float]:
        """Returns analytics scores for all tables."""
        logger.info("Evaluating analytical value...")
        results = {}
        for full_name, table in self.catalog.tables.items():
            results[full_name] = self._evaluate(table)
        return results
