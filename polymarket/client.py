"""Polymarket API client.

Provides HTTP client specifically configured for Polymarket's Gamma API.
"""

from typing import Any, Dict, List, Optional

from core.http_client import HTTPClient


DEFAULT_GAMMA_API_URL = "https://gamma-api.polymarket.com"


class PolymarketClient:
    """Client for Polymarket Gamma API.
    
    Provides methods to fetch events, markets, and live data.
    """
    
    def __init__(
        self,
        base_url: str = DEFAULT_GAMMA_API_URL,
        timeout: int = 15,
        max_retries: int = 3
    ):
        """Initialize Polymarket client.
        
        Args:
            base_url: Gamma API base URL
            timeout: Request timeout
            max_retries: Max retries on failure
        """
        self.base_url = base_url.rstrip("/")
        self.http = HTTPClient(
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            headers={
                "Accept": "application/json",
                "Origin": "https://polymarket.com",
                "User-Agent": "poly-sports-live/1.0",
            }
        )
    
    def fetch_sports_events(
        self,
        limit_per_page: int = 50,
        max_pages: int = 20,
        active_only: bool = True
    ) -> List[Dict[str, Any]]:
        """Fetch sports events from Gamma API.
        
        Args:
            limit_per_page: Items per page
            max_pages: Maximum pages to fetch
            active_only: Only fetch active events
            
        Returns:
            List of event dictionaries
        """
        url = "/events/pagination"
        params = {
            "limit": limit_per_page,
            "tag_slug": "sports",
            "order": "volume",
            "ascending": "false",
        }
        
        if active_only:
            params.update({
                "active": "true",
                "archived": "false",
                "closed": "false",
            })
        
        events: List[Dict[str, Any]] = []
        seen_ids = set()
        cursor: Optional[str] = None
        
        for page in range(max_pages):
            page_params = dict(params)
            if cursor:
                page_params["cursor"] = cursor
            elif page > 0:
                page_params["offset"] = page * limit_per_page
            
            response = self.http.get(url, params=page_params)
            payload = response.json()
            
            # Handle different response formats
            if isinstance(payload, list):
                page_events = payload
                cursor = None
                has_more = len(page_events) == limit_per_page
            elif isinstance(payload, dict):
                page_events = payload.get("data", [])
                cursor = payload.get("cursor") or payload.get("nextCursor")
                has_more = bool(cursor) or len(page_events) == limit_per_page
            else:
                page_events = []
                has_more = False
            
            # Deduplicate and add new events
            new_events = []
            for event in page_events:
                if not isinstance(event, dict):
                    continue
                event_id = event.get("id") or event.get("slug") or event.get("ticker")
                if event_id and event_id not in seen_ids:
                    seen_ids.add(event_id)
                    new_events.append(event)
            
            events.extend(new_events)
            
            if not has_more or not page_events:
                break
            if not new_events and not cursor:
                break
        
        return events
    
    def fetch_event_by_id(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single event by ID.
        
        Args:
            event_id: Event ID
            
        Returns:
            Event dictionary or None
        """
        try:
            response = self.http.get(f"/events/{event_id}")
            return response.json()
        except Exception:
            return None
    
    def fetch_market_by_id(self, market_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single market by ID.
        
        Args:
            market_id: Market ID (condition ID)
            
        Returns:
            Market dictionary or None
        """
        try:
            response = self.http.get(f"/markets/{market_id}")
            return response.json()
        except Exception:
            return None
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.http.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
