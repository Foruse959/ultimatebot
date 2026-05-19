#!/usr/bin/env python3
"""
DASHBOARD SERVER - Real-time trading dashboard
Web interface for monitoring live trades
"""
import asyncio
import json
from datetime import datetime
from aiohttp import web

# CORS support - install with: pip install aiohttp-cors
try:
    import aiohttp_cors
    CORS_AVAILABLE = True
except ImportError:
    CORS_AVAILABLE = False


class TradingDashboard:
    """Real-time trading dashboard"""
    
    def __init__(self, port=8080):
        self.port = port
        self.app = web.Application()
        self.trades = []
        self.stats = {
            'total_trades': 0,
            'win_rate': 0,
            'pnl': 0,
            'balance': 2.00,
            'status': 'INITIALIZING'
        }
        self.setup_routes()
        
    def setup_routes(self):
        """Setup web routes"""
        self.app.router.add_get('/', self.index)
        self.app.router.add_get('/api/stats', self.get_stats)
        self.app.router.add_get('/api/trades', self.get_trades)
        self.app.router.add_post('/api/update', self.update_stats)
        
        # Enable CORS if available
        if CORS_AVAILABLE:
            cors = aiohttp_cors.setup(self.app, defaults={
                "*": aiohttp_cors.ResourceOptions(
                    allow_credentials=True,
                    expose_headers="*",
                    allow_headers="*",
                )
            })
            for route in list(self.app.router.routes()):
                cors.add(route)
    
    async def index(self, request):
        """Serve dashboard HTML"""
        html = '''
<!DOCTYPE html>
<html>
<head>
    <title>WINNING BOT v6.1 - Live Dashboard</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white;
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        h1 {
            text-align: center;
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .subtitle {
            text-align: center;
            opacity: 0.8;
            margin-bottom: 30px;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: rgba(255,255,255,0.1);
            border-radius: 15px;
            padding: 25px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255,255,255,0.2);
            transition: transform 0.3s;
        }
        .stat-card:hover {
            transform: translateY(-5px);
        }
        .stat-label {
            font-size: 0.9em;
            opacity: 0.7;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .stat-value {
            font-size: 2.5em;
            font-weight: bold;
            margin-top: 10px;
        }
        .positive { color: #4ade80; }
        .negative { color: #f87171; }
        .neutral { color: #fbbf24; }
        .status-badge {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.8em;
            font-weight: bold;
        }
        .status-live {
            background: #4ade80;
            color: #064e3b;
        }
        .status-paper {
            background: #fbbf24;
            color: #78350f;
        }
        .trades-section {
            background: rgba(255,255,255,0.1);
            border-radius: 15px;
            padding: 25px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255,255,255,0.2);
        }
        .trades-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        .trade-item {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr 1fr 1fr;
            gap: 10px;
            padding: 15px;
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
            margin-bottom: 10px;
            transition: background 0.3s;
        }
        .trade-item:hover {
            background: rgba(255,255,255,0.1);
        }
        .trade-win {
            border-left: 4px solid #4ade80;
        }
        .trade-loss {
            border-left: 4px solid #f87171;
        }
        .last-updated {
            text-align: center;
            margin-top: 20px;
            opacity: 0.6;
            font-size: 0.9em;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .live-indicator {
            display: inline-block;
            width: 10px;
            height: 10px;
            background: #4ade80;
            border-radius: 50%;
            margin-right: 10px;
            animation: pulse 2s infinite;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 WINNING BOT v6.1</h1>
        <p class="subtitle">
            <span class="live-indicator"></span>
            Live Trading Dashboard
        </p>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">Status</div>
                <div class="stat-value">
                    <span id="status" class="status-badge status-paper">PAPER</span>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Total Trades</div>
                <div class="stat-value" id="total-trades">0</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Win Rate</div>
                <div class="stat-value neutral" id="win-rate">0%</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Balance</div>
                <div class="stat-value" id="balance">$2.00</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">PnL</div>
                <div class="stat-value" id="pnl">$0.00</div>
            </div>
        </div>
        
        <div class="trades-section">
            <div class="trades-header">
                <h2>Recent Trades</h2>
                <span id="trade-count">0 trades</span>
            </div>
            <div id="trades-list">
                <p style="text-align: center; opacity: 0.6;">No trades yet...</p>
            </div>
        </div>
        
        <p class="last-updated">Last updated: <span id="last-update">--</span></p>
    </div>
    
    <script>
        async function fetchStats() {
            try {
                const response = await fetch('/api/stats');
                const data = await response.json();
                
                document.getElementById('total-trades').textContent = data.total_trades;
                document.getElementById('win-rate').textContent = data.win_rate.toFixed(1) + '%';
                document.getElementById('balance').textContent = '$' + data.balance.toFixed(2);
                document.getElementById('pnl').textContent = '$' + data.pnl.toFixed(2);
                document.getElementById('status').textContent = data.status;
                document.getElementById('status').className = 'status-badge ' + 
                    (data.status === 'LIVE' ? 'status-live' : 'status-paper');
                document.getElementById('last-update').textContent = new Date().toLocaleTimeString();
            } catch (e) {
                console.error('Failed to fetch stats:', e);
            }
        }
        
        async function fetchTrades() {
            try {
                const response = await fetch('/api/trades');
                const trades = await response.json();
                
                document.getElementById('trade-count').textContent = trades.length + ' trades';
                
                const list = document.getElementById('trades-list');
                if (trades.length === 0) {
                    list.innerHTML = '<p style="text-align: center; opacity: 0.6;">No trades yet...</p>';
                    return;
                }
                
                list.innerHTML = trades.slice(-10).reverse().map(t => `
                    <div class="trade-item trade-${t.result || 'pending'}">
                        <div><strong>${t.strategy}</strong></div>
                        <div>${t.action}</div>
                        <div>$${t.price.toFixed(3)}</div>
                        <div>${(t.confidence * 100).toFixed(1)}%</div>
                        <div>${new Date(t.timestamp).toLocaleTimeString()}</div>
                    </div>
                `).join('');
            } catch (e) {
                console.error('Failed to fetch trades:', e);
            }
        }
        
        // Update every 2 seconds
        setInterval(() => {
            fetchStats();
            fetchTrades();
        }, 2000);
        
        // Initial load
        fetchStats();
        fetchTrades();
    </script>
</body>
</html>
        '''
        return web.Response(text=html, content_type='text/html')
    
    async def get_stats(self, request):
        """Get current stats"""
        return web.json_response(self.stats)
    
    async def get_trades(self, request):
        """Get recent trades"""
        return web.json_response(self.trades)
    
    async def update_stats(self, request):
        """Update stats from trading bot"""
        data = await request.json()
        self.stats.update(data)
        if 'trade' in data:
            self.trades.append(data['trade'])
        return web.json_response({'status': 'ok'})
    
    async def start(self):
        """Start dashboard server"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, 'localhost', self.port)
        await site.start()
        print(f"\nDashboard running at: http://localhost:{self.port}")
        print(f"   Open in your browser to monitor live trades\n")


# For importing
if __name__ == "__main__":
    dashboard = TradingDashboard()
    asyncio.run(dashboard.start())
    
    # Keep running
    try:
        while True:
            asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nDashboard stopped")
