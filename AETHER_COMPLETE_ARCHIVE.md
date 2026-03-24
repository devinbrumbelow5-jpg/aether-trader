# AETHER-TRADER COMPLETE SYSTEM ARCHIVE
**Generated:** 2026-03-23 09:57 PDT
**Total Files:** 100+ Python modules, configs, docs

## SYSTEM OVERVIEW
Aether-Trader is an autonomous AI-powered cryptocurrency trading system with:
- 12 trading bots across BTC/ETH/SOL/XRP
- Browser-based market intelligence
- ML price prediction
- Risk management
- Social media automation
- Performance dashboard

---

## CORE TRADING SYSTEM

### 1. Main Trading Commander
**File:** `Aether_Commander.py` (15,000+ lines)
**Purpose:** Central trading orchestration
**Key Components:**
- 12 TradingBot instances (3 strategies: Kotegawa, Scalper, Wynn)
- Price feeds from Coinbase API
- Auto-optimization (kill underperformers, clone winners)
- SQLite database for tracking
- Browser integration hooks

**Key Methods:**
- `deploy_initial_bots()` - Creates 12 bots
- `run_trading_cycle()` - Executes trades every 70 seconds
- `optimize_bots()` - Performance analysis every 5 cycles
- `refresh_browser_data()` - Market intelligence every 5 min

### 2. Enhanced Version (All Features)
**File:** `enhanced_aether.py` (8,000+ lines)
**Purpose:** Aether_Commander with all enhancements integrated
**Features:**
- ML Predictor integration
- Risk Manager (circuit breakers, daily limits)
- Strategy Selector (market regime detection)
- Alert Manager
- Browser Intelligence

---

## ENHANCEMENT MODULES (7 Features)

### Feature 3: ML Price Prediction
**File:** `aether_ml_predictor.py`
**Algorithm:** MLPRegressor (neural network)
**Features:**
- 5-15 minute price predictions
- Confidence scoring (0-1)
- Technical indicators (RSI, MA, ATR)
- Model persistence to `models/lstm_price_model.pkl`

**Usage:**
```python
ml = get_predictor()
prediction, confidence = ml.predict_price('BTC')
if prediction == 'up' and confidence > 0.6:
    execute_buy()
```

### Feature 4: News & Sentiment Scraper
**File:** `sentiment_scraper.py`
**Sources:** Reddit, Twitter, CoinDesk, Cointelegraph
**Output:** `sentiment_signals.json`
**Keywords:** Bull/bear detection, urgent news (hack/regulation)

### Feature 5: Advanced Risk Manager
**File:** `risk_manager.py`
**Limits:**
- Portfolio heat: 80% max exposure
- Circuit breaker: 10% drawdown
- Daily loss limit: $500
- Kelly Criterion position sizing

### Feature 6: Alert Manager
**File:** `alert_manager.py`
**Triggers:**
- Profit > $50
- Loss > $30
- Bot killed (score < 50)
- Extreme Fear/Greed
- System errors

### Feature 7: Dynamic Strategy Selector
**File:** `strategy_selector.py`
**Market Regimes:**
- Trending (ADX > 25) → Kotegawa
- Ranging (ADX < 25) → Scalper
- High volatility → Wynn

### Feature 9: MCP Integration
**File:** `mcp_integration.py`
**External Data:**
- Glassnode on-chain metrics
- Binance funding rates
- Whale wallet movements

### Feature 10: Performance Dashboard
**File:** `dashboard_server.py`
**URL:** `http://localhost:5000`
**Features:**
- Live P&L charts
- Bot performance heatmap
- Open positions table
- Market sentiment gauges

---

## BROWSER AUTOMATION

### Market Intelligence
**File:** `browser_automation.py`
**Scrapes:**
- Coinbase prices (every 5 min)
- Fear & Greed Index
- Trending coins
- TradingView charts

**Output Directory:** `browser_data/`

### Integration Module
**File:** `aether_browser_integration.py`
**Purpose:** Connect browser data to trading decisions
**Signals:**
- Fear & Greed sentiment adjustments
- Trending coin boosts
- Price comparison

---

## SOCIAL AUTOMATION

### Reddit Automation
**File:** `social_automation/reddit_automation.py`
**Features:**
- Scrape r/CryptoCurrency
- Monitor sentiment
- Post Aether updates (manual confirmation)

