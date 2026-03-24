# Pro Trading Platform

A professional-grade cryptocurrency paper trading platform with AI trading agents, backtesting engine, risk management, and continuous learning capabilities.

## Features

### 1. Backtesting Engine
- Historical data from Yahoo Finance (1 year+ of data)
- Multiple strategy support (MA Crossover, RSI, Bollinger Bands, etc.)
- Performance metrics: Sharpe ratio, max drawdown, win rate, profit factor
- Walk-forward analysis capability
- Results saved to SQLite database

### 2. Strategy Builder
- JSON-based strategy configuration
- Built-in strategies:
  - Moving Average Crossover (SMA/EMA)
  - RSI Mean Reversion
  - MACD Momentum
  - Bollinger Bands
  - Breakout Detection
  - Mean Reversion
- Parameter optimization support

### 3. Performance Charts
- Interactive HTML dashboards using Plotly
- Equity curve visualization
- Drawdown analysis
- Monthly returns heatmap
- Trade distribution histograms
- Win/Loss analysis
- Correlation matrix heatmap

### 4. Alert System
- Price alerts (above/below target)
- Technical indicator alerts:
  - RSI overbought/oversold
  - MA crossovers
  - Volume spikes
- Stop loss and take profit notifications
- Background monitoring with callbacks

### 5. Multi-Timeframe Analysis
- Support: 1m, 5m, 15m, 1h, 4h, 1d, 1wk
- Automatic timeframe alignment
- Aggregated data caching

### 6. Correlation Matrix
- Calculate correlations between all symbols
- Visual heatmap generation
- Identify highly correlated pairs

### 7. Risk Calculator
- Position sizing based on volatility (ATR)
- Kelly Criterion calculator
- Portfolio heat (total risk exposure)
- Value at Risk (VaR) calculation
- Drawdown metrics

### 8. AI Trading Agents
Three professional trading strategies implemented:

**Takashi Kotegawa - Mean Reversion**
- Strategy: Buy when price is 20% below 25-day SMA
- Exit when price returns to SMA
- Used in the famous J-Com $100M trade

**James Wynn - Momentum Breakout**
- Strategy: Buy on momentum breakout with volume confirmation
- Uses price momentum and trend confirmation
- 3:1 risk/reward target

**Paul Rotter - Scalping**
- Strategy: Quick scalps on order flow
- Tight stops (0.5 ATR)
- Quick profits (1.0 ATR)
- Maximum 5-minute hold time

### 9. Learning Loop
- Automatic analysis every 10 trades
- Mistake identification:
  - Early exits
  - Missing stop losses
  - Oversized positions
  - Revenge trading
  - Emotional/manual exits
- Parameter optimization suggestions
- Performance tracking and improvement

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Or install individually
pip install pandas numpy yfinance plotly matplotlib requests
```

## Quick Start

### 1. Run Backtest
```bash
python main.py --mode backtest --symbol BTC --strategy ma_crossover --days 365
```

### 2. Run Paper Trading with AI Agents
```bash
# Run all agents
python main.py --mode paper --agents all --balance 10000

# Run specific agents
python main.py --mode paper --agents kotegawa,wynn --symbols BTC,ETH
```

### 3. Generate Dashboard
```bash
python main.py --mode dashboard
```

### 4. Run Learning Analysis
```bash
python main.py --mode learn
```

## Usage Examples

### Backtest Different Strategies

```bash
# Moving Average Crossover
python main.py --mode backtest --symbol BTC --strategy ma_crossover --fast 20 --slow 50 --ma-type ema

# RSI Mean Reversion
python main.py --mode backtest --symbol ETH --strategy rsi --rsi-period 14 --oversold 30 --overbought 70

# Bollinger Bands
python main.py --mode backtest --symbol BTC --strategy bollinger --bb-period 20 --bb-std 2.0

# AI Agent: Kotegawa
python main.py --mode backtest --symbol BTC --strategy kotegawa --timeframe 1d

# AI Agent: Wynn
python main.py --mode backtest --symbol BTC --strategy wynn --timeframe 1h

