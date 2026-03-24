# AETHER-TRADER QUICK START FOR NEW AGENT

## WHAT IS THIS?
Aether-Trader is an autonomous AI cryptocurrency trading system running on a headless Linux server (WSL).

## CURRENT STATUS (2026-03-23)
- **Status:** ✅ RUNNING (PID 578098)
- **Mode:** Enhanced (all 7 features active)
- **Session:** Fresh start (Cycle #1+)
- **Type:** Paper trading (simulated, no real money)

## ESSENTIAL FILES TO REVIEW

### 1. Main Trading System
**File:** `enhanced_aether.py`
**What it does:**
- Runs 12 trading bots (BTC/ETH/SOL/XRP)
- Cycles every 70 seconds
- Has ML, Risk, Alerts, Strategy switching
- Integrates browser data

**Key Classes:**
- `EnhancedAetherCommander` - Main controller
- `TradingBot` - Individual bot logic

### 2. Original System (Backup)
**File:** `Aether_Commander.py`
**Use if:** enhanced_aether.py fails
**Simpler:** Basic trading without enhancements

### 3. Enhancement Report
**File:** `aether_enhancement_report.md`
**Read for:** Complete documentation of all 7 features

## HOW THE SYSTEM WORKS

### Trading Loop:
1. Every 70 seconds: Run all bots
2. Every minute: Generate report
3. Every 5 cycles: Optimize (kill/clone bots)
4. Every 5 minutes: Refresh browser data

### Bots:
- 12 bots total (3 strategies × 4 assets)
- Strategies: Kotegawa, Scalper, Wynn
- Each has $500 simulated balance
- Scores determine survival

### Enhancements:
- **ML Predictor:** Blocks bad trades
- **Risk Manager:** Circuit breakers, daily limits
- **Strategy Selector:** Auto-switch based on market
- **Alert Manager:** Notifications on events
- **Browser Intel:** Fear & Greed, trending coins
- **MCP Integration:** External data sources
- **Dashboard:** Web UI on port 5000

## CRITICAL DIRECTORIES

```
/root/.openclaw/workspace/pro-trader/
├── Aether_Commander.py          # Original system
├── enhanced_aether.py           # Enhanced system (USE THIS)
├── aether_super_system.py       # Manager script
│
├── aether_ml_predictor.py       # ML predictions
├── sentiment_scraper.py         # News sentiment
├── risk_manager.py              # Risk controls
├── alert_manager.py             # Alerts
├── strategy_selector.py         # Dynamic strategies
├── mcp_integration.py           # External data
├── dashboard_server.py          # Web dashboard
│
├── browser_automation.py        # Market scraping
├── aether_browser_integration.py # Trading integration
│
├── social_automation/           # Reddit/Twitter
│   ├── reddit_automation.py
│   ├── twitter_automation.py
│   └── aether_social_scraper.py
│
├── browser_data/                # Scraped market data
│   ├── fear_greed_*.json
│   ├── trending_*.json
│   └── chart_BTC_*.png
│
└── logs/                        # System logs
    └── commander.log
```

## KEY CONFIGURATION

### Database:
- **Path:** `/root/.openclaw/workspace/Aether-Trader/data/commander.db`
- **Type:** SQLite
- **Tables:** trades, bot_performance

### Logs:
- **Path:** `/root/.openclaw/workspace/Aether-Trader/logs/commander.log`
- **Rotation:** Manual (check size)

### Credentials (Secure):
- **Path:** `/root/.openclaw/credentials/`
- **Files:** reddit_credentials.json, twitter_credentials.json
- **Perms:** 600 (secure)

## HOW TO CHECK STATUS

```bash
# Check if running
ps aux | grep enhanced_aether

# View logs
tail -f /root/.openclaw/workspace/Aether-Trader/logs/commander.log

# Check database
sqlite3 /root/.openclaw/workspace/Aether-Trader/data/commander.db "SELECT * FROM bot_performance ORDER BY timestamp DESC LIMIT 5;"

# Check browser data
ls -la /root/.openclaw/workspace/pro-trader/browser_data/

# View dashboard
curl http://localhost:5000
```

## COMMON OPERATIONS

### Restart Trading:
```bash
pkill -f enhanced_aether.py
cd /root/.openclaw/workspace/pro-trader
nohup python3 enhanced_aether.py > logs/trading.log 2>&1 &
```

### Check Current P&L:
```bash
tail -100 /root/.openclaw/workspace/Aether-Trader/logs/commander.log | grep "Total P&L"
```

### View Active Bots:
```bash
tail -50 /root/.openclaw/workspace/Aether-Trader/logs/commander.log | grep "Active Bots"
```

### Start Dashboard:
```bash
cd /root/.openclaw/workspace/pro-trader
python3 dashboard_server.py
# Access at http://localhost:5000
```

## IMPORTANT SAFETY RULES

1. **Paper Trading Only** - No real money
2. **Circuit Breaker** - Stops at 10% drawdown
3. **Daily Limit** - Max $500 loss/day
4. **Kill Threshold** - Bots die if score < 50
5. **Clone Threshold** - Bots clone if score > 150

## INTEGRATION POINTS

### For Sub-Agents:
- Monitor: Read `commander.log`
- Control: Can restart processes
- Report: Use `sessions_send` to parent
- Data: Access SQLite database

### For Browser Automation:
- Script runs on user's computer
- Sends data to server via HTTP or file
- I cannot access real browser from headless server

### For Social Media:
- Scripts exist for Reddit/Twitter
- Requires user's logged-in Chrome
- Must run on user's computer (GUI required)

## TROUBLESHOOTING

### System Won't Start:
- Check Python dependencies: `pip install -r requirements.txt`
- Check database exists: `ls Aether-Trader/data/`
- Check permissions: `chmod 755 pro-trader/`

### No Browser Data:
- Check browser_automation.py running
- Verify Coinbase API accessible
- Check network connectivity

### Database Locked:
- Kill all Python processes: `pkill -f python3`
- Restart fresh

### Out of Memory:
- Kill old processes
- Restart with `nohup`
- Monitor with `htop`

## NEXT ACTIONS

1. **Monitor Current System:**
   - Check PID 578098 is running
   - Review latest log entries
   - Verify dashboard on port 5000

2. **Understand Performance:**
   - Review cycle reports
   - Analyze bot scores
   - Check P&L trends

3. **Improve System:**
   - Review enhancement modules
   - Suggest new strategies
   - Optimize parameters

4. **Social Media:**
   - Cannot access from headless server
   - Use provided script on user's computer
   - Or get API keys

## QUESTIONS TO ASK DEVIN

1. What specific tasks need attention?
2. Should I focus on trading performance or social media?
3. Any specific improvements or bugs to fix?
4. Is dashboard accessible externally?
5. Need live trading integration or stay paper?

## FILES CREATED FOR THIS SESSION

1. `enhanced_aether.py` - Integrated trading system
2. `aether_super_system.py` - Manager script
3. `social_automation/*.py` - Social media tools
4. `AETHER_COMPLETE_ARCHIVE.md` - Full documentation
5. `AETHER_QUICK_START.md` - This file

## CONTACT

**Primary:** Aether-Trader subagent (PID 578098)
**Parent:** Devin (user)
**Status:** Active, running, trading

---

**Read these in order:**
1. This file (quick start)
2. `aether_enhancement_report.md` (full features)
3. `enhanced_aether.py` (code review)
4. `Aether_Commander.py` (original system)
