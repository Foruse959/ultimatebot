"""Micro-ML adapter with deterministic fallbacks."""
from dataclasses import dataclass
from .models import Signal, MarketSnapshot


@dataclass
class MLDecision:
    entry_confidence: float
    exit_action: str = "HOLD"
    size_pct: float | None = None
    source: str = "fallback"


class MicroMLAdapter:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.predictor = None
        if enabled:
            try:
                from ml_models import MicroMLPredictor
                self.predictor = MicroMLPredictor()
                self.predictor.load_models()
            except Exception:
                self.predictor = None

    def score_entry(self, signal: Signal, market: MarketSnapshot) -> MLDecision:
        # Fallback mirrors tick_recorder_bot idea: fast local features, no LLM latency.
        spread = market.up_spread_bps if signal.side in {"UP", "SELL_UP"} else market.down_spread_bps
        spread_penalty = min(0.10, max(0, spread - 150) / 5000)
        edge_bonus = min(0.10, float(signal.metadata.get("edge_bps", 0) or 0) / 10000)
        conf = max(0.0, min(0.99, signal.confidence + edge_bonus - spread_penalty))
        return MLDecision(entry_confidence=conf, source="fallback_rules")

    def exit_action(self, pnl_pct: float, seconds_remaining: int, price_velocity: float = 0.0) -> str:
        if pnl_pct >= 0.30:
            return "SELL_NOW"
        if pnl_pct <= -0.15:
            return "SELL_NOW"
        if seconds_remaining < 30 and pnl_pct > 0:
            return "SELL_NOW"
        if seconds_remaining < 15:
            return "HOLD_TO_RESOLUTION"
        if pnl_pct > 0.10 and price_velocity < 0:
            return "SELL_NOW"
        return "HOLD"
