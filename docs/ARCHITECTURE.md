# Architecture Documentation

Documentação de arquitetura do projeto de arbitragem multi-fonte.

## Visão Geral

Este projeto coleta dados de múltiplas fontes de prediction markets
(Polymarket, Kalshi, Betfair) para identificar oportunidades de arbitragem.

## Estrutura do Projeto

```
project_root/
├── core/              # Código compartilhado
├── polymarket/        # Módulo Polymarket ✅ ativo
├── kalshi/            # Módulo Kalshi ✅ implementado
├── betfair/           # Módulo Betfair ✅ implementado
├── arbitrage/         # Scanner de arbitragem (futuro)
├── scripts/           # Scripts executáveis
├── data/              # Dados locais
└── docs/              # Documentação
```

## Módulos

### core/

Código compartilhado entre todas as fontes:

| Arquivo | Função |
|---------|--------|
| `config.py` | Configuração centralizada (.env) |
| `models.py` | Dataclasses normalizadas |
| `db.py` | Acesso ao SQLite |
| `http_client.py` | Cliente HTTP com retry |
| `logging_utils.py` | Configuração de logs |
| `normalizer.py` | Conversão de odds |

**Modelos principais:**
- `NormalizedEvent`: Evento esportivo padronizado
- `NormalizedMarket`: Mercado com preços YES/NO
- `NormalizedOrderBook`: Livro de ordens

### polymarket/

Coletor de dados da Polymarket (ativamente funcionando).

| Arquivo | Função |
|---------|--------|
| `client.py` | Cliente Gamma API |
| `collector.py` | Coletor de alto nível |
| `filters.py` | Filtros de esportes |
| `repository.py` | Persistência SQLite/JSON |
| `dashboard.py` | Servidor HTTP dashboard |

**Como executar:**
```bash
# Via script wrapper
python scripts/run_polymarket_live.py

# Via módulo
python -m polymarket.dashboard

# Antigo comando (mantido para compatibilidade)
python scripts/live_soccer_dashboard.py
```

### kalshi/

Coletor de dados da Kalshi (implementado, usando API REST pública).

| Arquivo | Função |
|---------|--------|
| `client.py` | Cliente REST API v2 |
| `collector.py` | Coletor de mercados esportivos |
| `filters.py` | Filtros esportivos (scoring system) |
| `repository.py` | Persistência JSON/SQLite |

**Como executar:**
```bash
# Coleta única
python scripts/run_kalshi_live.py --once

# Com mais páginas
python scripts/run_kalshi_live.py --once --max-pages 20

# Modo demo
python scripts/run_kalshi_live.py --once --demo
```

**Nota:** Kalshi é principalmente política/financeira. Mercados esportivos disponíveis
conforme calendário de eventos.

### betfair/

Coletor de dados da Betfair (implementado, usando conexão existente `betfair_bot`).

| Arquivo | Função |
|---------|--------|
| `client.py` | Wrapper para `BetfairConnection` |
| `collector.py` | Coletor de jogos de futebol ao vivo |
| `filters.py` | Filtros e normalização de odds |
| `repository.py` | Persistência JSON/SQLite |
| `betfair_bot/` | Código original de conexão |

**Como executar:**
```bash
python scripts/run_betfair_live.py
```

**Nota:** Usa certificados SSL existentes em `betfair/betfair_bot/certificado/`.

### arbitrage/

Futuro módulo de detecção de arbitragem.

**Funcionalidades planejadas:**
- Matching de eventos entre fontes
- Comparação de preços
- Simulação de estratégias
- Scanner integrado

## Fluxo de Dados

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│ Polymarket  │     │   Kalshi    │     │  Betfair    │
│  Collector  │     │  Collector  │     │  Collector  │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       └───────────┬───────┴───────────┬───────┘
                   ▼                   ▼
            ┌─────────────────────────────┐
            │        core/models.py       │
            │    NormalizedEvent/Market   │
            └─────────────┬───────────────┘
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
    ┌──────────────────┐    ┌──────────────────┐
    │   SQLite         │    │   JSON Files     │
    │   unified_data.db│    │   data/*.json    │
    └──────────────────┘    └──────────────────┘
```

## Configuração

Arquivo `.env`:

```
# Gamma API (Polymarket)
GAMMA_API_URL=https://gamma-api.polymarket.com

# Kalshi (futuro)
KALSHI_API_KEY=your_key_here
KALSHI_API_URL=https://trading-api.kalshi.com

# Betfair (futuro)
BETFAIR_APP_KEY=your_app_key
BETFAIR_SESSION_TOKEN=your_token

# Database
DB_PATH=data/unified_data.db

# Coletores
USE_STORED_EVENTS=true
EXCLUDE_ENDED_MARKETS=true
```

## Banco de Dados

SQLite em `data/unified_data.db`:

**Tabelas:**
- `collector_runs`: Execuções dos coletores
- `normalized_events`: Eventos esportivos
- `normalized_markets`: Mercados
- `raw_snapshots`: Respostas brutas da API

## Scripts

| Script | Função |
|--------|--------|
| `run_polymarket_live.py` | Dashboard Polymarket |
| `run_kalshi_live.py` | Placeholder Kalshi |
| `run_betfair_live.py` | Placeholder Betfair |
| `run_all_collectors.py` | Executa todos |

## Integração Futura

Após todos os coletores estarem operacionais:

1. **Normalização**: Garantir uso de `core/models.py`
2. **Matching**: Implementar fuzzy matching de eventos
3. **Comparação**: Comparar preços entre fontes
4. **Arbitragem**: Detectar oportunidades
5. **Dashboard Unificado**: Interface única para todas as fontes
