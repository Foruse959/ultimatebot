"""Risk manager: v3 four-layer protection + dynamic sizing + ML hook."""
from dataclasses import dataclass
from .config import CONFIG
from .models import Signal


@dataclass
class AccountState:
    balance: float
    start_of_day_balance: float
    start_of_month_balance: float
    peak_balance: float
    total_start_balance: float
    consecutive_losses: int = 0
    consecutive_wins: int = 0
    open_positions: int = 0


class RiskManager:
    def __init__(self, cfg=CONFIG):
        self.cfg = cfg

    def halt_reason(self, state: AccountState) -> str | None:
        r = self.cfg.risk
        if (state.start_of_day_balance - state.balance) / max(state.start_of_day_balance, 1) >= r.daily_max_loss_pct:
            return "daily loss limit hit"
        if (state.start_of_month_balance - state.balance) / max(state.start_of_month_balance, 1) >= r.monthly_max_loss_pct:
            return "monthly loss limit hit"
        if (state.peak_balance - state.balance) / max(state.peak_balance, 1) >= r.max_drawdown_pct:
            return "max drawdown halt"
        if (state.total_start_balance - state.balance) / max(state.total_start_balance, 1) >= r.total_max_loss_pct:
            return "total loss permanent halt"
        if state.consecutive_losses >= r.consecutive_loss_halt:
            return "consecutive loss halt"
        return None

    def position_size(self, signal: Signal, state: AccountState, ml_size_pct: float | None = None) -> float:
        r = self.cfg.risk
        size_pct = ml_size_pct if ml_size_pct is not None else r.base_position_pct
        size_pct *= max(0.2, 0.8 ** state.consecutive_losses)
        size_pct *= min(1.5, 1.1 ** state.consecutive_wins)
        size_pct *= 1.0 + max(0.0, signal.confidence - 0.60)
        size_pct = min(size_pct, r.max_position_pct)
        amount = state.balance * size_pct
        return max(0.0, amount if amount >= r.min_trade_size else 0.0)

    def allow_entry(self, signal: Signal, state: AccountState) -> tuple[bool, str, float]:
        halt = self.halt_reason(state)
        if halt:
            return False, halt, 0.0
        if signal.confidence < 0.55:
            return False, "confidence below hard floor", 0.0
        size = self.position_size(signal, state)
        if size <= 0:
            return False, "position below min trade size", 0.0
        return True, "ok", size
