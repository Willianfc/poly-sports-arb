"""Betfair live data collector.

Provides high-level interface for collecting live sports events from Betfair.
Uses the existing BetfairConnection from betfair_bot package.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from core.logging_utils import get_logger

from .client import BetfairClient
from .filters import (
    normalize_market_catalog,
    normalize_market,
    convert_decimal_odds_to_probability,
)
from .repository import BetfairRepository


logger = get_logger(__name__)


class BetfairCollector:
    """High-level collector for Betfair live sports data.
    
    Combines client, filters, and repository for streamlined data collection.
    Uses existing SSL certificate authentication from betfair_bot.
    """
    
    def __init__(
        self,
        client: BetfairClient = None,
        repository: BetfairRepository = None
    ):
        """Initialize collector.
        
        Args:
            client: Betfair client instance
            repository: Repository instance
        """
        self.client = client or BetfairClient()
        self.repository = repository or BetfairRepository()
    
    def collect_live_events(
        self,
        save_raw: bool = True,
        save_json: bool = True,
        all_sports: bool = True,
        max_per_sport: int = 100
    ) -> Dict[str, Any]:
        """Collect live sports events from Betfair.
        
        Args:
            save_raw: Save raw API responses
            save_json: Save processed events to JSON
            all_sports: Fetch all major sports (not just soccer)
            max_per_sport: Max events per sport when all_sports=True
            
        Returns:
            Collection result with events and metadata
        """
        logger.info("Starting Betfair live event collection...")
        
        try:
            # Test connection first
            if not self.client.test_connection():
                return {
                    "ok": False,
                    "source": "betfair",
                    "error": "Connection failed",
                    "events": [],
                }
            
            # Fetch live events from all sports or just soccer
            if all_sports:
                logger.info("Fetching ALL sports (not just soccer)...")
                raw_events = self.client.fetch_live_events_all_sports(
                    max_results_per_sport=max_per_sport
                )
            else:
                logger.info("Fetching soccer only...")
                raw_events = self.client.fetch_soccer_only(max_results=200)
            
            # Normalize events
            normalized_events = []
            for market in raw_events:
                event_data = normalize_market_catalog(market)
                if not event_data:
                    continue
                market_id = event_data.get("market_id")
                selections = event_data.get("outcomes", [])
                enriched_selections = selections.copy()
                if market_id:
                    try:
                        market_book = self.client.fetch_market_odds(market_id)
                    except Exception as exc:  # noqa: BLE001
                        logger.debug(f"Failed to fetch odds for {market_id}: {exc}")
                        market_book = {}
                    normalized_market = normalize_market(market_book) if market_book else {}
                    runner_map = {
                        runner.get("runner_id"): runner
                        for runner in normalized_market.get("runners", [])
                    }
                    for selection in enriched_selections:
                        runner = runner_map.get(selection.get("id"))
                        if not runner:
                            continue
                        back_odds = runner.get("best_back_odds")
                        lay_odds = runner.get("best_lay_odds")
                        selection.update({
                            "best_back_odds": back_odds,
                            "best_back_size": runner.get("best_back_size"),
                            "best_lay_odds": lay_odds,
                            "best_lay_size": runner.get("best_lay_size"),
                            "last_price_traded": runner.get("last_price_traded"),
                            "implied_back_prob": convert_decimal_odds_to_probability(back_odds),
                            "implied_lay_prob": convert_decimal_odds_to_probability(lay_odds),
                        })
                event_data["outcomes"] = enriched_selections
                normalized_events.append(event_data)
            
            # Save to JSON
            if save_json:
                self.repository.save_events_json(
                    normalized_events, 
                    "live_events.json"
                )
            
            logger.info(f"Collected {len(normalized_events)} events from Betfair")
            
            return {
                "ok": True,
                "source": "betfair",
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "total_events": len(normalized_events),
                "events": normalized_events,
            }
            
        except Exception as e:
            logger.error(f"Betfair collection error: {e}")
            return {
                "ok": False,
                "source": "betfair",
                "error": str(e),
                "events": [],
            }
    
    def get_balance(self) -> float:
        """Get current account balance.
        
        Returns:
            Balance in R$
        """
        return self.client.get_balance()
    
    def close(self) -> None:
        """Close all connections."""
        self.client.close()
        self.repository.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
