# Modules Guide

Guia de uso dos módulos do projeto.

## Quick Start

### Rodar Polymarket

```bash
# Novo comando (recomendado)
python scripts/run_polymarket_live.py

# Antigo comando (mantido para compatibilidade)
python scripts/live_soccer_dashboard.py
```

Acesse: http://127.0.0.1:8765

### Rodar Kalshi

```bash
# Coleta única
python scripts/run_kalshi_live.py --once

# Com mais páginas
python scripts/run_kalshi_live.py --once --max-pages 20

# Modo demo
python scripts/run_kalshi_live.py --once --demo

# Sem orderbooks (mais rápido)
python scripts/run_kalshi_live.py --once --no-orderbooks
```

Coleta mercados esportivos da Kalshi. **Nota:** Kalshi é principalmente política/financeira;
esportes podem ser raros dependendo do calendário.

### Rodar Betfair

```bash
python scripts/run_betfair_live.py
```

Coleta jogos de futebol ao vivo da Betfair Brasil.

### Rodar Todos

```bash
python scripts/run_all_collectors.py
```

Executa todos os coletores em sequência.

---

## core/

### Uso Básico

```python
from core.config import config
from core.models import NormalizedEvent, NormalizedMarket
from core.db import init_database, start_collector_run
from core.http_client import HTTPClient
from core.normalizer import american_to_probability
from core.logging_utils import setup_logger

# Configuração
print(config.GAMMA_API_URL)

# Database
conn = init_database()

# HTTP Client
with HTTPClient(base_url="https://api.example.com") as client:
    response = client.get("/endpoint")
```

---

## polymarket/

### Uso como Módulo

```python
from polymarket import PolymarketCollector

with PolymarketCollector() as collector:
    result = collector.collect_live_events()
    
    for event in result['live_events']:
        print(f"{event['title']} - {event['sportLabel']}")
        for market in event['markets']:
            print(f"  {market['question']}")
```

### Uso do Cliente

```python
from polymarket.client import PolymarketClient

with PolymarketClient() as client:
    events = client.fetch_sports_events(max_pages=5)
    for event in events:
        print(event.get('title'))
```

### Dashboard

```python
from polymarket.dashboard import main

# Ou via linha de comando
# python -m polymarket.dashboard --port 8080
```

---

## kalshi/

### Uso como Módulo

```python
from kalshi import KalshiCollector

with KalshiCollector() as collector:
    result = collector.collect_once(max_pages=5)
    
    print(f"Markets analyzed: {result['markets_analyzed']}")
    print(f"Sports markets: {result['sports_markets_count']}")
    
    for market in result['sports_markets'][:10]:
        print(f"- {market['title']} ({market.get('inferred_sport', 'Unknown')})")
```

### Uso do Cliente

```python
from kalshi.client import KalshiClient

with KalshiClient() as client:
    # List markets
    response = client.list_markets(status="open", limit=100)
    for market in response.get("markets", []):
        print(market.get("ticker"), market.get("title"))
    
    # Get orderbook
    orderbook = client.get_market_orderbook("KXNASDAQCLOSE-2024-01-15")
    print(orderbook)
```

---

## betfair/

### Uso como Módulo

```python
from betfair import BetfairCollector

with BetfairCollector() as collector:
    result = collector.collect_live_events()
    
    print(f"Events collected: {result['total_events']}")
    
    for event in result['events'][:5]:
        print(f"- {event['event_name']} ({event['home_team']} vs {event['away_team']})")
```

### Uso do Cliente

```python
from betfair.client import BetfairClient

with BetfairClient() as client:
    # Test connection
    if client.test_connection():
        print("Connected to Betfair!")
    
    # Get live events
    events = client.fetch_live_events(max_results=50)
    for event in events:
        print(event.get("event", {}).get("name"))
    
    # Get market odds
    odds = client.fetch_market_odds("1.255109407")
    print(odds)
```

---

## arbitrage/

### Uso Futuro

```python
from arbitrage.scanner import ArbitrageScanner

# Ainda não implementado
# Futuro scanner integrado
```

---

## Estrutura de Dados

### NormalizedEvent

```python
from core.models import NormalizedEvent
from datetime import datetime

event = NormalizedEvent(
    source="polymarket",
    event_id="evt_123",
    title="Real Madrid vs Barcelona",
    sport="Soccer",
    home_team="Real Madrid",
    away_team="Barcelona",
    start_time=datetime(2024, 1, 15, 20, 0),
    status="live"
)
```

### NormalizedMarket

```python
from core.models import NormalizedMarket

market = NormalizedMarket(
    source="polymarket",
    market_id="mkt_456",
    event_id="evt_123",
    title="Real Madrid vence?",
    yes_bid=0.45,
    yes_ask=0.48,
    volume=50000,
    liquidity=10000
)

# Calcular spread
spread = market.get_spread()  # 0.03
mid = market.get_mid_price()  # 0.465
```

---

## Banco de Dados

### Schema

```sql
-- Execuções de coletores
CREATE TABLE collector_runs (
    id INTEGER PRIMARY KEY,
    source TEXT,
    run_type TEXT,
    started_at TEXT,
    completed_at TEXT,
    events_collected INTEGER,
    markets_collected INTEGER,
    status TEXT
);

-- Eventos normalizados
CREATE TABLE normalized_events (
    id INTEGER PRIMARY KEY,
    source TEXT,
    event_id TEXT,
    title TEXT,
    sport TEXT,
    collected_at TEXT
);

-- Mercados normalizados
CREATE TABLE normalized_markets (
    id INTEGER PRIMARY KEY,
    source TEXT,
    market_id TEXT,
    event_id TEXT,
    title TEXT,
    yes_bid REAL,
    yes_ask REAL,
    collected_at TEXT
);
```

### Uso

```python
from core.db import (
    init_database,
    start_collector_run,
    complete_collector_run
)

conn = init_database()
run_id = start_collector_run(conn, "polymarket", "live")

# ... coletar dados ...

complete_collector_run(
    conn,
    run_id,
    events_collected=50,
    markets_collected=120,
    status="success"
)
```

---

## Configuração

Arquivo `.env`:

```
# Polymarket
GAMMA_API_URL=https://gamma-api.polymarket.com

# Kalshi (futuro)
KALSHI_API_KEY=your_key

# Betfair (futuro)
BETFAIR_APP_KEY=your_key
BETFAIR_SESSION_TOKEN=your_token

# Database
DB_PATH=data/unified_data.db
```

---

## Logs

```python
from core.logging_utils import setup_logger

logger = setup_logger(__name__, log_file=Path("logs/app.log"))
logger.info("Iniciando coleta...")
```
