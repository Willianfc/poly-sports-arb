"""Betfair module for fetching live sports data.

This module provides a clean interface to Betfair's API
for collecting live sports events and market data.

Uses existing BetfairConnection from betfair_bot package.
"""

__version__ = "0.1.0"

from .client import BetfairClient
from .collector import BetfairCollector
from .repository import BetfairRepository

__all__ = ["BetfairClient", "BetfairCollector", "BetfairRepository"]
