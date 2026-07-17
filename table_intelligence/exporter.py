import os
import json
import csv
import logging
import networkx as nx
from typing import Dict
from models import TableScore, MetadataCatalog

logger = logging.getLogger(__name__)

class Exporter:
    """Exports generated data and scores to various formats in the output/ directory."""
    
    def __init__(self, catalog: MetadataCatalog, scores: Dict[str, TableScore], graph: nx.DiGraph):
        self.catalog = catalog
        self.scores = scores
        self.graph = graph
        self.output_dir = os.path.join(os.path.dirname(__file__), 'output')
        os.makedirs(self.output_dir, exist_ok=True)
        
    def export_csv(self):
        """Exports scores to table_scores.csv."""
        filepath = os.path.join(self.output_dir, 'table_scores.csv')
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                headers = [
                    "Schema", "Table", "Final Score", "Classification", "Load Strategy",
                    "Domain", "Is Fact", "Is Dim", "Row Count",
                    "Business Domain Score", "Relationship Score", "Fact/Dim Score",
                    "Analytical Value Score", "Time Series Score", "Update Freq Score",
                    "Growth Score", "Query Freq Score", "Freshness Score",
                    "Data Quality Score", "Penalty Score"
                ]
                writer.writerow(headers)
                
                # Sort by score descending
                sorted_scores = sorted(self.scores.values(), key=lambda x: x.final_score, reverse=True)
                
                for s in sorted_scores:
                    t = self.catalog.tables[s.full_name]
                    writer.writerow([
                        s.schema_name, s.table_name, f"{s.final_score:.2f}",
                        s.classification, s.load_strategy, s.business_domain,
                        s.is_fact, s.is_dimension, t.row_count,
                        f"{s.business_domain_score:.2f}", f"{s.relationship_score:.2f}",
                        f"{s.fact_dim_score:.2f}", f"{s.analytical_value_score:.2f}",
                        f"{s.time_series_score:.2f}", f"{s.update_frequency_score:.2f}",
                        f"{s.growth_score:.2f}", f"{s.query_frequency_score:.2f}",
                        f"{s.freshness_score:.2f}", f"{s.data_quality_score:.2f}",
                        f"{s.penalty_score:.2f}"
                    ])
            logger.info(f"Exported to {filepath}")
        except Exception as e:
            logger.error(f"Failed to export CSV: {str(e)}")

    def export_json(self):
        """Exports scores and metadata to JSON files."""
        scores_filepath = os.path.join(self.output_dir, 'table_scores.json')
        meta_filepath = os.path.join(self.output_dir, 'metadata_catalog.json')
        
        try:
            with open(scores_filepath, 'w') as f:
                scores_dict = {k: v.model_dump() for k, v in self.scores.items()}
                # Handle datetime serialization if any
                json.dump(scores_dict, f, indent=4, default=str)
            logger.info(f"Exported to {scores_filepath}")
            
            with open(meta_filepath, 'w') as f:
                meta_dict = {k: v.model_dump() for k, v in self.catalog.tables.items()}
                json.dump(meta_dict, f, indent=4, default=str)
            logger.info(f"Exported to {meta_filepath}")
        except Exception as e:
            logger.error(f"Failed to export JSON: {str(e)}")

    def export_graphml(self):
        """Exports the relationship graph to GraphML format."""
        filepath = os.path.join(self.output_dir, 'relationship_graph.graphml')
        try:
            nx.write_graphml(self.graph, filepath)
            logger.info(f"Exported to {filepath}")
        except Exception as e:
            logger.error(f"Failed to export GraphML: {str(e)}")
            
    def export_markdown(self):
        """Exports a summary report to Markdown."""
        filepath = os.path.join(self.output_dir, 'summary_report.md')
        try:
            with open(filepath, 'w') as f:
                f.write("# Enterprise Table Intelligence Engine - Summary Report\n\n")
                f.write(f"**Total Tables Analyzed:** {len(self.catalog.tables)}\n\n")
                
                class_counts = {}
                for s in self.scores.values():
                    class_counts[s.classification] = class_counts.get(s.classification, 0) + 1
                    
                f.write("## Classifications\n")
                for cls, count in class_counts.items():
                    f.write(f"- **{cls}:** {count}\n")
                    
                f.write("\n## Top Tables to Load\n")
                f.write("| Schema | Table | Score | Classification | Load Strategy |\n")
                f.write("|--------|-------|-------|----------------|---------------|\n")
                
                sorted_scores = sorted(self.scores.values(), key=lambda x: x.final_score, reverse=True)
                for s in sorted_scores[:20]: # Top 20
                    f.write(f"| {s.schema_name} | {s.table_name} | {s.final_score:.2f} | {s.classification} | {s.load_strategy} |\n")
                    
            logger.info(f"Exported to {filepath}")
        except Exception as e:
            logger.error(f"Failed to export Markdown: {str(e)}")

    def export_all(self):
        self.export_csv()
        self.export_json()
        self.export_graphml()
        self.export_markdown()
