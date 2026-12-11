"""Dashboard module for unified multi-source sports data visualization.

Provides a read-only web dashboard showing live sports data from:
- Polymarket
- Kalshi
- Betfair
"""

__version__ = "0.1.0"

from .data_provider import DataProvider, load_all_sources, get_source_status
from .unified_server import create_app, run_server

__all__ = [
    "DataProvider",
    "load_all_sources",
    "get_source_status",
    "create_app",
    "run_server",
]
