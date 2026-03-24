#!/usr/bin/env python3
"""
Strategy Selector - Dynamic Strategy Switching
Detects market regime and auto-switches strategies accordingly
"""

import logging
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from enum import Enum
import numpy as np

# Import risk manager for technical indicators
from risk_manager import get_risk_manager

# Setup logging
logger = logging.getLogger(__name__)

class MarketRegime(Enum):
    """Market regime types."""
    TRENDING = "trending"
    RANGING = "ranging"
    VOLATILE = "volatile"
    UNKNOWN = "unknown"

class StrategyType(Enum):
    """Strategy types available."""
    KOTEGAWA = "kotegawa"      # Trend following
    WYNN = "wynn"              # Momentum
    SCALPER = "scalper"        # Mean reversion

# Strategy to regime mapping
STRATEGY_MAPPING = {
    MarketRegime.TRENDING: StrategyType.KOTEGAWA,
    MarketRegime.RANGING: StrategyType.SCALPER,
    MarketRegime.VOLATILE: StrategyType.WYNN,
    MarketRegime.UNKNOWN: StrategyType.WYNN
}

# Strategy descriptions
STRATEGY_INFO = {
    StrategyType.KOTEGAWA: {
        "name": "Kotegawa",
        "description": "Trend following strategy using moving average deviations",
        "best_for": "Strong trending markets",
        "indicators": ["MA Crossover", "Price Deviation"],
        "risk_profile": "Medium"
    },
    StrategyType.WYNN: {
        "name": "Wynn",
        "description": "Momentum-based strategy for volatile conditions",
        "best_for": "High volatility, momentum breakouts",
        "indicators": ["Momentum", "Volume Spike"],
        "risk_profile": "High"
    },
    StrategyType.SCALPER: {
        "name": "Scalper",
        "description": "Mean reversion scalping for ranging markets",
        "best_for": "Sideways/ranging markets",
        "indicators": ["Bollinger Bands", "RSI"],
        "risk_profile": "Low"
    }
}

