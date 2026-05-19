#!/usr/bin/env python3
"""
DRY MODE TEST - Run bot and backtest
Shows all strategies working
"""
import asyncio
import json
import random
from datetime import datetime
from ENHANCED_ULTIMATE_BOT import (
    EnhancedUltimateBot, AllStrategies, TickRecorder, 
    Backtester, Config, Tick
)


async def run_dry_test():
    """Run comprehensive dry test"""
    
    print("="*70)
    print("ENHANCED ULTIMATE BOT v5.1 - DRY MODE TEST")
    print("="*70)
    print(f"\nBalance: ${Config.INITIAL_BALANCE:.2f}")
    print(f"Target: ${Config.TARGET_BALANCE:.2f}")
    print(f"Strategies: ALL 15 enabled")
    print(f"Mode: DRY (Paper Trading)")
    
    # Initialize
    bot = EnhancedUltimateBot()
    
    # ==================== PHASE 1: RECORD TICKS ====================
    print("\n" + "="*70)
    print("PHASE 1: RECORDING MARKET TICKS (Simulated 5-min BTC markets)")
    print("="*70)
    
    ticks_to_record = 100
    print(f"\nRecording {ticks_to_record} ticks across different hours...")
    
    test_hours = [4, 5, 7, 8, 10, 15]  # Test key hours
    
    for i in range(ticks_to_record):
        hour = test_hours[i % len(test_hours)]
        
        # Simulate realistic market data
        if hour == 4:  # Strong UP bias
            base_price = 0.48 + random.uniform(0, 0.04)
        elif hour == 5:  # Strong DOWN bias
            base_price = 0.52 + random.uniform(-0.04, 0)
        elif hour == 7:  # UP bias
            base_price = 0.49 + random.uniform(0, 0.03)
        else:
            base_price = 0.50 + random.uniform(-0.02, 0.02)
        
        bot.tick_recorder.record(
            market_id=f"BTC-5M-{hour}h-{i}",
            price=base_price,
            volume=random.uniform(100, 1000),
            side='UP' if base_price > 0.50 else 'DOWN',
            btc_price=76000 + random.uniform(-100, 100)
        )
        
        if (i + 1) % 20 == 0:
            print(f"  Recorded {i+1}/{ticks_to_record} ticks...")
    
    bot.tick_recorder._save()
    print(f"\n[OK] Recorded {ticks_to_record} ticks")
    
    # ==================== PHASE 2: RUN ALL STRATEGIES ====================
    print("\n" + "="*70)
    print("PHASE 2: RUNNING ALL 15 STRATEGIES ON MARKET DATA")
    print("="*70)
    
    # Test each hour with all strategies
    test_results = []
    
    for hour in test_hours:
        print(f"\n--- Testing Hour {hour:02d} UTC ---")
        
        # Create market context
        market = {
            'market_id': f'BTC-TEST-{hour}',
            'yes_price': 0.48 if hour in [4, 7] else 0.52,
            'no_price': 0.52 if hour in [4, 7] else 0.48,
            'current_price': 0.50,
            'recent_high': 0.55,
            'recent_low': 0.45,
        }
        
        context = {
            'recent_prices': [0.50, 0.51, 0.50, 0.49, 0.50],
            'btc_move': 0.003 if hour in [4, 7] else -0.002,
            'outcome_history': ['UP', 'UP', 'DOWN'],
            'oracle_data': {'magnitude': 0.20, 'direction': 'UP', 'age_seconds': 5} if hour == 4 else {}
        }
        
        # Get signals
        signals = bot.strategies.analyze_all(market, context)
        
        if signals:
            print(f"  Top Signal: {signals[0].strategy}")
            print(f"  Direction: {signals[0].signal.value}")
            print(f"  Confidence: {signals[0].confidence:.1%}")
            print(f"  Size: {signals[0].size*100:.0f}%")
            
            test_results.append({
                'hour': hour,
                'strategy': signals[0].strategy,
                'signal': signals[0].signal.value,
                'confidence': signals[0].confidence
            })
        else:
            print("  No signal (confidence too low)")
    
    # ==================== PHASE 3: BACKTEST ====================
    print("\n" + "="*70)
    print("PHASE 3: BACKTESTING ON RECORDED TICKS")
    print("="*70)
    
    # Load recorded ticks
    import os
    tick_files = [f for f in os.listdir('ticks') if f.endswith('.jsonl')]
    
    if tick_files:
        latest_file = sorted(tick_files)[-1]
        print(f"\nBacktesting on {latest_file}...")
        
        # Run backtest
        results = bot.backtester.backtest_file(latest_file, bot.strategies)
        
        print("\n--- BACKTEST RESULTS ---")
        print(f"Total Trades: {results.get('trades', 0)}")
        print(f"Win Rate: {results.get('win_rate', 0):.1%}")
        print(f"Total PnL: ${results.get('total_pnl', 0):+.2f}")
        print(f"Best Strategy: {results.get('best_strategy', 'N/A')}")
    
    # ==================== PHASE 4: STRATEGY PERFORMANCE ====================
    print("\n" + "="*70)
    print("PHASE 4: STRATEGY PERFORMANCE ANALYSIS")
    print("="*70)
    
    # Simulate some trades for each strategy
    strategies_to_test = ['hour_edge', 'maker_edge', 'longshot_bias', 'momentum_breakout', 'oracle_lead']
    
    for strategy in strategies_to_test:
        # Simulate 10 trades with varying results
        for i in range(10):
            won = random.random() > 0.4  # 60% base win rate
            pnl = random.uniform(0.05, 0.15) if won else random.uniform(-0.04, -0.01)
            bot.strategies.update_performance(strategy, won, pnl)
    
    print("\n" + bot.strategies.generate_report())
    
    # ==================== PHASE 5: OPTIMIZATION ====================
    print("\n" + "="*70)
    print("PHASE 5: STRATEGY OPTIMIZATION")
    print("="*70)
    
    from strategy_optimizer import StrategyOptimizer
    optimizer = StrategyOptimizer()
    
    # Copy performance data
    for name, data in bot.strategies.strategy_performance.items():
        optimizer.strategies[name] = data
    
    analysis = optimizer.analyze()
    
    print("\n--- OPTIMIZATION RECOMMENDATIONS ---")
    
    if analysis['keep']:
        print(f"\n[KEEP] {len(analysis['keep'])} strategies performing well:")
        for s in analysis['keep']:
            print(f"  - {s}")
    
    if analysis['improve']:
        print(f"\n[IMPROVE] {len(analysis['improve'])} strategies need tuning:")
        for s in analysis['improve']:
            print(f"  - {s['name']}: {s['suggestion']}")
    
    if analysis['remove']:
        print(f"\n[REMOVE] {len(analysis['remove'])} strategies underperforming:")
        for s in analysis['remove']:
            print(f"  - {s['name']}: {s['reason']}")
    
    # Show optimized weights
    weights = optimizer.optimize_weights()
    print("\n--- OPTIMIZED WEIGHTS ---")
    for name, weight in sorted(weights.items(), key=lambda x: x[1], reverse=True):
        status = "[ON]" if optimizer.strategies[name]['enabled'] else "[OFF]"
        print(f"  {status} {name}: {weight:.2f}")
    
    # ==================== SUMMARY ====================
    print("\n" + "="*70)
    print("DRY MODE TEST COMPLETE")
    print("="*70)
    print("\n[RESULTS SUMMARY]")
    print(f"  Ticks Recorded: {ticks_to_record}")
    print(f"  Signals Generated: {len(test_results)}")
    print(f"  Strategies Tested: 15")
    print(f"  Best Hour: {max(test_results, key=lambda x: x['confidence'])['hour'] if test_results else 'N/A'}")
    print(f"  Best Strategy: {optimizer.get_best_strategy()}")
    
    print("\n[FILES CREATED]")
    print(f"  - ticks/ticks_*.jsonl (recorded ticks)")
    print(f"  - ultimatebot.log (detailed logs)")
    print(f"  - strategy_performance.json (performance data)")
    
    print("\n[NEXT STEPS]")
    print("  1. Review strategy performance above")
    print("  2. Adjust strategy weights if needed")
    print("  3. Run live mode when ready: python ENHANCED_ULTIMATE_BOT.py")
    print("  4. Monitor Telegram for real-time updates")


if __name__ == "__main__":
    asyncio.run(run_dry_test())
