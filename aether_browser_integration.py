#!/usr/bin/env python3
"""
AETHER BROWSER INTEGRATION
Connects browser automation data to trading decisions
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)

class BrowserIntegration:
    """Integrates browser-scraped market data into Aether trading."""
    
    def __init__(self, data_dir: str = '/root/.openclaw/workspace/pro-trader/browser_data'):
        self.data_dir = data_dir
        self.latest_data = None
        self.last_read = None
        
        # Sentiment thresholds
        self.fear_greed_thresholds = {
            'extreme_fear': 20,    # Buy signal
            'fear': 40,            # Consider buy
            'neutral': 60,         # Normal trading
            'greed': 80,           # Consider sell
            'extreme_greed': 90    # Sell signal
        }
        
    def load_latest_market_data(self) -> Optional[Dict]:
        """Load the latest browser-scraped market data."""
        try:
            latest_file = f"{self.data_dir}/latest_market_data.json"
            if os.path.exists(latest_file):
                with open(latest_file, 'r') as f:
                    data = json.load(f)
                    self.latest_data = data
                    self.last_read = datetime.now()
                    return data
            return None
        except Exception as e:
            logger.error(f"Error loading browser data: {e}")
            return None
    
    def get_fear_greed_signal(self) -> Dict:
        """Generate trading signal from Fear & Greed Index."""
        if not self.latest_data or 'fear_greed' not in self.latest_data:
            return {'signal': 'neutral', 'strength': 0, 'reason': 'No data'}
        
        fg = self.latest_data['fear_greed']
        try:
            value = int(fg.get('value', 50))
        except:
            return {'signal': 'neutral', 'strength': 0, 'reason': 'Invalid data'}
        
        # Generate signal
        if value <= self.fear_greed_thresholds['extreme_fear']:
            return {
                'signal': 'strong_buy',
                'strength': 1.0,
                'reason': f'Extreme fear ({value}) - contrarian buy',
                'value': value
            }
        elif value <= self.fear_greed_thresholds['fear']:
            return {
                'signal': 'buy',
                'strength': 0.6,
                'reason': f'Fear in market ({value}) - opportunity',
                'value': value
            }
        elif value >= self.fear_greed_thresholds['extreme_greed']:
            return {
                'signal': 'strong_sell',
                'strength': 1.0,
                'reason': f'Extreme greed ({value}) - take profits',
                'value': value
            }
        elif value >= self.fear_greed_thresholds['greed']:
            return {
                'signal': 'sell',
                'strength': 0.6,
                'reason': f'Greed in market ({value}) - be cautious',
                'value': value
            }
        else:
            return {
                'signal': 'neutral',
                'strength': 0,
                'reason': f'Neutral sentiment ({value})',
                'value': value
            }
    
    def get_trending_momentum(self, symbol: str = 'BTC') -> Dict:
        """Check if symbol is in trending list."""
        if not self.latest_data or 'trending' not in self.latest_data:
            return {'is_trending': False, 'rank': None, 'momentum': 'unknown'}
        
        trending = self.latest_data['trending']
        for idx, coin in enumerate(trending):
            if symbol.upper() in coin.get('name', '').upper():
                return {
                    'is_trending': True,
                    'rank': idx + 1,
                    'momentum': 'high',
                    'data': coin
                }
        
        return {'is_trending': False, 'rank': None, 'momentum': 'normal'}
    
    def get_price_comparison(self, symbol: str = 'BTC') -> Dict:
        """Compare scraped price with Coinbase API price."""
        if not self.latest_data or 'prices' not in self.latest_data:
            return {'available': False}
        
        prices = self.latest_data['prices']
        symbol_key = symbol.upper()
        
        if symbol_key in prices:
            price_data = prices[symbol_key]
            return {
                'available': True,
                'price': price_data.get('price'),
                'change_24h': price_data.get('change'),
                'source': 'coinbase_browser'
            }
        
        return {'available': False, 'symbol': symbol}
    
    def generate_strategy_adjustments(self) -> Dict:
        """Generate strategy parameter adjustments based on market data."""
        adjustments = {
            'timestamp': datetime.now().isoformat(),
            'adjustments': {}
        }
        
        # Fear & Greed signal
        fg_signal = self.get_fear_greed_signal()
        adjustments['fear_greed_signal'] = fg_signal
        
        # Adjust profit targets based on sentiment
        if fg_signal['signal'] == 'strong_buy':
            adjustments['adjustments']['profit_target_multiplier'] = 1.5  # More aggressive
            adjustments['adjustments']['stop_loss_widening'] = 1.2
            adjustments['recommendation'] = 'INCREASE_POSITION_SIZES'
        elif fg_signal['signal'] == 'strong_sell':
            adjustments['adjustments']['profit_target_multiplier'] = 0.7  # Take profits faster
            adjustments['adjustments']['stop_loss_tightening'] = 0.8
            adjustments['recommendation'] = 'REDUCE_EXPOSURE'
        elif fg_signal['signal'] == 'buy':
            adjustments['adjustments']['profit_target_multiplier'] = 1.2
            adjustments['recommendation'] = 'OPTIMISTIC_TRADING'
        elif fg_signal['signal'] == 'sell':
            adjustments['adjustments']['profit_target_multiplier'] = 0.9
            adjustments['recommendation'] = 'DEFENSIVE_TRADING'
        else:
            adjustments['recommendation'] = 'NORMAL_TRADING'
        
        # Trending boost
        for symbol in ['BTC', 'ETH', 'SOL']:
            trend = self.get_trending_momentum(symbol)
            if trend['is_trending'] and trend['rank'] <= 3:
                adjustments['adjustments'][f'{symbol}_boost'] = 1.3
                adjustments['recommendation'] += f' | {symbol}_TRENDING'
        
        return adjustments
    
    def save_signals(self):
        """Save trading signals for Aether to read."""
        signals = {
            'timestamp': datetime.now().isoformat(),
            'fear_greed': self.get_fear_greed_signal(),
            'btc_trending': self.get_trending_momentum('BTC'),
            'eth_trending': self.get_trending_momentum('ETH'),
            'sol_trending': self.get_trending_momentum('SOL'),
            'btc_price': self.get_price_comparison('BTC'),
            'strategy_adjustments': self.generate_strategy_adjustments()
        }
        
        output_file = f"{self.data_dir}/aether_signals.json"
        with open(output_file, 'w') as f:
            json.dump(signals, f, indent=2)
        
        logger.info(f"Browser signals saved to {output_file}")
        return signals

# Aether_Commander Integration
class AetherMarketIntelligence:
    """Plugin for Aether_Commander to use browser data."""
    
    def __init__(self):
        self.browser = BrowserIntegration()
        self.current_signals = None
        
    def refresh_data(self) -> bool:
        """Load fresh market data."""
        data = self.browser.load_latest_market_data()
        if data:
            self.current_signals = self.browser.save_signals()
            return True
        return False
    
    def should_increase_position_size(self, symbol: str) -> bool:
        """Check if we should trade more aggressively."""
        if not self.current_signals:
            return False
        
        fg = self.current_signals.get('fear_greed', {})
        if fg.get('signal') in ['strong_buy', 'buy']:
            return True
        
        trend = self.current_signals.get(f'{symbol.lower()}_trending', {})
        if trend.get('is_trending') and trend.get('rank', 10) <= 3:
            return True
        
        return False
    
    def should_reduce_exposure(self, symbol: str) -> bool:
        """Check if we should reduce position size."""
        if not self.current_signals:
            return False
        
        fg = self.current_signals.get('fear_greed', {})
        if fg.get('signal') in ['strong_sell', 'sell']:
            return True
        
        return False
    
    def get_adjusted_profit_target(self, base_target: float, symbol: str) -> float:
        """Get sentiment-adjusted profit target."""
        if not self.current_signals:
            return base_target
        
        adjustments = self.current_signals.get('strategy_adjustments', {})
        adj = adjustments.get('adjustments', {})
        
        multiplier = adj.get('profit_target_multiplier', 1.0)
        symbol_boost = adj.get(f'{symbol}_boost', 1.0)
        
        return base_target * multiplier * symbol_boost

if __name__ == '__main__':
    # Test the integration
    import logging
    logging.basicConfig(level=logging.INFO)
    
    intel = AetherMarketIntelligence()
    
    print("Loading browser data...")
    if intel.refresh_data():
        print("\n" + "="*60)
        print("MARKET INTELLIGENCE REPORT")
        print("="*60)
        
        print(f"\nFear & Greed: {intel.current_signals['fear_greed']}")
        print(f"\nBTC Trending: {intel.current_signals['btc_trending']}")
        print(f"\nETH Trending: {intel.current_signals['eth_trending']}")
        print(f"\nStrategy Adjustments: {intel.current_signals['strategy_adjustments']}")
        print(f"\nIncrease BTC position: {intel.should_increase_position_size('BTC')}")
        print(f"Reduce exposure: {intel.should_reduce_exposure('BTC')}")
    else:
        print("No browser data available yet. Run browser_automation.py first.")