class StrategySelector:
    """Dynamic strategy selector based on market regime."""
    
    def __init__(self, config_path: str = 'strategy_config.json'):
        self.config_path = config_path
        self.risk_manager = get_risk_manager()
        self.price_history: Dict[str, List[float]] = {}
        self.current_regime: Dict[str, MarketRegime] = {}
        self.current_strategy: Dict[str, StrategyType] = {}
        self.regime_history: List[Dict] = []
        self.switch_count = 0
        self.last_switch_time: Dict[str, datetime] = {}
        
        # Minimum time between switches (5 minutes)
        self.min_switch_interval = 300  # seconds
        
        # ADX thresholds
        self.adx_trending_threshold = 25.0
        self.adx_strong_trend = 35.0
        
        # ATR spike threshold (1.5x average)
        self.atr_spike_threshold = 1.5
        
        logger.info("[STRATEGY] Strategy Selector initialized")
    
    def update_price_data(self, symbol: str, price: float):
        """Update price history for a symbol."""
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append(price)
        
        # Keep last 100 prices
        if len(self.price_history[symbol]) > 100:
            self.price_history[symbol] = self.price_history[symbol][-100:]
    
    def detect_regime(self, symbol: str) -> MarketRegime:
        """Detect market regime for a symbol.
        
        Regimes:
        - TRENDING: ADX > 25
        - RANGING: ADX < 25, low volatility
        - VOLATILE: ATR spikes > 1.5x average
        """
        prices = self.price_history.get(symbol, [])
        
        if len(prices) < 30:
            return MarketRegime.UNKNOWN
        
        # Calculate ADX
        adx, plus_di, minus_di = self.risk_manager.calculate_adx(prices)
        
        # Calculate ATR and check for spikes
        current_atr = self.risk_manager.calculate_atr(prices)
        
        atr_spike = False
        if len(prices) >= 45:
            # Calculate average ATR over last few periods
            atr_values = []
            for i in range(5):
                start_idx = len(prices) - 30 - i * 3
                if start_idx >= 14:
                    atr_values.append(self.risk_manager.calculate_atr(prices[:start_idx]))
            
            if atr_values:
                avg_atr = np.mean(atr_values)
                if avg_atr > 0:
                    atr_spike = current_atr > avg_atr * self.atr_spike_threshold
        
        # Determine regime
        if atr_spike:
            regime = MarketRegime.VOLATILE
        elif adx > self.adx_trending_threshold:
            regime = MarketRegime.TRENDING
        else:
            regime = MarketRegime.RANGING
        
        self.current_regime[symbol] = regime
        
        return regime
    
    def select_strategy(self, symbol: str) -> StrategyType:
        """Select best strategy based on current market regime."""
        regime = self.detect_regime(symbol)
        
        # Get recommended strategy for regime
        recommended = STRATEGY_MAPPING[regime]
        
        # Check if we should switch
        current_time = datetime.now()
        last_switch = self.last_switch_time.get(symbol)
        
        if last_switch:
            time_since_switch = (current_time - last_switch).total_seconds()
            if time_since_switch < self.min_switch_interval:
                # Don't switch too frequently, keep current
                return self.current_strategy.get(symbol, recommended)
        
        # Update current strategy
        old_strategy = self.current_strategy.get(symbol)
        self.current_strategy[symbol] = recommended
        
        # Log switch if changed
        if old_strategy and old_strategy != recommended:
            self.switch_count += 1
            self.last_switch_time[symbol] = current_time
            
            logger.info(
                f"[STRATEGY] {symbol}: Switched from {old_strategy.value} to {recommended.value} "
                f"(Regime: {regime.value})"
            )
            
            # Record in history
            self.regime_history.append({
                'timestamp': current_time.isoformat(),
                'symbol': symbol,
                'old_strategy': old_strategy.value,
                'new_strategy': recommended.value,
                'regime': regime.value
            })
        elif not old_strategy:
            self.last_switch_time[symbol] = current_time
            logger.info(f"[STRATEGY] {symbol}: Initialized with {recommended.value} strategy")
        
        return recommended
    
    def get_strategy_params(self, strategy: StrategyType, symbol: str = None) -> Dict:
        """Get optimized parameters for a strategy."""
        base_params = {
            StrategyType.KOTEGAWA: {
                'ma_period': 10,
                'deviation': 0.0005,
                'profit_target': 0.001
            },
            StrategyType.WYNN: {
                'momentum_window': 5,
                'momentum_threshold': 0.0003,
                'profit_target': 0.001
            },
            StrategyType.SCALPER: {
                'profit_target': 0.0008,
                'stop_loss': 0.0004,
                'reversion_threshold': 0.001
            }
        }
        
        params = base_params[strategy].copy()
        
        # Adjust params based on symbol volatility if available
        prices = self.price_history.get(symbol, [])
        if len(prices) >= 30:
            # Calculate volatility
            returns = np.diff(prices) / prices[:-1]
            volatility = np.std(returns) * np.sqrt(365 * 24)  # Annualized hourly vol
            
            # Adjust for high volatility
            if volatility > 1.0:  # > 100% annualized
                params['profit_target'] *= 1.5
                if 'stop_loss' in params:
                    params['stop_loss'] *= 1.3
        
        return params
    
    def get_regime_report(self, symbol: str = None) -> Dict:
        """Get current regime and strategy report."""
        if symbol:
            regime = self.current_regime.get(symbol, MarketRegime.UNKNOWN)
            strategy = self.current_strategy.get(symbol)
            
            prices = self.price_history.get(symbol, [])
            
            report = {
                'symbol': symbol,
                'regime': regime.value,
                'strategy': strategy.value if strategy else None,
                'strategy_info': STRATEGY_INFO.get(strategy, {}),
                'price_data_points': len(prices)
            }
            
            if len(prices) >= 30:
                adx, plus_di, minus_di = self.risk_manager.calculate_adx(prices)
                atr = self.risk_manager.calculate_atr(prices)
                
                report['technical_indicators'] = {
                    'adx': round(adx, 2),
                    'plus_di': round(plus_di, 2),
                    'minus_di': round(minus_di, 2),
                    'atr': round(atr, 4)
                }
            
            return report
        else:
            # Return report for all symbols
            return {
                'total_switches': self.switch_count,
                'symbols': list(self.current_strategy.keys()),
                'regimes': {s: r.value for s, r in self.current_regime.items()},
                'strategies': {s: st.value for s, st in self.current_strategy.items()}
            }
    
    def should_trade_symbol(self, symbol: str) -> Tuple[bool, str]:
        """Check if trading conditions are favorable for symbol."""
        regime = self.current_regime.get(symbol, MarketRegime.UNKNOWN)
        
        if regime == MarketRegime.UNKNOWN:
            return False, "Insufficient price data for regime detection"
        
        if regime == MarketRegime.VOLATILE:
            # Can trade but with caution
            return True, f"High volatility detected - using {self.current_strategy[symbol].value}"
        
        if regime == MarketRegime.RANGING:
            prices = self.price_history.get(symbol, [])
            if len(prices) >= 50:
                # Check range width
                recent_prices = prices[-50:]
                price_range = (max(recent_prices) - min(recent_prices)) / np.mean(recent_prices)
                
                if price_range < 0.005:  # Less than 0.5% range
                    return False, f"Too narrow range ({price_range:.4f}) - avoiding chop"
        
        return True, f"Regime: {regime.value}, Strategy: {self.current_strategy.get(symbol, 'unknown').value}"
    
    def get_optimal_strategies(self) -> Dict[str, str]:
        """Get current optimal strategies for all tracked symbols."""
        return {symbol: strategy.value for symbol, strategy in self.current_strategy.items()}
    
    def export_config(self, filepath: str = 'strategy_selection.json'):
        """Export strategy selection configuration."""
        try:
            config = {
                'current_selections': self.get_optimal_strategies(),
                'regimes': {s: r.value for s, r in self.current_regime.items()},
                'switch_history': self.regime_history[-50:],  # Last 50 switches
                'total_switches': self.switch_count,
                'exported_at': datetime.now().isoformat()
            }
            
            with open(filepath, 'w') as f:
                json.dump(config, f, indent=2)
            
            logger.info(f"[STRATEGY] Config exported to {filepath}")
        except Exception as e:
            logger.error(f"[STRATEGY] Failed to export config: {e}")


# Singleton instance
_strategy_selector = None

def get_strategy_selector() -> StrategySelector:
    """Get or create strategy selector instance."""
    global _strategy_selector
    if _strategy_selector is None:
        _strategy_selector = StrategySelector()
    return _strategy_selector


if __name__ == '__main__':
    # Test strategy selector
    selector = StrategySelector()
    
    # Generate sample price data
    import random
    
    # Simulate trending data
    print("=== Strategy Selector Test ===\n")
    
    for symbol in ['BTC', 'ETH']:
        print(f"Testing {symbol}:")
        
        # Generate trending data
        base_price = 50000 if symbol == 'BTC' else 3000
        for i in range(100):
            trend = i * 10
            noise = random.gauss(0, 50)
            price = base_price + trend + noise
            selector.update_price_data(symbol, price)
        
        strategy = selector.select_strategy(symbol)
        report = selector.get_regime_report(symbol)
        
        print(f"  Regime: {report['regime']}")
        print(f"  Strategy: {report['strategy']}")
        print(f"  ADX: {report.get('technical_indicators', {}).get('adx', 'N/A')}")
        print()
    
    print(f"\nTotal switches: {selector.switch_count}")
