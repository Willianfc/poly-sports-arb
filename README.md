# poly-sports — Prediction-Market Sports Arbitrage Suite

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-williandev-blue)](https://ko-fi.com/williandev)

Python toolkit that fetches sports markets from **Polymarket**, matches them
against traditional sportsbook odds (**The Odds API**, **Betfair**,
**Kalshi**) and flags **directional pricing opportunities** — spots where
prediction markets misprice outcomes relative to sharp books.

## Features

- **Polymarket collector** — pulls all sports markets via the Gamma API +
  optional CLOB enrichment
- **Cross-platform event matching** — fuzzy team-name/metadata matching
  between Polymarket events and sportsbook odds (rapidfuzz)
- **Directional opportunity detection** — finds when Polymarket
  under/overprices vs. the best available sportsbook line, with delta
  analysis per book
- **Kalshi integration** — live-event fetchers, WebSocket and SDK tests,
  demo-mode support
- **Betfair bot** (`betfair/betfair_bot`) — dedicated trading bot with
  OpenRouter LLM assistance, API-Football stats and Telegram alerts
- **PnL monitoring** — real-time tracking for active positions
- **Persistence & exports** — JSON/CSV outputs, stored-event replay,
  Google Sheets data updater
- **TDD suite** — pytest coverage for collectors and matching logic

## Stack

Python 3.9+ · py-clob-client · pandas · rapidfuzz · requests · hatchling.

## Quickstart

```powershell
cd polymarket
python -m venv .venv; .venv\Scripts\activate
pip install -e .
copy .env.example .env   # fill in your keys
python -m poly_sports            # or scripts/* entry points
```

## Configuration

Copy `.env.example` to `.env` (never commit `.env`):

| Variable | Where to get it |
|---|---|
| `PK` / `BROWSER_ADDRESS` | Your Polymarket wallet private key / address (**use a dedicated wallet — never your main**) |
| `ODDS_API_KEY` | the-odds-api.com free key |
| `KALSHI_API_KEY` / `KALSHI_BASE_URL` / `KALSHI_USE_DEMO` | kalshi.com API (demo mode available) |
| `SPREADSHEET_URL` | Google Sheets publish link for the data updater |
| `APP_KEY` (Betfair) | developers.betfair.com → Application Key |
| `OPENROUTER_API_KEY` | openrouter.ai → API keys |
| `API_FOOTBALL_KEY` | api-football.com |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | @BotFather / @userinfobot |

> Certificates (`certificado/`, `*.pem`, `*.crt`) and `chave.txt` are
> gitignored — keep your Betfair app-key certs local only.

## Project structure

```
polymarket/
├── poly_sports/           # main package (collector, matching, analysis)
├── kalshi/                # Kalshi client + live event tools
├── betfair/               # Betfair client + betfair_bot (LLM trading bot)
├── polymarket/            # polymarket-specific modules
├── arbitrage/             # arbitrage detection helpers
├── core/                  # config + db
├── dashboard/             # monitoring UI
├── scripts/               # utility scripts
└── tests/                 # pytest suite
```

## Known limitations

- Directional edge is thin and time-sensitive — signals decay fast
- The Odds API free tier has limited daily quota
- Betfair bot requires certificate auth (local certs only)
- Kalshi is US-focused; check your jurisdiction before trading

## ⚠️ Responsible use

Prediction-market and betting bots carry real financial risk. Use a
dedicated wallet/API keys with minimal balances. Educational tool — no
profit guarantee.

---

## ☕ Support this project

This project is open-source and free. If it helped you, consider supporting —
it keeps development going and new bots coming.

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

**Crypto donations**

| Coin | Address |
|-------|----------|
| Solana (SOL) | `G72iZdL88jHPgU3N2nPACVea9vrXJnMPBEwFp7MKg1S3` |
| Ethereum (ETH) | `0x9B61b863a3B88feCb98F7530e6Caf7D620a35E6f` |
| Bitcoin (BTC) | `bc1qc7ds7jtypuc9tu09x8txvx5pfxaap8qtae7at7` |

**Contact:** willianfcamara.dev@gmail.com

---

---

# poly-sports — Suite de Arbitragem em Mercados de Previsão

Toolkit Python que coleta mercados esportivos do **Polymarket**, cruza com
odds de casas tradicionais (**The Odds API**, **Betfair**, **Kalshi**) e
aponta **oportunidades direcionais de preço** — pontos onde o mercado de
previsão está sub/superprecificado vs. books sharp.

## Features

- **Collector Polymarket** — todos os mercados esportivos via Gamma API +
  enriquecimento opcional de CLOB
- **Match cross-platform** — fuzzy matching de nomes/metadata entre eventos
  Polymarket e odds de sportsbooks (rapidfuzz)
- **Detecção de oportunidade direcional** — acha quando o Polymarket
  sub/superprecifica vs. a melhor linha do book, com análise de delta
- **Integração Kalshi** — fetchers de eventos ao vivo, testes de WS/SDK,
  modo demo
- **Bot Betfair** (`betfair/betfair_bot`) — bot dedicado com assistência de
  LLM OpenRouter, stats API-Football e alertas Telegram
- **Monitor de PnL** — acompanhamento em tempo real das posições ativas
- **Persistência & exports** — JSON/CSV, replay de eventos, updater de
  Google Sheets
- **Suite TDD** — cobertura pytest dos collectors e do matching

## Stack

Python 3.9+ · py-clob-client · pandas · rapidfuzz · requests · hatchling.

## Como rodar

```powershell
cd polymarket
python -m venv .venv; .venv\Scripts\activate
pip install -e .
copy .env.example .env   # preencha suas chaves
python -m poly_sports            # ou entry points em scripts/
```

## Configuração

Copie `.env.example` para `.env` (nunca commite `.env`):

| Variável | Onde obter |
|---|---|
| `PK` / `BROWSER_ADDRESS` | Chave privada/endereço da carteira Polymarket (**use carteira dedicada — nunca a principal**) |
| `ODDS_API_KEY` | chave gratuita em the-odds-api.com |
| `KALSHI_API_KEY` / `KALSHI_BASE_URL` / `KALSHI_USE_DEMO` | API da kalshi.com (há modo demo) |
| `SPREADSHEET_URL` | link de publicação do Google Sheets para o updater |
| `APP_KEY` (Betfair) | developers.betfair.com → Application Key |
| `OPENROUTER_API_KEY` | openrouter.ai → API keys |
| `API_FOOTBALL_KEY` | api-football.com |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | @BotFather / @userinfobot |

> Certificados (`certificado/`, `*.pem`, `*.crt`) e `chave.txt` são
> gitignored — mantenha os certs do app-key Betfair só no local.

## Limitações conhecidas

- Edge direcional é fino e sensível ao tempo — sinais decaem rápido
- Free tier do The Odds API tem quota diária limitada
- O bot Betfair exige autenticação por certificado (só local)
- Kalshi é focada nos EUA; verifique sua jurisdição

## ⚠️ Uso responsável

Bots de previsão/aposta têm risco financeiro real. Use carteira dedicada e
chaves com saldo mínimo. Ferramenta educacional — sem garantia de lucro.

## ☕ Apoie o projeto

Este projeto é open-source e gratuito. Se ele te ajudou, considere apoiar —
ajuda a manter o desenvolvimento e novos bots chegando.

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

**Doações em cripto**

| Moeda | Endereço |
|-------|----------|
| Solana (SOL) | `G72iZdL88jHPgU3N2nPACVea9vrXJnMPBEwFp7MKg1S3` |
| Ethereum (ETH) | `0x9B61b863a3B88feCb98F7530e6Caf7D620a35E6f` |
| Bitcoin (BTC) | `bc1qc7ds7jtypuc9tu09x8txvx5pfxaap8qtae7at7` |

**Contato:** willianfcamara.dev@gmail.com
