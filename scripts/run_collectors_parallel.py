#!/usr/bin/env python3
"""Launch Polymarket, Kalshi and Betfair collectors together.

Usage
-----
python scripts/run_collectors_parallel.py

- Inicia os três coletores em processos separados
- Para encerrar, pressione Ctrl+C (encerra os três de forma ordenada)
"""

from __future__ import annotations

import signal
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent

Collector = Tuple[str, List[str]]

COLLECTORS: List[Collector] = [
    ("Polymarket", [sys.executable, str(ROOT / "run_polymarket_live.py")]),
    ("Kalshi", [sys.executable, str(ROOT / "run_kalshi_websocket.py")]),
    ("Betfair", [sys.executable, str(ROOT / "run_betfair_live.py"), "--loop"]),
]

processes: List[subprocess.Popen] = []


def launch_collector(name: str, command: List[str]) -> subprocess.Popen:
    """Start an individual collector process."""
    print(f"\n🚀 Iniciando {name}...")
    print(f"   Comando: {' '.join(command)}")
    proc = subprocess.Popen(command, cwd=PROJECT_ROOT)
    return proc


def terminate_all():
    """Terminate all running collector processes."""
    if not processes:
        return
    print("\n🛑 Encerrando coletores...")
    for proc in processes:
        if proc.poll() is None:
            proc.terminate()
    for proc in processes:
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    print("✅ Todos os coletores foram finalizados.")


def signal_handler(signum, frame):  # type: ignore[override]
    print(f"\n⚠️  Sinal recebido ({signal.Signals(signum).name}). Finalizando...")
    terminate_all()
    sys.exit(0)


def main() -> int:
    # Registrar tratadores de sinal
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    print("===> Rodando coletores: Polymarket, Kalshi e Betfair (loop)")
    print("Use Ctrl+C para encerrar todos ao mesmo tempo.\n")

    try:
        for name, command in COLLECTORS:
            proc = launch_collector(name, command)
            processes.append(proc)
        # Espera até que um deles finalize
        while processes:
            for proc in list(processes):
                ret = proc.poll()
                if ret is not None:
                    print(f"\nℹ️  Processo finalizado: PID {proc.pid} (retorno {ret})")
                    processes.remove(proc)
            if processes:
                try:
                    # Aguarda evento de sinal
                    signal.pause()
                except AttributeError:
                    # Windows não tem signal.pause(); usa espera simples
                    import time

                    time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        terminate_all()

    return 0


if __name__ == "__main__":
    sys.exit(main())
