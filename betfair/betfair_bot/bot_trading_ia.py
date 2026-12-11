#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
================================================================================
  BOT TRADING COM IA - Análise Probabilística Inteligente
  
  IA avalia:
  1. Segurança do placar (diferença de gols, tempo)
  2. Odds vs Probabilidade real (value bet)
  3. Liga/Campeonato (nível de competitividade)
  4. Casa vs Visitante (vantagem)
  5. Score final de decisão (0-100)
================================================================================
"""

import sys
sys.path.insert(0, r'c:\betfair\BetfairAiTrading-main\conexao')

import requests
import os
import time
import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from difflib import SequenceMatcher
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv(r'c:\betfair\BetfairAiTrading-main\conexao\.env')
from betfair_connection import BetfairConnection

# ==============================================================================
# CONFIGURACOES
# ==============================================================================
# 2 APIs do API-Football (200 requisicoes/dia total)
API_KEYS = [
    os.getenv("API_FOOTBALL_KEY", ""),                    # API A: 100 reqs
    "63d204521f2b65298639d6a434f092e3"                     # API B: 100 reqs
]
API_FOOTBALL_URL = "https://v3.football.api-sports.io"
MAX_REQUISICOES_POR_API = 100  # Limite diario por API

# OpenRouter - GPT-3.5 Turbo
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
GPT_MODEL = "openai/gpt-3.5-turbo"

CRITERIO_DIFERENCA_GOLS = 2
CRITERIO_TEMPO_MINIMO = 75  # Volta ao original (75 min)
STAKE_PADRAO = 5.00
STOP_LOSS = 20.00
INTERVALO_LOOP = 300
MAX_APOSTAS_ATIVAS = 2

DB_PATH = r'c:\betfair\BetfairAiTrading-main\webscrap_bot\apostas.db'

# Ligas de alto nivel (mais seguras)
LIGAS_TOP = [
    'Premier League', 'La Liga', 'Serie A', 'Bundesliga', 'Ligue 1',
    'Champions League', 'Europa League', 'Primeira Liga', 'Eredivisie',
    'Premier Soccer League', 'Pro League', 'First League'
]

# Ligas de medio nivel
LIGAS_MEDIA = [
    'Championship', 'Serie B', 'La Liga 2', 'Bundesliga 2', 'Ligue 2',
    '1. Liga', 'Superliga', 'Super League'
]


# ==============================================================================
# DATA CLASS PARA OPORTUNIDADE
# ==============================================================================
@dataclass
class OportunidadeIA:
    """Representa uma oportunidade de aposta analisada pela IA."""
    # Dados basicos
    market_id: str
    event_id: str
    selection_id: int
    time_casa: str
    time_visitante: str
    time_apostado: str  # Casa ou Visitante
    
    # Dados do jogo
    placar: str
    gols_casa: int
    gols_visitante: int
    tempo: int
    liga: str
    similaridade: float
    
    # Dados da aposta
    odds: float
    stake: float
    
    # Scores da IA
    score_seguranca: float      # 0-100 (quao seguro eh o placar)
    score_value: float          # 0-100 (odds vs probabilidade)
    score_liga: float           # 0-100 (qualidade da liga)
    score_local: float          # 0-100 (vantagem casa/visita)
    score_total: float          # 0-100 (score final ponderado)
    
    # Analise
    diferenca_gols: int
    eh_time_casa: bool
    eh_zebra: bool
    probabilidade_real: float  # % de chance de vitoria
    expected_value: float       # Valor esperado da aposta
    
    # Recomendacao
    recomendacao: str           # 'STRONG_BUY', 'BUY', 'WEAK_BUY', 'AVOID'


# ==============================================================================
# BANCO DE DADOS (reutilizar funcoes do bot anterior)
# ==============================================================================
def init_database():
    """Inicializa banco SQLite."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS apostas_ia (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_hora TEXT NOT NULL,
            event_id TEXT NOT NULL,
            market_id TEXT NOT NULL,
            selection_id INTEGER NOT NULL,
            time_casa TEXT NOT NULL,
            time_visitante TEXT NOT NULL,
            placar TEXT NOT NULL,
            tempo INTEGER NOT NULL,
            time_apostado TEXT NOT NULL,
            odds REAL NOT NULL,
            stake REAL NOT NULL,
            score_seguranca REAL,
            score_value REAL,
            score_total REAL,
            probabilidade_real REAL,
            expected_value REAL,
            recomendacao TEXT,
            status TEXT DEFAULT 'PENDENTE',
            lucro_prejuizo REAL DEFAULT 0,
            similaridade REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS eventos_apostados (
            event_id TEXT PRIMARY KEY,
            data_aposta TEXT NOT NULL,
            market_id TEXT NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS log_bot (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_hora TEXT NOT NULL,
            tipo TEXT NOT NULL,
            mensagem TEXT NOT NULL
        )
    ''')
    
    # Tabela para controle de uso das APIs
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS api_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            api_key_index INTEGER NOT NULL,
            requisicoes_usadas INTEGER DEFAULT 0,
            ultima_hora TEXT,
            UNIQUE(data, api_key_index)
        )
    ''')
    
    conn.commit()
    conn.close()


