#!/usr/bin/env python3
"""
ENHANCED ULTIMATE POLYMARKET BOT v5.1
ALL Strategies from ALL Versions + Tick Recording + Backtesting + Strategy Optimizer

Strategies Integrated:
- From polybot-openclaw: maker_edge, longshot_bias, mean_reversion, momentum_breakout, 
  oracle_lead, btc_volume_sniper, indicator_fusion, microstructure_maker, 
  momentum_cascade, volume_imbalance
- From tick_recorder_bot: hour_edge, scalping, flash_crash, btc_correlation, model_2
"""

import asyncio
import json
import os
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict, field
from enum import Enum
from collections import deque
import random
import numpy as np

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('ultimatebot.log')
    ]
)
logger = logging.getLogger('UltimateBot')


# ============================================================================
# CONFIGURATION
# ============================================================================

class Config:
    """Unified configuration"""
    VERSION = "5.1"
    VERSION_NAME = "ENHANCED"
    
    INITIAL_BALANCE = float(os.getenv('INITIAL_BALANCE', '2.0'))
    TARGET_BALANCE = 2000.0
    TRADING_MODE = os.getenv('TRADING_MODE', 'paper')
    
    # Strategy weights (adjustable)
    STRATEGY_WEIGHTS = {
        'maker_edge': 0.15,
        'longshot_bias': 0.15,
        'mean_reversion': 0.12,
        'momentum_breakout': 0.12,
        'oracle_lead': 0.10,
        'hour_edge': 0.12,
        'scalping': 0.10,
        'flash_crash': 0.08,
        'btc_correlation': 0.06,
    }
    
    # Risk
    MIN_CONFIDENCE = 0.55
    TARGET_WIN_RATE = 0.70
    MAX_POSITIONS = 3
    TAKE_PROFIT_PCT = 0.08
    STOP_LOSS_PCT = 0.04
    
    # Recording
    RECORD_TICKS = True
    TICK_DIR = 'ticks'
    BACKTEST_DIR = 'backtests'


# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class Tick:
    """Market tick data"""
    timestamp: str
    market_id: str
    price: float
    volume: float
    side: str  # 'UP' or 'DOWN'
    btc_price: float = 0.0
    
    def to_dict(self):
        return asdict(self)


@dataclass
class Trade:
    """Complete trade record"""
    entry_time: str
    exit_time: Optional[str]
    market_id: str
    strategy: str
    direction: str
    entry_price: float
    exit_price: float
    shares: float
    pnl: float
    pnl_pct: float
    exit_reason: str
    confidence: float


# ============================================================================
# TICK RECORDER
# ============================================================================

class TickRecorder:
    """Record own ticks for backtesting"""
    
    def __init__(self, output_dir: str = Config.TICK_DIR):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.ticks: List[Tick] = []
        self.session_start = datetime.now()
        
    def record(self, market_id: str, price: float, volume: float, 
               side: str, btc_price: float = 0.0):
        """Record a tick"""
        tick = Tick(
            timestamp=datetime.now().isoformat(),
            market_id=market_id,
            price=price,
            volume=volume,
            side=side,
            btc_price=btc_price
        )
        self.ticks.append(tick)
        
        # Auto-save every 100 ticks
        if len(self.ticks) % 100 == 0:
            self._save()
    
    def _save(self):
        """Save ticks to file"""
        date_str = self.session_start.strftime('%Y%m%d_%H%M%S')
        filename = f"{self.output_dir}/ticks_{date_str}.jsonl"
        
        with open(filename, 'a') as f:
            for tick in self.ticks:
                f.write(json.dumps(tick.to_dict()) + '\n')
        
        logger.info(f"Saved {len(self.ticks)} ticks to {filename}")
    
    def load_ticks(self, filename: str) -> List[Tick]:
        """Load ticks from file"""
        ticks = []
        filepath = f"{self.output_dir}/{filename}"
        
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                for line in f:
                    data = json.loads(line.strip())
                    ticks.append(Tick(**data))
        
        return ticks


