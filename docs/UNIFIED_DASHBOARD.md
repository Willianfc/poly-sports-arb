# Dashboard Unificado Read-Only

Dashboard web unificado para visualização de dados esportivos de múltiplas fontes: **Polymarket**, **Kalshi** e **Betfair**.

## 🎯 Objetivo

Fornecer uma interface única, em modo escuro, para visualizar em tempo real os dados esportivos coletados pelos três módulos, **sem implementar arbitragem, matching ou trading**.

## 🚀 Como Rodar

### Comando Principal

```bash
python scripts/run_unified_live_dashboard.py
```

### Comandos com Opções

```bash
# Porta customizada
python scripts/run_unified_live_dashboard.py --port 8770

# Intervalo de atualização (cuidado com Betfair!)
python scripts/run_unified_live_dashboard.py --refresh-seconds 30

# Modo debug
python scripts/run_unified_live_dashboard.py --debug

# Host diferente (atenção: apenas 127.0.0.1 por padrão)
python scripts/run_unified_live_dashboard.py --host 0.0.0.0 --port 8770
```

### Acesso

Abra no navegador: **http://127.0.0.1:8770**

## 📊 Funcionalidades

### 1. Header
- Título: "Dashboard Esportivo Multi-Fonte"
- Subtítulo: "Polymarket • Kalshi • Betfair"
- Horário atual
- Status geral das fontes
- Contador de fontes ativas
- Total de itens carregados

### 2. Cards de Resumo
Mostra em cards coloridos:
- **Polymarket** (azul): Número de eventos e última atualização
- **Kalshi** (roxo): Número de mercados e última atualização
- **Betfair** (verde): Número de eventos e última atualização
- **Status** (geral): Fontes ativas e contador para próxima atualização

### 3. Seções por Fonte

#### Polymarket
Tabela mostrando:
- Evento (título, horário, placar)
- Esporte e Liga
- Mercado principal
- Preços YES/NO (bid/ask)
- Volume e Liquidez
- Status (live/active/closed)

#### Kalshi
Tabela mostrando:
- Título do mercado
- Tickers (market, event, series)
- Esporte inferido
- Preços YES e NO (bid/ask)
- Volume e Liquidez
- Horário de fechamento

#### Betfair
Tabela mostrando:
- Nome do evento (times)
- Esporte e Competição
- Tipo de mercado
- Seleções disponíveis
- Horário de início
- Status (ao vivo/aguardando)

**⚠️ Aviso visível:** "Betfair atualiza no mínimo a cada 40s para evitar bloqueio da conexão."

### 4. Filtros
- **Busca por texto**: Título, times, tickers
- **Filtro por fonte**: Todas, Polymarket, Kalshi, Betfair
- **Filtro por esporte**: Detecta automaticamente esportes disponíveis
- **Filtro por status**: Todos, Ao vivo, Ativo, Encerrado
- **Botão Limpar**: Reseta todos os filtros
- **Botão Atualizar**: Força recarga imediata

### 5. Atualização Automática
- Atualiza a cada **15 segundos** (configurável)
- Recarrega dados dos arquivos JSON
- Mostra contador regressivo
- Indicador visual durante atualização

## 🔌 Endpoints HTTP

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/` | GET | Dashboard HTML (interface principal) |
| `/api/health` | GET | Health check - retorna status ok |
| `/api/status` | GET | Status de todas as fontes |
| `/api/data` | GET | Dados de todas as fontes |
| `/api/data/polymarket` | GET | Apenas dados Polymarket |
| `/api/data/kalshi` | GET | Apenas dados Kalshi |
| `/api/data/betfair` | GET | Apenas dados Betfair |

### Exemplo: `/api/status`

```json
{
  "timestamp": "2026-04-28T14:30:00+00:00",
  "active_sources": 3,
  "total_sources": 3,
  "total_items": 245,
  "sources": {
    "polymarket": {
      "status": "ok",
      "count": 12,
      "last_updated": "2026-04-28T14:25:00+00:00",
      "file_exists": true
    },
    "kalshi": {
      "status": "ok",
      "count": 115,
      "last_updated": "2026-04-28T13:27:00+00:00",
      "file_exists": true
    },
    "betfair": {
      "status": "ok",
      "count": 4,
      "last_updated": "2026-04-28T14:28:00+00:00",
      "file_exists": true
    }
  }
}
```

## 📁 Arquivos JSON Utilizados

O dashboard **lê** (não escreve) os seguintes arquivos:

### Polymarket
- **Arquivo**: `data/polymarket/live_events.json`
- **Formato**: Lista de eventos ou dict com chave "events"
- **Conteúdo**: Eventos esportivos ao vivo

### Kalshi
- **Arquivo**: `data/kalshi/sports_markets.json`
- **Formato**: Dict com chave "markets" ou lista
- **Conteúdo**: Mercados esportivos filtrados

### Betfair
- **Arquivo**: `data/betfair/live_events.json`
- **Formato**: Lista de eventos
- **Conteúdo**: Jogos de futebol ao vivo

## ⚠️ Regra dos 40s da Betfair

**IMPORTANTE**: O dashboard respeita automaticamente o intervalo mínimo de 40 segundos para a Betfair.

### Comportamento:
- Se você configurar `--refresh-seconds 15` (padrão), o dashboard mostra aviso
- O intervalo de **leitura dos arquivos JSON** continua sendo 15s
- Não há risco de bloqueio porque o dashboard **não chama a API Betfair diretamente**
- Os coletores que escrevem os JSON é que devem respeitar o limite de 40s

### Aviso no Log:
```
⚠️  ATENÇÃO: Refresh interval (15s) está abaixo do mínimo recomendado para Betfair (40s)
   Usando intervalo seguro de 40s para evitar bloqueio.
