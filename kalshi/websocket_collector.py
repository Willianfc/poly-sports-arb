#!/usr/bin/env python3
"""Coletor WebSocket da Kalshi para eventos live (Tennis, NBA, Soccer)."""

import asyncio
import json
import time
import base64
import os
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from typing import Dict, Set
import websockets
import kalshi_python_sync as kalshi
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding

# Configuração
API_KEY = os.getenv("KALSHI_API_KEY", "cb0ec534-09dc-4a4d-90d0-29ac9812e541")
KEY_FILE = Path("chave.txt")
WS_URL = "wss://api.elections.kalshi.com/trade-api/ws/v2"
OUTPUT_DIR = Path("data/kalshi")

# Esportes para filtrar
SPORTS_FILTER = {"Tennis", "NBA", "Soccer"}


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
    """Extrair event_ticker do market_ticker."""
    parts = market_ticker.rsplit('-', 1)
    if len(parts) == 2:
        return parts[0]
    return market_ticker


def detect_sport(market_ticker: str) -> str:
    """Detectar esporte do market_ticker."""
    ticker_upper = market_ticker.upper()
    
    if "TENNIS" in ticker_upper or "ATP" in ticker_upper or "WTA" in ticker_upper:
        return "Tennis"
    elif "NBA" in ticker_upper:
        return "NBA"
    elif "SOCCER" in ticker_upper or "EPL" in ticker_upper or "PREMIER" in ticker_upper:
        return "Soccer"
    elif "MLB" in ticker_upper:
        return "MLB"
    elif "NFL" in ticker_upper:
        return "NFL"
    elif "NHL" in ticker_upper:
        return "NHL"
    elif "CRICKET" in ticker_upper or "IPL" in ticker_upper:
        return "Cricket"
    
    return "Unknown"


def extract_event_info(event_ticker: str, sport: str) -> dict:
    """Extrair informações do evento a partir do ticker."""
    # Exemplo: KXATPCHALLENGERMATCH-26APR28JEAGIB
    # Exemplo: KXNBAGAME-26APR28PORSAS
    
    parts = event_ticker.split('-')
    
    info = {
        "event_ticker": event_ticker,
        "sport": sport,
        "title": event_ticker,  # Placeholder
        "league": "Unknown",
        "date": None,
    }
    
    # Detectar liga
    if "ATP" in event_ticker:
        info["league"] = "ATP"
    elif "WTA" in event_ticker:
        info["league"] = "WTA"
    elif "NBA" in event_ticker:
        info["league"] = "NBA"
    elif "SOCCER" in event_ticker or "EPL" in event_ticker:
        info["league"] = "Soccer"
    
    # Tentar extrair data (formato: 26APR28)
    if len(parts) >= 2:
        date_part = parts[1]
        if len(date_part) >= 7:
            try:
                # Extrair 26APR28 -> Apr 28, 2026
                year_prefix = date_part[:2]
                month_day = date_part[2:7]
                info["date"] = f"20{year_prefix}-{month_day}"
            except:
                pass
    
    return info


