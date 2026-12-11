# 🤖 Bot Trading IA - Deploy no Servidor Linux

## 📁 Estrutura de arquivos

```
betfair_bot/
├── bot_trading_ia.py          ← Bot principal
├── betfair_connection.py      ← Conexão com Betfair
├── .env                       ← Credenciais (editar!)
├── certificado/
│   ├── app-key.crt            ← Certificado SSL
│   └── app-key.key            ← Chave privada
└── requirements_bot.txt       ← Dependências
```

## ⚙️ Instalação

```bash
# 1. Instalar Python 3.9+
sudo apt update && sudo apt install python3 python3-pip -y

# 2. Instalar dependências
pip3 install -r requirements_bot.txt

# 3. Editar credenciais
nano .env
```

## 📝 Conteúdo do .env

```
BETFAIR_USERNAME=seu_usuario
BETFAIR_PASSWORD=sua_senha
BETFAIR_APP_KEY=sua_app_key
API_FOOTBALL_KEY=sua_chave_api_football
OPENROUTER_API_KEY=sua_chave_openrouter
CERT_PATH=./certificado/app-key.crt
KEY_PATH=./certificado/app-key.key
```

## ▶️ Executar

```bash
# Executar direto
python3 bot_trading_ia.py

# Executar em background (continua mesmo fechando o terminal)
nohup python3 bot_trading_ia.py > bot.log 2>&1 &

# Ver logs em tempo real
tail -f bot.log

# Parar o bot
kill $(cat bot.pid)
# ou
pkill -f bot_trading_ia.py
```

## 🕐 Executar como serviço (systemd)

```bash
# Criar serviço
sudo nano /etc/systemd/system/betfair-bot.service
```

Conteúdo do serviço:
```ini
[Unit]
Description=Betfair Trading Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/betfair_bot
ExecStart=/usr/bin/python3 bot_trading_ia.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Ativar e iniciar
sudo systemctl daemon-reload
sudo systemctl enable betfair-bot
sudo systemctl start betfair-bot

# Ver status
sudo systemctl status betfair-bot

# Ver logs
journalctl -u betfair-bot -f
```

## ⚠️ Atenção

- O arquivo `.env` contém senhas — **nunca compartilhe**
- Os certificados `app-key.crt` e `app-key.key` são pessoais
- O bot opera nos horários: **9-12h e 15-00h (BRT)**
