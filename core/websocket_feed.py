"""
Ultra-low latency WebSocket feeds from multiple exchanges.
Uses native WebSocket for real-time tick-by-tick data.
"""

import json
import time
import threading
import ssl
import socket
import websocket
from datetime import datetime
from typing import Dict, List, Optional, Callable, Set
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)

@dataclass
class Tick:
    """Single market tick."""
    symbol: str
    price: float
    size: float
    side: str  # 'buy' or 'sell'
    timestamp: datetime
    exchange: str

@dataclass
class OrderBookLevel:
    """Order book price level."""
    price: float
    size: float
    count: int

@dataclass
class OrderBook:
    """Full order book snapshot."""
    symbol: str
    bids: List[OrderBookLevel]
    asks: List[OrderBookLevel]
    timestamp: datetime
    exchange: str

class ExchangeWebSocket:
    """Base class for exchange WebSocket connections."""
    
    def __init__(self, exchange_name: str):
        self.exchange = exchange_name
        self.ws = None
        self.connected = False
        self.subscribed_symbols: Set[str] = set()
        self.tick_callbacks: List[Callable[[Tick], None]] = []
        self.book_callbacks: List[Callable[[OrderBook], None]] = []
        self.reconnect_delay = 1.0
        self.max_reconnect_delay = 30.0
        self._stop_event = threading.Event()
        self._thread = None
        
    def start(self):
        """Start WebSocket connection."""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run)
        self._thread.daemon = True
        self._thread.start()
        
    def stop(self):
        """Stop WebSocket connection."""
        self._stop_event.set()
        if self.ws:
            self.ws.close()
        if self._thread:
            self._thread.join(timeout=5)
            
    def _run(self):
        """Main WebSocket loop with auto-reconnect."""
        while not self._stop_event.is_set():
            try:
                self._connect()
                self.reconnect_delay = 1.0  # Reset on successful connect
            except Exception as e:
                logger.error(f"{self.exchange} connection error: {e}")
                time.sleep(self.reconnect_delay)
                self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)
                
    def _connect(self):
        """Override in subclass."""
        raise NotImplementedError
        
    def _on_tick(self, tick: Tick):
        """Process tick."""
        for callback in self.tick_callbacks:
            try:
                callback(tick)
            except Exception as e:
                logger.error(f"Tick callback error: {e}")
                
    def _on_book(self, book: OrderBook):
        """Process order book."""
        for callback in self.book_callbacks:
            try:
                callback(book)
            except Exception as e:
                logger.error(f"Book callback error: {e}")


