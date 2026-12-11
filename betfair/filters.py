"""Betfair event and market filters.

Provides functions to filter and classify Betfair data.

Note: Placeholder implementation. To be developed alongside client.
"""

from typing import Any, Dict, List, Optional


# Betfair event type IDs
EVENT_TYPE_IDS = {
    "SOCCER": "1",
    "TENNIS": "2",
    "GOLF": "3",
    "CRICKET": "4",
    "RUGBY": "5",
    "BOXING": "6",
    "HORSE_RACING": "7",
    "MOTOR_SPORT": "8",
    "BASKETBALL": "7522",
    "AMERICAN_FOOTBALL": "6423",
    "BASEBALL": "7511",
    "ICE_HOCKEY": "7524",
}

MARKET_TYPES = {
    "MATCH_ODDS": "MATCH_ODDS",
    "OVER_UNDER": "OVER_UNDER",
    "CORRECT_SCORE": "CORRECT_SCORE",
    "HALF_TIME": "HALF_TIME",
    "ASIAN_HANDICAP": "ASIAN_HANDICAP",
}


def get_event_type_id(sport: str) -> Optional[str]:
    """Get Betfair event type ID for a sport.
    
    Args:
        sport: Sport name
        
    Returns:
        Event type ID or None
    """
    sport_upper = sport.upper().replace(" ", "_")
    return EVENT_TYPE_IDS.get(sport_upper)


def detect_sport(event: Dict[str, Any]) -> str:
    """Detect sport type from event data.
    
    Uses multiple strategies:
    1. _betfair_sport_name metadata (added by client)
    2. eventType field from API
    3. eventType field from nested structure
    
    Args:
        event: Event dictionary
        
    Returns:
        Sport label
    """
    # Strategy 1: Use metadata added by our client
    if "_betfair_sport_name" in event:
        return event["_betfair_sport_name"]
    
    # Strategy 2: Check eventType at root level (from EVENT_TYPE projection)
    event_type = event.get("eventType", {})
    if isinstance(event_type, dict):
        event_type_id = event_type.get("id")
    else:
        event_type_id = event_type
    
    # Strategy 3: Check nested structure
    if not event_type_id:
        nested_event = event.get("event", {})
        nested_type = nested_event.get("eventType", {})
        if isinstance(nested_type, dict):
            event_type_id = nested_type.get("id")
        else:
            event_type_id = nested_type
    
    # Convert to int for comparison
    try:
        event_type_id = int(event_type_id) if event_type_id else None
    except (ValueError, TypeError):
        event_type_id = None
    
    # Look up in our event type mapping
    if event_type_id:
        # Map of ID to name
        EVENT_TYPE_NAMES = {
            1: "Soccer",
            2: "Tennis",
            3: "Golf",
            4: "Cricket",
            5: "Rugby Union",
            6: "Rugby League",
            7: "Boxing",
            8: "Horse Racing",
            10: "Greyhound Racing",
            11: "Ice Hockey",
            12: "Basketball",
            13: "American Football",
            14: "Baseball",
            17: "Handball",
            18: "Volleyball",
            19: "Beach Volleyball",
            20: "Badminton",
            21: "Table Tennis",
            22: "Snooker",
            23: "Darts",
            24: "Cycling",
            25: "Motorsport",
            26: "Formula 1",
            27: "Netball",
            28: "UFC/MMA",
            29: "Esports",
        }
        return EVENT_TYPE_NAMES.get(event_type_id, f"Sport {event_type_id}")
    
    return "Other"


def normalize_market(market: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize market data from Betfair API.
    
    Args:
        market: Raw market dictionary
        
    Returns:
        Normalized market dictionary
        
    Betfair uses decimal odds, not probabilities.
    """
    runners = market.get("runners", [])
    
    # Extract prices for each runner
    runner_prices = []
    for runner in runners:
        ex_prices = runner.get("ex", {})
        backs = ex_prices.get("availableToBack", [])
        lays = ex_prices.get("availableToLay", [])
        best_back = backs[0] if backs else {}
        best_lay = lays[0] if lays else {}
        runner_prices.append({
            "runner_id": runner.get("selectionId"),
            "name": runner.get("runnerName"),
            "best_back_odds": best_back.get("price"),
            "best_back_size": best_back.get("size"),
            "best_lay_odds": best_lay.get("price"),
            "best_lay_size": best_lay.get("size"),
            "last_price_traded": runner.get("lastPriceTraded"),
        })
    
    return {
        "id": market.get("marketId"),
        "name": market.get("marketName", ""),
        "event_id": market.get("event", {}).get("id"),
        "event_name": market.get("event", {}).get("name"),
        "status": market.get("status", ""),
        "total_matched": market.get("totalMatched", 0),
        "runners": runner_prices,
    }


def normalize_market_catalog(catalog: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize market catalog entry from listMarketCatalogue.
    
    Args:
        catalog: Market catalog entry from Betfair API
        
    Returns:
        Normalized event dictionary
    """
    event = catalog.get("event", {})
    market_id = catalog.get("marketId", "")
    market_name = catalog.get("marketName", "")
    
    # Parse team names from event name (e.g., "Team A v Team B")
    event_name = event.get("name", "")
    teams = event_name.split(" v ") if " v " in event_name else [event_name, ""]
    home_team = teams[0] if len(teams) > 0 else ""
    away_team = teams[1] if len(teams) > 1 else ""
    
    # Get runners (outcomes)
    runners = catalog.get("runners", [])
    outcomes = []
    for runner in runners:
        outcomes.append({
            "id": runner.get("selectionId"),
            "name": runner.get("runnerName"),
        })
    
    return {
        "source": "betfair",
        "market_id": market_id,
        "event_id": event.get("id", ""),
        "event_name": event_name,
        "home_team": home_team,
        "away_team": away_team,
        "sport": detect_sport(catalog),
        "market_type": catalog.get("marketType", ""),
        "market_name": market_name,
        "start_time": catalog.get("marketStartTime", ""),
        "outcomes": outcomes,
        "total_matched": catalog.get("totalMatched", 0),
        "is_live": True,  # listMarketCatalogue with inPlayOnly=True
    }


def is_active_market(market: Dict[str, Any]) -> bool:
    """Check if market is active and tradable.
    
    Args:
        market: Market dictionary
        
    Returns:
        True if active
    """
    status = market.get("status", "").lower()
    return status == "open"


def convert_decimal_odds_to_probability(odds: float) -> float:
    """Convert decimal odds to implied probability.
    
    Args:
        odds: Decimal odds (e.g., 2.50)
        
    Returns:
        Implied probability (0-1)
    """
    if odds and odds > 0:
        return 1 / odds
    return 0.0
