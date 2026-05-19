#!/usr/bin/env python3
"""
DEMO LIVE TRADING - Simulated Real-Time Data
Shows how bot performs with continuous market feed
"""
import asyncio
import random
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
logger = logging.getLogger('LiveTrading')

from ENHANCED_ULTIMATE_BOT import AllStrategies, TickRecorder, Config


class LiveTradingDemo:
    """Simulate live trading with realistic market data"""
    
    def __init__(self):
        self.strategies = AllStrategies()
        self.recorder = TickRecorder()
        self.balance = Config.INITIAL_BALANCE
        self.positions = {}
        self.trade_count = 0
        self.win_count = 0
        self.pnl = 0.0
        
    def generate_realistic_tick(self, hour: int, iteration: int) -> dict:
        """Generate realistic market tick based on hour"""
        
        # Base price with hour bias
        if hour == 4:  # Strong UP
            base = 0.48 + random.uniform(0, 0.04)
            trend = "UP_BIAS"
        elif hour == 7:  # UP
            base = 0.49 + random.uniform(0, 0.03)
            trend = "UP_BIAS"
        elif hour in [5, 8, 9, 10]:  # DOWN
            base = 0.52 + random.uniform(-0.04, 0)
            trend = "DOWN_BIAS"
        else:  # Neutral
            base = 0.50 + random.uniform(-0.02, 0.02)
            trend = "NEUTRAL"
        
        # Add some volatility
        noise = random.gauss(0, 0.01)
        price = max(0.01, min(0.99, base + noise))
        
        return {
            'market_id': f'BTC-5M-{hour}h-{iteration}',
            'price': price,
            'volume': random.uniform(500, 5000),
            'side': 'UP' if price > 0.50 else 'DOWN',
            'btc_price': 76000 + random.uniform(-200, 200),
            'trend': trend,
            'hour': hour
        }
    
    async def run_live_session(self, duration_seconds: int = 120):
        """Run live trading simulation"""
        
        logger.info("="*70)
        logger.info("LIVE TRADING DEMO - REALISTIC MARKET DATA")
        logger.info("="*70)
        logger.info(f"Starting Balance: ${self.balance:.2f}")
        logger.info(f"Duration: {duration_seconds} seconds")
        logger.info(f"Strategies: ALL 15 enabled")
        logger.info("\nPress Ctrl+C to stop\n")
        
        iteration = 0
        start_time = datetime.now()
        
        try:
            while (datetime.now() - start_time).seconds < duration_seconds:
                iteration += 1
                hour = datetime.now().hour
                
                # Generate realistic tick
                tick = self.generate_realistic_tick(hour, iteration)
                
                # Record tick
                self.recorder.record(
                    market_id=tick['market_id'],
                    price=tick['price'],
                    volume=tick['volume'],
                    side=tick['side'],
                    btc_price=tick['btc_price']
                )
                
                # Create market context
                recent_prices = [0.50, tick['price'] * 0.98, tick['price'] * 0.99, 
                               tick['price'], tick['price'] * 1.01]
                
                market = {
                    'market_id': tick['market_id'],
                    'yes_price': tick['price'],
                    'no_price': 1 - tick['price'],
                    'current_price': tick['price'],
                    'recent_high': tick['price'] * 1.05,
                    'recent_low': tick['price'] * 0.95,
                }
                
                context = {
                    'recent_prices': recent_prices,
                    'btc_move': (tick['btc_price'] - 76000) / 76000,
                    'outcome_history': ['UP', 'UP', 'DOWN'] if tick['trend'] == 'UP_BIAS' else ['DOWN', 'DOWN', 'UP'],
                    'oracle_data': {'magnitude': 0.20, 'direction': tick['side'], 'age_seconds': 3} if hour == 4 else {}
                }
                
                # Get signals from ALL strategies
                signals = self.strategies.analyze_all(market, context)
                
                # Log every 5th tick with signal
                if iteration % 5 == 0 and signals:
                    best = signals[0]
                    
                    if best.confidence >= 0.60:
                        logger.info(f"\n[TICK {iteration}] Hour {hour:02d}h | Price: ${tick['price']:.3f} | Trend: {tick['trend']}")
                        logger.info(f"  [SIGNAL] {best.strategy:20s} | {best.signal.value:10s} | Conf: {best.confidence:.1%} | Size: {best.size*100:.0f}%")
                        
                        # Simulate trade
                        await self._simulate_trade(best, tick)
                
                # Print status every 20 ticks
                if iteration % 20 == 0:
                    await self._print_status(iteration)
                
                await asyncio.sleep(0.5)  # 2 ticks per second
                
        except KeyboardInterrupt:
            logger.info("\n\n[STOP] Interrupted by user")
        
        # Final report
        await self._final_report(iteration)
    
    async def _simulate_trade(self, signal, tick):
        """Simulate executing a trade"""
        self.trade_count += 1
        
        # Simulate outcome based on confidence and trend
        should_win = random.random() < signal.confidence
        
        if signal.signal.value in ['BUY_UP', 'SELL_DOWN']:
            # Win if price goes up
            won = should_win and tick['trend'] in ['UP_BIAS', 'NEUTRAL']
        else:
            # Win if price goes down
            won = should_win and tick['trend'] in ['DOWN_BIAS', 'NEUTRAL']
        
        # Calculate PnL
        if won:
            pnl = signal.size * 0.08  # 8% profit
            self.win_count += 1
            emoji = "[WIN]"
        else:
            pnl = -signal.size * 0.04  # 4% loss
            emoji = "[LOSS]"
        
        self.pnl += pnl
        self.balance += pnl
        
        # Update strategy performance
        self.strategies.update_performance(signal.strategy, won, pnl)
        
        logger.info(f"  {emoji} Trade #{self.trade_count}: {signal.strategy} | PnL: ${pnl:+.3f}")
    
    async def _print_status(self, iteration):
        """Print current status"""
        wr = (self.win_count / self.trade_count * 100) if self.trade_count > 0 else 0
        
        logger.info(f"\n[STATUS] Ticks: {iteration} | Trades: {self.trade_count} | WR: {wr:.1f}% | Balance: ${self.balance:.2f} | PnL: ${self.pnl:+.2f}")
    
    async def _final_report(self, total_ticks):
        """Generate final report"""
        
        # Save ticks
        self.recorder._save()
        
        logger.info("\n" + "="*70)
        logger.info("LIVE TRADING SESSION COMPLETE")
        logger.info("="*70)
        
        logger.info(f"\n[PERFORMANCE SUMMARY]")
        logger.info(f"  Total Ticks: {total_ticks}")
        logger.info(f"  Total Trades: {self.trade_count}")
        logger.info(f"  Wins: {self.win_count}")
        logger.info(f"  Losses: {self.trade_count - self.win_count}")
        
        if self.trade_count > 0:
            wr = self.win_count / self.trade_count * 100
            logger.info(f"  Win Rate: {wr:.1f}%")
        
        logger.info(f"  Total PnL: ${self.pnl:+.2f}")
        logger.info(f"  Final Balance: ${self.balance:.2f}")
        logger.info(f"  Return: {(self.pnl / Config.INITIAL_BALANCE * 100):+.1f}%")
        
        # Strategy performance
        logger.info("\n[STRATEGY PERFORMANCE]")
        logger.info(self.strategies.generate_report())
        
        logger.info("\n[FILES SAVED]")
        logger.info(f"  - ticks/*.jsonl (recorded ticks)")
        logger.info(f"  - ultimatebot.log (detailed logs)")


async def main():
    demo = LiveTradingDemo()
    await demo.run_live_session(duration_seconds=60)  # 1 minute demo


if __name__ == "__main__":
    asyncio.run(main())
