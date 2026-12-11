#!/usr/bin/env python3
"""Script to run Kalshi live collector.

Collects sports events and markets from Kalshi API and saves to JSON/SQLite.
Uses /search/structured/filters/sports for improved sports detection.
"""

import argparse
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    env_file = project_root / ".env"
    if env_file.exists():
        load_dotenv(env_file)
        print(f"Loaded .env from: {env_file}")
    else:
        load_dotenv()  # Try default locations
except ImportError:
    pass  # python-dotenv not installed

from kalshi import KalshiCollector


def main():
    """Run Kalshi live collector."""
    parser = argparse.ArgumentParser(
        description="Kalshi Live Sports Collector - Agrupa eventos esportivos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Fluxo de coleta:
  1. Busca filtros esportivos (/search/structured/filters/sports)
  2. Coleta mercados abertos (/markets?status=open)
  3. Filtra mercados esportivos usando filtros dinâmicos
  4. Agrupa mercados por event_ticker
  5. Busca detalhes de cada evento (/events/{ticker}?with_nested_markets=true)
  6. Coleta orderbooks (opcional)
  7. Salva tudo em JSON

Exemplos:
  # Coleta única sem orderbooks
  python scripts/run_kalshi_live.py --once --max-pages 3 --no-orderbooks

  # Coleta com resumo de eventos
  python scripts/run_kalshi_live.py --once --max-pages 5 --show-events

  # Modo demo
  python scripts/run_kalshi_live.py --once --demo --max-pages 2

  # Debug (salva mercados descartados)
  python scripts/run_kalshi_live.py --once --debug --max-pages 10
        """
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Coleta uma vez e sai (padrão)"
    )
    parser.add_argument(
        "--poll-seconds",
        type=int,
        default=30,
        help="Segundos entre coletas no modo loop (default: 30)"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Máximo de páginas de mercados (default: 10)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Mercados por página (default: 100)"
    )
    parser.add_argument(
        "--status",
        default="open",
        help="Status dos mercados (default: open)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Salva mercados descartados em discarded_markets.jsonl"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Usa API demo em vez de produção"
    )
    parser.add_argument(
        "--orderbooks",
        action="store_true",
        default=True,
        help="Coleta orderbooks (padrão: True)"
    )
    parser.add_argument(
        "--no-orderbooks",
        action="store_true",
        help="Não coleta orderbooks (mais rápido)"
    )
    parser.add_argument(
        "--orderbook-sleep",
        type=float,
        default=0.5,
        help="Segundos entre chamadas de orderbook (default: 0.5)"
    )
    parser.add_argument(
        "--show-events",
        action="store_true",
        default=True,
        help="Mostra resumo dos eventos no terminal (padrão: True)"
    )
    
    args = parser.parse_args()
    
    # Determine if we should fetch orderbooks
    with_orderbooks = not args.no_orderbooks
    
    print("=" * 60)
    print("  KALSHI SPORTS LIVE COLLECTOR")
    print("=" * 60)
    
    try:
        with KalshiCollector(use_demo=args.demo, debug=args.debug) as collector:
            base_url = collector.client.base_url
            is_demo = collector.client.use_demo
            
            print(f"\nBase URL: {base_url}")
            print(f"Demo mode: {is_demo}")
            print(f"Debug mode: {args.debug}")
            print(f"Max pages: {args.max_pages}")
            print(f"With orderbooks: {with_orderbooks}")
            if with_orderbooks:
                print(f"Orderbook sleep: {args.orderbook_sleep}s")
            
            if args.once or True:  # Default to once mode
                # Single collection
                result = collector.collect_once(
                    max_pages=args.max_pages,
                    limit=args.limit,
                    with_orderbooks=with_orderbooks,
                    orderbook_sleep=args.orderbook_sleep,
                    show_events=args.show_events
                )
                
                if result["ok"]:
                    print(f"\n✅ Coleta concluída!")
                    print(f"   Horário: {result['fetched_at']}")
                else:
                    print(f"\n❌ Falha na coleta: {result.get('error', 'Unknown error')}")
                    return 1
            else:
                # Continuous collection (not implemented yet)
                print(f"\n🔄 Modo contínuo não implementado. Use --once.")
                
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrompido pelo usuário")
        return 0
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
