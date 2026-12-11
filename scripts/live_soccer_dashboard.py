"""Read-only dashboard for live sports events on Polymarket.

This script starts a small local HTTP server and renders a dashboard backed by
Polymarket Gamma API data. It does not use private keys, sign messages, place
orders, or send transactions.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GAMMA_API_URL = "https://gamma-api.polymarket.com"

SPORT_LABEL_KEYWORDS = {
    "NFL": ["americanfootball", "american football", "nfl", "super bowl"],
    "NCAAF": ["ncaaf", "cfb", "college football"],
    "NBA": ["nba", "basketball_nba"],
    "NCAAB": ["ncaab", "cbb", "college basketball", "basketball_ncaab"],
    "MLB": ["mlb", "baseball"],
    "NHL": ["nhl", "hockey"],
    "MMA": ["mma", "ufc", "fight"],
    "Cricket": ["cricket"],
    "Soccer": [
        "soccer",
        "football match",
        "premier league",
        "epl",
        "mls",
        "uefa",
        "fifa",
        "world cup",
        "champions league",
        "europa league",
        "conference league",
        "la liga",
        "laliga",
        "bundesliga",
        "serie a",
        "serie-a",
        "ligue 1",
        "ligue-1",
        "copa",
        "libertadores",
        "sudamericana",
        "campeonato",
        "brasileirao",
        "brazil-serie-a",
        "argentina primera",
        "primera division",
        "primera-divisin",
    ],
}


def parse_json_value(value: Any) -> Any:
    """Parse JSON strings returned by Gamma while preserving non-JSON values."""
    if not isinstance(value, str):
        return value

    value = value.strip()
    if not value:
        return value

    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def lower_join(values: Iterable[Any]) -> str:
    """Join nested values into one lower-case search string."""
    parts: List[str] = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, (list, tuple, set)):
            parts.append(lower_join(value))
        elif isinstance(value, dict):
            parts.append(lower_join(value.values()))
        else:
            parts.append(str(value))
    return " ".join(parts).lower()


def extract_series(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    series = event.get("series") or []
    return series if isinstance(series, list) else []


def extract_tags(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    tags = event.get("tags") or event.get("tag") or []
    return tags if isinstance(tags, list) else []


def event_search_text(event: Dict[str, Any]) -> str:
    series = extract_series(event)
    tags = extract_tags(event)
    return lower_join(
        [
            event.get("ticker"),
            event.get("slug"),
            event.get("title"),
            event.get("description"),
            event.get("category"),
            event.get("homeTeamName"),
            event.get("awayTeamName"),
            series,
            tags,
        ]
    )


def is_live_sports_event(event: Dict[str, Any]) -> bool:
    """Return True for active live sports events."""
    if not event.get("live", False):
        return False
    if event.get("ended", False):
        return False
    if event.get("active") is False:
        return False
    if event.get("closed") is True:
        return False
    return True


def detect_sport_label(event: Dict[str, Any]) -> str:
    text = event_search_text(event)
    for label, keywords in SPORT_LABEL_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return label

    for item in extract_series(event):
        if not isinstance(item, dict):
            continue
        ticker = item.get("ticker")
        title = item.get("title")
        if ticker:
            return str(ticker).upper()
        if title:
            return str(title)

    return "Sports"


def normalize_market(market: Dict[str, Any]) -> Dict[str, Any]:
    outcomes = parse_json_value(market.get("outcomes", []))
    prices = parse_json_value(market.get("outcomePrices", []))
    token_ids = parse_json_value(market.get("clobTokenIds", []))

    return {
        "id": market.get("id"),
        "question": market.get("question", ""),
        "groupItemTitle": market.get("groupItemTitle", ""),
        "outcomes": outcomes if isinstance(outcomes, list) else [],
        "outcomePrices": prices if isinstance(prices, list) else [],
        "bestBid": market.get("bestBid"),
        "bestAsk": market.get("bestAsk"),
        "lastTradePrice": market.get("lastTradePrice"),
        "spread": market.get("spread"),
        "volumeNum": market.get("volumeNum") or 0,
        "liquidityNum": market.get("liquidityNum") or 0,
        "acceptingOrders": bool(market.get("acceptingOrders", False)),
        "active": bool(market.get("active", False)),
        "closed": bool(market.get("closed", False)),
        "clobTokenIds": token_ids if isinstance(token_ids, list) else [],
    }


def summarize_event(event: Dict[str, Any]) -> Dict[str, Any]:
    markets = event.get("markets") or []
    markets = markets if isinstance(markets, list) else []
    normalized_markets = [normalize_market(market) for market in markets]
    tradable_markets = [
        market
        for market in normalized_markets
        if market["active"] and not market["closed"] and market["acceptingOrders"]
    ]
    series = extract_series(event)

    return {
        "id": event.get("id"),
        "ticker": event.get("ticker"),
        "slug": event.get("slug"),
        "title": event.get("title") or build_fallback_title(event),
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
        "series": [
            {
                "id": item.get("id"),
                "ticker": item.get("ticker"),
                "slug": item.get("slug"),
                "title": item.get("title"),
            }
            for item in series
            if isinstance(item, dict)
        ],
        "sportLabel": detect_sport_label(event),
        "marketCount": len(normalized_markets),
        "tradableMarketCount": len(tradable_markets),
        "markets": sorted(
            normalized_markets,
            key=lambda item: (not item["acceptingOrders"], -(item["liquidityNum"] or 0)),
        )[:8],
    }


def build_fallback_title(event: Dict[str, Any]) -> str:
    home = event.get("homeTeamName")
    away = event.get("awayTeamName")
    if home and away:
        return f"{home} vs {away}"
    return event.get("slug") or event.get("ticker") or f"Event {event.get('id', '')}".strip()


def fetch_sports_events(
    gamma_api_url: str,
    *,
    limit_per_page: int = 50,
    max_pages: int = 20,
    timeout: int = 15,
) -> List[Dict[str, Any]]:
    """Fetch sports events from Gamma using the same sports tag approach as the project."""
    url = f"{gamma_api_url.rstrip('/')}/events/pagination"
    headers = {
        "Accept": "application/json",
        "Origin": "https://polymarket.com",
        "User-Agent": "poly-sports-live-dashboard/1.0",
    }
    base_params = {
        "limit": limit_per_page,
        "active": "true",
        "archived": "false",
        "closed": "false",
        "tag_slug": "sports",
        "order": "volume",
        "ascending": "false",
    }

    events: List[Dict[str, Any]] = []
    seen_event_ids = set()
    cursor: Optional[str] = None

    for page in range(max_pages):
        params = dict(base_params)
        if cursor:
            params["cursor"] = cursor
        elif page:
            params["offset"] = page * limit_per_page

        response = requests.get(url, params=params, headers=headers, timeout=timeout)
        response.raise_for_status()
        payload = response.json()

        if isinstance(payload, list):
            page_events = payload
            cursor = None
            has_more = len(page_events) == limit_per_page
        elif isinstance(payload, dict):
            page_events = payload.get("data", [])
            cursor = payload.get("cursor") or payload.get("nextCursor")
            has_more = (
                bool(payload.get("hasMore"))
                or bool(cursor)
                or len(page_events) == limit_per_page
            )
        else:
            page_events = []
            has_more = False

        new_events = []
        for event in page_events:
            if not isinstance(event, dict):
                continue
            event_id = event.get("id") or event.get("slug") or event.get("ticker")
            if event_id in seen_event_ids:
                continue
            seen_event_ids.add(event_id)
            new_events.append(event)

        events.extend(new_events)
        if not has_more or not page_events:
            break
        if len(page_events) == limit_per_page and not new_events and not cursor:
            break

    return events


def get_live_sports_events(gamma_api_url: str, max_pages: int) -> Dict[str, Any]:
    started_at = time.monotonic()
    events = fetch_sports_events(gamma_api_url, max_pages=max_pages)
    live_events = [summarize_event(event) for event in events if is_live_sports_event(event)]
    live_events.sort(
        key=lambda item: (
            -(item.get("volume24hr") or 0),
            -(item.get("liquidity") or 0),
            item.get("title") or "",
        )
    )

    return {
        "ok": True,
        "source": gamma_api_url,
        "fetchedAt": datetime.now(timezone.utc).isoformat(),
        "elapsedMs": round((time.monotonic() - started_at) * 1000),
        "totalSportsEventsScanned": len(events),
        "liveSportsEvents": live_events,
        "liveSoccerEvents": live_events,
    }


def get_live_soccer_events(gamma_api_url: str, max_pages: int) -> Dict[str, Any]:
    """Backward-compatible alias for the original endpoint name."""
    return get_live_sports_events(gamma_api_url, max_pages)


def format_json_response(handler: BaseHTTPRequestHandler, payload: Dict[str, Any], status: int = 200) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def format_html_response(handler: BaseHTTPRequestHandler, body: str, status: int = 200) -> None:
    encoded = body.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(encoded)))
    handler.end_headers()
    handler.wfile.write(encoded)


def build_dashboard_html(refresh_seconds: int) -> str:
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Polymarket Esportes Ao Vivo</title>
  <style>
    :root {{
      --bg: #090d14;
      --surface: #111827;
      --surface-2: #172033;
      --surface-3: #0f1626;
      --ink: #eef2f7;
      --muted: #9aa4b2;
      --line: #263247;
      --accent: #34d399;
      --warn: #f59e0b;
      --danger: #fb7185;
      --blue: #60a5fa;
      --shadow: 0 16px 40px rgba(0, 0, 0, 0.35);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      letter-spacing: 0;
    }}
    header {{
      position: sticky;
      top: 0;
      z-index: 3;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      min-height: 72px;
      padding: 14px 24px;
      border-bottom: 1px solid var(--line);
      background: rgba(9, 13, 20, 0.94);
      backdrop-filter: blur(10px);
    }}
    h1 {{
      margin: 0;
      font-size: 22px;
      line-height: 1.2;
      font-weight: 720;
    }}
    main {{
      width: min(1380px, calc(100% - 32px));
      margin: 20px auto 48px;
    }}
    button, input {{
      font: inherit;
    }}
    .toolbar {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }}
    .search {{
      width: min(360px, 48vw);
      min-height: 38px;
      padding: 8px 11px;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: var(--surface);
      color: var(--ink);
    }}
    .search::placeholder {{ color: #727e91; }}
    .icon-button {{
      width: 38px;
      height: 38px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: var(--surface-2);
      color: var(--ink);
      cursor: pointer;
    }}
    .icon-button:hover {{ border-color: #43536d; background: #1d293d; }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .stat {{
      min-height: 78px;
      padding: 14px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--surface);
      box-shadow: var(--shadow);
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      line-height: 1.3;
      text-transform: uppercase;
      font-weight: 700;
    }}
    .value {{
      margin-top: 6px;
      font-size: 24px;
      line-height: 1.15;
      font-weight: 750;
      overflow-wrap: anywhere;
    }}
    .status-line {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 12px;
      color: var(--muted);
      font-size: 13px;
    }}
    .table-wrap {{
      overflow: auto;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--surface);
      box-shadow: var(--shadow);
    }}
    table {{
      width: 100%;
      min-width: 980px;
      border-collapse: collapse;
    }}
    th, td {{
      padding: 12px 14px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      vertical-align: top;
      font-size: 14px;
      line-height: 1.35;
    }}
    th {{
      position: sticky;
      top: 72px;
      z-index: 2;
      background: #1b2638;
      color: #c7d1df;
      font-size: 12px;
      text-transform: uppercase;
      font-weight: 780;
    }}
    tr:last-child td {{ border-bottom: 0; }}
    .event-title {{
      display: flex;
      flex-direction: column;
      gap: 5px;
      min-width: 240px;
      font-weight: 700;
    }}
    .subtle {{
      color: var(--muted);
      font-size: 12px;
      font-weight: 500;
      overflow-wrap: anywhere;
    }}
    .badge-row {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }}
    .badge {{
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: #1b2638;
      color: #d7deea;
      font-size: 12px;
      font-weight: 650;
      white-space: nowrap;
    }}
    .badge.live {{
      border-color: #2e8d68;
      background: rgba(16, 185, 129, 0.13);
      color: var(--accent);
    }}
    .badge.warn {{
      border-color: #8a5c18;
      background: rgba(245, 158, 11, 0.14);
      color: var(--warn);
    }}
    .markets {{
      display: grid;
      gap: 8px;
      min-width: 300px;
    }}
    .market {{
      padding: 9px;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: var(--surface-3);
    }}
    .market-head {{
      display: flex;
      justify-content: space-between;
      gap: 8px;
      font-size: 12px;
      font-weight: 700;
    }}
    .prices {{
      margin-top: 6px;
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }}
    .price {{
      padding: 2px 6px;
      border-radius: 5px;
      background: rgba(96, 165, 250, 0.15);
      color: #bfdbfe;
      font-size: 12px;
      font-weight: 650;
    }}
    .empty, .error {{
      padding: 36px 18px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--surface);
      text-align: center;
      color: var(--muted);
      box-shadow: var(--shadow);
    }}
    .error {{ color: var(--danger); }}
    @media (max-width: 760px) {{
      header {{
        align-items: stretch;
        flex-direction: column;
        padding: 14px 16px;
      }}
      main {{
        width: min(100% - 20px, 1380px);
        margin-top: 14px;
      }}
      .toolbar {{
        justify-content: stretch;
      }}
      .search {{
        width: calc(100% - 48px);
      }}
      .stats {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
      th {{ top: 130px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Polymarket Esportes Ao Vivo</h1>
    <div class="toolbar">
      <input id="search" class="search" type="search" placeholder="Filtrar por esporte, time, liga ou slug">
      <button id="refresh" class="icon-button" title="Atualizar agora" aria-label="Atualizar agora">⟳</button>
    </div>
  </header>
  <main>
    <section class="stats" aria-label="Resumo">
      <div class="stat">
        <div class="label">Eventos ao vivo</div>
        <div id="stat-events" class="value">-</div>
      </div>
      <div class="stat">
        <div class="label">Mercados</div>
        <div id="stat-markets" class="value">-</div>
      </div>
      <div class="stat">
        <div class="label">Aceitando ordens</div>
        <div id="stat-tradable" class="value">-</div>
      </div>
      <div class="stat">
        <div class="label">Escaneados</div>
        <div id="stat-scanned" class="value">-</div>
      </div>
    </section>
    <div class="status-line">
      <span id="status">Carregando...</span>
      <span id="source"></span>
    </div>
    <section id="content"></section>
  </main>
  <script>
    const refreshSeconds = {int(refresh_seconds)};
    let events = [];
    let loading = false;

    const money = new Intl.NumberFormat("en-US", {{
      style: "currency",
      currency: "USD",
      maximumFractionDigits: 0
    }});

    function fmtNumber(value) {{
      return new Intl.NumberFormat("en-US").format(Number(value || 0));
    }}

    function fmtMoney(value) {{
      return money.format(Number(value || 0));
    }}

    function fmtTime(value) {{
      if (!value) return "-";
      const parsed = new Date(value);
      if (Number.isNaN(parsed.getTime())) return value;
      return parsed.toLocaleString("pt-BR", {{
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit"
      }});
    }}

    function escapeHtml(value) {{
      return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
    }}

    function priceLabel(outcome, price) {{
      const numeric = Number(price);
      const formatted = Number.isFinite(numeric) ? numeric.toFixed(3) : escapeHtml(price ?? "-");
      return `<span class="price">${{escapeHtml(outcome || "Outcome")}} ${{formatted}}</span>`;
    }}

    function renderMarkets(markets) {{
      if (!markets || !markets.length) {{
        return `<span class="subtle">Sem mercados retornados</span>`;
      }}
      return `<div class="markets">${{markets.map((market) => {{
        const title = market.groupItemTitle || market.question || market.id;
        const pairs = (market.outcomes || []).map((outcome, index) => {{
          return priceLabel(outcome, (market.outcomePrices || [])[index]);
        }}).join("");
        const state = market.acceptingOrders ? "Aceitando" : "Fechado";
        const stateClass = market.acceptingOrders ? "live" : "warn";
        return `<div class="market">
          <div class="market-head">
            <span>${{escapeHtml(title)}}</span>
            <span class="badge ${{stateClass}}">${{state}}</span>
          </div>
          <div class="prices">${{pairs || "<span class='subtle'>Sem preços</span>"}}</div>
          <div class="subtle">Bid ${{escapeHtml(market.bestBid ?? "-")}} · Ask ${{escapeHtml(market.bestAsk ?? "-")}} · Spread ${{escapeHtml(market.spread ?? "-")}}</div>
        </div>`;
      }}).join("")}}</div>`;
    }}

    function eventText(event) {{
      return [
        event.title,
        event.slug,
        event.ticker,
        event.homeTeamName,
        event.awayTeamName,
        event.sportLabel,
        ...(event.series || []).map((item) => `${{item.title || ""}} ${{item.ticker || ""}} ${{item.slug || ""}}`)
      ].join(" ").toLowerCase();
    }}

    function render() {{
      const query = document.getElementById("search").value.trim().toLowerCase();
      const visible = query ? events.filter((event) => eventText(event).includes(query)) : events;
      const content = document.getElementById("content");

      if (!visible.length) {{
        content.innerHTML = `<div class="empty">Nenhum evento esportivo ao vivo encontrado agora.</div>`;
        return;
      }}

      content.innerHTML = `<div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Evento</th>
              <th>Status</th>
              <th>Liquidez</th>
              <th>Volume</th>
              <th>Mercados principais</th>
            </tr>
          </thead>
          <tbody>
            ${{visible.map((event) => {{
              const series = (event.series || []).map((item) => item.title || item.ticker || item.slug).filter(Boolean).slice(0, 3);
              return `<tr>
                <td>
                  <div class="event-title">
                    <span>${{escapeHtml(event.title)}}</span>
                    <span class="subtle">${{escapeHtml(event.slug || event.ticker || event.id)}}</span>
                    <div class="badge-row">
                      <span class="badge">${{escapeHtml(event.sportLabel || "Sports")}}</span>
                      ${{series.map((item) => `<span class="badge">${{escapeHtml(item)}}</span>`).join("")}}
                    </div>
                  </div>
                </td>
                <td>
                  <div class="badge-row">
                    <span class="badge live">Ao vivo</span>
                    ${{event.period ? `<span class="badge">${{escapeHtml(event.period)}}</span>` : ""}}
                    ${{event.elapsed ? `<span class="badge">${{escapeHtml(event.elapsed)}}</span>` : ""}}
                  </div>
                  <div class="subtle">${{escapeHtml(event.score || "")}}</div>
                  <div class="subtle">Início: ${{fmtTime(event.startTime)}}</div>
                </td>
                <td>${{fmtMoney(event.liquidity)}}<div class="subtle">${{fmtNumber(event.tradableMarketCount)}} / ${{fmtNumber(event.marketCount)}} tradáveis</div></td>
                <td>${{fmtMoney(event.volume)}}<div class="subtle">24h: ${{fmtMoney(event.volume24hr)}}</div></td>
                <td>${{renderMarkets(event.markets)}}</td>
              </tr>`;
            }}).join("")}}
          </tbody>
        </table>
      </div>`;
    }}

    function updateStats(data) {{
      const marketCount = events.reduce((sum, event) => sum + Number(event.marketCount || 0), 0);
      const tradableCount = events.reduce((sum, event) => sum + Number(event.tradableMarketCount || 0), 0);
      document.getElementById("stat-events").textContent = fmtNumber(events.length);
      document.getElementById("stat-markets").textContent = fmtNumber(marketCount);
      document.getElementById("stat-tradable").textContent = fmtNumber(tradableCount);
      document.getElementById("stat-scanned").textContent = fmtNumber(data.totalSportsEventsScanned || 0);
      document.getElementById("source").textContent = data.source || "";
      const fetched = data.fetchedAt ? new Date(data.fetchedAt).toLocaleTimeString("pt-BR") : "-";
      document.getElementById("status").textContent = `Atualizado ${{fetched}} · ${{data.elapsedMs || 0}} ms`;
    }}

    async function load() {{
      if (loading) return;
      loading = true;
      document.getElementById("refresh").disabled = true;
      try {{
        const response = await fetch("/api/live-sports", {{ cache: "no-store" }});
        const data = await response.json();
        if (!response.ok || !data.ok) {{
          throw new Error(data.error || `HTTP ${{response.status}}`);
        }}
        events = data.liveSportsEvents || data.liveSoccerEvents || [];
        updateStats(data);
        render();
      }} catch (error) {{
        document.getElementById("content").innerHTML = `<div class="error">${{escapeHtml(error.message)}}</div>`;
        document.getElementById("status").textContent = "Falha ao atualizar";
      }} finally {{
        loading = false;
        document.getElementById("refresh").disabled = false;
      }}
    }}

    document.getElementById("refresh").addEventListener("click", load);
    document.getElementById("search").addEventListener("input", render);
    load();
    setInterval(load, refreshSeconds * 1000);
  </script>
</body>
</html>"""