def log_mensagem(tipo: str, mensagem: str):
    """Salva log no banco."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO log_bot (data_hora, tipo, mensagem) VALUES (?, ?, ?)",
            (datetime.now().isoformat(), tipo, mensagem)
        )
        conn.commit()
        conn.close()
    except:
        pass


# ==============================================================================
# GERENCIAMENTO DE APIs (alternancia automatica)
# ==============================================================================
def get_api_usage_hoje(api_index: int) -> int:
    """Retorna quantas requisicoes foram usadas hoje para uma API."""
    hoje = datetime.now().strftime('%Y-%m-%d')
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT requisicoes_usadas FROM api_usage WHERE data = ? AND api_key_index = ?",
            (hoje, api_index)
        )
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else 0
    except:
        return 0


def incrementar_api_usage(api_index: int):
    """Incrementa contador de requisicoes para uma API."""
    hoje = datetime.now().strftime('%Y-%m-%d')
    agora = datetime.now().isoformat()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO api_usage (data, api_key_index, requisicoes_usadas, ultima_hora)
            VALUES (?, ?, 1, ?)
            ON CONFLICT(data, api_key_index) 
            DO UPDATE SET requisicoes_usadas = requisicoes_usadas + 1, ultima_hora = ?
        ''', (hoje, api_index, agora, agora))
        conn.commit()
        conn.close()
    except Exception as e:
        log_mensagem('ERRO', f"Erro ao incrementar API usage: {e}")


def get_api_ativa() -> Tuple[int, str]:
    """
    Retorna (index, api_key) da API que deve ser usada.
    Alterna automaticamente quando uma atinge o limite.
    """
    for i, api_key in enumerate(API_KEYS):
        if not api_key:
            continue
        usadas = get_api_usage_hoje(i)
        restantes = MAX_REQUISICOES_POR_API - usadas
        
        if restantes > 5:  # Deixa margem de 5 requisicoes de seguranca
            return i, api_key
    
    # Todas esgotadas
    return -1, ""


def get_resumo_apis() -> str:
    """Retorna resumo do uso das APIs."""
    linhas = []
    total_usado = 0
    total_disponivel = 0
    
    for i, api_key in enumerate(API_KEYS):
        if not api_key:
            continue
        usadas = get_api_usage_hoje(i)
        restantes = MAX_REQUISICOES_POR_API - usadas
        total_usado += usadas
        total_disponivel += restantes
        
        api_curta = api_key[:8] + "..." if len(api_key) > 8 else api_key
        status = "✅" if restantes > 10 else "⚠️" if restantes > 0 else "❌"
        linhas.append(f"   API {i+1} ({api_curta}): {usadas}/100 usadas {status}")
    
    return "\n".join(linhas) + f"\n   Total: {total_usado}/200 usadas, {total_disponivel} restantes"


def salvar_aposta_ia(op: OportunidadeIA) -> int:
    """Salva aposta analisada pela IA."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO apostas_ia 
        (data_hora, event_id, market_id, selection_id, time_casa, time_visitante,
         placar, tempo, time_apostado, odds, stake, score_seguranca, score_value,
         score_total, probabilidade_real, expected_value, recomendacao, similaridade)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        datetime.now().isoformat(),
        op.event_id, op.market_id, op.selection_id,
        op.time_casa, op.time_visitante, op.placar, op.tempo,
        op.time_apostado, op.odds, op.stake,
        op.score_seguranca, op.score_value, op.score_total,
        op.probabilidade_real, op.expected_value, op.recomendacao,
        op.similaridade
    ))
    
    aposta_id = cursor.lastrowid
    
    cursor.execute('''
        INSERT OR REPLACE INTO eventos_apostados (event_id, data_aposta, market_id)
        VALUES (?, ?, ?)
    ''', (op.event_id, datetime.now().isoformat(), op.market_id))
    
    conn.commit()
    conn.close()
    
    return aposta_id


def get_apostas_ativas() -> List[Dict]:
    """Retorna apostas pendentes."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM apostas_ia WHERE status = 'PENDENTE'
        ORDER BY data_hora DESC
    ''')
    
    colunas = [desc[0] for desc in cursor.description]
    apostas = [dict(zip(colunas, row)) for row in cursor.fetchall()]
    
    conn.close()
    return apostas


def get_eventos_apostados_hoje() -> List[str]:
    """Retorna event_ids ja apostados."""
    hoje = datetime.now().strftime('%Y-%m-%d')
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT event_id FROM eventos_apostados 
        WHERE date(data_aposta) = date(?)
    ''', (hoje,))
    
    eventos = [row[0] for row in cursor.fetchall()]
    conn.close()
    return eventos


def get_resultado_dia() -> Tuple[float, int, int]:
    """Retorna (lucro, ganhas, perdidas)."""
    hoje = datetime.now().strftime('%Y-%m-%d')
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT SUM(lucro_prejuizo), 
               SUM(CASE WHEN status = 'GANHA' THEN 1 ELSE 0 END),
               SUM(CASE WHEN status = 'PERDIDA' THEN 1 ELSE 0 END)
        FROM apostas_ia 
        WHERE date(data_hora) = date(?)
    ''', (hoje,))
    
    resultado = cursor.fetchone()
    conn.close()
    
    lucro = resultado[0] or 0
    ganhas = resultado[1] or 0
    perdidas = resultado[2] or 0
    
    return lucro, ganhas, perdidas


def get_saldo_betfair() -> float:
    """Retorna saldo."""
    try:
        bf = BetfairConnection()
        return bf.obter_saldo()
    except Exception as e:
        log_mensagem('ERRO', f"Erro saldo: {e}")
        return 0.0


# ==============================================================================
# FUNCOES UTILITARIAS
# ==============================================================================
def similaridade(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def dentro_horario_funcionamento() -> bool:
    hora = datetime.now().hour
    return (9 <= hora < 12) or (15 <= hora < 24)  # Ate meia-noite


# ==============================================================================
# GPT-3.5 TURBO - ANALISE AVANCADA
# ==============================================================================
class GPTAnalisador:
    """Analise com GPT-3.5 Turbo via OpenRouter."""
    
    @staticmethod
    def analisar_jogo(jogo: Dict, prob_real: float, odds: float) -> Dict:
        """
        Usa GPT-3.5 para dar uma segunda opiniao sobre o jogo.
        Retorna: {'aprovado': bool, 'confianca': float, 'razao': str}
        """
        if not OPENROUTER_API_KEY:
            return {'aprovado': True, 'confianca': 50, 'razao': 'GPT nao configurado'}
        
        try:
            prompt = f"""Analise esta oportunidade de aposta em futebol ao vivo:

