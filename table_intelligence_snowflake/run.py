import logging
import sys
from rich.console import Console
from rich.table import Table
from rich.logging import RichHandler

from db_connector import DBConnector
from schema_discovery import SchemaDiscovery
from metadata_collector import MetadataCollector
from relationship_graph import RelationshipGraph
from business_classifier import BusinessClassifier
from fact_dimension import FactDimensionDetector
from analytics_detector import AnalyticsDetector
from update_frequency import UpdateFrequencyDetector
from growth_estimator import GrowthEstimator
from query_statistics import QueryStatistics
from penalty_engine import PenaltyEngine
from score_engine import ScoreEngine
from load_strategy import LoadStrategy
from exporter import Exporter

# Setup Rich Logging
FORMAT = "%(message)s"
logging.basicConfig(
    level="INFO", format=FORMAT, datefmt="[%X]", handlers=[RichHandler(rich_tracebacks=True)]
)
logger = logging.getLogger("rich")
console = Console()

def run():
    console.print("[bold cyan]Starting Enterprise Table Intelligence Engine...[/bold cyan]")
    
    try:
        # Step 1: Connect
        console.print("[bold yellow]Step 1: Connecting to Database[/bold yellow]")
        db = DBConnector()
        engine = db.get_engine()
        
        # Step 2: Discover
        console.print("[bold yellow]Step 2: Discovering Schemas and Tables[/bold yellow]")
        discovery = SchemaDiscovery(engine)
        schemas_tables = discovery.discover_all()
        
        # Step 3: Collect Metadata
        console.print("[bold yellow]Step 3: Collecting Metadata Catalog[/bold yellow]")
        collector = MetadataCollector(engine)
        catalog = collector.collect_all(schemas_tables)
        
        if not catalog.tables:
            logger.error("No tables found. Exiting.")
            sys.exit(1)
            
        # Step 4: Relationship Graph
        console.print("[bold yellow]Step 4: Building Relationship Graph[/bold yellow]")
        graph_builder = RelationshipGraph(catalog)
        graph_builder.build_graph()
        rel_scores = graph_builder.calculate_scores()
        
        # Step 5: Business Domain Detection
        console.print("[bold yellow]Step 5: Detecting Business Domains[/bold yellow]")
        biz_classifier = BusinessClassifier(catalog)
        biz_scores = biz_classifier.classify()
        
        # Step 6 & 7: Fact and Dimension Detection
        console.print("[bold yellow]Step 6 & 7: Detecting Facts and Dimensions[/bold yellow]")
        fd_detector = FactDimensionDetector(catalog)
        fd_scores = fd_detector.detect()
        
        # Step 8: Analytical Value
        console.print("[bold yellow]Step 8: Detecting Analytical Value[/bold yellow]")
        analytics = AnalyticsDetector(catalog)
        analytics_scores = analytics.detect()
        
        # Step 9: Incremental Detection
        console.print("[bold yellow]Step 9: Detecting Update Frequencies[/bold yellow]")
        update_freq = UpdateFrequencyDetector(catalog)
        update_freq_scores = update_freq.evaluate()
        
        # Step 10: Growth Estimation
        console.print("[bold yellow]Step 10: Estimating Growth[/bold yellow]")
        growth = GrowthEstimator(catalog)
        growth_scores = growth.estimate()
        
        # Step 11: Query Statistics
        console.print("[bold yellow]Step 11: Gathering Query Statistics[/bold yellow]")
        q_stats = QueryStatistics(engine, catalog)
        query_scores = q_stats.collect()
        
        # Step 12: Penalty Engine
        console.print("[bold yellow]Step 12: Applying Penalties[/bold yellow]")
        penalty_engine = PenaltyEngine(catalog)
        penalty_scores = penalty_engine.evaluate_all()
        
        # Step 13, 14, 15, 16, 17: Scoring and Classification
        console.print("[bold yellow]Step 13-17: Calculating Final Scores and Classifying[/bold yellow]")
        scorer = ScoreEngine(catalog)
        scorer.apply_business_domain(biz_scores)
        scorer.apply_relationship(rel_scores)
        scorer.apply_fact_dimension(fd_scores)
        scorer.apply_analytics(analytics_scores)
        scorer.apply_update_frequency(update_freq_scores)
        scorer.apply_growth(growth_scores)
        scorer.apply_query_stats(query_scores)
        scorer.apply_penalty(penalty_scores)
        scorer.calculate_final_scores()
        
        # Step 18: Load Strategy
        console.print("[bold yellow]Step 18: Recommending Load Strategies[/bold yellow]")
        strategy = LoadStrategy(scorer)
        strategy.determine()
        
        # Step 19: Export
        console.print("[bold yellow]Step 19: Exporting Artifacts[/bold yellow]")
        exporter = Exporter(catalog, scorer.scores, graph_builder.graph)
        exporter.export_all()
        
        # Step 20: Console Output
        console.print("[bold yellow]Step 20: Results[/bold yellow]")
        
        table = Table(title="Detailed Table Intelligence Results", show_header=True, header_style="bold magenta", expand=True)
        table.add_column("Table", style="cyan")
        table.add_column("Final", justify="right", style="bold green")
        table.add_column("Rows", justify="right")
        table.add_column("PK", justify="right")
        table.add_column("FK", justify="right")
        table.add_column("Biz Scr", justify="right")
        table.add_column("Rel Scr", justify="right")
        table.add_column("F/D Scr", justify="right")
        table.add_column("Ana Scr", justify="right")
        table.add_column("Upd Scr", justify="right")
        table.add_column("Grw Scr", justify="right")
        table.add_column("Penalty", justify="right", style="red")
        table.add_column("Class", style="dim")
        
        sorted_scores = sorted(scorer.scores.values(), key=lambda x: x.final_score, reverse=True)
        
        for s in sorted_scores:
            t_meta = catalog.tables.get(s.full_name)
            
            table.add_row(
                s.full_name,
                f"{s.final_score:.1f}",
                str(t_meta.row_count) if t_meta else "0",
                str(len(t_meta.primary_keys)) if t_meta else "0",
                str(len(t_meta.foreign_keys)) if t_meta else "0",
                f"{s.business_domain_score:.1f}",
                f"{s.relationship_score:.1f}",
                f"{s.fact_dim_score:.1f}",
                f"{s.analytical_value_score:.1f}",
                f"{s.update_frequency_score:.1f}",
                f"{s.growth_score:.1f}",
                f"{s.penalty_score:.1f}",
                s.classification
            )
            
        console.print(table)
        console.print("[bold green]Enterprise Table Intelligence Engine completed successfully![/bold green]")
        
    except Exception as e:
        logger.exception("An error occurred during execution.")
        sys.exit(1)

if __name__ == "__main__":
    run()
