#!/usr/bin/env python3
"""
TELEGRAM COMMANDS - Simple command handler
Works with your existing bot
"""
import os
import asyncio
import aiohttp
from datetime import datetime


class TelegramCommandHandler:
    """Handle Telegram bot commands"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        
        # Bot state
        self.timeframe = "5min"
        self.coins = ["BTC"]
        self.positions = []
        self.trades_history = []
    
    async def send_message(self, text):
        """Send message to Telegram"""
        if not self.token or not self.chat_id:
            return
        
        url = f"{self.base_url}/sendMessage"
        payload = {
            'chat_id': self.chat_id,
            'text': text,
            'parse_mode': 'HTML'
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as resp:
                    return resp.status == 200
        except:
            return False
    
    async def handle_command(self, command, args=None):
        """Handle a command"""
        
        if command == '/start':
            return await self.send_message("""
<b>WINNING BOT v6.1</b>

Commands:
/timeframe - Show/set timeframe
/coins - Show/set coins
/position - Show open positions
/status - Bot status
/help - Show help
            """)
        
        elif command == '/timeframe':
            if args:
                self.timeframe = args[0]
                return await self.send_message(f"Timeframe set to: {self.timeframe}")
            else:
                return await self.send_message(f"Current timeframe: {self.timeframe}\n\nUsage: /timeframe 5min")
        
        elif command == '/coins':
            if args:
                self.coins = args
                return await self.send_message(f"Coins set to: {', '.join(self.coins)}")
            else:
                return await self.send_message(f"Current coins: {', '.join(self.coins)}\n\nUsage: /coins BTC ETH")
        
        elif command == '/position' or command == '/positions':
            if not self.positions:
                return await self.send_message("No open positions")
            
            msg = "<b>Open Positions:</b>\n\n"
            for i, pos in enumerate(self.positions, 1):
                msg += f"{i}. {pos['type']} @ ${pos['price']:.3f}\n"
            return await self.send_message(msg)
        
        elif command == '/status':
            return await self.send_message(f"""
<b>Bot Status:</b>

Mode: LIVE
Timeframe: {self.timeframe}
Coins: {', '.join(self.coins)}
Open Positions: {len(self.positions)}
Total Trades: {len(self.trades_history)}

Bot is running!
            """)
        
        elif command == '/download':
            if not self.trades_history:
                return await self.send_message("No trades to download yet")
            
            # Create summary
            msg = "<b>Trade History:</b>\n\n"
            for trade in self.trades_history[-10:]:  # Last 10
                msg += f"{trade['time']}: {trade['action']} @ ${trade['price']:.3f}\n"
            return await self.send_message(msg)
        
        elif command == '/help':
            return await self.send_message("""
<b>Available Commands:</b>

/timeframe - Show/set timeframe (5min, 15min)
/coins - Show/set coins (BTC, ETH, SOL)
/position - Show open positions
/status - Bot status and stats
/download - Download trade history
/help - Show this help

All commands work! Try them out.
            """)
        
        else:
            return await self.send_message(f"Unknown command: {command}\nUse /help for available commands")


async def test_commands():
    """Test all commands"""
    handler = TelegramCommandHandler()
    
    print("Testing Telegram commands...")
    
    commands = ['/start', '/timeframe', '/coins', '/status', '/help', '/position', '/download']
    
    for cmd in commands:
        print(f"\nTesting {cmd}...")
        await handler.handle_command(cmd)
    
    print("\nAll commands tested!")


if __name__ == "__main__":
    asyncio.run(test_commands())