class DashboardHandler(BaseHTTPRequestHandler):
    gamma_api_url = DEFAULT_GAMMA_API_URL
    max_pages = 20
    refresh_seconds = 30

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in {"/", "/dashboard"}:
            format_html_response(self, build_dashboard_html(self.refresh_seconds))
            return

        if parsed.path in {"/api/live-sports", "/api/live-soccer"}:
            try:
                payload = get_live_sports_events(self.gamma_api_url, self.max_pages)
                format_json_response(self, payload)
            except Exception as exc:
                format_json_response(
                    self,
                    {
                        "ok": False,
                        "error": str(exc),
                        "fetchedAt": datetime.now(timezone.utc).isoformat(),
                    },
                    status=HTTPStatus.BAD_GATEWAY,
                )
            return

        format_json_response(
            self,
            {"ok": False, "error": "Not found"},
            status=HTTPStatus.NOT_FOUND,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Dashboard read-only de eventos esportivos ao vivo da Polymarket")
    parser.add_argument("--host", default="127.0.0.1", help="Host local do dashboard")
    parser.add_argument("--port", type=int, default=8765, help="Porta local do dashboard")
    parser.add_argument(
        "--refresh-seconds",
        type=int,
        default=30,
        help="Intervalo de atualização da página",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=20,
        help="Máximo de páginas Gamma a escanear por atualização",
    )
    parser.add_argument(
        "--gamma-api-url",
        default=None,
        help="URL base da Gamma API. Padrão: GAMMA_API_URL ou https://gamma-api.polymarket.com",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    args = parse_args()

    DashboardHandler.gamma_api_url = (
        args.gamma_api_url
        or os.getenv("GAMMA_API_URL")
        or DEFAULT_GAMMA_API_URL
    )
    DashboardHandler.max_pages = max(1, args.max_pages)
    DashboardHandler.refresh_seconds = max(5, args.refresh_seconds)

    server = ThreadingHTTPServer((args.host, args.port), DashboardHandler)
    url = f"http://{args.host}:{args.port}"
    print("Dashboard read-only iniciado.")
    print(f"URL: {url}")
    print(f"Gamma API: {DashboardHandler.gamma_api_url}")
    print("Pressione Ctrl+C para parar.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando dashboard...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