class CoinbaseWebSocket(ExchangeWebSocket):
    """
    Coinbase Advanced Trade WebSocket.
    URL: wss://advanced-trade-ws.coinbase.com
    Latency: ~20-50ms
    """
    
    WS_URL = "wss://advanced-trade-ws.coinbase.com"
    
    # Product ID mapping
    SYMBOL_MAP = {
        'BTC': 'BTC-USD',
        'ETH': 'ETH-USD',
        'SOL': 'SOL-USD',
        'ADA': 'ADA-USD',
        'DOT': 'DOT-USD',
        'DOGE': 'DOGE-USD',
        'AVAX': 'AVAX-USD',
        'MATIC': 'MATIC-USD',
        'LINK': 'LINK-USD',
        'UNI': 'UNI-USD',
        'LTC': 'LTC-USD',
    }
    
    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        super().__init__('Coinbase')
        self.api_key = api_key
        self.api_secret = api_secret
        
    def subscribe(self, symbols: List[str]):
        """Subscribe to symbols."""
        for sym in symbols:
            if sym.upper() in self.SYMBOL_MAP:
                self.subscribed_symbols.add(self.SYMBOL_MAP[sym.upper()])
                
    def _connect(self):
        """Connect to Coinbase WebSocket."""
        logger.info(f"Connecting to {self.exchange} WebSocket...")
        
        def on_open(ws):
            logger.info(f"{self.exchange} WebSocket connected")
            self.connected = True
            
            # Subscribe to ticker channel
            if self.subscribed_symbols:
                subscribe_msg = {
                    "type": "subscribe",
                    "product_ids": list(self.subscribed_symbols),
                    "channel": "ticker"
                }
                ws.send(json.dumps(subscribe_msg))
                logger.info(f"Subscribed to {self.subscribed_symbols}")
                
            # Subscribe to level2 batch channel for order book
            subscribe_msg = {
                "type": "subscribe",
                "product_ids": list(self.subscribed_symbols),
                "channel": "level2"
            }
            ws.send(json.dumps(subscribe_msg))
            
        def on_message(ws, message):
            self._handle_message(message)
            
        def on_error(ws, error):
            logger.error(f"{self.exchange} WebSocket error: {error}")
            self.connected = False
            
        def on_close(ws, close_status_code, close_msg):
            logger.info(f"{self.exchange} WebSocket closed: {close_status_code}")
            self.connected = False
            
        self.ws = websocket.WebSocketApp(
            self.WS_URL,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )
        
        self.ws.run_forever(ping_interval=30, ping_timeout=10)
        
    def _handle_message(self, message: str):
        """Process incoming WebSocket message."""
        try:
            data = json.loads(message)
            msg_type = data.get('type')
            
            if msg_type == 'ticker':
                self._process_ticker(data)
            elif msg_type == 'snapshot':
                self._process_book_snapshot(data)
            elif msg_type == 'l2update':
                self._process_book_update(data)
                
        except Exception as e:
            logger.error(f"Message handling error: {e}")
            
    def _process_ticker(self, data: dict):
        """Process ticker message."""
        product_id = data.get('product_id', '')
        symbol = product_id.replace('-USD', '')
        
        tick = Tick(
            symbol=symbol,
            price=float(data.get('price', 0)),
            size=float(data.get('last_size', 0)),
            side=data.get('side', 'buy'),
            timestamp=datetime.now(),
            exchange=self.exchange
        )
        
        self._on_tick(tick)
        
    def _process_book_snapshot(self, data: dict):
        """Process order book snapshot."""
        product_id = data.get('product_id', '')
        symbol = product_id.replace('-USD', '')
        
        bids = [OrderBookLevel(float(p), float(s), 1) for p, s in data.get('bids', [])[:10]]
        asks = [OrderBookLevel(float(p), float(s), 1) for p, s in data.get('asks', [])[:10]]
        
        book = OrderBook(
            symbol=symbol,
            bids=bids,
            asks=asks,
            timestamp=datetime.now(),
            exchange=self.exchange
        )
        
        self._on_book(book)
        
    def _process_book_update(self, data: dict):
        """Process order book update."""
        # Handle incremental updates
        pass


class BinanceWebSocket(ExchangeWebSocket):
    """
    Binance WebSocket streams.
    URL: wss://stream.binance.com:9443/ws
    Latency: ~10-30ms
    """
    
    WS_URL = "wss://stream.binance.com:9443/ws"
    
    SYMBOL_MAP = {
        'BTC': 'btcusdt',
        'ETH': 'ethusdt',
        'SOL': 'solusdt',
        'ADA': 'adausdt',
        'XRP': 'xrpusdt',
        'DOT': 'dotusdt',
        'DOGE': 'dogeusdt',
        'AVAX': 'avaxusdt',
        'MATIC': 'maticusdt',
        'LINK': 'linkusdt',
        'UNI': 'uniusdt',
        'LTC': 'ltcusdt',
        'BNB': 'bnbusdt',
    }
    
    def __init__(self):
        super().__init__('Binance')
        self.stream_name = None
        
    def subscribe(self, symbols: List[str]):
        """Subscribe to symbols."""
        streams = []
        for sym in symbols:
            if sym.upper() in self.SYMBOL_MAP:
                symbol_lower = self.SYMBOL_MAP[sym.upper()]
                streams.append(f"{symbol_lower}@trade")  # Trade stream
                streams.append(f"{symbol_lower}@depth5")  # Order book depth 5
                
        if streams:
            self.stream_name = '/'.join(streams)
            
    def _connect(self):
        """Connect to Binance WebSocket."""
        if not self.stream_name:
            logger.error("No symbols subscribed")
            return
            
        url = f"{self.WS_URL}/{self.stream_name}"
        logger.info(f"Connecting to {self.exchange} WebSocket: {url}")
        
        def on_open(ws):
            logger.info(f"{self.exchange} WebSocket connected")
            self.connected = True
            
        def on_message(ws, message):
            self._handle_message(message)
            
        def on_error(ws, error):
            logger.error(f"{self.exchange} WebSocket error: {error}")
            self.connected = False
            
        def on_close(ws, close_status_code, close_msg):
            logger.info(f"{self.exchange} WebSocket closed")
            self.connected = False
            
        self.ws = websocket.WebSocketApp(
            url,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )
        
        self.ws.run_forever(ping_interval=20, ping_timeout=10)
        
    def _handle_message(self, message: str):
        """Process Binance message."""
        try:
            data = json.loads(message)
            
            # Trade stream
            if data.get('e') == 'trade':
                symbol = data.get('s', '').replace('USDT', '').upper()
                tick = Tick(
                    symbol=symbol,
                    price=float(data.get('p', 0)),
                    size=float(data.get('q', 0)),
                    side='buy' if not data.get('m') else 'sell',
                    timestamp=datetime.fromtimestamp(data.get('T', 0) / 1000),
                    exchange=self.exchange
                )
                self._on_tick(tick)
                
            # Depth stream (order book)
            elif 'bids' in data:
                symbol = data.get('s', '').replace('USDT', '').upper()
                bids = [OrderBookLevel(float(p), float(s), 1) for p, s in data.get('bids', [])]
                asks = [OrderBookLevel(float(p), float(s), 1) for p, s in data.get('asks', [])]
                
                book = OrderBook(
                    symbol=symbol,
                    bids=bids,
                    asks=asks,
                    timestamp=datetime.now(),
                    exchange=self.exchange
                )
                self._on_book(book)
                
        except Exception as e:
            logger.error(f"Binance message error: {e}")


