"""Kalshi API client.

Provides HTTP client for Kalshi REST API v2.
Uses RSA authentication for authenticated endpoints.
"""

import base64
import logging
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Iterator

import requests
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from core.http_client import HTTPClient

# Setup logger
logger = logging.getLogger(__name__)

# Default URLs
DEFAULT_PROD_URL = "https://api.elections.kalshi.com/trade-api/v2"
DEFAULT_DEMO_URL = "https://demo-api.kalshi.co/trade-api/v2"


class KalshiClient:
    """Client for Kalshi API v2.
    
    Provides methods to fetch markets, events, and orderbooks.
    Uses public read-only endpoints (no API key required for basic market data).
    """
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        private_key: Optional[str] = None,
        use_demo: Optional[bool] = None,
        timeout: int = 15,
        max_retries: int = 3
    ):
        """Initialize Kalshi client with RSA authentication.
        
        Args:
            base_url: Kalshi API base URL (overrides env vars)
            api_key: Kalshi API Key ID (from env KALSHI_API_KEY)
            private_key: RSA private key PEM string (from env KALSHI_PRIVATE_KEY)
            use_demo: Force demo mode (overrides env vars)
            timeout: Request timeout
            max_retries: Max retries on failure
        """
        # Determine environment
        if use_demo is None:
            use_demo = os.getenv("KALSHI_USE_DEMO", "false").lower() == "true"
        
        # Set base URL
        if base_url:
            self.base_url = base_url.rstrip("/")
        elif use_demo:
            self.base_url = os.getenv("KALSHI_DEMO_BASE_URL", DEFAULT_DEMO_URL).rstrip("/")
        else:
            self.base_url = os.getenv("KALSHI_BASE_URL", DEFAULT_PROD_URL).rstrip("/")
        
        # API credentials
        self.api_key = api_key or os.getenv("KALSHI_API_KEY")
        self.use_demo = use_demo
        self.timeout = timeout
        self.max_retries = max_retries
        
        # Load RSA private key for authentication
        self._private_key = None
        key_data = private_key or os.getenv("KALSHI_PRIVATE_KEY")
        
        # Try to load from file if env var not set
        if not key_data:
            key_file = os.getenv("KALSHI_PRIVATE_KEY_FILE", "kalshi-key.pem")
            if os.path.exists(key_file):
                try:
                    with open(key_file, "rb") as f:
                        key_data = f.read().decode()
                except Exception as e:
                    logger.debug(f"Could not read key file {key_file}: {e}")
        
        if key_data:
            try:
                # Handle both PEM string and base64-encoded key
                if "BEGIN RSA PRIVATE KEY" in key_data or "BEGIN PRIVATE KEY" in key_data:
                    # Direct PEM
                    pem_data = key_data.encode() if isinstance(key_data, str) else key_data
                else:
                    # Try to decode from base64 (if stored as single line)
                    try:
                        pem_data = base64.b64decode(key_data)
                    except Exception:
                        pem_data = key_data.encode() if isinstance(key_data, str) else key_data
                
                self._private_key = serialization.load_pem_private_key(
                    pem_data, password=None, backend=default_backend()
                )
                logger.info("RSA private key loaded successfully - authenticated requests enabled")
            except Exception as e:
                logger.warning(f"Failed to load RSA private key: {e}")
        
        # Initialize HTTP client (without auth headers - added per request)
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "kalshi-collector/1.0",
        }
        
        self.http = HTTPClient(
            base_url=self.base_url,
            timeout=timeout,
            max_retries=max_retries,
            headers=headers
        )
        
        # Stats
        self.request_count = 0
        self.error_count = 0
    
    def _sign_request(self, timestamp: str, method: str, path: str) -> str:
        """Create RSA-PSS signature for Kalshi authentication.
        
        Args:
            timestamp: Current timestamp in milliseconds
            method: HTTP method (GET, POST, etc.)
            path: API path (e.g., /markets)
            
        Returns:
            Base64-encoded signature
        """
        if not self._private_key:
            raise ValueError("Private key not loaded. Cannot sign request.")
        
        # Strip query parameters from path before signing
        path_without_query = path.split('?')[0]
        
        # Create message: timestamp + method + path
        message = f"{timestamp}{method}{path_without_query}".encode('utf-8')
        
        # Sign with RSA-PSS + SHA256
        signature = self._private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.DIGEST_LENGTH
            ),
            hashes.SHA256()
        )
        
        return base64.b64encode(signature).decode('utf-8')
    
    def _get_auth_headers(self, path: str) -> Dict[str, str]:
        """Generate authentication headers for Kalshi API.
        
        Args:
            path: API path being requested
            
        Returns:
            Dictionary with auth headers
        """
        if not self.api_key or not self._private_key:
            return {}  # No auth available
        
        timestamp = str(int(datetime.now().timestamp() * 1000))
        signature = self._sign_request(timestamp, "GET", path)
        
        return {
            "KALSHI-ACCESS-KEY": self.api_key,
            "KALSHI-ACCESS-SIGNATURE": signature,
            "KALSHI-ACCESS-TIMESTAMP": timestamp
        }
    
    def _get(self, path: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make authenticated GET request with retry."""
        last_error = None
        
        # Build full URL for signing
        full_path = f"/trade-api/v2{path}" if not path.startswith("/trade-api") else path
        
        # Get auth headers
        auth_headers = self._get_auth_headers(full_path)
        
        for attempt in range(self.max_retries):
            try:
                # Make request with auth headers
                base_headers = dict(self.http.session.headers)
                response = self.http.session.get(
                    f"{self.base_url}{path}",
                    params=params,
                    headers={**base_headers, **auth_headers},
                    timeout=self.timeout
                )
                response.raise_for_status()
                self.request_count += 1
                return response.json()
            except requests.exceptions.HTTPError as e:
                self.error_count += 1
                last_error = e
                status_code = e.response.status_code if e.response else 0
                
                # Retry on rate limit (429) and server errors (5xx)
                if status_code in (429, 500, 502, 503, 504):
                    if attempt < self.max_retries - 1:
                        wait_time = (attempt + 1) * 2  # Exponential backoff
                        time.sleep(wait_time)
                        continue
                raise
            except Exception as e:
                self.error_count += 1
                last_error = e
                if attempt < self.max_retries - 1:
                    time.sleep(attempt + 1)
                    continue
                raise
        
        raise last_error
    
    def list_markets(
        self,
        status: Optional[str] = "open",
        limit: int = 100,
        cursor: Optional[str] = None,
        event_ticker: Optional[str] = None,
        series_ticker: Optional[str] = None
    ) -> Dict[str, Any]:
        """List markets from Kalshi.
        
        Args:
            status: Market status (open, closed, settled)
            limit: Results per page (max 1000)
            cursor: Pagination cursor
            event_ticker: Filter by event
            series_ticker: Filter by series
            
        Returns:
            API response with markets and cursor
        """
        params = {"limit": min(limit, 1000)}
        
        if status:
            params["status"] = status
        if cursor:
            params["cursor"] = cursor
        if event_ticker:
            params["event_ticker"] = event_ticker
        if series_ticker:
            params["series_ticker"] = series_ticker
        
        return self._get("/markets", params)
    
    def iter_markets(
        self,
        status: Optional[str] = "open",
        limit: int = 100,
        max_pages: int = 10
    ) -> Iterator[Dict[str, Any]]:
        """Iterate through all markets with pagination.
        
        Args:
            status: Market status
            limit: Results per page
            max_pages: Maximum pages to fetch
            
        Yields:
            Individual market dictionaries
        """
        cursor = None
        pages_fetched = 0
        
        while pages_fetched < max_pages:
            response = self.list_markets(
                status=status,
                limit=limit,
                cursor=cursor
            )
            
            markets = response.get("markets", [])
            if not markets:
                break
            
            for market in markets:
                yield market
            
            # Check for next page
            cursor = response.get("cursor")
            if not cursor:
                break
            
            pages_fetched += 1
    
    def get_market(self, ticker: str) -> Dict[str, Any]:
        """Get single market details.
        
        Args:
            ticker: Market ticker symbol
            
        Returns:
            Market details
        """
        return self._get(f"/markets/{ticker}")
    
    def get_sports_filters(self) -> Dict[str, Any]:
        """Get sports filters from Kalshi.
        
        Calls:
            GET /search/filters/sports
        
        Returns:
            Filters response with sports, leagues, competitions
        """
        logger.info("Fetching sports filters from /search/filters/sports")
        try:
            return self._get("/search/filters/sports")
        except Exception as e:
            logger.warning(f"Failed to get sports filters: {e}")
            return {}
    
    def list_open_markets(
        self,
        limit: int = 100,
        cursor: Optional[str] = None
    ) -> Dict[str, Any]:
        """List open markets specifically.
        
        Args:
            limit: Results per page
            cursor: Pagination cursor
            
        Returns:
            API response with open markets
        """
        return self.list_markets(status="open", limit=limit, cursor=cursor)
    
    def iter_open_markets(
        self,
        limit: int = 100,
        max_pages: int = 10
    ) -> Iterator[Dict[str, Any]]:
        """Iterate through all open markets with pagination.
        
        Args:
            limit: Results per page
            max_pages: Maximum pages to fetch
            
        Yields:
            Individual market dictionaries
        """
        cursor = None
        pages_fetched = 0
        
        while pages_fetched < max_pages:
            response = self.list_open_markets(limit=limit, cursor=cursor)
            
            markets = response.get("markets", [])
            if not markets:
                logger.info(f"No more markets at page {pages_fetched + 1}")
                break
            
            for market in markets:
                yield market
            
            # Check for next page
            cursor = response.get("cursor") or response.get("next_cursor")
            pages_fetched += 1
            
            if not cursor:
                logger.info(f"No cursor, ending pagination at page {pages_fetched}")
                break
        
        logger.info(f"Fetched {pages_fetched} pages of open markets")
    
    def get_event(
        self,
        event_ticker: str,
        with_nested_markets: bool = True
    ) -> Dict[str, Any]:
        """Get event details with optional nested markets.
        
        Calls:
            GET /events/{event_ticker}?with_nested_markets=true
        
        Args:
            event_ticker: Event ticker symbol
            with_nested_markets: Include nested markets in response
            
        Returns:
            Event details with markets if requested
        """
        params = {}
        if with_nested_markets:
            params["with_nested_markets"] = "true"
        
        logger.debug(f"Fetching event: {event_ticker} (with_markets={with_nested_markets})")
        return self._get(f"/events/{event_ticker}", params)
    
    def get_market_orderbook(
        self,
        ticker: str,
        depth: int = 10
    ) -> Dict[str, Any]:
        """Get orderbook for a market.
        
        Calls:
            GET /markets/{ticker}/orderbook
        
        Kalshi orderbook structure:
        - yes bids: bids to buy YES
        - no bids: bids to buy NO
        
        To derive asks:
        - yes_ask = 100 - best_no_bid (in cents)
        - no_ask = 100 - best_yes_bid (in cents)
        
        Args:
            ticker: Market ticker
            depth: Orderbook depth
            
        Returns:
            Orderbook data
        """
        params = {"depth": depth}
        return self._get(f"/markets/{ticker}/orderbook", params)
    
    def list_events(
        self,
        status: Optional[str] = None,
        limit: int = 100,
        cursor: Optional[str] = None
    ) -> Dict[str, Any]:
        """List events from Kalshi.
        
        Args:
            status: Event status
            limit: Results per page
            cursor: Pagination cursor
            
        Returns:
            API response with events
        """
        params = {"limit": min(limit, 1000)}
        
        if status:
            params["status"] = status
        if cursor:
            params["cursor"] = cursor
        
        return self._get("/events", params)
    
    def get_event(
        self,
        event_ticker: str,
        with_nested_markets: bool = True
    ) -> Dict[str, Any]:
        """Get event details with optional nested markets.
        
        Args:
            event_ticker: Event ticker symbol
            with_nested_markets: Include markets in response
            
        Returns:
            Event details
        """
        params = {}
        if with_nested_markets:
            params["with_nested_markets"] = "true"
        
        return self._get(f"/events/{event_ticker}", params)
    
    def get_stats(self) -> Dict[str, int]:
        """Get request statistics."""
        return {
            "requests": self.request_count,
            "errors": self.error_count,
        }
    
    def close(self) -> None:
        """Close the HTTP client."""
        self.http.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
