"""
Production-grade ultra-low latency trading agents.
Uses native Python WebSocket + 0.5s polling for competitive trading.
"""

import threading
import time
from datetime import datetime
from collections import deque
from typing import Dict, List, Optional
import statistics
import logging

from core.production_feed import production_feed
from core.ultra_rest_feed import Tick

logger = logging.getLogger(__name__)

class ProductionAgent:
    """
    Ultra-fast production trading agent.
    - 300ms latency from Coinbase
    - Sub-10ms decision time
    - Real-time P&L tracking
    """
    
    def __init__(self, name: str, symbol: str, strategy: str,
                 initial_balance: float = 10000.0):
        self.name = name
        self.symbol = symbol
        self.strategy = strategy
        self.balance = initial_balance
        self.initial_balance = initial_balance
        
        # Position tracking
        self.open_positions: List[Dict] = []
        self.trades: List[Dict] = []
        
        # High-speed price buffer
        self.price_buffer = deque(maxlen=5000)
        self.tick_count = 0
        
        # Performance
        self.total_pnl = 0.0
        self.winning_trades = 0
        self.losing_trades = 0
        self.peak_balance = initial_balance
        
        # Strategy
        self._setup_strategy()
        
        logger.info(f"ProductionAgent {name} initialized for {symbol}")
        
    def _setup_strategy(self):
        """Setup strategy parameters."""
        if self.strategy == 'kotegawa':
            self.ma_period = 500
            self.deviation_threshold = 0.003  # 0.3%
            self.risk_per_trade = 0.05
            self.max_positions = 2
        elif self.strategy == 'wynn':
            self.momentum_window = 200
            self.risk_per_trade = 0.03
            self.max_positions = 2
        elif self.strategy == 'scalper':
            self.spread_threshold = 0.001
            self.profit_target = 0.002
            self.stop_loss = 0.001
            self.risk_per_trade = 0.01
            self.max_positions = 3
            
    def start(self):
        """Start agent."""
        production_feed.register_callback(self._on_tick)
        logger.info(f"🚀 {self.name} started - listening for {self.symbol}")
        
    def stop(self):
        """Stop agent."""
        logger.info(f"⏹️  {self.name} stopped")
        
    def _on_tick(self, tick: Tick):
        """Handle tick."""
        if tick.symbol != self.symbol:
            return
            
        self.price_buffer.append({
            'price': tick.price,
            'bid': tick.bid,
            'ask': tick.ask,
            'timestamp': tick.timestamp
        })
        
        self.tick_count += 1
        
        # Analyze and trade
        signal = self._analyze()
        if signal:
            self._execute(signal)
            
    def _get_prices(self) -> List[float]:
        """Get price list."""
        return [p['price'] for p in self.price_buffer]
        
    def _analyze(self) -> Optional[Dict]:
        """Analyze market."""
        if len(self.price_buffer) < 100:
            return None
            
        if self.strategy == 'kotegawa':
            return self._analyze_kotegawa()
        elif self.strategy == 'wynn':
            return self._analyze_wynn()
        elif self.strategy == 'scalper':
            return self._analyze_scalper()
        return None
        
    def _analyze_kotegawa(self) -> Optional[Dict]:
        """Mean reversion."""
        prices = self._get_prices()
        current = prices[-1]
        
        if len(prices) < self.ma_period:
            return None
            
        sma = sum(prices[-self.ma_period:]) / self.ma_period
        atr = statistics.stdev(prices[-100:]) if len(prices) >= 100 else current * 0.01
        deviation = (current - sma) / sma
        
        # Entry
        if deviation <= -self.deviation_threshold and len(self.open_positions) == 0:
            return {
                'action': 'buy',
                'price': current,
                'reason': f'Mean reversion: {deviation*100:.2f}%',
                'stop_loss': current - (atr * 1.5),
                'take_profit': sma
            }
            
        # Exit
        for pos in self.open_positions[:]:
            if current >= pos['take_profit'] * 0.998:
                return {'action': 'sell', 'price': current, 'reason': 'Profit target', 'position': pos}
            elif current <= pos['stop_loss']:
                return {'action': 'sell', 'price': current, 'reason': 'Stop loss', 'position': pos}
                
        return None
        
    def _analyze_wynn(self) -> Optional[Dict]:
        """Momentum."""
        prices = self._get_prices()
        if len(prices) < self.momentum_window + 10:
            return None
            
        current = prices[-1]
        momentum = (current - prices[-self.momentum_window]) / prices[-self.momentum_window]
        atr = statistics.stdev(prices[-50:]) if len(prices) >= 50 else current * 0.01
        
        if momentum > 0.003 and len(self.open_positions) == 0:
            return {
                'action': 'buy',
                'price': current,
                'reason': f'Momentum: {momentum*100:.2f}%',
                'stop_loss': current - (atr * 2),
                'take_profit': current + (atr * 4)
            }
            
        for pos in self.open_positions[:]:
            if current >= pos['take_profit']:
                return {'action': 'sell', 'price': current, 'reason': 'Profit', 'position': pos}
            elif current <= pos['stop_loss']:
                return {'action': 'sell', 'price': current, 'reason': 'Stop', 'position': pos}
                
        return None
        
    def _analyze_scalper(self) -> Optional[Dict]:
        """Scalping."""
        if len(self.price_buffer) < 10:
            return None
            
        current = self.price_buffer[-1]
        price = current['price']
        bid = current['bid']
        ask = current['ask']
        spread = (ask - bid) / ((ask + bid) / 2)
        
        if spread < self.spread_threshold and len(self.open_positions) < self.max_positions:
            return {
                'action': 'buy',
                'price': bid,
                'reason': f'Tight spread: {spread*100:.3f}%',
                'stop_loss': bid * (1 - self.stop_loss),
                'take_profit': bid * (1 + self.profit_target)
            }
            
        for pos in self.open_positions[:]:
            if price >= pos['take_profit']:
                return {'action': 'sell', 'price': price, 'reason': 'Quick profit', 'position': pos}
            elif price <= pos['stop_loss']:
                return {'action': 'sell', 'price': price, 'reason': 'Stop', 'position': pos}
                
        return None
        
    def _execute(self, signal: Dict):
        """Execute signal."""
        if signal['action'] == 'buy':
            self._enter(signal)
        else:
            self._exit(signal)
            
    def _enter(self, signal: Dict):
        """Enter position."""
        if len(self.open_positions) >= self.max_positions:
            return
            
        price = signal['price']
        risk = self.balance * self.risk_per_trade
        stop_dist = price - signal.get('stop_loss', price * 0.98)
        
        if stop_dist <= 0:
            return
            
        size = risk / stop_dist
        
        position = {
            'entry_time': datetime.now(),
            'entry_price': price,
            'size': size,
            'stop_loss': signal.get('stop_loss'),
            'take_profit': signal.get('take_profit'),
            'reason': signal['reason']
        }
        
        self.open_positions.append(position)
        self.balance -= size * price * 0.0005
        
        logger.info(f"🔵 {self.name}: BUY {size:.4f} {self.symbol} @ ${price:,.2f} | {signal['reason']}")
        
    def _exit(self, signal: Dict):
        """Exit position."""
        pos = signal.get('position')
        if not pos:
            return
            
        exit_price = signal['price']
        entry_price = pos['entry_price']
        size = pos['size']
        
        pnl = size * (exit_price - entry_price) * 0.999
        self.balance += size * exit_price * 0.999
        self.total_pnl += pnl
        
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
            
        self.open_positions.remove(pos)
        
        emoji = "🟢" if pnl > 0 else "🔴"
        logger.info(f"{emoji} {self.name}: SELL @ ${exit_price:,.2f} | P&L: ${pnl:,.2f} ({signal['reason']})")
        
    def get_status(self) -> Dict:
        """Get status."""
        total = self.winning_trades + self.losing_trades
        return {
            'name': self.name,
            'balance': self.balance,
            'open_positions': len(self.open_positions),
            'total_trades': total,
            'win_rate': (self.winning_trades / total * 100) if total > 0 else 0,
            'total_pnl': self.total_pnl,
            'ticks_received': self.tick_count
        }

class ProductionManager:
    """Manager for production agents."""
    
    def __init__(self):
        self.agents: Dict[str, ProductionAgent] = {}
        
    def create(self, name: str, symbol: str, strategy: str, balance: float = 10000):
        """Create agent."""
        agent = ProductionAgent(name, symbol, strategy, balance)
        self.agents[name] = agent
        return agent
        
    def start_all(self):
        """Start all."""
        symbols = list(set(a.symbol for a in self.agents.values()))
        production_feed.subscribe(symbols)
        production_feed.start()
        
        for agent in self.agents.values():
            agent.start()
            
    def stop_all(self):
        """Stop all."""
        for agent in self.agents.values():
            agent.stop()
        production_feed.stop()
        
    def get_status(self) -> List[Dict]:
        """Get all status."""
        return [a.get_status() for a in self.agents.values()]

# Global
production_manager = ProductionManager()
