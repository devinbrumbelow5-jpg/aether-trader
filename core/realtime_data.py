"""
Real-time data fetching using Coinbase REST API with polling.
No WebSocket required - uses existing requests library.
"""

import requests
import json
import time
import threading
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Callable
from dataclasses import dataclass
import pandas as pd
import logging

logger = logging.getLogger(__name__)

@dataclass
class PriceUpdate:
    """Real-time price update."""
    symbol: str
    price: float
    timestamp: datetime
    bid: float
    ask: float
    volume_24h: float
    change_24h: float
    change_percent_24h: float


class CoinbaseRealtimeFeed:
    """
    Real-time data feed from Coinbase via REST API polling.
    Polls every 1-2 seconds for near real-time prices.
    """
    
    API_BASE = "https://api.coinbase.com/v2"
    EXCHANGE_API = "https://api.exchange.coinbase.com"
    ADVANCED_API = "https://api.coinbase.com/api/v3"
    
    # Product IDs for Coinbase
    CRYPTO_PRODUCTS = {
        'BTC': 'BTC-USD',
        'ETH': 'ETH-USD',
        'SOL': 'SOL-USD',
        'ADA': 'ADA-USD',
        'XRP': 'XRP-USD',
        'DOT': 'DOT-USD',
        'DOGE': 'DOGE-USD',
        'AVAX': 'AVAX-USD',
        'MATIC': 'MATIC-USD',
        'LINK': 'LINK-USD',
        'UNI': 'UNI-USD',
        'LTC': 'LTC-USD',
        'ATOM': 'ATOM-USD',
    }
    
    def __init__(self, poll_interval: float = 2.0):
        self.poll_interval = poll_interval
        self.running = False
        self.thread = None
        self.subscribed_symbols: set = set()
        self.price_callbacks: List[Callable[[PriceUpdate], None]] = []
        self.latest_prices: Dict[str, PriceUpdate] = {}
        self._lock = threading.Lock()
        
        logger.info("CoinbaseRealtimeFeed initialized")
    
    def _fetch_ticker(self, symbol: str) -> Optional[PriceUpdate]:
        """Fetch ticker data for a symbol."""
        try:
            product = self.CRYPTO_PRODUCTS.get(symbol.upper())
            if not product:
                return None
            
            # Get stats for 24h data
            stats_url = f"{self.EXCHANGE_API}/products/{product}/stats"
            stats_response = requests.get(stats_url, timeout=5)
            
            if stats_response.status_code != 200:
                return None
            
            stats = stats_response.json()
            
            # Get current ticker
            ticker_url = f"{self.EXCHANGE_API}/products/{product}/ticker"
            ticker_response = requests.get(ticker_url, timeout=5)
            
            if ticker_response.status_code != 200:
                return None
            
            ticker = ticker_response.json()
            
            # Calculate changes
            open_price = float(stats.get('open', ticker.get('price', 0)))
            current_price = float(ticker.get('price', 0))
            volume = float(stats.get('volume', 0))
            
            change = current_price - open_price
            change_pct = (change / open_price * 100) if open_price > 0 else 0
            
            update = PriceUpdate(
                symbol=symbol,
                price=current_price,
                timestamp=datetime.now(),
                bid=float(ticker.get('bid', current_price)),
                ask=float(ticker.get('ask', current_price)),
                volume_24h=volume,
                change_24h=change,
                change_percent_24h=change_pct
            )
            
            return update
            
        except Exception as e:
            logger.error(f"Error fetching {symbol}: {e}")
            return None
    
    def _poll_loop(self):
        """Main polling loop."""
        logger.info("Starting polling loop")
        
        while self.running:
            for symbol in list(self.subscribed_symbols):
                update = self._fetch_ticker(symbol)
                
                if update:
                    with self._lock:
                        self.latest_prices[symbol] = update
                    
                    # Notify callbacks
                    for callback in self.price_callbacks:
                        try:
                            callback(update)
                        except Exception as e:
                            logger.error(f"Callback error: {e}")
                
                # Small delay between symbols
                if len(self.subscribed_symbols) > 1:
                    time.sleep(0.1)
            
            # Wait before next poll
            time.sleep(self.poll_interval)
    
    def start(self, symbols: List[str]):
        """Start real-time feed for symbols."""
        if self.running:
            logger.warning("Feed already running")
            return
        
        # Validate symbols
        for sym in symbols:
            if sym.upper() in self.CRYPTO_PRODUCTS:
                self.subscribed_symbols.add(sym.upper())
            else:
                logger.warning(f"Symbol {sym} not supported")
        
        if not self.subscribed_symbols:
            logger.error("No valid symbols to subscribe")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._poll_loop)
        self.thread.daemon = True
        self.thread.start()
        
        logger.info(f"Started real-time feed for {self.subscribed_symbols}")
    
    def stop(self):
        """Stop the real-time feed."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        logger.info("Realtime feed stopped")
    
    def add_symbols(self, symbols: List[str]):
        """Add symbols to watch list."""
        for sym in symbols:
            if sym.upper() in self.CRYPTO_PRODUCTS:
                self.subscribed_symbols.add(sym.upper())
    
    def remove_symbols(self, symbols: List[str]):
        """Remove symbols from watch list."""
        for sym in symbols:
            self.subscribed_symbols.discard(sym.upper())
    
    def register_callback(self, callback: Callable[[PriceUpdate], None]):
        """Register a callback for price updates."""
        self.price_callbacks.append(callback)
    
    def unregister_callback(self, callback: Callable[[PriceUpdate], None]):
        """Unregister a callback."""
        if callback in self.price_callbacks:
            self.price_callbacks.remove(callback)
    
    def get_latest_price(self, symbol: str) -> Optional[PriceUpdate]:
        """Get latest price for a symbol."""
        with self._lock:
            return self.latest_prices.get(symbol.upper())
    
    def get_all_prices(self) -> Dict[str, PriceUpdate]:
        """Get all latest prices."""
        with self._lock:
            return self.latest_prices.copy()
    
    def fetch_historical_candles(self, symbol: str, granularity: int = 3600,
                                  limit: int = 300) -> pd.DataFrame:
        """
        Fetch historical candlestick data.
        
        Args:
            symbol: Trading pair (BTC, ETH, etc.)
            granularity: Seconds per candle (60, 300, 900, 3600, 21600, 86400)
            limit: Number of candles (max 300)
        """
        product = self.CRYPTO_PRODUCTS.get(symbol.upper())
        if not product:
            logger.error(f"Symbol {symbol} not supported")
            return pd.DataFrame()
        
        try:
            # Calculate start/end times
            end = datetime.utcnow()
            duration = timedelta(seconds=granularity * limit)
            start = end - duration
            
            url = f"{self.EXCHANGE_API}/products/{product}/candles"
            params = {
                'start': start.isoformat(),
                'end': end.isoformat(),
                'granularity': granularity
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                candles = response.json()
                
                if candles:
                    # Coinbase returns: [time, low, high, open, close, volume]
                    df = pd.DataFrame(candles, columns=['time', 'low', 'high', 'open', 'close', 'volume'])
                    df['time'] = pd.to_datetime(df['time'], unit='s')
                    df.set_index('time', inplace=True)
                    df = df.astype(float)
                    
                    logger.info(f"Fetched {len(df)} candles for {symbol}")
                    return df.sort_index()
            else:
                logger.error(f"API error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Historical data error: {e}")
        
        return pd.DataFrame()
    
    def get_order_book(self, symbol: str, level: int = 2) -> Optional[Dict]:
        """Get order book snapshot."""
        try:
            product = self.CRYPTO_PRODUCTS.get(symbol.upper())
            if not product:
                return None
            
            url = f"{self.EXCHANGE_API}/products/{product}/book"
            params = {'level': level}
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                return response.json()
                
        except Exception as e:
            logger.error(f"Order book error: {e}")
        
        return None


class PriceAggregator:
    """Aggregates real-time prices into OHLCV bars."""
    
    def __init__(self, timeframe_seconds: int = 60):
        self.timeframe = timeframe_seconds
        self.bars: Dict[str, List[Dict]] = {}
        self.current_bars: Dict[str, Dict] = {}
        self._lock = threading.Lock()
    
    def on_price_update(self, update: PriceUpdate):
        """Process a price update."""
        symbol = update.symbol
        now = update.timestamp
        
        # Get or create current bar
        bar_key = now.replace(second=0, microsecond=0)
        bar_key = bar_key.replace(minute=(bar_key.minute // (self.timeframe // 60)) * (self.timeframe // 60))
        
        with self._lock:
            if symbol not in self.current_bars or self.current_bars[symbol].get('timestamp') != bar_key:
                # Save previous bar if exists
                if symbol in self.current_bars:
                    if symbol not in self.bars:
                        self.bars[symbol] = []
                    self.bars[symbol].append(self.current_bars[symbol].copy())
                
                # Start new bar
                self.current_bars[symbol] = {
                    'timestamp': bar_key,
                    'open': update.price,
                    'high': update.price,
                    'low': update.price,
                    'close': update.price,
                    'volume': update.volume_24h * 0.00001  # Small fraction
                }
            else:
                # Update current bar
                bar = self.current_bars[symbol]
                bar['high'] = max(bar['high'], update.price)
                bar['low'] = min(bar['low'], update.price)
                bar['close'] = update.price
                bar['volume'] += update.volume_24h * 0.00001
    
    def get_bars(self, symbol: str) -> pd.DataFrame:
        """Get OHLCV bars as DataFrame."""
        with self._lock:
            if symbol not in self.bars and symbol not in self.current_bars:
                return pd.DataFrame()
            
            bars = self.bars.get(symbol, []).copy()
            if symbol in self.current_bars:
                bars.append(self.current_bars[symbol].copy())
        
        df = pd.DataFrame(bars)
        if not df.empty:
            df.set_index('timestamp', inplace=True)
        return df


# Global instances
coinbase_feed = CoinbaseRealtimeFeed(poll_interval=2.0)  # 2-second polling
price_aggregator = PriceAggregator(timeframe_seconds=60)

# Auto-register aggregator
coinbase_feed.register_callback(price_aggregator.on_price_update)


if __name__ == "__main__":
    # Test the feed
    import logging
    logging.basicConfig(level=logging.INFO)
    
    def on_price(update: PriceUpdate):
        print(f"\r{update.symbol}: ${update.price:,.2f} | 24h: {update.change_percent_24h:+.2f}%", end='', flush=True)
    
    coinbase_feed.register_callback(on_price)
    coinbase_feed.start(['BTC', 'ETH', 'SOL'])
    
    print("Press Ctrl+C to stop...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping...")
        coinbase_feed.stop()