# ============================================================================
# ALL STRATEGIES
# ============================================================================

class SignalType(Enum):
    BUY_UP = "BUY_UP"
    BUY_DOWN = "BUY_DOWN"
    SELL_UP = "SELL_UP"
    SELL_DOWN = "SELL_DOWN"
    HOLD = "HOLD"


@dataclass
class StrategySignal:
    strategy: str
    signal: SignalType
    confidence: float
    price: float
    size: float
    metadata: Dict = field(default_factory=dict)


class AllStrategies:
    """All strategies from all bot versions"""
    
    def __init__(self):
        # Hour profiles from 5,000 market analysis
        self.hour_profiles = {
            4: {'up_bias': 1.0, 'down_bias': 0.0, 'edge': 50.0},
            7: {'up_bias': 0.588, 'down_bias': 0.412, 'edge': 8.8},
            5: {'up_bias': 0.353, 'down_bias': 0.647, 'edge': 14.7},
            8: {'up_bias': 0.353, 'down_bias': 0.647, 'edge': 14.7},
            9: {'up_bias': 0.353, 'down_bias': 0.647, 'edge': 14.7},
            10: {'up_bias': 0.333, 'down_bias': 0.667, 'edge': 16.7},
        }
        
        # Performance tracking for strategy optimization
        self.strategy_performance: Dict[str, Dict] = {
            name: {'trades': 0, 'wins': 0, 'pnl': 0.0, 'enabled': True}
            for name in Config.STRATEGY_WEIGHTS.keys()
        }
    
    # ============ POLYBOT-OPENCLAW STRATEGIES ============
    
    def maker_edge(self, market: Dict) -> Optional[StrategySignal]:
        """Maker advantage: Buy NO at 75-95¢, sell YES at <20¢"""
        no_price = market.get('no_price', 0.5)
        yes_price = market.get('yes_price', 0.5)
        
        # Buy NO at attractive prices
        if 0.75 <= no_price <= 0.95:
            edge = (0.95 - no_price) / 0.95
            return StrategySignal(
                strategy='maker_edge',
                signal=SignalType.BUY_DOWN,
                confidence=0.55 + edge * 0.3,
                price=no_price,
                size=0.15,
                metadata={'type': 'buy_no', 'edge': edge}
            )
        
        # Sell YES at longshot prices
        if yes_price < 0.20:
            edge = (0.20 - yes_price) / 0.20
            return StrategySignal(
                strategy='maker_edge',
                signal=SignalType.SELL_UP,
                confidence=0.55 + edge * 0.3,
                price=yes_price,
                size=0.10,
                metadata={'type': 'sell_yes', 'edge': edge}
            )
        
        return None
    
    def longshot_bias(self, market: Dict) -> Optional[StrategySignal]:
        """Exploit optimism tax: Sell longshots, buy favorites"""
        yes_price = market.get('yes_price', 0.5)
        no_price = market.get('no_price', 0.5)
        
        # Sell overpriced longshots (<20¢)
        if yes_price < 0.20:
            return StrategySignal(
                strategy='longshot_bias',
                signal=SignalType.SELL_UP,
                confidence=0.60 + (0.20 - yes_price),
                price=yes_price,
                size=0.12,
                metadata={'bias': 'longshot_overpriced'}
            )
        
        # Buy underpriced favorites (>80¢ NO)
        if no_price > 0.80:
            return StrategySignal(
                strategy='longshot_bias',
                signal=SignalType.BUY_DOWN,
                confidence=0.60 + (no_price - 0.80),
                price=no_price,
                size=0.12,
                metadata={'bias': 'favorite_underpriced'}
            )
        
        return None
    
    def mean_reversion(self, market: Dict) -> Optional[StrategySignal]:
        """Buy undervalued when price deviates from 0.50 fair value"""
        yes_price = market.get('yes_price', 0.5)
        no_price = market.get('no_price', 0.5)
        
        yes_dev = abs(yes_price - 0.50)
        no_dev = abs(no_price - 0.50)
        
        if yes_dev >= 0.10:
            # YES overpriced, buy NO
            confidence = 0.52 + min(yes_dev * 0.5, 0.33)
            return StrategySignal(
                strategy='mean_reversion',
                signal=SignalType.BUY_DOWN,
                confidence=confidence,
                price=no_price,
                size=0.10,
                metadata={'deviation': yes_dev}
            )
        
        if no_dev >= 0.10:
            # NO overpriced, buy YES
            confidence = 0.52 + min(no_dev * 0.5, 0.33)
            return StrategySignal(
                strategy='mean_reversion',
                signal=SignalType.BUY_UP,
                confidence=confidence,
                price=yes_price,
                size=0.10,
                metadata={'deviation': no_dev}
            )
        
        return None
    
    def momentum_breakout(self, market: Dict, history: List[str]) -> Optional[StrategySignal]:
        """BTC streak detection: 2+ consecutive = 62% next same direction"""
        if len(history) < 2:
            return None
        
        # Count streaks
        up_streak = 0
        down_streak = 0
        
        for outcome in reversed(history):
            if outcome == 'UP':
                up_streak += 1
                if down_streak > 0:
                    break
            elif outcome == 'DOWN':
                down_streak += 1
                if up_streak > 0:
                    break
            else:
                break
        
        # UP streak probabilities: 2=62%, 3=63%, 4=65%, 5=67%
        if up_streak >= 2:
            prob = min(0.62 + (up_streak - 2) * 0.02, 0.67)
            return StrategySignal(
                strategy='momentum_breakout',
                signal=SignalType.BUY_UP,
                confidence=prob,
                price=market.get('yes_price', 0.5),
                size=0.12,
                metadata={'streak': up_streak, 'prob': prob}
            )
        
        # DOWN streak less reliable but still tradable
        if down_streak >= 3:
            prob = 0.55 + (down_streak - 3) * 0.01
            return StrategySignal(
                strategy='momentum_breakout',
                signal=SignalType.BUY_DOWN,
                confidence=prob,
                price=market.get('no_price', 0.5),
                size=0.08,
                metadata={'streak': down_streak, 'prob': prob}
            )
        
        return None
    
    def oracle_lead(self, market: Dict, oracle_data: Dict) -> Optional[StrategySignal]:
        """BTC-only Binance front-run (69% backtest WR)"""
        coin = market.get('coin', 'BTC')
        if coin != 'BTC':
            return None  # Only BTC per backtest
        
        if not oracle_data:
            return None
        
        magnitude = oracle_data.get('magnitude', 0)
        direction = oracle_data.get('direction', 'NEUTRAL')
        age = oracle_data.get('age_seconds', 999)
        
        # Must be fresh (<8s) and significant (>=0.15%)
        if age > 8 or magnitude < 0.15:
            return None
        
        confidence = 0.65 + min(magnitude / 0.30, 1.0) * 0.20
        
        if direction == 'UP':
            return StrategySignal(
                strategy='oracle_lead',
                signal=SignalType.BUY_UP,
                confidence=min(confidence, 0.85),
                price=market.get('yes_price', 0.5),
                size=0.15,
                metadata={'magnitude': magnitude, 'age': age}
            )
        elif direction == 'DOWN':
            return StrategySignal(
                strategy='oracle_lead',
                signal=SignalType.BUY_DOWN,
                confidence=min(confidence, 0.85),
                price=market.get('no_price', 0.5),
                size=0.15,
                metadata={'magnitude': magnitude, 'age': age}
            )
        
        return None
    
    # ============ TICK_RECORDER_BOT STRATEGIES ============
    
    def hour_edge(self, market: Dict, hour_utc: int) -> Optional[StrategySignal]:
        """Hour-based bias from 5,000 market analysis"""
        profile = self.hour_profiles.get(hour_utc, {'up_bias': 0.5, 'down_bias': 0.5})
        
        if hour_utc in [4, 7]:
            # Strong UP bias
            return StrategySignal(
                strategy='hour_edge',
                signal=SignalType.BUY_UP,
                confidence=profile['up_bias'],
                price=market.get('yes_price', 0.5),
                size=0.20 if hour_utc == 4 else 0.12,
                metadata={'hour': hour_utc, 'bias': 'UP'}
            )
        
        if hour_utc in [5, 8, 9, 10]:
            # Strong DOWN bias
            return StrategySignal(
                strategy='hour_edge',
                signal=SignalType.BUY_DOWN,
                confidence=profile['down_bias'],
                price=market.get('no_price', 0.5),
                size=0.15,
                metadata={'hour': hour_utc, 'bias': 'DOWN'}
            )
        
        return None
    
    def scalping(self, market: Dict, recent_prices: List[float]) -> Optional[StrategySignal]:
        """Quick momentum: Trade with >2% moves"""
        if len(recent_prices) < 5:
            return None
        
        momentum = (recent_prices[-1] - recent_prices[-5]) / recent_prices[-5]
        
        if momentum > 0.02:
            return StrategySignal(
                strategy='scalping',
                signal=SignalType.BUY_UP,
                confidence=0.55 + min(momentum * 5, 0.25),
                price=market.get('yes_price', 0.5),
                size=0.08,
                metadata={'momentum': momentum}
            )
        elif momentum < -0.02:
            return StrategySignal(
                strategy='scalping',
                signal=SignalType.BUY_DOWN,
                confidence=0.55 + min(abs(momentum) * 5, 0.25),
                price=market.get('no_price', 0.5),
                size=0.08,
                metadata={'momentum': momentum}
            )
        
        return None
    
    def flash_crash(self, market: Dict) -> Optional[StrategySignal]:
        """Mean reversion after >30% moves"""
        current = market.get('current_price', 0.5)
        recent_high = market.get('recent_high', current)
        recent_low = market.get('recent_low', current)
        
        if recent_high > 0:
            drop = (recent_high - current) / recent_high
            if drop > 0.30:
                return StrategySignal(
                    strategy='flash_crash',
                    signal=SignalType.BUY_UP,
                    confidence=0.60 + min(drop * 0.3, 0.25),
                    price=market.get('yes_price', current),
                    size=0.10,
                    metadata={'drop': drop}
                )
        
        if recent_low > 0:
            spike = (current - recent_low) / recent_low
            if spike > 0.30:
                return StrategySignal(
                    strategy='flash_crash',
                    signal=SignalType.BUY_DOWN,
                    confidence=0.60 + min(spike * 0.3, 0.25),
                    price=market.get('no_price', current),
                    size=0.10,
                    metadata={'spike': spike}
                )
        
        return None
    
    def btc_correlation(self, market: Dict, btc_move: float) -> Optional[StrategySignal]:
        """BTC movement 0.2-0.5% = UP bias"""
        if btc_move is None:
            return None
        
        move_abs = abs(btc_move)
        
        if 0.002 <= move_abs <= 0.005:
            direction = SignalType.BUY_UP if btc_move > 0 else SignalType.BUY_DOWN
            return StrategySignal(
                strategy='btc_correlation',
                signal=direction,
                confidence=0.55 + (move_abs - 0.002) * 50,
                price=market.get('yes_price' if btc_move > 0 else 'no_price', 0.5),
                size=0.08,
                metadata={'btc_move': btc_move}
            )
        
        return None
    
    # ============ COMBINED ANALYSIS ============
    
    def analyze_all(self, market: Dict, context: Dict) -> List[StrategySignal]:
        """Run ALL strategies and return signals"""
        signals = []
        hour_utc = datetime.now().hour
        
        # Get data from context
        history = context.get('outcome_history', [])
        oracle_data = context.get('oracle_data', {})
        btc_move = context.get('btc_move', 0)
        recent_prices = context.get('recent_prices', [])
        
        # Run each strategy
        strategies_to_run = [
            ('maker_edge', lambda: self.maker_edge(market)),
            ('longshot_bias', lambda: self.longshot_bias(market)),
            ('mean_reversion', lambda: self.mean_reversion(market)),
            ('momentum_breakout', lambda: self.momentum_breakout(market, history)),
            ('oracle_lead', lambda: self.oracle_lead(market, oracle_data)),
            ('hour_edge', lambda: self.hour_edge(market, hour_utc)),
            ('scalping', lambda: self.scalping(market, recent_prices)),
            ('flash_crash', lambda: self.flash_crash(market)),
            ('btc_correlation', lambda: self.btc_correlation(market, btc_move)),
        ]
        
        for name, strategy_func in strategies_to_run:
            if self.strategy_performance[name]['enabled']:
                try:
                    signal = strategy_func()
                    if signal and signal.confidence >= Config.MIN_CONFIDENCE:
                        # Apply strategy weight
                        weight = Config.STRATEGY_WEIGHTS.get(name, 0.1)
                        signal.confidence *= (0.5 + weight)
                        signals.append(signal)
                except Exception as e:
                    logger.error(f"Strategy {name} error: {e}")
        
        return sorted(signals, key=lambda x: x.confidence, reverse=True)
    
    def update_performance(self, strategy_name: str, won: bool, pnl: float):
        """Update strategy performance tracking"""
        perf = self.strategy_performance[strategy_name]
        perf['trades'] += 1
        if won:
            perf['wins'] += 1
        perf['pnl'] += pnl
        
        # Auto-disable poorly performing strategies
        if perf['trades'] >= 20:
            win_rate = perf['wins'] / perf['trades']
            if win_rate < 0.45 and perf['pnl'] < -0.5:
                logger.warning(f"Disabling {strategy_name}: WR={win_rate:.1%}, PnL=${perf['pnl']:.2f}")
                perf['enabled'] = False
    
    def get_best_strategy(self) -> Optional[str]:
        """Get best performing strategy"""
        best = None
        best_wr = 0
        
        for name, perf in self.strategy_performance.items():
            if perf['trades'] >= 10:
                wr = perf['wins'] / perf['trades']
                if wr > best_wr and perf['pnl'] > 0:
                    best_wr = wr
                    best = name
        
        return best
    
    def generate_report(self) -> str:
        """Generate strategy performance report"""
        lines = ["\n=== STRATEGY PERFORMANCE ==="]
        
        for name, perf in sorted(self.strategy_performance.items(), 
                                key=lambda x: x[1]['pnl'], reverse=True):
            if perf['trades'] > 0:
                wr = perf['wins'] / perf['trades'] * 100
                status = "[ON]" if perf['enabled'] else "[OFF]"
                lines.append(f"{status} {name:20s}: {perf['trades']:3d} trades, "
                           f"WR={wr:5.1f}%, PnL=${perf['pnl']:+.2f}")
        
        return "\n".join(lines)


