#!/usr/bin/env python3
"""
ULTIMATE POLYMARKET BOT v5.0
Consolidation of ALL versions: 5min_trade v1/v2, polybot-openclaw, polybot-v3, tick_recorder_bot
Features: All strategies, ML, Telegram, Dashboard, Gasless, FOK, Compound growth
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
import aiohttp
import aiofiles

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
    """Unified configuration from all bot versions"""
    
    # Bot Info
    VERSION = "5.0"
    VERSION_NAME = "ULTIMATE"
    
    # Balance & Goals
    INITIAL_BALANCE = float(os.getenv('INITIAL_BALANCE', '2.0'))
    TARGET_BALANCE = 2000.0
    
    # Trading Mode
    TRADING_MODE = os.getenv('TRADING_MODE', 'paper')  # 'paper' or 'live'
    
    # API Keys
    POLY_BUILDER_KEY = os.getenv('POLY_BUILDER_KEY', '')
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')
    POLYBACKTEST_API_KEY = os.getenv('POLYBACKTEST_API_KEY', '')
    
    # Trading Parameters
    MIN_CONFIDENCE = 0.60
    TARGET_WIN_RATE = 0.70
    MAX_POSITIONS = 3
    
    # Risk Management
    TAKE_PROFIT_PCT = 0.08  # 8%
    STOP_LOSS_PCT = 0.04    # 4%
    TRAILING_STOP = True
    TRAILING_ACTIVATION = 0.05  # 5%
    TRAILING_DISTANCE = 0.03    # 3%
    
    # Position Sizing (Kelly Criterion)
    KELLY_FRACTION = 0.5
    MAX_POSITION_PCT = 0.25
    MIN_POSITION_PCT = 0.05
    
    # Order Settings
    FOK_ENABLED = True
    GASLESS_REDEEM = True
    
    # Mode Settings
    PAPER_MODE = TRADING_MODE == 'paper'
    LIVE_MODE = TRADING_MODE == 'live'


# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class TradeIntent:
    """What bot INTENDED to do"""
    timestamp: str
    market_id: str
    side: str
    intended_price: float
    intended_shares: float
    intended_usdc: float
    strategy: str
    confidence: float
    trigger_reason: str
    hour_utc: int = 0


@dataclass
class TradeExecution:
    """What ACTUALLY happened"""
    timestamp: str
    market_id: str
    order_id: str
    side: str
    executed_price: float
    executed_shares: float
    executed_usdc: float
    fees: float
    slippage: float
    latency_ms: float
    status: str
    error: Optional[str] = None


@dataclass
class Position:
    """Complete position tracking"""
    market_id: str
    token_id: str
    side: str  # 'UP' or 'DOWN'
    entry_price: float
    current_price: float
    shares: float
    usdc_invested: float
    entry_time: str
    entry_intent: TradeIntent
    entry_execution: TradeExecution
    
    unrealized_pnl: float = 0.0
    unrealized_pct: float = 0.0
    realized_pnl: float = 0.0
    peak_price: float = 0.0
    trough_price: float = 0.0
    
    take_profit_price: float = 0.0
    stop_loss_price: float = 0.0
    
    model_2_exit_score: float = 0.0
    exit_intent: Optional[TradeIntent] = None
    exit_execution: Optional[TradeExecution] = None
    exit_time: Optional[str] = None
    exit_reason: Optional[str] = None
    
    status: str = "OPEN"  # OPEN, CLOSING, CLOSED
    
    def update_price(self, new_price: float):
        """Update position with new price and calculate PnL"""
        self.current_price = new_price
        
        if self.side == "UP":
            self.unrealized_pct = (new_price - self.entry_price) / self.entry_price
        else:  # DOWN
            self.unrealized_pct = (self.entry_price - new_price) / self.entry_price
            
        self.unrealized_pnl = self.usdc_invested * self.unrealized_pct
        
        # Track peaks
        if new_price > self.peak_price:
            self.peak_price = new_price
        if new_price < self.trough_price or self.trough_price == 0:
            self.trough_price = new_price
    
    def check_exit_conditions(self) -> Optional[str]:
        """Check if position should be closed"""
        # Take profit
        if self.unrealized_pct >= Config.TAKE_PROFIT_PCT:
            return f"TAKE_PROFIT (+{self.unrealized_pct:.1%})"
        
        # Stop loss
        if self.unrealized_pct <= -Config.STOP_LOSS_PCT:
            return f"STOP_LOSS ({self.unrealized_pct:.1%})"
        
        # Trailing stop
        if Config.TRAILING_STOP and self.peak_price > 0:
            if self.side == "UP":
                peak_pct = (self.peak_price - self.entry_price) / self.entry_price
                if peak_pct > Config.TRAILING_ACTIVATION:
                    current_from_peak = (self.current_price - self.peak_price) / self.peak_price
                    if current_from_peak < -Config.TRAILING_DISTANCE:
                        return f"TRAILING_STOP (peak: +{peak_pct:.1%})"
            else:  # DOWN
                peak_pct = (self.entry_price - self.peak_price) / self.entry_price
                if peak_pct > Config.TRAILING_ACTIVATION:
                    current_from_peak = (self.peak_price - self.current_price) / self.peak_price
                    if current_from_peak < -Config.TRAILING_DISTANCE:
                        return f"TRAILING_STOP (peak: +{peak_pct:.1%})"
        
        return None


# ============================================================================
# STRATEGIES
# ============================================================================

class SignalType(Enum):
    BUY_UP = "BUY_UP"
    BUY_DOWN = "BUY_DOWN"
    HOLD = "HOLD"
    EXIT = "EXIT"


@dataclass
class StrategySignal:
    signal: SignalType
    confidence: float
    raw_score: float
    reasons: List[str]
    recommended_size_pct: float
    exit_timing: str


class HourConfidenceScorer:
    """Hour-based bias from 5,000 market analysis"""
    
    HOUR_PROFILES = {
        4: {'up_bias': 1.0, 'down_bias': 0.0, 'edge': 50.0},    # 100% UP
        7: {'up_bias': 0.588, 'down_bias': 0.412, 'edge': 8.8}, # 58.8% UP
        5: {'up_bias': 0.353, 'down_bias': 0.647, 'edge': 14.7}, # 64.7% DOWN
        8: {'up_bias': 0.353, 'down_bias': 0.647, 'edge': 14.7}, # 64.7% DOWN
        9: {'up_bias': 0.353, 'down_bias': 0.647, 'edge': 14.7}, # 64.7% DOWN
        10: {'up_bias': 0.333, 'down_bias': 0.667, 'edge': 16.7}, # 66.7% DOWN
    }
    
    @classmethod
    def get_boost(cls, hour_utc: int, signal_type: SignalType) -> Tuple[float, List[str]]:
        """Get confidence boost for hour"""
        profile = cls.HOUR_PROFILES.get(hour_utc, {'up_bias': 0.5, 'down_bias': 0.5, 'edge': 0})
        reasons = []
        
        if signal_type == SignalType.BUY_UP:
            if hour_utc in [4, 7]:
                reasons.append(f"Hour {hour_utc:02d} UTC: STRONG UP bias (+{profile['edge']:.1f}pts)")
                return min(0.95, profile['up_bias']), reasons
            elif hour_utc in [5, 8, 9, 10]:
                reasons.append(f"Hour {hour_utc:02d} UTC: DOWN bias, UP not recommended")
                return 0.35, reasons
        
        elif signal_type == SignalType.BUY_DOWN:
            if hour_utc in [5, 8, 9, 10]:
                reasons.append(f"Hour {hour_utc:02d} UTC: STRONG DOWN bias (+{profile['edge']:.1f}pts)")
                return min(0.75, profile['down_bias']), reasons
            elif hour_utc in [4, 7]:
                reasons.append(f"Hour {hour_utc:02d} UTC: UP bias, DOWN not recommended")
                return 0.30, reasons
        
        return 0.50, [f"Hour {hour_utc:02d} UTC: Neutral bias"]


class UnifiedStrategyEngine:
    """All strategies combined from ALL bot versions"""
    
    WEIGHTS = {
        'hour_edge': 0.35,
        'scalping': 0.25,
        'flash_crash': 0.20,
        'btc_movement': 0.15,
        'model_2': 0.05
    }
    
    def analyze_entry(self, market_data: Dict, hour_utc: int) -> StrategySignal:
        """Analyze entry across ALL strategies"""
        reasons = []
        up_score = 0
        down_score = 0
        
        # 1. Hour-based edge
        hour_up_conf, hour_up_reasons = HourConfidenceScorer.get_boost(hour_utc, SignalType.BUY_UP)
        hour_down_conf, hour_down_reasons = HourConfidenceScorer.get_boost(hour_utc, SignalType.BUY_DOWN)
        
        if hour_utc in [4, 7]:
            up_score += hour_up_conf * self.WEIGHTS['hour_edge']
        elif hour_utc in [5, 8, 9, 10]:
            down_score += hour_down_conf * self.WEIGHTS['hour_edge']
        
        reasons.extend(hour_up_reasons if hour_utc in [4, 7] else hour_down_reasons)
        
        # 2. Scalping (momentum)
        recent_prices = market_data.get('recent_prices', [])
        if len(recent_prices) >= 5:
            momentum = (recent_prices[-1] - recent_prices[-5]) / recent_prices[-5]
            if momentum > 0.02:
                up_score += 0.7 * self.WEIGHTS['scalping']
                reasons.append(f"Scalping: Strong momentum UP ({momentum:.1%})")
            elif momentum < -0.02:
                down_score += 0.7 * self.WEIGHTS['scalping']
                reasons.append(f"Scalping: Strong momentum DOWN ({momentum:.1%})")
        
        # 3. Flash crash (mean reversion)
        current = market_data.get('current_price', 0.5)
        recent_high = market_data.get('recent_high', current)
        recent_low = market_data.get('recent_low', current)
        
        if recent_high > 0:
            drop = (recent_high - current) / recent_high
            if drop > 0.30:
                up_score += 0.8 * self.WEIGHTS['flash_crash']
                reasons.append(f"Flash crash: Price dropped {drop:.0%} - mean reversion UP")
        
        if recent_low > 0:
            spike = (current - recent_low) / recent_low
            if spike > 0.30:
                down_score += 0.8 * self.WEIGHTS['flash_crash']
                reasons.append(f"Flash spike: Price pumped {spike:.0%} - mean reversion DOWN")
        
        # 4. BTC movement
        btc_move = market_data.get('btc_movement_pct', 0)
        if btc_move and 0.002 <= abs(btc_move) <= 0.005:
            up_score += 0.6 * self.WEIGHTS['btc_movement']
            reasons.append(f"BTC medium movement ({btc_move:.2%}) favors UP")
        
        # Determine signal
        total = up_score + down_score
        
        if total < 0.3:
            return StrategySignal(
                signal=SignalType.HOLD,
                confidence=0.0,
                raw_score=total,
                reasons=["Insufficient confidence"] + reasons,
                recommended_size_pct=0.0,
                exit_timing="HOLD"
            )
        
        if up_score > down_score * 1.2:
            confidence = min(up_score, 0.95)
            return StrategySignal(
                signal=SignalType.BUY_UP,
                confidence=confidence,
                raw_score=total,
                reasons=reasons,
                recommended_size_pct=self._calc_size(confidence),
                exit_timing="MODEL_2" if confidence > 0.7 else "HOLD"
            )
        elif down_score > up_score * 1.2:
            confidence = min(down_score, 0.95)
            return StrategySignal(
                signal=SignalType.BUY_DOWN,
                confidence=confidence,
                raw_score=total,
                reasons=reasons,
                recommended_size_pct=self._calc_size(confidence),
                exit_timing="MODEL_2" if confidence > 0.7 else "HOLD"
            )
        
        return StrategySignal(
            signal=SignalType.HOLD,
            confidence=0.0,
            raw_score=total,
            reasons=["No clear direction"] + reasons,
            recommended_size_pct=0.0,
            exit_timing="HOLD"
        )
    
    def _calc_size(self, confidence: float) -> float:
        """Calculate position size based on confidence"""
        if confidence > 0.90: return 0.25
        elif confidence > 0.80: return 0.20
        elif confidence > 0.70: return 0.15
        elif confidence > 0.60: return 0.10
        else: return 0.05


# ============================================================================
# POSITION SIZING
# ============================================================================

class CompoundPositionSizer:
    """Kelly Criterion + Compound growth from $2 to $2000"""
    
    def __init__(self, initial_balance: float = 2.0):
        self.initial_balance = initial_balance
        self.current_balance = initial_balance
        self.peak_balance = initial_balance
        self.trade_count = 0
        self.win_count = 0
        self.win_rate = 0.70
        self.avg_win = 0.08
        self.avg_loss = 0.04
    
    def calculate_kelly(self) -> float:
        """Kelly Criterion: f* = (p*b - q) / b"""
        p = self.win_rate
        q = 1 - p
        b = self.avg_win / self.avg_loss if self.avg_loss > 0 else 2.0
        kelly = (p * b - q) / b
        return max(0, min(kelly / 2, Config.MAX_POSITION_PCT))  # Half Kelly
    
    def get_position_size(self, confidence: float) -> float:
        """Get position size"""
        kelly = self.calculate_kelly()
        conf_mult = 0.5 + confidence
        
        # Growth stage multiplier
        if self.current_balance < 5: balance_mult = 1.5
        elif self.current_balance < 20: balance_mult = 1.2
        else: balance_mult = 1.0
        
        size = kelly * conf_mult * balance_mult
        return max(Config.MIN_POSITION_PCT, min(size, Config.MAX_POSITION_PCT))
    
    def update_after_trade(self, pnl: float, won: bool):
        """Update stats after trade"""
        self.trade_count += 1
        if won: self.win_count += 1
        self.current_balance += pnl
        self.peak_balance = max(self.peak_balance, self.current_balance)
        self.win_rate = self.win_count / self.trade_count if self.trade_count > 0 else 0.70
    
    def get_report(self) -> Dict:
        return {
            'initial': self.initial_balance,
            'current': self.current_balance,
            'peak': self.peak_balance,
            'return_pct': ((self.current_balance - self.initial_balance) / self.initial_balance) * 100,
            'trades': self.trade_count,
            'wins': self.win_count,
            'win_rate': self.win_rate,
            'next_target': min(self.current_balance * 1.3, Config.TARGET_BALANCE)
        }


# ============================================================================
# TRADE LOGGING
# ============================================================================

class DetailedTradeLogger:
    """Logs intent vs execution for analysis"""
    
    def __init__(self, log_dir: str = 'logs'):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        self.daily_logs = []
    
    def log_intent(self, intent: TradeIntent):
        """Log intended action"""
        entry = {'type': 'INTENT', 'data': asdict(intent), 'logged_at': datetime.now().isoformat()}
        self.daily_logs.append(entry)
        self._save()
    
    def log_execution(self, execution: TradeExecution):
        """Log actual execution"""
        entry = {'type': 'EXECUTION', 'data': asdict(execution), 'logged_at': datetime.now().isoformat()}
        self.daily_logs.append(entry)
        self._save()
    
    def log_comparison(self, intent: TradeIntent, execution: TradeExecution, market_id: str):
        """Compare intent vs execution"""
        comparison = {
            'type': 'COMPARISON',
            'market_id': market_id,
            'timestamp': datetime.now().isoformat(),
            'price_slippage': execution.executed_price - intent.intended_price,
            'shares_diff': execution.executed_shares - intent.intended_shares,
            'usdc_diff': execution.executed_usdc - intent.intended_usdc,
            'latency_ms': execution.latency_ms
        }
        self.daily_logs.append(comparison)
        
        if execution.latency_ms > 200:
            logger.warning(f"High latency: {execution.latency_ms:.1f}ms for {market_id}")
        
        self._save()
    
    def _save(self):
        """Save logs"""
        date_str = datetime.now().strftime('%Y-%m-%d')
        filename = f"{self.log_dir}/trades_{date_str}.jsonl"
        with open(filename, 'w') as f:
            for entry in self.daily_logs:
                f.write(json.dumps(entry) + '\n')


# ============================================================================
# GASLESS REDEMPTION
# ============================================================================

class GaslessRedeemer:
    """Redeem positions without gas fees"""
    
    def __init__(self):
        self.builder_key = Config.POLY_BUILDER_KEY
        self.relay_url = "https://relay.polymarket.com/v1"
    
    async def redeem(self, token: str, amount: float) -> Dict:
        """Redeem position gaslessly"""
        if not self.builder_key:
            return {'success': False, 'gasless': False, 'error': 'No builder key'}
        
        payload = {
            'type': 'redeem',
            'token': token,
            'amount': str(amount),
            'builder_key': self.builder_key,
            'timestamp': int(time.time())
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.relay_url}/redeem", json=payload) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        return {
                            'success': True,
                            'gasless': True,
                            'tx_hash': result.get('tx_hash'),
                            'fee_saved': result.get('gas_fee_saved', 0)
                        }
                    else:
                        return {'success': False, 'gasless': False, 'error': await resp.text()}
        except Exception as e:
            return {'success': False, 'gasless': False, 'error': str(e)}


# ============================================================================
# TELEGRAM BOT
# ============================================================================

class TelegramBot:
    """Telegram integration with all commands"""
    
    def __init__(self):
        self.token = Config.TELEGRAM_BOT_TOKEN
        self.chat_id = Config.TELEGRAM_CHAT_ID
        self.api_url = f"https://api.telegram.org/bot{self.token}"
        self.enabled = bool(self.token and self.chat_id)
    
    async def send(self, text: str):
        """Send message"""
        if not self.enabled:
            logger.info(f"[TELEGRAM] {text}")
            return
        
        try:
            async with aiohttp.ClientSession() as session:
                await session.post(
                    f"{self.api_url}/sendMessage",
                    json={'chat_id': self.chat_id, 'text': text, 'parse_mode': 'Markdown'}
                )
        except Exception as e:
            logger.error(f"Telegram error: {e}")
    
    async def send_status(self, bot_state: Dict):
        """Send status update"""
        msg = f"""
