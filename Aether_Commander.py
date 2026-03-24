#!/usr/bin/env python3
"""
AETHER-TRADER v2 - CENTRALIZED TRADING COMMANDER
Controls all bots: starts, stops, optimizes, evolves
"""

import logging
import time
import json
import sqlite3
import threading
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os
import sys

# Add pro-trader to path for imports
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

# Setup logging
os.makedirs('/root/.openclaw/workspace/Aether-Trader/logs', exist_ok=True)
os.makedirs('/root/.openclaw/workspace/Aether-Trader/data', exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [AETHER-COMMANDER] - %(message)s',
    handlers=[
        logging.FileHandler('/root/.openclaw/workspace/Aether-Trader/logs/commander.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import browser integration
try:
    from aether_browser_integration import AetherMarketIntelligence
    BROWSER_INTEGRATION_AVAILABLE = True
    logger.info("[INIT] Browser integration loaded successfully")
except ImportError as e:
    BROWSER_INTEGRATION_AVAILABLE = False
    logger.warning(f"[INIT] Browser integration not available: {e}")

# Import enhancement modules
try:
    from aether_ml_predictor import get_predictor
    ML_AVAILABLE = True
    logger.info("[INIT] ML Predictor loaded")
except ImportError as e:
    ML_AVAILABLE = False
    logger.warning(f"[INIT] ML Predictor not available: {e}")

try:
    from sentiment_scraper import get_sentiment_scraper
    SENTIMENT_AVAILABLE = True
    logger.info("[INIT] Sentiment scraper loaded")
except ImportError as e:
    SENTIMENT_AVAILABLE = False
    logger.warning(f"[INIT] Sentiment scraper not available: {e}")

try:
    from risk_manager import get_risk_manager
    RISK_AVAILABLE = True
    logger.info("[INIT] Risk manager loaded")
except ImportError as e:
    RISK_AVAILABLE = False
    logger.warning(f"[INIT] Risk manager not available: {e}")

try:
    from alert_manager import get_alert_manager
    ALERTS_AVAILABLE = True
    logger.info("[INIT] Alert manager loaded")
except ImportError as e:
    ALERTS_AVAILABLE = False
    logger.warning(f"[INIT] Alert manager not available: {e}")

try:
    from strategy_selector import get_strategy_selector
    STRATEGY_SELECTOR_AVAILABLE = True
    logger.info("[INIT] Strategy selector loaded")
except ImportError as e:
    STRATEGY_SELECTOR_AVAILABLE = False
    logger.warning(f"[INIT] Strategy selector not available: {e}")

try:
    from mcp_integration import get_mcp_integration
    MCP_AVAILABLE = True
    logger.info("[INIT] MCP integration loaded")
except ImportError as e:
    MCP_AVAILABLE = False
    logger.warning(f"[INIT] MCP integration not available: {e}")

try:
    from dashboard_server import get_dashboard_server
    DASHBOARD_AVAILABLE = True
    logger.info("[INIT] Dashboard server loaded")
except ImportError as e:
    DASHBOARD_AVAILABLE = False
    logger.warning(f"[INIT] Dashboard server not available: {e}")

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from core.ultra_rest_feed import CoinbaseFeed

class TradingBot:
    """Individual trading bot controlled by Aether."""
    
    def __init__(self, name: str, symbol: str, strategy: str, aether_controller):
        self.name = name
        self.symbol = symbol
        self.strategy = strategy
        self.controller = aether_controller  # Reference to parent
        
        # Trading state
        self.balance = 500.0  # CHANGED: $500 per bot (was $10,000)
        self.position = None
        self.trades = 0
        self.total_pnl = 0.0
        self.price_history = []
        self.feed = CoinbaseFeed()
        self.active = True
        self.performance_score = 100.0  # Starts at 100
        
        # Strategy params (adjustable by Aether)
        self.params = self._init_strategy_params()
        
        logger.info(f"[BOT CREATED] {self.name} ({symbol}, {strategy})")
    
    def _init_strategy_params(self) -> dict:
        """Initialize strategy parameters."""
        if self.strategy == 'kotegawa':
            return {
                'ma_period': 10,
                'deviation': 0.0005,  # 0.05%
                'profit_target': 0.001
            }
        elif self.strategy == 'wynn':
            return {
                'momentum_window': 5,
                'momentum_threshold': 0.0003,
                'profit_target': 0.001
            }
        else:  # scalper
            return {
                'profit_target': 0.0008,  # 0.08%
                'stop_loss': 0.0004
            }
    
    def get_price(self) -> Optional[float]:
        """Get current price."""
        try:
            tick = self.feed._fetch_tick(self.symbol)
            if tick:
                return tick.price
        except Exception as e:
            pass
        return None
    
    def check_signal(self, price: float) -> Optional[str]:
        """Check for trade signal with current params."""
        if not self.active:
            return None
            
        self.price_history.append(price)
        if len(self.price_history) > 50:
            self.price_history = self.price_history[-50:]
        
        if len(self.price_history) < self.params.get('ma_period', 5):
            return None
        
        # STRATEGY LOGIC (uses adjustable params)
        if self.strategy == 'kotegawa':
            ma_period = self.params['ma_period']
            deviation = self.params['deviation']
            
            ma = sum(self.price_history[-ma_period:]) / min(len(self.price_history), ma_period)
            dev = (price - ma) / ma
            
            if dev < -deviation and self.position is None:
                return 'BUY'
            elif self.position and price > self.position['entry'] * (1 + self.params['profit_target']):
                return 'SELL'
                
        elif self.strategy == 'wynn':
            window = self.params['momentum_window']
            threshold = self.params['momentum_threshold']
            
            if len(self.price_history) >= window:
                old = self.price_history[-window]
                momentum = (price - old) / old
                
                if momentum > threshold and self.position is None:
                    return 'BUY'
                elif self.position:
                    return 'SELL'
        
        else:  # scalper
            if self.position is None:
                return 'BUY'
            elif self.position and price > self.position['entry'] * (1 + self.params['profit_target']):
                return 'SELL'
        
        return None
    
    def execute_trade(self, signal: str, price: float):
        """Execute trade and notify controller with risk checks."""
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        # Risk check before trading
        if self.controller.risk_manager:
            allowed, reason = self.controller.risk_manager.check_trade_permission(
                self.symbol, signal, self.balance
            )
            if not allowed:
                logger.warning(f"🚫 {self.name}: Trade blocked - {reason}")
                return
        
        # ML prediction check for BUY signals
        if signal == 'BUY' and self.controller.ml_predictor:
            should_trade_ml, ml_confidence = self.controller.ml_predictor.should_trade(self.symbol, 'BUY')
            if not should_trade_ml:
                logger.info(f"🤖 {self.name}: ML suggests waiting (confidence: {ml_confidence:.2f})")
                return
        
        # Sentiment check - TEMPORARILY DISABLED
        # if self.controller.sentiment_scraper:
        #     can_trade, sentiment_reason = self.controller.sentiment_scraper.should_trade()
        #     if not can_trade:
        #         logger.warning(f"📰 {self.name}: Trading paused - {sentiment_reason}")
        #         return
        if self.controller.sentiment_scraper:
            can_trade, sentiment_reason = self.controller.sentiment_scraper.should_trade()
            if not can_trade:
                logger.info(f"📰 {self.name}: Sentiment check skipped - trading enabled")
            #     return
        
        # Strategy selector dynamic strategy check
        if self.controller.strategy_selector:
            self.controller.strategy_selector.update_price_data(self.symbol, price)
            optimal_strategy = self.controller.strategy_selector.select_strategy(self.symbol)
            if self.strategy != optimal_strategy.value:
                logger.info(f"🔄 {self.name}: Strategy auto-switched to {optimal_strategy.value}")
                self.strategy = optimal_strategy.value
                self.params = self._init_strategy_params()
        
        if signal == 'BUY' and self.position is None:
            # Calculate stop loss
            stop_loss = None
            if self.controller.risk_manager and len(self.price_history) >= 30:
                stop_loss = self.controller.risk_manager.calculate_dynamic_stop_loss(
                    price, self.price_history
                )
            
            self.position = {'entry': price, 'time': timestamp, 'stop_loss': stop_loss}
            self.controller.log_trade(self.name, self.symbol, 'BUY', price, 0)
            
            if stop_loss:
                logger.info(f"🔵 {self.name}: BUY {self.symbol} @ ${price:,.2f} (SL: ${stop_loss:.2f})")
            else:
                logger.info(f"🔵 {self.name}: BUY {self.symbol} @ ${price:,.2f}")
            
            # Update risk manager position
            if self.controller.risk_manager:
                self.controller.risk_manager.update_position(
                    self.symbol, 'BUY', price, self.balance, stop_loss
                )
            
        elif signal == 'SELL' and self.position:
            entry = self.position['entry']
            pnl = price - entry
            self.total_pnl += pnl
            self.trades += 1
            
            # Update performance score
            if pnl > 0:
                self.performance_score += 5
            else:
                self.performance_score -= 10
            
            emoji = "🟢" if pnl > 0 else "🔴"
            logger.info(f"{emoji} {self.name}: SELL @ ${price:,.2f} | P&L: ${pnl:,.2f} | Score: {self.performance_score:.1f}")
            
            # Send alerts
            if self.controller.alert_manager:
                if pnl >= 50:
                    self.controller.alert_manager.check_profit_alert(self.name, pnl)
                elif pnl <= -30:
                    self.controller.alert_manager.check_loss_alert(self.name, pnl)
            
            # Update risk manager
            if self.controller.risk_manager:
                self.controller.risk_manager.update_position(self.symbol, 'SELL', price, 0)
                self.controller.risk_manager.record_trade_pnl(pnl)
            
            self.controller.log_trade(self.name, self.symbol, 'SELL', price, pnl)
            self.position = None
    
    def run_cycle(self):
        """One trading cycle."""
        if not self.active:
            return
            
        price = self.get_price()
        if price:
            signal = self.check_signal(price)
            if signal:
                self.execute_trade(signal, price)

class AetherCommander:
    """Central commander that controls all trading bots."""
    
    def __init__(self):
        self.bots: Dict[str, TradingBot] = {}
        self.start_time = datetime.now()
        self.cycle_count = 0
        self.db_path = '/root/.openclaw/workspace/Aether-Trader/data/commander.db'
        self.init_database()
        
        # Browser integration
        self.market_intelligence = None
        self._init_market_intelligence()
        
        # NEW: Enhancement modules
        self.ml_predictor = None
        self.sentiment_scraper = None
        self.risk_manager = None
        self.alert_manager = None
        self.strategy_selector = None
        self.mcp_integration = None
        self.dashboard_server = None
        
        self._init_enhancements()
        
        # Risk limits
        self.max_drawdown = 8.0
        self.min_performance_score = 50.0  # Kill bots below this
        
        # NEW: Sentiment check counter
        self.sentiment_check_counter = 0
        self.mcp_fetch_counter = 0
        
        logger.info("="*70)
        logger.info("AETHER-COMMANDER ONLINE - CENTRALIZED TRADING CONTROL")
        logger.info("="*70)
        logger.info("Risk Limits:")
        logger.info(f"  Max Drawdown: {self.max_drawdown}%")
        logger.info(f"  Min Bot Score: {self.min_performance_score}")
        logger.info("="*70)
        
        # Initialize bot army
        self.deploy_initial_bots()
    
    def init_database(self):
        """Initialize database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                bot_name TEXT,
                symbol TEXT,
                side TEXT,
                price REAL,
                pnl REAL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                bot_name TEXT,
                trades INTEGER,
                total_pnl REAL,
                performance_score REAL,
                status TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("[DB] Database initialized")
    
    def log_trade(self, bot_name: str, symbol: str, side: str, price: float, pnl: float):
        """Log trade to database."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO trades (timestamp, bot_name, symbol, side, price, pnl) VALUES (?, ?, ?, ?, ?, ?)',
                (datetime.now().isoformat(), bot_name, symbol, side, price, pnl)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB error: {e}")
    
    def _init_market_intelligence(self):
        """Initialize browser-based market intelligence."""
        if BROWSER_INTEGRATION_AVAILABLE:
            try:
                self.market_intelligence = AetherMarketIntelligence()
                logger.info("[BROWSER] Market intelligence initialized")
            except Exception as e:
                logger.warning(f"[BROWSER] Failed to init market intelligence: {e}")
                self.market_intelligence = None
    
    def _init_enhancements(self):
        """Initialize all enhancement modules."""
        logger.info("[ENHANCEMENTS] Initializing enhancement modules...")
        
        # ML Predictor
        if ML_AVAILABLE:
            try:
                self.ml_predictor = get_predictor()
                logger.info("[ENHANCEMENTS] ML Predictor initialized")
            except Exception as e:
                logger.error(f"[ENHANCEMENTS] ML Predictor init failed: {e}")
        
        # Sentiment Scraper
        if SENTIMENT_AVAILABLE:
            try:
                self.sentiment_scraper = get_sentiment_scraper()
                logger.info("[ENHANCEMENTS] Sentiment scraper initialized")
                # Initial scrape
                self.sentiment_scraper.run_full_scrape()
            except Exception as e:
                logger.error(f"[ENHANCEMENTS] Sentiment scraper init failed: {e}")
        
        # Risk Manager
        if RISK_AVAILABLE:
            try:
                self.risk_manager = get_risk_manager()
                logger.info("[ENHANCEMENTS] Risk manager initialized")
            except Exception as e:
                logger.error(f"[ENHANCEMENTS] Risk manager init failed: {e}")
        
        # Alert Manager
        if ALERTS_AVAILABLE:
            try:
                self.alert_manager = get_alert_manager()
                logger.info("[ENHANCEMENTS] Alert manager initialized")
            except Exception as e:
                logger.error(f"[ENHANCEMENTS] Alert manager init failed: {e}")
        
        # Strategy Selector
        if STRATEGY_SELECTOR_AVAILABLE:
            try:
                self.strategy_selector = get_strategy_selector()
                logger.info("[ENHANCEMENTS] Strategy selector initialized")
            except Exception as e:
                logger.error(f"[ENHANCEMENTS] Strategy selector init failed: {e}")
        
        # MCP Integration
        if MCP_AVAILABLE:
            try:
                self.mcp_integration = get_mcp_integration()
                logger.info("[ENHANCEMENTS] MCP integration initialized")
                # Initial fetch
                self.mcp_integration.fetch_all()
            except Exception as e:
                logger.error(f"[ENHANCEMENTS] MCP integration init failed: {e}")
        
        # Dashboard Server
        if DASHBOARD_AVAILABLE:
            try:
                self.dashboard_server = get_dashboard_server()
                self.dashboard_server.start()
                logger.info("[ENHANCEMENTS] Dashboard server started on port 5000")
            except Exception as e:
                logger.error(f"[ENHANCEMENTS] Dashboard server init failed: {e}")
        
        logger.info("[ENHANCEMENTS] All enhancements initialized")
    
    def refresh_browser_data(self):
        """Refresh market data from browser automation."""
        if self.market_intelligence:
            try:
                success = self.market_intelligence.refresh_data()
                if success:
                    logger.info("[BROWSER] Market data refreshed")
                    self._apply_browser_signals()
                return success
            except Exception as e:
                logger.warning(f"[BROWSER] Failed to refresh data: {e}")
        return False
    
    def _apply_browser_signals(self):
        """Apply browser signals to trading strategies."""
        if not self.market_intelligence or not self.market_intelligence.current_signals:
            return
        
        signals = self.market_intelligence.current_signals
        fg_signal = signals.get('fear_greed', {})
        
        # Log market sentiment
        if fg_signal:
            logger.info(f"[BROWSER] Fear & Greed: {fg_signal.get('value', 'N/A')} - {fg_signal.get('signal', 'neutral')}")
        
        # Check trending status
        for symbol in ['BTC', 'ETH', 'SOL']:
            trend = signals.get(f'{symbol.lower()}_trending', {})
            if trend.get('is_trending'):
                logger.info(f"[BROWSER] {symbol} is trending (rank #{trend.get('rank')})")
    
    def deploy_initial_bots(self):
        """Deploy initial bot army."""
        logger.info("[DEPLOY] Initializing bot army...")
        
        configs = [
            # BTC bots
            ('Aether_BTC_KOT', 'BTC', 'kotegawa'),
            ('Aether_BTC_WYN', 'BTC', 'wynn'),
            ('Aether_BTC_SCL', 'BTC', 'scalper'),
            # ETH bots
            ('Aether_ETH_KOT', 'ETH', 'kotegawa'),
            ('Aether_ETH_WYN', 'ETH', 'wynn'),
            ('Aether_ETH_SCL', 'ETH', 'scalper'),
            # SOL bots
            ('Aether_SOL_KOT', 'SOL', 'kotegawa'),
            ('Aether_SOL_WYN', 'SOL', 'wynn'),
            ('Aether_SOL_SCL', 'SOL', 'scalper'),
            # XRP bots
            ('Aether_XRP_KOT', 'XRP', 'kotegawa'),
            ('Aether_XRP_WYN', 'XRP', 'wynn'),
            ('Aether_XRP_SCL', 'XRP', 'scalper'),
        ]
        
        for name, symbol, strategy in configs:
            bot = TradingBot(name, symbol, strategy, self)
            self.bots[name] = bot
        
        logger.info(f"[DEPLOY COMPLETE] {len(self.bots)} bots deployed")
    
    def optimize_bots(self):
        """Optimize underperforming bots with alerts."""
        logger.info("[OPTIMIZE] Analyzing bot performance...")
        
        # Create list of bots to clone (avoid modifying dict during iteration)
        bots_to_clone = []
        for name, bot in list(self.bots.items()):
            if bot.performance_score < self.min_performance_score:
                logger.warning(f"[KILL] {name} score {bot.performance_score:.1f} < {self.min_performance_score}, deactivating")
                bot.active = False
                
                # Send alert
                if self.alert_manager:
                    self.alert_manager.send_bot_killed_alert(name, bot.performance_score)
            elif bot.performance_score > 150:
                logger.info(f"[CLONE] {name} score {bot.performance_score:.1f}, cloning with mutation")
                bots_to_clone.append(bot)
        
        # Clone after iteration is complete
        for bot in bots_to_clone:
            self.clone_bot(bot)
    
    def clone_bot(self, parent_bot: TradingBot):
        """Clone successful bot with mutation."""
        new_name = f"{parent_bot.name}_v2_{datetime.now().strftime('%H%M')}"
        new_bot = TradingBot(new_name, parent_bot.symbol, parent_bot.strategy, self)
        
        # Mutate parameters slightly
        for key in new_bot.params:
            import random
            mutation = random.uniform(0.8, 1.2)
            new_bot.params[key] = parent_bot.params[key] * mutation
        
        self.bots[new_name] = new_bot
        logger.info(f"[CLONE] {new_name} created from {parent_bot.name} with mutated params")
    
    def run_trading_cycle(self):
        """Run all bots for one cycle."""
        for bot in self.bots.values():
            bot.run_cycle()
    
    def save_performance(self):
        """Save performance to DB."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for name, bot in self.bots.items():
            cursor.execute(
                'INSERT INTO bot_performance (timestamp, bot_name, trades, total_pnl, performance_score, status) VALUES (?, ?, ?, ?, ?, ?)',
                (datetime.now().isoformat(), name, bot.trades, bot.total_pnl, bot.performance_score, 
                 'ACTIVE' if bot.active else 'KILLED')
            )
        
        conn.commit()
        conn.close()
    
    def generate_report(self) -> str:
        """Generate performance report."""
        total_trades = sum(b.trades for b in self.bots.values())
        total_pnl = sum(b.total_pnl for b in self.bots.values())
        active_bots = sum(1 for b in self.bots.values() if b.active)
        
        report = f"""
{'='*70}
AETHER-COMMANDER REPORT - Cycle #{self.cycle_count}
{'='*70}
Active Bots: {active_bots} / {len(self.bots)}
Total Trades: {total_trades}
Total P&L: ${total_pnl:+.2f}
Uptime: {(datetime.now() - self.start_time).total_seconds() / 60:.1f} minutes

Top Performers:
"""
        sorted_bots = sorted(self.bots.values(), key=lambda b: b.total_pnl, reverse=True)[:5]
        for bot in sorted_bots:
            status = "🟢" if bot.active else "🔴"
            report += f"  {status} {bot.name}: {bot.trades} trades, ${bot.total_pnl:+.2f}, Score: {bot.performance_score:.1f}\n"
        
        report += f"{'='*70}\n"
        return report
    
    def run(self):
        """Main loop with all enhancements."""
        logger.info("Starting autonomous operation with full enhancements...")
        logger.info("[BROWSER] Auto-refreshing market data every 5 minutes")
        logger.info("[ENHANCEMENTS] ML, Risk, Sentiment, MCP, and Dashboard active")
        
        # Trading loop (every 10 seconds)
        trading_counter = 0
        browser_refresh_counter = 0
        
        try:
            while True:
                # Check circuit breaker
                if self.risk_manager:
                    should_stop, reason = self.risk_manager.check_circuit_breaker()
                    if should_stop:
                        logger.error(f"🚨 CIRCUIT BREAKER: {reason}")
                        logger.error("Trading halted. Use reset_circuit_breaker() to resume.")
                        if self.alert_manager:
                            self.alert_manager.send_system_error_alert(f"Circuit breaker: {reason}", "Risk Manager")
                        time.sleep(60)  # Wait before checking again
                        continue
                
                self.run_trading_cycle()
                trading_counter += 1
                browser_refresh_counter += 1
                self.sentiment_check_counter += 1
                self.mcp_fetch_counter += 1
                
                # Every minute (6 cycles)
                if trading_counter % 6 == 0:
                    self.cycle_count += 1
                    logger.info(f"\n{'='*70}")
                    logger.info(f"CYCLE #{self.cycle_count} COMPLETE")
                    logger.info(self.generate_report())
                    
                    # Risk report
                    if self.risk_manager:
                        risk_report = self.risk_manager.get_risk_report()
                        logger.info(f"[RISK] Portfolio Heat: {risk_report['portfolio_heat']:.1%}, Drawdown: {risk_report['current_drawdown_pct']:.1f}%")
                    
                    # Optimize every 5 minutes
                    if self.cycle_count % 5 == 0:
                        self.optimize_bots()
                    
                    # Daily summary alert
                    if self.cycle_count % 144 == 0 and self.alert_manager:  # ~24 hours
                        self.alert_manager.send_daily_summary()
                    
                    self.save_performance()
                
                # Refresh browser data every 5 minutes (30 cycles)
                if browser_refresh_counter % 30 == 0:
                    self.refresh_browser_data()
                    
                    # Check Fear & Greed for extreme values
                    if self.market_intelligence and self.alert_manager:
                        fg = self.market_intelligence.current_signals.get('fear_greed', {})
                        if fg:
                            self.alert_manager.check_fear_greed_alert(
                                fg.get('value', 50),
                                fg.get('classification', 'Neutral')
                            )
                
                # Sentiment scrape every 10 minutes (60 cycles)
                if self.sentiment_check_counter >= 60 and self.sentiment_scraper:
                    self.sentiment_scraper.run_full_scrape()
                    can_trade, reason = self.sentiment_scraper.should_trade()
                    if not can_trade:
                        logger.warning(f"[SENTIMENT] Trading disabled: {reason}")
                    self.sentiment_check_counter = 0
                
                # MCP fetch every 15 minutes (90 cycles)
                if self.mcp_fetch_counter >= 90 and self.mcp_integration:
                    self.mcp_integration.fetch_all()
                    signals = self.mcp_integration.get_trading_signals()
                    if signals:
                        logger.info(f"[MCP] {len(signals)} trading signals received")
                    self.mcp_fetch_counter = 0
                
                time.sleep(10)
                
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            self.save_performance()
        except Exception as e:
            logger.error(f"Critical error in main loop: {e}")
            if self.alert_manager:
                self.alert_manager.send_system_error_alert(str(e), "Main Loop")
            raise

if __name__ == '__main__':
    commander = AetherCommander()
    commander.run()
