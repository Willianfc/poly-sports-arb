"""Betfair API client.

Wraps the existing BetfairConnection from betfair_bot package.
Provides a consistent interface for the new modular architecture.
"""

import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Setup logger
logger = logging.getLogger(__name__)

# Add betfair_bot to path for importing BetfairConnection
BETFAIR_BOT_DIR = Path(__file__).resolve().parent / "betfair_bot"
if str(BETFAIR_BOT_DIR) not in sys.path:
    sys.path.insert(0, str(BETFAIR_BOT_DIR))

try:
    from betfair_connection import BetfairConnection as _BetfairConnection
except ImportError:
    _BetfairConnection = None


class BetfairClient:
    """Client for Betfair API.
    
    Wraps the existing BetfairConnection to provide a consistent interface
    with other data source clients (Polymarket, Kalshi).
    
    The underlying connection uses:
    - SSL certificate authentication
    - Betfair Brasil API (betfair.bet.br)
    - JSON-RPC protocol
    """
    
    def __init__(self):
        """Initialize Betfair client.
        
        Uses existing BetfairConnection which reads credentials from .env:
        - EMAIL: Betfair account email
        - SENHA: Betfair password
        - APP_KEY: Application key from Developer Center
        - certificado/app-key.crt: SSL certificate
        - certificado/app-key.key: SSL private key
        """
        if _BetfairConnection is None:
            raise ImportError(
                "BetfairConnection not found. "
                "Ensure betfair_bot/betfair_connection.py exists."
            )
        self._connection = _BetfairConnection()
    
    def test_connection(self) -> bool:
        """Test if connection to Betfair is working.
        
        Returns:
            True if connection successful
        """
        return self._connection.testar_conexao()
    
    # Event type IDs for major sports
    EVENT_TYPES = {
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
        15: "Soccer (legacy)",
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
        30: "Politics",
        31: "Financial",
    }
    
    # Major sports to fetch (excluding horse racing, greyhounds for now)
    MAJOR_SPORTS = [1, 2, 4, 6, 11, 12, 13, 14, 17, 18, 19, 20, 21, 22, 23, 25, 26, 28, 29]
    
    def fetch_live_events(
        self, 
        max_results: int = 200,
        sport_ids: Optional[List[int]] = None,
        market_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Fetch live sports events from Betfair.
        
        Fetches in-play events from multiple sports (not just soccer).
        
        Args:
            max_results: Maximum events to fetch per sport
            sport_ids: List of event type IDs to fetch (default: MAJOR_SPORTS)
            market_types: Market types to fetch (default: all major types)
            
        Returns:
            List of market catalog entries with event info
        """
        if sport_ids is None:
            sport_ids = self.MAJOR_SPORTS
        
        if market_types is None:
            # Include all major market types, not just MATCH_ODDS
            market_types = [
                'MATCH_ODDS',
                'WIN',
                'WINNER',
                'MONEYLINE',
                'SET_WINNER',
                'GAME_WINNER',
                'FRAME_WINNER',
                'HOLE_WINNER',
                'FIGHT_WINNER',
                'TOURNAMENT_WINNER',
            ]
        
        all_events = []
        
        # Fetch events for each sport type
        for sport_id in sport_ids:
            try:
                sport_name = self.EVENT_TYPES.get(sport_id, f"Sport_{sport_id}")
                logger.debug(f"Fetching {sport_name} (ID: {sport_id})...")
                
                resp = self._connection.betting_api('listMarketCatalogue', {
                    'filter': {
                        'eventTypeIds': [str(sport_id)],
                        'inPlayOnly': True,
                        'marketTypeCodes': market_types,
                    },
                    'marketProjection': [
                        'EVENT', 
                        'RUNNER_DESCRIPTION', 
                        'MARKET_START_TIME',
                        'COMPETITION',
                        'EVENT_TYPE',
                    ],
                    'maxResults': max_results,
                    'sort': 'MAXIMUM_TRADED'
                })
                
                if 'result' in resp and resp['result']:
                    events = resp['result']
                    # Add sport metadata to each event
                    for event in events:
                        event['_betfair_sport_id'] = sport_id
                        event['_betfair_sport_name'] = sport_name
                    all_events.extend(events)
                    logger.debug(f"  Found {len(events)} events for {sport_name}")
                    
            except Exception as e:
                logger.warning(f"Error fetching sport {sport_id}: {e}")
                continue
        
        logger.info(f"Total live events from Betfair: {len(all_events)} (sports: {len(sport_ids)})")
        return all_events
    
    def fetch_live_events_all_sports(self, max_results_per_sport: int = 100) -> List[Dict[str, Any]]:
        """Fetch live events from all major sports.
        
        Convenience method that fetches all major sports at once.
        
        Args:
            max_results_per_sport: Max events per sport
            
        Returns:
            Combined list of all live events
        """
        return self.fetch_live_events(
            max_results=max_results_per_sport,
            sport_ids=self.MAJOR_SPORTS
        )
    
    def fetch_soccer_only(self, max_results: int = 200) -> List[Dict[str, Any]]:
        """Fetch only soccer events (backward compatibility).
        
        Args:
            max_results: Maximum events
            
        Returns:
            List of soccer market catalog entries
        """
        return self.fetch_live_events(
            max_results=max_results,
            sport_ids=[1],  # Soccer only
            market_types=['MATCH_ODDS']
        )
    
    def fetch_market_odds(self, market_id: str) -> Dict[str, Any]:
        """Fetch current odds for a specific market.
        
        Args:
            market_id: Market ID (e.g., '1.255109407')
            
        Returns:
            Market book data with runner odds
        """
        return self._connection.obter_odds(market_id)
    
    def get_balance(self) -> float:
        """Get available account balance.
        
        Returns:
            Balance in R$
        """
        return self._connection.obter_saldo()
    
    def call_api(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Call any Betting API method directly.
        
        Args:
            method: API method name (e.g., 'listMarketCatalogue')
            params: Method parameters
            
        Returns:
            API response
        """
        return self._connection.betting_api(method, params)
    
    def close(self) -> None:
        """Close the connection (no-op for this implementation)."""
        pass
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
