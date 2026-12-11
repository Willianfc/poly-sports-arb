#!/usr/bin/env python3
"""Script para executar o coletor WebSocket da Kalshi."""

import sys
from pathlib import Path

# Adicionar diretório raiz ao path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from kalshi.websocket_collector import main
import asyncio

if __name__ == "__main__":
    print("Iniciando coletor WebSocket da Kalshi...")
    print("Pressione Ctrl+C para parar\n")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✓ Coletor parado pelo usuário")
