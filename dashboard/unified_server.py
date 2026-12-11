"""Unified dashboard server.

Flask-based web server providing read-only dashboard for multi-source sports data.
"""

import argparse
import json
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from flask import Flask, jsonify, render_template_string, send_from_directory
from flask_cors import CORS

from .data_provider import DataProvider

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)

# Configuration
DEFAULT_PORT = 8770
DEFAULT_HOST = "127.0.0.1"
DEFAULT_REFRESH_SECONDS = 15
BETFAIR_MIN_INTERVAL = 40  # Minimum seconds for Betfair to avoid blocking

# Create Flask app
template_dir = Path(__file__).parent / "templates"
static_dir = Path(__file__).parent / "static"

app = Flask(__name__, template_folder=str(template_dir), static_folder=str(static_dir))
CORS(app)  # Enable CORS for all routes

# Global data provider instance
data_provider: Optional[DataProvider] = None


def get_data_provider() -> DataProvider:
    """Get or create data provider instance."""
    global data_provider
    if data_provider is None:
        data_provider = DataProvider()
    return data_provider


@app.route("/")
def index():
    """Serve the main dashboard HTML."""
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/health")
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "0.1.0"
    })


@app.route("/api/status")
def status():
    """Get status of all data sources."""
    try:
        provider = get_data_provider()
        status_data = provider.get_source_status()
        return jsonify(status_data)
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        return jsonify({
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500


@app.route("/api/data")
def get_all_data():
    """Get data from all sources."""
    try:
        provider = get_data_provider()
        all_data = provider.load_all_sources(force_reload=True)
        
        # Remove raw data to reduce response size
        for source_data in all_data.values():
            if "events" in source_data:
                for event in source_data["events"]:
                    event.pop("raw", None)
            if "markets" in source_data:
                for market in source_data["markets"]:
                    market.pop("raw", None)
        
        return jsonify(all_data)
    except Exception as e:
        logger.error(f"Error getting data: {e}")
        return jsonify({
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500


@app.route("/api/data/polymarket")
def get_polymarket_data():
    """Get Polymarket data."""
    try:
        provider = get_data_provider()
        data = provider.load_polymarket_data(force_reload=True)
        
        # Remove raw data
        for event in data.get("events", []):
            event.pop("raw", None)
        
        return jsonify(data)
    except Exception as e:
        logger.error(f"Error getting Polymarket data: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/data/kalshi")
def get_kalshi_data():
    """Get Kalshi data."""
    try:
        provider = get_data_provider()
        data = provider.load_kalshi_data(force_reload=True)
        
        # Remove raw data
        for market in data.get("markets", []):
            market.pop("raw", None)
        
        return jsonify(data)
    except Exception as e:
        logger.error(f"Error getting Kalshi data: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/data/betfair")
def get_betfair_data():
    """Get Betfair data."""
    try:
        provider = get_data_provider()
        data = provider.load_betfair_data(force_reload=True)
        
        # Remove raw data
        for event in data.get("events", []):
            event.pop("raw", None)
        
        return jsonify(data)
    except Exception as e:
        logger.error(f"Error getting Betfair data: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/open/<source>")
def open_collector_file(source):
    """Open collector Python file in default editor."""
    try:
        # Map source to file path
        file_map = {
            "polymarket": project_root / "scripts" / "run_polymarket_live.py",
            "kalshi": project_root / "scripts" / "run_kalshi_websocket.py",
            "betfair": project_root / "scripts" / "run_betfair_live.py",
        }
        
        if source not in file_map:
            return jsonify({"error": "Invalid source"}), 400
        
        filepath = file_map[source]
        
        if not filepath.exists():
            return jsonify({"error": f"File not found: {filepath}"}), 404
        
        # Open file in default editor (Windows)
        if sys.platform == "win32":
            os.startfile(str(filepath))
        elif sys.platform == "darwin":  # macOS
            subprocess.run(["open", str(filepath)])
        else:  # Linux
            subprocess.run(["xdg-open", str(filepath)])
        
        logger.info(f"Opened {filepath} in editor")
        return jsonify({"success": True, "file": str(filepath)})
    
    except Exception as e:
        logger.error(f"Error opening file: {e}")
        return jsonify({"error": str(e)}), 500


# HTML Template (embedded for simplicity)
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard Esportivo Multi-Fonte</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        :root {
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-tertiary: #21262d;
            --text-primary: #e6edf3;
            --text-secondary: #8b949e;
            --border-color: #30363d;
            --accent-blue: #58a6ff;
            --accent-green: #238636;
            --accent-yellow: #e3b341;
            --accent-red: #da3633;
            --accent-purple: #8957e5;
            --font-mono: 'SF Mono', Monaco, monospace;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
            min-height: 100vh;
        }
        
        /* Header */
        .header {
            background-color: var(--bg-secondary);
            border-bottom: 1px solid var(--border-color);
            padding: 1.5rem 2rem;
            position: sticky;
            top: 0;
            z-index: 100;
        }
        
        .header-content {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .header h1 {
            font-size: 1.5rem;
            font-weight: 600;
            margin-bottom: 0.25rem;
        }
        
        .header-subtitle {
            color: var(--text-secondary);
            font-size: 0.875rem;
        }
        
        .header-meta {
            display: flex;
            gap: 1.5rem;
            margin-top: 1rem;
            flex-wrap: wrap;
            align-items: center;
        }
        
        .meta-item {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.875rem;
            color: var(--text-secondary);
        }
        
        .meta-value {
            color: var(--text-primary);
            font-weight: 500;
        }
        
        .status-badge {
            padding: 0.25rem 0.75rem;
            border-radius: 12px;
            font-size: 0.75rem;
            font-weight: 500;
        }
        
        .status-ok {
            background-color: rgba(35, 134, 54, 0.2);
            color: var(--accent-green);
        }
        
        .status-warning {
            background-color: rgba(227, 179, 65, 0.2);
            color: var(--accent-yellow);
        }
        
        .status-error {
            background-color: rgba(218, 54, 51, 0.2);
            color: var(--accent-red);
        }
        
        /* Summary Cards */
        .summary-section {
            padding: 1.5rem 2rem;
            background-color: var(--bg-primary);
        }
        
        .summary-grid {
            max-width: 1400px;
            margin: 0 auto;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
        }
        
        .summary-card {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 1rem;
        }
        
        .summary-card-header {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 0.5rem;
            font-size: 0.875rem;
            color: var(--text-secondary);
        }
        
        .summary-card-value {
            font-size: 1.5rem;
            font-weight: 600;
        }
        
        .summary-card-subtitle {
            font-size: 0.75rem;
            color: var(--text-secondary);
            margin-top: 0.25rem;
        }
        
        .badge {
            padding: 0.125rem 0.5rem;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 500;
        }
        
        .badge-polymarket {
            background-color: rgba(88, 166, 255, 0.2);
            color: var(--accent-blue);
        }
        
        .badge-kalshi {
            background-color: rgba(137, 87, 229, 0.2);
            color: var(--accent-purple);
        }
        
        .badge-betfair {
            background-color: rgba(35, 134, 54, 0.2);
            color: var(--accent-green);
        }
        
        /* Filters */
        .filters-section {
            padding: 0 2rem 1rem;
            background-color: var(--bg-primary);
        }
        
        .filters-content {
            max-width: 1400px;
            margin: 0 auto;
            display: flex;
            gap: 1rem;
            flex-wrap: wrap;
            align-items: center;
        }
        
        .filter-input {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.5rem 0.75rem;
            color: var(--text-primary);
            font-size: 0.875rem;
            min-width: 200px;
        }
        
        .filter-input:focus {
            outline: none;
            border-color: var(--accent-blue);
        }
        
        .filter-select {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.5rem 0.75rem;
            color: var(--text-primary);
            font-size: 0.875rem;
            cursor: pointer;
        }
        
        .btn {
            background-color: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.5rem 1rem;
            color: var(--text-primary);
            font-size: 0.875rem;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .btn:hover {
            background-color: var(--border-color);
        }
        
        .btn-primary {
            background-color: var(--accent-blue);
            border-color: var(--accent-blue);
            color: white;
        }
        
        .btn-primary:hover {
            background-color: #79b8ff;
        }
        
        /* Main Content */
        .main-content {
            padding: 0 2rem 2rem;
        }
        
        .content-wrapper {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        /* Source Section */
        .source-section {
            margin-bottom: 2rem;
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            overflow: hidden;
        }
        
        .source-header {
            padding: 1rem 1.5rem;
            background-color: var(--bg-tertiary);
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 1rem;
        }
        
        .source-title {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }
        
        .source-title h2 {
            font-size: 1.125rem;
            font-weight: 600;
        }
        
        .source-meta {
            display: flex;
            align-items: center;
            gap: 1rem;
            font-size: 0.875rem;
            color: var(--text-secondary);
        }
        
        .source-warning {
            background-color: rgba(227, 179, 65, 0.1);
            border-left: 3px solid var(--accent-yellow);
            padding: 0.5rem 1rem;
            margin: 0.5rem 1.5rem;
            font-size: 0.875rem;
            color: var(--accent-yellow);
            border-radius: 0 4px 4px 0;
        }
        
        /* Data Table */
        .data-table-container {
            overflow-x: auto;
        }
        
        .data-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.875rem;
        }
        
        .data-table th {
            background-color: var(--bg-tertiary);
            padding: 0.75rem 1rem;
            text-align: left;
            font-weight: 500;
            color: var(--text-secondary);
            border-bottom: 1px solid var(--border-color);
            white-space: nowrap;
        }
        
        .data-table td {
            padding: 0.75rem 1rem;
            border-bottom: 1px solid var(--border-color);
            vertical-align: top;
        }
        
        .data-table tr:hover {
            background-color: rgba(48, 54, 61, 0.5);
        }
        
        .data-table tr:last-child td {
            border-bottom: none;
        }
        
        /* Cell Content */
        .cell-title {
            font-weight: 500;
            margin-bottom: 0.25rem;
        }
        
        .cell-subtitle {
            font-size: 0.75rem;
            color: var(--text-secondary);
        }
        
        .cell-badge {
            display: inline-block;
            padding: 0.125rem 0.5rem;
            border-radius: 4px;
            font-size: 0.75rem;
            margin-right: 0.25rem;
            margin-bottom: 0.25rem;
        }
        
        .cell-badge-sport {
            background-color: rgba(88, 166, 255, 0.15);
            color: var(--accent-blue);
        }
        
        .cell-badge-status {
            background-color: rgba(35, 134, 54, 0.15);
            color: var(--accent-green);
        }
        
        .cell-badge-status-live {
            background-color: rgba(227, 179, 65, 0.15);
            color: var(--accent-yellow);
        }
        
        .price-tag {
            font-family: var(--font-mono);
            font-size: 0.875rem;
        }
        
        .price-yes {
            color: var(--accent-green);
        }
        
        .price-no {
            color: var(--accent-red);
        }
        
        /* No Data State */
        .no-data {
            padding: 3rem 1.5rem;
            text-align: center;
            color: var(--text-secondary);
        }
        
        .no-data-icon {
            font-size: 3rem;
            margin-bottom: 1rem;
            opacity: 0.5;
        }
        
        .no-data-title {
            font-size: 1.125rem;
            margin-bottom: 0.5rem;
            color: var(--text-primary);
        }
        
        .no-data-hint {
            font-size: 0.875rem;
        }
        
        /* Loading State */
        .loading {
            padding: 3rem 1.5rem;
            text-align: center;
            color: var(--text-secondary);
        }
        
        .spinner {
            display: inline-block;
            width: 2rem;
            height: 2rem;
            border: 2px solid var(--border-color);
            border-top-color: var(--accent-blue);
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-bottom: 1rem;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        /* Responsive */
        @media (max-width: 768px) {
            .header, .summary-section, .filters-section, .main-content {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            
            .summary-grid {
                grid-template-columns: repeat(2, 1fr);
            }
            
            .source-header {
                flex-direction: column;
                align-items: flex-start;
            }
            
            .filters-content {
                flex-direction: column;
                align-items: stretch;
            }
            
            .filter-input, .filter-select, .btn {
                width: 100%;
            }
        }
        
        /* Scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: var(--bg-primary);
        }
        
        ::-webkit-scrollbar-thumb {
            background: var(--border-color);
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: var(--text-secondary);
        }
        
        /* Kanban View */
        .kanban-container {
            display: none;
            padding: 0 2rem 2rem;
        }
        
        .kanban-container.active {
            display: block;
        }
        
        .kanban-board {
            max-width: 100%;
            margin: 0;
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 1rem;
            overflow-x: auto;
        }
        
        .kanban-column {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            min-width: 250px;
        }
        
        .kanban-column-header {
            padding: 0.75rem 1rem;
            background-color: var(--bg-tertiary);
            border-bottom: 1px solid var(--border-color);
            border-radius: 8px 8px 0 0;
            font-weight: 600;
            font-size: 0.875rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .kanban-column-count {
            background-color: var(--border-color);
            color: var(--text-secondary);
            padding: 0.125rem 0.5rem;
            border-radius: 12px;
            font-size: 0.75rem;
        }
        
        .kanban-cards {
            padding: 0.5rem;
            min-height: 200px;
            max-height: calc(100vh - 400px);
            overflow-y: auto;
        }
        
        .kanban-card {
            background-color: var(--bg-primary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.75rem;
            margin-bottom: 0.5rem;
            cursor: pointer;
            transition: all 0.2s;
            font-size: 0.75rem;
        }
        
        .kanban-card:hover {
            border-color: var(--accent-blue);
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
        }
        
        .kanban-card-title {
            font-weight: 500;
            margin-bottom: 0.5rem;
            font-size: 0.8rem;
            line-height: 1.3;
        }
        
        .kanban-card-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 0.25rem;
            margin-bottom: 0.5rem;
        }
        
        .kanban-card-badge {
            padding: 0.125rem 0.375rem;
            border-radius: 3px;
            font-size: 0.65rem;
            font-weight: 500;
        }
        
        .kanban-card-price {
            display: flex;
            justify-content: space-between;
            margin-top: 0.5rem;
            padding-top: 0.5rem;
            border-top: 1px solid var(--border-color);
            font-family: var(--font-mono);
            font-size: 0.7rem;
        }
        
        /* Arbitrage Calculator */
        .arbitrage-banner {
            grid-column: 1 / -1;
            background: linear-gradient(135deg, var(--bg-tertiary) 0%, var(--bg-secondary) 100%);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.5rem 0.75rem;
            position: relative;
            order: 99;
        }
        
        .arbitrage-banner.profit {
            border-color: var(--accent-green);
            background: linear-gradient(135deg, rgba(35, 134, 54, 0.2) 0%, var(--bg-secondary) 100%);
        }
        
        .arbitrage-banner.no-profit {
            border-color: var(--accent-red);
            background: linear-gradient(135deg, rgba(218, 54, 51, 0.2) 0%, var(--bg-secondary) 100%);
        }
        
        .arbitrage-close {
            position: absolute;
            top: 0.25rem;
            right: 0.25rem;
            background: var(--bg-primary);
            border: 1px solid var(--border-color);
            border-radius: 3px;
            width: 18px;
            height: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            font-size: 0.7rem;
            transition: all 0.2s;
        }
        
        .arbitrage-close:hover {
            background: var(--accent-red);
            border-color: var(--accent-red);
            color: white;
        }
        
        .arbitrage-title {
            font-size: 0.7rem;
            font-weight: 600;
            color: var(--text-secondary);
            margin-bottom: 0.25rem;
            text-align: center;
        }
        
        .arbitrage-combos {
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }
        
        .arbitrage-combo-row {
            display: grid;
            grid-template-columns: 1fr 1fr auto;
            gap: 0.5rem;
            align-items: center;
            padding: 0.35rem 0.5rem;
            background: var(--bg-primary);
            border: 1px solid var(--border-color);
            border-radius: 4px;
            font-size: 0.7rem;
            font-family: var(--font-mono);
        }
        
        .arbitrage-combo-row.arb-positive {
            border-color: var(--accent-green);
            background: rgba(35, 134, 54, 0.12);
        }
        
        .arbitrage-combo-side {
            display: flex;
            justify-content: space-between;
            gap: 0.5rem;
        }
        
        .arbitrage-combo-side .side-label {
            color: var(--text-secondary);
        }
        
        .arbitrage-combo-result {
            font-weight: 700;
            min-width: 70px;
            text-align: right;
        }
        
        .arbitrage-combo-result.positive { color: var(--accent-green); }
        .arbitrage-combo-result.negative { color: var(--accent-red); }
        
        .arbitrage-profit.positive {
            color: var(--accent-green);
        }
        
        .arbitrage-profit.negative {
            color: var(--accent-red);
        }
        
        .arbitrage-details {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1rem;
            margin-top: 1rem;
            font-size: 0.75rem;
        }
        
        .arbitrage-bet {
            background-color: var(--bg-primary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.75rem;
        }
        
        .arbitrage-bet-label {
            color: var(--text-secondary);
            font-size: 0.7rem;
            margin-bottom: 0.25rem;
        }
        
        .arbitrage-bet-value {
            font-family: var(--font-mono);
            font-size: 0.9rem;
            font-weight: 600;
        }
        
        .table-container {
            display: block;
        }
        
        .table-container.hidden {
            display: none;
        }
        
        /* Kalshi View */
        .kalshi-container {
            display: none;
            padding: 0 2rem 2rem;
        }
        
        .kalshi-container.active {
            display: block;
        }
        
        .kalshi-sports-grid {
            max-width: 100%;
            margin: 0;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 1rem;
        }
        
        .kalshi-sport-section {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            overflow: hidden;
        }
        
        .kalshi-sport-header {
            padding: 1rem;
            background-color: var(--bg-tertiary);
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .kalshi-sport-title {
            font-weight: 600;
            font-size: 1rem;
        }
        
        .kalshi-event-list {
            max-height: 600px;
            overflow-y: auto;
        }
        
        .kalshi-event-card {
            padding: 0.75rem 1rem;
            border-bottom: 1px solid var(--border-color);
            transition: background 0.2s;
        }
        
        .kalshi-event-card:hover {
            background-color: var(--bg-primary);
        }
        
        .kalshi-event-card:last-child {
            border-bottom: none;
        }
        
        .kalshi-event-title {
            font-size: 0.875rem;
            font-weight: 500;
            margin-bottom: 0.25rem;
        }
        
        .kalshi-event-meta {
            font-size: 0.75rem;
            color: var(--text-secondary);
        }
        
        @media (max-width: 1200px) {
            .kanban-board {
                grid-template-columns: repeat(3, 1fr);
            }
        }
        
        @media (max-width: 768px) {
            .kanban-board {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <header class="header">
        <div class="header-content">
            <h1>📊 Dashboard Esportivo Multi-Fonte</h1>
            
            <div class="header-meta">
                <div class="meta-item">
                    <span>🕐</span>
                    <span id="current-time">-</span>
                </div>
                <div class="meta-item">
                    <span>📡</span>
                    Fontes ativas: <span class="meta-value" id="active-sources">-</span>/3
                </div>
                <div class="meta-item">
                    <span>📋</span>
                    Total de itens: <span class="meta-value" id="total-items">-</span>
                </div>
                <div class="meta-item">
                    <span id="refresh-indicator" style="opacity: 0.5;">🔄</span>
                    <span id="last-refresh">-</span>
                </div>
                <span id="overall-status" class="status-badge status-ok">Carregando...</span>
            </div>
        </div>
    </header>
    
    <section class="summary-section">
        <div class="summary-grid">
            <div class="summary-card">
                <div class="summary-card-header">
                    <span class="badge badge-polymarket">Polymarket</span>
                </div>
                <div class="summary-card-value" id="pm-count">-</div>
                <div class="summary-card-subtitle" id="pm-last-update">-</div>
            </div>
            <div class="summary-card">
                <div class="summary-card-header">
                    <span class="badge badge-kalshi">Kalshi</span>
                </div>
                <div class="summary-card-value" id="ks-count">-</div>
                <div class="summary-card-subtitle" id="ks-last-update">-</div>
            </div>
            <div class="summary-card">
                <div class="summary-card-header">
                    <span class="badge badge-betfair">Betfair</span>
                </div>
                <div class="summary-card-value" id="bf-count">-</div>
                <div class="summary-card-subtitle" id="bf-last-update">-</div>
            </div>
            <div class="summary-card">
                <div class="summary-card-header">
                    <span>⚡ Status</span>
                </div>
                <div class="summary-card-value" style="font-size: 1rem;" id="status-text">-</div>
                <div class="summary-card-subtitle">Próxima atualização em <span id="countdown">15</span>s</div>
            </div>
        </div>
    </section>
    
    <section class="filters-section">
        <div class="filters-content">
            <div style="display: flex; gap: 0.5rem; margin-right: 1rem;">
                <button class="btn btn-primary" id="view-table" onclick="switchView('table')">📊 Tabela</button>
                <button class="btn" id="view-kanban" onclick="switchView('kanban')">📋 Kanban</button>
                <button class="btn" id="view-kalshi" onclick="switchView('kalshi')">📈 Kalshi</button>
            </div>
            
            <input type="text" class="filter-input" id="search-input" placeholder="🔍 Buscar por título, time, esporte...">
            
            <select class="filter-select" id="source-filter">
                <option value="all">Todas as fontes</option>
                <option value="polymarket">Polymarket</option>
                <option value="kalshi">Kalshi</option>
                <option value="betfair">Betfair</option>
            </select>
            
            <select class="filter-select" id="sport-filter">
                <option value="all">Todos os esportes</option>
            </select>
            
            <select class="filter-select" id="status-filter">
                <option value="all">Todos os status</option>
                <option value="live">Ao vivo</option>
                <option value="active">Ativo</option>
                <option value="closed">Encerrado</option>
            </select>
            
            <button class="btn" id="clear-filters">Limpar filtros</button>
            <button class="btn btn-primary" id="refresh-now">🔄 Atualizar agora</button>
        </div>
    </section>
    
    <main class="main-content table-container" id="table-view">
        <div class="content-wrapper">
            <!-- Polymarket Section -->
            <div class="source-section" id="pm-section">
                <div class="source-header">
                    <div class="source-title">
                        <span style="font-size: 1.5rem;">🎯</span>
                        <h2>Polymarket</h2>
                        <span class="badge badge-polymarket">Prediction Market</span>
                    </div>
                    <div class="source-meta">
                        <span id="pm-meta-count">- eventos</span>
                        <span id="pm-meta-update">Atualizado: -</span>
                        <button class="btn" onclick="openCollectorFile('polymarket')" title="Abrir run_polymarket_live.py">📝 Editar</button>
                    </div>
                </div>
                <div id="pm-content">
                    <div class="loading">
                        <div class="spinner"></div>
                        <p>Carregando dados do Polymarket...</p>
                    </div>
                </div>
            </div>
            
            <!-- Kalshi Section -->
            <div class="source-section" id="ks-section">
                <div class="source-header">
                    <div class="source-title">
                        <span style="font-size: 1.5rem;">📈</span>
                        <h2>Kalshi</h2>
                        <span class="badge badge-kalshi">Event Contracts</span>
                    </div>
                    <div class="source-meta">
                        <span id="ks-meta-count">- mercados</span>
                        <span id="ks-meta-update">Atualizado: -</span>
                        <button class="btn" onclick="openCollectorFile('kalshi')" title="Abrir run_kalshi_websocket.py">📝 Editar</button>
                    </div>
                </div>
                <div id="ks-content">
                    <div class="loading">
                        <div class="spinner"></div>
                        <p>Carregando dados do Kalshi...</p>
                    </div>
                </div>
            </div>
            
            <!-- Betfair Section -->
            <div class="source-section" id="bf-section">
                <div class="source-header">
                    <div class="source-title">
                        <span style="font-size: 1.5rem;">⚽</span>
                        <h2>Betfair</h2>
                        <span class="badge badge-betfair">Sportsbook</span>
                    </div>
                    <div class="source-meta">
                        <span id="bf-meta-count">- eventos</span>
                        <span id="bf-meta-update">Atualizado: -</span>
                        <button class="btn" onclick="openCollectorFile('betfair')" title="Abrir run_betfair_live.py">📝 Editar</button>
                    </div>
                </div>
                <div class="source-warning">
                    ⚠️ Betfair atualiza no mínimo a cada 40s para evitar bloqueio da conexão.
                </div>
                <div id="bf-content">
                    <div class="loading">
                        <div class="spinner"></div>
                        <p>Carregando dados do Betfair...</p>
                    </div>
                </div>
            </div>
        </div>
    </main>
    
    <!-- Kanban View -->
    <div class="kanban-container" id="kanban-view">
        <div class="kanban-board">
            <!-- Polymarket Column -->
            <div class="kanban-column">
                <div class="kanban-column-header">
                    <span>🎯 Polymarket</span>
                    <span class="kanban-column-count" id="kanban-pm-count">0</span>
                </div>
                <div class="kanban-cards" id="kanban-pm-cards"></div>
            </div>
            
            <!-- Betfair Column -->
            <div class="kanban-column">
                <div class="kanban-column-header">
                    <span>⚽ Betfair</span>
                    <span class="kanban-column-count" id="kanban-bf-count">0</span>
                </div>
                <div class="kanban-cards" id="kanban-bf-cards"></div>
            </div>
            
            <!-- Arbitrage Calculator Banner -->
            <div class="arbitrage-banner" id="arbitrage-calculator" style="display: none;">
                <div class="arbitrage-close" onclick="clearArbitrage()" title="Limpar apostas">✕</div>
                <div class="arbitrage-title">🧮 Combinações de Arbitragem</div>
                <div class="arbitrage-combos" id="arbitrage-combos"></div>
            </div>
            
            <!-- Aposta A Column -->
            <div class="kanban-column">
                <div class="kanban-column-header">
                    <span>💰 Aposta A</span>
                    <span class="kanban-column-count" id="kanban-a-count">0</span>
                </div>
                <div class="kanban-cards" id="kanban-a-cards">
                    <div style="padding: 2rem; text-align: center; color: var(--text-secondary); font-size: 0.75rem;">
                        Arraste eventos aqui
                    </div>
                </div>
            </div>
            
            <!-- Aposta B Column -->
            <div class="kanban-column">
                <div class="kanban-column-header">
                    <span>💵 Aposta B</span>
                    <span class="kanban-column-count" id="kanban-b-count">0</span>
                </div>
                <div class="kanban-cards" id="kanban-b-cards">
                    <div style="padding: 2rem; text-align: center; color: var(--text-secondary); font-size: 0.75rem;">
                        Arraste eventos aqui
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Kalshi View -->
    <div class="kalshi-container" id="kalshi-view">
        <div class="kalshi-sports-grid" id="kalshi-sports-grid">
            <!-- Will be populated by JavaScript -->
        </div>
    </div>
    
    <script>
        // Configuration
        const REFRESH_SECONDS = 15;
        let countdown = REFRESH_SECONDS;
        let refreshTimer = null;
        let currentData = null;
        
        // Utility functions
        function formatNumber(num) {
            if (num === null || num === undefined) return '-';
            if (typeof num === 'string') num = parseFloat(num);
            if (isNaN(num)) return '-';
            if (num >= 1000000) return (num / 1000000).toFixed(2) + 'M';
            if (num >= 1000) return (num / 1000).toFixed(2) + 'K';
            return num.toFixed(2);
        }
        
        function formatPrice(price) {
            if (price === null || price === undefined) return '-';
            const num = parseFloat(price);
            if (isNaN(num)) return '-';
            return num.toFixed(3);
        }
        
        function formatTime(isoString) {
            if (!isoString) return '-';
            const date = new Date(isoString);
            return date.toLocaleString('pt-BR', {
                day: '2-digit',
                month: '2-digit',
                hour: '2-digit',
                minute: '2-digit'
            });
        }
        
        function formatTimeAgo(isoString) {
            if (!isoString) return '-';
            const date = new Date(isoString);
            const now = new Date();
            const diff = Math.floor((now - date) / 1000);
            
            if (diff < 60) return 'agora';
            if (diff < 3600) return `${Math.floor(diff / 60)}m atrás`;
            if (diff < 86400) return `${Math.floor(diff / 3600)}h atrás`;
            return `${Math.floor(diff / 86400)}d atrás`;
        }
        
        function updateCurrentTime() {
            const now = new Date();
            document.getElementById('current-time').textContent = now.toLocaleString('pt-BR');
        }
        
        // API functions
        async function fetchData() {
            try {
                document.getElementById('refresh-indicator').style.opacity = '1';
                
                const response = await fetch('/api/data');
                if (!response.ok) throw new Error('HTTP ' + response.status);
                
                const data = await response.json();
                currentData = data;
                
                updateDashboard(data);
                updateLastRefresh();
                
                document.getElementById('overall-status').textContent = '✅ Online';
                document.getElementById('overall-status').className = 'status-badge status-ok';
                
            } catch (error) {
                console.error('Error fetching data:', error);
                document.getElementById('overall-status').textContent = '❌ Erro';
                document.getElementById('overall-status').className = 'status-badge status-error';
            } finally {
                document.getElementById('refresh-indicator').style.opacity = '0.5';
            }
        }
        
        function updateLastRefresh() {
            const now = new Date();
            document.getElementById('last-refresh').textContent = formatTime(now.toISOString());
        }
        
        // Dashboard update functions
        function updateDashboard(data) {
            // Update summary
            const activeSources = Object.values(data).filter(s => s.status === 'ok' && s.count > 0).length;
            const totalItems = Object.values(data).reduce((sum, s) => sum + (s.count || 0), 0);
            
            document.getElementById('active-sources').textContent = activeSources;
            document.getElementById('total-items').textContent = totalItems;
            
            // Update source cards
            updatePolymarketCard(data.polymarket);
            updateKalshiCard(data.kalshi);
            updateBetfairCard(data.betfair);
            
            // Update source sections
            renderPolymarketSection(data.polymarket);
            renderKalshiSection(data.kalshi);
            renderBetfairSection(data.betfair);
            
            // Update status text
            const statuses = [];
            if (data.polymarket?.status === 'ok') statuses.push('PM');
            if (data.kalshi?.status === 'ok') statuses.push('KS');
            if (data.betfair?.status === 'ok') statuses.push('BF');
            document.getElementById('status-text').textContent = statuses.join(' • ') || 'Sem dados';
        }
        
        function updatePolymarketCard(data) {
            const count = data?.count || 0;
            const lastUpdate = data?.last_updated ? formatTimeAgo(data.last_updated) : 'Nunca';
            
            document.getElementById('pm-count').textContent = count;
            document.getElementById('pm-last-update').textContent = 'Atualizado: ' + lastUpdate;
            document.getElementById('pm-meta-count').textContent = count + ' eventos';
            document.getElementById('pm-meta-update').textContent = 'Atualizado: ' + lastUpdate;
        }
        
        function updateKalshiCard(data) {
            const count = data?.count || 0;
            const lastUpdate = data?.last_updated ? formatTimeAgo(data.last_updated) : 'Nunca';
            
            document.getElementById('ks-count').textContent = count;
            document.getElementById('ks-last-update').textContent = 'Atualizado: ' + lastUpdate;
            document.getElementById('ks-meta-count').textContent = count + ' mercados';
            document.getElementById('ks-meta-update').textContent = 'Atualizado: ' + lastUpdate;
        }
        
        function updateBetfairCard(data) {
            const count = data?.count || 0;
            const lastUpdate = data?.last_updated ? formatTimeAgo(data.last_updated) : 'Nunca';
            
            document.getElementById('bf-count').textContent = count;
            document.getElementById('bf-last-update').textContent = 'Atualizado: ' + lastUpdate;
            document.getElementById('bf-meta-count').textContent = count + ' eventos';
            document.getElementById('bf-meta-update').textContent = 'Atualizado: ' + lastUpdate;
        }
        
        // Section rendering functions
        function renderPolymarketSection(data) {
            const container = document.getElementById('pm-content');
            
            if (!data || data.status !== 'ok' || !data.events || data.events.length === 0) {
                container.innerHTML = `
                    <div class="no-data">
                        <div class="no-data-icon">📭</div>
                        <div class="no-data-title">Sem dados do Polymarket</div>
                        <div class="no-data-hint">
                            Execute: <code>python scripts/run_polymarket_live.py</code><br>
                            Arquivo esperado: <code>${data?.file_path || 'data/polymarket/live_events.json'}</code>
                        </div>
                    </div>
                `;
                return;
            }
            
            const events = filterData(data.events, 'polymarket');
            
            if (events.length === 0) {
                container.innerHTML = `
                    <div class="no-data">
                        <div class="no-data-icon">🔍</div>
                        <div class="no-data-title">Nenhum evento corresponde aos filtros</div>
                    </div>
                `;
                return;
            }
            
            let html = '<div class="data-table-container"><table class="data-table">';
            html += '<thead><tr>';
            html += '<th>Evento</th>';
            html += '<th>Esporte/Liga</th>';
            html += '<th>Mercado</th>';
            html += '<th>Preços</th>';
            html += '<th>Volume/Liquidez</th>';
            html += '<th>Status</th>';
            html += '</tr></thead><tbody>';
            
            events.forEach(event => {
                const markets = event.markets || [];
                const mainMarket = markets[0] || {};
                
                html += '<tr>';
                html += `<td>
                    <div class="cell-title">${escapeHtml(event.title)}</div>
                    <div class="cell-subtitle">${formatTime(event.start_time)}</div>
                    ${event.score ? `<div class="cell-subtitle">Placar: ${event.score}</div>` : ''}
                </td>`;
                html += `<td>
                    <span class="cell-badge cell-badge-sport">${event.sport || '-'}</span>
                    ${event.league !== '-' ? `<span class="cell-badge">${event.league}</span>` : ''}
                </td>`;
                html += `<td>
                    <div class="cell-title">${escapeHtml(mainMarket.question || '-')}</div>
                    <div class="cell-subtitle">${markets.length} mercados</div>
                </td>`;
                html += `<td>
                    <div class="price-tag">
                        <span class="price-yes">YES: ${formatPrice(mainMarket.yes_bid)}</span> / 
                        <span class="price-no">NO: ${formatPrice(mainMarket.no_bid)}</span>
                    </div>
                    <div class="cell-subtitle">Spread: ${formatPrice(mainMarket.spread)}</div>
                </td>`;
                html += `<td>
                    <div>${formatNumber(event.volume)}</div>
                    <div class="cell-subtitle">Liq: ${formatNumber(event.liquidity)}</div>
                </td>`;
                html += `<td>
                    <span class="cell-badge ${event.status === 'live' ? 'cell-badge-status-live' : 'cell-badge-status'}">${event.status || 'unknown'}</span>
                </td>`;
                html += '</tr>';
            });
            
            html += '</tbody></table></div>';
            container.innerHTML = html;
        }
        
        function renderKalshiSection(data) {
            const container = document.getElementById('ks-content');
            
            if (!data || data.status !== 'ok' || !data.markets || data.markets.length === 0) {
                container.innerHTML = `
                    <div class="no-data">
                        <div class="no-data-icon">📭</div>
                        <div class="no-data-title">Sem dados do Kalshi</div>
                        <div class="no-data-hint">
                            Execute: <code>python scripts/run_kalshi_websocket.py</code><br>
                            Arquivo esperado: <code>${data?.file_path || 'data/kalshi/live_sports_events.json'}</code>
                        </div>
                    </div>
                `;
                return;
            }
            
            const markets = filterData(data.markets, 'kalshi');
            
            if (markets.length === 0) {
                container.innerHTML = `
                    <div class="no-data">
                        <div class="no-data-icon">🔍</div>
                        <div class="no-data-title">Nenhum mercado corresponde aos filtros</div>
                    </div>
                `;
                return;
            }
            
            // Group markets by event_ticker
            const eventGroups = {};
            markets.forEach(market => {
                const eventTicker = market.event_ticker || market.ticker || 'unknown';
                if (!eventGroups[eventTicker]) {
                    eventGroups[eventTicker] = {
                        event_ticker: eventTicker,
                        title: market.title || eventTicker,
                        sport: market.sport || 'Unknown',
                        markets: [],
                        total_volume: 0
                    };
                }
                eventGroups[eventTicker].markets.push(market);
                eventGroups[eventTicker].total_volume += parseFloat(market.volume) || 0;
            });
            
            const events = Object.values(eventGroups);
            
            let html = '<div class="data-table-container"><table class="data-table">';
            html += '<thead><tr>';
            html += '<th>Evento</th>';
            html += '<th>Esporte</th>';
            html += '<th>Mercados</th>';
            html += '<th>Preços (primeiro mercado)</th>';
            html += '<th>Volume Total</th>';
            html += '<th>Fechamento</th>';
            html += '</tr></thead><tbody>';
            
            events.forEach(event => {
                const firstMarket = event.markets[0] || {};
                
                html += '<tr>';
                html += `<td>
                    <div class="cell-title">${escapeHtml(event.title)}</div>
                    <div class="cell-subtitle">${event.event_ticker}</div>
                </td>`;
                html += `<td>
                    <span class="cell-badge cell-badge-sport">${event.sport}</span>
                </td>`;
                html += `<td>
                    <div class="cell-title">${escapeHtml(firstMarket.subtitle || firstMarket.title || '-')}</div>
                    <div class="cell-subtitle">${event.markets.length} mercados</div>
                </td>`;
                html += `<td>
                    <div class="price-tag">
                        <span class="price-yes">YES: ${formatPrice(firstMarket.yes_bid)}</span> / 
                        <span class="price-no">${formatPrice(firstMarket.yes_ask)}</span>
                    </div>
                </td>`;
                html += `<td>
                    <div>${formatNumber(event.total_volume)}</div>
                    <div class="cell-subtitle">Liq: ${formatNumber(firstMarket.liquidity)}</div>
                </td>`;
                html += `<td>
                    <div class="cell-subtitle">${formatTime(firstMarket.close_time)}</div>
                </td>`;
                html += '</tr>';
            });
            
            html += '</tbody></table></div>';
            container.innerHTML = html;
        }
        
        function renderBetfairSection(data) {
            const container = document.getElementById('bf-content');
            
            if (!data || data.status !== 'ok' || !data.events || data.events.length === 0) {
                container.innerHTML = `
                    <div class="no-data">
                        <div class="no-data-icon">📭</div>
                        <div class="no-data-title">Sem dados do Betfair</div>
                        <div class="no-data-hint">
                            Execute: <code>python scripts/run_betfair_live.py</code><br>
                            Arquivo esperado: <code>${data?.file_path || 'data/betfair/live_events.json'}</code>
                        </div>
                    </div>
                `;
                return;
            }
            
            const events = filterData(data.events, 'betfair');
            
            if (events.length === 0) {
                container.innerHTML = `
                    <div class="no-data">
                        <div class="no-data-icon">🔍</div>
                        <div class="no-data-title">Nenhum evento corresponde aos filtros</div>
                    </div>
                `;
                return;
            }
            
            let html = '<div class="data-table-container"><table class="data-table">';
            html += '<thead><tr>';
            html += '<th>Evento</th>';
            html += '<th>Esporte</th>';
            html += '<th>Mercado</th>';
            html += '<th>Seleções</th>';
            html += '<th>Início</th>';
            html += '<th>Status</th>';
            html += '</tr></thead><tbody>';
            
            events.forEach(event => {
                const selections = event.selections || [];
                const selectionsHtml = selections.map(s => 
                    `<span class="cell-badge">${escapeHtml(s.name)}</span>`
                ).join('');
                
                html += '<tr>';
                html += `<td>
                    <div class="cell-title">${escapeHtml(event.name)}</div>
                    <div class="cell-subtitle">
                        ${event.home_team || '-'} vs ${event.away_team || '-'}
                    </div>
                </td>`;
                html += `<td>
                    <span class="cell-badge cell-badge-sport">${event.sport || 'Other'}</span>
                    ${event.competition ? `<span class="cell-badge">${event.competition}</span>` : ''}
                </td>`;
                html += `<td>
                    <div class="cell-title">${event.market_name || 'Match Odds'}</div>
                    <div class="cell-subtitle">Matched: ${formatNumber(event.total_matched)}</div>
                </td>`;
                html += `<td>${selectionsHtml || '-'}</td>`;
                html += `<td>
                    <div>${formatTime(event.start_time)}</div>
                </td>`;
                html += `<td>
                    <span class="cell-badge ${event.is_live ? 'cell-badge-status-live' : 'cell-badge-status'}">
                        ${event.is_live ? 'AO VIVO' : 'Aguardando'}
                    </span>
                </td>`;
                html += '</tr>';
            });
            
            html += '</tbody></table></div>';
            container.innerHTML = html;
        }
        
        // Filtering functions
        function filterData(items, source) {
            if (!items) return [];
            
            const searchTerm = document.getElementById('search-input').value.toLowerCase();
            const sourceFilter = document.getElementById('source-filter').value;
            const sportFilter = document.getElementById('sport-filter').value;
            const statusFilter = document.getElementById('status-filter').value;
            
            // If source filter is set and doesn't match, return empty
            if (sourceFilter !== 'all' && sourceFilter !== source) {
                return [];
            }
            
            return items.filter(item => {
                // Search filter
                if (searchTerm) {
                    const searchable = [
                        item.title || item.name || '',
                        item.sport || '',
                        item.home_team || '',
                        item.away_team || '',
                        item.ticker || '',
                    ].join(' ').toLowerCase();
                    if (!searchable.includes(searchTerm)) return false;
                }
                
                // Sport filter
                if (sportFilter !== 'all') {
                    const itemSport = (item.sport || 'Unknown').toLowerCase();
                    if (itemSport !== sportFilter.toLowerCase()) return false;
                }
                
                // Status filter
                if (statusFilter !== 'all') {
                    const itemStatus = (item.status || item.is_live ? 'live' : 'unknown').toLowerCase();
                    if (itemStatus !== statusFilter) return false;
                }
                
                return true;
            });
        }
        
        function updateSportFilterOptions() {
            const select = document.getElementById('sport-filter');
            const sports = new Set();
            
            if (currentData) {
                // Collect sports from all sources
                (currentData.polymarket?.events || []).forEach(e => e.sport && sports.add(e.sport));
                (currentData.kalshi?.markets || []).forEach(m => m.sport && sports.add(m.sport));
                (currentData.betfair?.events || []).forEach(e => e.sport && sports.add(e.sport));
            }
            
            // Clear existing options except first
            while (select.options.length > 1) {
                select.remove(1);
            }
            
            // Add sport options
            Array.from(sports).sort().forEach(sport => {
                const option = document.createElement('option');
                option.value = sport;
                option.textContent = sport;
                select.appendChild(option);
            });
        }
        
        function escapeHtml(text) {
            if (!text) return '';
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        
        // Open collector file in editor
        async function openCollectorFile(source) {
            try {
                const response = await fetch(`/api/open/${source}`);
                const data = await response.json();
                
                if (data.success) {
                    console.log(`Opened ${data.file} in editor`);
                } else {
                    console.error('Error opening file:', data.error);
                    alert(`Erro ao abrir arquivo: ${data.error}`);
                }
            } catch (error) {
                console.error('Error:', error);
                alert(`Erro: ${error.message}`);
            }
        }
        
        // Switch between views
        function switchView(view) {
            const tableView = document.getElementById('table-view');
            const kanbanView = document.getElementById('kanban-view');
            const kalshiView = document.getElementById('kalshi-view');
            const tableBtn = document.getElementById('view-table');
            const kanbanBtn = document.getElementById('view-kanban');
            const kalshiBtn = document.getElementById('view-kalshi');
            
            // Hide all views
            tableView.classList.add('hidden');
            kanbanView.classList.remove('active');
            kalshiView.classList.remove('active');
            
            // Remove all primary classes
            tableBtn.classList.remove('btn-primary');
            kanbanBtn.classList.remove('btn-primary');
            kalshiBtn.classList.remove('btn-primary');
            
            // Show selected view
            if (view === 'table') {
                tableView.classList.remove('hidden');
                tableBtn.classList.add('btn-primary');
            } else if (view === 'kanban') {
                kanbanView.classList.add('active');
                kanbanBtn.classList.add('btn-primary');
                if (currentData) populateKanban(currentData);
            } else if (view === 'kalshi') {
                kalshiView.classList.add('active');
                kalshiBtn.classList.add('btn-primary');
                if (currentData) populateKalshiView(currentData);
            }
            
            // Save view preference
            localStorage.setItem('dashboardView', view);
        }
        
        // Populate Kalshi view
        function populateKalshiView(data) {
            const container = document.getElementById('kalshi-sports-grid');
            container.innerHTML = '';
            
            const kalshiData = data.kalshi;
            if (!kalshiData || !kalshiData.markets || kalshiData.markets.length === 0) {
                container.innerHTML = '<div style="grid-column: 1/-1; text-align: center; padding: 3rem; color: var(--text-secondary);">Sem dados da Kalshi</div>';
                return;
            }
            
            // Group markets by sport
            const sportGroups = {};
            kalshiData.markets.forEach(market => {
                const sport = market.sport || 'Unknown';
                if (!sportGroups[sport]) {
                    sportGroups[sport] = [];
                }
                sportGroups[sport].push(market);
            });
            
            // Create section for each sport
            Object.keys(sportGroups).sort().forEach(sport => {
                const markets = sportGroups[sport];
                
                // Group by event
                const eventGroups = {};
                markets.forEach(market => {
                    const eventTicker = market.event_ticker || market.ticker || 'unknown';
                    if (!eventGroups[eventTicker]) {
                        eventGroups[eventTicker] = {
                            title: market.title || eventTicker,
                            markets: []
                        };
                    }
                    eventGroups[eventTicker].markets.push(market);
                });
                
                const events = Object.values(eventGroups);
                
                const section = document.createElement('div');
                section.className = 'kalshi-sport-section';
                
                section.innerHTML = `
                    <div class="kalshi-sport-header">
                        <div class="kalshi-sport-title">${sport}</div>
                        <span class="badge badge-kalshi">${events.length} eventos • ${markets.length} mercados</span>
                    </div>
                    <div class="kalshi-event-list">
                        ${events.map(event => {
                            // Get first market for additional info
                            const firstMarket = event.markets[0] || {};
                            const displayTitle = firstMarket.subtitle || event.title;
                            const isCodeTitle = event.title.startsWith('KX');
                            
                            return `
                            <div class="kalshi-event-card">
                                <div class="kalshi-event-title">${escapeHtml(displayTitle)}</div>
                                <div class="kalshi-event-meta">
                                    ${event.markets.length} mercado${event.markets.length > 1 ? 's' : ''}
                                    ${isCodeTitle ? ` • ${event.title}` : ''}
                                </div>
                            </div>
                        `}).join('')}
                    </div>
                `;
                
                container.appendChild(section);
            });
        }
        
        // Populate Kanban board
        function populateKanban(data) {
            // Clear existing cards
            document.getElementById('kanban-pm-cards').innerHTML = '';
            document.getElementById('kanban-bf-cards').innerHTML = '';
            
            // Polymarket cards
            const pmEvents = data.polymarket?.events || [];
            pmEvents.forEach(event => {
                const card = createKanbanCard(event, 'polymarket');
                document.getElementById('kanban-pm-cards').appendChild(card);
            });
            document.getElementById('kanban-pm-count').textContent = pmEvents.length;
            
            // Betfair cards
            const bfEvents = data.betfair?.events || [];
            bfEvents.forEach(event => {
                const card = createKanbanCard(event, 'betfair');
                document.getElementById('kanban-bf-cards').appendChild(card);
            });
            document.getElementById('kanban-bf-count').textContent = bfEvents.length;
        }
        
        // Create Kanban card
        function createKanbanCard(event, source) {
            const card = document.createElement('div');
            card.className = 'kanban-card';
            card.draggable = true;
            
            const badgeClass = source === 'polymarket' ? 'badge-polymarket' : 
                              source === 'betfair' ? 'badge-betfair' : 'badge-kalshi';
            
            // Extract odds
            let odd = null;
            let priceHtml = '';
            
            if (source === 'polymarket') {
                const market = event.markets?.[0] || {};
                const yesBid = parseFloat(market.yes_bid) || 0;
                odd = yesBid > 0 ? (1 / yesBid).toFixed(3) : null;
                priceHtml = `
                    <div class="kanban-card-price">
                        <span class="price-yes">YES: ${formatPrice(market.yes_bid)}</span>
                        <span class="price-no">NO: ${formatPrice(market.no_bid)}</span>
                    </div>
                `;
            } else if (source === 'betfair') {
                const selections = event.selections || [];
                const first = selections[0] || {};
                const second = selections[1] || {};
                const yesOdds = first.best_back_odds ? parseFloat(first.best_back_odds).toFixed(2) : '-';
                const noOdds = second.best_back_odds ? parseFloat(second.best_back_odds).toFixed(2) : '-';
                odd = first.best_back_odds ? parseFloat(first.best_back_odds).toFixed(2) : null;
                priceHtml = `
                    <div class="kanban-card-price">
                        <span class="price-yes">${escapeHtml(first.name || 'YES')}: ${yesOdds}</span>
                        <span class="price-no">${escapeHtml(second.name || 'NO')}: ${noOdds}</span>
                    </div>
                `;
            }
            
            card.innerHTML = `
                <div class="kanban-card-title">${escapeHtml(event.title || event.name)}</div>
                <div class="kanban-card-meta">
                    <span class="kanban-card-badge ${badgeClass}">${source}</span>
                    <span class="kanban-card-badge cell-badge-sport">${event.sport || 'Unknown'}</span>
                    ${event.status === 'live' || event.is_live ? '<span class="kanban-card-badge cell-badge-status-live">LIVE</span>' : ''}
                </div>
                ${priceHtml}
            `;
            
            // Store odd in card data
            card.dataset.odd = odd;
            card.dataset.source = source;
            card.dataset.eventData = JSON.stringify(event);
            
            // Drag and drop handlers
            card.addEventListener('dragstart', (e) => {
                e.dataTransfer.setData('text/html', card.innerHTML);
                e.dataTransfer.setData('odd', card.dataset.odd || '');
                e.dataTransfer.setData('source', card.dataset.source);
                e.dataTransfer.setData('eventData', card.dataset.eventData);
                e.dataTransfer.effectAllowed = 'move';
                card.style.opacity = '0.5';
            });
            
            card.addEventListener('dragend', (e) => {
                card.style.opacity = '1';
            });
            
            return card;
        }
        
        // Extract YES and NO odds from a card's event data
        function extractOdds(card) {
            const event = JSON.parse(card.dataset.eventData || '{}');
            const source = card.dataset.source;
            let yesOdd = null, noOdd = null;
            
            if (source === 'polymarket') {
                const market = event.markets?.[0] || {};
                const yesBid = parseFloat(market.yes_bid) || 0;
                const noBid = parseFloat(market.no_bid) || 0;
                if (yesBid > 0) yesOdd = 1 / yesBid;
                if (noBid > 0) noOdd = 1 / noBid;
            } else if (source === 'betfair') {
                const selections = event.selections || [];
                const first = selections[0] || {};
                const second = selections[1] || {};
                const backOddsFirst = parseFloat(first.best_back_odds);
                const backOddsSecond = parseFloat(second.best_back_odds);
                if (backOddsFirst > 0) yesOdd = backOddsFirst;
                if (backOddsSecond > 0) noOdd = backOddsSecond;
            }
            return { yesOdd, noOdd, source };
        }
        
        // Calculate all arbitrage combinations between two bets
        function calculateArbitrage() {
            const apostaACards = document.getElementById('kanban-a-cards').querySelectorAll('.kanban-card');
            const apostaBCards = document.getElementById('kanban-b-cards').querySelectorAll('.kanban-card');
            const banner = document.getElementById('arbitrage-calculator');
            const combosEl = document.getElementById('arbitrage-combos');
            
            if (apostaACards.length !== 1 || apostaBCards.length !== 1) {
                banner.style.display = 'none';
                return;
            }
            
            const oddsA = extractOdds(apostaACards[0]);
            const oddsB = extractOdds(apostaBCards[0]);
            
            // All 4 combinations: A-YES+B-YES, A-YES+B-NO, A-NO+B-YES, A-NO+B-NO
            const combos = [
                { labelA: 'A·YES', oddA: oddsA.yesOdd, labelB: 'B·YES', oddB: oddsB.yesOdd },
                { labelA: 'A·YES', oddA: oddsA.yesOdd, labelB: 'B·NO',  oddB: oddsB.noOdd  },
                { labelA: 'A·NO',  oddA: oddsA.noOdd,  labelB: 'B·YES', oddB: oddsB.yesOdd },
                { labelA: 'A·NO',  oddA: oddsA.noOdd,  labelB: 'B·NO',  oddB: oddsB.noOdd  }
            ];
            
            const rows = combos.map(c => {
                if (!c.oddA || !c.oddB) {
                    return `
                        <div class="arbitrage-combo-row">
                            <div class="arbitrage-combo-side"><span class="side-label">${c.labelA}</span><span>-</span></div>
                            <div class="arbitrage-combo-side"><span class="side-label">${c.labelB}</span><span>-</span></div>
                            <div class="arbitrage-combo-result">n/d</div>
                        </div>`;
                }
                const totalProb = 1 / c.oddA + 1 / c.oddB;
                const hasArb = totalProb < 1;
                const pct = ((1 - totalProb) * 100).toFixed(2);
                const resultClass = hasArb ? 'positive' : 'negative';
                const rowClass = hasArb ? 'arb-positive' : '';
                const resultText = hasArb ? `+${pct}%` : `${pct}%`;
                return `
                    <div class="arbitrage-combo-row ${rowClass}">
                        <div class="arbitrage-combo-side"><span class="side-label">${c.labelA}</span><span>${c.oddA.toFixed(2)}</span></div>
                        <div class="arbitrage-combo-side"><span class="side-label">${c.labelB}</span><span>${c.oddB.toFixed(2)}</span></div>
                        <div class="arbitrage-combo-result ${resultClass}">${resultText}</div>
                    </div>`;
            }).join('');
            
            combosEl.innerHTML = rows;
            
            const anyArb = combos.some(c => c.oddA && c.oddB && (1/c.oddA + 1/c.oddB) < 1);
            banner.style.display = 'block';
            banner.className = 'arbitrage-banner ' + (anyArb ? 'profit' : 'no-profit');
        }
        
        // Clear arbitrage calculation
        function clearArbitrage() {
            // Clear Aposta A
            const apostaA = document.getElementById('kanban-a-cards');
            apostaA.innerHTML = '<div style="padding: 2rem; text-align: center; color: var(--text-secondary); font-size: 0.75rem;">Arraste eventos aqui</div>';
            document.getElementById('kanban-a-count').textContent = '0';
            
            // Clear Aposta B
            const apostaB = document.getElementById('kanban-b-cards');
            apostaB.innerHTML = '<div style="padding: 2rem; text-align: center; color: var(--text-secondary); font-size: 0.75rem;">Arraste eventos aqui</div>';
            document.getElementById('kanban-b-count').textContent = '0';
            
            // Hide banner
            document.getElementById('arbitrage-calculator').style.display = 'none';
        }
        
        // Setup drag and drop for kanban columns
        function setupKanbanDragDrop() {
            const columns = ['kanban-a-cards', 'kanban-b-cards'];
            
            columns.forEach(columnId => {
                const column = document.getElementById(columnId);
                
                column.addEventListener('dragover', (e) => {
                    e.preventDefault();
                    e.dataTransfer.dropEffect = 'move';
                    column.style.backgroundColor = 'rgba(88, 166, 255, 0.1)';
                });
                
                column.addEventListener('dragleave', (e) => {
                    column.style.backgroundColor = '';
                });
                
                column.addEventListener('drop', (e) => {
                    e.preventDefault();
                    column.style.backgroundColor = '';
                    
                    // Only allow 1 card per column for Aposta A and B
                    if ((columnId === 'kanban-a-cards' || columnId === 'kanban-b-cards') && 
                        column.querySelectorAll('.kanban-card').length >= 1) {
                        alert('Apenas 1 evento por coluna de aposta!');
                        return;
                    }
                    
                    const card = document.createElement('div');
                    card.className = 'kanban-card';
                    card.draggable = true;
                    card.innerHTML = e.dataTransfer.getData('text/html');
                    
                    // Restore data attributes
                    card.dataset.odd = e.dataTransfer.getData('odd');
                    card.dataset.source = e.dataTransfer.getData('source');
                    card.dataset.eventData = e.dataTransfer.getData('eventData');
                    
                    // Remove placeholder if exists
                    const placeholder = column.querySelector('div[style*="padding: 2rem"]');
                    if (placeholder) placeholder.remove();
                    
                    column.appendChild(card);
                    
                    // Update count
                    const countId = columnId.replace('-cards', '-count');
                    const count = column.querySelectorAll('.kanban-card').length;
                    document.getElementById(countId).textContent = count;
                    
                    // Calculate arbitrage if both Aposta A and B have cards
                    if (columnId === 'kanban-a-cards' || columnId === 'kanban-b-cards') {
                        setTimeout(calculateArbitrage, 100);
                    }
                });
            });
        }
        
        // Event handlers
        function setupEventHandlers() {
            // Filter change handlers
            document.getElementById('search-input').addEventListener('input', () => {
                if (currentData) updateDashboard(currentData);
            });
            document.getElementById('source-filter').addEventListener('change', () => {
                if (currentData) updateDashboard(currentData);
            });
            document.getElementById('sport-filter').addEventListener('change', () => {
                if (currentData) updateDashboard(currentData);
            });
            document.getElementById('status-filter').addEventListener('change', () => {
                if (currentData) updateDashboard(currentData);
            });
            
            // Clear filters
            document.getElementById('clear-filters').addEventListener('click', () => {
                document.getElementById('search-input').value = '';
                document.getElementById('source-filter').value = 'all';
                document.getElementById('sport-filter').value = 'all';
                document.getElementById('status-filter').value = 'all';
                if (currentData) updateDashboard(currentData);
            });
            
            // Refresh now
            document.getElementById('refresh-now').addEventListener('click', () => {
                countdown = 0;
                fetchData();
            });
        }
        
        // Countdown timer
        function startCountdown() {
            setInterval(() => {
                countdown--;
                if (countdown <= 0) {
                    countdown = REFRESH_SECONDS;
                    fetchData();
                }
                document.getElementById('countdown').textContent = countdown;
            }, 1000);
        }
        
        // Initialize
        document.addEventListener('DOMContentLoaded', () => {
            updateCurrentTime();
            setInterval(updateCurrentTime, 1000);
            
            setupEventHandlers();
            setupKanbanDragDrop();
            
            // Restore saved view
            const savedView = localStorage.getItem('dashboardView') || 'table';
            switchView(savedView);
            
            fetchData().then(() => {
                updateSportFilterOptions();
            });
            startCountdown();
        });
    </script>
</body>
</html>
'''


def create_app(data_dir: Optional[Path] = None) -> Flask:
    """Create Flask application instance.
    
    Args:
        data_dir: Root data directory
        
    Returns:
        Configured Flask app
    """
    global data_provider
    data_provider = DataProvider(data_dir)
    
    logger.info("Flask app created with data provider")
    return app


def run_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    data_dir: Optional[Path] = None,
    debug: bool = False
) -> None:
    """Run the unified dashboard server.
    
    Args:
        host: Host to bind to
        port: Port to listen on
        data_dir: Root data directory
        debug: Enable Flask debug mode
    """
    # Validate Betfair minimum interval
    refresh_env = os.environ.get("UNIFIED_DASHBOARD_REFRESH_SECONDS", str(DEFAULT_REFRESH_SECONDS))
    try:
        refresh_seconds = int(refresh_env)
    except ValueError:
        refresh_seconds = DEFAULT_REFRESH_SECONDS
    
    if refresh_seconds < BETFAIR_MIN_INTERVAL:
        logger.warning(
            f"⚠️  ATENÇÃO: Refresh interval ({refresh_seconds}s) está abaixo do mínimo "
            f"recomendado para Betfair ({BETFAIR_MIN_INTERVAL}s)."
        )
        logger.warning(f"   Usando intervalo seguro de {BETFAIR_MIN_INTERVAL}s para evitar bloqueio.")
        os.environ["UNIFIED_DASHBOARD_REFRESH_SECONDS"] = str(BETFAIR_MIN_INTERVAL)
    
    # Create app
    create_app(data_dir)
    
    logger.info("=" * 60)
    logger.info("DASHBOARD UNIFICADO - READ-ONLY")
    logger.info("=" * 60)
    logger.info(f"URL: http://{host}:{port}")
    logger.info(f"Data directory: {data_provider.data_dir}")
    logger.info(f"Refresh interval: {refresh_seconds}s (mínimo Betfair: {BETFAIR_MIN_INTERVAL}s)")
    logger.info("=" * 60)
    logger.info("Endpoints:")
    logger.info(f"  - http://{host}:{port}/           (Dashboard)")
    logger.info(f"  - http://{host}:{port}/api/health (Health check)")
    logger.info(f"  - http://{host}:{port}/api/status (Source status)")
    logger.info(f"  - http://{host}:{port}/api/data   (All data)")
    logger.info("=" * 60)
    
    # Run server
    app.run(host=host, port=port, debug=debug, use_reloader=False)


def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Dashboard Unificado Read-Only para dados esportivos multi-fonte"
    )
    parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=f"Host para bind (default: {DEFAULT_HOST})"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Porta para listen (default: {DEFAULT_PORT})"
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Diretório de dados (default: project_root/data)"
    )
    parser.add_argument(
        "--refresh-seconds",
        type=int,
        default=DEFAULT_REFRESH_SECONDS,
        help=f"Segundos entre atualizações (default: {DEFAULT_REFRESH_SECONDS})"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable Flask debug mode"
    )
    
    args = parser.parse_args()
    
    # Set environment variable for refresh seconds
    os.environ["UNIFIED_DASHBOARD_REFRESH_SECONDS"] = str(args.refresh_seconds)
    
    # Enforce Betfair minimum
    if args.refresh_seconds < BETFAIR_MIN_INTERVAL:
        print(f"⚠️  AVISO: Intervalo de {args.refresh_seconds}s é menor que o mínimo recomendado para Betfair ({BETFAIR_MIN_INTERVAL}s)")
        print(f"   O dashboard ajustará automaticamente para {BETFAIR_MIN_INTERVAL}s")
    
    try:
        run_server(
            host=args.host,
            port=args.port,
            data_dir=args.data_dir,
            debug=args.debug
        )
    except KeyboardInterrupt:
        logger.info("\n⚠️  Dashboard interrompido pelo usuário")
        sys.exit(0)


if __name__ == "__main__":
    main()
