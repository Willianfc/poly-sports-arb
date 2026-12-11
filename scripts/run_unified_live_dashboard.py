#!/usr/bin/env python3
"""Script to run the unified live dashboard.

Dashboard unificado read-only mostrando dados esportivos de:
- Polymarket
- Kalshi
- Betfair

Uso:
    python scripts/run_unified_live_dashboard.py
    python scripts/run_unified_live_dashboard.py --port 8770
    python scripts/run_unified_live_dashboard.py --refresh-seconds 30

Notas:
    - Modo escuro obrigatório
    - Interface em português
    - Apenas leitura de arquivos JSON existentes
    - Betfair respeita mínimo de 40s para evitar bloqueio
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from dashboard.unified_server import main

if __name__ == "__main__":
    main()
