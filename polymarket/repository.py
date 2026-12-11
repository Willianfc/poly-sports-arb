"""Polymarket data repository.

Handles storage and retrieval of Polymarket data in SQLite and JSON formats.
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.db import (
    complete_collector_run,
    init_database,
    save_raw_snapshot,
    start_collector_run,
)


class PolymarketRepository:
    """Repository for Polymarket data storage.
    
    Provides methods to save and load events, markets, and snapshots
    to both SQLite database and JSON files.
    """
    
    def __init__(
        self,
        db_path: Optional[Path] = None,
        json_dir: Optional[Path] = None
    ):
        """Initialize repository.
        
        Args:
            db_path: Path to SQLite database
            json_dir: Directory for JSON file storage
        """
        self.db_path = db_path
        self.json_dir = json_dir or Path("data") / "polymarket"
        self.json_dir.mkdir(parents=True, exist_ok=True)
        self._conn: Optional[sqlite3.Connection] = None
        self._current_run_id: Optional[int] = None
    
    @property
    def conn(self) -> sqlite3.Connection:
        """Get database connection (lazy initialization)."""
        if self._conn is None:
            self._conn = init_database(self.db_path)
        return self._conn
    
    def start_run(self, run_type: str = "live") -> int:
        """Start a new collector run.
        
        Args:
            run_type: Type of run
            
        Returns:
            Run ID
        """
        self._current_run_id = start_collector_run(
            self.conn, "polymarket", run_type
        )
        return self._current_run_id
    
    def complete_run(
        self,
        events_collected: int = 0,
        markets_collected: int = 0,
        status: str = "success",
        error_message: Optional[str] = None
    ) -> None:
        """Mark current run as completed."""
        if self._current_run_id:
            complete_collector_run(
                self.conn,
                self._current_run_id,
                events_collected,
                markets_collected,
                status,
                error_message
            )
    
    def save_events_json(
        self,
        events: List[Dict[str, Any]],
        filename: str = "events.json"
    ) -> Path:
        """Save events to JSON file.
        
        Args:
            events: List of events
            filename: Output filename
            
        Returns:
            Path to saved file
        """
        filepath = self.json_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(events, f, indent=2, ensure_ascii=False)
        return filepath
    
    def load_events_json(self, filename: str = "events.json") -> List[Dict[str, Any]]:
        """Load events from JSON file.
        
        Args:
            filename: Input filename
            
        Returns:
            List of events
        """
        filepath = self.json_dir / filename
        if not filepath.exists():
            return []
        
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def save_raw_snapshot(
        self,
        endpoint: str,
        response_data: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """Save raw API response.
        
        Args:
            endpoint: API endpoint
            response_data: Raw response
            metadata: Additional metadata
            
        Returns:
            Snapshot ID
        """
        return save_raw_snapshot(
            self.conn,
            "polymarket",
            endpoint,
            response_data,
            self._current_run_id,
            metadata
        )
    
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
