# Polymarket Build Memory

Security: this file intentionally contains no raw private keys, Telegram tokens, API secrets, passphrases, or full `.env` values.

## A-to-Z report
See `POLYBOT_A_TO_Z_SESSION_REPORT_2026-05-18.md` in this folder for the full session report.

## Core build facts
- Deposit wallet used during the build: `0x4f9fBe93...d5CFC4`.
- Signer wallet was derived from the local private key; never expose it in chat or docs.
- pUSD/Polygon flow replaced older USDC.e assumptions.
- CLOB V2 deposit-wallet flow was the hard blocker.
- Final working order-signing fix from memory: use `signature_type=2` with EOA signer and deposit wallet maker/funder.
- Earlier `signature_type=3`/POLY_1271 attempts failed because signer/API key and deposit wallet flow did not match.
- Telegram bot integration worked and should remain enabled unless the owner explicitly disables it.

## Safety lessons
- Never test with FOK/market orders using real money; they can fill instantly.
- Prefer paper mode first.
- If live testing is required, use tiny/far-from-market limit orders and cancel immediately.
- Always sync real on-chain/CLOB balances before sizing.
- For small balances, dynamic sizing must respect Polymarket minimums and actual available balance.

## Bugs found/fixed in `polybot-openclaw`
- DOWN PnL formula was backwards, causing profitable DOWN positions to look like losses.
- Concurrent signal execution caused duplicate positions in the same market.
- Exit cascade could fail repeatedly on thin books; emergency exit fallback was added.
- Balance manager used configured starting balance instead of real on-chain balance.
- Positions were lost after restart because saved state was treated as stale.
- Missing price cache skipped TP/SL checks silently; fallback/logging was added.
- CLOB balance showed zero until balance allowance update was called after API credential setup.

## Strategy/model notes
- ML Model 2 exit timing was prioritized to avoid profit turning into loss.
- Model 2 observed test accuracy: ~94.4%, tiny model, sub-ms inference.
- Refined strategy set: `maker_edge`, `longshot_bias`, `hour_edge`, `mean_reversion`.
- Best simulation noted: `WINNING_BOT_v6_IMPROVED.py`, 457 trades / 500 ticks, 67.8% win rate, +84.9% simulated return.
- Strong individual simulated strategies included longshot bias and maker edge.

## Useful source folders
- `5min_trade_v2`: original/v2 bot, dashboards, pUSD/deposit-wallet experiments, CLOB signing tests.
- `polybot-openclaw`: production-style bot fixes, Telegram UI, dashboard, risk/executor fixes.
- `tick_recorder_bot`: tick/data recorder, ML/backtest experiments, execution realism.
- `ultimatebot`: consolidated strategy/dashboard/ML scaffold.

## Current recommended path
1. Keep `ultimatebot` paper-first by default.
2. Port only proven execution pieces from `polybot-openclaw` after tests.
3. Reuse the stronger dashboard/Telegram ideas from `polybot-openclaw` and `5min_trade_v2`.
4. Run backtest/paper gates before any live money.
5. Only trade live after balance, allowance, order signing, TP/SL, restart recovery, and Telegram alerts pass.