# AI Agent: Rotter
python main.py --mode backtest --symbol BTC --strategy rotter --timeframe 5m
```

### Multi-Symbol Paper Trading
```bash
python main.py --mode paper --agents all --symbols BTC,ETH,SOL,ADA --balance 10000 --timeframe 1h
```

## Project Structure

```
pro-trader/
├── main.py                    # Main entry point
├── requirements.txt           # Python dependencies
├── README.md                  # This file
│
├── core/                      # Core functionality
│   ├── database.py           # SQLite database operations
│   └── data_fetcher.py       # Price data fetching (yfinance)
│
├── strategies/                # Strategy definitions
│   ├── builder.py            # Strategy builder and configs
│   └── indicators.py         # Technical indicators
│
├── analysis/                  # Analysis tools
│   ├── backtest_engine.py    # Backtesting engine
│   └── learning_loop.py      # Learning and optimization
│
├── risk/                      # Risk management
│   └── calculator.py         # Position sizing, VaR, etc.
│
├── alerts/                    # Alert system
│   └── system.py             # Price and indicator alerts
│
├── agents/                    # AI Trading Agents
│   └── trading_agents.py     # Kotegawa, Wynn, Rotter agents
│
├── visualization/             # Charts and dashboards
│   └── charts.py             # Plotly chart generation
│
├── data/                      # Data storage
│   ├── cache/                # Cached price data
│   └── charts/               # Generated charts
│
├── strategies/config/         # Strategy config files
│   ├── kotegawa_btc.json
│   ├── wynn_btc.json
│   ├── rotter_btc.json
│   └── rsi_btc.json
│
└── logs/                      # Application logs
    └── trading.log
```

## Database Schema

The platform uses SQLite with the following tables:

- **price_data**: Historical OHLCV data
- **trades**: Trade records
- **strategies**: Strategy configurations
- **backtest_results**: Backtest performance data
- **alerts**: Active and triggered alerts
- **portfolio**: Portfolio snapshots
- **position_sizing**: Position sizing calculations
- **learning_log**: Learning loop analysis
- **agent_performance**: AI agent performance tracking

## Available Strategies

### Built-in Strategies

| Strategy | Type | Best For | Timeframe |
|----------|------|----------|-----------|
| MA Crossover | Trend Following | Trending markets | 1d, 1wk |
| RSI | Mean Reversion | Ranging markets | 1h, 4h |
| MACD | Momentum | Trend changes | 1h, 4h |
| Bollinger Bands | Mean Reversion | Volatile markets | 1h, 4h |
| Breakout | Momentum | Strong moves | 1h |

### AI Trading Agents

| Agent | Strategy | Risk Level | Avg Hold Time |
|-------|----------|------------|---------------|
| Kotegawa | Mean Reversion | Medium | 1-5 days |
| Wynn | Momentum | Medium-High | 4-24 hours |
| Rotter | Scalping | Low | 1-5 minutes |

## Configuration

### Strategy Configuration (JSON)

Example strategy config:
```json
{
  "name": "Kotegawa_BTC",
  "type": "mean_reversion",
  "symbol": "BTC",
  "timeframe": "1d",
  "parameters": {
    "ma_period": 25,
    "deviation_threshold": 0.20
  },
  "risk_management": {
    "risk_per_trade": 0.05,
    "stop_loss_atr_multiplier": 1.5,
    "take_profit_ma_touch": true
  },
  "entry_conditions": [...],
  "exit_conditions": [...]
}
```

## Performance Metrics

The platform calculates and tracks:

- **Total Return**: Overall strategy performance
- **Win Rate**: Percentage of winning trades
- **Profit Factor**: Gross profit / Gross loss
- **Sharpe Ratio**: Risk-adjusted return
- **Max Drawdown**: Largest peak-to-trough decline
- **Calmar Ratio**: Return / Max Drawdown
- **Average Trade**: Mean return per trade
- **Largest Win/Loss**: Extremes

## API Reference

### DataFetcher
```python
from core.data_fetcher import data_fetcher

# Fetch historical data
data = data_fetcher.fetch_data('BTC', '1d', days=365)

# Get multiple symbols
data_dict = data_fetcher.fetch_multiple(['BTC', 'ETH'], '1h')

# Get current price
price = data_fetcher.get_latest_price('BTC')
```

### Strategy Builder
```python
from strategies.builder import strategy_builder

# Create strategy
config = strategy_builder.create_ma_crossover_strategy(
    name="MyStrategy",
    symbol="BTC",
    timeframe="1d",
    fast_period=20,
    slow_period=50
)

# Save to file
strategy_builder.save_strategy_to_file(config, "config.json")
```

### Backtest Engine
```python
from analysis.backtest_engine import backtest_engine

