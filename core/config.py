"""Common configuration management for all modules.

Loads configuration from environment variables and .env files.
Provides consistent config access across Polymarket, Kalshi, and Betfair modules.
"""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load .env file from project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


class Config:
    """Base configuration class.
    
    Loads settings from environment variables with sensible defaults.
    """
    
    # Data directories
    DATA_DIR: str = os.getenv("DATA_DIR", "data")
    OUTPUT_DIR: str = os.getenv("OUTPUT_DIR", "data")
    
    # Database
    DB_PATH: str = os.getenv("DB_PATH", "data/unified_data.db")
    
    # Gamma API (Polymarket)
    GAMMA_API_URL: str = os.getenv("GAMMA_API_URL", "https://gamma-api.polymarket.com")
    CLOB_HOST: str = os.getenv("CLOB_HOST", "https://clob.polymarket.com")
    ENRICH_WITH_CLOB: bool = os.getenv("ENRICH_WITH_CLOB", "false").lower() == "true"
    
    # The Odds API
    ODDS_API_KEY: Optional[str] = os.getenv("ODDS_API_KEY")
    ODDS_API_REGIONS: str = os.getenv("ODDS_API_REGIONS", "us")
    ODDS_API_MARKETS: str = os.getenv("ODDS_API_MARKETS", "h2h")
    ODDS_API_ODDS_FORMAT: str = os.getenv("ODDS_API_ODDS_FORMAT", "american")
    ODDS_API_MIN_CONFIDENCE: float = float(os.getenv("ODDS_API_MIN_CONFIDENCE", "0.8"))
    
    # Kalshi API
    KALSHI_API_URL: str = os.getenv("KALSHI_API_URL", "https://trading-api.kalshi.com")
    KALSHI_API_KEY: Optional[str] = os.getenv("KALSHI_API_KEY")
    
    # Betfair API
    BETFAIR_APP_KEY: Optional[str] = os.getenv("BETFAIR_APP_KEY")
    BETFAIR_SESSION_TOKEN: Optional[str] = os.getenv("BETFAIR_SESSION_TOKEN")
    BETFAIR_API_URL: str = os.getenv("BETFAIR_API_URL", "https://api.betfair.com")
    
    # Collection settings
    USE_STORED_EVENTS: bool = os.getenv("USE_STORED_EVENTS", "true").lower() == "true"
    EXCLUDE_ENDED_MARKETS: bool = os.getenv("EXCLUDE_ENDED_MARKETS", "true").lower() == "true"
    EXCLUDE_1H_MONEYLINE: bool = os.getenv("EXCLUDE_1H_MONEYLINE", "false").lower() == "true"
    
    # PnL monitoring
    PNL_POLL_INTERVAL: int = int(os.getenv("PNL_POLL_INTERVAL", "30"))
    PNL_OUTPUT_DIR: str = os.getenv("PNL_OUTPUT_DIR", "data")
    
    @classmethod
    def get_db_path(cls) -> Path:
        """Get database path as Path object."""
        return PROJECT_ROOT / cls.DB_PATH
    
    @classmethod
    def get_data_dir(cls) -> Path:
        """Get data directory as Path object."""
        path = PROJECT_ROOT / cls.DATA_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @classmethod
    def ensure_dirs(cls) -> None:
        """Ensure all required directories exist."""
        dirs = [
            cls.get_data_dir(),
            PROJECT_ROOT / "data" / "sportsbook_data" / "events",
            PROJECT_ROOT / "data" / "sportsbook_data" / "odds",
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)


# Global config instance
config = Config()
