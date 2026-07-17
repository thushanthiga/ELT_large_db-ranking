import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Database connection parameters
    DB_TYPE = os.getenv("DB_TYPE", "snowflake") # mysql, postgresql, mssql, oracle, snowflake
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASS = os.getenv("DB_PASS", "postgres")
    DB_NAME = os.getenv("DB_NAME", "my_database")
    
    # Snowflake specific parameters
    SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "public")
    SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH")
    SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE", "ACCOUNTADMIN")

    @classmethod
    def get_database_url(cls) -> str:
        """Constructs the SQLAlchemy database URL based on the provided configuration."""
        import urllib.parse
        encoded_pass = urllib.parse.quote_plus(cls.DB_PASS)
        
        if cls.DB_TYPE.lower() == "postgresql":
            return f"postgresql+psycopg2://{cls.DB_USER}:{encoded_pass}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"
        elif cls.DB_TYPE.lower() == "mysql":
            return f"mysql+pymysql://{cls.DB_USER}:{encoded_pass}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"
        elif cls.DB_TYPE.lower() == "mssql":
            return f"mssql+pyodbc://{cls.DB_USER}:{encoded_pass}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}?driver=ODBC+Driver+17+for+SQL+Server"
        elif cls.DB_TYPE.lower() == "oracle":
            return f"oracle+oracledb://{cls.DB_USER}:{encoded_pass}@{cls.DB_HOST}:{cls.DB_PORT}/?service_name={cls.DB_NAME}"
        elif cls.DB_TYPE.lower() == "snowflake":
            return f"snowflake://{cls.DB_USER}:{encoded_pass}@{cls.DB_HOST}/{cls.DB_NAME}/{cls.SNOWFLAKE_SCHEMA}?warehouse={cls.SNOWFLAKE_WAREHOUSE}&role={cls.SNOWFLAKE_ROLE}"
        else:
            raise ValueError(f"Unsupported database type: {cls.DB_TYPE}")