# ============================================================================
# BACKTESTER
# ============================================================================

class Backtester:
    """Backtest strategies on recorded ticks"""
    
    def __init__(self, tick_recorder: TickRecorder):
        self.tick_recorder = tick_recorder
        self.results: List[Trade] = []
    
    def backtest_file(self, filename: str, strategies: AllStrategies) -> Dict:
        """Backtest on a tick file"""
        ticks = self.tick_recorder.load_ticks(filename)
        
        if not ticks:
            return {'error': 'No ticks loaded'}
        
        logger.info(f"Backtesting {len(ticks)} ticks from {filename}")
        
        trades = []
        position = None
        
        for i, tick in enumerate(ticks):
            # Simulate market context
            recent_prices = [t.price for t in ticks[max(0,i-10):i]]
            context = {
                'recent_prices': recent_prices,
                'btc_move': tick.btc_price,
                'outcome_history': [],
                'oracle_data': {}
            }
            
            market = {
                'market_id': tick.market_id,
                'yes_price': tick.price if tick.side == 'UP' else 1 - tick.price,
                'no_price': 1 - tick.price if tick.side == 'UP' else tick.price,
                'current_price': tick.price,
                'recent_high': max(recent_prices) if recent_prices else tick.price,
                'recent_low': min(recent_prices) if recent_prices else tick.price,
            }
            
            if not position:
                # Look for entry
                signals = strategies.analyze_all(market, context)
                if signals:
                    best = signals[0]
                    position = {
                        'entry_time': tick.timestamp,
                        'strategy': best.strategy,
                        'direction': best.signal.value,
                        'entry_price': best.price,
                        'size': best.size,
                        'confidence': best.confidence
                    }
            else:
                # Check exit
                current_price = tick.price
                entry = position['entry_price']
                
                if 'UP' in position['direction']:
                    pnl_pct = (current_price - entry) / entry
                else:
                    pnl_pct = (entry - current_price) / entry
                
                # TP/SL
                exit_reason = None
                if pnl_pct >= Config.TAKE_PROFIT_PCT:
                    exit_reason = 'TAKE_PROFIT'
                elif pnl_pct <= -Config.STOP_LOSS_PCT:
                    exit_reason = 'STOP_LOSS'
                
                if exit_reason:
                    trades.append(Trade(
                        entry_time=position['entry_time'],
                        exit_time=tick.timestamp,
                        market_id=tick.market_id,
                        strategy=position['strategy'],
                        direction=position['direction'],
                        entry_price=entry,
                        exit_price=current_price,
                        shares=position['size'],
                        pnl=pnl_pct * position['size'] * 100,  # Simplified
                        pnl_pct=pnl_pct,
                        exit_reason=exit_reason,
                        confidence=position['confidence']
                    ))
                    position = None
        
        self.results = trades
        return self._calculate_stats()
    
    def _calculate_stats(self) -> Dict:
        """Calculate backtest statistics"""
        if not self.results:
            return {'trades': 0}
        
        wins = sum(1 for t in self.results if t.pnl > 0)
        total_pnl = sum(t.pnl for t in self.results)
        
        return {
            'trades': len(self.results),
            'wins': wins,
            'losses': len(self.results) - wins,
            'win_rate': wins / len(self.results),
            'total_pnl': total_pnl,
            'avg_trade': total_pnl / len(self.results),
            'best_strategy': self._best_strategy()
        }
    
    def _best_strategy(self) -> str:
        """Find best strategy in backtest"""
        by_strategy = {}
        for trade in self.results:
            s = trade.strategy
            if s not in by_strategy:
                by_strategy[s] = {'wins': 0, 'total': 0, 'pnl': 0}
            by_strategy[s]['total'] += 1
            by_strategy[s]['pnl'] += trade.pnl
            if trade.pnl > 0:
                by_strategy[s]['wins'] += 1
        
        best = max(by_strategy.items(), key=lambda x: x[1]['pnl'])
        return best[0]


