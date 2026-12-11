# Kalshi Module

Módulo para coleta de dados de mercados esportivos da Kalshi.

## Status

✅ **IMPLEMENTADO** - Coletor funcional usando API REST pública da Kalshi.

## O que faz

Este módulo coleta mercados abertos da Kalshi, filtra apenas os relacionados a esportes,
e salva os dados em JSON e SQLite.

**Read-only**: Não envia ordens, não usa dinheiro real.

## Estrutura

```
kalshi/
├── __init__.py       # Inicialização e exports
├── client.py         # Cliente REST API v2
├── collector.py      # Coletor de alto nível
├── filters.py        # Filtros esportivos e normalização
├── repository.py     # Persistência JSON/SQLite
└── README.md         # Esta documentação
```

## Configuração (.env)

```
# Ambiente (opcional)
KALSHI_USE_DEMO=false

# URLs (opcional - defaults funcionam)
KALSHI_BASE_URL=https://api.elections.kalshi.com/trade-api/v2
KALSHI_DEMO_BASE_URL=https://demo-api.kalshi.co/trade-api/v2

# Chave API (opcional para dados públicos)
# KALSHI_API_KEY=sua_chave_se_tiver
```

## Como usar

### Coleta única
```bash
python scripts/run_kalshi_live.py --once
```

### Com mais páginas
```bash
python scripts/run_kalshi_live.py --once --max-pages 20
```

### Modo demo
```bash
python scripts/run_kalshi_live.py --once --demo
```

### Sem orderbooks (mais rápido)
```bash
python scripts/run_kalshi_live.py --once --no-orderbooks
```

### Debug (salva mercados descartados)
```bash
python scripts/run_kalshi_live.py --once --debug
```

### Loop contínuo
```bash
python scripts/run_kalshi_live.py --poll-seconds 60
```

## Filtros Esportivos

O módulo detecta mercados esportivos analisando:
- `title`, `subtitle`, `category`
- `ticker`, `event_ticker`, `series_ticker`

**Palavras-chave usadas**:
- Esportes: soccer, football, nfl, nba, mlb, nhl, tennis, ufc, golf...
- Ligas: premier league, champions league, super bowl, world cup...
- Termos: game, match, team, win, score, tournament...

**Scoring**:
- +3 pontos: categoria indica esporte
- +2 pontos: ticker indica liga conhecida
- +1 ponto: cada palavra-chave esportiva
- Mercado é esportivo se score >= 2

## Onde os dados são salvos

```
data/kalshi/
├── latest_markets_raw.json      # Todos os mercados brutos
├── sports_markets.json          # Apenas mercados esportivos
├── events.json                  # Eventos relacionados
├── orderbooks/                  # Orderbooks individuais
│   ├── KXNASDAQCLOSE-2024-01-15.json
│   └── ...
└── discarded_markets.jsonl      # (modo debug apenas)
```

## Preços

A Kalshi retorna bids em **cents** (0-100).

Conversão:
- `yes_bid`: melhor bid do lado YES (cents → decimal)
- `no_bid`: melhor bid do lado NO (cents → decimal)
- `yes_ask`: derivado = 100 - no_bid
- `no_ask`: derivado = 100 - yes_bid

Exemplo:
- yes_bid = 45 cents → 0.45
- no_bid = 55 cents → 0.55
- yes_ask = 100 - 55 = 45 cents → 0.45
- no_ask = 100 - 45 = 55 cents → 0.55

## API Endpoints usados

- `GET /markets` - Lista mercados (com paginação)
- `GET /markets/{ticker}` - Detalhes do mercado
- `GET /markets/{ticker}/orderbook` - Orderbook
- `GET /events` - Lista eventos
- `GET /events/{ticker}` - Detalhes do evento

## Notas Importantes

- **Kalshi é principalmente política/financeira**, mercados esportivos podem ser raros
- API pública não requer autenticação para leitura
- Rate limits aplicam-se
- Mercados esportivos podem não estar disponíveis 24/7

## Troubleshooting

**"No sports markets found"**
→ Normal se não houver eventos esportivos abertos no momento. Tente:
- Usar `--max-pages 20` para buscar mais
- Verificar em horários de jogos (fins de semana, horários de NBA/NFL)

**Erro de conexão**
→ Verifique se consegue acessar: https://api.elections.kalshi.com

**Rate limit (429)**
→ O cliente faz retry automático. Se persistir, reduza `--max-pages`.

## Documentação da API

- [Kalshi API Docs](https://trading-api.readme.io/)
