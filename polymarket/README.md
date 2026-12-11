# Polymarket Module

Módulo para coleta de dados ao vivo da Polymarket.

## Visão Geral

Este módulo fornece uma interface limpa para a Gamma API da Polymarket,
permitindo coletar eventos esportivos ao vivo e dados de mercado.

## Estrutura

```
polymarket/
├── __init__.py       # Inicialização do módulo
├── client.py         # Cliente HTTP para Gamma API
├── collector.py      # Coletor de dados de alto nível
├── filters.py        # Filtros e normalização de dados
├── repository.py     # Persistência em SQLite/JSON
├── dashboard.py      # Servidor HTTP para dashboard
└── README.md         # Esta documentação
```

## Uso

### Como módulo Python

```python
from polymarket import PolymarketCollector

with PolymarketCollector() as collector:
    result = collector.collect_live_events()
    print(f"Coletados {len(result['live_events'])} eventos")
```

### Como script standalone

```bash
# Executar dashboard
python -m polymarket.dashboard

# Ou via script wrapper
python scripts/run_polymarket_live.py
```

## Funcionalidades

- Coleta de eventos esportivos ao vivo
- Detecção automática de tipo de esporte (futebol, NFL, NBA, etc.)
- Normalização de dados de mercado
- Persistência em SQLite e JSON
- Dashboard web com atualização automática

## Configuração

Variáveis de ambiente (`.env`):

```
GAMMA_API_URL=https://gamma-api.polymarket.com
DATA_DIR=data
```

## Notas

- Este é um módulo **read-only** — não realiza trading
- Não requer chaves privadas ou autenticação
- Apenas consome dados públicos da Gamma API
