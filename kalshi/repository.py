"""Kalshi data repository.

Handles storage and retrieval of Kalshi data in JSON and SQLite.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.db import init_database, start_collector_run, complete_collector_run, save_raw_snapshot


class KalshiRepository:
    """Repository for Kalshi data storage.
    
    Provides methods to save and load markets, events, and orderbooks.
    Saves to both JSON files and SQLite database.
    """
    
    def __init__(
        self,
        db_path: Optional[Path] = None,
        json_dir: Optional[Path] = None,
        debug: bool = False
    ):
        """Initialize repository.
        
        Args:
            db_path: Path to SQLite database
            json_dir: Directory for JSON file storage
            debug: Enable debug mode (saves discarded markets)
        """
        self.db_path = db_path
        self.json_dir = json_dir or Path("data") / "kalshi"
        self.json_dir.mkdir(parents=True, exist_ok=True)
        self.debug = debug
        self._conn = None
        self._current_run_id: Optional[int] = None
    
    @property
    def conn(self):
        """Get database connection (lazy initialization)."""
        if self._conn is None:
            self._conn = init_database(self.db_path)
        return self._conn
    
    def start_run(self, run_type: str = "live") -> int:
        """Start a new collector run.
        
        Args:
            run_type: Type of run
            
        Returns:
            Run ID for tracking
        """
        self._current_run_id = start_collector_run(
            self.conn, "kalshi", run_type
        )
        return self._current_run_id
    
    def complete_run(
        self,
        markets_collected: int = 0,
        events_collected: int = 0,
        status: str = "success",
        error_message: Optional[str] = None
    ) -> None:
        """Mark current run as completed."""
        if self._current_run_id:
            complete_collector_run(
                self.conn,
                self._current_run_id,
                events_collected=events_collected,
                markets_collected=markets_collected,
                status=status,
                error_message=error_message
            )
    
    def save_raw_markets(
        self,
        markets: List[Dict[str, Any]],
        filename: str = "latest_markets_raw.json"
    ) -> Path:
        """Save raw markets to JSON.
        
        Args:
            markets: List of raw market dictionaries
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        filepath = self.json_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "saved_at": datetime.utcnow().isoformat(),
                "count": len(markets),
                "markets": markets
            }, f, indent=2, ensure_ascii=False)
        return filepath
    
    def save_sports_markets(
        self,
        markets: List[Dict[str, Any]],
        filename: str = "sports_markets.json"
    ) -> Path:
        """Save normalized sports markets to JSON.
        
        Args:
            markets: List of normalized sports markets
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        filepath = self.json_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "saved_at": datetime.utcnow().isoformat(),
                "count": len(markets),
                "markets": markets
            }, f, indent=2, ensure_ascii=False)
        return filepath
    
    def save_discarded_market(
        self,
        market: Dict[str, Any],
        reason: str = "not_sports"
    ) -> None:
        """Append discarded market to JSONL file (debug mode).
        
        Args:
            market: Market that was filtered out
            reason: Why it was discarded
        """
        if not self.debug:
            return
        
        filepath = self.json_dir / "discarded_markets.jsonl"
        entry = {
            "saved_at": datetime.utcnow().isoformat(),
            "reason": reason,
            "market": market
        }
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    
    def save_orderbook(
        self,
        ticker: str,
        orderbook: Dict[str, Any]
    ) -> Path:
        """Save orderbook to JSON.
        
        Args:
            ticker: Market ticker
            orderbook: Orderbook data
            
        Returns:
            Path to saved file
        """
        # Create orderbooks subdirectory
        orderbooks_dir = self.json_dir / "orderbooks"
        orderbooks_dir.mkdir(parents=True, exist_ok=True)
        
        # Sanitize ticker for filename
        safe_ticker = ticker.replace("/", "_").replace("\\", "_")
        filepath = orderbooks_dir / f"{safe_ticker}.json"
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "ticker": ticker,
                "saved_at": datetime.utcnow().isoformat(),
                "orderbook": orderbook
            }, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def save_event(
        self,
        event: Dict[str, Any],
        filename: str = "events.json"
    ) -> Path:
        """Save event to JSON file (append mode).
        
        Args:
            event: Event dictionary
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        filepath = self.json_dir / filename
        
        # Load existing or create new
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {"saved_at": datetime.utcnow().isoformat(), "events": []}
        
        # Append event
        data["events"].append(event)
        data["count"] = len(data["events"])
        data["updated_at"] = datetime.utcnow().isoformat()
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def load_markets(self, filename: str = "sports_markets.json") -> List[Dict[str, Any]]:
        """Load markets from JSON file.
        
        Args:
            filename: Input filename
            
        Returns:
            List of markets
        """
        filepath = self.json_dir / filename
        if not filepath.exists():
            return []
        
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("markets", [])
    
    def save_raw_api_response(
        self,
        endpoint: str,
        response_data: Dict[str, Any],
        metadata: Optional[Dict] = None
    ) -> int:
        """Save raw API response to database.
        
        Args:
            endpoint: API endpoint path
            response_data: Raw response
            metadata: Additional metadata
            
        Returns:
            Snapshot ID
        """
        return save_raw_snapshot(
            self.conn,
            "kalshi",
            endpoint,
            response_data,
            self._current_run_id,
            metadata
        )
    
    def save_sports_filters(
        self,
        filters_response: Dict[str, Any],
        dynamic_keywords: set,
        filename: str = "sports_filters.json"
    ) -> Path:
        """Save sports filters response and extracted terms.
        
        Args:
            filters_response: Raw response from /search/structured/filters/sports
            dynamic_keywords: Set of dynamic keywords built from filters
            filename: Output filename for filters
            
        Returns:
            Path to saved file
        """
        # Save raw filters response
        filepath = self.json_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "saved_at": datetime.utcnow().isoformat(),
                "filters": filters_response
            }, f, indent=2, ensure_ascii=False)
        
        # Save extracted terms
        terms_filepath = self.json_dir / "sports_filter_terms.json"
        
        # Extract terms from filters
        sports = []
        leagues = []
        competitions = []
        
        filters = filters_response.get("filters", [])
        for filter_item in filters:
            filter_type = filter_item.get("type", "")
            for option in filter_item.get("options", []):
                name = option.get("name", "")
                if name:
                    if filter_type == "sport":
                        sports.append(name)
                    elif filter_type == "league":
                        leagues.append(name)
                    elif filter_type == "competition":
                        competitions.append(name)
        
        with open(terms_filepath, "w", encoding="utf-8") as f:
            json.dump({
                "saved_at": datetime.utcnow().isoformat(),
                "sports": sports,
                "leagues": leagues,
                "competitions": competitions,
                "dynamic_keywords": sorted(list(dynamic_keywords))[:100],  # Limit to first 100
                "total_keywords": len(dynamic_keywords)
            }, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def save_sports_events(
        self,
        events: List[Dict[str, Any]],
        filename: str = "sports_events.json"
    ) -> Path:
        """Save sports events grouped by event_ticker.
        
        Args:
            events: List of event objects with nested markets
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        filepath = self.json_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "saved_at": datetime.utcnow().isoformat(),
                "count": len(events),
                "events": events
            }, f, indent=2, ensure_ascii=False)
        return filepath
    
    def save_event_detail(
        self,
        event: Dict[str, Any],
        filename: str = "events_detail.json"
    ) -> Path:
        """Save individual event detail (append mode).
        
        Args:
            event: Event detail with markets
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        filepath = self.json_dir / filename
        
        # Load existing or create new
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except json.JSONDecodeError:
                    data = {"saved_at": datetime.utcnow().isoformat(), "events": {}}
        else:
            data = {"saved_at": datetime.utcnow().isoformat(), "events": {}}
        
        # Add/update event (keyed by event_ticker)
        event_ticker = event.get("event_ticker")
        if event_ticker:
            data["events"][event_ticker] = event
            data["count"] = len(data["events"])
            data["updated_at"] = datetime.utcnow().isoformat()
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def close(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
