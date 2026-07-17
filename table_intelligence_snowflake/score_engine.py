import logging
from typing import Dict
from models import TableScore, MetadataCatalog

logger = logging.getLogger(__name__)

class ScoreEngine:
    """Aggregates all scores and computes the final priority score."""
    
    WEIGHTS = {
        'business_domain': 0.20,
        'relationship': 0.20,
        'fact_dimension': 0.15,
        'analytical_value': 0.10,
        'time_series': 0.10,      # Inferred from update_freq / analytics
        'update_frequency': 0.10,
        'growth': 0.05,
        'query_frequency': 0.05,
        'freshness': 0.05,        # Simplified, merged into update_freq for now if missing
        'data_quality': 0.05      # Simplified for this pass
    }
    
    def __init__(self, catalog: MetadataCatalog):
        self.catalog = catalog
        self.scores: Dict[str, TableScore] = {}
        for full_name, table in catalog.tables.items():
            self.scores[full_name] = TableScore(schema_name=table.schema_name, table_name=table.table_name)
            
    def apply_business_domain(self, results: Dict[str, Dict]):
        for name, res in results.items():
            if name in self.scores:
                self.scores[name].business_domain = res['domain']
                self.scores[name].business_domain_score = res['score']
                
    def apply_relationship(self, results: Dict[str, float]):
        for name, score in results.items():
            if name in self.scores:
                self.scores[name].relationship_score = score
                
    def apply_fact_dimension(self, results: Dict[str, Dict]):
        for name, res in results.items():
            if name in self.scores:
                self.scores[name].is_fact = res['is_fact']
                self.scores[name].is_dimension = res['is_dim']
                self.scores[name].fact_dim_score = res['score']
                
    def apply_analytics(self, results: Dict[str, float]):
        for name, score in results.items():
            if name in self.scores:
                self.scores[name].analytical_value_score = score
                # Time series potential is closely tied to analytics and dates
                self.scores[name].time_series_score = score
                
    def apply_update_frequency(self, results: Dict[str, float]):
        for name, score in results.items():
            if name in self.scores:
                self.scores[name].update_frequency_score = score
                # Assume freshness relates to update freq for now
                self.scores[name].freshness_score = score
                
    def apply_growth(self, results: Dict[str, float]):
        for name, score in results.items():
            if name in self.scores:
                self.scores[name].growth_score = score
                
    def apply_query_stats(self, results: Dict[str, float]):
        for name, score in results.items():
            if name in self.scores:
                self.scores[name].query_frequency_score = score
                
    def apply_penalty(self, results: Dict[str, Dict]):
        for name, res in results.items():
            if name in self.scores:
                self.scores[name].penalty_score = res['penalty']
                self.scores[name].penalty_reason = res['reason']

    def calculate_final_scores(self):
        """Calculates final normalized scores and classifies."""
        logger.info("Calculating final priority scores and classifications...")
        for score_obj in self.scores.values():
            base_score = (
                (score_obj.business_domain_score * self.WEIGHTS['business_domain']) +
                (score_obj.relationship_score * self.WEIGHTS['relationship']) +
                (score_obj.fact_dim_score * self.WEIGHTS['fact_dimension']) +
                (score_obj.analytical_value_score * self.WEIGHTS['analytical_value']) +
                (score_obj.time_series_score * self.WEIGHTS['time_series']) +
                (score_obj.update_frequency_score * self.WEIGHTS['update_frequency']) +
                (score_obj.growth_score * self.WEIGHTS['growth']) +
                (score_obj.query_frequency_score * self.WEIGHTS['query_frequency']) +
                (score_obj.freshness_score * self.WEIGHTS['freshness']) +
                (score_obj.data_quality_score * self.WEIGHTS['data_quality'])
            )
            
            # Apply penalty
            final = base_score + score_obj.penalty_score
            
            # Normalize 0-100
            score_obj.final_score = max(0.0, min(100.0, final))
            
            # Classification
            name_lower = score_obj.table_name.lower()
            
            # Prefix business domain to classification if known
            domain_prefix = f"{score_obj.business_domain} " if score_obj.business_domain and score_obj.business_domain != "Unknown" else ""
            
            # Name-based overrides
            if 'fact' in name_lower or name_lower.startswith('f_'):
                score_obj.classification = f"{domain_prefix}Fact"
            elif 'dim' in name_lower or name_lower.startswith('d_'):
                score_obj.classification = f"{domain_prefix}Dimension"
            elif 'log' in name_lower or 'audit' in name_lower or 'hist' in name_lower:
                score_obj.classification = f"{domain_prefix}Log/Audit"
            elif 'ref' in name_lower or 'lookup' in name_lower:
                score_obj.classification = f"{domain_prefix}Reference"
            elif 'stg' in name_lower or 'temp' in name_lower:
                score_obj.classification = f"{domain_prefix}Staging"
            else:
                if score_obj.final_score >= 90:
                    score_obj.classification = f"{domain_prefix}Critical Fact"
                elif score_obj.final_score >= 80:
                    score_obj.classification = f"{domain_prefix}Dimension" if score_obj.is_dimension else f"{domain_prefix}Business Table"
                elif score_obj.final_score >= 70:
                    score_obj.classification = f"{domain_prefix}Business Table"
                elif score_obj.final_score >= 60:
                    score_obj.classification = f"{domain_prefix}Supporting Table"
                elif score_obj.final_score >= 40:
                    score_obj.classification = f"{domain_prefix}Optional"
                else:
                    score_obj.classification = "Ignore"
                    
        # Refine classifications based on FK/PK relationships
        self._refine_classifications_by_relationships()

    def _refine_classifications_by_relationships(self):
        """Ensures tables are not ignored if they are linked to non-ignored tables via FK/PK."""
        # Build adjacency list for all relationships (undirected)
        adj_list = {name: set() for name in self.scores}
        for full_name, table in self.catalog.tables.items():
            for fk in table.foreign_keys:
                ref_schema = fk.get('referred_schema') or table.schema_name
                ref_table = fk.get('referred_table')
                if ref_table:
                    target_full_name = f"{ref_schema}.{ref_table}"
                    if target_full_name in adj_list:
                        adj_list[full_name].add(target_full_name)
                        adj_list[target_full_name].add(full_name)
                        
        changed = True
        while changed:
            changed = False
            for full_name, score_obj in self.scores.items():
                if score_obj.classification == "Ignore":
                    # Check if any neighbor is NOT "Ignore"
                    for neighbor in adj_list.get(full_name, []):
                        if self.scores[neighbor].classification != "Ignore":
                            # Upgrade this table
                            domain_prefix = f"{score_obj.business_domain} " if score_obj.business_domain and score_obj.business_domain != "Unknown" else ""
                            score_obj.classification = f"{domain_prefix}Supporting Table"
                            logger.info(f"Upgraded {full_name} from Ignore to Supporting Table due to relationship with {neighbor}")
                            changed = True
                            break
