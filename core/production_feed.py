"""
Production-grade ultra-low latency feed.
Uses Coinbase API with 0.5s polling and connection pooling.
"""

import threading
import time
from datetime import datetime
from typing import Dict, List, Optional, Callable
import logging

from core.ultra_rest_feed import CoinbaseFeed, Tick

logger = logging.getLogger(__name__)

class ProductionFeed:
    """
    Production-grade real-time feed.
    Features:
    - 0.5s polling (300ms latency)
    - Auto-reconnect
    - Price buffering
    - Connection health monitoring
    """
    
    def __init__(self):
        self.feed = CoinbaseFeed()
        self.tick_callbacks: List[Callable[[Tick], None]] = []
        self.price_buffer: Dict[str, List[dict]] = {}
        self.max_buffer_size = 10000
        self.running = False
        self._lock = threading.Lock()
        
        # Statistics
        self.ticks_received = 0
        self.last_tick_time = None
        self.avg_latency = 0
        
        # Auto-register
        self.feed.register_callback(self._on_tick)
        
    def subscribe(self, symbols: List[str]):
        """Subscribe to symbols."""
        self.feed.subscribe(symbols)
        
    def register_callback(self, callback: Callable[[Tick], None]):
        """Register tick callback."""
        self.tick_callbacks.append(callback)
        
    def start(self):
        """Start feed."""
        self.running = True
        self.feed.start()
        logger.info("Production feed started")
        
    def stop(self):
        """Stop feed."""
        self.running = False
        self.feed.stop()
        logger.info("Production feed stopped")
        
    def _on_tick(self, tick: Tick):
        """Process incoming tick."""
        # Store in buffer
        with self._lock:
            if tick.symbol not in self.price_buffer:
                self.price_buffer[tick.symbol] = []
                
            self.price_buffer[tick.symbol].append({
                'price': tick.price,
                'bid': tick.bid,
                'ask': tick.ask,
                'timestamp': tick.timestamp,
                'latency_ms': tick.latency_ms
            })
            
            # Trim buffer
            if len(self.price_buffer[tick.symbol]) > self.max_buffer_size:
                self.price_buffer[tick.symbol] = self.price_buffer[tick.symbol][-self.max_buffer_size:]
            
            self.ticks_received += 1
            self.last_tick_time = tick.timestamp
            self.avg_latency = tick.latency_ms
            
        # Forward to callbacks
        for cb in self.tick_callbacks:
            try:
                cb(tick)
            except Exception as e:
                logger.error(f"Callback error: {e}")
                
    def get_price_history(self, symbol: str, n: int = 100) -> List[dict]:
        """Get recent price history."""
        with self._lock:
            history = self.price_buffer.get(symbol, [])
            return history[-n:] if len(history) > n else history.copy()
            
    def get_latest_price(self, symbol: str) -> Optional[Tick]:
        """Get latest price."""
        return self.feed.get_best_price(symbol)
        
    def get_status(self) -> dict:
        """Get feed status."""
        return {
            'running': self.running,
            'ticks_received': self.ticks_received,
            'last_tick': self.last_tick_time,
            'avg_latency_ms': self.avg_latency,
            'symbols': list(self.price_buffer.keys()),
            'buffer_sizes': {s: len(b) for s, b in self.price_buffer.items()}
        }

# Global instance
production_feed = ProductionFeed()
