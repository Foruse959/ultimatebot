"""Unified strategy ensemble: v2 maker edge + v2.2 beast mode + v3 quant + tick-bot ideas."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from statistics import mean, pstdev
from typing import Dict, List, Optional

from .config import CONFIG
from .models import MarketSnapshot, Signal


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


class MakerEdge:
    name = "maker_edge"

    def analyze(self, m: MarketSnapshot) -> Optional[Signal]:
        spread = m.down_spread_bps
        mult = CONFIG.market.spread_multipliers.get(m.category.lower(), 1.5)
        if spread < 50 * mult or not 0.35 <= m.down_mid <= 0.95:
            return None
        limit = clamp(m.down_mid - max(0.005, m.down_mid * 0.015), 0.01, 0.99)
        edge_bps = (m.down_mid - limit) / max(m.down_mid, 0.01) * 10000
        if edge_bps < 50:
            return None
        conf = 0.55 + (0.10 if m.down_mid > 0.80 else 0) + min(0.10, spread / 5000)
        return Signal("ENTER", "DOWN", clamp(conf, 0.3, 0.9), self.name,
                      f"Maker NO edge: buy DOWN below mid; edge={edge_bps:.0f}bps spread={spread:.0f}bps",
                      token_id=m.down_token_id, entry_price=m.down_mid, limit_price=limit,
                      metadata={"edge_bps": edge_bps, "source": "5min_trade_v2"})


class LongshotBias:
    name = "longshot_bias"

    def analyze(self, m: MarketSnapshot) -> Optional[Signal]:
        if m.up_mid < 0.20 and m.up_spread_bps >= 30:
            limit = clamp(m.up_mid + max(0.01, m.up_mid * 0.10), 0.01, 0.99)
            edge_bps = (limit - m.up_mid) / max(m.up_mid, 0.01) * 10000
            return Signal("ENTER", "SELL_UP", clamp(0.62 + (0.10 if m.up_mid < 0.10 else 0), 0.35, 0.90), self.name,
                          f"Sell overpriced YES longshot; edge={edge_bps:.0f}bps",
                          token_id=m.up_token_id, entry_price=m.up_mid, limit_price=limit,
                          metadata={"edge_bps": edge_bps, "source": "5min_trade_v2"})
        if m.down_mid > 0.80 and m.down_spread_bps >= 30:
            limit = clamp(m.down_mid - max(0.01, m.down_mid * 0.025), 0.01, 0.99)
            edge_bps = (m.down_mid - limit) / max(m.down_mid, 0.01) * 10000
            return Signal("ENTER", "DOWN", clamp(0.66 + (0.08 if m.down_mid > 0.90 else 0), 0.40, 0.92), self.name,
                          f"Buy underpriced high-probability NO; edge={edge_bps:.0f}bps",
                          token_id=m.down_token_id, entry_price=m.down_mid, limit_price=limit,
                          metadata={"edge_bps": edge_bps, "source": "5min_trade_v2"})
        return None


class MeanReversion:
    name = "mean_reversion"

    def analyze(self, m: MarketSnapshot) -> Optional[Signal]:
        if m.seconds_remaining < 60:
            return None
        if m.up_mid - 0.50 >= 0.10:
            conf = 0.52 + min(0.18, (m.up_mid - 0.60))
            return Signal("ENTER", "DOWN", conf, self.name, f"UP deviated {m.up_mid-0.5:.1%} above fair 50/50; buy DOWN",
                          token_id=m.down_token_id, entry_price=m.down_mid, limit_price=clamp(m.down_mid - 0.01, 0.01, 0.99),
                          metadata={"source": "polybot-openclaw", "deviation": m.up_mid - 0.5})
        if m.down_mid - 0.50 >= 0.10:
            conf = 0.52 + min(0.18, (m.down_mid - 0.60))
            return Signal("ENTER", "UP", conf, self.name, f"DOWN deviated {m.down_mid-0.5:.1%} above fair 50/50; buy UP",
                          token_id=m.up_token_id, entry_price=m.up_mid, limit_price=clamp(m.up_mid - 0.01, 0.01, 0.99),
                          metadata={"source": "polybot-openclaw", "deviation": m.down_mid - 0.5})
        return None


class MomentumBreakout:
    name = "momentum_breakout"
    up_probs = {2: 0.620, 3: 0.630, 4: 0.647, 5: 0.674}
    bullish_hours = {11, 15, 16, 18, 22}
    base_rates = {"BTC": 0.545, "ETH": 0.504, "SOL": 0.501, "XRP": 0.491}

    def analyze(self, m: MarketSnapshot, outcomes: List[str] | None = None) -> Optional[Signal]:
        outcomes = outcomes or []
        up_score = down_score = 0.0
        labels: List[str] = []
        if len(outcomes) >= 2 and outcomes[-1] == "UP":
            streak = 0
            for x in reversed(outcomes):
                if x == "UP": streak += 1
                else: break
            if streak >= 2:
                p = self.up_probs.get(min(streak, 5), 0.62)
                up_score += (p - 0.5) * 0.4
                labels.append(f"{streak}x UP streak {p:.0%}")
        hour = datetime.now(timezone.utc).hour
        if m.coin == "BTC" and hour in self.bullish_hours:
            up_score += 0.01
            labels.append(f"bullish UTC hour {hour}")
        base = self.base_rates.get(m.coin, 0.5)
        if base > 0.51:
            up_score += (base - 0.5) * 0.25
            labels.append(f"{m.coin} base {base:.1%}")
        elif base < 0.49:
            down_score += (0.5 - base) * 0.25
        if up_score > down_score and up_score > 0.02:
            return Signal("ENTER", "UP", clamp(0.45 + up_score * 3, 0.45, 0.85), self.name, "Momentum UP: " + "; ".join(labels),
                          token_id=m.up_token_id, entry_price=m.up_mid, limit_price=clamp(m.up_mid - 0.01, 0.01, 0.99), metadata={"source": "polybot-openclaw"})
        if down_score > up_score and down_score > 0.02:
            return Signal("ENTER", "DOWN", clamp(0.45 + down_score * 3, 0.45, 0.85), self.name, "Momentum DOWN: " + "; ".join(labels),
                          token_id=m.down_token_id, entry_price=m.down_mid, limit_price=clamp(m.down_mid - 0.01, 0.01, 0.99), metadata={"source": "polybot-openclaw"})
        return None


class QuantEdge:
    name = "quant_edge"

    def analyze(self, m: MarketSnapshot, prices: List[float] | None = None) -> Optional[Signal]:
        prices = prices or []
        if len(prices) < 20:
            return None
        last20 = prices[-20:]
        sd = pstdev(last20)
        if sd <= 0:
            return None
        z = (prices[-1] - mean(last20)) / sd
        mom = (mean(prices[-5:]) - mean(prices[-10:])) / max(mean(prices[-10:]), 1e-9)
        if z > 2 and mom < -0.001:
            return Signal("ENTER", "DOWN", clamp(abs(z) / 3, 0.50, 0.90), self.name, f"Quant mean reversion z={z:.2f} mom={mom:.3%}",
                          token_id=m.down_token_id, entry_price=m.down_mid, limit_price=clamp(m.down_mid - 0.01, 0.01, 0.99), metadata={"source": "polybot-v3", "z": z})
        if z < -2 and mom > 0.001:
            return Signal("ENTER", "UP", clamp(abs(z) / 3, 0.50, 0.90), self.name, f"Quant rebound z={z:.2f} mom={mom:.3%}",
                          token_id=m.up_token_id, entry_price=m.up_mid, limit_price=clamp(m.up_mid - 0.01, 0.01, 0.99), metadata={"source": "polybot-v3", "z": z})
        return None


@dataclass
class StrategyEnsemble:
    strategies: List[object] = field(default_factory=lambda: [MakerEdge(), LongshotBias(), MeanReversion(), MomentumBreakout(), QuantEdge()])

    def analyze(self, market: MarketSnapshot, price_history: List[float] | None = None, outcomes: List[str] | None = None) -> Optional[Signal]:
        signals: List[Signal] = []
        for s in self.strategies:
            if isinstance(s, QuantEdge):
                sig = s.analyze(market, price_history)
            elif isinstance(s, MomentumBreakout):
                sig = s.analyze(market, outcomes)
            else:
                sig = s.analyze(market)
            if sig:
                signals.append(sig)
        if not signals:
            return None
        return max(signals, key=lambda x: x.score)
