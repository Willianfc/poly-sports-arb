"""Kalshi live data collector.

Provides high-level interface for collecting live sports markets from Kalshi.
"""

import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from core.logging_utils import get_logger, setup_logger

from .client import KalshiClient
from .filters import (
    is_sports_market,
    infer_sport,
    normalize_market,
    extract_prices_from_orderbook,
    is_active_market,
    normalize_team_names_from_title,
    build_dynamic_sports_keywords,
    extract_sports_filter_terms
)
from .repository import KalshiRepository


logger = get_logger(__name__)


class KalshiCollector:
    """High-level collector for Kalshi live sports data.
    
    Combines client, filters, and repository for streamlined data collection.
    """
    
    def __init__(
        self,
        client: KalshiClient = None,
        repository: KalshiRepository = None,
        use_demo: bool = None,
        debug: bool = False
    ):
        """Initialize collector.
        
        Args:
            client: Kalshi client instance
            repository: Repository instance
            use_demo: Force demo mode
            debug: Enable debug mode
        """
        self.client = client or KalshiClient(use_demo=use_demo)
        self.repository = repository or KalshiRepository(debug=debug)
        self.debug = debug
        
        # Stats
        self.stats = {
            "markets_analyzed": 0,
            "sports_found": 0,
            "orderbooks_collected": 0,
            "events_fetched": 0,
            "errors": 0
        }
    
    def collect_open_markets(
        self,
        max_pages: int = 10,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Collect all open markets from Kalshi.
        
        Args:
            max_pages: Maximum pages to fetch
            limit: Markets per page
            
        Returns:
            List of raw market dictionaries
        """
        logger.info(f"Fetching open markets (max {max_pages} pages)...")
        markets = list(self.client.iter_markets(
            status="open",
            limit=limit,
            max_pages=max_pages
        ))
        logger.info(f"Fetched {len(markets)} open markets")
        return markets
    
    def filter_sports_markets(
        self,
        markets: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Filter markets to keep only sports-related ones.
        
        Args:
            markets: List of market dictionaries
            
        Returns:
            Filtered list of sports markets
        """
        sports_markets = []
        
        for market in markets:
            self.stats["markets_analyzed"] += 1
            
            if is_sports_market(market):
                normalized = normalize_market(market)
                sports_markets.append(normalized)
                self.stats["sports_found"] += 1
                logger.debug(f"Sports market found: {normalized['ticker']} - {normalized['title']}")
            elif self.debug:
                self.repository.save_discarded_market(market, "not_sports")
        
        logger.info(f"Found {len(sports_markets)} sports markets out of {len(markets)}")
        return sports_markets
    
    def collect_orderbook(
        self,
        ticker: str
    ) -> Optional[Dict[str, Any]]:
        """Collect orderbook for a market.
        
        Args:
            ticker: Market ticker
            
        Returns:
            Orderbook data with extracted prices or None
        """
        try:
            orderbook = self.client.get_market_orderbook(ticker, depth=5)
            
            if not orderbook:
                return None
            
            # Extract and convert prices
            prices = extract_prices_from_orderbook(orderbook)
            
            self.stats["orderbooks_collected"] += 1
            
            return {
                "ticker": ticker,
                "raw_orderbook": orderbook,
                **prices
            }
            
        except Exception as e:
            logger.warning(f"Failed to fetch orderbook for {ticker}: {e}")
            self.stats["errors"] += 1
            return None
    
    def collect_event(
        self,
        event_ticker: str
    ) -> Optional[Dict[str, Any]]:
        """Collect event details.
        
        Args:
            event_ticker: Event ticker symbol
            
        Returns:
            Normalized event data or None
        """
        try:
            event_data = self.client.get_event(
                event_ticker,
                with_nested_markets=True
            )
            
            if not event_data or "event" not in event_data:
                return None
            
            event = event_data["event"]
            self.stats["events_fetched"] += 1
            
            return {
                "source": "kalshi",
                "event_id": event.get("ticker"),
                "title": event.get("title"),
                "description": event.get("description"),
                "category": event.get("category"),
                "status": event.get("status"),
                "start_time": event.get("start_time"),
                "close_time": event.get("close_time"),
                "settlement_time": event.get("settlement_time"),
                "series_ticker": event.get("series_ticker"),
                "markets_count": len(event.get("markets", [])),
                "raw_event": event,
            }
            
        except Exception as e:
            logger.warning(f"Failed to fetch event {event_ticker}: {e}")
            return None
    
    def enrich_market_with_orderbook(
        self,
        market: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Enrich market data with orderbook prices.
        
        Args:
            market: Normalized market dict
            
        Returns:
            Enriched market with prices
        """
        ticker = market.get("ticker")
        if not ticker:
            return market
        
        orderbook_data = self.collect_orderbook(ticker)
        
        if orderbook_data:
            market["yes_bid"] = orderbook_data.get("yes_bid")
            market["yes_ask"] = orderbook_data.get("yes_ask")
            market["no_bid"] = orderbook_data.get("no_bid")
            market["no_ask"] = orderbook_data.get("no_ask")
            market["orderbook"] = orderbook_data.get("raw_orderbook")
            
            # Save orderbook to repository
            self.repository.save_orderbook(ticker, orderbook_data["raw_orderbook"])
        
        return market
    
    def collect_once(
        self,
        max_pages: int = 10,
        limit: int = 100,
        with_orderbooks: bool = True,
        orderbook_sleep: float = 0.5,
        show_events: bool = True
    ) -> Dict[str, Any]:
        """Run a single collection cycle with event grouping.
        
        New flow:
        1. Get sports filters
        2. Build dynamic keywords
        3. Fetch open markets
        4. Filter sports markets
        5. Group by event_ticker
        6. Fetch event details
        7. Collect orderbooks (optional)
        
        Args:
            max_pages: Maximum pages to fetch
            limit: Markets per page
            with_orderbooks: Fetch orderbooks for sports markets
            orderbook_sleep: Seconds to sleep between orderbook calls
            show_events: Print event summary to console
            
        Returns:
            Collection result with grouped events
        """
        logger.info("=" * 60)
        logger.info("KALSHI SPORTS COLLECTION STARTED")
        logger.info("=" * 60)
        
        # Reset stats
        self.stats = {
            "markets_analyzed": 0,
            "sports_found": 0,
            "orderbooks_collected": 0,
            "events_fetched": 0,
            "errors": 0,
            "unique_event_tickers": 0,
            "events_with_details": 0
        }
        
        # Start run in repository
        run_id = self.repository.start_run("once")
        logger.info(f"Run ID: {run_id}")
        
        try:
            # Step A: Get sports filters and build dynamic keywords (optional)
            logger.info("\n[STEP A] Fetching sports filters...")
            sports_filters = self.client.get_sports_filters()
            
            if sports_filters:
                dynamic_keywords = build_dynamic_sports_keywords(sports_filters)
                self.repository.save_sports_filters(sports_filters, dynamic_keywords)
                filter_terms = extract_sports_filter_terms(sports_filters)
                logger.info(f"   Sports found: {len(filter_terms['sports'])}")
                logger.info(f"   Leagues found: {len(filter_terms['leagues'])}")
                logger.info(f"   Dynamic keywords: {len(dynamic_keywords)}")
            else:
                logger.warning("   Sports filters endpoint not available, using static keywords")
                from .filters import SPORTS_KEYWORDS
                dynamic_keywords = set(SPORTS_KEYWORDS)
                filter_terms = {"sports": [], "leagues": [], "competitions": [], "all_terms": set()}
            
            # Step B: Fetch all open markets
            logger.info(f"\n[STEP B] Fetching open markets (max {max_pages} pages)...")
            all_markets = list(self.client.iter_open_markets(
                limit=limit,
                max_pages=max_pages
            ))
            total_markets = len(all_markets)
            logger.info(f"   Total markets fetched: {total_markets}")
            
            if not all_markets:
                logger.warning("No markets found!")
                return {
                    "ok": True,
                    "source": "kalshi",
                    "base_url": self.client.base_url,
                    "markets_analyzed": 0,
                    "sports_markets_count": 0,
                    "unique_events": 0,
                    "events_with_details": 0,
                    "message": "No open markets found"
                }
            
            # Save raw markets
            self.repository.save_raw_markets(all_markets)
            
            # Step C: Filter sports markets using dynamic keywords
            logger.info(f"\n[STEP C] Filtering sports markets...")
            sports_markets = []
            for market in all_markets:
                self.stats["markets_analyzed"] += 1
                
                if is_sports_market(market, dynamic_keywords):
                    normalized = normalize_market(market)
                    sports_markets.append(normalized)
                    self.stats["sports_found"] += 1
                elif self.debug:
                    self.repository.save_discarded_market(market, "not_sports")
            
            logger.info(f"   Sports markets found: {len(sports_markets)}")
            
            # Step D: Group by event_ticker
            logger.info(f"\n[STEP D] Grouping markets by event_ticker...")
            events_grouped = {}
            for market in sports_markets:
                event_ticker = market.get("event_ticker")
                if not event_ticker:
                    continue
                
                if event_ticker not in events_grouped:
                    events_grouped[event_ticker] = {
                        "event_ticker": event_ticker,
                        "markets": [],
                        "sport": market.get("inferred_sport", "Unknown"),
                        "titles": set()
                    }
                
                events_grouped[event_ticker]["markets"].append(market)
                events_grouped[event_ticker]["titles"].add(market.get("title", ""))
            
            unique_events = len(events_grouped)
            self.stats["unique_event_tickers"] = unique_events
            logger.info(f"   Unique event tickers: {unique_events}")
            
            # Step E: Fetch event details
            logger.info(f"\n[STEP E] Fetching event details...")
            sports_events = []
            
            for event_ticker, event_data in events_grouped.items():
                try:
                    event_detail = self.client.get_event(
                        event_ticker,
                        with_nested_markets=True
                    )
                    
                    if event_detail and "event" in event_detail:
                        event = event_detail["event"]
                        self.stats["events_fetched"] += 1
                        
                        # Build event structure
                        event_obj = {
                            "event_ticker": event_ticker,
                            "title": event.get("title", "Unknown"),
                            "category": event.get("category", ""),
                            "sport": event_data["sport"],
                            "status": event.get("status", "unknown"),
                            "start_time": event.get("start_time"),
                            "close_time": event.get("close_time"),
                            "markets_count": len(event_data["markets"]),
                            "markets": [],
                            "raw_event": event
                        }
                        
                        # Get nested markets if available
                        nested_markets = event.get("markets", [])
                        if nested_markets:
                            for nm in nested_markets:
                                event_obj["markets"].append({
                                    "ticker": nm.get("ticker"),
                                    "title": nm.get("title"),
                                    "status": nm.get("status"),
                                    "yes_bid": None,
                                    "yes_ask": None,
                                    "no_bid": None,
                                    "no_ask": None,
                                    "volume": nm.get("volume"),
                                    "liquidity": nm.get("liquidity")
                                })
                        else:
                            # Use markets from our filter
                            for m in event_data["markets"]:
                                event_obj["markets"].append({
                                    "ticker": m.get("ticker"),
                                    "title": m.get("title"),
                                    "status": m.get("status"),
                                    "yes_bid": m.get("yes_bid"),
                                    "yes_ask": m.get("yes_ask"),
                                    "no_bid": m.get("no_bid"),
                                    "no_ask": m.get("no_ask"),
                                    "volume": m.get("volume"),
                                    "liquidity": m.get("liquidity")
                                })
                        
                        sports_events.append(event_obj)
                        self.stats["events_with_details"] += 1
                        
                        # Save individual event
                        self.repository.save_event_detail(event_obj)
                        
                except Exception as e:
                    logger.warning(f"Failed to fetch event {event_ticker}: {e}")
                    self.stats["errors"] += 1
                    continue
            
            logger.info(f"   Events with details: {self.stats['events_with_details']}")
            
            # Step F: Collect orderbooks (optional)
            if with_orderbooks and sports_events:
                logger.info(f"\n[STEP F] Collecting orderbooks...")
                orderbooks_collected = 0
                
                for event in sports_events:
                    for market in event.get("markets", []):
                        ticker = market.get("ticker")
                        if not ticker:
                            continue
                        
                        try:
                            orderbook_data = self.client.get_market_orderbook(ticker, depth=5)
                            if orderbook_data:
                                prices = extract_prices_from_orderbook(orderbook_data)
                                market["yes_bid"] = prices.get("yes_bid")
                                market["yes_ask"] = prices.get("yes_ask")
                                market["no_bid"] = prices.get("no_bid")
                                market["no_ask"] = prices.get("no_ask")
                                market["orderbook"] = orderbook_data
                                
                                self.repository.save_orderbook(ticker, orderbook_data)
                                orderbooks_collected += 1
                                
                                # Small sleep to avoid rate limiting
                                if orderbook_sleep > 0:
                                    time.sleep(orderbook_sleep)
                                    
                        except Exception as e:
                            logger.debug(f"Orderbook failed for {ticker}: {e}")
                            continue
                
                self.stats["orderbooks_collected"] = orderbooks_collected
                logger.info(f"   Orderbooks collected: {orderbooks_collected}")
            
            # Step G: Save results
            logger.info(f"\n[STEP G] Saving results...")
            self.repository.save_sports_events(sports_events)
            self.repository.save_sports_markets(sports_markets)
            
            # Complete run
            self.repository.complete_run(
                markets_collected=len(sports_markets),
                events_collected=self.stats["events_with_details"],
                status="success"
            )
            
            # Build result
            result = {
                "ok": True,
                "source": "kalshi",
                "base_url": self.client.base_url,
                "demo_mode": self.client.use_demo,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "markets_analyzed": self.stats["markets_analyzed"],
                "sports_markets_count": len(sports_markets),
                "unique_events": unique_events,
                "events_with_details": self.stats["events_with_details"],
                "orderbooks_collected": self.stats.get("orderbooks_collected", 0),
                "errors": self.stats["errors"],
                "sports_events": sports_events,
                "sports_markets": sports_markets,
                "files": {
                    "sports_filters": str(self.repository.json_dir / "sports_filters.json"),
                    "sports_filter_terms": str(self.repository.json_dir / "sports_filter_terms.json"),
                    "sports_events": str(self.repository.json_dir / "sports_events.json"),
                    "sports_markets": str(self.repository.json_dir / "sports_markets.json"),
                    "latest_markets_raw": str(self.repository.json_dir / "latest_markets_raw.json"),
                }
            }
            
            # Print summary if requested
            if show_events:
                print("\n" + "=" * 60)
                print("KALSHI SPORTS LIVE COLLECTOR")
                print("=" * 60)
                print(f"\nMercados abertos analisados: {self.stats['markets_analyzed']}")
                print(f"Mercados esportivos encontrados: {len(sports_markets)}")
                print(f"Eventos esportivos únicos: {unique_events}")
                print(f"Eventos detalhados buscados: {self.stats['events_with_details']}")
                print(f"Orderbooks coletados: {result['orderbooks_collected']}")
                
                if sports_events:
                    print(f"\nTop eventos:")
                    for i, event in enumerate(sports_events[:10], 1):
                        sport = event.get('sport', 'Unknown')
                        title = event.get('title', 'Unknown')[:40]
                        count = event.get('markets_count', 0)
                        print(f"{i:2d}. [{sport}] {title} — {count} mercados")
                    
                    if len(sports_events) > 10:
                        print(f"   ... e mais {len(sports_events) - 10} eventos")
                
                print(f"\nArquivos salvos:")
                for name, path in result["files"].items():
                    print(f"  - {name}: {path}")
                print("=" * 60)
            
            logger.info("=" * 60)
            logger.info("KALSHI COLLECTION COMPLETED")
            logger.info(f"Markets analyzed: {self.stats['markets_analyzed']}")
            logger.info(f"Sports markets: {len(sports_markets)}")
            logger.info(f"Unique events: {unique_events}")
            logger.info(f"Events with details: {self.stats['events_with_details']}")
            logger.info("=" * 60)
            
            return result
            
        except Exception as e:
            logger.error(f"Collection failed: {e}")
            import traceback
            traceback.print_exc()
            
            self.repository.complete_run(
                status="error",
                error_message=str(e)
            )
            raise
    
    def run_loop(
        self,
        poll_seconds: int = 30,
        max_pages: int = 10,
        with_orderbooks: bool = True
    ):
        """Run continuous collection loop.
        
        Args:
            poll_seconds: Seconds between collections
            max_pages: Maximum pages per collection
            with_orderbooks: Fetch orderbooks
        """
        logger.info(f"Starting continuous collection (poll: {poll_seconds}s)")
        
        try:
            while True:
                try:
                    self.collect_once(
                        max_pages=max_pages,
                        with_orderbooks=with_orderbooks
                    )
                    
                    logger.info(f"Sleeping for {poll_seconds} seconds...")
                    time.sleep(poll_seconds)
                    
                except Exception as e:
                    logger.error(f"Collection cycle failed: {e}")
                    time.sleep(5)  # Short sleep on error
                    
        except KeyboardInterrupt:
            logger.info("Collection stopped by user")
    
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
