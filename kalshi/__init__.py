"""Kalshi module for fetching live sports data.

This module provides a clean interface to Kalshi's API
for collecting live sports events and market data.
"""

__version__ = "0.1.0"

from .client import KalshiClient
from .collector import KalshiCollector
from .repository import KalshiRepository
from .filters import (
    is_sports_market,
    infer_sport,
    normalize_market,
    extract_prices_from_orderbook,
)

__all__ = [
    "KalshiClient",
    "KalshiCollector",
    "KalshiRepository",
    "is_sports_market",
    "infer_sport",
    "normalize_market",
    "extract_prices_from_orderbook",
]