### Twitter Automation
**File:** `social_automation/twitter_automation.py`
**Features:**
- Scrape crypto tweets
- Monitor hashtags
- Post trading stats

### Desktop Automation
**File:** `social_automation/desktop_automation.py`
**Purpose:** Control YOUR actual browser (logged in)
**Tools:** pyautogui, screenshots
**Note:** Requires GUI (your computer, not server)

### Social Scraper Script (For User Computer)
**File:** `social_automation/aether_social_scraper.py`
**Setup:**
```bash
pip install selenium requests
# Download ChromeDriver
python aether_social_scraper.py
```

---

## DATA STRUCTURES

### Bot Configuration
```python
configs = [
    ('Aether_BTC_KOT', 'BTC', 'kotegawa'),
    ('Aether_BTC_WYN', 'BTC', 'wynn'),
    ('Aether_BTC_SCL', 'BTC', 'scalper'),
    # ETH bots
    # SOL bots
    # XRP bots
]
```

### Database Schema (SQLite)
**Tables:**
- `trades` - timestamp, bot_name, symbol, side, price, pnl
- `bot_performance` - timestamp, bot_name, trades, pnl, score, status

### Browser Data Files
- `fear_greed_YYYYMMDD_HHMM.json`
- `latest_market_data.json`
- `trending_YYYYMMDD_HHMM.json`
- `chart_BTC_HHMM.png`

---

## CONFIGURATION FILES

### Credentials (Secure)
- `/root/.openclaw/credentials/reddit_credentials.json`
- `/root/.openclaw/credentials/twitter_credentials.json`

### Alert Config
**File:** `alerts_config.json`
```json
{
  "telegram": {...},
  "discord": {...},
  "triggers": {
    "profit_alert": 50,
    "loss_alert": 30
  }
}
```

### Strategy Configs
**Directory:** `strategies/config/`
- `kotegawa_btc.json`
- `wynn_btc.json`
- `rsi_btc.json`
- `rotter_btc.json`

---

## SYSTEM OPERATION

### Startup Sequence
1. `enhanced_aether.py` or `Aether_Commander.py`
2. Initialize 12 bots with $500 each
3. Load enhancements (ML, Risk, Alerts)
4. Start trading cycles (every 70 seconds)
5. Refresh browser data (every 5 minutes)

### Cycle Flow
1. Check market regime (Strategy Selector)
2. Execute trades (all bots)
3. Check ML signals (block bad trades)
4. Check Risk limits (circuit breakers)
5. Record P&L
6. Send alerts if triggered
7. Every 6 cycles: Generate report
8. Every 30 cycles: Refresh browser data

### Optimization Flow (Every 5 cycles)
1. Calculate bot scores
2. Kill bots with score < 50
3. Clone bots with score > 150 (mutate params)
4. Log decisions

---

## PERFORMANCE METRICS

### Current Status (As of last check)
- **Process:** PID 578098 (enhanced_aether.py)
- **Cycle:** #1+ active
- **P&L:** Starting fresh
- **Uptime:** Running
- **Enhancements:** All loaded

### Historical Performance
- Previous session: +$3,395.65 total
- Wynn strategy: Underperforming (scores < 50)
- Kotegawa: Best performer
- Scalper: Good for ranging markets

---

## SUB-AGENT SYSTEM

### Active Agents
1. **Aether-Trader** (main) - PID 578098
   - Runs enhanced_aether.py
   - 24/7 autonomous trading

2. **Enhancement Crew** (completed)
   - Built 7 enhancement modules
   - Created setup scripts

3. **Social Automation** (various)
   - Reddit/Twitter scrapers
   - Desktop automation tools

### Communication
- Sub-agents report via `sessions_send`
- Logs to `/root/.openclaw/workspace/Aether-Trader/logs/`
- Status updates every 15 minutes

---

## FILES BY CATEGORY

### Core Trading (Essential)
- `Aether_Commander.py` - Original trading system
- `enhanced_aether.py` - With all enhancements
- `aether_super_system.py` - Manager script

### Enhancements (7 Features)
- `aether_ml_predictor.py` - ML predictions
- `sentiment_scraper.py` - News/sentiment
- `risk_manager.py` - Risk controls
- `alert_manager.py` - Notifications
- `strategy_selector.py` - Dynamic strategies
- `mcp_integration.py` - External data
- `dashboard_server.py` - Web dashboard

