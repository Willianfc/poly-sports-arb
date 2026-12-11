# Project Roadmap

Roadmap de desenvolvimento do projeto de arbitragem multi-fonte.

---

## Fase 1: Polymarket Live Funcionando ✅

**Status:** COMPLETO

**Entregáveis:**
- ✅ Dashboard ao vivo funcionando
- ✅ Coletor de eventos esportivos
- ✅ Persistência SQLite/JSON
- ✅ Filtros por esporte (futebol, NFL, NBA, etc.)
- ✅ Interface web com atualização automática

**Comandos:**
```bash
# Dashboard
python scripts/run_polymarket_live.py

# Ou (antigo, mantido para compatibilidade)
python scripts/live_soccer_dashboard.py
```

---

## Fase 2: Kalshi Live Funcionando ✅

**Status:** IMPLEMENTADO

**Entregáveis:**
- ✅ Cliente REST API v2 (`kalshi/client.py`)
  - Endpoints: /markets, /events, /orderbook
  - Paginação com cursor
  - Retry automático (429, 5xx)
- ✅ Filtros esportivos (`kalshi/filters.py`)
  - Scoring system (+3 categoria, +2 ticker, +1 keywords)
  - Detecção de esportes: NFL, NBA, MLB, NHL, Soccer, Tennis, UFC...
- ✅ Coletor (`kalshi/collector.py`)
  - Coleta mercados abertos
  - Filtra esportivos
  - Busca orderbooks (opcional)
  - Enriquece com dados de eventos
- ✅ Repositório (`kalshi/repository.py`)
  - JSON: markets, orderbooks, events
  - SQLite: collector_runs, snapshots
- ✅ Script de execução (`scripts/run_kalshi_live.py`)
  - Argumentos: --once, --max-pages, --demo, --debug
  - Saída formatada no terminal

**Comando:**
```bash
# Coleta única
python scripts/run_kalshi_live.py --once

# Com mais páginas
python scripts/run_kalshi_live.py --once --max-pages 20

# Modo demo
python scripts/run_kalshi_live.py --once --demo
```

**Nota:** Kalshi é principalmente política/financeira. Mercados esportivos encontrados: **115** no teste.
Disponibilidade de esportes varia conforme calendário de eventos.

---

## Fase 3: Betfair Live Funcionando ✅

**Status:** COMPLETO (usando conexão existente)

**Entregáveis:**
- ✅ Integração com `betfair_bot/BetfairConnection`
- ✅ Coletor de jogos ao vivo
- ✅ Normalização de dados
- ✅ Salvamento em JSON

**Observação:** Usa a conexão existente de `betfair/betfair_bot/betfair_connection.py`
que já possui certificados SSL configurados.

**Comando:**
```bash
python scripts/run_betfair_live.py
```

**Saída esperada:**
```
============================================================
  BETFAIR LIVE COLLECTOR
============================================================
✅ Configuração validada
🔌 Testando conexão com Betfair Brasil...
✅ Conexão OK!
💰 Saldo disponível: R$ 100.53
⚽ Jogos ao vivo: 4 encontrados

✅ Coleta concluída!
   Eventos coletados: 4
📁 Dados salvos em: data/betfair/live_events.json
```

---

## Fase 4A: Dashboard Unificado Read-Only ✅

**Status:** IMPLEMENTADO

**Objetivo:** Visualizar dados das 3 fontes em um único dashboard web, sem arbitragem ou matching.

**Entregáveis:**
- ✅ Servidor Flask em `dashboard/unified_server.py`
- ✅ DataProvider tolerante a diferentes JSONs (`dashboard/data_provider.py`)
- ✅ Interface web dark mode em português
- ✅ Cards de resumo por fonte
- ✅ Tabelas separadas: Polymarket, Kalshi, Betfair
- ✅ Filtros: busca, fonte, esporte, status
- ✅ Atualização automática a cada 15s
- ✅ Endpoints REST: `/api/status`, `/api/data`, `/api/health`
- ✅ Aviso de 40s para Betfair
- ✅ Script: `scripts/run_unified_live_dashboard.py`
- ✅ Documentação: `docs/UNIFIED_DASHBOARD.md`

**Comando:**
```bash
python scripts/run_unified_live_dashboard.py --port 8770
```

**Acesso:** http://127.0.0.1:8770

---

## Fase 4B: Normalização Comum 📋

**Status:** PLANEJADO

**Objetivo:** Garantir que todos os coletores produzem dados no mesmo formato.

