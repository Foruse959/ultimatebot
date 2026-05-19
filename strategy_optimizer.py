#!/usr/bin/env python3
"""
STRATEGY OPTIMIZER
Tests, ranks, and optimizes all strategies
Removes bad strategies, improves good ones
"""
import json
import os
from datetime import datetime
from typing import Dict, List
import numpy as np


class StrategyOptimizer:
    """
    Optimizes trading strategies through backtesting and analysis
    """
    
    def __init__(self, performance_file: str = 'strategy_performance.json'):
        self.performance_file = performance_file
        self.strategies: Dict[str, Dict] = {}
        self.load()
    
    def load(self):
        """Load strategy performance data"""
        if os.path.exists(self.performance_file):
            with open(self.performance_file, 'r') as f:
                self.strategies = json.load(f)
        else:
            # Initialize all strategies
            self.strategies = {
                'maker_edge': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.15},
                'longshot_bias': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.15},
                'mean_reversion': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.12},
                'momentum_breakout': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.12},
                'oracle_lead': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.10},
                'hour_edge': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.12},
                'scalping': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.10},
                'flash_crash': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.08},
                'btc_correlation': {'enabled': True, 'trades': 0, 'wins': 0, 'pnl': 0.0, 'weight': 0.06},
            }
            self.save()
    
    def save(self):
        """Save strategy performance"""
        with open(self.performance_file, 'w') as f:
            json.dump(self.strategies, f, indent=2)
    
    def record_trade(self, strategy_name: str, won: bool, pnl: float):
        """Record trade result"""
        if strategy_name not in self.strategies:
            return
        
        s = self.strategies[strategy_name]
        s['trades'] += 1
        if won:
            s['wins'] += 1
        s['pnl'] += pnl
        s['last_updated'] = datetime.now().isoformat()
        
        self.save()
    
    def analyze(self) -> Dict:
        """Analyze all strategies and return recommendations"""
        analysis = {
            'keep': [],
            'improve': [],
            'remove': [],
            'weights': {}
        }
        
        for name, data in self.strategies.items():
            if data['trades'] < 10:
                # Not enough data
                analysis['keep'].append(name)
                continue
            
            win_rate = data['wins'] / data['trades']
            avg_pnl = data['pnl'] / data['trades']
            
            # Decision logic
            if win_rate >= 0.60 and data['pnl'] > 0:
                # Good strategy - increase weight
                analysis['keep'].append(name)
                analysis['weights'][name] = min(0.20, data['weight'] * 1.1)
                
            elif win_rate >= 0.50 and data['pnl'] >= -0.1:
                # Decent - needs improvement
                analysis['improve'].append({
                    'name': name,
                    'win_rate': win_rate,
                    'pnl': data['pnl'],
                    'suggestion': self._improvement_suggestion(name, data)
                })
                analysis['weights'][name] = data['weight'] * 0.9
                
            else:
                # Poor strategy - remove
                analysis['remove'].append({
                    'name': name,
                    'win_rate': win_rate,
                    'pnl': data['pnl'],
                    'reason': f'Low WR ({win_rate:.1%}) and negative PnL'
                })
                data['enabled'] = False
        
        self.save()
        return analysis
    
    def _improvement_suggestion(self, name: str, data: Dict) -> str:
        """Generate improvement suggestion"""
        win_rate = data['wins'] / data['trades']
        
        if win_rate < 0.55:
            return f"Increase confidence threshold or reduce position size"
        elif data['pnl'] < 0:
            return f"Improve exit timing - add tighter stops"
        else:
            return f"Fine-tune entry conditions"
    
    def optimize_weights(self):
        """Optimize strategy weights based on Sharpe ratio"""
        weights = {}
        
        for name, data in self.strategies.items():
            if data['trades'] < 10 or not data['enabled']:
                weights[name] = 0.05
                continue
            
            # Simple Sharpe-like metric
            win_rate = data['wins'] / data['trades']
            avg_pnl = data['pnl'] / data['trades']
            
            # Higher weight for better performance
            score = win_rate * 0.6 + (avg_pnl + 0.05) * 4
            weights[name] = max(0.03, min(0.25, score * 0.2))
        
        # Normalize to sum to 1
        total = sum(weights.values())
        weights = {k: v/total for k, v in weights.items()}
        
        # Update
        for name, weight in weights.items():
            self.strategies[name]['weight'] = weight
        
        self.save()
        return weights
    
    def generate_report(self) -> str:
        """Generate optimization report"""
        lines = ["\n" + "="*70]
        lines.append("STRATEGY OPTIMIZATION REPORT")
        lines.append("="*70)
        
        # Sort by PnL
        sorted_strategies = sorted(
            self.strategies.items(),
            key=lambda x: x[1]['pnl'],
            reverse=True
        )
        
        lines.append("\nCurrent Performance:")
        lines.append(f"{'Strategy':<20} {'Trades':>8} {'Win%':>8} {'PnL $':>10} {'Weight':>8} {'Status':>8}")
        lines.append("-"*70)
        
        for name, data in sorted_strategies:
            if data['trades'] > 0:
                wr = (data['wins'] / data['trades']) * 100
                status = "ON" if data['enabled'] else "OFF"
                lines.append(f"{name:<20} {data['trades']:>8} {wr:>7.1f}% "
                           f"{data['pnl']:>+9.2f} {data['weight']:>7.2f} {status:>8}")
        
        # Analysis
        analysis = self.analyze()
        
        lines.append("\nRecommendations:")
        
        if analysis['remove']:
            lines.append("\nREMOVE (Poor Performance):")
            for s in analysis['remove']:
                lines.append(f"  - {s['name']}: {s['reason']}")
        
        if analysis['improve']:
            lines.append("\nIMPROVE (Needs Tuning):")
            for s in analysis['improve']:
                lines.append(f"  - {s['name']}: {s['suggestion']}")
        
        if analysis['keep']:
            lines.append(f"\nKEEP ({len(analysis['keep'])} strategies performing well)")
        
        lines.append("\n" + "="*70)
        return "\n".join(lines)
    
    def get_best_strategy(self) -> str:
        """Return best performing strategy"""
        best = None
        best_score = -999
        
        for name, data in self.strategies.items():
            if data['trades'] < 10:
                continue
            
            wr = data['wins'] / data['trades']
            score = wr * 0.6 + data['pnl'] * 0.4
            
            if score > best_score:
                best_score = score
                best = name
        
        return best or "hour_edge"


# Run optimizer
if __name__ == "__main__":
    opt = StrategyOptimizer()
    
    # Simulate some performance data
    opt.record_trade('hour_edge', True, 0.15)
    opt.record_trade('hour_edge', True, 0.12)
    opt.record_trade('hour_edge', False, -0.04)
    opt.record_trade('maker_edge', True, 0.08)
    opt.record_trade('maker_edge', False, -0.03)
    opt.record_trade('oracle_lead', True, 0.22)
    
    print(opt.generate_report())
    
    # Optimize weights
    weights = opt.optimize_weights()
    print("\nOptimized Weights:")
    for name, weight in sorted(weights.items(), key=lambda x: x[1], reverse=True):
        print(f"  {name}: {weight:.2f}")