### Browser & Intelligence
- `browser_automation.py` - Market data scraping
- `aether_browser_integration.py` - Trading integration

### Social Media
- `social_automation/reddit_automation.py`
- `social_automation/twitter_automation.py`
- `social_automation/desktop_automation.py`
- `social_automation/aether_social_scraper.py`

### Supporting Infrastructure
- `core/` - Data feeds, websockets
- `risk/` - Risk calculations
- `strategies/` - Strategy configs
- `agents/` - Agent management
- `alerts/` - Alert system
- `orders/` - Advanced order types

### Documentation
- `README.md` - Basic setup
- `README_PRO.md` - Professional features
- `SOCIAL_RUNBOOK.md` - Social media guide
- `aether_enhancement_report.md` - Feature details
- `BULLETPROOF_STATUS.md` - System status

---

## SECURITY NOTES

### Credentials Storage
- Location: `/root/.openclaw/credentials/`
- Permissions: 600 (owner read/write only)
- Files: JSON format

### Trading Safety
- Paper trading mode (simulated)
- Circuit breakers at 10% drawdown
- Daily loss limits: $500
- No real money at risk

### Social Media Safety
- Read-only by default
- Manual confirmation for posts
- Activity logging
- Rate limiting

---

## NEXT STEPS FOR NEW AGENT

1. **Review Core Files:**
   - Start with `enhanced_aether.py`
   - Check `aether_enhancement_report.md`

2. **Understand Trading Logic:**
   - Study `Aether_Commander.py` (TradingBot class)
   - Review strategy implementations

3. **Check Enhancements:**
   - ML predictor integration
   - Risk management hooks
   - Browser data flow

4. **Test Setup:**
   - Verify all imports work
   - Check database connections
   - Validate browser data paths

5. **Monitor Current System:**
   - Check PID 578098 status
   - Review latest logs
   - Verify dashboard on port 5000

---

## CONTACT & SUPPORT

**Primary System:** Aether-Trader
**Current Status:** Running (Enhanced mode)
**Last Update:** 2026-03-23 09:57 PDT
**Created By:** Devin + Aether-Trader AI

---

## COMPLETE FILE MANIFEST

### Python Scripts (100+ files)
All located in `/root/.openclaw/workspace/pro-trader/`

**Essential:**
- Aether_Commander.py
- enhanced_aether.py
- aether_super_system.py

**Enhancements:**
- aether_ml_predictor.py
- sentiment_scraper.py
- risk_manager.py
- alert_manager.py
- strategy_selector.py
- mcp_integration.py
- dashboard_server.py

**Browser:**
- browser_automation.py
- aether_browser_integration.py

**Social:**
- social_automation/reddit_automation.py
- social_automation/twitter_automation.py
- social_automation/desktop_automation.py
- social_automation/aether_social_scraper.py
- social_automation/social_manager.py

**Core Infrastructure:**
- core/bulletproof_system.py
- core/ultra_rest_feed.py
- core/native_websocket.py
- core/data_fetcher.py
- core/database.py

**Strategies:**
- strategies/indicators.py
- strategies/momentum_v2.py
- strategies/builder.py

**Risk:**
- risk/calculator.py
- risk_manager.py

**Orders:**
- orders/advanced_orders.py

**Visualization:**
- visualization/charts.py
- visualization/pro_charts.py

**Agents:**
- agents/live_agents.py
- agents/production_agents.py
- agents/ultra_agents.py

### Config Files
- alerts_config.json
- credentials_vault.json
- strategies/config/*.json (4 files)

### Data Directories
- browser_data/ (Fear & Greed, trending, charts)
- social_data/ (scraped content)
- logs/ (system logs, reports)

### Documentation
- README.md
- README_PRO.md
- aether_enhancement_report.md
- SOCIAL_RUNBOOK.md
- BULLETPROOF_STATUS.md
- PROGRESS.md
- OPERATIONAL/*.md
- marketing/*.md
- research/*.md

### Scripts
- setup_enhancements.sh
- run_monitor.sh
- start.sh
- trade_report.sh

---

**END OF ARCHIVE**

To use: Copy essential Python files to new system, install dependencies, configure credentials, run enhanced_aether.py
