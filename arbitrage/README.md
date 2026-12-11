# Arbitrage Module

Módulo para detecção de oportunidades de arbitragem entre fontes.

## Status

📋 **Planejado** - Implementação futura após todos os coletores estarem operacionais.

## Visão Geral

Este módulo será responsável por:

1. **Carregar dados normalizados**:
   - Ler eventos da Polymarket (via `core/models.py`)
   - Ler eventos da Kalshi (via `core/models.py`)
   - Ler eventos da Betfair (via `core/models.py`)

2. **Matching de eventos**:
   - Identificar o mesmo evento em diferentes fontes
   - Usar nome do time, data, e esporte
   - Calcular score de confiança do match

3. **Comparação de preços**:
   - Normalizar todas as odds para probabilidade
   - Comparar preços YES/NO entre fontes
   - Calcular spread e diferenças

4. **Detecção de arbitragem**:
   - Identificar gaps de preço favoráveis
   - Calcular lucro esperado
   - Considerar liquidez disponível

5. **Simulação**:
   - Simular entradas em múltiplas fontes
   - Calcular exposição e PnL projetado
   - NÃO executar ordens reais (read-only)

## Estrutura Planejada

```
arbitrage/
├── __init__.py
├── event_matcher.py      # Matching entre fontes
├── price_comparator.py   # Comparação de preços
├── opportunity_detector.py # Detector de oportunidades
├── simulator.py          # Simulador de estratégias
├── scanner.py            # Scanner principal
└── README.md
```

## Workflow Futuro

```
┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│ Polymarket  │   │   Kalshi    │   │  Betfair    │
│  Collector  │   │  Collector  │   │  Collector  │
└──────┬──────┘   └──────┬──────┘   └──────┬──────┘
       │                 │                 │
       └─────────┬───────┴─────────┬───────┘
                 ▼                 ▼
            ┌─────────────────────────┐
            │    core/models.py       │
            │  (NormalizedEvent,      │
            │   NormalizedMarket)     │
            └───────────┬─────────────┘
                        │
                        ▼
            ┌─────────────────────────┐
            │   arbitrage/scanner.py  │
            │  1. Load all sources    │
            │  2. Match events        │
            │  3. Compare prices      │
            │  4. Find opportunities  │
            └───────────┬─────────────┘
                        │
                        ▼
            ┌─────────────────────────┐
            │  arbitrage/simulator.py   │
            │  Simulate trades        │
            │  Calculate PnL          │
            └─────────────────────────┘
```

## Fases de Implementação

### Fase 4: Normalização Comum
- Garantir que todos os coletores usam `core/models.py`
- Testar consistência dos dados

### Fase 5: Matching de Eventos
- Implementar algoritmo de fuzzy matching
- Usar `rapidfuzz` (já no projeto)
- Calcular confiança de match

### Fase 6: Scanner de Arbitragem
- Implementar comparação de preços
- Detectar gaps favoráveis
- Considerar fees e liquidez

### Fase 7: Dashboard Unificado
- Dashboard mostrando oportunidades de todas as fontes
- Filtros por esporte, confiança, lucro esperado

## Regras Importantes

⚠️ **Este módulo é read-only**:
- Não envia ordens
- Não usa private keys
- Não chama endpoints de trading
- Apenas analisa e simula

## Exemplo de Oportunidade

```python
# Exemplo de oportunidade detectada
{
    "event": "Real Madrid vs Barcelona",
    "sport": "Soccer",
    "start_time": "2024-01-15T20:00:00Z",
    "opportunities": [
        {
            "market": "Real Madrid vence",
            "polymarket_price": 0.45,  # 45%
            "kalshi_price": 0.48,     # 48%
            "betfair_odds": 2.10,     # 47.6%
            "best_value": "kalshi",
            "edge": 0.03,  # 3% de vantagem
        }
    ]
}
```

## Próximos Passos

1. Finalizar implementação dos coletores individuais
2. Popular banco SQLite com dados normalizados
3. Implementar event_matcher.py
4. Implementar price_comparator.py
5. Criar scanner integrado
