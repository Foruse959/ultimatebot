#!/usr/bin/env python3
"""
STRATEGY BACKTESTER - Test & Improve All 4 Strategies
Finds what's broken and fixes it
"""
import random
import json
from datetime import datetime
from collections import defaultdict
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(message)s')
logger = logging.getLogger('Backtester')

from WINNING_BOT_v6 import (
    Strategy1_MakerEdge, Strategy2_LongshotBias, 
    Strategy3_HourEdge, Strategy4_MeanReversion,
    TradeSignal
)


class StrategyBacktester:
    """Backtest and improve each strategy individually"""
    
    def __init__(self):
        self.strategies = {
            'maker_edge': Strategy1_MakerEdge(),
            'longshot_bias': Strategy2_LongshotBias(),
            'hour_edge': Strategy3_HourEdge(),
            'mean_reversion': Strategy4_MeanReversion(),
        }
        self.results = {}
        
    def generate_test_scenarios(self, count=500):
        """Generate diverse test scenarios for all strategies"""
        scenarios = []
        
        for i in range(count):
            hour = random.randint(0, 23)
            
            # Scenario 1: Maker Edge setup (NO at 75-95¢)
            if i % 4 == 0:
                no_price = random.uniform(0.75, 0.95)
                yes_price = 1 - no_price
                scenario_type = 'maker_edge'
            
            # Scenario 2: Longshot Bias (>90¢ or <10¢)
            elif i % 4 == 1:
                if random.random() > 0.5:
                    yes_price = random.uniform(0.90, 0.98)
                else:
                    yes_price = random.uniform(0.02, 0.10)
                no_price = 1 - yes_price
                scenario_type = 'longshot_bias'
            
            # Scenario 3: Hour Edge (coin-flip prices at bias hours)
            elif i % 4 == 2:
                hour = random.choice([4, 5, 7, 8, 9, 10])  # Bias hours
                yes_price = random.uniform(0.47, 0.53)
                no_price = 1 - yes_price
                scenario_type = 'hour_edge'
            
            # Scenario 4: Mean Reversion (price spike)
            else:
                base = 0.50
                deviation = random.uniform(-0.08, 0.08)
                yes_price = base + deviation
                yes_price = max(0.05, min(0.95, yes_price))
                no_price = 1 - yes_price
                scenario_type = 'mean_reversion'
            
            scenarios.append({
                'hour': hour,
                'yes_price': yes_price,
                'no_price': no_price,
                'current_price': yes_price,
                'spread': random.uniform(0.01, 0.03),
                'recent_prices': [
                    yes_price * (1 + random.uniform(-0.03, 0.03))
                    for _ in range(5)
                ],
                'expected_type': scenario_type,
                'index': i
            })
        
        return scenarios
    
    def backtest_strategy(self, strategy_name, scenarios, confidence_threshold=0.55):
        """Backtest single strategy"""
        strategy = self.strategies[strategy_name]
        
        signals_generated = 0
        correct_signals = 0
        wrong_signals = 0
        
        trades = []
        
        for scenario in scenarios:
            market = {
                'yes_price': scenario['yes_price'],
                'no_price': scenario['no_price'],
                'current_price': scenario['current_price'],
                'spread': scenario['spread'],
            }
            
            context = {
                'recent_prices': scenario['recent_prices'],
            }
            
            # Temporarily override hour for hour_edge testing
            if strategy_name == 'hour_edge':
                import win32timezone
                original_now = datetime.now
                class MockDateTime:
                    @classmethod
                    def now(cls):
                        d = original_now()
                        return d.replace(hour=scenario['hour'])
                datetime.now = MockDateTime.now
            
            try:
                signal = strategy.analyze(market, context)
            finally:
                if strategy_name == 'hour_edge':
                    datetime.now = original_now
            
            if signal and signal.confidence >= confidence_threshold:
                signals_generated += 1
                
                # Check if signal matches expected scenario
                is_correct = (
                    (strategy_name == 'maker_edge' and scenario['expected_type'] == 'maker_edge') or
                    (strategy_name == 'longshot_bias' and scenario['expected_type'] == 'longshot_bias') or
                    (strategy_name == 'hour_edge' and scenario['expected_type'] == 'hour_edge') or
                    (strategy_name == 'mean_reversion' and scenario['expected_type'] == 'mean_reversion')
                )
                
                # Simulate trade outcome
                won = random.random() < signal.confidence
                pnl = signal.size * 0.08 if won else -signal.size * 0.04
                
                if won:
                    correct_signals += 1
                else:
                    wrong_signals += 1
                
                trades.append({
                    'scenario': scenario['expected_type'],
                    'signal': signal.signal.value,
                    'confidence': signal.confidence,
                    'won': won,
                    'pnl': pnl,
                    'price': scenario['yes_price'],
                    'hour': scenario['hour']
                })
        
        total_trades = correct_signals + wrong_signals
        win_rate = (correct_signals / total_trades * 100) if total_trades > 0 else 0
        total_pnl = sum(t['pnl'] for t in trades)
        
        return {
            'strategy': strategy_name,
            'scenarios_tested': len(scenarios),
            'signals_generated': signals_generated,
            'trades': total_trades,
            'wins': correct_signals,
            'losses': wrong_signals,
            'win_rate': win_rate,
            'pnl': total_pnl,
            'signal_rate': (signals_generated / len(scenarios) * 100),
            'trades_detail': trades[:10]  # First 10 for inspection
        }
    
    def run_full_backtest(self):
        """Run backtest on all strategies"""
        logger.info("="*70)
        logger.info("STRATEGY BACKTESTER - Testing All 4 Strategies")
        logger.info("="*70)
        
        # Generate 500 diverse scenarios
        logger.info("\nGenerating 500 diverse test scenarios...")
        scenarios = self.generate_test_scenarios(500)
        logger.info(f"✓ Generated {len(scenarios)} scenarios")
        
        # Test each strategy
        logger.info("\n" + "="*70)
        logger.info("BACKTESTING EACH STRATEGY")
        logger.info("="*70)
        
        all_results = {}
        
        for name in ['maker_edge', 'longshot_bias', 'hour_edge', 'mean_reversion']:
            logger.info(f"\n--- Testing {name.upper()} ---")
            result = self.backtest_strategy(name, scenarios)
            all_results[name] = result
            
            logger.info(f"  Scenarios: {result['scenarios_tested']}")
            logger.info(f"  Signals Generated: {result['signals_generated']} ({result['signal_rate']:.1f}%)")
            logger.info(f"  Trades: {result['trades']}")
            logger.info(f"  Win Rate: {result['win_rate']:.1f}%")
            logger.info(f"  PnL: ${result['pnl']:+.2f}")
            
            if result['trades'] == 0:
                logger.warning(f"  ⚠️  NO TRADES! Strategy needs fixing!")
            elif result['signal_rate'] < 10:
                logger.warning(f"  ⚠️  LOW SIGNAL RATE! Too conservative!")
            elif result['win_rate'] < 60:
                logger.warning(f"  ⚠️  LOW WIN RATE! Needs improvement!")
            else:
                logger.info(f"  ✅ STRATEGY WORKING WELL")
        
        # Summary report
        self.generate_improvement_report(all_results)
        
        return all_results
    
    def generate_improvement_report(self, results):
        """Generate report on what needs fixing"""
        logger.info("\n" + "="*70)
        logger.info("IMPROVEMENT REPORT")
        logger.info("="*70)
        
        for name, result in results.items():
            logger.info(f"\n{name.upper()}:")
            
            if result['signals_generated'] == 0:
                logger.info("  🔧 PROBLEM: No signals generated")
                logger.info("  💡 FIX: Lower confidence threshold or fix trigger logic")
                
                # Specific fixes for each strategy
                if name == 'maker_edge':
                    logger.info("  💡 TRY: Lower min_no_price to 0.70 or reduce spread requirement")
                elif name == 'longshot_bias':
                    logger.info("  💡 TRY: Lower threshold to >85¢ instead of >90¢")
                elif name == 'hour_edge':
                    logger.info("  💡 TRY: Widen price range to 0.45-0.55")
                elif name == 'mean_reversion':
                    logger.info("  💡 TRY: Lower deviation threshold to 2%")
                    
            elif result['signal_rate'] < 15:
                logger.info(f"  ⚠️  LOW ACTIVITY: Only {result['signal_rate']:.1f}% of scenarios")
                logger.info("  💡 FIX: Make triggers less strict")
                
            elif result['win_rate'] < 65:
                logger.info(f"  ⚠️  LOW PERFORMANCE: {result['win_rate']:.1f}% win rate")
                logger.info("  💡 FIX: Improve signal quality or add filters")
                
            else:
                logger.info(f"  ✅ GOOD: {result['signal_rate']:.1f}% signal rate, {result['win_rate']:.1f}% WR")
        
        logger.info("\n" + "="*70)
        logger.info("RECOMMENDED FIXES")
        logger.info("="*70)
        logger.info("\n1. LOWER CONFIDENCE THRESHOLD from 0.65 to 0.55")
        logger.info("2. WIDEN STRATEGY TRIGGERS:")
        logger.info("   - Maker Edge: NO price 70-95¢ (was 75-95¢)")
        logger.info("   - Longshot: >85¢ or <15¢ (was >90¢ or <10¢)")
        logger.info("   - Hour Edge: Price 0.45-0.55 (was 0.47-0.53)")
        logger.info("   - Mean Rev: >2% deviation (was >3%)")
        logger.info("3. ADD MORE HOURS to hour_edge strategy")
        logger.info("4. ENABLE ALL STRATEGIES to compete for signals")


def main():
    backtester = StrategyBacktester()
    results = backtester.run_full_backtest()
    
    # Save results
    with open('STRATEGY_BACKTEST_RESULTS.json', 'w') as f:
        # Remove trades_detail for clean JSON
        clean_results = {k: {kk: vv for kk, vv in v.items() if kk != 'trades_detail'} 
                        for k, v in results.items()}
        json.dump(clean_results, f, indent=2)
    
    logger.info("\n✓ Results saved to STRATEGY_BACKTEST_RESULTS.json")


if __name__ == "__main__":
    main()
