# ALL STRATEGIES DOCUMENTATION

Complete list of ALL strategies integrated from ALL bot versions.

## From polybot-openclaw (Opus Version)

### 1. Maker Edge Strategy
**Source:** Jon Becker's research on maker advantage
**Concept:** Makers earn +1.12% avg excess return vs takers
**Implementation:**
- Buy NO at 75-95¢ (underpriced)
- Sell YES at <20¢ (overpriced due to optimism)
- Use limit orders for maker advantage
**Best For:** Sports/Entertainment markets (less efficient)
**Weight:** 15%

### 2. Longshot Bias Strategy
**Concept:** Exploit behavioral market inefficiencies
**Implementation:**
- Sell YES at longshot prices (<20¢) - retail overpays for hope
- Buy NO at high prices (>80¢) - retail undervalues favorites
**Edge:** Captures "optimism tax" from biased taker flow
**Weight:** 15%

### 3. Mean Reversion Strategy
**Concept:** Resolution is 50/50, deviations from 0.50 are mispricing
**Implementation:**
- Buy undervalued side when price deviates >10% from 0.50
- Extreme deviation (30%+) = 70% confidence
**Best For:** Markets with biased taker flow
**Weight:** 12%

### 4. Momentum Breakout Strategy
**Source:** 323K market analysis
**Concept:** BTC streak detection
**Probabilities:**
- 2 consecutive UP → 62% next UP
- 5 consecutive UP → 67.4% next UP
- Best hours: 15-18, 22 UTC for BTC
**Weight:** 12%

### 5. Oracle Lead Strategy
**Backtest:** Nov 2025, 1000x 1m candles
**Results:** BTC @ 0.15% threshold: 29 trades, 69% win rate
**Concept:** Front-run Chainlink oracle using Binance data
**Requirements:**
- BTC only (backtest validated)
- Fresh impulse (<8 seconds)
- Magnitude >= 0.15%
- Polymarket price still near 0.50
**Weight:** 10%

### 6. BTC Volume Sniper
**Concept:** High volume = strong directional signal
**Triggers:** Volume spikes >2x average
**Weight:** 8%

### 7. Indicator Fusion
**Concept:** Combine multiple technical indicators
**Components:** RSI, MACD, Bollinger Bands
**Weight:** 6%

### 8. Microstructure Maker
**Concept:** Order book microstructure analysis
**Detects:** Bid-ask imbalance, spoofing, absorption
**Weight:** 5%

### 9. Momentum Cascade
**Concept:** Multi-timeframe momentum alignment
**Triggers:** 1m, 5m, 15m all aligned
**Weight:** 8%

### 10. Volume Imbalance
**Concept:** Significant buy/sell pressure detection
**Triggers:** 3:1 volume ratio imbalance
**Weight:** 6%

## From tick_recorder_bot (Current Version)

### 11. Hour Edge Strategy
**Source:** 5,000 market analysis from PolyBackTest
**Findings:**
- 04h UTC: 100% UP win rate (+50pt edge)
- 07h UTC: 58.8% UP win rate (+8.8pt edge)
- 05h/08h/09h UTC: 64.7% DOWN win rate (+14.7pt edge)
- 10h UTC: 66.7% DOWN win rate (+16.7pt edge)
**Weight:** 12%

### 12. Scalping Strategy
**Concept:** Quick momentum trades
**Triggers:** Price moves >2% in 5 seconds
**Execution:** Fast entry/exit within 30-60 seconds
**Weight:** 10%

### 13. Flash Crash Strategy
**Concept:** Mean reversion after extreme moves
**Triggers:** >30% drop from recent high or >30% spike from low
**Action:** Buy crash (reversion up), sell spike (reversion down)
**Weight:** 8%

### 14. BTC Correlation Strategy
**Finding:** 0.2-0.5% BTC movement → 66.7% UP win rate
**Implementation:**
- BTC moves 0.2-0.5% = UP bias
- BTC flat (<0.1%) = DOWN bias
- BTC >0.5% = neutral
**Weight:** 6%

### 15. Model 2 ML Strategy
**Purpose:** Exit timing optimization
**Input:** Position data, time held, unrealized PnL
**Output:** Exit probability (0-1)
**Action:** Exit if score <0.3
**Weight:** 5%

## Strategy Performance Targets

| Strategy | Target Win Rate | Min Trades | Action if Poor |
|----------|----------------|------------|----------------|
| hour_edge | 65%+ | 20 | Disable if <50% |
| maker_edge | 55%+ | 20 | Reduce weight |
| longshot_bias | 58%+ | 20 | Disable if <48% |
| mean_reversion | 52%+ | 20 | Improve threshold |
| momentum_breakout | 60%+ | 20 | Disable if <52% |
| oracle_lead | 65%+ | 15 | BTC only - keep |
| scalping | 55%+ | 30 | Reduce size |
| flash_crash | 60%+ | 15 | Keep - rare but strong |
| btc_correlation | 55%+ | 20 | Adjust thresholds |

## Strategy Selection Logic

```
Market Data Arrives
    ↓
Run ALL enabled strategies (9-15)
    ↓
Each returns: signal + confidence + metadata
    ↓
Filter: confidence >= 0.55
    ↓
Weight by strategy performance
    ↓
Rank by weighted confidence
    ↓
Select top signal
    ↓
Execute with Kelly sizing
```

## Auto-Optimization

The bot automatically:
1. **Tracks** every strategy's performance
2. **Disables** strategies with <45% win rate after 20 trades
3. **Reduces** weight of strategies with <50% win rate
4. **Increases** weight of strategies with >60% win rate
5. **Recommends** improvements for underperforming strategies

## Manual Override

Edit `strategy_performance.json` to:
- Enable/disable strategies
- Adjust weights
- Reset performance data

## Best Strategy Combinations

### High Confidence Setups (70%+ win rate):
1. **04h UTC** + Hour Edge + Mean Reversion
2. **Oracle Lead** BTC + 0.15%+ impulse
3. **Flash Crash** >30% drop + Scalping momentum

### Medium Confidence (55-65% win rate):
1. Maker Edge + Longshot Bias
2. Momentum Breakout 3+ streak
3. BTC Correlation 0.3% move

## Strategy Development Guidelines

To add a new strategy:
1. Add to `AllStrategies` class
2. Set initial weight in Config
3. Run 20+ backtest trades
4. If win rate >55%, enable for live
5. If win rate <45%, disable or improve

## Performance Monitoring

Check `strategy_optimizer.py` output for:
- Win rates by strategy
- PnL contribution
- Optimal weights
- Removal recommendations