**Tarefas:**
- [ ] Validar `NormalizedEvent` para todas as fontes
- [ ] Validar `NormalizedMarket` para todas as fontes
- [ ] Testar consistência dos dados
- [ ] Criar testes de integração
- [ ] Documentar campos mapeados

**Verificação:**
```python
from core.models import NormalizedEvent, NormalizedMarket

# Todos devem produzir:
event = NormalizedEvent(
    source="polymarket|kalshi|betfair",
    event_id="...",
    title="...",
    sport="...",
    # ...
)
```

---

## Fase 5: Matching de Eventos 📋

**Status:** PLANEJADO

**Objetivo:** Identificar o mesmo evento em diferentes fontes.

**Tarefas:**
- [ ] Implementar `arbitrage/event_matcher.py`
- [ ] Algoritmo de fuzzy matching (usar `rapidfuzz`)
- [ ] Matching por:
  - Nome dos times
  - Data/hora do evento
  - Tipo de esporte
- [ ] Calcular score de confiança
- [ ] Salvar matches no banco

**Exemplo:**
```
Polymarket: "Real Madrid vs Barcelona - La Liga"
Kalshi:     "Real Madrid vs Barcelona"
Betfair:    "Real Madrid v Barcelona"

→ Match com 95% confiança
```

---

## Fase 6: Scanner de Arbitragem 📋

**Status:** PLANEJADO

**Objetivo:** Detectar oportunidades de arbitragem entre fontes.

**Tarefas:**
- [ ] Implementar `arbitrage/price_comparator.py`
- [ ] Implementar `arbitrage/opportunity_detector.py`
- [ ] Calcular edge/lucro esperado
- [ ] Considerar:
  - Diferença de preços
  - Liquidez disponível
  - Fees de cada plataforma
- [ ] Implementar `arbitrage/simulator.py`
  - Simular entradas
  - Calcular PnL projetado

**Regras:**
- Read-only (não envia ordens)
- Análise de risco
- Consideração de liquidez

---

## Fase 7: Dashboard Avançado com Arbitragem 📋

**Status:** PLANEJADO

**Objetivo:** Evoluir o dashboard unificado para mostrar oportunidades de arbitragem e matching.

**Funcionalidades:**
- [ ] Abas separadas: "Visualização" / "Arbitragem"
- [ ] Visualização de matches entre fontes
- [ ] Gráficos de comparação de preços
- [ ] Alertas visuais de oportunidades
- [ ] Filtros por edge/lucro esperado
- [ ] Exportação de dados
- [ ] WebSocket para atualização em tempo real

**Comando esperado:**
```bash
python scripts/run_unified_dashboard.py
```

---

## Dependências entre Fases

```
Fase 1 (Polymarket) ─────────────────────────────┐
                                                  ▼
Fase 2 (Kalshi) ───┐                          Fase 4 (Normalização)
                   │                                  │
Fase 3 (Betfair) ──┘                                  ▼
                                              Fase 5 (Matching)
                                                      │
                                                      ▼
                                               Fase 6 (Scanner)
                                                      │
                                                      ▼
                                               Fase 7 (Dashboard)
```

---

## Próximo Prompt Recomendado

Para implementar **Kalshi** (Fase 2):

```
Implementar coletor Kalshi completo:

1. Obter API key de https://kalshi.com (ou usar demo)
2. Implementar kalshi/client.py com:
   - Autenticação
   - List markets endpoint
   - Get market endpoint
3. Implementar kalshi/collector.py:
   - Coletar eventos de esportes
   - Normalizar para core/models.py
   - Salvar no SQLite
4. Atualizar scripts/run_kalshi_live.py para:
   - Executar coletor
   - Mostrar eventos coletados
5. Testar:
   python scripts/run_kalshi_live.py

Não implementar arbitragem ainda.
Foco apenas em coletar dados normalizados.
```

---

## Métricas de Sucesso

| Fase | Métrica | Target |
|------|---------|--------|
| 1 | Eventos Polymarket/dia | 100+ |
| 2 | Eventos Kalshi/dia | 50+ |
| 3 | Eventos Betfair/dia | 200+ |
| 4 | Taxa de normalização | 100% |
| 5 | Precisão de matching | >90% |
| 6 | Oportunidades detectadas/dia | 5+ |
| 7 | Usabilidade dashboard | Alta |

---

## Notas

- Cada fase deve ser testada antes de prosseguir
- Não pular fases (especialmente 4, 5, 6)
- Manter compatibilidade com código existente
- Documentar todas as decisões em `/docs`
