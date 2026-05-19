"""Tick recorder design stub: parallel websockets + latency pruning integration point."""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List


@dataclass
class Tick:
    symbol: str
    source: str
    bid: float
    ask: float
    mid: float
    bid_volume: float = 0.0
    ask_volume: float = 0.0
    latency_ms: float = 0.0
    ts: str = ""

    def __post_init__(self):
        if not self.ts:
            self.ts = datetime.now(timezone.utc).isoformat()


class ParallelTickRecorder:
    """Skeleton imported from tick_recorder_bot concept.
    Real websocket implementation should reuse tick_recorder_bot modules or add adapters here.
    """
    def __init__(self, sources: List[str] | None = None, prune_threshold_ms: float = 100.0):
        self.sources = sources or ["binance", "coinbase", "kraken", "bybit", "okx"]
        self.prune_threshold_ms = prune_threshold_ms
        self.latencies: Dict[str, float] = {}
        self.latest: Dict[str, Tick] = {}

    def update_tick(self, tick: Tick) -> None:
        self.latest[tick.symbol] = tick
        self.latencies[tick.source] = tick.latency_ms

    def slow_sources(self) -> List[str]:
        return [s for s, ms in self.latencies.items() if ms > self.prune_threshold_ms]

    def best_tick(self, symbol: str) -> Tick | None:
        return self.latest.get(symbol)
