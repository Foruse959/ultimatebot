# Ultimatebot

Unified Polymarket trading bot blueprint built from the best parts of:

- `5min_trade_v2` — maker-first strategy, longshot bias, py-clob-client v0.34.6 style, proxy wallet support.
- `polybot-openclaw` — Beast Mode config, pUSD/V2 awareness, BTC/ETH/SOL/XRP, 5/15/30m, indicator/microstructure/momentum/mean-reversion ideas.
- `polybot-v3` — 30% take-profit, 15% stop-loss, 4-layer risk protection, dynamic sizing, backtest/dry/live gates.
- `tick_recorder_bot` — real tick recording, multi-exchange websocket pruning, execution-quality realism, micro-ML entry/exit/sizing concept.

## A-to-Z report + build memory

- `POLYBOT_A_TO_Z_SESSION_REPORT_2026-05-18.md` — full session/build report.
- `POLYMARKET_BUILD_MEMORY.md` — condensed memory of Polymarket build decisions, fixes, and safety lessons.

## Current state

This folder is a clean unified scaffold, not a live-money bot yet. It has a working paper-first decision pipeline:

```bash
python -m ultimatebot.app
```

## Safety defaults

- `TRADING_MODE=paper`
- maker-first orders
- no market/FOK test orders
- `POLY_SIGNATURE_TYPE=2` default because prior memory says deposit wallet flow works with signature type 2
- four-layer risk halt:
  - 5% daily loss
  - 15% monthly loss
  - 25% drawdown
  - 40% total loss

## Strategy ensemble

Implemented in `strategies.py`:

1. `MakerEdge` — buy DOWN/NO below mid when spread supports maker edge.
2. `LongshotBias` — sell overpriced YES longshots and buy underpriced high-probability NO.
3. `MeanReversion` — binary markets drift back toward fair 50/50 when one side is too expensive.
4. `MomentumBreakout` — streak/base-rate/time-of-day BTC logic from Beast Mode.
5. `QuantEdge` — z-score + momentum from v3.

The ensemble picks the highest-scoring maker-biased signal.

## ML + tick recorder

- `ml_adapter.py` has fast deterministic fallbacks now and an integration point for `tick_recorder_bot/ml_models`.
- `ticks.py` defines a parallel tick recorder skeleton for Binance/Coinbase/Kraken/Bybit/OKX latency pruning.

## Next build steps

1. Wire real `GammaClient` + `ClobClient` adapters from `5min_trade_v2` / `polybot-openclaw`.
2. Copy/port Telegram handlers and add commands: `/trade`, `/stop`, `/status`, `/positions`, `/coins`, `/timeframes`, `/panic`.
3. Add paper-trader execution loop using real orderbooks.
4. Connect tick recorder to live websocket feeds.
5. Add CSV/event logs and backtest replay.
6. Only after paper/backtest pass, add live trader behind typed confirmation.

## Minimal API

```python
from ultimatebot.app import UltimateBot
from ultimatebot.models import MarketSnapshot

bot = UltimateBot()
result = bot.decide(MarketSnapshot(...))
```

Result includes action, risk approval, size, signal, ML source, and mode.
