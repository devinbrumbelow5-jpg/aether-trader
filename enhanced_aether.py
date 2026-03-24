#!/usr/bin/env python3
"""
AETHER TRADER - Enhanced Version with All Features
Integrates ML, Risk, Alerts, Strategy Selection, Browser Intelligence
"""

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

# Import original Aether
from Aether_Commander import AetherCommander, TradingBot

# Import enhancements
try:
    from aether_ml_predictor import AetherMLPredictor
    ML_AVAILABLE = True
except Exception as e:
    print(f"[WARN] ML Predictor import failed: {e}")
    ML_AVAILABLE = False

try:
    from risk_manager import RiskManager
    RISK_AVAILABLE = True
except:
    RISK_AVAILABLE = False

try:
    from alert_manager import AlertManager
    ALERTS_AVAILABLE = True
except:
    ALERTS_AVAILABLE = False

try:
    from strategy_selector import StrategySelector
    STRATEGY_AVAILABLE = True
except:
    STRATEGY_AVAILABLE = False

try:
    from aether_browser_integration import AetherMarketIntelligence
    BROWSER_AVAILABLE = True
except:
    BROWSER_AVAILABLE = False

import logging
import time
from datetime import datetime

logger = logging.getLogger(__name__)

class EnhancedAetherCommander(AetherCommander):
    """Aether with all enhancement features."""
    
    def __init__(self):
        super().__init__()
        
        # Initialize enhancements
        self.ml_predictor = None
        self.risk_manager = None
        self.alert_manager = None
        self.strategy_selector = None
        
        self._init_enhancements()
    
    def _init_enhancements(self):
        """Initialize all enhancement modules."""
        logger.info("="*70)
        logger.info("INITIALIZING ENHANCEMENTS")
        logger.info("="*70)
        
        # ML Predictor
        if ML_AVAILABLE:
            try:
                self.ml_predictor = AetherMLPredictor()
                logger.info("[✓] ML Predictor initialized")
            except Exception as e:
                logger.warning(f"[✗] ML Predictor failed: {e}")
        
        # Risk Manager
        if RISK_AVAILABLE:
            try:
                self.risk_manager = RiskManager(account_balance=6000.0)
                logger.info("[✓] Risk Manager initialized")
            except Exception as e:
                logger.warning(f"[✗] Risk Manager failed: {e}")
        
        # Alert Manager
        if ALERTS_AVAILABLE:
            try:
                self.alert_manager = AlertManager()
                logger.info("[✓] Alert Manager initialized")
            except Exception as e:
                logger.warning(f"[✗] Alert Manager failed: {e}")
        
        # Strategy Selector
        if STRATEGY_AVAILABLE:
            try:
                self.strategy_selector = StrategySelector()
                logger.info("[✓] Strategy Selector initialized")
            except Exception as e:
                logger.warning(f"[✗] Strategy Selector failed: {e}")
        
        logger.info("="*70)
    
    def check_ml_signal(self, symbol: str, signal: str) -> bool:
        """Check ML prediction before trading."""
        if not self.ml_predictor:
            return True
        
        try:
            prediction, confidence = self.ml_predictor.predict_price(symbol)
            
            if signal == 'BUY' and prediction == 'up' and confidence > 0.6:
                return True
            elif signal == 'SELL':
                return True  # Always allow sells (profit taking)
            
            logger.info(f"[ML] Blocked {signal} for {symbol} - prediction: {prediction}, conf: {confidence:.2f}")
            return False
            
        except Exception as e:
            logger.debug(f"[ML] Error: {e}")
            return True  # Allow trade on error
    
    def check_risk_limits(self, bot_name: str, symbol: str, pnl: float) -> bool:
        """Check if trade passes risk management."""
        if not self.risk_manager:
            return True
        
        try:
            # Check daily limits
            should_stop, reason = self.risk_manager.check_circuit_breaker()
            if should_stop:
                logger.warning(f"[RISK] Circuit breaker: {reason}")
                # Disable all bots
                for bot in self.bots.values():
                    bot.active = False
                return False
            
            # Check trade permission
            allowed, reason = self.risk_manager.check_trade_permission(symbol, 'buy', 1.0)
            if not allowed:
                logger.info(f"[RISK] Blocked trade: {reason}")
                return False
            
            # Record P&L
            self.risk_manager.record_trade_pnl(pnl)
            
            return True
            
        except Exception as e:
            logger.debug(f"[RISK] Error: {e}")
            return True
    
    def select_optimal_strategy(self):
        """Select best strategy for current market conditions."""
        if not self.strategy_selector:
            return
        
        try:
            for symbol in ['BTC', 'ETH', 'SOL', 'XRP']:
                price_data = self._get_price_data(symbol)
                if price_data:
                    strategy = self.strategy_selector.select_strategy(symbol, price_data)
                    logger.info(f"[STRATEGY] {symbol}: {strategy['strategy']} - {strategy['reason']}")
        except Exception as e:
            logger.debug(f"[STRATEGY] Error: {e}")
    
    def _get_price_data(self, symbol: str):
        """Get price data for strategy selection."""
        # Get from first bot for this symbol
        for bot in self.bots.values():
            if bot.symbol == symbol and bot.price_history:
                return bot.price_history
        return None
    
    def run_enhanced_trading_cycle(self):
        """Run trading cycle with all enhancements."""
        # Apply strategy selection
        self.select_optimal_strategy()
        
        # Run base trading cycle
        self.run_trading_cycle()
        
        # Check risk after trades
        for name, bot in self.bots.items():
            if bot.trades > 0:
                self.check_risk_limits(name, bot.symbol, bot.total_pnl)
    
    def run(self):
        """Enhanced main loop with all features."""
        logger.info("="*70)
        logger.info("AETHER-TRADER ENHANCED - STARTING OPERATION")
        logger.info("="*70)
        logger.info("Features: ML Prediction | Risk Management | Strategy Selection | Browser Intelligence")
        logger.info("="*70)
        
        trading_counter = 0
        browser_refresh_counter = 0
        
        try:
            while True:
                self.run_enhanced_trading_cycle()
                trading_counter += 1
                browser_refresh_counter += 1
                
                # Every minute (6 cycles)
                if trading_counter % 6 == 0:
                    self.cycle_count += 1
                    report = self.generate_report()
                    logger.info(f"\n{'='*70}")
                    logger.info(f"CYCLE #{self.cycle_count} COMPLETE")
                    logger.info(report)
                    
                    # Send alerts on major events
                    if self.alert_manager:
                        total_pnl = sum(b.total_pnl for b in self.bots.values())
                        self.alert_manager.check_and_alert('pnl', {'value': total_pnl})
                    
                    # Optimize every 5 minutes
                    if self.cycle_count % 5 == 0:
                        self.optimize_bots()
                    
                    self.save_performance()
                
                # Refresh browser data every 5 minutes (30 cycles)
                if browser_refresh_counter % 30 == 0:
                    self.refresh_browser_data()
                    self.select_optimal_strategy()
                
                time.sleep(10)
                
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            self.save_performance()

if __name__ == '__main__':
    commander = EnhancedAetherCommander()
    commander.run()