# ============================================================================
# ENHANCED BOT
# ============================================================================

class EnhancedUltimateBot:
    """Complete bot with ALL features"""
    
    def __init__(self):
        self.strategies = AllStrategies()
        self.tick_recorder = TickRecorder()
        self.backtester = Backtester(self.tick_recorder)
        self.balance = Config.INITIAL_BALANCE
        self.positions: Dict[str, Dict] = {}
        self.trade_history: List[Trade] = []
        self.running = False
        
        logger.info(f"Enhanced Ultimate Bot v{Config.VERSION} initialized")
    
    async def run_recording_session(self, duration_minutes: int = 15):
        """Record ticks for backtesting"""
        logger.info(f"Starting {duration_minutes} minute recording session...")
        
        start = time.time()
        ticks_recorded = 0
        
        while time.time() - start < duration_minutes * 60:
            # Simulate market data recording
            # In real bot, this would come from WebSocket
            await asyncio.sleep(1)
            
            # Record synthetic tick for demo
            self.tick_recorder.record(
                market_id=f"BTC-5M-{int(time.time())}",
                price=0.50 + random.uniform(-0.05, 0.05),
                volume=random.uniform(100, 1000),
                side=random.choice(['UP', 'DOWN']),
                btc_price=random.uniform(75000, 77000)
            )
            ticks_recorded += 1
        
        self.tick_recorder._save()
        logger.info(f"Recorded {ticks_recorded} ticks")
    
    async def run_backtest(self, tick_file: str):
        """Run backtest on recorded ticks"""
        logger.info(f"Backtesting {tick_file}...")
        
        results = self.backtester.backtest_file(tick_file, self.strategies)
        
        logger.info("\n=== BACKTEST RESULTS ===")
        for key, val in results.items():
            if isinstance(val, float):
                logger.info(f"{key}: {val:.4f}")
            else:
                logger.info(f"{key}: {val}")
        
        return results
    
    async def run_live(self):
        """Run live trading with ALL strategies"""
        self.running = True
        logger.info("Starting live trading with ALL strategies...")
        
        iteration = 0
        
        while self.running:
            iteration += 1
            
            # Simulate market analysis
            market = {
                'market_id': f'BTC-5M-{iteration}',
                'yes_price': 0.50 + random.uniform(-0.10, 0.10),
                'no_price': 0.50 + random.uniform(-0.10, 0.10),
                'current_price': 0.50,
                'recent_high': 0.60,
                'recent_low': 0.40,
            }
            
            context = {
                'recent_prices': [0.50, 0.51, 0.52, 0.51, 0.50],
                'btc_move': random.uniform(-0.005, 0.005),
                'outcome_history': ['UP', 'UP', 'DOWN'],
                'oracle_data': {}
            }
            
            # Get signals from ALL strategies
            signals = self.strategies.analyze_all(market, context)
            
            if signals:
                best = signals[0]
                logger.info(f"\n[Signal] {best.strategy}: {best.signal.value} "
                          f"@ {best.price:.3f} (conf: {best.confidence:.1%})")
                
                # Record tick
                self.tick_recorder.record(
                    market_id=market['market_id'],
                    price=best.price,
                    volume=100,
                    side='UP' if 'UP' in best.signal.value else 'DOWN',
                    btc_price=76000
                )
            
            # Print performance report every 10 iterations
            if iteration % 10 == 0:
                logger.info(self.strategies.generate_report())
            
            await asyncio.sleep(2)
    
    def stop(self):
        """Stop bot"""
        self.running = False
        logger.info("Bot stopped")


# ============================================================================
# MAIN
# ============================================================================

async def main():
    """Main entry"""
    bot = EnhancedUltimateBot()
    
    print("\n" + "="*60)
    print(f"ENHANCED ULTIMATE BOT v{Config.VERSION}")
    print("="*60)
    print("\n1. Record ticks (15 min)")
    print("2. Backtest recorded ticks")
    print("3. Live trading with ALL strategies")
    print("4. Show strategy report")
    print("5. Exit")
    
    # Auto-run mode for demo
    print("\n[Demo Mode] Running 30 second recording + analysis...")
    
    # Record some ticks
    await bot.run_recording_session(duration_minutes=1)
    
    # Show strategy performance
    logger.info(bot.strategies.generate_report())
    
    print("\n[Complete] Check ultimatebot.log for details")


if __name__ == "__main__":
    asyncio.run(main())
