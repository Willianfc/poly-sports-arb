#!/usr/bin/env python3
"""Contar eventos LIVE únicos da Kalshi via WebSocket."""

import asyncio
import json
import time
import base64
from pathlib import Path
from collections import defaultdict
import websockets
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding

# Configuração
API_KEY = "cb0ec534-09dc-4a4d-90d0-29ac9812e541"
KEY_FILE = Path("chave.txt")
WS_URL = "wss://api.elections.kalshi.com/trade-api/ws/v2"

def sign_pss_text(private_key, text: str) -> str:
    """Assinar mensagem usando RSA-PSS."""
    message = text.encode('utf-8')
    signature = private_key.sign(
        message,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.DIGEST_LENGTH
        ),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode('utf-8')

def create_ws_headers(private_key) -> dict:
    """Criar headers de autenticação para WebSocket."""
    timestamp = str(int(time.time() * 1000))
    msg_string = timestamp + "GET" + "/trade-api/ws/v2"
    signature = sign_pss_text(private_key, msg_string)
    
    return {
        "KALSHI-ACCESS-KEY": API_KEY,
        "KALSHI-ACCESS-SIGNATURE": signature,
        "KALSHI-ACCESS-TIMESTAMP": timestamp,
    }

def extract_event_from_ticker(market_ticker: str) -> str:
    """Extrair event_ticker do market_ticker.
    
    Exemplos:
    KXWTACHALLENGERMATCH-26APR28JEAGIB-JEA -> KXWTACHALLENGERMATCH-26APR28JEAGIB
    KXIPLGAME-26APR28RRPBKS-RR -> KXIPLGAME-26APR28RRPBKS
    """
    # Remover o último segmento após o último hífen
    parts = market_ticker.rsplit('-', 1)
    if len(parts) == 2:
        return parts[0]
    return market_ticker

async def count_live_events():
    """Conectar ao WebSocket e contar eventos únicos."""
    
    print("=" * 80)
    print("KALSHI - CONTAGEM DE EVENTOS LIVE ÚNICOS")
    print("=" * 80)
    
    # Carregar chave privada
    with open(KEY_FILE, 'rb') as f:
        private_key = serialization.load_pem_private_key(
            f.read(),
            password=None
        )
    
    # Criar headers
    headers = create_ws_headers(private_key)
    
    print("\n✓ Conectando ao WebSocket...")
    
    try:
        async with websockets.connect(WS_URL, additional_headers=headers) as websocket:
            print("✓ Conectado!\n")
            
            # Subscrever ao canal ticker
            subscribe_msg = {
                "id": 1,
                "cmd": "subscribe",
                "params": {
                    "channels": ["ticker"]
                }
            }
            
            await websocket.send(json.dumps(subscribe_msg))
            print("✓ Subscrito ao canal 'ticker'\n")
            print("Coletando eventos por 30 segundos...\n")
            
            # Agrupar por evento
            events_by_sport = defaultdict(set)  # sport -> set of event_tickers
            markets_by_sport = defaultdict(int)  # sport -> count of markets
            
            start_time = time.time()
            
            async for message in websocket:
                data = json.loads(message)
                msg_type = data.get("type")
                
                if msg_type == "ticker":
                    msg = data.get("msg", {})
                    market_ticker = msg.get("market_ticker", "")
                    
                    # Detectar esporte
                    sport = "Unknown"
                    ticker_upper = market_ticker.upper()
                    
                    if "CRICKET" in ticker_upper or "IPL" in ticker_upper or "PSL" in ticker_upper:
                        sport = "Cricket"
                    elif "TENNIS" in ticker_upper or "ATP" in ticker_upper or "WTA" in ticker_upper:
                        sport = "Tennis"
                    elif "NBA" in ticker_upper:
                        sport = "NBA"
                    elif "MLB" in ticker_upper:
                        sport = "MLB"
                    elif "NFL" in ticker_upper:
                        sport = "NFL"
                    elif "NHL" in ticker_upper:
                        sport = "NHL"
                    
                    # Extrair event_ticker
                    event_ticker = extract_event_from_ticker(market_ticker)
                    
                    # Adicionar ao conjunto de eventos
                    events_by_sport[sport].add(event_ticker)
                    markets_by_sport[sport] += 1
                
                # Parar após 30 segundos
                if time.time() - start_time > 30:
                    break
            
            # Mostrar resultados
            print("=" * 80)
            print("RESULTADOS - EVENTOS ÚNICOS vs MERCADOS")
            print("=" * 80)
            
            total_events = 0
            total_markets = 0
            
            # Ordenar por número de eventos
            sports_sorted = sorted(
                [(sport, len(events), markets_by_sport[sport]) 
                 for sport, events in events_by_sport.items()],
                key=lambda x: -x[1]
            )
            
            print(f"\n{'Esporte':<15} {'Eventos':<10} {'Mercados':<10} {'Mercados/Evento'}")
            print("-" * 60)
            
            for sport, event_count, market_count in sports_sorted:
                if sport != "Unknown":
                    ratio = market_count / event_count if event_count > 0 else 0
                    print(f"{sport:<15} {event_count:<10} {market_count:<10} {ratio:.1f}")
                    total_events += event_count
                    total_markets += market_count
            
            print("-" * 60)
            print(f"{'TOTAL':<15} {total_events:<10} {total_markets:<10}")
            
            # Mostrar exemplos de eventos Cricket e Tennis
            print("\n" + "=" * 80)
            print("EXEMPLOS DE EVENTOS LIVE")
            print("=" * 80)
            
            if "Cricket" in events_by_sport:
                print(f"\n🏏 CRICKET ({len(events_by_sport['Cricket'])} eventos):")
                for i, event in enumerate(sorted(list(events_by_sport['Cricket']))[:5], 1):
                    print(f"  {i}. {event}")
            
            if "Tennis" in events_by_sport:
                print(f"\n🎾 TENNIS ({len(events_by_sport['Tennis'])} eventos):")
                for i, event in enumerate(sorted(list(events_by_sport['Tennis']))[:5], 1):
                    print(f"  {i}. {event}")
            
            print("\n" + "=" * 80)
            print(f"✅ Total de eventos LIVE esportivos: {total_events}")
            print(f"✅ Total de mercados: {total_markets}")
            print("=" * 80)
    
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(count_live_events())