class MultiExchangeFeed:
    """
    Aggregates feeds from multiple exchanges.
    Provides best price and redundancy.
    """
    
    def __init__(self):
        self.exchanges: Dict[str, ExchangeWebSocket] = {}
        self.latest_ticks: Dict[str, Tick] = {}
        self.latest_books: Dict[str, OrderBook] = {}
        self.tick_callbacks: List[Callable[[Tick], None]] = []
        self._lock = threading.Lock()
        
    def add_exchange(self, exchange: ExchangeWebSocket):
        """Add an exchange feed."""
        self.exchanges[exchange.exchange] = exchange
        exchange.tick_callbacks.append(self._on_tick)
        exchange.book_callbacks.append(self._on_book)
        
    def start(self, symbols: List[str]):
        """Start all exchange feeds."""
        for exchange in self.exchanges.values():
            exchange.subscribe(symbols)
            exchange.start()
            
        logger.info(f"Started {len(self.exchanges)} exchange feeds for {symbols}")
        
    def stop(self):
        """Stop all feeds."""
        for exchange in self.exchanges.values():
            exchange.stop()
            
    def _on_tick(self, tick: Tick):
        """Process tick from any exchange."""
        with self._lock:
            # Keep the most recent tick
            if tick.symbol in self.latest_ticks:
                if tick.timestamp > self.latest_ticks[tick.symbol].timestamp:
                    self.latest_ticks[tick.symbol] = tick
            else:
                self.latest_ticks[tick.symbol] = tick
                
        # Forward to callbacks
        for callback in self.tick_callbacks:
            callback(tick)
            
    def _on_book(self, book: OrderBook):
        """Process order book from any exchange."""
        with self._lock:
            self.latest_books[f"{book.exchange}:{book.symbol}"] = book
            
    def get_best_price(self, symbol: str) -> Optional[Tick]:
        """Get best available price across exchanges."""
        with self._lock:
            return self.latest_ticks.get(symbol.upper())
            
    def get_order_book(self, symbol: str, exchange: str) -> Optional[OrderBook]:
        """Get order book for symbol from specific exchange."""
        with self._lock:
            return self.latest_books.get(f"{exchange}:{symbol.upper()}")
            
    def get_spread(self, symbol: str) -> Optional[tuple]:
        """Get bid/ask spread."""
        book = self.get_order_book(symbol, 'Coinbase')
        if book and book.bids and book.asks:
            return (book.bids[0].price, book.asks[0].price)
        return None
        
    def register_callback(self, callback: Callable[[Tick], None]):
        """Register for tick updates."""
        self.tick_callbacks.append(callback)


# Global instance
multi_feed = MultiExchangeFeed()

# Add exchanges
multi_feed.add_exchange(CoinbaseWebSocket())
multi_feed.add_exchange(BinanceWebSocket())


if __name__ == "__main__":
    # Test
    logging.basicConfig(level=logging.INFO)
    
    def on_tick(tick):
        print(f"[{tick.exchange}] {tick.symbol}: ${tick.price:,.2f} ({tick.side})")
        
    multi_feed.register_callback(on_tick)
    multi_feed.start(['BTC', 'ETH'])
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        multi_feed.stop()