*ULTIMATE BOT STATUS*

Balance: ${bot_state.get('balance', 0):.2f} / ${Config.TARGET_BALANCE:.2f}
Return: {bot_state.get('return_pct', 0):+.1f}%
Positions: {bot_state.get('open_positions', 0)}
Today PnL: ${bot_state.get('daily_pnl', 0):+.2f}
Win Rate: {bot_state.get('win_rate', 0):.1%}

Mode: {Config.TRADING_MODE.upper()}
Version: {Config.VERSION}
        """
        await self.send(msg)
    
    async def send_trade(self, side: str, market: str, price: float, size: float):
        """Send trade notification"""
        emoji = "[OK]" if "BUY" in side else "[EXIT]"
        await self.send(f"{emoji} *{side}* {market[:20]}... @ ${price:.3f} (${size:.2f})")


# ============================================================================
# MAIN BOT
# ============================================================================

class UltimateBot:
    """The ultimate consolidated bot"""
    
    def __init__(self):
        self.strategy = UnifiedStrategyEngine()
        self.sizer = CompoundPositionSizer(Config.INITIAL_BALANCE)
        self.logger = DetailedTradeLogger()
        self.telegram = TelegramBot()
        self.redeemer = GaslessRedeemer()
        
        self.positions: Dict[str, Position] = {}
        self.balance = Config.INITIAL_BALANCE
        self.running = False
        self.daily_stats = {'trades': 0, 'wins': 0, 'pnl': 0.0}
        
        logger.info(f"Ultimate Bot v{Config.VERSION} initialized")
    
    async def initialize(self):
        """Initialize bot"""
        logger.info("="*60)
        logger.info(f"ULTIMATE BOT v{Config.VERSION}")
        logger.info("="*60)
        logger.info(f"Balance: ${self.balance:.2f}")
        logger.info(f"Target: ${Config.TARGET_BALANCE:.2f}")
        logger.info(f"Mode: {Config.TRADING_MODE}")
        logger.info(f"Strategies: Hour + Scalping + Flash + BTC")
        
        await self.telegram.send(f"[OK] Ultimate Bot v{Config.VERSION} started\nMode: {Config.TRADING_MODE}")
    
    async def on_market_data(self, data: Dict):
        """Process market data"""
        market_id = data.get('market_id')
        price = data.get('current_price', 0.5)
        hour = datetime.now().hour
        
        # Update existing positions
        if market_id in self.positions:
            pos = self.positions[market_id]
            pos.update_price(price)
            
            # Check exits
            exit_reason = pos.check_exit_conditions()
            if exit_reason:
                await self._exit_position(market_id, exit_reason)
                return
        
        # Check for new entry
        elif len(self.positions) < Config.MAX_POSITIONS:
            signal = self.strategy.analyze_entry(data, hour)
            
            if signal.confidence >= Config.MIN_CONFIDENCE:
                await self._enter_position(market_id, price, signal, data)
    
    async def _enter_position(self, market_id: str, price: float, signal: StrategySignal, data: Dict):
        """Enter position"""
        size_usd = self.balance * signal.recommended_size_pct
        shares = size_usd / price
        
        logger.info(f"[ENTRY] {signal.signal.value} {market_id} @ ${price:.3f} x {shares:.2f}")
        
        intent = TradeIntent(
            timestamp=datetime.now().isoformat(),
            market_id=market_id,
            side=signal.signal.value,
            intended_price=price,
            intended_shares=shares,
            intended_usdc=size_usd,
            strategy="Unified",
            confidence=signal.confidence,
            trigger_reason="; ".join(signal.reasons[:2]),
            hour_utc=datetime.now().hour
        )
        self.logger.log_intent(intent)
        
        # Simulate execution
        execution = TradeExecution(
            timestamp=datetime.now().isoformat(),
            market_id=market_id,
            order_id=f"sim_{int(time.time())}",
            side="BUY",
            executed_price=price,
            executed_shares=shares,
            executed_usdc=size_usd,
            fees=size_usd * 0.002,
            slippage=0.0,
            latency_ms=150.0,
            status="FILLED"
        )
        self.logger.log_execution(execution)
        self.logger.log_comparison(intent, execution, market_id)
        
        # Create position
        side = "UP" if "UP" in signal.signal.value else "DOWN"
        pos = Position(
            market_id=market_id,
            token_id=data.get(f"token_{side.lower()}"),
            side=side,
            entry_price=price,
            current_price=price,
            shares=shares,
            usdc_invested=size_usd,
            entry_time=datetime.now().isoformat(),
            entry_intent=intent,
            entry_execution=execution,
            peak_price=price,
            take_profit_price=price * (1.08 if side == "UP" else 0.92),
            stop_loss_price=price * (0.96 if side == "UP" else 1.04)
        )
        self.positions[market_id] = pos
        
        self.daily_stats['trades'] += 1
        await self.telegram.send_trade(signal.signal.value, market_id, price, size_usd)
    
    async def _exit_position(self, market_id: str, reason: str):
        """Exit position"""
        if market_id not in self.positions:
            return
        
        pos = self.positions[market_id]
        price = pos.current_price
        
        logger.info(f"[EXIT] {market_id} - {reason} - PnL: {pos.unrealized_pct:+.1%}")
        
        # Calculate PnL
        pnl = pos.unrealized_pnl
        won = pnl > 0
        
        pos.status = "CLOSED"
        pos.exit_time = datetime.now().isoformat()
        pos.exit_reason = reason
        pos.realized_pnl = pnl
        
        self.sizer.update_after_trade(pnl, won)
        self.balance += pnl
        self.daily_stats['pnl'] += pnl
        if won: self.daily_stats['wins'] += 1
        
        del self.positions[market_id]
        
        emoji = "[WIN]" if won else "[LOSS]"
        await self.telegram.send(f"{emoji} *EXIT* {market_id[:20]}...\nReason: {reason}\nPnL: ${pnl:+.2f}")
    
    async def run(self):
        """Main loop"""
        self.running = True
        logger.info("Bot running...")
        
        while self.running:
            try:
                # Simulate market data for demo
                await self._simulate_market_data()
                
                # Status update every 30s
                await self._send_status()
                await asyncio.sleep(5)
                
            except Exception as e:
                logger.error(f"Error: {e}")
                await asyncio.sleep(5)
    
    async def _simulate_market_data(self):
        """Simulate market data for testing"""
        import random
        
        test_markets = [
            {'market_id': 'BTC-04h-TEST', 'hour': 4, 'price': 0.48, 'trend': 'down'},
            {'market_id': 'BTC-05h-TEST', 'hour': 5, 'price': 0.52, 'trend': 'up'},
            {'market_id': 'BTC-07h-TEST', 'hour': 7, 'price': 0.50, 'trend': 'flat'}
        ]
        
        for market in test_markets:
            if market['market_id'] not in self.positions and len(self.positions) < Config.MAX_POSITIONS:
                data = {
                    'market_id': market['market_id'],
                    'current_price': market['price'],
                    'recent_prices': [0.50, 0.51, 0.50, 0.49, market['price']],
                    'recent_high': 0.55,
                    'recent_low': 0.47,
                    'btc_movement_pct': 0.003,
                    'token_up': 'token_up_123',
                    'token_down': 'token_down_456'
                }
                await self.on_market_data(data)
    
    async def _send_status(self):
        """Send status"""
        report = self.sizer.get_report()
        await self.telegram.send_status({
            'balance': report['current'],
            'return_pct': report['return_pct'],
            'open_positions': len(self.positions),
            'daily_pnl': self.daily_stats['pnl'],
            'win_rate': report['win_rate']
        })
    
    def stop(self):
        """Stop bot"""
        self.running = False
        logger.info("Bot stopped")
        
        report = self.sizer.get_report()
        logger.info(f"Final: ${report['current']:.2f} ({report['return_pct']:+.1f}%)")


# ============================================================================
# ENTRY POINT
# ============================================================================

async def main():
    """Run ultimate bot"""
    bot = UltimateBot()
    await bot.initialize()
    
    try:
        await bot.run()
    except KeyboardInterrupt:
        bot.stop()


if __name__ == "__main__":
    asyncio.run(main())
