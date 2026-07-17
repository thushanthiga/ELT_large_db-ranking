import logging
from typing import Dict, Any, Tuple
from models import TableMetadata

logger = logging.getLogger(__name__)

class FactDimensionDetector:
    """Detects if a table is a Fact or Dimension table."""
    
    def __init__(self, catalog):
        self.catalog = catalog
        
    def _is_fact(self, table: TableMetadata) -> Tuple[bool, float]:
        """Heuristics to detect a Fact table. Returns (is_fact, score)."""
        score = 0.0
        
        # High row count is a strong indicator, but mock tables might have 0 rows
        if table.row_count > 100_000:
            score += 30
        elif table.row_count > 10_000:
            score += 15
        elif table.row_count == 0:
            # For mock/empty databases, rely more heavily on other heuristics
            score += 5
            
        # Many foreign keys
        if len(table.foreign_keys) >= 3:
            score += 20
        elif len(table.foreign_keys) > 0:
            score += 5
            
        # Has date/time columns (transaction time)
        date_cols = [c for c in table.columns if c.is_date]
        if date_cols:
            score += 15
            
        # Has numeric measures
        measure_keywords = ['amount', 'quantity', 'price', 'cost', 'discount', 'tax', 'balance', 'total', 'revenue', 'salary', 'payment', 'fee']
        measure_cols = [c for c in table.columns if c.is_numeric and any(m in c.name.lower() for m in measure_keywords)]
        if measure_cols:
            score += sum([5 for _ in measure_cols]) # 5 points per measure
            
        # Fact naming convention
        if 'fact' in table.table_name.lower() or 'f_' in table.table_name.lower():
            score += 30
            
        score = min(100.0, score)
        return (score >= 60.0), score

    def _is_dimension(self, table: TableMetadata) -> Tuple[bool, float]:
        """Heuristics to detect a Dimension table. Returns (is_dim, score)."""
        score = 0.0
        
        # Reference tables usually have fewer rows
        if 0 < table.row_count < 100_000:
            score += 20
        elif table.row_count == 0:
            # Neutral for empty tables, prevent default dimension bias
            score += 5
            
        # Many text/varchar columns (attributes)
        text_cols = [c for c in table.columns if c.is_text]
        if len(text_cols) > 3:
            score += 20
            
        # Primary key presence
        if len(table.primary_keys) == 1:
            score += 15
            
        # Common dimension names
        dim_keywords = ['customer', 'product', 'supplier', 'country', 'region', 'calendar', 'warehouse', 'employee', 'store', 'department', 'currency', 'status', 'type']
        if any(d in table.table_name.lower() for d in dim_keywords):
            score += 30
            
        # Dim naming convention
        if 'dim' in table.table_name.lower() or 'd_' in table.table_name.lower():
            score += 30
            
        score = min(100.0, score)
        return (score >= 60.0), score

    def detect(self) -> Dict[str, Dict[str, Any]]:
        """Evaluates all tables."""
        logger.info("Detecting facts and dimensions...")
        results = {}
        for full_name, table in self.catalog.tables.items():
            is_fact, fact_score = self._is_fact(table)
            is_dim, dim_score = self._is_dimension(table)
            
            # Tie breaker
            if is_fact and is_dim:
                if fact_score > dim_score:
                    is_dim = False
                else:
                    is_fact = False
                    
            results[full_name] = {
                'is_fact': is_fact,
                'is_dim': is_dim,
                'score': max(fact_score, dim_score)
            }
        return results
