from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime

class ColumnMetadata(BaseModel):
    name: str
    data_type: str
    is_nullable: bool
    is_primary_key: bool = False
    is_foreign_key: bool = False
    is_unique: bool = False
    is_indexed: bool = False
    is_identity: bool = False
    is_auto_increment: bool = False
    is_numeric: bool = False
    is_text: bool = False
    is_date: bool = False
    is_lob: bool = False
    comment: Optional[str] = None

class TableMetadata(BaseModel):
    schema_name: str
    table_name: str
    columns: List[ColumnMetadata] = Field(default_factory=list)
    row_count: int = 0
    estimated_size_bytes: int = 0
    avg_row_length: int = 0
    primary_keys: List[str] = Field(default_factory=list)
    foreign_keys: List[Dict[str, Any]] = Field(default_factory=list)
    unique_keys: List[str] = Field(default_factory=list)
    indexes: List[str] = Field(default_factory=list)
    created_date: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    storage_engine: Optional[str] = None
    comments: Optional[str] = None
    
    @property
    def full_name(self) -> str:
        return f"{self.schema_name}.{self.table_name}"

class MetadataCatalog(BaseModel):
    tables: Dict[str, TableMetadata] = Field(default_factory=dict)
    
    def add_table(self, table: TableMetadata):
        self.tables[table.full_name] = table
        
    def get_table(self, schema_name: str, table_name: str) -> Optional[TableMetadata]:
        return self.tables.get(f"{schema_name}.{table_name}")

class TableScore(BaseModel):
    schema_name: str
    table_name: str
    business_domain: str = "Unknown"
    is_fact: bool = False
    is_dimension: bool = False
    
    # Raw Sub-scores (0-100)
    business_domain_score: float = 0.0
    relationship_score: float = 0.0
    fact_dim_score: float = 0.0
    analytical_value_score: float = 0.0
    time_series_score: float = 0.0
    update_frequency_score: float = 0.0
    growth_score: float = 0.0
    query_frequency_score: float = 0.0
    freshness_score: float = 0.0
    data_quality_score: float = 0.0
    
    # Penalty
    penalty_score: float = 0.0
    penalty_reason: Optional[str] = None
    
    # Final Computed Score
    final_score: float = 0.0
    
    # Classifications
    classification: str = "Ignore"
    load_strategy: str = "Ignore"
    
    @property
    def full_name(self) -> str:
        return f"{self.schema_name}.{self.table_name}"
