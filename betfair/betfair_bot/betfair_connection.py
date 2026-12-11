"""
============================================================
  BETFAIR CONNECTION - GUIA DE CONEXÃO BETFAIR BRASIL
============================================================

COMO FUNCIONA A AUTENTICAÇÃO NA BETFAIR:
-----------------------------------------

A Betfair Brasil usa autenticação via CERTIFICADO SSL + APP KEY.
NÃO é um simples usuário/senha como APIs normais.

PASSOS NECESSÁRIOS:
1. Conta Betfair ativa
2. App Key criada no Developer Center
3. Certificados SSL gerados e aprovados pela Betfair

------------------------------------------------------------
ESTRUTURA DE ARQUIVOS NECESSÁRIA:
------------------------------------------------------------

projeto/
├── betfair_connection.py   <- Este arquivo
├── .env                    <- Credenciais (nunca commitar!)
└── certificado/            <- Pasta com certificados SSL
    ├── app-key.crt         <- Certificado público
    └── app-key.key         <- Chave privada

------------------------------------------------------------
ARQUIVO .env NECESSÁRIO:
------------------------------------------------------------

EMAIL=seu_email@betfair.com
SENHA=sua_senha_betfair
APP_KEY=sua_app_key_aqui

Como obter a APP_KEY:
- Acesse: https://developer.betfair.com/
- Vá em "My API Access" > "Create App Key"
- Use a chave de PRODUÇÃO (não a de delay)

------------------------------------------------------------
CERTIFICADOS SSL:
------------------------------------------------------------

Como gerar os certificados:
  - Windows: use OpenSSL (instalar via choco install openssl)
  - Linux/Mac: OpenSSL já disponível

Comando para gerar:
  openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
    -keyout certificado/app-key.key \
    -out certificado/app-key.crt

Depois de gerar:
  1. Acesse https://developer.betfair.com/
  2. Vá em "My API Access" > "SSL Certificate"
  3. Faça upload do arquivo app-key.crt
  4. Aguarde aprovação (pode levar até 24h)

------------------------------------------------------------
ENDPOINTS DISPONÍVEIS:
------------------------------------------------------------

BRASIL (Betfair.bet.br):
  - Login:       https://identitysso-cert.betfair.bet.br/api/certlogin
  - Betting API: https://api.betfair.bet.br/exchange/betting/json-rpc/v1
  - Account API: https://api.betfair.bet.br/exchange/account/json-rpc/v1

GLOBAL (Betfair.com):
  - Login:       https://identitysso-cert.betfair.com/api/certlogin
  - Betting API: https://api.betfair.com/exchange/betting/json-rpc/v1
  - Account API: https://api.betfair.com/exchange/account/json-rpc/v1

------------------------------------------------------------
COMO USAR ESTE ARQUIVO EM OUTRO PROJETO:
------------------------------------------------------------

1. Copie este arquivo para o projeto
2. Copie a pasta certificado/ com os arquivos .crt e .key
3. Crie o arquivo .env com EMAIL, SENHA e APP_KEY
4. Instale as dependências: pip install requests python-dotenv
5. Importe e use:

    from betfair_connection import BetfairConnection
    
    bf = BetfairConnection()
    
    if bf.testar_conexao():
        saldo = bf.obter_saldo()
        jogos = bf.listar_jogos_ao_vivo()
        

============================================================
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()


class BetfairConnection:
    """
    Classe principal de conexão com a API Betfair Brasil.
    
    Uso básico:
        bf = BetfairConnection()
        bf.testar_conexao()
        saldo = bf.obter_saldo()
    """
    
    # URLs da API Betfair Brasil
    URL_LOGIN   = "https://identitysso-cert.betfair.bet.br/api/certlogin"
    URL_BETTING = "https://api.betfair.bet.br/exchange/betting/json-rpc/v1"
    URL_ACCOUNT = "https://api.betfair.bet.br/exchange/account/json-rpc/v1"
    
    def __init__(self):
        """Inicializa a conexão lendo credenciais do .env"""
        self.email   = os.getenv('EMAIL')
        self.senha   = os.getenv('SENHA')
        self.app_key = os.getenv('APP_KEY')
        
        # Caminho dos certificados SSL
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.cert_crt = os.path.join(base_dir, 'certificado', 'app-key.crt')
        self.cert_key = os.path.join(base_dir, 'certificado', 'app-key.key')
        
        self._validar_configuracao()
    
    def _validar_configuracao(self):
        """Verifica se todas as credenciais e arquivos estão presentes"""
        erros = []
        
        if not self.email:
            erros.append("❌ EMAIL não encontrado no .env")
        if not self.senha:
            erros.append("❌ SENHA não encontrada no .env")
        if not self.app_key:
            erros.append("❌ APP_KEY não encontrada no .env")
        if not os.path.exists(self.cert_crt):
            erros.append(f"❌ Certificado .crt não encontrado em: {self.cert_crt}")
        if not os.path.exists(self.cert_key):
            erros.append(f"❌ Chave .key não encontrada em: {self.cert_key}")
        
        if erros:
            print("\n⚠️  CONFIGURAÇÃO INCOMPLETA:")
            for erro in erros:
                print(f"   {erro}")
            print("\n📖 Leia o cabeçalho deste arquivo para instruções de configuração.")
            raise SystemExit(1)
        
        print("✅ Configuração validada")
    
    def obter_session_token(self) -> str:
        """
        Realiza login na Betfair e retorna o token de sessão.
        
        O token expira após algumas horas de inatividade.
        Cada chamada a esta função faz um novo login.
        
        Returns:
            str: Token de sessão para uso nas demais requisições
        """
        payload = f'username={self.email}&password={self.senha}'
        headers = {
            'X-Application': self.app_key,
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        try:
            resp = requests.post(
                self.URL_LOGIN,
                data=payload,
                cert=(self.cert_crt, self.cert_key),
                headers=headers,
                timeout=10
            )
            
            if resp.status_code == 200:
                data = resp.json()
                if data.get('loginStatus') == 'SUCCESS':
                    return data['sessionToken']
                else:
                    raise Exception(f"Login falhou: {data.get('loginStatus')}")
            else:
                raise Exception(f"HTTP {resp.status_code}: {resp.text}")
                
        except Exception as e:
            print(f"❌ Erro no login: {e}")
            raise
    
    def _headers(self) -> dict:
        """Monta headers padrão com autenticação para as requisições"""
        return {
            'X-Application': self.app_key,
            'X-Authentication': self.obter_session_token(),
            'content-type': 'application/json'
        }
    
    def betting_api(self, metodo: str, params: dict) -> dict:
        """
        Chama qualquer método da Betting API.
        
        Args:
            metodo: Nome do método (ex: 'listMarketCatalogue')
            params: Parâmetros do método
            
        Returns:
            dict: Resposta da API
            
        Exemplo:
            resultado = bf.betting_api('listMarketCatalogue', {
                'filter': {'eventTypeIds': ['1']},
                'maxResults': 10
            })
        """
        payload = json.dumps({
            "jsonrpc": "2.0",
            "method": f"SportsAPING/v1.0/{metodo}",
            "params": params,
            "id": 1
        })
        
        try:
            resp = requests.post(
                self.URL_BETTING,
                data=payload,
                headers=self._headers(),
                timeout=10
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"❌ Erro na Betting API ({metodo}): {e}")
            return {}
    
    def account_api(self, metodo: str, params: dict = {}) -> dict:
        """
        Chama qualquer método da Account API.
        
        Args:
            metodo: Nome do método (ex: 'getAccountFunds')
            params: Parâmetros do método
            
        Returns:
            dict: Resposta da API
        """
        payload = json.dumps({
            "jsonrpc": "2.0",
            "method": f"AccountAPING/v1.0/{metodo}",
            "params": params,
            "id": 1
        })
        
        try:
            resp = requests.post(
                self.URL_ACCOUNT,
                data=payload,
                headers=self._headers(),
                timeout=10
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"❌ Erro na Account API ({metodo}): {e}")
            return {}
    
    # ============================================================
    # MÉTODOS DE CONVENIÊNCIA (prontos para usar)
    # ============================================================
    
    def obter_saldo(self) -> float:
        """
        Retorna o saldo disponível na conta.
        
        Returns:
            float: Saldo em R$
        """
        resp = self.account_api('getAccountFunds', {})  # Wallet UK padrão da conta
        if 'result' in resp:
            saldo = resp['result'].get('availableToBetBalance', 0.0)
            return saldo
        return 0.0
    
    def listar_jogos_ao_vivo(self) -> list:
        """
        Lista todos os jogos de futebol ao vivo disponíveis.
        
        Returns:
            list: Lista de mercados com informações dos jogos
        """
        resp = self.betting_api('listMarketCatalogue', {
            'filter': {
                'eventTypeIds': ['1'],       # 1 = Futebol
                'marketTypeCodes': ['MATCH_ODDS'],
                'inPlayOnly': True
            },
            'marketProjection': ['EVENT', 'RUNNER_DESCRIPTION', 'MARKET_START_TIME'],
            'maxResults': 200
        })
        
        if 'result' in resp:
            return resp['result']
        return []
    
    def obter_odds(self, market_id: str) -> dict:
        """
        Obtém odds atuais de um mercado específico.
        
        Args:
            market_id: ID do mercado (ex: '1.255109407')
            
        Returns:
            dict: Dados do mercado com odds dos runners
        """
        resp = self.betting_api('listMarketBook', {
            'marketIds': [market_id],
            'priceProjection': {
                'priceData': ['EX_BEST_OFFERS'],
                'exBestOffersOverrides': {'bestPricesDepth': 3}
            }
        })
        
        if 'result' in resp and resp['result']:
            return resp['result'][0]
        return {}
    
    def testar_conexao(self) -> bool:
        """
        Testa se a conexão com a Betfair está funcionando.
        
        Returns:
            bool: True se conectado com sucesso
        """
        print("\n🔌 Testando conexão com Betfair Brasil...")
        
        try:
            saldo = self.obter_saldo()
            print(f"✅ Conexão OK!")
            print(f"💰 Saldo disponível: R$ {saldo:.2f}")
            
            jogos = self.listar_jogos_ao_vivo()
            print(f"⚽ Jogos ao vivo: {len(jogos)} encontrados")
            
            if jogos:
                print(f"\n📋 Primeiros 3 jogos ao vivo:")
                for jogo in jogos[:3]:
                    nome = jogo.get('event', {}).get('name', 'Desconhecido')
                    market_id = jogo.get('marketId', '')
                    print(f"   - {nome} (ID: {market_id})")
            
            return True
            
        except Exception as e:
            print(f"❌ Falha na conexão: {e}")
            return False


# ============================================================
# TESTE DIRETO - Execute: python betfair_connection.py
# ============================================================

if __name__ == '__main__':
    print("=" * 60)
    print("  BETFAIR CONNECTION - TESTE DE CONEXÃO")
    print("=" * 60)
    
    try:
        bf = BetfairConnection()
        bf.testar_conexao()
        
        print("\n" + "=" * 60)
        print("  EXEMPLO DE USO:")
        print("=" * 60)
        print("""
from betfair_connection import BetfairConnection

bf = BetfairConnection()

# Obter saldo
saldo = bf.obter_saldo()
print(f'Saldo: R$ {saldo:.2f}')

# Listar jogos ao vivo
jogos = bf.listar_jogos_ao_vivo()
for jogo in jogos:
    print(jogo['event']['name'])

# Obter odds de um mercado
odds = bf.obter_odds('1.255109407')
print(odds)

# Chamar qualquer método da API diretamente
resultado = bf.betting_api('listEvents', {
    'filter': {'eventTypeIds': ['1']}
})
""")
        
    except SystemExit:
        print("\n📖 Configure as credenciais e tente novamente.")