Jogo: {jogo['time_casa']} {jogo['placar']} {jogo['time_visitante']}
Tempo: {jogo['tempo']} minutos
Liga: {jogo.get('liga', 'Desconhecida')}
Diferenca de gols: {abs(jogo['gols_casa'] - jogo['gols_visitante'])}
Time a apostar: {jogo['time_casa'] if jogo['gols_casa'] > jogo['gols_visitante'] else jogo['time_visitante']}
Probabilidade real calculada: {prob_real:.1f}%
Odds disponiveis: {odds:.2f}

Voce e um analista de apostas profissional. Avalie:
1. Risco de empate/volta no placar (0-100)
2. Se vale a pena apostar com estas odds (SIM ou NAO)
3. Confianca na aposta (0-100)

Responda APENAS em JSON:
{{"risco_empate": numero, "aprovado": "SIM" ou "NAO", "confianca": numero, "razao": "breve explicacao"}}"""

            headers = {
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": GPT_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 200
            }
            
            resp = requests.post(OPENROUTER_URL, headers=headers, json=data, timeout=30)
            
            if resp.status_code == 200:
                result = resp.json()
                content = result['choices'][0]['message']['content']
                
                # Extrair JSON da resposta
                try:
                    # Limpar possivei caracteres extras
                    content = content.strip()
                    if content.startswith('```json'):
                        content = content[7:]
                    if content.startswith('```'):
                        content = content[3:]
                    if content.endswith('```'):
                        content = content[:-3]
                    content = content.strip()
                    
                    gpt_resp = json.loads(content)
                    
                    return {
                        'aprovado': gpt_resp.get('aprovado', 'NAO') == 'SIM',
                        'confianca': float(gpt_resp.get('confianca', 0)),
                        'razao': gpt_resp.get('razao', 'Sem razao'),
                        'risco_empate': float(gpt_resp.get('risco_empate', 50))
                    }
                except json.JSONDecodeError:
                    return {'aprovado': True, 'confianca': 50, 'razao': 'Erro parse GPT'}
            else:
                return {'aprovado': True, 'confianca': 50, 'razao': f'Erro API: {resp.status_code}'}
                
        except Exception as e:
            return {'aprovado': True, 'confianca': 50, 'razao': f'Erro: {str(e)[:50]}'}


# ==============================================================================
# IA - ANALISE PROBABILISTICA
# ==============================================================================
class AnalisadorIA:
    """Inteligencia Artificial para analisar oportunidades de aposta."""
    
    @staticmethod
    def calcular_probabilidade_real(diferenca_gols: int, tempo: int, 
                                     eh_time_casa: bool, liga: str) -> float:
        """
        Calcula probabilidade REAL de vitoria baseada em estatisticas.
        
        Retorna: % de chance (0-100)
        """
        # Base: diferenca de gols
        if diferenca_gols == 2:
            base_prob = 85.0
        elif diferenca_gols == 3:
            base_prob = 92.0
        elif diferenca_gols >= 4:
            base_prob = 97.0
        else:
            base_prob = 70.0
        
        # Ajuste pelo tempo (quanto mais proximo de 90, mais seguro)
        if tempo >= 85:
            fator_tempo = 1.08  # +8%
        elif tempo >= 80:
            fator_tempo = 1.05  # +5%
        elif tempo >= 75:
            fator_tempo = 1.00  # base
        else:
            fator_tempo = 0.95  # -5%
        
        # Ajuste por local
        if eh_time_casa:
            fator_local = 1.03  # Time da casa tem vantagem
        else:
            fator_local = 0.98  # Time visitante eh ligeiramente mais arriscado
        
        # Ajuste por liga (ligas tops sao mais previsiveis)
        if any(l in liga for l in LIGAS_TOP):
            fator_liga = 1.02
        elif any(l in liga for l in LIGAS_MEDIA):
            fator_liga = 1.00
        else:
            fator_liga = 0.97  # Ligas menores mais imprevisiveis
        
        prob_final = base_prob * fator_tempo * fator_local * fator_liga
        return min(prob_final, 99.0)  # Max 99%
    
    @staticmethod
    def calcular_score_seguranca(diferenca_gols: int, tempo: int, 
                                  eh_time_casa: bool) -> float:
        """
        Score de seguranca do placar (0-100).
        Quanto maior, mais seguro esta o resultado.
        """
        # Pontos pela diferenca de gols
        if diferenca_gols >= 4:
            score_gols = 100
        elif diferenca_gols == 3:
            score_gols = 90
        elif diferenca_gols == 2:
            score_gols = 75
        else:
            score_gols = 50
        
        # Pontos pelo tempo (mais tempo = mais seguro)
        if tempo >= 85:
            score_tempo = 100
        elif tempo >= 80:
            score_tempo = 90
        elif tempo >= 75:
            score_tempo = 80
        else:
            score_tempo = 60
        
        # Bonus time da casa
        bonus_casa = 5 if eh_time_casa else 0
        
        score_total = (score_gols * 0.5) + (score_tempo * 0.4) + bonus_casa
        return min(score_total, 100)
    
    @staticmethod
    def calcular_score_value(odds: float, prob_real: float) -> float:
        """
        Score de value bet (0-100).
        Compara odds oferecidas vs probabilidade real.
        
        Odds implicita = 100 / odds
        Se prob_real > odds_implicita = VALUE BET positivo!
        """
        odds_implicita = 100.0 / odds
        
        # Margem de valor
        margem = prob_real - odds_implicita
        
        if margem > 10:
            return 100  # Excelente value
        elif margem > 5:
            return 85   # Bom value
        elif margem > 0:
            return 70   # Value leve
        elif margem > -5:
            return 50   # Neutro
        else:
            return 30   # Sem value
    
    @staticmethod
    def calcular_score_liga(liga: str) -> float:
        """Score da qualidade da liga (0-100)."""
        if any(l in liga for l in LIGAS_TOP):
            return 90
        elif any(l in liga for l in LIGAS_MEDIA):
            return 70
        else:
            return 50
    
    @staticmethod
    def calcular_expected_value(prob_real: float, odds: float, stake: float) -> float:
        """
        Calcula Expected Value (EV) - valor esperado em R$.
        
        EV = (Prob_Ganho * Lucro_Potencial) - (Prob_Perda * Stake)
        """
        prob_ganho = prob_real / 100.0
        prob_perda = 1 - prob_ganho
        
        lucro_potencial = stake * (odds - 1)
        ev = (prob_ganho * lucro_potencial) - (prob_perda * stake)
        
        return ev
    
    @staticmethod
    def determinar_recomendacao(score_total: float, ev: float) -> str:
        """Determina recomendacao baseada nos scores."""
        if score_total >= 85 and ev >= 1.0:
            return 'STRONG_BUY'
        elif score_total >= 70 and ev >= 0.5:
            return 'BUY'
        elif score_total >= 60 and ev >= 0:
            return 'WEAK_BUY'
        else:
            return 'AVOID'
    
    @classmethod
    def analisar_oportunidade(cls, jogo: Dict, odds: float, 
                              stake: float) -> OportunidadeIA:
        """
        Analisa uma oportunidade completa e retorna objeto analisado.
        """
        # Dados basicos
        diferenca_gols = abs(jogo['gols_casa'] - jogo['gols_visitante'])
        eh_time_casa = jogo['vencedor'] == 'casa'
        
        if eh_time_casa:
            selection_id = jogo['selection_casa']
            time_apostado = jogo['time_casa']
        else:
            selection_id = jogo['selection_visitante']
            time_apostado = jogo['time_visitante']
        
        # Calcular probabilidade real
        prob_real = cls.calcular_probabilidade_real(
            diferenca_gols, jogo['tempo'], eh_time_casa, jogo.get('liga', '')
        )
        
        # Calcular scores
        score_seguranca = cls.calcular_score_seguranca(
            diferenca_gols, jogo['tempo'], eh_time_casa
        )
        
        score_value = cls.calcular_score_value(odds, prob_real)
        
        score_liga = cls.calcular_score_liga(jogo.get('liga', ''))
        
        score_local = 55 if eh_time_casa else 45
        
        # Score total ponderado
        score_total = (
            score_seguranca * 0.40 +  # Seguranca eh mais importante
            score_value * 0.35 +      # Value bet
            score_liga * 0.15 +       # Qualidade da liga
            score_local * 0.10        # Local
        )
        
        # Expected Value
        ev = cls.calcular_expected_value(prob_real, odds, stake)
        
        # Recomendacao
        recomendacao = cls.determinar_recomendacao(score_total, ev)
        
        return OportunidadeIA(
            market_id=jogo['market_id'],
            event_id=jogo['event_id'],
            selection_id=selection_id,
            time_casa=jogo['time_casa'],
            time_visitante=jogo['time_visitante'],
            time_apostado=time_apostado,
            placar=jogo['placar'],
            gols_casa=jogo['gols_casa'],
            gols_visitante=jogo['gols_visitante'],
            tempo=jogo['tempo'],
            liga=jogo.get('liga', 'Desconhecida'),
            similaridade=jogo['similaridade'],
            odds=odds,
            stake=stake,
            score_seguranca=score_seguranca,
            score_value=score_value,
            score_liga=score_liga,
            score_local=score_local,
            score_total=score_total,
            diferenca_gols=diferenca_gols,
            eh_time_casa=eh_time_casa,
            eh_zebra=not eh_time_casa and diferenca_gols == 2,
            probabilidade_real=prob_real,
            expected_value=ev,
            recomendacao=recomendacao
        )
    
    @classmethod
    def ranquear_oportunidades(cls, oportunidades: List[OportunidadeIA]) -> List[OportunidadeIA]:
        """Ordena oportunidades pelo score total (melhores primeiro)."""
        return sorted(oportunidades, key=lambda x: x.score_total, reverse=True)


# ==============================================================================
# BUSCA DE DADOS (reutilizar do bot anterior)
# ==============================================================================
def buscar_jogos_betfair() -> List[Dict]:
    try:
        bf = BetfairConnection()
        resp = bf.betting_api('listMarketCatalogue', {
            'filter': {
                'eventTypeIds': ['1'],
                'inPlayOnly': True,
                'marketTypeCodes': ['MATCH_ODDS']
            },
            'marketProjection': ['EVENT', 'RUNNER_DESCRIPTION'],
            'maxResults': 50
        })
        
        if 'result' not in resp:
            return []
        
        jogos = []
        for mercado in resp['result']:
            event = mercado.get('event', {})
            runners = mercado.get('runners', [])
            
            if len(runners) < 2:
                continue
            
            nome = event.get('name', '')
            if ' v ' in nome:
                casa, visitante = nome.split(' v ', 1)
            elif ' vs ' in nome:
                casa, visitante = nome.split(' vs ', 1)
            else:
                continue
            
            jogos.append({
                'market_id': mercado.get('marketId'),
                'event_id': event.get('id'),
                'time_casa': casa.strip(),
                'time_visitante': visitante.strip(),
                'selection_casa': runners[0].get('selectionId'),
                'selection_visitante': runners[1].get('selectionId'),
            })
        
        return jogos
    except Exception as e:
        log_mensagem('ERRO', f"Erro Betfair: {e}")
        return []


def buscar_jogos_api_football() -> List[Dict]:
    """Busca jogos usando gerenciamento automatico de APIs."""
    api_index, api_key = get_api_ativa()
    
    if api_index == -1:
        log_mensagem('ERRO', "Todas as APIs esgotadas!")
        print("\n❌ TODAS AS APIs ESGOTADAS (200/200 requisicoes usadas)")
        return []
    
    try:
        headers = {"x-apisports-key": api_key}
        resp = requests.get(
            f"{API_FOOTBALL_URL}/fixtures",
            headers=headers,
            params={"live": "all"},
            timeout=30
        )
        
        # Incrementar contador APOS requisicao bem sucedida
        incrementar_api_usage(api_index)
        
        if resp.status_code != 200:
            if resp.status_code == 429:  # Too Many Requests
                print(f"\n⚠️  API {api_index + 1} atingiu limite (429)")
                log_mensagem('ERRO', f"API {api_index + 1} retornou 429")
            return []
        
        data = resp.json()
        matches = data.get("response", [])
        
        # Verificar se temos requisicoes restantes na resposta
        requests_left = data.get('requests', {}).get('requests_left', '?')
        print(f"   API {api_index + 1} ativa | Requests restantes: {requests_left}")
        
        jogos = []
        for match in matches:
            teams = match.get("teams", {})
            goals = match.get("goals", {})
            status = match.get("fixture", {}).get("status", {})
            league = match.get("league", {})
            
            jogos.append({
                'casa': teams.get("home", {}).get("name", ""),
                'visitante': teams.get("away", {}).get("name", ""),
                'gols_casa': goals.get("home", 0),
                'gols_visitante': goals.get("away", 0),
                'placar': f"{goals.get('home', 0)}-{goals.get('away', 0)}",
                'tempo': status.get("elapsed", 0),
                'status': status.get("long", ""),
                'liga': league.get('name', 'Desconhecida'),
            })
        
        return jogos
    except Exception as e:
        log_mensagem('ERRO', f"Erro API Football: {e}")
        return []


def combinar_jogos(bf_jogos: List[Dict], api_jogos: List[Dict], 
                   eventos_apostados: List[str]) -> List[Dict]:
    combinados = []
    
    for jb in bf_jogos:
        if jb['event_id'] in eventos_apostados:
            continue
        
        melhor_match = None
        melhor_score = 0
        
        for ja in api_jogos:
            sim_casa = similaridade(jb['time_casa'], ja['casa'])
            sim_visit = similaridade(jb['time_visitante'], ja['visitante'])
            score = (sim_casa + sim_visit) / 2
            
            if score > melhor_score and score > 0.65:
                melhor_score = score
                melhor_match = ja
        
        if melhor_match:
            combinados.append({
                **jb,
                'placar': melhor_match['placar'],
                'gols_casa': melhor_match['gols_casa'],
                'gols_visitante': melhor_match['gols_visitante'],
                'tempo': melhor_match['tempo'],
                'liga': melhor_match['liga'],
                'status_api': melhor_match['status'],
                'similaridade': melhor_score,
            })
    
    return combinados


def obter_odds_e_apostar(market_id: str, selection_id: int, 
                         stake: float) -> Tuple[bool, Optional[float]]:
    """Obtem odds e faz aposta real."""
    try:
        print(f"      [DEBUG] Iniciando aposta...")
        print(f"      [DEBUG] Market: {market_id[:25]}... | Selection: {selection_id}")
        
        bf = BetfairConnection()
        
        print(f"      [DEBUG] Buscando odds...")
        book = bf.betting_api('listMarketBook', {
            'marketIds': [market_id],
            'priceProjection': {'priceData': ['EX_ALL_OFFERS']}
        })
        
        print(f"      [DEBUG] Resposta: {book.get('status', 'sem status')}")
        
        if 'result' not in book or not book['result']:
            print(f"      [DEBUG] ❌ Sem resultado no listMarketBook")
            return False, None
        
        runners = book['result'][0].get('runners', [])
        print(f"      [DEBUG] {len(runners)} runners encontrados")
        
        # Verificar status do mercado
        market_status = book['result'][0].get('status', 'UNKNOWN')
        inplay = book['result'][0].get('inplay', False)
        print(f"      [DEBUG] Status mercado: {market_status} | InPlay: {inplay}")
        
        # Só apostar em mercados abertos e em andamento
        if market_status != 'OPEN':
            print(f"      [DEBUG] ❌ Mercado nao esta OPEN (status: {market_status})")
            return False, None
        
        if not inplay:
            print(f"      [DEBUG] ❌ Jogo nao esta mais ao vivo (inplay=False)")
            return False, None
        
        target = None
        for r in runners:
            if r.get('selectionId') == selection_id:
                target = r
                break
        
        if not target:
            print(f"      [DEBUG] ❌ Selection {selection_id} nao encontrado!")
            available_ids = [r.get('selectionId') for r in runners]
            print(f"      [DEBUG] IDs disponiveis: {available_ids}")
            return False, None
        
        runner_name = target.get('runnerName', 'N/A')
        runner_status = target.get('status', 'UNKNOWN')
        print(f"      [DEBUG] Runner: {runner_name} | Status: {runner_status}")
        
        # Verificar todos os tipos de odds disponiveis
        ex = target.get('ex', {})
        backs = ex.get('availableToBack', [])
        lays = ex.get('availableToLay', [])
        
        print(f"      [DEBUG] BACKs: {backs}")
        print(f"      [DEBUG] LAYs: {lays}")
        
        if not backs:
            print(f"      [DEBUG] ❌ Sem odds BACK disponiveis (mercado suspenso ou sem liquidez)")
            if lays:
                print(f"      [DEBUG] ⚠️  Mas tem LAYs disponiveis!")
            return False, None
        
        odd = backs[0].get('price', 0)
        size_avail = backs[0].get('size', 0)
        print(f"      [DEBUG] Melhor BACK: Odd {odd} | Volume: {size_avail}")
        
        if odd < 1.01 or odd > 50:
            print(f"      [DEBUG] ❌ Odds fora do range: {odd}")
            return False, None
        
        # APOSTA REAL
        print(f"      [DEBUG] Enviando placeOrders...")
        order = bf.betting_api('placeOrders', {
            'marketId': market_id,
            'instructions': [{
                'selectionId': selection_id,
                'handicap': 0,
                'side': 'BACK',
                'orderType': 'LIMIT',
                'limitOrder': {
                    'size': stake,
                    'price': odd,
                    'persistenceType': 'LAPSE'
                }
            }]
        })
        
        print(f"      [DEBUG] Resposta placeOrders: {order.get('status', 'sem status')}")
        
        if order.get('status') == 'SUCCESS':
            instr = order.get('instructionReports', [])
            if instr and instr[0].get('status') == 'SUCCESS':
                print(f"      [DEBUG] ✅ Ordem criada com sucesso!")
                return True, odd
            else:
                error = instr[0].get('errorCode', 'Erro desconhecido') if instr else 'Sem reports'
                print(f"      [DEBUG] ❌ Erro na ordem: {error}")
                return False, None
        else:
            error = order.get('errorCode', 'Desconhecido')
            print(f"      [DEBUG] ❌ Erro placeOrders: {error}")
            return False, None
        
    except Exception as e:
        print(f"      [DEBUG] ❌ Excecao: {e}")
        import traceback
        traceback.print_exc()
        log_mensagem('ERRO', f"Erro aposta: {e}")
        return False, None


# ==============================================================================
# MAIN LOOP
# ==============================================================================
def main():
    print("="*70)
    print("  BOT TRADING COM IA + GPT-3.5 - Analise Dupla")
    print("="*70)
    print("IA Local: Seguranca + Value + Liga + Local")
    print("GPT-3.5: Segunda opiniao para validacao")
    print("Estrategia: Melhores 2 oportunidades por ciclo")
    print("="*70)
    print("\n🔴🔴🔴  MODO REAL ATIVADO  🔴🔴🔴")
    print("⚠️  APOSTAS REAIS SERAO FEITAS NA BETFAIR!")
    print(f"💰 Stake: R$ {STAKE_PADRAO:.2f} por aposta")
    print(f"🛡️  Stop Loss: R$ {STOP_LOSS:.2f}")
    print(f"⏰ Horario: 9-12h e 15-00h (meia-noite)")
    print(f"📊 Estrategia: 75min+, 2+ gols diferenca, odds >= 1.05")
    print(f"🧠 GPT-3.5: {'ATIVO' if OPENROUTER_API_KEY else 'INATIVO'}")
    print("="*70)
    
    init_database()
    log_mensagem('INICIO', 'Bot IA iniciado')
    
    # Verificar APIs disponiveis
    apis_validas = [k for k in API_KEYS if k]
    if len(apis_validas) < 1:
        print("\n❌ Nenhuma API_FOOTBALL_KEY configurada!")
        return 1
    
    print(f"\n📡 APIs configuradas: {len(apis_validas)}")
    print(get_resumo_apis())
    print()
    
    ciclo = 0
    
    try:
        while True:
            ciclo += 1
            agora = datetime.now()
            
            print(f"\n{'='*70}")
            print(f"  CICLO #{ciclo} - {agora.strftime('%d/%m %H:%M:%S')}")
            print(f"{'='*70}")
            
            # Horario
            if not dentro_horario_funcionamento():
                print("\n⏰ FORA DO HORARIO")
                time.sleep(60)
                continue
            
            # Stop Loss
            lucro, ganhas, perdidas = get_resultado_dia()
            print(f"\n[1] Resultado: R$ {lucro:.2f} ({ganhas}G/{perdidas}P)")
            
            if lucro <= -STOP_LOSS:
                print(f"\n🛑 STOP LOSS!")
                log_mensagem('STOP', f'Stop loss: R$ {lucro:.2f}')
                break
            
            # Saldo
            saldo = get_saldo_betfair()
            print(f"[2] Saldo: R$ {saldo:.2f}")
            
            if saldo < STAKE_PADRAO:
                print(f"\n⚠️ SALDO INSUFICIENTE")
                time.sleep(INTERVALO_LOOP)
                continue
            
            # Apostas ativas
            apostas_ativas = get_apostas_ativas()
            print(f"[3] Apostas ativas: {len(apostas_ativas)}/{MAX_APOSTAS_ATIVAS}")
            
            if len(apostas_ativas) >= MAX_APOSTAS_ATIVAS:
                print(f"\n⚠️ Limite atingido!")
                time.sleep(INTERVALO_LOOP)
                continue
            
            # Status APIs
            print(f"\n[4] Status APIs:")
            print(get_resumo_apis())
            
            # Buscar jogos
            print(f"\n[5] Buscando jogos...")
            
            jogos_bf = buscar_jogos_betfair()
            if not jogos_bf:
                print("   Nenhum jogo")
                time.sleep(INTERVALO_LOOP)
                continue
            
            jogos_api = buscar_jogos_api_football()
            if not jogos_api:
                print("   Nenhum jogo API")
                time.sleep(INTERVALO_LOOP)
                continue
            
            eventos_apostados = get_eventos_apostados_hoje()
            combinados = combinar_jogos(jogos_bf, jogos_api, eventos_apostados)
            
            print(f"   {len(jogos_bf)} Betfair + {len(jogos_api)} API = {len(combinados)} combinados")
            
            # Verificar criterios
            print(f"\n[6] IA Analisando criterios...")
            
            oportunidades_brutas = []
            for jogo in combinados:
                diferenca = abs(jogo['gols_casa'] - jogo['gols_visitante'])
                
                if diferenca < CRITERIO_DIFERENCA_GOLS:
                    continue
                if jogo['tempo'] < CRITERIO_TEMPO_MINIMO:
                    continue
                if any(x in jogo.get('status_api', '').lower() for x in ['finished', 'end']):
                    continue
                
                # Determinar vencedor
                if jogo['gols_casa'] > jogo['gols_visitante']:
                    jogo['vencedor'] = 'casa'
                else:
                    jogo['vencedor'] = 'visitante'
                
                oportunidades_brutas.append(jogo)
            
            print(f"   {len(oportunidades_brutas)} jogos atendem criterio basico")
            
            if not oportunidades_brutas:
                print(f"\n😴 Sem oportunidades. Aguardando...")
                time.sleep(INTERVALO_LOOP)
                continue
            
            # IA ANALISE COMPLETA
            print(f"\n[7] 🤖 IA Analisando probabilidades...")
            
            oportunidades_analisadas = []
            for jogo in oportunidades_brutas:
                # Simular odds (vamos buscar real na proxima versao)
                # Por enquanto usamos odds estimadas baseadas na probabilidade
                prob = AnalisadorIA.calcular_probabilidade_real(
                    abs(jogo['gols_casa'] - jogo['gols_visitante']),
                    jogo['tempo'],
                    jogo['vencedor'] == 'casa',
                    jogo.get('liga', '')
                )
                
                # Odds simuladas inversas a probabilidade
                odds_simuladas = 100.0 / (prob - 3)  # -3% de margem da casa
                odds_simuladas = max(odds_simuladas, 1.05)  # Minimo 1.05 para entrada
                
                op = AnalisadorIA.analisar_oportunidade(
                    jogo, odds_simuladas, STAKE_PADRAO
                )
                
                oportunidades_analisadas.append(op)
            
            # Ranquear
            melhores = AnalisadorIA.ranquear_oportunidades(oportunidades_analisadas)
            
            # GPT-3.5 ANALISE ADICIONAL
            print(f"\n[8] 🧠 GPT-3.5 Analisando...")
            gpt_aprovacoes = {}
            for op in melhores[:3]:  # GPT analisa top 3
                gpt_resp = GPTAnalisador.analisar_jogo(
                    {'time_casa': op.time_casa, 'time_visitante': op.time_visitante, 
                     'placar': op.placar, 'tempo': op.tempo, 'gols_casa': op.gols_casa,
                     'gols_visitante': op.gols_visitante, 'liga': op.liga},
                    op.probabilidade_real, op.odds
                )
                gpt_aprovacoes[op.event_id] = gpt_resp
                status = "✅" if gpt_resp['aprovado'] else "❌"
                print(f"   {status} {op.time_casa[:15]}: {gpt_resp['razao'][:40]}")
            
            # Mostrar analise
            print(f"\n{'='*70}")
            print("  🤖 ANALISE DA IA + GPT-3.5 - TOP OPORTUNIDADES")
            print(f"{'='*70}")
            
            for i, op in enumerate(melhores[:5], 1):
                gpt_resp = gpt_aprovacoes.get(op.event_id, {'aprovado': False, 'confianca': 0})
                print(f"\n#{i} {op.time_casa} {op.placar} {op.time_visitante}")
                print(f"   ⏱️  {op.tempo}' | Liga: {op.liga[:25]}")
                print(f"   🎯 Apostar em: {op.time_apostado}")
                print(f"   📊 Prob real: {op.probabilidade_real:.1f}% | EV: R$ {op.expected_value:.2f}")
                print(f"   🏆 SCORES: Seg={op.score_seguranca:.0f} Val={op.score_value:.0f} Lig={op.score_liga:.0f}")
                print(f"   ⭐ SCORE TOTAL: {op.score_total:.1f}/100 | GPT: {gpt_resp.get('confianca', 0):.0f}%")
                print(f"   💡 Rec IA: {op.recomendacao} | GPT: {'APROVA' if gpt_resp.get('aprovado') else 'REJEITA'}")
                # Aprova se: (STRONG_BUY/BUY) OU (WEAK_BUY + odds>=1.05 + GPT aprova)
                aprovado_ia = (op.recomendacao in ['STRONG_BUY', 'BUY']) or \
                             (op.recomendacao == 'WEAK_BUY' and op.odds >= 1.05)
                aprovado_gpt = gpt_resp.get('aprovado', False) if op.recomendacao == 'WEAK_BUY' else True
                aprovado = aprovado_ia and aprovado_gpt
                print(f"   {'🟢 APROVADO' if aprovado else '🔴 EVITAR'}")
            
            # Selecionar: IA aprova E (GPT aprova ou nao eh WEAK_BUY)
            apostas_selecionadas = []
            for op in melhores:
                gpt_resp = gpt_aprovacoes.get(op.event_id, {'aprovado': True})
                aprovado_ia = (op.recomendacao in ['STRONG_BUY', 'BUY']) or \
                             (op.recomendacao == 'WEAK_BUY' and op.odds >= 1.05)
                aprovado_gpt = gpt_resp.get('aprovado', True) if op.recomendacao == 'WEAK_BUY' else True
                
                if aprovado_ia and aprovado_gpt:
                    apostas_selecionadas.append(op)
                
                if len(apostas_selecionadas) >= MAX_APOSTAS_ATIVAS - len(apostas_ativas):
                    break
            
            if not apostas_selecionadas:
                print(f"\n😴 Nenhuma aposta aprovada pela IA")
                time.sleep(INTERVALO_LOOP)
                continue
            
            # FAZER APOSTAS
            print(f"\n{'='*70}")
            print(f"  🚀 EXECUTANDO {len(apostas_selecionadas)} APOSTAS SELECIONADAS")
            print(f"{'='*70}")
            
            for op in apostas_selecionadas:
                if len(get_apostas_ativas()) >= MAX_APOSTAS_ATIVAS:
                    break
                
                print(f"\n🎯 {op.time_casa} vs {op.time_visitante}")
                print(f"   IA Score: {op.score_total:.1f} | Rec: {op.recomendacao}")
                
                # APOSTA REAL NA BETFAIR
                print(f"   💰 Buscando odds reais e fazendo aposta...")
                
                sucesso, odds_real = obter_odds_e_apostar(op.market_id, op.selection_id, STAKE_PADRAO)
                
                if sucesso:
                    # Atualizar odds real
                    op.odds = odds_real
                    op.expected_value = AnalisadorIA.calcular_expected_value(
                        op.probabilidade_real, odds_real, STAKE_PADRAO
                    )
                    
                    # Salvar
                    aposta_id = salvar_aposta_ia(op)
                    print(f"   ✅ APOSTA #{aposta_id} SALVA")
                    print(f"   💰 Odds: {odds_real:.2f} | EV: R$ {op.expected_value:.2f}")
                else:
                    print(f"   ❌ Falha na aposta - veja logs [DEBUG] acima para detalhes do erro")
            
            print(f"\n[AGUARDAR] {INTERVALO_LOOP//60} minutos...")
            time.sleep(INTERVALO_LOOP)
            
    except KeyboardInterrupt:
        print("\n\n[STOP] Parado pelo usuario")
    except Exception as e:
        print(f"\n[ERRO] {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*70)
    print("  BOT IA FINALIZADO")
    print("="*70)
    
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
