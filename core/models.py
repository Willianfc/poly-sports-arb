"""Common data models for normalized event and market data.

These models provide a standardized interface across all data sources
(Polymarket, Kalshi, Betfair, etc.) for consistent processing and comparison.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class NormalizedEvent:
    """Standardized event representation across all sources.
    
    Attributes:
        source: Data source identifier (e.g., 'polymarket', 'kalshi', 'betfair')
        event_id: Unique event identifier from the source
        event_ticker: Human-readable ticker/symbol
        title: Event title/description
        sport: Sport category (e.g., 'Soccer', 'NFL', 'NBA')
        league: League name (e.g., 'Premier League', 'NFL', 'NBA')
        home_team: Home team name
        away_team: Away team name
        start_time: Event start datetime
        status: Current status (e.g., 'live', 'upcoming', 'ended')
        raw_json: Original raw data from source
    """
    source: str
    event_id: str
    event_ticker: Optional[str] = None
    title: Optional[str] = None
    sport: Optional[str] = None
    league: Optional[str] = None
    home_team: Optional[str] = None
    away_team: Optional[str] = None
    start_time: Optional[datetime] = None
    status: Optional[str] = None
    raw_json: Optional[Dict[str, Any]] = field(default=None, repr=False)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "source": self.source,
            "event_id": self.event_id,
            "event_ticker": self.event_ticker,
            "title": self.title,
            "sport": self.sport,
            "league": self.league,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "status": self.status,
        }


@dataclass
class NormalizedMarket:
    """Standardized market representation across all sources.
    
    Attributes:
        source: Data source identifier
        market_id: Unique market identifier
        event_id: Parent event identifier
        market_ticker: Human-readable market ticker
        title: Market question/title
        outcome_type: Type of outcome (binary, multiple, etc.)
        yes_bid: Best bid price for YES outcome (0-1 for prediction markets)
        yes_ask: Best ask price for YES outcome
        no_bid: Best bid price for NO outcome
        no_ask: Best ask price for NO outcome
        last_price: Last traded price
        volume: Trading volume
        liquidity: Available liquidity
        close_time: Market close datetime
        raw_json: Original raw data
    """
    source: str
    market_id: str
    event_id: Optional[str] = None
    market_ticker: Optional[str] = None
    title: Optional[str] = None
    outcome_type: Optional[str] = None
    yes_bid: Optional[float] = None
    yes_ask: Optional[float] = None
    no_bid: Optional[float] = None
    no_ask: Optional[float] = None
    last_price: Optional[float] = None
    volume: Optional[float] = None
    liquidity: Optional[float] = None
    close_time: Optional[datetime] = None
    raw_json: Optional[Dict[str, Any]] = field(default=None, repr=False)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "source": self.source,
            "market_id": self.market_id,
            "event_id": self.event_id,
            "market_ticker": self.market_ticker,
            "title": self.title,
            "outcome_type": self.outcome_type,
            "yes_bid": self.yes_bid,
            "yes_ask": self.yes_ask,
            "no_bid": self.no_bid,
            "no_ask": self.no_ask,
            "last_price": self.last_price,
            "volume": self.volume,
            "liquidity": self.liquidity,
            "close_time": self.close_time.isoformat() if self.close_time else None,
        }
    
    def get_spread(self) -> Optional[float]:
        """Calculate bid-ask spread for YES outcome."""
        if self.yes_ask is not None and self.yes_bid is not None:
            return self.yes_ask - self.yes_bid
        return None
    
    def get_mid_price(self) -> Optional[float]:
        """Calculate mid price for YES outcome."""
        if self.yes_bid is not None and self.yes_ask is not None:
            return (self.yes_bid + self.yes_ask) / 2
        return self.last_price


@dataclass
class NormalizedOrderBook:
    """Standardized order book representation.
    
    Attributes:
        source: Data source identifier
        market_id: Market identifier
        bids: List of (price, size) tuples for bids
        asks: List of (price, size) tuples for asks
        updated_at: Last update timestamp
        raw_json: Original raw data
    """
    source: str
    market_id: str
    bids: List[tuple] = field(default_factory=list)
    asks: List[tuple] = field(default_factory=list)
    updated_at: Optional[datetime] = None
    raw_json: Optional[Dict[str, Any]] = field(default=None, repr=False)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "source": self.source,
            "market_id": self.market_id,
            "bids": self.bids,
            "asks": self.asks,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def get_best_bid(self) -> Optional[tuple]:
        """Get best (highest) bid price and size."""
        if self.bids:
            return max(self.bids, key=lambda x: x[0])
        return None
    
    def get_best_ask(self) -> Optional[tuple]:
        """Get best (lowest) ask price and size."""
        if self.asks:
            return min(self.asks, key=lambda x: x[0])
        return None
