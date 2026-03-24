# WYNN Strategy Analysis - March 23, 2026

## Current Performance Issues

From live trading data:

### Bot Performance (Wynn Strategy Only):
- **Aether_BTC_WYN**: 2 trades, $-37.81 P&L, Score: 80.0 (dropped from 100)
- **Aether_ETH_WYN**: 1 trade, $-1.49 P&L, Score: 90.0
- **Aether_SOL_WYN**: 3 trades, $-0.07 P&L, Score: 70.0

### Root Causes Identified:

1. **Aggressive Entry Threshold**
   - Current: `momentum_threshold = 0.0003` (0.03%)
   - Problem: Too low, causing premature entries on noise
   - Recommendation: Increase to 0.0005 for volatile assets

2. **No Stop Loss Mechanism**
   - Current Wynn strategy has NO stop loss in the code
   - Problem: Positions ride losses indefinitely
   - Observation: BTC_WYN held from $70,933 → $70,915 (-$17.10)

3. **Static Parameters**
   - Single threshold for all assets
   - Problem: BTC/ETH need different thresholds than SOL/XRP

4. **Momentum Window Too Short**
   - Current: 5 periods
   - Problem: Too sensitive to short-term fluctuations

### Proposed Fixes:

1. Add stop loss: `stop_loss = 0.0005` (0.05%)
2. Increase BTC threshold to 0.0005
3. Add confirmation: require 2 consecutive momentum signals
4. Reduce position hold time max to 3 minutes

### Comparison with Scalper Strategy:
- Scalper bots are profitable (SOL_SCL: +$0.09)
- Scalper has tight profit targets (0.08%)
- Wynn needs similar tight risk controls

