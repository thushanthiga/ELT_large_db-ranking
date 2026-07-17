import logging
import networkx as nx
from typing import Dict, Any

from models import MetadataCatalog, TableScore

logger = logging.getLogger(__name__)

class RelationshipGraph:
    """Builds a graph from foreign keys and calculates centralities."""
    
    def __init__(self, catalog: MetadataCatalog):
        self.catalog = catalog
        self.graph = nx.DiGraph()
        
    def build_graph(self):
        """Constructs the NetworkX directed graph."""
        logger.info("Building relationship graph...")
        # Add nodes
        for full_name, table in self.catalog.tables.items():
            self.graph.add_node(full_name, row_count=table.row_count)
            
        # Add edges (Foreign Keys)
        for full_name, table in self.catalog.tables.items():
            for fk in table.foreign_keys:
                ref_table = fk.get('referred_table')
                ref_schema = fk.get('referred_schema') or table.schema_name
                if ref_table:
                    target_full_name = f"{ref_schema}.{ref_table}"
                    if self.graph.has_node(target_full_name):
                        # Edge from child to parent
                        self.graph.add_edge(full_name, target_full_name)
        
        logger.info(f"Graph built with {self.graph.number_of_nodes()} nodes and {self.graph.number_of_edges()} edges.")
        
    def _normalize(self, scores_dict: Dict[str, float]) -> Dict[str, float]:
        """Normalizes a dictionary of scores to 0-100."""
        if not scores_dict:
            return {}
        max_val = max(scores_dict.values())
        if max_val == 0:
            return {k: 0.0 for k in scores_dict}
        return {k: (v / max_val) * 100 for k, v in scores_dict.items()}

    def calculate_scores(self) -> Dict[str, float]:
        """Calculates centrality metrics and returns a blended score 0-100 for each node."""
        if self.graph.number_of_nodes() == 0:
            return {}
            
        logger.info("Calculating centrality metrics...")
        
        # Centralities
        try:
            degree = nx.degree_centrality(self.graph)
            betweenness = nx.betweenness_centrality(self.graph)
            closeness = nx.closeness_centrality(self.graph)
            # Eigenvector might fail to converge on some graphs
            try:
                eigenvector = nx.eigenvector_centrality(self.graph, max_iter=1000)
            except nx.PowerIterationFailedConvergence:
                eigenvector = {n: 0.0 for n in self.graph.nodes()}
                
            pagerank = nx.pagerank(self.graph)
            
            # Normalize all to 0-100
            norm_degree = self._normalize(degree)
            norm_betweenness = self._normalize(betweenness)
            norm_closeness = self._normalize(closeness)
            norm_eigen = self._normalize(eigenvector)
            norm_pagerank = self._normalize(pagerank)
            
            final_scores = {}
            for node in self.graph.nodes():
                # Blend the scores equally
                blended = (
                    norm_degree[node] * 0.2 +
                    norm_betweenness[node] * 0.2 +
                    norm_closeness[node] * 0.2 +
                    norm_eigen[node] * 0.2 +
                    norm_pagerank[node] * 0.2
                )
                final_scores[node] = blended
                
            return final_scores
        except Exception as e:
            logger.error(f"Failed to calculate graph scores: {str(e)}")
            return {n: 0.0 for n in self.graph.nodes()}
