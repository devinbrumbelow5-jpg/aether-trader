#!/usr/bin/env python3
"""
MCP Integration - Model Context Protocol Integration
Connects to external data sources: Glassnode, Binance funding rates, Whale movements
"""

import logging
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import os

# Setup logging
logger = logging.getLogger(__name__)

class MCPDataSource:
    """Base class for MCP data sources."""
    
    def __init__(self, name: str, enabled: bool = True):
        self.name = name
        self.enabled = enabled
        self.last_fetch = None
        self.data = {}
    
    def fetch(self) -> Optional[Dict]:
        """Fetch data from source. Override in subclass."""
        return None
    
    def is_fresh(self, max_age_minutes: int = 10) -> bool:
        """Check if data is fresh."""
        if not self.last_fetch:
            return False
        
        age = (datetime.now() - self.last_fetch).total_seconds() / 60
        return age < max_age_minutes


class GlassnodeDataSource(MCPDataSource):
    """Glassnode on-chain metrics."""
    
    def __init__(self, api_key: str = None):
        super().__init__("Glassnode", enabled=bool(api_key))
        self.api_key = api_key
    
    def fetch(self) -> Optional[Dict]:
        """Fetch on-chain metrics from Glassnode."""
        if not self.enabled or not self.api_key:
            logger.debug("[MCP] Glassnode not configured")
            return None
        
        try:
            import requests
            
            metrics = {}
            endpoints = {
                'sopr': '/v1/metrics/indicators/sopr',
                'nvt': '/v1/metrics/indicators/nvt',
                'exchange_balance': '/v1/metrics/distribution/balance_exchanges',
                'active_addresses': '/v1/metrics/addresses/active_count'
            }
            
            base_url = 'https://api.glassnode.com'
            
            for name, endpoint in endpoints.items():
                try:
                    url = f"{base_url}{endpoint}"
                    params = {'a': 'BTC', 'api_key': self.api_key}
                    response = requests.get(url, params=params, timeout=10)
                    
                    if response.status_code == 200:
                        metrics[name] = response.json()
                except Exception as e:
                    logger.warning(f"[MCP] Failed to fetch {name}: {e}")
            
            self.data = metrics
            self.last_fetch = datetime.now()
            
            return {
                'source': 'glassnode',
                'metrics': metrics,
                'timestamp': self.last_fetch.isoformat()
            }
            
        except Exception as e:
            logger.error(f"[MCP] Glassnode fetch failed: {e}")
            return None


