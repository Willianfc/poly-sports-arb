#!/usr/bin/env python3
"""Test Kalshi SDK - Versão simplificada com credenciais diretas."""

from pathlib import Path

# Configuração DIRETA (sem .env)
API_KEY = "cb0ec534-09dc-4a4d-90d0-29ac9812e541"
KEY_FILE = Path("chave.txt")

print("=" * 60)
print("KALSHI SDK TEST - Eventos Esportivos LIVE")
print("=" * 60)
print(f"API Key: {API_KEY[:20]}...")
print(f"Key file: {KEY_FILE} (exists: {KEY_FILE.exists()})")

if not KEY_FILE.exists():
    print("❌ Arquivo chave.txt não encontrado!")
    exit(1)

# Importar SDK
try:
    import kalshi_python_sync as kalshi
    print("✓ SDK importado com sucesso")
except ImportError as e:
    print(f"❌ Erro ao importar SDK: {e}")
    exit(1)

# Criar cliente
try:
    configuration = kalshi.Configuration(
        host="https://api.elections.kalshi.com/trade-api/v2"
    )
    
    # Ler chave privada
    with open(KEY_FILE, 'r') as f:
        private_key = f.read()
    
    # Configurar autenticação
    configuration.api_key_id = API_KEY
    configuration.private_key_pem = private_key
    
    # Criar cliente
    client = kalshi.KalshiClient(configuration)
    print("✓ Cliente criado com sucesso!")
    
