"""Shared signal models for Ultimatebot."""
from dataclasses import dataclass, field
from typing import Any, Dict, Literal, Optional

Side = Literal["UP", "DOWN", "SELL_UP", "SELL_DOWN"]
Action = Literal["ENTER", "EXIT", "HOLD"]


@dataclass
class MarketSnapshot:
    coin: str
    timeframe: int
    market_id: str
    up_token_id: str
    down_token_id: str
    seconds_remaining: int = 9999
    category: str = "crypto"
    volume_24h: float = 0.0
    liquidity: float = 0.0
    up_mid: float = 0.5
    down_mid: float = 0.5
    up_spread_bps: float = 100.0
    down_spread_bps: float = 100.0
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Signal:
    action: Action
    side: Side
    confidence: float
    strategy: str
    reason: str
    token_id: Optional[str] = None
    entry_price: Optional[float] = None
    limit_price: Optional[float] = None
    size_pct: float = 0.02
    order_type: str = "maker"
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def score(self) -> float:
        edge_bps = float(self.metadata.get("edge_bps", 0) or 0)
        maker_bonus = 0.05 if self.order_type == "maker" else 0.0
        return self.confidence + maker_bonus + min(0.10, edge_bps / 10000)
