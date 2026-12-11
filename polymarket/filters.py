"""Polymarket event and market filters.

Provides functions to filter and classify Polymarket data.
"""

import json
from typing import Any, Dict, List


SPORT_LABEL_KEYWORDS = {
    "NFL": ["americanfootball", "american football", "nfl", "super bowl"],
    "NCAAF": ["ncaaf", "cfb", "college football"],
    "NBA": ["nba", "basketball_nba"],
    "NCAAB": ["ncaab", "cbb", "college basketball", "basketball_ncaab"],
    "MLB": ["mlb", "baseball"],
    "NHL": ["nhl", "hockey"],
    "MMA": ["mma", "ufc", "fight"],
    "Cricket": ["cricket"],
    "Soccer": [
        "soccer", "football match", "premier league", "epl", "mls",
        "uefa", "fifa", "world cup", "champions league", "europa league",
        "conference league", "la liga", "laliga", "bundesliga",
        "serie a", "serie-a", "ligue 1", "ligue-1", "copa",
        "libertadores", "sudamericana", "campeonato", "brasileirao",
        "brazil-serie-a", "argentina primera", "primera division",
        "primera-divisin",
    ],
}


def parse_json_value(value: Any) -> Any:
    """Parse JSON strings returned by Gamma while preserving non-JSON values."""
    if not isinstance(value, str):
        return value
    
    value = value.strip()
    if not value:
        return value
    
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def lower_join(values: Any) -> str:
    """Join nested values into one lower-case search string."""
    parts: List[str] = []
    
    def _collect(v: Any) -> None:
        if v is None:
            return
        if isinstance(v, (list, tuple, set)):
            for item in v:
                _collect(item)
        elif isinstance(v, dict):
            for item in v.values():
                _collect(item)
        else:
            parts.append(str(v))
    
    _collect(values)
    return " ".join(parts).lower()


def extract_series(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract series data from event."""
    series = event.get("series") or []
    return series if isinstance(series, list) else []


def extract_tags(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract tags from event."""
    tags = event.get("tags") or event.get("tag") or []
    return tags if isinstance(tags, list) else []


def event_search_text(event: Dict[str, Any]) -> str:
    """Build searchable text from event fields."""
    return lower_join([
        event.get("ticker"),
        event.get("slug"),
        event.get("title"),
        event.get("description"),
        event.get("category"),
        event.get("homeTeamName"),
        event.get("awayTeamName"),
        extract_series(event),
        extract_tags(event),
    ])


def is_live_sports_event(event: Dict[str, Any]) -> bool:
    """Check if event is a live sports event.
    
    Args:
        event: Event dictionary
        
    Returns:
        True if live sports event
    """
    if not event.get("live", False):
        return False
    if event.get("ended", False):
        return False
    if event.get("active") is False:
        return False
    if event.get("closed", False):
        return False
    return True


def detect_sport_label(event: Dict[str, Any]) -> str:
    """Detect sport label from event data.
    
    Args:
        event: Event dictionary
        
    Returns:
        Sport label (e.g., 'Soccer', 'NFL', 'NBA')
    """
    text = event_search_text(event)
    
    for label, keywords in SPORT_LABEL_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return label
    
    # Fallback to series ticker/title
    for item in extract_series(event):
        if not isinstance(item, dict):
            continue
        ticker = item.get("ticker")
        title = item.get("title")
        if ticker:
            return str(ticker).upper()
        if title:
            return str(title)
    
    return "Sports"


def normalize_market(market: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize market data from Gamma API.
    
    Args:
        market: Raw market dictionary
        
    Returns:
        Normalized market dictionary
    """
    outcomes = parse_json_value(market.get("outcomes", []))
    prices = parse_json_value(market.get("outcomePrices", []))
    token_ids = parse_json_value(market.get("clobTokenIds", []))
    
    return {
        "id": market.get("id"),
        "question": market.get("question", ""),
        "groupItemTitle": market.get("groupItemTitle", ""),
        "outcomes": outcomes if isinstance(outcomes, list) else [],
        "outcomePrices": prices if isinstance(prices, list) else [],
        "bestBid": market.get("bestBid"),
        "bestAsk": market.get("bestAsk"),
        "lastTradePrice": market.get("lastTradePrice"),
        "spread": market.get("spread"),
        "volumeNum": market.get("volumeNum") or 0,
        "liquidityNum": market.get("liquidityNum") or 0,
        "acceptingOrders": bool(market.get("acceptingOrders", False)),
        "active": bool(market.get("active", False)),
        "closed": bool(market.get("closed", False)),
        "clobTokenIds": token_ids if isinstance(token_ids, list) else [],
    }


def filter_tradable_markets(
    markets: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Filter markets that are active and accepting orders.
    
    Args:
        markets: List of normalized markets
        
    Returns:
        Filtered list of tradable markets
    """
    return [
        market for market in markets
        if market.get("active") 
        and not market.get("closed") 
        and market.get("acceptingOrders")
    ]
