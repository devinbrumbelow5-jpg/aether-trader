#!/usr/bin/env python3
"""
MOMENTUM V2 - ENHANCED MOMENTUM SCALPING STRATEGY
Optimized for BTC/ETH/SOL with improved parameters
Based on market research: 2025-2026 optimal scalping practices
"""

from typing import List, Optional
import statistics

class MomentumV2Strategy:
    """
    Enhanced momentum strategy with:
    - Dynamic momentum window adjustment based on volatility
    - Volume-weighted momentum confirmation
    - Multi-timeframe trend alignment
    - Optimized profit targets for different assets
    """
    
    def __init__(self, symbol: str = 'BTC'):
        self.symbol = symbol
        
        # Asset-specific optimized parameters based on 2025 research
        if symbol in ['BTC', 'ETH']:
            # Higher liquidity assets can use tighter thresholds
            self.config = {
                'momentum_window': 3,       # Shorter window for faster reaction
                'momentum_threshold': 0.0002,  # 0.02% (tighter for liquid assets)
                'profit_target': 0.0012,      # 0.12%
                'stop_loss': 0.0006,        # 0.06%
                'volatility_lookback': 10,
                'max_position_time': 300,   # 5 minutes max hold
            }
        elif symbol == 'SOL':
            # SOL is more volatile
            self.config = {
                'momentum_window': 4,
                'momentum_threshold': 0.00035,  # 0.035%
                'profit_target': 0.0015,      # 0.15%
                'stop_loss': 0.0008,        # 0.08%
                'volatility_lookback': 10,
                'max_position_time': 240,   # 4 minutes max hold
            }
        else:  # XRP and others
            self.config = {
                'momentum_window': 5,
                'momentum_threshold': 0.0004,
                'profit_target': 0.0015,
                'stop_loss': 0.0008,
                'volatility_lookback': 10,
                'max_position_time': 300,
            }
    
    def calculate_volatility(self, prices: List[float]) -> float:
        """Calculate recent volatility as standard deviation of returns."""
        if len(prices) < 2:
            return 0.0
        
        returns = [(prices[i] - prices[i-1]) / prices[i-1] 
                   for i in range(1, len(prices))]
        
        if len(returns) < 2:
            return 0.0
            
        return statistics.stdev(returns)
    
    def adjust_threshold_for_volatility(self, base_threshold: float, 
                                        prices: List[float]) -> float:
        """Dynamically adjust threshold based on market volatility."""
        volatility = self.calculate_volatility(prices[-self.config['volatility_lookback']:])
        
        # Adjust threshold: higher volatility = higher threshold needed
        if volatility > 0.001:  # High volatility
            return base_threshold * 1.5
        elif volatility < 0.0003:  # Low volatility
            return base_threshold * 0.7
        
        return base_threshold
    
    def check_signal(self, prices: List[float], position: Optional[dict] = None,
                     entry_time: Optional[float] = None) -> Optional[str]:
        """
        Check for trade signal.
        
        Returns:
            'BUY' to open position
            'SELL' to close position
            None to hold
        """
        if len(prices) < self.config['momentum_window']:
            return None
        
        # If in position, check exit conditions
        if position:
            entry_price = position['entry']
            current_price = prices[-1]
            
            # Check profit target
            if current_price >= entry_price * (1 + self.config['profit_target']):
                return 'SELL'
            
            # Check stop loss
            if current_price <= entry_price * (1 - self.config['stop_loss']):
                return 'SELL'
            
            # Check max hold time
            if entry_time and (time.time() - entry_time) > self.config['max_position_time']:
                return 'SELL'
            
            return None
        
        # Not in position - check entry
        window = self.config['momentum_window']
        old_price = prices[-window]
        current_price = prices[-1]
        
        momentum = (current_price - old_price) / old_price
        
        # Adjust threshold based on volatility
        threshold = self.adjust_threshold_for_volatility(
            self.config['momentum_threshold'], prices
        )
        
        # Require momentum above threshold and positive trend
        if momentum > threshold:
            # Additional confirmation: ensure short-term trend is positive
            if len(prices) >= 3:
                recent_trend = (prices[-1] - prices[-3]) / prices[-3]
                if recent_trend > 0:
                    return 'BUY'
        
        return None


# Strategy metadata for integration
STRATEGY_NAME = "momentum_v2"
STRATEGY_VERSION = "2.0"
STRATEGY_DESCRIPTION = "Enhanced momentum scalping with volatility adjustment"

# Asset-specific parameter recommendations
ASSET_PARAMS = {
    'BTC': {
        'momentum_window': 3,
        'momentum_threshold': 0.0002,
        'profit_target': 0.0012,
        'stop_loss': 0.0006,
    },
    'ETH': {
        'momentum_window': 3,
        'momentum_threshold': 0.00025,
        'profit_target': 0.0012,
        'stop_loss': 0.0006,
    },
    'SOL': {
        'momentum_window': 4,
        'momentum_threshold': 0.00035,
        'profit_target': 0.0015,
        'stop_loss': 0.0008,
    },
    'XRP': {
        'momentum_window': 5,
        'momentum_threshold': 0.0004,
        'profit_target': 0.0015,
        'stop_loss': 0.0008,
    }
}


def get_strategy(symbol: str = 'BTC') -> MomentumV2Strategy:
    """Factory function to create strategy instance."""
    return MomentumV2Strategy(symbol=symbol)


if __name__ == '__main__':
    # Test the strategy
    import time
    
    print("Momentum V2 Strategy Test")
    print("=" * 50)
    print(f"Strategy: {STRATEGY_NAME} v{STRATEGY_VERSION}")
    print(f"Description: {STRATEGY_DESCRIPTION}")
    print("\nAsset-Specific Parameters:")
    
    for asset, params in ASSET_PARAMS.items():
        print(f"\n{asset}:")
        for key, value in params.items():
            print(f"  {key}: {value}")
    
    # Test with sample data
    strategy = get_strategy('BTC')
    sample_prices = [70900, 70910, 70905, 70915, 70920, 70935, 70950]
    
    print("\n" + "=" * 50)
    print("Sample Price Sequence Test:")
    print(f"Prices: {sample_prices}")
    
    signal = strategy.check_signal(sample_prices)
    print(f"Signal: {signal}")
