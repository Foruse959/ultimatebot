"""Ultimatebot orchestrator: paper-first decision pipeline."""
from .config import CONFIG
from .models import MarketSnapshot, Signal
from .strategies import StrategyEnsemble
from .risk import AccountState, RiskManager
from .ml_adapter import MicroMLAdapter


class UltimateBot:
    def __init__(self, cfg=CONFIG):
        self.cfg = cfg
        self.strategies = StrategyEnsemble()
        self.risk = RiskManager(cfg)
        self.ml = MicroMLAdapter(cfg.runtime.ml_enabled)
        self.state = AccountState(
            balance=cfg.risk.starting_balance,
            start_of_day_balance=cfg.risk.starting_balance,
            start_of_month_balance=cfg.risk.starting_balance,
            peak_balance=cfg.risk.starting_balance,
            total_start_balance=cfg.risk.starting_balance,
        )

    def decide(self, market: MarketSnapshot, price_history=None, outcomes=None) -> dict:
        signal = self.strategies.analyze(market, price_history=price_history, outcomes=outcomes)
        if not signal:
            return {"action": "HOLD", "reason": "no strategy signal"}
        ml_decision = self.ml.score_entry(signal, market)
        signal.confidence = ml_decision.entry_confidence
        allowed, reason, amount = self.risk.allow_entry(signal, self.state)
        return {
            "action": "ENTER" if allowed else "HOLD",
            "allowed": allowed,
            "reason": reason,
            "amount": amount,
            "signal": signal,
            "ml_source": ml_decision.source,
            "mode": self.cfg.runtime.mode,
        }


def demo() -> dict:
    bot = UltimateBot()
    market = MarketSnapshot(
        coin="BTC", timeframe=5, market_id="demo", up_token_id="up", down_token_id="down",
        up_mid=0.18, down_mid=0.82, up_spread_bps=120, down_spread_bps=130,
        seconds_remaining=300, volume_24h=1000, liquidity=2000,
    )
    return bot.decide(market, price_history=[100+i*0.1 for i in range(25)], outcomes=["UP", "UP"])


if __name__ == "__main__":
    result = demo()
    sig = result.get("signal")
    print({k: v for k, v in result.items() if k != "signal"})
    if sig:
        print(sig)
