"""Inspeção rápida das odds atuais na Betfair.

Executa:
    python scripts/inspect_betfair_odds.py
"""

from pprint import pprint
from pathlib import Path
import sys

# Garantir que o diretório raíz esteja no PYTHONPATH
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from betfair.client import BetfairClient

def main() -> None:
    client = BetfairClient()
    print("🔌 Testando conexão...")
    if not client.test_connection():
        print("❌ Não foi possível conectar à Betfair")
        return

    print("\n📊 Buscando eventos ao vivo...")
    events = client.fetch_live_events(max_results=20, sport_ids=[2], market_types=["MATCH_ODDS", "MONEYLINE"])
    if not events:
        print("Nenhum evento ao vivo encontrado.")
        return

    first = events[0]
    market_id = first.get("marketId")
    print(f"\n🎯 Primeiro evento: {first.get('event', {}).get('name')}  |  Mercado: {market_id}")

    print("\n🧾 Estrutura completa do evento (market catalogue):")
    pprint(first)

    if not market_id:
        return

    print("\n💵 Buscando odds (market book)...")
    market_book = client.fetch_market_odds(market_id)
    pprint(market_book)


if __name__ == "__main__":
    main()
