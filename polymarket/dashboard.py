"""Polymarket live sports dashboard.

HTTP server that displays live sports events from Polymarket.
Adapted from the original live_soccer_dashboard.py with cleaner structure.
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from dotenv import load_dotenv

from core.config import config
from core.logging_utils import setup_logger

from .collector import PolymarketCollector


logger = setup_logger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def build_dashboard_html(refresh_seconds: int) -> str:
    """Build the HTML dashboard page.
    
    Args:
        refresh_seconds: Auto-refresh interval
        
    Returns:
        HTML string
    """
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
      <button id="refresh" class="icon-button" title="Atualizar agora" aria-label="Atualizar agora">&#x27F3;</button>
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
    const refreshSeconds = {refresh_seconds};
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
          <div class="prices">${{pairs || "<span class='subtle'>Sem pre\u00e7os</span>"}}</div>
          <div class="subtle">Bid ${{escapeHtml(market.bestBid ?? "-")}} \u00b7 Ask ${{escapeHtml(market.bestAsk ?? "-")}} \u00b7 Spread ${{escapeHtml(market.spread ?? "-")}}</div>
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
                  <div class="subtle">In\u00edcio: ${{fmtTime(event.startTime)}}</div>
                </td>
                <td>${{fmtMoney(event.liquidity)}}<div class="subtle">${{fmtNumber(event.tradableMarketCount)}} / ${{fmtNumber(event.marketCount)}} trad\u00e1veis</div></td>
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
      document.getElementById("stat-scanned").textContent = fmtNumber(data.total_scanned || 0);
      document.getElementById("source").textContent = "Polymarket Gamma API";
      const fetched = data.fetched_at ? new Date(data.fetched_at).toLocaleTimeString("pt-BR") : "-";
      document.getElementById("status").textContent = `Atualizado ${{fetched}} \u00b7 ${{data.elapsed_ms || 0}} ms`;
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
        events = data.live_events || [];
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
    """HTTP request handler for the dashboard."""
    
    collector: PolymarketCollector = None
    refresh_seconds: int = 30
    
    def log_message(self, fmt: str, *args: Any) -> None:
        """Log HTTP requests."""
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))
    
    def do_GET(self) -> None:
        """Handle GET requests."""
        parsed = urlparse(self.path)
        
        # Dashboard HTML page
        if parsed.path in {"/", "/dashboard"}:
            self._send_html(build_dashboard_html(self.refresh_seconds))
            return
        
        # API endpoint for live sports data
        if parsed.path in {"/api/live-sports", "/api/live-soccer"}:
            try:
                if self.collector is None:
                    self.collector = PolymarketCollector()
                
                result = self.collector.collect_live_events(
                    save_raw=True,
                    save_json=True
                )
                self._send_json(result)
            except Exception as exc:
                logger.error(f"API error: {exc}")
                self._send_json(
                    {
                        "ok": False,
                        "error": str(exc),
                        "fetched_at": datetime.now(timezone.utc).isoformat(),
                    },
                    status=HTTPStatus.BAD_GATEWAY
                )
            return
        
        # Not found
        self._send_json(
            {"ok": False, "error": "Not found"},
            status=HTTPStatus.NOT_FOUND
        )
    
    def _send_json(self, data: Dict[str, Any], status: int = 200) -> None:
        """Send JSON response."""
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    
    def _send_html(self, html: str, status: int = 200) -> None:
        """Send HTML response."""
        encoded = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Dashboard read-only de eventos esportivos ao vivo da Polymarket"
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host local do dashboard (default: 127.0.0.1)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Porta local do dashboard (default: 8765)"
    )
    parser.add_argument(
        "--refresh-seconds",
        type=int,
        default=30,
        help="Intervalo de atualiza\u00e7\u00e3o da p\u00e1gina (default: 30)"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=20,
        help="M\u00e1ximo de p\u00e1ginas Gamma a escanear por atualiza\u00e7\u00e3o"
    )
    return parser.parse_args()


def main() -> None:
    """Main entry point for the dashboard."""
    load_dotenv(PROJECT_ROOT / ".env")
    args = parse_args()
    
    DashboardHandler.refresh_seconds = max(5, args.refresh_seconds)
    
    server = ThreadingHTTPServer((args.host, args.port), DashboardHandler)
    url = f"http://{args.host}:{args.port}"
    
    print("Dashboard read-only iniciado.")
    print(f"URL: {url}")
    print(f"Gamma API: {config.GAMMA_API_URL}")
    print("Pressione Ctrl+C para parar.")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando dashboard...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