class BinanceDataSource(MCPDataSource):
    """Binance funding rates and market data."""
    
    def __init__(self):
        super().__init__("Binance", enabled=True)
    
    def fetch(self) -> Optional[Dict]:
        """Fetch funding rates from Binance."""
        try:
            import requests
            
            # Funding rates
            url = 'https://fapi.binance.com/fapi/v1/fundingRate'
            symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'XRPUSDT']
            
            funding_rates = {}
            for symbol in symbols:
                try:
                    params = {'symbol': symbol, 'limit': 1}
                    response = requests.get(url, params=params, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        if data:
                            funding_rates[symbol] = {
                                'rate': float(data[0]['fundingRate']),
                                'time': data[0]['fundingTime']
                            }
                except Exception as e:
                    logger.warning(f"[MCP] Failed to fetch {symbol} funding: {e}")
            
            # Open interest
            oi_url = 'https://fapi.binance.com/fapi/v1/openInterest'
            open_interest = {}
            
            for symbol in symbols:
                try:
                    response = requests.get(f"{oi_url}?symbol={symbol}", timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        open_interest[symbol] = {
                            'value': float(data['openInterest']),
                            'timestamp': data['time']
                        }
                except Exception as e:
                    pass
            
            self.data = {
                'funding_rates': funding_rates,
                'open_interest': open_interest
            }
            self.last_fetch = datetime.now()
            
            return {
                'source': 'binance',
                'data': self.data,
                'timestamp': self.last_fetch.isoformat()
            }
            
        except Exception as e:
            logger.error(f"[MCP] Binance fetch failed: {e}")
            return None


class WhaleAlertDataSource(MCPDataSource):
    """Whale wallet movements."""
    
    def __init__(self, api_key: str = None):
        super().__init__("WhaleAlert", enabled=bool(api_key))
        self.api_key = api_key
    
    def fetch(self) -> Optional[Dict]:
        """Fetch whale transactions."""
        if not self.enabled or not self.api_key:
            return None
        
        try:
            import requests
            
            url = 'https://api.whale-alert.io/v1/transactions'
            params = {
                'api_key': self.api_key,
                'min_value': 500000,  # $500k+
                'currency': 'btc,eth'
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # Filter large movements
                large_moves = []
                for tx in data.get('transactions', []):
                    if tx.get('amount_usd', 0) > 1000000:  # $1M+
                        large_moves.append({
                            'symbol': tx.get('symbol', '').upper(),
                            'amount': tx.get('amount', 0),
                            'amount_usd': tx.get('amount_usd', 0),
                            'from': tx.get('from', {}).get('owner_type', 'unknown'),
                            'to': tx.get('to', {}).get('owner_type', 'unknown'),
                            'timestamp': tx.get('timestamp')
                        })
                
                self.data = {
                    'large_transactions': large_moves,
                    'total_count': len(data.get('transactions', []))
                }
                self.last_fetch = datetime.now()
                
                return {
                    'source': 'whale_alert',
                    'movements': self.data,
                    'timestamp': self.last_fetch.isoformat()
                }
                
        except Exception as e:
            logger.error(f"[MCP] WhaleAlert fetch failed: {e}")
            return None


class MCPIntegration:
    """Main MCP integration handler."""
    
    def __init__(self, output_path: str = 'mcp_market_data.json'):
        self.output_path = output_path
        self.sources: Dict[str, MCPDataSource] = {}
        self.combined_data = {}
        self.trading_signals = []
        
        # Initialize sources
        self._init_sources()
        
        logger.info("[MCP] MCP Integration initialized")
    
    def _init_sources(self):
        """Initialize all data sources."""
        # Get API keys from environment
        glassnode_key = os.getenv('GLASSNODE_API_KEY')
        whale_key = os.getenv('WHALE_ALERT_API_KEY')
        
        self.sources['glassnode'] = GlassnodeDataSource(glassnode_key)
        self.sources['binance'] = BinanceDataSource()
        self.sources['whale_alert'] = WhaleAlertDataSource(whale_key)
    
    def fetch_all(self) -> Dict:
        """Fetch data from all enabled sources."""
        results = {}
        
        for name, source in self.sources.items():
            if source.enabled:
                logger.info(f"[MCP] Fetching from {name}...")
                data = source.fetch()
                if data:
                    results[name] = data
            else:
                logger.debug(f"[MCP] Skipping {name} (disabled)")
        
        self.combined_data = results
        self._generate_trading_signals()
        self._save_data()
        
        return results
    
    def _generate_trading_signals(self):
        """Generate trading signals from MCP data."""
        signals = []
        
        # Check funding rates
        binance_data = self.combined_data.get('binance', {})
        funding = binance_data.get('data', {}).get('funding_rates', {})
        
        for symbol, rate_data in funding.items():
            rate = rate_data.get('rate', 0)
            
            # High positive funding = longs paying shorts (overheated)
            if rate > 0.001:  # > 0.1%
                signals.append({
                    'type': 'WARNING',
                    'symbol': symbol.replace('USDT', ''),
                    'message': f'High funding rate: {rate*100:.3f}%',
                    'signal': 'CAUTION_LONGS',
                    'source': 'binance_funding'
                })
            # High negative funding = shorts paying longs (oversold)
            elif rate < -0.001:
                signals.append({
                    'type': 'OPPORTUNITY',
                    'symbol': symbol.replace('USDT', ''),
                    'message': f'Negative funding rate: {rate*100:.3f}%',
                    'signal': 'POTENTIAL_LONG',
                    'source': 'binance_funding'
                })
        
        # Check whale movements
        whale_data = self.combined_data.get('whale_alert', {})
        movements = whale_data.get('movements', {}).get('large_transactions', [])
        
        for move in movements[-5:]:  # Last 5 moves
            if move.get('amount_usd', 0) > 5000000:  # $5M+
                signals.append({
                    'type': 'WHALE_MOVE',
                    'symbol': move.get('symbol', 'UNKNOWN'),
                    'message': f"${move.get('amount_usd', 0)/1e6:.1f}M {move.get('from', 'unknown')} → {move.get('to', 'unknown')}",
                    'signal': 'LARGE_TRANSFER',
                    'source': 'whale_alert'
                })
        
        self.trading_signals = signals
    
    def _save_data(self):
        """Save combined data to file."""
        try:
            output = {
                'timestamp': datetime.now().isoformat(),
                'sources_fetched': list(self.combined_data.keys()),
                'data': self.combined_data,
                'trading_signals': self.trading_signals
            }
            
            with open(self.output_path, 'w') as f:
                json.dump(output, f, indent=2)
            
            logger.info(f"[MCP] Data saved to {self.output_path}")
        except Exception as e:
            logger.error(f"[MCP] Failed to save data: {e}")
    
    def get_trading_signals(self) -> List[Dict]:
        """Get current trading signals."""
        return self.trading_signals
    
    def get_signal_for_symbol(self, symbol: str) -> Optional[Dict]:
        """Get signals for a specific symbol."""
        symbol_upper = symbol.upper()
        
        for signal in self.trading_signals:
            if signal.get('symbol') == symbol_upper:
                return signal
        
        return None
    
    def should_trade_symbol(self, symbol: str) -> Tuple[bool, List[str]]:
        """Check if symbol should be traded based on MCP data."""
        reasons = []
        
        # Check funding rates
        binance_data = self.combined_data.get('binance', {})
        funding = binance_data.get('data', {}).get('funding_rates', {})
        symbol_futures = f"{symbol.upper()}USDT"
        
        if symbol_futures in funding:
            rate = funding[symbol_futures].get('rate', 0)
            if rate > 0.002:  # > 0.2%
                reasons.append(f"Very high funding rate: {rate*100:.3f}%")
                return False, reasons
        
        # Check for recent large whale dumps
        whale_data = self.combined_data.get('whale_alert', {})
        movements = whale_data.get('movements', {}).get('large_transactions', [])
        
        recent_dumps = [
            m for m in movements
            if m.get('symbol', '').upper() == symbol.upper() 
            and m.get('from') == 'exchange' 
            and m.get('amount_usd', 0) > 10000000
        ]
        
        if len(recent_dumps) >= 2:
            reasons.append(f"Multiple large exchange withdrawals detected")
        
        return len(reasons) == 0, reasons
    
    def get_market_summary(self) -> Dict:
        """Get summary of MCP market data."""
        return {
            'last_updated': datetime.now().isoformat(),
            'sources_active': [name for name, src in self.sources.items() if src.enabled],
            'signals_count': len(self.trading_signals),
            'key_signals': self.trading_signals[:5]
        }
    
    def enable_source(self, source_name: str, enabled: bool = True):
        """Enable/disable a data source."""
        if source_name in self.sources:
            self.sources[source_name].enabled = enabled
            logger.info(f"[MCP] {source_name} {'enabled' if enabled else 'disabled'}")
    
    def configure_api_key(self, source_name: str, api_key: str):
        """Configure API key for a source."""
        if source_name == 'glassnode':
            self.sources['glassnode'] = GlassnodeDataSource(api_key)
        elif source_name == 'whale_alert':
            self.sources['whale_alert'] = WhaleAlertDataSource(api_key)


# Singleton instance
_mcp_integration = None

def get_mcp_integration() -> MCPIntegration:
    """Get or create MCP integration instance."""
    global _mcp_integration
    if _mcp_integration is None:
        _mcp_integration = MCPIntegration()
    return _mcp_integration


if __name__ == '__main__':
    # Test MCP integration
    mcp = MCPIntegration()
    
    print("=== MCP Integration Test ===\n")
    
    # Fetch data
    print("Fetching data from all sources...")
    data = mcp.fetch_all()
    
    print(f"\nSources fetched: {list(data.keys())}")
    
    # Show trading signals
    signals = mcp.get_trading_signals()
    print(f"\nTrading Signals ({len(signals)}):")
    for signal in signals:
        print(f"  [{signal['type']}] {signal['symbol']}: {signal['message']}")
    
    # Show summary
    summary = mcp.get_market_summary()
    print(f"\nSummary:")
    print(json.dumps(summary, indent=2))
