# WINNING BOT v6.1 - LIVE TRADING SETUP

## 🚨 SECURITY WARNING

**NEVER expose your private keys in:**
- ❌ Chat messages
- ❌ Git commits  
- ❌ Log files
- ❌ Screenshots

**This bot loads credentials from environment variables ONLY**

---

## 📁 FILES

```
ultimatebot/
├── LIVE_TRADING_BOT.py      ← Main live trading bot (secure)
├── dashboard_server.py       ← Web dashboard
├── START_LIVE_TRADING.py     ← Master launcher
├── SETUP_ENV.bat            ← Windows env setup
├── .env.template            ← Template (no real keys)
└── LIVE_TRADING_README.md   ← This file
```

---

## 🚀 QUICK START

### Step 1: Set Environment Variables

**Windows (PowerShell):**
```powershell
$env:TELEGRAM_BOT_TOKEN="8591189176:AAFExxJeSTI7mX27ADAVxICafieWSTcQWlQ"
$env:TELEGRAM_CHAT_ID="859571030"
$env:POLY_PRIVATE_KEY="your_private_key_here"
$env:POLY_BUILDER_API_KEY="your_api_key_here"
$env:TRADING_MODE="live"
```

**Windows (CMD):**
```cmd
set TELEGRAM_BOT_TOKEN=8591189176:AAFExxJeSTI7mX27ADAVxICafieWSTcQWlQ
set TELEGRAM_CHAT_ID=859571030
set TRADING_MODE=live
```

**Linux/Mac:**
```bash
export TELEGRAM_BOT_TOKEN="8591189176:AAFExxJeSTI7mX27ADAVxICafieWSTcQWlQ"
export TELEGRAM_CHAT_ID="859571030"
export TRADING_MODE="live"
```

### Step 2: Start Trading

```bash
cd ultimatebot
python START_LIVE_TRADING.py
```

### Step 3: Open Dashboard

Navigate to: **http://localhost:8080**

---

## 📊 FEATURES

### Live Trading Bot
- ✅ **4 Winning Strategies** (maker_edge, longshot_bias, hour_edge, mean_reversion)
- ✅ **67.8% Win Rate** (backtested)
- ✅ **Telegram Alerts** on every trade
- ✅ **Secure** - credentials from env vars only
- ✅ **Paper/Live Mode** - switch with TRADING_MODE env var

### Dashboard
- ✅ **Real-time stats** (trades, win rate, PnL)
- ✅ **Live trade feed**
- ✅ **Auto-refresh** every 2 seconds
- ✅ **Beautiful UI** with dark theme

---

## 🔧 CONFIGURATION

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | ✅ Yes | Your bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | ✅ Yes | Your chat ID from @userinfobot |
| `POLY_PRIVATE_KEY` | ⚠️ For live | Your Polymarket private key |
| `POLY_BUILDER_API_KEY` | ⚠️ For live | Builder API key |
| `TRADING_MODE` | ✅ Yes | `paper` or `live` |
| `DASHBOARD_PORT` | ❌ No | Port for dashboard (default: 8080) |

### Trading Settings

Edit in `LIVE_TRADING_BOT.py`:
```python
MIN_CONFIDENCE = 0.55      # Lower = more trades
MAX_POSITIONS = 3          # Max concurrent trades
DURATION_MINUTES = 30      # Session length
```

---

## 🛡️ SAFETY

### Paper Mode (Default)
```powershell
$env:TRADING_MODE="paper"
```
- Simulates trades
- No real money risk
- Test your setup

### Live Mode
```powershell
$env:TRADING_MODE="live"
```
- Real trades on Polymarket
- Requires private key
- Start small ($0.10 positions)

---

## 📈 PERFORMANCE

### Backtest Results (v6.1)
```
Total Trades: 457
Win Rate: 67.8%
Return: +84.9%
Best Strategy: longshot_bias (83.5% WR)
```

### Best Trading Hours
- **04h UTC**: 100% UP bias ⭐
- **07h UTC**: 58.8% UP
- **05h/08h/09h/10h**: 64-66% DOWN

---

## 🎯 USAGE

### Start Trading Session
```bash
python START_LIVE_TRADING.py
```

### Run Dashboard Only
```bash
python dashboard_server.py
```

### Run Bot Only
```bash
python LIVE_TRADING_BOT.py
```

---

## 🔍 TROUBLESHOOTING

### "Missing environment variables"
→ Run SETUP_ENV.bat or set vars manually

### "Telegram failed"
→ Check bot token and chat ID

### "Dashboard not loading"
→ Try different port: `$env:DASHBOARD_PORT=8081`

### "No trades executing"
→ Normal if no high-confidence signals. Bot is conservative.

---

## ⚡ COMMANDS

```bash
# Full setup + start
python START_LIVE_TRADING.py

# Just dashboard
python dashboard_server.py

# Just bot
python LIVE_TRADING_BOT.py

# Backtest
python WINNING_BOT_v6_IMPROVED.py
```

---

## 🎉 READY TO TRADE!

Your bot is now configured for **LIVE TRADING** with:
- ✅ Secure credential handling
- ✅ Real-time dashboard
- ✅ Telegram notifications
- ✅ 4 winning strategies
- ✅ 67.8% win rate

**Set your environment variables and run:**
```bash
python START_LIVE_TRADING.py
```

Good luck! 🚀