# Run backtest
result = backtest_engine.run_ma_crossover_backtest(
    data, symbol, fast_period=20, slow_period=50
)

# Get metrics
print(result.metrics['total_return'])
print(result.metrics['sharpe_ratio'])
```

### Risk Calculator
```python
from risk.calculator import risk_calculator

# ATR-based position sizing
sizing = risk_calculator.calculate_atr_position_size(
    symbol="BTC",
    current_price=50000,
    account_balance=10000,
    atr=1500,
    atr_multiplier=2.0
)

# Kelly Criterion
kelly = risk_calculator.calculate_kelly_criterion(
    win_rate=0.55,
    avg_win=200,
    avg_loss=100,
    fraction=0.25  # Quarter Kelly
)
```

### Alert System
```python
from alerts.system import alert_system

# Create price alert
alert_id = alert_system.create_price_alert('BTC', 55000, 'above')

# Create RSI alert
alert_id = alert_system.create_rsi_alert('BTC', 30, 'oversold')

# Start monitoring
alert_system.start_monitoring()

# Register callback
def on_alert(alert, data):
    print(f"Alert triggered: {alert.alert_id}")

alert_system.register_callback(on_alert)
```

### AI Agents
```python
from agents.trading_agents import agent_manager

# Create agents
kotegawa = agent_manager.create_kotegawa_agent('BTC', '1d', 10000)
wynn = agent_manager.create_wynn_agent('BTC', '1h', 10000)
rotter = agent_manager.create_rotter_agent('BTC', '5m', 10000)

# Run backtest
result = kotegawa.run_backtest(data)

# Get performance
summary = kotegawa.get_performance_summary()
```

## Troubleshooting

### No Data Available
- Check internet connection
- Verify symbol exists on Yahoo Finance
- Try different timeframes (some symbols have limited history)

### Import Errors
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check Python version (3.8+)

### Database Errors
- Check file permissions in `data/` directory
- Delete `trading.db` to reset (will lose data)

## Development

### Adding New Strategies

1. Create strategy class in `strategies/builder.py`
2. Implement backtest logic in `analysis/backtest_engine.py`
3. Add to main.py CLI options

### Adding New Indicators

Add to `strategies/indicators.py`:
```python
@staticmethod
def my_indicator(data: pd.Series, period: int) -> pd.Series:
    # Implementation
    return result
