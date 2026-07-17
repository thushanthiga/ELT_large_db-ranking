# Enterprise Table Intelligence Engine

This project intelligently inspects source databases (MySQL, PostgreSQL, SQL Server, Oracle) and scores each table to determine its suitability for analytics.

## Features
- **Metadata Extraction**: Discovers schemas, tables, views, columns, PKs, FKs, constraints, and indexes.
- **Relationship Graph**: Uses NetworkX to build a directed graph from Foreign Keys and calculate Centrality metrics.
- **Business Domain Detection**: Classifies tables into domains (Sales, Finance, etc.).
- **Fact/Dimension Detection**: Uses heuristics (row counts, keys, measures) to detect analytical structures.
- **Load Strategy Recommendation**: Recommends Incremental, Snapshot, Full Refresh, or Ignore based on scores.
- **Penalty Engine**: Filters out logs, temp tables, and system tables automatically.
- **Rich Console Output**: Provides a beautiful terminal summary.

## Setup

1. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```

2. Copy the `.env.example` file to `.env`:
   ```bash
   cp .env.example .env
   ```

3. Configure your database connection in `.env`.

4. Run the engine:
   ```bash
   python run.py
   ```

## Outputs

Generated artifacts are placed in the `output/` directory:
- `table_scores.csv`
- `table_scores.json`
- `metadata_catalog.json`
- `relationship_graph.graphml`
- `summary_report.md`
