# ELT Large DB Ranking

This repository contains two table intelligence implementations for analyzing database schemas and ranking tables for analytics and ELT workflows:

- table_intelligence
- table_intelligence_snowflake

## Project purpose

These projects inspect source databases, infer table relationships, score tables for analytics readiness, and generate reports and metadata catalogs that can be used for downstream ELT planning.

## Structure

- table_intelligence/: generic implementation
- table_intelligence_snowflake/: Snowflake-specific implementation

## Getting started

1. Choose one of the implementations.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy the example environment file and configure your database settings.
4. Run the project:
   ```bash
   python run.py
   ```

## Notes

- Local environment files are ignored.
- Generated output artifacts are not tracked by default unless you want to commit them.
