#!/usr/bin/env python3
"""
START LIVE TRADING - Master script
Starts dashboard + live bot together
Usage: python START_LIVE_TRADING.py
"""
import asyncio
import subprocess
import sys
import os
from datetime import datetime

# Load .env file
import LOAD_ENV
LOAD_ENV.load_env()

# Check environment variables
required_vars = ['TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID']
missing = [v for v in required_vars if not os.getenv(v)]

if missing:
    print("="*70)
    print("ERROR: Missing environment variables")
    print("="*70)
    print("\nPlease check your .env file has:")
    for var in missing:
        print(f"  {var}=your_value")
    print("="*70)
    sys.exit(1)

print("="*70)
print("WINNING BOT v6.1 - LIVE TRADING LAUNCHER")
print("="*70)
print(f"\nTime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Mode: {os.getenv('TRADING_MODE', 'PAPER')} TRADING")
print(f"Dashboard: http://localhost:8080")
print()
print("Starting in 3 seconds...")
print("="*70)

import time
time.sleep(3)

# Start dashboard in background
print("\n[1/2] Starting dashboard server...")
dashboard_proc = subprocess.Popen(
    [sys.executable, 'dashboard_server.py'],
    cwd=os.path.dirname(os.path.abspath(__file__)),
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE
)

time.sleep(2)

# Start live trading bot
print("[2/2] Starting live trading bot...")
print()
print("="*70)

# Import and run live trader
from LIVE_TRADING_BOT import SecureLiveTrader

async def main():
    trader = SecureLiveTrader()
    await trader.connect_polymarket()
    await trader.run_live_trading(duration_minutes=30)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nStopped by user")
        print("Dashboard still running at http://localhost:8080")
        print("Press Ctrl+C again to kill dashboard")