class KalshiWebSocketCollector:
    """Coletor de eventos live da Kalshi via WebSocket."""
    
    def __init__(self):
        self.events: Dict[str, dict] = {}  # event_ticker -> event_data
        self.markets: Dict[str, list] = defaultdict(list)  # event_ticker -> [markets]
        self.last_update = time.time()
        self.market_details_cache: Dict[str, dict] = {}  # market_ticker -> details
        self.event_details_cache: Dict[str, dict] = {}  # event_ticker -> details
        
        # Carregar chave privada
        with open(KEY_FILE, 'rb') as f:
            private_key_pem = f.read()
            self.private_key = serialization.load_pem_private_key(
                private_key_pem,
                password=None
            )
        
        # Criar cliente REST API para buscar detalhes
        config = kalshi.Configuration(
            host="https://api.elections.kalshi.com/trade-api/v2"
        )
        config.api_key_id = API_KEY
        config.private_key_pem = private_key_pem.decode('utf-8')
        self.rest_client = kalshi.KalshiClient(config)
    
    def get_event_details(self, event_ticker: str) -> dict:
        """Buscar detalhes do evento via REST API (em lote por evento)."""
        if event_ticker in self.event_details_cache:
            return self.event_details_cache[event_ticker]
        
        try:
            response = self.rest_client.get_event(event_ticker=event_ticker, with_nested_markets=True)
            event = response.event
            
            event_title = getattr(event, 'title', event_ticker)
            
            # Cachear títulos de todos os mercados do evento
            nested_markets = getattr(event, 'markets', []) or []
            for m in nested_markets:
                ticker = getattr(m, 'ticker', '')
                if ticker:
                    self.market_details_cache[ticker] = {
                        "title": getattr(m, 'title', ticker),
                        "subtitle": getattr(m, 'subtitle', '') or getattr(m, 'yes_sub_title', '') or '',
                        "event_ticker": event_ticker,
                    }
            
            details = {"title": event_title}
            self.event_details_cache[event_ticker] = details
            return details
        except Exception as e:
            details = {"title": event_ticker}
            self.event_details_cache[event_ticker] = details
            return details
    
    def get_market_details(self, market_ticker: str, event_ticker: str = '') -> dict:
        """Buscar detalhes do mercado (usando cache de evento)."""
        if market_ticker in self.market_details_cache:
            return self.market_details_cache[market_ticker]
        
        # Buscar evento inteiro (mais eficiente - 1 chamada por evento)
        if event_ticker:
            self.get_event_details(event_ticker)
            if market_ticker in self.market_details_cache:
                return self.market_details_cache[market_ticker]
        
        return {"title": market_ticker, "subtitle": "", "event_ticker": event_ticker}
    
    async def connect_and_collect(self):
        """Conectar ao WebSocket e coletar eventos."""
        headers = create_ws_headers(self.private_key)
        
        print("=" * 80)
        print("KALSHI WEBSOCKET COLLECTOR - Tennis, NBA, Soccer")
        print("=" * 80)
        print(f"\n✓ Conectando a {WS_URL}...")
        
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
            print("Coletando eventos live...\n")
            
            message_count = 0
            
            async for message in websocket:
                message_count += 1
                data = json.loads(message)
                msg_type = data.get("type")
                
                if msg_type == "subscribed":
                    print(f"✓ Confirmação: {data.get('msg', {}).get('sid')}\n")
                
                elif msg_type == "ticker":
                    msg = data.get("msg", {})
                    market_ticker = msg.get("market_ticker", "")
                    
                    # Detectar esporte
                    sport = detect_sport(market_ticker)
                    
                    # Filtrar apenas Tennis, NBA, Soccer
                    if sport not in SPORTS_FILTER:
                        continue
                    
                    # Extrair event_ticker
                    event_ticker = extract_event_from_ticker(market_ticker)
                    
                    # Criar/atualizar evento com detalhes REST
                    if event_ticker not in self.events:
                        event_info = extract_event_info(event_ticker, sport)
                        event_details = self.get_event_details(event_ticker)
                        if event_details.get('title'):
                            event_info['title'] = event_details['title']
                        self.events[event_ticker] = event_info
                        print(f"[{sport}] Novo evento: {event_info['title']}")
                    else:
                        # Garantir que título placeholder seja substituído
                        if (event_ticker in self.event_details_cache and
                                self.events[event_ticker]['title'].startswith('KX')):
                            self.events[event_ticker]['title'] = self.event_details_cache[event_ticker].get('title', event_ticker)
                    
                    # Buscar detalhes do evento (cacheia todos mercados)
                    if event_ticker not in self.event_details_cache:
                        self.get_event_details(event_ticker)
                    
                    details = self.market_details_cache.get(
                        market_ticker,
                        {"title": market_ticker, "subtitle": "", "event_ticker": event_ticker}
                    )
                    
                    # Adicionar mercado
                    market_data = {
                        "ticker": market_ticker,
                        "sport": sport,
                        "title": details.get("title", market_ticker),
                        "subtitle": details.get("subtitle", ""),
                        "price_dollars": msg.get("price_dollars"),
                        "yes_bid_dollars": msg.get("yes_bid_dollars"),
                        "yes_ask_dollars": msg.get("yes_ask_dollars"),
                        "volume_fp": msg.get("volume_fp"),
                        "open_interest_fp": msg.get("open_interest_fp"),
                        "last_update": msg.get("ts_ms"),
                    }
                    
                    # Atualizar lista de mercados do evento
                    existing_markets = self.markets[event_ticker]
                    
                    # Verificar se mercado já existe
                    market_exists = False
                    for i, m in enumerate(existing_markets):
                        if m["ticker"] == market_ticker:
                            existing_markets[i] = market_data
                            market_exists = True
                            break
                    
                    if not market_exists:
                        existing_markets.append(market_data)
                
                elif msg_type == "error":
                    print(f"❌ Erro: {data}")
                
                # Salvar a cada 10 segundos
                if time.time() - self.last_update > 10:
                    self.save_data()
                    self.print_stats()
                    self.last_update = time.time()
    
    def save_data(self):
        """Salvar dados em JSON."""
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        
        # Preparar dados para salvar
        events_list = []
        
        for event_ticker, event_info in self.events.items():
            markets = self.markets.get(event_ticker, [])
            
            event_data = {
                **event_info,
                "markets_count": len(markets),
                "markets": markets,
                "total_volume": sum(float(m.get("volume_fp", 0)) for m in markets),
            }
            
            events_list.append(event_data)
        
        # Ordenar por volume
        events_list.sort(key=lambda x: x["total_volume"], reverse=True)
        
        output = {
            "source": "kalshi_websocket",
            "timestamp": datetime.now().isoformat(),
            "total_events": len(events_list),
            "total_markets": sum(len(self.markets[e]) for e in self.events),
            "events": events_list
        }
        
        # Salvar
        output_file = OUTPUT_DIR / "live_sports_events.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Dados salvos em {output_file}")
    
    def print_stats(self):
        """Mostrar estatísticas."""
        by_sport = defaultdict(int)
        for event_info in self.events.values():
            by_sport[event_info["sport"]] += 1
        
        print("\n" + "=" * 80)
        print("ESTATÍSTICAS")
        print("=" * 80)
        for sport in sorted(by_sport.keys()):
            count = by_sport[sport]
            markets_count = sum(
                len(self.markets[e]) 
                for e, info in self.events.items() 
                if info["sport"] == sport
            )
            print(f"  {sport}: {count} eventos, {markets_count} mercados")
        print("=" * 80 + "\n")


async def main():
    """Função principal."""
    collector = KalshiWebSocketCollector()
    
    try:
        await collector.connect_and_collect()
    except KeyboardInterrupt:
        print("\n\n✓ Interrompido pelo usuário")
        collector.save_data()
        print("\n✓ Dados finais salvos!")
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        collector.save_data()


if __name__ == "__main__":
    asyncio.run(main())
