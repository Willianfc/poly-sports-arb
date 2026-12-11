"""Polymarket live data collector.

Provides high-level interface for collecting and processing live
sports events from Polymarket.
"""

import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from core.logging_utils import get_logger

from .client import PolymarketClient
from .filters import (
    detect_sport_label,
    event_search_text,
    filter_tradable_markets,
    is_live_sports_event,
    normalize_market,
)
from .repository import PolymarketRepository


logger = get_logger(__name__)


class PolymarketCollector:
    """High-level collector for Polymarket live sports data.
    
    Combines client, filters, and repository for streamlined data collection.
    """
    
    def __init__(
        self,
        client: Optional[PolymarketClient] = None,
        repository: Optional[PolymarketRepository] = None,
        max_pages: int = 20,
        events_per_page: int = 50
    ):
        """Initialize collector.
        
        Args:
            client: Polymarket client instance
            repository: Repository instance
            max_pages: Maximum pages to fetch
            events_per_page: Events per API page
        """
        self.client = client or PolymarketClient()
        self.repository = repository or PolymarketRepository()
        self.max_pages = max_pages
        self.events_per_page = events_per_page
    
    def collect_live_events(
        self,
        save_raw: bool = True,
        save_json: bool = True
    ) -> Dict[str, Any]:
        """Collect live sports events.
        
        Args:
            save_raw: Save raw API responses to database
            save_json: Save processed events to JSON
            
        Returns:
            Collection result with events and metadata
        """
        started_at = time.monotonic()
        run_id = self.repository.start_run("live")
        logger.info(f"Starting collection run {run_id}")
        
        try:
            # Fetch events from API
            logger.info("Fetching sports events from Gamma API...")
            raw_events = self.client.fetch_sports_events(
                limit_per_page=self.events_per_page,
                max_pages=self.max_pages,
                active_only=True
            )
            
            if save_raw:
                self.repository.save_raw_snapshot(
                    "/events/pagination",
                    {"events": raw_events, "count": len(raw_events)}
                )
            
            # Filter live events
            live_events = [
                self._summarize_event(event)
                for event in raw_events
                if is_live_sports_event(event)
            ]
            
            # Sort by volume and liquidity
            live_events.sort(
                key=lambda item: (
                    -(item.get("volume24hr") or 0),
                    -(item.get("liquidity") or 0),
                    item.get("title") or "",
                )
            )
            
            # Save to JSON
            if save_json:
                self.repository.save_events_json(live_events, "live_events.json")
            
            # Complete run
            self.repository.complete_run(
                events_collected=len(live_events),
                markets_collected=sum(e.get("marketCount", 0) for e in live_events),
                status="success"
            )
            
            elapsed_ms = round((time.monotonic() - started_at) * 1000)
            logger.info(f"Collection complete: {len(live_events)} events in {elapsed_ms}ms")
            
            return {
                "ok": True,
                "run_id": run_id,
                "elapsed_ms": elapsed_ms,
                "total_scanned": len(raw_events),
                "live_events": live_events,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Collection failed: {e}")
            self.repository.complete_run(status="error", error_message=str(e))
            raise
    
    def _summarize_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary of event with normalized markets."""
        raw_markets = event.get("markets") or []
        raw_markets = raw_markets if isinstance(raw_markets, list) else []
        
        normalized_markets = [normalize_market(m) for m in raw_markets]
        tradable_markets = filter_tradable_markets(normalized_markets)
        series = self._extract_series(event)
        
        return {
            "id": event.get("id"),
            "ticker": event.get("ticker"),
            "slug": event.get("slug"),
            "title": event.get("title") or self._build_fallback_title(event),
            "homeTeamName": event.get("homeTeamName") or "",
            "awayTeamName": event.get("awayTeamName") or "",
            "startTime": event.get("startTime") or event.get("eventDate") or event.get("startDate") or "",
            "endDate": event.get("endDate") or "",
            "score": event.get("score") or "",
            "period": event.get("period") or "",
            "elapsed": event.get("elapsed") or "",
            "liquidity": event.get("liquidity") or 0,
            "volume": event.get("volume") or 0,
            "volume24hr": event.get("volume24hr") or 0,
            "live": bool(event.get("live", False)),
            "active": bool(event.get("active", False)),
            "closed": bool(event.get("closed", False)),
            "ended": bool(event.get("ended", False)),
            "series": series,
            "sportLabel": detect_sport_label(event),
            "marketCount": len(normalized_markets),
            "tradableMarketCount": len(tradable_markets),
            "markets": sorted(
                normalized_markets,
                key=lambda item: (not item["acceptingOrders"], -(item["liquidityNum"] or 0)),
            )[:8],
        }
    
    def _extract_series(self, event: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract series information."""
        series = event.get("series") or []
        if not isinstance(series, list):
            return []
        
        return [
            {
                "id": item.get("id"),
                "ticker": item.get("ticker"),
                "slug": item.get("slug"),
                "title": item.get("title"),
            }
            for item in series
            if isinstance(item, dict)
        ]
    
    def _build_fallback_title(self, event: Dict[str, Any]) -> str:
        """Build title from team names if title missing."""
        home = event.get("homeTeamName")
        away = event.get("awayTeamName")
        if home and away:
            return f"{home} vs {away}"
        return event.get("slug") or event.get("ticker") or f"Event {event.get('id', '')}".strip()
    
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
