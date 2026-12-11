#!/usr/bin/env python3
"""Script to run Betfair live collector.

Uses existing BetfairConnection from betfair/betfair_bot/.
Collects ALL major sports (not just soccer).
Respects 40s minimum interval to avoid connection blocking.
"""

import argparse
import sys
import time
from collections import defaultdict
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from betfair import BetfairCollector

# Minimum interval to avoid Betfair blocking (seconds)
MIN_INTERVAL_SECONDS = 40


def count_by_sport(events):
    """Count events by sport."""
    counts = defaultdict(int)
    for event in events:
        sport = event.get('sport', 'Unknown')
        counts[sport] += 1
    return dict(sorted(counts.items(), key=lambda x: x[1], reverse=True))


def main():
    """Run Betfair live collector."""
    parser = argparse.ArgumentParser(
        description="Betfair Live Collector - Todos os esportes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
⚠️  IMPORTANTE - Rate Limit:
    Betfair requer intervalo mínimo de {MIN_INTERVAL_SECONDS}s entre chamadas.
    Este script respeita automaticamente esse limite.
    
Exemplos:
    # Coleta única (todos os esportes)
    python scripts/run_betfair_live.py --once
    
    # Apenas futebol
    python scripts/run_betfair_live.py --once --soccer-only
    
    # Loop contínuo (respeita 40s)
    python scripts/run_betfair_live.py --loop --interval 40
        """
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Coleta uma vez e sai (padrão)"
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Executa em loop contínuo"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=MIN_INTERVAL_SECONDS,
        help=f"Segundos entre coletas (mínimo: {MIN_INTERVAL_SECONDS})"
    )
    parser.add_argument(
        "--soccer-only",
        action="store_true",
        help="Apenas futebol (legacy mode)"
    )
    parser.add_argument(
        "--max-per-sport",
        type=int,
        default=100,
        help="Máximo de eventos por esporte (padrão: 100)"
    )
    
    args = parser.parse_args()
    
    # Enforce minimum interval
    interval = max(args.interval, MIN_INTERVAL_SECONDS)
    if args.interval < MIN_INTERVAL_SECONDS:
        print(f"⚠️  Intervalo ajustado para {interval}s (mínimo Betfair: {MIN_INTERVAL_SECONDS}s)")
    
    print("=" * 70)
    print("  BETFAIR LIVE COLLECTOR - TODOS OS ESPORTES")
    print("=" * 70)
    print(f"\n📊 Modo: {'Todos os esportes' if not args.soccer_only else 'Futebol apenas'}")
    print(f"⏱️  Intervalo mínimo: {interval}s")
    print(f"📈 Max por esporte: {args.max_per_sport}")
    
    if args.loop:
        print(f"\n🔄 Modo: Loop contínuo (Ctrl+C para parar)")
    else:
        print(f"\n▶️  Modo: Coleta única")
    
    print("\n" + "=" * 70)
    
    try:
        with BetfairCollector() as collector:
            # Test connection
            print("\n🔌 Testando conexão com Betfair Brasil...")
            if not collector.client.test_connection():
                print("❌ Falha na conexão!")
                return 1
            print("✅ Conexão OK!")
            
            # Show balance
            try:
                balance = collector.client.get_balance()
                print(f"💰 Saldo disponível: R$ {balance:.2f}")
            except Exception as e:
                print(f"⚠️  Não foi possível obter saldo: {e}")
            
            # Collection loop
            while True:
                print("\n" + "-" * 70)
                print(f"🚀 Iniciando coleta...")
                print("-" * 70)
                
                result = collector.collect_live_events(
                    save_raw=True,
                    save_json=True,
                    all_sports=not args.soccer_only,
                    max_per_sport=args.max_per_sport
                )
                
                if result["ok"]:
                    events = result["events"]
                    total = result["total_events"]
                    
                    print(f"\n✅ Coleta concluída!")
                    print(f"   Total de eventos: {total}")
                    print(f"   Horário: {result['fetched_at']}")
                    
                    # Show breakdown by sport
                    if events:
                        sport_counts = count_by_sport(events)
                        print(f"\n� Eventos por esporte:")
                        for sport, count in list(sport_counts.items())[:10]:
                            bar = "█" * min(count, 20)
                            print(f"   {sport:20s} {bar} {count}")
                        
                        # Show sample events
                        print(f"\n📋 Amostra de eventos:")
                        for event in events[:5]:
                            sport = event.get('sport', '?')
                            name = event.get('event_name', 'N/A')
                            is_live = "🔴" if event.get('is_live') else "⏳"
                            print(f"   {is_live} [{sport}] {name}")
                        
                        if total > 5:
                            print(f"   ... e mais {total - 5} eventos")
                    
                    print(f"\n📁 Dados salvos em: data/betfair/live_events.json")
                    
                else:
                    print(f"\n❌ Erro na coleta: {result.get('error', 'Unknown error')}")
                    if not args.loop:
                        return 1
                
                # Exit if not in loop mode
                if not args.loop:
                    break
                
                # Wait for next iteration
                print(f"\n⏳ Aguardando {interval}s até próxima coleta...")
                print(f"   (Ctrl+C para interromper)")
                time.sleep(interval)
                
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrompido pelo usuário")
        return 0
    except ImportError as e:
        print(f"\n❌ Erro de importação: {e}")
        print("\nVerifique se os arquivos existem:")
        print("  - betfair/betfair_bot/betfair_connection.py")
        print("  - betfair/betfair_bot/.env (com EMAIL, SENHA, APP_KEY)")
        print("  - betfair/betfair_bot/certificado/ (com .crt e .key)")
        return 1
    except Exception as e:
        print(f"\n❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 70)
    print("✅ Coleta finalizada!")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