```

## 🎨 Aparência

### Tema
- **Fundo**: Escuro (#0d1117)
- **Cards**: Cinza escuro (#161b22)
- **Texto**: Branco/cinza claro
- **Acentos**: Azul (Polymarket), Roxo (Kalshi), Verde (Betfair)

### Responsividade
- Layout adaptável para desktop e mobile
- Tabelas com scroll horizontal em telas pequenas
- Cards empilhados em mobile

### Elementos Visuais
- Badges coloridos por fonte
- Indicadores de status (live/active/closed)
- Preços em monoespaçado
- Spinners de loading
- Estados "sem dados" com ícones

## 🛡️ Segurança

- **Apenas localhost**: Bind em 127.0.0.1 por padrão
- **Sem secrets**: Não expõe chaves de API no HTML
- **Read-only**: Não envia ordens ou modifica dados
- **Sem .env**: Não mostra variáveis de ambiente

## 🔧 Configuração via Variáveis de Ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `UNIFIED_DASHBOARD_REFRESH_SECONDS` | 15 | Segundos entre atualizações |

## 📊 Limitações

1. **Dados desatualizados**: O dashboard mostra os dados dos arquivos JSON. Se os coletores não estiverem rodando, os dados ficam "congelados".

2. **Betfair esportes limitados**: Betfair atualmente coleta apenas futebol (soccer) devido às limitações da API.

3. **Kalshi esportes raros**: Kalshi é majoritariamente política/finanças. Esportes podem não estar disponíveis 24/7.

4. **Sem WebSocket**: Atualização é via polling HTTP a cada 15s.

## 🔄 Fluxo de Dados

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Polymarket    │     │     Kalshi      │     │    Betfair      │
│   Collector     │     │   Collector     │     │   Collector     │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  data/polymarket│     │  data/kalshi/   │     │  data/betfair/  │
│/live_events.json│     │sports_markets.  │     │/live_events.json│
│                 │     │      json       │     │                 │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                                 ▼
                    ┌─────────────────────┐
                    │   DataProvider      │
                    │   (dashboard/)      │
                    └────────┬────────────┘
                             │
                             ▼
                    ┌─────────────────────┐
                    │  Unified Server     │
                    │  (Flask)            │
                    │  Port: 8770         │
                    └────────┬────────────┘
                             │
                             ▼
                    ┌─────────────────────┐
                    │  Browser            │
                    │  http://127.0.0.1:8770
                    └─────────────────────┘
```

## 🧪 Testes

### Verificar se o servidor sobe:
```bash
# Terminal 1 - Iniciar servidor
python scripts/run_unified_live_dashboard.py --port 8770

# Terminal 2 - Testar endpoints
curl http://127.0.0.1:8770/api/health
curl http://127.0.0.1:8770/api/status
curl http://127.0.0.1:8770/api/data
```

### Resposta esperada `/api/health`:
```json
{
  "status": "ok",
  "timestamp": "2026-04-28T14:30:00+00:00",
  "version": "0.1.0"
}
```

### Verificar coletores individuais:
```bash
# Polymarket
python scripts/run_polymarket_live.py --port 8768 --max-pages 1

# Kalshi
python scripts/run_kalshi_live.py --once --max-pages 1 --no-orderbooks

# Betfair
python scripts/run_betfair_live.py
```

## 🐛 Troubleshooting

### "Sem dados" em uma fonte
- Verifique se o coletor foi executado
- Confira se o arquivo JSON existe no caminho esperado
- Veja os logs do dashboard para erros de parsing

### Dashboard não carrega
- Verifique se a porta 8770 está livre: `lsof -i :8770`
- Tente outra porta: `--port 8771`
- Verifique logs no terminal

### Dados desatualizados
- Execute os coletores novamente
- O dashboard lê os arquivos - não chama APIs diretamente

### Erro "Address already in use"
- Outro processo está usando a porta
- Use outra porta: `--port 8771`

## 📝 Próximos Passos (Futuro)

1. **WebSocket**: Atualização em tempo real
2. **Gráficos**: Visualização de preços ao longo do tempo
3. **Favoritos**: Marcar mercados de interesse
4. **Alertas**: Notificações de mudanças significativas
5. **Exportação**: Download de dados em CSV/Excel

---

**Nota**: Este dashboard é **apenas visualização**. Não implementa:
- ❌ Arbitragem
- ❌ Matching entre eventos
- ❌ Trading ou envio de ordens
- ❌ Comparação automática de odds
