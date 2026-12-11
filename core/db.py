"""Common database utilities for SQLite storage.

Provides standardized database access for all modules without interfering
with existing Polymarket database operations.
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


def get_db_path(data_dir: str = "data") -> Path:
    """Get the default database file path.
    
    Args:
        data_dir: Directory for data storage (default: 'data')
        
    Returns:
        Path to the SQLite database file
    """
    return Path(data_dir) / "unified_data.db"


def init_database(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """Initialize the SQLite database with common tables.
    
    Creates tables if they don't exist:
    - collector_runs: Track collector execution runs
    - normalized_events: Store normalized event data
    - normalized_markets: Store normalized market data
    - raw_snapshots: Store raw API responses for replay
    
    Args:
        db_path: Path to database file (default: data/unified_data.db)
        
    Returns:
        SQLite connection object
    """
    if db_path is None:
        db_path = get_db_path()
    else:
        db_path = Path(db_path)
    
    # Ensure directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    
    # Create tables
    _create_collector_runs_table(conn)
    _create_normalized_events_table(conn)
    _create_normalized_markets_table(conn)
    _create_raw_snapshots_table(conn)
    
    conn.commit()
    return conn


def _create_collector_runs_table(conn: sqlite3.Connection) -> None:
    """Create collector_runs table."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS collector_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            run_type TEXT NOT NULL,
            started_at TEXT NOT NULL,
            completed_at TEXT,
            events_collected INTEGER DEFAULT 0,
            markets_collected INTEGER DEFAULT 0,
            status TEXT DEFAULT 'running',
            error_message TEXT,
            metadata TEXT
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_collector_runs_source 
        ON collector_runs(source)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_collector_runs_started 
        ON collector_runs(started_at)
    """)


def _create_normalized_events_table(conn: sqlite3.Connection) -> None:
    """Create normalized_events table."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS normalized_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            event_id TEXT NOT NULL,
            event_ticker TEXT,
            title TEXT,
            sport TEXT,
            league TEXT,
            home_team TEXT,
            away_team TEXT,
            start_time TEXT,
            status TEXT,
            collected_at TEXT NOT NULL,
            run_id INTEGER,
            raw_json TEXT,
            UNIQUE(source, event_id, collected_at)
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_events_source 
        ON normalized_events(source)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_events_sport 
        ON normalized_events(sport)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_events_status 
        ON normalized_events(status)
    """)


def _create_normalized_markets_table(conn: sqlite3.Connection) -> None:
    """Create normalized_markets table."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS normalized_markets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            market_id TEXT NOT NULL,
            event_id TEXT,
            market_ticker TEXT,
            title TEXT,
            outcome_type TEXT,
            yes_bid REAL,
            yes_ask REAL,
            no_bid REAL,
            no_ask REAL,
            last_price REAL,
            volume REAL,
            liquidity REAL,
            close_time TEXT,
            collected_at TEXT NOT NULL,
            run_id INTEGER,
            raw_json TEXT,
            UNIQUE(source, market_id, collected_at)
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_markets_source 
        ON normalized_markets(source)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_markets_event 
        ON normalized_markets(event_id)
    """)


def _create_raw_snapshots_table(conn: sqlite3.Connection) -> None:
    """Create raw_snapshots table for storing API responses."""
    conn.execute("""
        CREATE TABLE IF NOT EXISTS raw_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            response_data TEXT NOT NULL,
            run_id INTEGER,
            metadata TEXT
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_snapshots_source 
        ON raw_snapshots(source)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_snapshots_fetched 
        ON raw_snapshots(fetched_at)
    """)


def start_collector_run(
    conn: sqlite3.Connection,
    source: str,
    run_type: str = "live",
    metadata: Optional[Dict[str, Any]] = None
) -> int:
    """Record the start of a collector run.
    
    Args:
        conn: Database connection
        source: Data source name (e.g., 'polymarket')
        run_type: Type of run (e.g., 'live', 'historical')
        metadata: Optional metadata dict
        
    Returns:
        Run ID for tracking
    """
    cursor = conn.execute(
        """
        INSERT INTO collector_runs (source, run_type, started_at, metadata)
        VALUES (?, ?, ?, ?)
        """,
        (
            source,
            run_type,
            datetime.utcnow().isoformat(),
            json.dumps(metadata) if metadata else None
        )
    )
    conn.commit()
    return cursor.lastrowid


def complete_collector_run(
    conn: sqlite3.Connection,
    run_id: int,
    events_collected: int = 0,
    markets_collected: int = 0,
    status: str = "success",
    error_message: Optional[str] = None
) -> None:
    """Mark a collector run as completed.
    
    Args:
        conn: Database connection
        run_id: Run ID from start_collector_run
        events_collected: Number of events collected
        markets_collected: Number of markets collected
        status: Final status ('success', 'error', 'partial')
        error_message: Error message if status is 'error'
    """
    conn.execute(
        """
        UPDATE collector_runs 
        SET completed_at = ?,
            events_collected = ?,
            markets_collected = ?,
            status = ?,
            error_message = ?
        WHERE id = ?
        """,
        (
            datetime.utcnow().isoformat(),
            events_collected,
            markets_collected,
            status,
            error_message,
            run_id
        )
    )
    conn.commit()


def save_raw_snapshot(
    conn: sqlite3.Connection,
    source: str,
    endpoint: str,
    response_data: Dict[str, Any],
    run_id: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> int:
    """Save a raw API response snapshot.
    
    Args:
        conn: Database connection
        source: Data source name
        endpoint: API endpoint URL or identifier
        response_data: Raw response data
        run_id: Optional collector run ID
        metadata: Optional additional metadata
        
    Returns:
        Snapshot ID
    """
    cursor = conn.execute(
        """
        INSERT INTO raw_snapshots (source, endpoint, fetched_at, response_data, run_id, metadata)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            source,
            endpoint,
            datetime.utcnow().isoformat(),
            json.dumps(response_data),
            run_id,
            json.dumps(metadata) if metadata else None
        )
    )
    conn.commit()
    return cursor.lastrowid
