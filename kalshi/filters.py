"""Kalshi event and market filters.

Provides functions to filter and classify Kalshi markets as sports-related.
Uses scoring system based on multiple text fields.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

# Setup logger
logger = logging.getLogger(__name__)

# Keywords for sports detection
SPORTS_KEYWORDS = {
    # Core sports
    "soccer", "football", "nfl", "nba", "mlb", "nhl", "ncaa", "ncaaf", "ncaab",
    "tennis", "ufc", "mma", "boxing", "golf", "baseball", "basketball", "hockey",
    "cricket", "rugby", "volleyball", "formula 1", "f1", "motorsport", "racing",
    "olympics", "olympic",
    
    # Leagues
    "premier league", "champions league", "europa league", "bundesliga",
    "la liga", "serie a", "ligue 1", "eredivisie", "primeira liga",
    "mls", "liga mx", "brasileirao", "argentina liga", "copa libertadores",
    "world cup", "euro", "euros", "copa america", "afc asian cup",
    "super bowl", "playoff", "playoffs", "finals", "championship",
    "wimbledon", "us open", "french open", "australian open",
    "masters", "pga", "lpga", "atp", "wta",
    
    # Terms
    "game", "match", "team", "score", "win", "winner", "champion",
    "points", "goal", "touchdown", "home run", "strike", "basket",
    "shutout", "overtime", "quarter", "half", "inning", "set", "round",
    "tournament", "bracket", "season", "division", "conference",
}

# League-specific keywords for more precise detection
SPORTS_LEAGUE_KEYWORDS = {
    "NFL": ["nfl", "super bowl", "afc", "nfc", "football"],
    "NBA": ["nba", "basketball"],
    "MLB": ["mlb", "baseball"],
    "NHL": ["nhl", "hockey"],
    "NCAA": ["ncaa", "ncaaf", "ncaab", "college"],
    "Soccer": ["soccer", "premier league", "champions league", "bundesliga",
               "la liga", "serie a", "mls", "world cup", "fifa"],
    "Tennis": ["tennis", "wimbledon", "us open", "french open", "atp", "wta"],
    "UFC/MMA": ["ufc", "mma", "boxing", "fight"],
    "Golf": ["golf", "pga", "masters", "us open"],
}


def _extract_text_fields(market: Dict[str, Any]) -> List[str]:
    """Extract all relevant text fields from a market."""
    fields = []
    
    # Primary fields
    for key in ["title", "subtitle", "category", "ticker", "event_ticker", 
                "series_ticker", "event_title", "description"]:
        value = market.get(key)
        if value and isinstance(value, str):
            fields.append(value.lower())
    
    # Nested event data
    event = market.get("event")
    if isinstance(event, dict):
        for key in ["title", "ticker", "description"]:
            value = event.get(key)
            if value and isinstance(value, str):
                fields.append(value.lower())
    
    return fields


def _calculate_sports_score(texts: List[str]) -> Tuple[int, List[str]]:
    """Calculate sports relevance score.
    
    Returns:
        Tuple of (score, matched_keywords)
    """
    score = 0
    matched_keywords = []
    combined_text = " ".join(texts)
    
    # Category/series indicator (+3)
    for text in texts:
        if any(cat in text for cat in ["sports", "sport", "game", "match"]):
            score += 3
            matched_keywords.append("category_sports")
            break
    
    # Ticker indicator (+2)
    ticker_patterns = [
        r"\bnfl\b", r"\bnba\b", r"\bmlb\b", r"\bnhl\b",
        r"\bncaa\w*\b", r"\bmls\b", r"\bund\b", r"\batp\b",
        r"\bworldcup\b", r"\bchampions\b"
    ]
    for pattern in ticker_patterns:
        if re.search(pattern, combined_text):
            score += 2
            matched_keywords.append(f"ticker_{pattern}")
            break
    
    # Sports keywords (+1 each, max +5)
    keyword_matches = 0
    for keyword in SPORTS_KEYWORDS:
        if keyword in combined_text:
            matched_keywords.append(keyword)
            keyword_matches += 1
            if keyword_matches >= 5:
                break
    score += min(keyword_matches, 5)
    
    return score, matched_keywords


def extract_sports_filter_terms(filters_response: Dict[str, Any]) -> Dict[str, Any]:
    """Extract sports filter terms from /search/structured/filters/sports response.
    
    Args:
        filters_response: Raw API response from sports filters endpoint
        
    Returns:
        Dictionary with extracted terms: sports, leagues, competitions
    """
    result = {
        "sports": [],
        "leagues": [],
        "competitions": [],
        "all_terms": set()
    }
    
    if not filters_response:
        return result
    
    # Extract from filters structure
    filters = filters_response.get("filters", [])
    
    for filter_item in filters:
        filter_type = filter_item.get("type", "")
        
        if filter_type == "sport":
            # Extract sport names
            for option in filter_item.get("options", []):
                name = option.get("name", "")
                slug = option.get("slug", "")
                if name:
                    result["sports"].append(name)
                    result["all_terms"].add(name.lower())
                if slug:
                    result["all_terms"].add(slug.lower())
                    
        elif filter_type == "league":
            # Extract league names
            for option in filter_item.get("options", []):
                name = option.get("name", "")
                slug = option.get("slug", "")
                if name:
                    result["leagues"].append(name)
                    result["all_terms"].add(name.lower())
                if slug:
                    result["all_terms"].add(slug.lower())
                    
        elif filter_type == "competition":
            # Extract competition names
            for option in filter_item.get("options", []):
                name = option.get("name", "")
                if name:
                    result["competitions"].append(name)
                    result["all_terms"].add(name.lower())
    
    # Also check for raw filters list
    raw_sports = filters_response.get("sports", [])
    for sport in raw_sports:
        if isinstance(sport, str):
            result["sports"].append(sport)
            result["all_terms"].add(sport.lower())
        elif isinstance(sport, dict):
            name = sport.get("name", "")
            if name:
                result["sports"].append(name)
                result["all_terms"].add(name.lower())
    
    return result


def build_dynamic_sports_keywords(filters_response: Dict[str, Any]) -> set:
    """Build dynamic set of sports keywords from API response.
    
    Combines:
    - Static keywords from SPORTS_KEYWORDS
    - Dynamic terms from filters API
    
    Args:
        filters_response: Response from /search/structured/filters/sports
        
    Returns:
        Set of all keywords to use for filtering
    """
    # Start with static keywords
    all_keywords = set(SPORTS_KEYWORDS)
    
    # Add dynamic terms from API
    terms_data = extract_sports_filter_terms(filters_response)
    all_keywords.update(terms_data["all_terms"])
    
    # Add individual words from multi-word terms
    for term in list(all_keywords):
        words = term.lower().split()
        if len(words) > 1:
            # Add both full term and individual words
            all_keywords.update(words)
    
    logger.info(f"Built dynamic keywords: {len(all_keywords)} terms total")
    logger.debug(f"Sample keywords: {list(all_keywords)[:20]}")
    
    return all_keywords


def is_sports_market(
    market: Dict[str, Any], 
    dynamic_keywords: Optional[set] = None
) -> bool:
    """Check if a market is sports-related using dynamic keywords.
    
    Args:
        market: Market dictionary from Kalshi API
        dynamic_keywords: Optional set of dynamic keywords from filters API
        
    Returns:
        True if market appears to be sports-related
    """
    texts = _extract_text_fields(market)
    
    if not texts:
        return False
    
    combined_text = " ".join(texts).lower()
    
    # Use dynamic keywords if available
    keywords_to_check = dynamic_keywords if dynamic_keywords else SPORTS_KEYWORDS
    
    # Check for direct keyword matches (prioritize specific terms)
    keyword_matches = 0
    for keyword in keywords_to_check:
        # Use word boundary check for better matching
        pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
        if re.search(pattern, combined_text):
            keyword_matches += 1
            if keyword_matches >= 2:  # Require at least 2 matches for confidence
                return True
    
    # Fallback to scoring system
    score, _ = _calculate_sports_score(texts)
    return score >= 2


def infer_sport(market: Dict[str, Any]) -> Optional[str]:
    """Infer the specific sport from market data.
    
    Uses multiple strategies:
    1. Check ticker prefixes (KXNBA, KXMLB, KXNFL, etc.)
    2. Check custom_strike associated events
    3. Check keywords in title/subtitle
    
    Args:
        market: Market dictionary
        
    Returns:
        Sport name or None if unclear
    """
    texts = _extract_text_fields(market)
    combined_text = " ".join(texts).upper()
    
    # Strategy 1: Check ticker prefixes (most reliable)
    # These are Kalshi's internal sport codes
    ticker_patterns = [
        (r'\bKXNBA', 'NBA'),
        (r'\bKXMLB', 'MLB'),
        (r'\bKXNHL', 'NHL'),
        (r'\bKXNFL', 'NFL'),
        (r'\bKXSOCCER', 'Soccer'),
        (r'\bKXEPL', 'Soccer'),
        (r'\bKXCHAMPIONS', 'Soccer'),
        (r'\bKXWORLD\s*CUP', 'Soccer'),
        (r'\bKXTENNIS', 'Tennis'),
        (r'\bKXATB', 'Tennis'),
        (r'\bKXWTA', 'Tennis'),
        (r'\bKXUFC', 'UFC/MMA'),
        (r'\bKXMMA', 'UFC/MMA'),
        (r'\bKXGOLF', 'Golf'),
        (r'\bKXPGA', 'Golf'),
        (r'\bKXNASCAR', 'NASCAR'),
        (r'\bKXF1', 'Formula 1'),
        (r'\bKXCRICKET', 'Cricket'),
        (r'\bKXFRONTIER', 'Other'),  # League of Legends
    ]
    
    for pattern, sport in ticker_patterns:
        if re.search(pattern, combined_text):
            return sport
    
    # Strategy 2: Check custom_strike associated events
    raw_market = market.get('raw_market', {})
    custom_strike = raw_market.get('custom_strike', {})
    associated = custom_strike.get('Associated Markets', '')
    
    if associated:
        assoc_upper = associated.upper()
        for pattern, sport in ticker_patterns:
            if re.search(pattern, assoc_upper):
                return sport
    
    # Strategy 3: Check series ticker patterns
    series_ticker = market.get('series_ticker', '').upper()
    series_patterns = [
        (r'^KXNBA', 'NBA'),
        (r'^KXMLB', 'MLB'),
        (r'^KXNHL', 'NHL'),
        (r'^KXNFL', 'NFL'),
        (r'^KXSOCCER', 'Soccer'),
        (r'^KXTENNIS', 'Tennis'),
        (r'^KXUFC', 'UFC/MMA'),
        (r'^KXGOLF', 'Golf'),
        (r'^KXESPORT', 'Esports'),
    ]
    
    for pattern, sport in series_patterns:
        if re.search(pattern, series_ticker):
            return sport
    
    # Strategy 4: Check keywords
    for sport, keywords in SPORTS_LEAGUE_KEYWORDS.items():
        if any(kw.upper() in combined_text for kw in keywords):
            return sport
    
    # Strategy 5: Check for player names that indicate sport
    player_indicators = {
        'NBA': ['mcclollum', 'josh hart', 'jalen johnson', 'payton pritchard', 
                'stephon castle', 'joel embiid', 'tyrese maxey', 'victor wembanyama'],
        'MLB': ['tampa bay', 'baltimore', 'pittsburgh', 'kansas city'],
        'NFL': ['mahomes', 'brady', 'rodgers'],
    }
    
    combined_lower = " ".join(texts).lower()
    for sport, players in player_indicators.items():
        if any(player in combined_lower for player in players):
            return sport
    
    return None


def normalize_team_names_from_title(title: str) -> Dict[str, Optional[str]]:
    """Try to extract team names from market title.
    
    Common patterns:
    - "Team A vs Team B"
    - "Team A v Team B"
    - "Team A @ Team B"
    - "Will Team A beat Team B?"
    
    Args:
        title: Market title
        
    Returns:
        Dict with home_team, away_team, and/or teams list
    """
    if not title:
        return {"home_team": None, "away_team": None, "teams": []}
    
    title_lower = title.lower()
    teams = []
    
    # Pattern: "X vs Y" or "X v Y"
    vs_patterns = [
        r"(.+?)\s+(?:vs\.?|v\s)\.?\s+(.+?)(?:\s+(?:win|score|in\s|on\s|at\s|$))",
        r"(.+?)\s+@\s+(.+?)(?:\s+(?:win|score|in\s|on\s|at\s|$))",
    ]
    
    for pattern in vs_patterns:
        match = re.search(pattern, title_lower, re.IGNORECASE)
        if match:
            team1 = match.group(1).strip().title()
            team2 = match.group(2).strip().title()
            teams = [team1, team2]
            return {
                "home_team": team2,  # In "X @ Y", Y is home
                "away_team": team1,
                "teams": teams
            }
    
    return {"home_team": None, "away_team": None, "teams": []}


def normalize_market(market: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize market data from Kalshi API.
    
    Args:
        market: Raw market dictionary from Kalshi
        
    Returns:
        Normalized market dictionary
    """
    ticker = market.get("ticker", "")
    title = market.get("title", "")
    
    # Extract team names if possible
    team_info = normalize_team_names_from_title(title)
    
    # Get event info
    event = market.get("event", {})
    event_ticker = market.get("event_ticker") or event.get("ticker")
    
    return {
        "source": "kalshi",
        "market_id": ticker,
        "event_id": event_ticker,
        "title": title,
        "subtitle": market.get("subtitle"),
        "category": market.get("category"),
        "ticker": ticker,
        "event_ticker": event_ticker,
        "series_ticker": market.get("series_ticker"),
        "status": market.get("status"),
        "close_time": market.get("close_time"),
        "open_time": market.get("open_time"),
        "result_time": market.get("result_time"),
        "settlement_value": market.get("settlement_value"),
        "yes_subtitle": market.get("yes_subtitle"),
        "no_subtitle": market.get("no_subtitle"),
        "volume": market.get("volume"),
        "liquidity": market.get("liquidity"),
        "open_interest": market.get("open_interest"),
        "min_order": market.get("min_order"),
        "max_order": market.get("max_order"),
        "rules_primary": market.get("rules_primary"),
        "rules_secondary": market.get("rules_secondary"),
        "home_team": team_info["home_team"],
        "away_team": team_info["away_team"],
        "teams": team_info["teams"],
        "is_sports": is_sports_market(market),
        "inferred_sport": infer_sport(market),
        "raw_market": market,  # Keep raw for reference
    }


