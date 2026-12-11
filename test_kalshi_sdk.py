#!/usr/bin/env python3
"""Test Kalshi SDK - Busca eventos esportivos live."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carregar .env manualmente
def load_env_file(filepath):
    """Carrega variáveis de ambiente de arquivo .env"""
    env_vars = {}
    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip().strip('"').strip("'")
    return env_vars

env_file = Path(__file__).parent / ".env"
env_vars = load_env_file(env_file)

# Setar no ambiente
for key, value in env_vars.items():
    os.environ[key] = value

print(f"Loaded .env from: {env_file}")
print(f"Variáveis carregadas: {list(env_vars.keys())}")

import kalshi_python_sync as kalshi

# Configuração
API_KEY = env_vars.get("KALSHI_API_KEY") or os.getenv("KALSHI_API_KEY")
KEY_FILE = Path("chave.txt")  # Arquivo com a chave privada RSA

print("=" * 60)
print("KALSHI SDK TEST - Eventos Esportivos")
print("=" * 60)

# Debug: mostrar todas as variáveis Kalshi
print("\nVariáveis de ambiente Kalshi:")
for key in sorted(os.environ.keys()):
    if 'KALSHI' in key.upper():
        value = os.environ[key]
        print(f"  {key}: {value[:30]}..." if len(value) > 30 else f"  {key}: {value}")

print(f"\nAPI Key from getenv: {API_KEY[:20] + '...' if API_KEY else 'Não encontrada'}")
print(f"Key file exists: {KEY_FILE.exists()}")

if not API_KEY:
    print("\n⚠️  API key não encontrada no ambiente")
    print("Tentando ler diretamente do arquivo .env...")
    env_path = Path(".env")
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # Procurar KALSHI_API_KEY=valor
            import re
            match = re.search(r'KALSHI_API_KEY=([^\n]+)', content)
            if match:
                API_KEY = match.group(1).strip().strip('"').strip("'")
                print(f"✓ API Key lida do arquivo: {API_KEY[:20]}...")
            else:
                print("✗ KALSHI_API_KEY não encontrada no .env")

if not API_KEY or not KEY_FILE.exists():
    print("Erro: API key ou arquivo de chave não encontrados")
    exit(1)

# Inicializar cliente
try:
    # Configuração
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
    print("Cliente criado com sucesso!")
    print(f"Base URL: {configuration.host}")
except Exception as e:
    print(f"Erro ao criar cliente: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

# Test 1: Buscar eventos
print("\n" + "=" * 60)
print("TESTE 1: GetEvents")
print("=" * 60)

try:
    # Chamar get_events diretamente com parâmetros
    response = client.get_events()
    
    print(f"Total de eventos: {len(response.events)}")
    
    # Mostrar primeiros 10 eventos
    for i, event in enumerate(response.events[:10], 1):
        print(f"\n{i}. Ticker: {event.ticker}")
        title = event.title if hasattr(event, 'title') else 'N/A'
        print(f"   Título: {title[:50]}..." if len(title) > 50 else f"   Título: {title}")
        status = event.status if hasattr(event, 'status') else 'unknown'
        print(f"   Status: {status}")
        category = event.category if hasattr(event, 'category') else 'N/A'
        print(f"   Categoria: {category}")
        if hasattr(event, 'markets') and event.markets:
            print(f"   Mercados: {len(event.markets)}")
    
    if len(response.events) > 10:
        print(f"\n... e mais {len(response.events) - 10} eventos")
        
except Exception as e:
    print(f"Erro: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Buscar mercados abertos esportivos
print("\n" + "=" * 60)
print("TESTE 2: GetMarkets (status=open)")
print("=" * 60)

try:
    # Chamar get_markets com status=open
    response = client.get_markets(status="open")
    
    print(f"Total de mercados abertos: {len(response.markets)}")
    
    # Contar por esporte (usando ticker patterns)
    sports_count = {}
    for market in response.markets[:100]:  # Primeiros 100
        ticker = market.ticker.upper()
        if "KXNBA" in ticker:
            sports_count["NBA"] = sports_count.get("NBA", 0) + 1
        elif "KXMLB" in ticker:
            sports_count["MLB"] = sports_count.get("MLB", 0) + 1
        elif "KXNHL" in ticker:
            sports_count["NHL"] = sports_count.get("NHL", 0) + 1
        elif "KXNFL" in ticker:
            sports_count["NFL"] = sports_count.get("NFL", 0) + 1
        elif "KXTENNIS" in ticker or "KXATP" in ticker or "KXWTA" in ticker:
            sports_count["Tennis"] = sports_count.get("Tennis", 0) + 1
        elif "KXSOCCER" in ticker or "KXEPL" in ticker or "KXFIFA" in ticker:
            sports_count["Soccer"] = sports_count.get("Soccer", 0) + 1
        elif "KXUFC" in ticker or "KXMMA" in ticker:
            sports_count["UFC/MMA"] = sports_count.get("UFC/MMA", 0) + 1
    
    print("\nDistribuição por esporte (primeiros 100):")
    for sport, count in sorted(sports_count.items(), key=lambda x: -x[1]):
        print(f"  {sport}: {count}")
        
    # Agrupar por event_ticker
    events = {}
    for market in response.markets:
        event_ticker = getattr(market, 'event_ticker', None)
        if event_ticker:
            if event_ticker not in events:
                events[event_ticker] = {
                    'count': 0,
                    'sport': 'Unknown',
                    'title': getattr(market, 'title', 'N/A')[:40]
                }
            events[event_ticker]['count'] += 1
            
            # Detectar esporte
            ticker = market.ticker.upper()
            if "KXNBA" in ticker:
                events[event_ticker]['sport'] = "NBA"
            elif "KXMLB" in ticker:
                events[event_ticker]['sport'] = "MLB"
            elif "KXTENNIS" in ticker or "KXATP" in ticker:
                events[event_ticker]['sport'] = "Tennis"
            elif "KXSOCCER" in ticker:
                events[event_ticker]['sport'] = "Soccer"
    
    print(f"\nEventos únicos encontrados: {len(events)}")
    print("\nTop 10 eventos por quantidade de mercados:")
    sorted_events = sorted(events.items(), key=lambda x: -x[1]['count'])[:10]
    for i, (event_ticker, data) in enumerate(sorted_events, 1):
        print(f"{i:2d}. [{data['sport']:8s}] {event_ticker[:30]:30s} - {data['count']} mercados")
        
except Exception as e:
    print(f"Erro: {e}")
    import traceback
    traceback.print_exc()

# Test 3: Verificar se há eventos "live" específicos
print("\n" + "=" * 60)
print("TESTE 3: Verificar eventos com status específico")
print("=" * 60)

try:
    # Tentar buscar eventos ativos/live
    print("Buscando eventos ativos...")
    
    active_events = []
    for event in response.events:
        if hasattr(event, 'status') and event.status in ['active', 'open', 'live']:
            active_events.append(event)
    
    print(f"Eventos ativos/live: {len(active_events)}")
    
    # Mostrar eventos esportivos ativos
    sports_keywords = ['nba', 'mlb', 'nhl', 'nfl', 'tennis', 'soccer', 'ufc', 'golf', 'baseball', 'basketball']
    sports_events = []
    
    for event in active_events:
        title_lower = event.title.lower()
        if any(kw in title_lower for kw in sports_keywords):
            sports_events.append(event)
    
    print(f"Eventos esportivos ativos: {len(sports_events)}")
    
    for i, event in enumerate(sports_events[:10], 1):
        print(f"\n{i}. {event.ticker}")
        print(f"   {event.title[:60]}")
        print(f"   Status: {event.status}")
        
except Exception as e:
    print(f"Erro: {e}")

print("\n" + "=" * 60)
print("TESTE CONCLUÍDO")
print("=" * 60)
