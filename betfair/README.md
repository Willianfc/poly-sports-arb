# Betfair Module

Módulo para coleta de dados ao vivo da Betfair.

## Status

🚧 **Em desenvolvimento** - Estrutura inicial criada, implementação pendente.

## Estrutura

```
betfair/
├── __init__.py       # Inicialização do módulo
├── client.py         # Cliente HTTP para Betfair API (placeholder)
├── collector.py      # Coletor de dados (placeholder)
├── filters.py        # Filtros e normalização (placeholder)
├── repository.py     # Persistência de dados
├── README.md         # Esta documentação
```

## Próximos Passos

1. **Obter credenciais**:
   - Criar conta na Betfair
   - Criar aplicação no Developer Program
   - Obter App Key
   - Configurar autenticação (SSO ou certificado)
   - Adicionar ao `.env`:
     ```
     BETFAIR_APP_KEY=sua_app_key
     BETFAIR_SESSION_TOKEN=token_da_sessao
     ```

2. **Implementar autenticação**:
   - Login via SSO ou certificado X.509
   - Renovação de token
   - Logout

3. **Implementar cliente**:
   - JSON-RPC calls
   - List event types
   - List market catalog
   - List market book (odds)

4. **Implementar coletor**:
   - Busca de eventos ao vivo
   - Normalização de dados
   - Conversão de decimal odds para probabilidade
   - Integração com `core/models.py`

5. **Testar**:
   ```bash
   python scripts/run_betfair_live.py
   ```

## Documentação da API

- [Betfair Developer Program](https://developer.betfair.com/)
- [Sports API](https://developer.betfair.com/en/api/sports/)

## Notas Técnicas

- Betfair usa **JSON-RPC**, não REST
- Autenticação por SSO ou certificado digital
- Odds em formato **decimal** (ex: 2.50)
- Requer sessão ativa
- API diferente para exchange vs sportsbook

## Diferenças vs Polymarket/Kalshi

| Aspecto | Polymarket/Kalshi | Betfair |
|---------|-------------------|---------|
| Formato | REST API | JSON-RPC |
| Odds | Probabilidade (0-1) | Decimal (1.01+) |
| Autenticação | Nenhuma/App Key | SSO/Certificado |
| Geografia | Global (exceto EUA) | Global |
