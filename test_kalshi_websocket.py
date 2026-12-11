#!/usr/bin/env python3
"""Testar WebSocket da Kalshi para eventos LIVE."""

import asyncio
import json
import time
import base64
from pathlib import Path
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

async def listen_to_ticker():
    """Conectar ao WebSocket e escutar eventos ticker."""
    
    print("=" * 80)
    print("KALSHI WEBSOCKET - EVENTOS LIVE")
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
            
            # Subscrever ao canal ticker (TODOS os mercados)
            subscribe_msg = {
                "id": 1,
                "cmd": "subscribe",
                "params": {
                    "channels": ["ticker"]
                }
            }
            
            await websocket.send(json.dumps(subscribe_msg))
            print("✓ Subscrito ao canal 'ticker' (todos os mercados)\n")
            print("Aguardando eventos live...\n")
            print("=" * 80)
            
            # Coletar eventos por esporte
            sports_events = {}
            message_count = 0
            
            # Escutar por 30 segundos
            start_time = time.time()
            
            async for message in websocket:
                message_count += 1
                data = json.loads(message)
                msg_type = data.get("type")
                
                if msg_type == "subscribed":
                    print(f"✓ Confirmação de subscrição: {data}\n")
                
                elif msg_type == "ticker":
                    msg = data.get("msg", {})
                    market_ticker = msg.get("market_ticker", "")
                    price = msg.get("price_dollars", "N/A")
                    volume = msg.get("volume_fp", "0")
                    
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
                    
                    # Agrupar por esporte
                    if sport not in sports_events:
                        sports_events[sport] = []
                    
                    sports_events[sport].append({
                        "ticker": market_ticker,
                        "price": price,
                        "volume": volume
                    })
                    
                    # Mostrar apenas eventos esportivos
                    if sport != "Unknown":
                        print(f"[{sport}] {market_ticker[:50]:50s} | ${price:>6s} | Vol: {volume}")
                
                elif msg_type == "error":
                    print(f"❌ Erro: {data}")
                
                # Parar após 30 segundos
                if time.time() - start_time > 30:
                    print("\n" + "=" * 80)
                    print("RESUMO (30 segundos de escuta)")
                    print("=" * 80)
                    print(f"\nTotal de mensagens recebidas: {message_count}")
                    print(f"\nEventos por esporte:")
                    for sport, events in sorted(sports_events.items()):
                        print(f"  {sport}: {len(events)} eventos")
                    
                    if "Cricket" in sports_events or "Tennis" in sports_events:
                        print("\n🎉 SUCESSO! Encontramos eventos Cricket/Tennis via WebSocket!")
                    else:
                        print("\n⚠️ Nenhum evento Cricket/Tennis encontrado nos últimos 30s")
                    
                    break
    
    except Exception as e:
        print(f"\n❌ Erro na conexão WebSocket: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(listen_to_ticker())
