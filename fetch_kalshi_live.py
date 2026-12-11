#!/usr/bin/env python3
"""Buscar eventos LIVE da Kalshi - Cricket, Tennis, etc."""

from pathlib import Path
import json
from datetime import datetime

# Configuração DIRETA
API_KEY = "cb0ec534-09dc-4a4d-90d0-29ac9812e541"
KEY_FILE = Path("chave.txt")

print("=" * 80)
print("KALSHI LIVE EVENTS - Buscando Cricket, Tennis, etc.")
print("=" * 80)

# Importar SDK
import kalshi_python_sync as kalshi

# Criar cliente
configuration = kalshi.Configuration(
    host="https://api.elections.kalshi.com/trade-api/v2"
)

with open(KEY_FILE, 'r') as f:
    private_key = f.read()

configuration.api_key_id = API_KEY
configuration.private_key_pem = private_key

client = kalshi.KalshiClient(configuration)
print("✓ Cliente conectado\n")

# Buscar TODOS os mercados abertos (com paginação)
print("Buscando mercados abertos...")
all_markets = []
cursor = None
page = 0

while True:
    page += 1
    print(f"  Página {page}...", end=" ")
    
    if cursor:
        response = client.get_markets(status="open", limit=1000, cursor=cursor)
    else:
        response = client.get_markets(status="open", limit=1000)
    
    markets = response.markets
    all_markets.extend(markets)
    print(f"{len(markets)} mercados")
    
    # Verificar se tem mais páginas
    cursor = getattr(response, 'cursor', None)
    if not cursor or len(markets) < 1000:
        break
    
    if page >= 10:  # Limite de segurança
        print("  (limite de 10 páginas atingido)")
        break

print(f"\n✓ Total de mercados: {len(all_markets)}\n")

# Filtrar eventos esportivos LIVE
sports_events = {}

for market in all_markets:
    ticker = getattr(market, 'ticker', '').upper()
    title = getattr(market, 'title', '')
    event_ticker = getattr(market, 'event_ticker', '')
    series_ticker = getattr(market, 'series_ticker', '').upper()
    
    # Detectar esporte
    sport = None
    league = None
    search_text = f"{ticker} {title} {series_ticker}".lower()
    
    # Cricket
    if "cricket" in search_text or "ipl" in search_text or "psl" in search_text:
        sport = "Cricket"
        if "ipl" in search_text:
            league = "IPL"
        elif "psl" in search_text:
            league = "PSL"
        else:
            league = "Cricket"
    
    # Tennis - ATP
    elif "atp" in search_text or "tennis" in search_text:
        sport = "Tennis"
        if "atp madrid" in search_text:
            league = "ATP Madrid"
        elif "atp challenger cagliari" in search_text:
            league = "ATP Challenger Cagliari"
        elif "atp challenger ostrava" in search_text:
            league = "ATP Challenger Ostrava"
        elif "atp challenger mauthausen" in search_text:
            league = "ATP Challenger Mauthausen"
        elif "atp challenger" in search_text:
            league = "ATP Challenger"
        elif "wta madrid" in search_text:
            league = "WTA Madrid"
        elif "wta 125k" in search_text or "wta 125" in search_text:
            league = "WTA 125K"
        elif "itf" in search_text:
            league = "ITF"
        else:
            league = "Tennis"
    
    # NBA
    elif "nba" in search_text or "basketball" in search_text:
        sport = "Basketball"
        league = "NBA"
    
    # MLB
    elif "mlb" in search_text or "baseball" in search_text:
        sport = "Baseball"
        league = "MLB"
    
    if sport:
        # Agrupar por event_ticker
        if event_ticker not in sports_events:
            sports_events[event_ticker] = {
                "event_ticker": event_ticker,
                "series_ticker": series_ticker,
                "sport": sport,
                "league": league,
                "markets": []
            }
        
        sports_events[event_ticker]["markets"].append({
            "ticker": ticker,
            "title": title,
            "yes_bid": getattr(market, 'yes_bid', None),
            "yes_ask": getattr(market, 'yes_ask', None),
            "no_bid": getattr(market, 'no_bid', None),
            "no_ask": getattr(market, 'no_ask', None),
            "volume": getattr(market, 'volume', 0),
        })

# Converter para lista e ordenar
events_list = list(sports_events.values())
events_list.sort(key=lambda x: len(x["markets"]), reverse=True)

print("=" * 80)
print(f"EVENTOS ESPORTIVOS ENCONTRADOS: {len(events_list)}")
print("=" * 80)

# Agrupar por esporte
by_sport = {}
for event in events_list:
    sport = event["sport"]
    league = event["league"]
    key = f"{sport} - {league}"
    
    if key not in by_sport:
        by_sport[key] = []
    by_sport[key].append(event)

# Mostrar resumo
for sport_league, events in sorted(by_sport.items()):
    total_markets = sum(len(e["markets"]) for e in events)
    print(f"\n{sport_league}:")
    print(f"  {len(events)} eventos, {total_markets} mercados")
    
    # Mostrar primeiros 5 eventos
    for i, event in enumerate(events[:5], 1):
        markets_count = len(event["markets"])
        first_market_title = event["markets"][0]["title"] if event["markets"] else "N/A"
        print(f"    {i}. {event['event_ticker'][:40]:40s} ({markets_count:2d} mercados)")
        print(f"       {first_market_title[:70]}")

# Salvar em JSON
output_file = Path("data/kalshi/live_sports_events.json")
output_file.parent.mkdir(parents=True, exist_ok=True)

output_data = {
    "timestamp": datetime.now().isoformat(),
    "total_events": len(events_list),
    "total_markets": sum(len(e["markets"]) for e in events_list),
    "events": events_list
}

with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(output_data, f, indent=2, ensure_ascii=False)

print(f"\n✓ Dados salvos em: {output_file}")
print(f"✓ Total: {len(events_list)} eventos, {output_data['total_markets']} mercados")

# Mostrar eventos Cricket e Tennis principais
print("\n" + "=" * 80)
print("EVENTOS LIVE - CRICKET & TENNIS")
print("=" * 80)

cricket_events = [e for e in events_list if e["sport"] == "Cricket"]
tennis_events = [e for e in events_list if e["sport"] == "Tennis"]

print(f"\n🏏 CRICKET ({len(cricket_events)} eventos):")
for event in cricket_events[:10]:
    markets = event["markets"]
    first_market = markets[0] if markets else {}
    print(f"\n  {event['league']} - {event['event_ticker']}")
    print(f"  {first_market.get('title', 'N/A')[:70]}")
    print(f"  Mercados: {len(markets)}")

print(f"\n🎾 TENNIS ({len(tennis_events)} eventos):")
for event in tennis_events[:10]:
    markets = event["markets"]
    first_market = markets[0] if markets else {}
    print(f"\n  {event['league']} - {event['event_ticker']}")
    print(f"  {first_market.get('title', 'N/A')[:70]}")
    print(f"  Mercados: {len(markets)}")

print("\n" + "=" * 80)
print("CONCLUÍDO!")
print("=" * 80)
