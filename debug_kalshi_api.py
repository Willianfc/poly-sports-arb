#!/usr/bin/env python3
"""Debug - Ver todos os parâmetros disponíveis na API Kalshi."""

from pathlib import Path
import json

API_KEY = "cb0ec534-09dc-4a4d-90d0-29ac9812e541"
KEY_FILE = Path("chave.txt")

import kalshi_python_sync as kalshi

configuration = kalshi.Configuration(
    host="https://api.elections.kalshi.com/trade-api/v2"
)

with open(KEY_FILE, 'r') as f:
    private_key = f.read()

configuration.api_key_id = API_KEY
configuration.private_key_pem = private_key

client = kalshi.KalshiClient(configuration)

print("=" * 80)
print("DEBUG KALSHI API")
print("=" * 80)

# Testar diferentes filtros de eventos
print("\n1. EVENTOS COM CATEGORY='Sports'")
try:
    response = client.get_events(category="Sports", limit=100)
    print(f"   Total: {len(response.events)}")
    for i, event in enumerate(response.events[:5], 1):
        print(f"   {i}. {getattr(event, 'event_ticker', 'N/A')}")
        print(f"      {getattr(event, 'title', 'N/A')[:60]}")
except Exception as e:
    print(f"   Erro: {e}")

# Testar series_ticker
print("\n2. EVENTOS COM SERIES_TICKER contendo 'CRICKET'")
try:
    response = client.get_events(series_ticker="KXCRICKET", limit=100)
    print(f"   Total: {len(response.events)}")
    for i, event in enumerate(response.events[:5], 1):
        print(f"   {i}. {getattr(event, 'event_ticker', 'N/A')}")
except Exception as e:
    print(f"   Erro: {e}")

print("\n3. EVENTOS COM SERIES_TICKER contendo 'TENNIS'")
try:
    response = client.get_events(series_ticker="KXTENNIS", limit=100)
    print(f"   Total: {len(response.events)}")
    for i, event in enumerate(response.events[:5], 1):
        print(f"   {i}. {getattr(event, 'event_ticker', 'N/A')}")
except Exception as e:
    print(f"   Erro: {e}")

# Testar mercados com series_ticker
print("\n4. MERCADOS COM SERIES_TICKER='KXIPL'")
try:
    response = client.get_markets(series_ticker="KXIPL", limit=100)
    print(f"   Total: {len(response.markets)}")
    for i, market in enumerate(response.markets[:5], 1):
        print(f"   {i}. {getattr(market, 'ticker', 'N/A')}")
        print(f"      {getattr(market, 'title', 'N/A')[:60]}")
except Exception as e:
    print(f"   Erro: {e}")

print("\n5. MERCADOS COM SERIES_TICKER='KXATP'")
try:
    response = client.get_markets(series_ticker="KXATP", limit=100)
    print(f"   Total: {len(response.markets)}")
    for i, market in enumerate(response.markets[:5], 1):
        print(f"   {i}. {getattr(market, 'ticker', 'N/A')}")
        print(f"      {getattr(market, 'title', 'N/A')[:60]}")
except Exception as e:
    print(f"   Erro: {e}")

# Ver métodos disponíveis no client
print("\n6. MÉTODOS DISPONÍVEIS NO CLIENT:")
methods = [m for m in dir(client) if not m.startswith('_') and callable(getattr(client, m))]
for method in methods[:20]:
    print(f"   - {method}")

# Tentar buscar um mercado específico de exemplo
print("\n7. BUSCAR MERCADO ESPECÍFICO (exemplo do site)")
print("   Tentando buscar mercado de Cricket IPL...")
try:
    # Buscar por event_ticker
    response = client.get_markets(event_ticker="KXIPL", limit=10)
    print(f"   Total: {len(response.markets)}")
except Exception as e:
    print(f"   Erro: {e}")

print("\n" + "=" * 80)
print("FIM DEBUG")
print("=" * 80)
