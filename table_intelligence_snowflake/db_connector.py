import time
import logging
from typing import Optional
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from config import Config

logger = logging.getLogger(__name__)

class DBConnector:
    """Singleton database connector with retry logic."""
    _instance: Optional['DBConnector'] = None
    _engine: Optional[Engine] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DBConnector, cls).__new__(cls)
        return cls._instance

    def get_engine(self) -> Engine:
        """Returns the SQLAlchemy engine, creating it if it doesn't exist."""
        if self._engine is None:
            self._engine = self._create_engine_with_retry()
        return self._engine
        
    def _create_engine_with_retry(self, retries: int = 3, delay: int = 5) -> Engine:
        """Creates the SQLAlchemy engine with retry logic."""
        url = Config.get_database_url()
        attempt = 1
        
        while attempt <= retries:
            try:
                logger.info(f"Connecting to database (Attempt {attempt}/{retries})...")
                engine = create_engine(url, pool_pre_ping=True)
                # Test connection
                with engine.connect() as conn:
                    pass
                logger.info("Successfully connected to the database.")
                return engine
            except OperationalError as e:
                logger.error(f"Failed to connect: {str(e)}")
                if attempt == retries:
                    logger.critical("Max retries reached. Could not connect to the database.")
                    raise
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
                attempt += 1
                
        raise ConnectionError("Failed to create database engine.")
