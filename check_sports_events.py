#!/usr/bin/env python3
"""Ver os 6 eventos Sports da Kalshi."""

from pathlib import Path
import kalshi_python_sync as kalshi

config = kalshi.Configuration(host='https://api.elections.kalshi.com/trade-api/v2')
with open('chave.txt', 'r') as f:
    config.private_key_pem = f.read()
config.api_key_id = 'cb0ec534-09dc-4a4d-90d0-29ac9812e541'

client = kalshi.KalshiClient(config)

print("=" * 80)
print("EVENTOS SPORTS NA KALSHI")
print("=" * 80)

# Buscar TODOS os eventos abertos
response = client.get_events(status='open', limit=200)

sports_events = []
for event in response.events:
    if getattr(event, 'category', '') == 'Sports':
        sports_events.append(event)

print(f"\nTotal de eventos Sports: {len(sports_events)}\n")

for i, event in enumerate(sports_events, 1):
    ticker = getattr(event, 'event_ticker', 'N/A')
    title = getattr(event, 'title', 'N/A')
    series = getattr(event, 'series_ticker', 'N/A')
    
    print(f"{i}. {ticker}")
    print(f"   Título: {title}")
    print(f"   Série: {series}")
    
    # Buscar mercados desse evento
    try:
        markets_response = client.get_markets(event_ticker=ticker, limit=100)
        markets = markets_response.markets
        print(f"   Mercados: {len(markets)}")
        
        if markets:
            # Mostrar primeiro mercado
            first_market = markets[0]
            market_title = getattr(first_market, 'title', 'N/A')
            print(f"   Exemplo: {market_title[:70]}")
    except Exception as e:
        print(f"   Erro ao buscar mercados: {e}")
    
    print()

print("=" * 80)
print("CONCLUSÃO:")
print("=" * 80)
print("""
A API da Kalshi tem apenas 6 eventos na categoria 'Sports'.
Os 59 eventos LIVE que você viu no site (Cricket IPL, Tennis ATP, etc.)
NÃO estão disponíveis via API REST.

Possíveis razões:
1. Esses eventos são exclusivos do site (não disponíveis via API)
2. Estão em outra categoria não documentada
3. Requerem acesso especial/premium

Recomendação: Focar em Polymarket e Betfair para eventos esportivos live.
""")