except Exception as e:
    print(f"❌ Erro ao criar cliente: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# TESTE: Buscar eventos
print("\n" + "=" * 60)
print("BUSCANDO EVENTOS...")
print("=" * 60)

try:
    # Buscar eventos ABERTOS (status=open para eventos ativos)
    response = client.get_events(status="open", limit=200)
    
    total_events = len(response.events)
    print(f"\n✓ Total de eventos ABERTOS: {total_events}")
    
    # Debug: ver atributos do primeiro evento
    if response.events:
        first_event = response.events[0]
        print(f"\nAtributos do evento: {dir(first_event)}")
        print(f"Exemplo: {first_event}")
    
    # Filtrar eventos esportivos
    sports_keywords = ['cricket', 'tennis', 'soccer', 'nba', 'mlb', 'nhl', 'nfl', 
                       'football', 'baseball', 'basketball', 'hockey', 'golf', 
                       'ufc', 'mma', 'boxing', 'ipl', 'atp', 'wta']
    
    sports_events = []
    for event in response.events:
        # Usar event_ticker em vez de ticker
        ticker = getattr(event, 'event_ticker', '') or ''
        title = getattr(event, 'title', '') or ''
        category = getattr(event, 'category', '') or ''
        
        search_text = f"{ticker} {title} {category}".lower()
        
        if any(kw in search_text for kw in sports_keywords):
            sports_events.append(event)
    
    print(f"✓ Eventos esportivos encontrados: {len(sports_events)}")
    
    # Mostrar primeiros 10
    print("\n" + "-" * 60)
    print("PRIMEIROS 10 EVENTOS ESPORTIVOS:")
    print("-" * 60)
    
    for i, event in enumerate(sports_events[:10], 1):
        ticker = getattr(event, 'event_ticker', 'N/A')
        title = getattr(event, 'title', 'N/A')
        status = getattr(event, 'status', 'unknown')
        category = getattr(event, 'category', 'N/A')
        
        print(f"\n{i}. [{status.upper()}] {ticker}")
        print(f"   {title[:70]}")
        print(f"   Categoria: {category}")
        
        # Contar mercados se disponível
        markets = getattr(event, 'markets', None)
        if markets:
            print(f"   Mercados: {len(markets)}")
    
    if len(sports_events) > 10:
        print(f"\n... e mais {len(sports_events) - 10} eventos esportivos")
    
except Exception as e:
    print(f"❌ Erro ao buscar eventos: {e}")
    import traceback
    traceback.print_exc()

# TESTE 2: Buscar mercados abertos
print("\n" + "=" * 60)
print("BUSCANDO MERCADOS ABERTOS...")
print("=" * 60)

try:
    response = client.get_markets(status="open", limit=1000)
    
    total_markets = len(response.markets)
    print(f"\n✓ Total de mercados abertos: {total_markets}")
    
    # Debug: mostrar exemplo de mercado
    if response.markets:
        first_market = response.markets[0]
        print(f"\nExemplo de mercado:")
        print(f"  Ticker: {getattr(first_market, 'ticker', 'N/A')}")
        print(f"  Title: {getattr(first_market, 'title', 'N/A')[:60]}")
        print(f"  Category: {getattr(first_market, 'category', 'N/A')}")
        print(f"  Event Ticker: {getattr(first_market, 'event_ticker', 'N/A')}")
    
    # Contar por esporte
    sports_count = {}
    event_tickers = set()
    
    for market in response.markets:
        ticker = getattr(market, 'ticker', '').upper()
        title = getattr(market, 'title', '').lower()
        series_ticker = getattr(market, 'series_ticker', '').upper()
        
        # Detectar esporte pelo ticker ou título
        sport = None
        search_text = f"{ticker} {title} {series_ticker}".lower()
        
        # Padrões específicos - ORDEM IMPORTA (mais específico primeiro)
        # Nomes de jogadores/times NBA
        if any(name in search_text for name in ["jalen johnson", "karl-anthony towns", "donovan mitchell", "lebron", "curry", "durant"]):
            sport = "NBA"
        # Cricket
        elif "KXCRICKET" in ticker or "KXIPL" in ticker or "cricket" in search_text or "ipl" in search_text:
            sport = "Cricket"
        # Tennis
        elif "KXTENNIS" in ticker or "KXATP" in ticker or "KXWTA" in ticker or "tennis" in search_text or "atp" in search_text or "wta" in search_text:
            sport = "Tennis"
        # NBA
        elif "KXNBA" in ticker or "nba" in search_text or "basketball" in search_text:
            sport = "NBA"
        # MLB (Baseball) - nomes de times
        elif "KXMLB" in ticker or "mlb" in search_text or "baseball" in search_text or any(team in search_text for team in ["yankees", "dodgers", "mets", "red sox", "cubs", "astros", "braves"]):
            sport = "MLB"
        # NHL
        elif "KXNHL" in ticker or "nhl" in search_text or "hockey" in search_text:
            sport = "NHL"
        # NFL
        elif "KXNFL" in ticker or "nfl" in search_text:
            sport = "NFL"
        # Soccer
        elif "KXSOCCER" in ticker or "KXEPL" in ticker or "soccer" in search_text or "epl" in search_text or "premier league" in search_text:
            sport = "Soccer"
        # UFC/MMA
        elif "KXUFC" in ticker or "KXMMA" in ticker or "ufc" in search_text or "mma" in search_text:
            sport = "UFC/MMA"
        # Golf
        elif "KXGOLF" in ticker or "golf" in search_text or "pga" in search_text:
            sport = "Golf"
        # eSports/Multivariate (último - catch-all)
        elif "KXESPORTS" in ticker or "KXMVESPORTS" in ticker or "KXMVECROSSCATEGORY" in ticker:
            # Tentar detectar esporte dentro do multivariate
            if "nba" in search_text or "basketball" in search_text:
                sport = "NBA (Multi)"
            elif "mlb" in search_text or "baseball" in search_text:
                sport = "MLB (Multi)"
            else:
                sport = "Multi-Sport"
        
        if sport:
            sports_count[sport] = sports_count.get(sport, 0) + 1
            event_ticker = getattr(market, 'event_ticker', None)
            if event_ticker:
                event_tickers.add(event_ticker)
    
    print(f"\n✓ Mercados esportivos: {sum(sports_count.values())}")
    print(f"✓ Eventos únicos (por event_ticker): {len(event_tickers)}")
    
    print("\nDistribuição por esporte:")
    for sport, count in sorted(sports_count.items(), key=lambda x: -x[1]):
        print(f"  {sport:15s}: {count:3d} mercados")
    
except Exception as e:
    print(f"❌ Erro ao buscar mercados: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("TESTE CONCLUÍDO")
print("=" * 60)