```

### Database Migrations

To add new tables, modify `core/database.py` `_init_tables()` method.

## License

MIT License

## Disclaimer

This software is for educational and paper trading purposes only. Do not use for real trading without thorough testing and understanding of the risks involved. Past performance does not guarantee future results.

## NEW: Advanced Enhancement Features (v2.0)

### Feature 3: Machine Learning Price Prediction
**File:** `aether_ml_predictor.py`

LSTM-based neural network for predicting 5-15 minute price movements:
- Predicts next price direction with confidence scores (0-1)
- Trains on historical data automatically
- Integrates with Aether_Commander for trade validation
- Falls back to neutral on insufficient data

```python
from aether_ml_predictor import get_predictor
predictor = get_predictor()
prediction = predictor.predict('BTC')
# Returns: direction, confidence, predicted_change
```

### Feature 4: News & Social Sentiment Scraper
**File:** `sentiment_scraper.py`

Multi-source sentiment analysis:
- Scrapes Twitter/X, Reddit r/CryptoCurrency
- Monitors CoinDesk and Cointelegraph headlines
- Sentiment scoring: Positive/Negative/Neutral
- **Auto-pauses trading** on major negative news
- Urgent keyword detection (hack, regulation, SEC, etc.)

```python
from sentiment_scraper import get_sentiment_scraper
scraper = get_sentiment_scraper()
result = scraper.run_full_scrape()
can_trade, reason = scraper.should_trade()
```

### Feature 5: Advanced Risk Management
**File:** `risk_manager.py`

Comprehensive risk management system:
- **Portfolio Heat Monitoring**: Tracks total exposure %
- **Kelly Criterion**: Optimal position sizing with Half-Kelly safety
- **Dynamic Stop-Loss**: ATR-based adaptive stop losses
- **Circuit Breaker**: Auto-halt on >10% drawdown
- **Daily Loss Limit**: Max $500/day protection

```python
from risk_manager import get_risk_manager
rm = get_risk_manager()
allowed, reason = rm.check_trade_permission('BTC', 'BUY', 1000)
stop = rm.calculate_dynamic_stop_loss(price, price_history)
```

### Feature 6: Real-Time Alerts System
**File:** `alert_manager.py`

Multi-channel alert notifications:
- **Telegram**: Instant push notifications
- **Discord**: Webhook integration
- **Email**: SMTP support

**Alert Triggers:**
- Profit > $50 🎉
- Loss > $30 📉
- Bot killed due to low performance
- System errors
- Extreme Fear/Greed Index values
- Daily summary reports

**Configuration:**
```python
from alert_manager import get_alert_manager
manager = get_alert_manager()
manager.configure_telegram('BOT_TOKEN', 'CHAT_ID')
```

### Feature 7: Dynamic Strategy Switching
**File:** `strategy_selector.py`

Auto-switches strategies based on market regime:
| Regime | Condition | Strategy |
|--------|-----------|----------|
| Trending | ADX > 25 | Kotegawa |
| Ranging | ADX < 25 | Scalper |
| Volatile | ATR Spike | Wynn |

- Detects market conditions in real-time
- Minimum 5-minute interval between switches
- Parameter optimization per regime

```python
from strategy_selector import get_strategy_selector
selector = get_strategy_selector()
regime = selector.detect_regime('BTC')
strategy = selector.select_strategy('BTC')
```

### Feature 9: MCP (Model Context Protocol) Integration
**File:** `mcp_integration.py`

External data source aggregation:
- **Glassnode**: On-chain metrics (SOPR, NVT, exchange flows)
- **Binance**: Funding rates, open interest
- **WhaleAlert**: Large wallet movements ($500k+)

**Trading Signals Generated:**
- High funding rates → Caution on longs
- Negative funding → Potential long opportunity
- Whale exchange withdrawals → Accumulation
- Large dumps → Distribution warning

```python
from mcp_integration import get_mcp_integration
mcp = get_mcp_integration()
mcp.fetch_all()
signals = mcp.get_trading_signals()
```

### Feature 10: Performance Dashboard
**File:** `dashboard_server.py`

Real-time web dashboard on port 5000:
- **Live P&L Chart**: Updates every minute
- **Bot Performance Heatmap**: Color-coded grid
- **Open Positions Table**: Real-time tracking
- **Market Sentiment Gauges**: Fear & Greed + Sentiment
- **Trading Activity Log**: Timestamped trade history

**Access:** http://localhost:5000

**API Endpoints:**
- `/api/stats` - JSON statistics
- `/api/pnl_history` - P&L time series
- `/api/bots` - Bot status
- `/health` - Health check

```python
from dashboard_server import get_dashboard_server
dashboard = get_dashboard_server()
dashboard.start()  # Starts on port 5000
```

---

## Enhanced Aether_Commander

The main trading controller (`Aether_Commander.py`) now integrates all enhancement features:

### New Capabilities
1. **ML Validation**: Checks predictions before executing BUY signals
2. **Sentiment Checks**: Pauses trading on negative sentiment
3. **Risk Validation**: Every trade validated against risk limits
4. **Dynamic Strategies**: Auto-switches based on market regime
5. **Real-Time Alerts**: Notifications on profits/losses/bot kills
6. **Circuit Breaker**: Auto-halt on excessive drawdown
7. **Auto-Refresh**: Sentiment (10min), MCP (15min), Fear/Greed (5min)

### Risk Protection
```
Circuit Breaker Triggers:
- Drawdown > 10%
- Daily loss > $500
- Portfolio heat > 80%
- Extreme negative sentiment
- Major negative news detected
```

---

## Enhancement Installation

### Dependencies
```bash
pip install scikit-learn requests beautifulsoup4 flask
```

### Full Requirements
```bash
pip install -r requirements.txt
```

### Telegram Setup (Optional)
1. Create bot with [@BotFather](https://t.me/botfather)
2. Get bot token
3. Get chat ID from [@userinfobot](https://t.me/userinfobot)
4. Configure:
```python
from alert_manager import get_alert_manager
manager = get_alert_manager()
manager.configure_telegram('YOUR_BOT_TOKEN', 'YOUR_CHAT_ID')
```

---

## Credits

- Data provided by Yahoo Finance via yfinance
- Charting by Plotly
- Technical indicators inspired by popular trading platforms
- ML powered by scikit-learn
- Dashboard powered by Flask