def extract_prices_from_orderbook(
    orderbook: Dict[str, Any]
) -> Dict[str, Optional[float]]:
    """Extract and convert prices from Kalshi orderbook.
    
    Kalshi returns bids in cents (0-100).
    We convert to probability (0-1).
    
    Derivation:
    - yes_bid = best YES bid
    - no_bid = best NO bid
    - yes_ask = 100 - no_bid (implied)
    - no_ask = 100 - yes_bid (implied)
    
    Args:
        orderbook: Orderbook from Kalshi API
        
    Returns:
        Dict with yes_bid, yes_ask, no_bid, no_ask in decimal (0-1)
    """
    yes_bids = orderbook.get("yes", [])
    no_bids = orderbook.get("no", [])
    
    # Get best bids (highest)
    best_yes_bid_cents = yes_bids[0].get("price") if yes_bids else None
    best_no_bid_cents = no_bids[0].get("price") if no_bids else None
    
    # Convert cents to decimal
    yes_bid = best_yes_bid_cents / 100 if best_yes_bid_cents else None
    no_bid = best_no_bid_cents / 100 if best_no_bid_cents else None
    
    # Derive asks
    yes_ask = (100 - best_no_bid_cents) / 100 if best_no_bid_cents else None
    no_ask = (100 - best_yes_bid_cents) / 100 if best_yes_bid_cents else None
    
    return {
        "yes_bid": yes_bid,
        "yes_ask": yes_ask,
        "no_bid": no_bid,
        "no_ask": no_ask,
    }


def is_active_market(market: Dict[str, Any]) -> bool:
    """Check if market is open and active.
    
    Args:
        market: Market dictionary
        
    Returns:
        True if market is open
    """
    status = market.get("status", "").lower()
    return status == "open"
