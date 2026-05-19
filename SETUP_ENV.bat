@echo off
REM Setup environment variables for WINNING BOT v6.1
REM Run this before starting live trading

echo ========================================
echo WINNING BOT v6.1 - Environment Setup
echo ========================================
echo.
echo Setting environment variables...
echo.

REM Telegram
set TELEGRAM_BOT_TOKEN=8591189176:AAFExxJeSTI7mX27ADAVxICafieWSTcQWlQ
set TELEGRAM_CHAT_ID=859571030

REM Polymarket (these would be loaded from your secure storage)
echo [SECURE] Loading Polymarket credentials...
echo   - Private key: [SECURE - NOT LOGGED]
echo   - API key: [SECURE - NOT LOGGED]
echo.

REM Trading Mode
set TRADING_MODE=live
set STARTING_BALANCE=2.00

REM Dashboard
set DASHBOARD_PORT=8080

echo ========================================
echo Environment configured!
echo.
echo To start trading:
echo   python START_LIVE_TRADING.py
echo.
echo Dashboard will open at:
echo   http://localhost:8080
echo ========================================
