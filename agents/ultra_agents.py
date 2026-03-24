"""
Ultra-low latency trading agents using WebSocket data.
Sub-100ms decision making for competitive trading.
"""

import threading
import time
from datetime import datetime
from collections import deque
from typing import Dict, List, Optional, Callable
import statistics
import logging

from core.websocket_feed import multi_feed, Tick, OrderBook

logger = logging.getLogger(__name__)


class UltraAgent:
    """
    Ultra-fast trading agent with WebSocket tick data.
    Makes decisions in <10ms after price update.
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
        self.price_buffer = deque(maxlen=10000)  # Last 10k ticks
        self.tick_times = deque(maxlen=1000)  # Latency tracking
        
        # Performance
        self.total_pnl = 0.0
        self.winning_trades = 0
        self.losing_trades = 0
        self.peak_balance = initial_balance
        self.max_drawdown = 0.0
        
        # Strategy state
        self._setup_strategy()
        
        # Statistics
        self.last_decision_time = None
        self.avg_latency_ms = 0
        self.ticks_received = 0
        
    def _setup_strategy(self):
        """Setup strategy parameters."""
        if self.strategy == 'kotegawa':
            # Mean reversion - needs price history
            self.ma_period = 1000  # Last 1000 ticks (~20 min @ 50ms)
            self.deviation_threshold = 0.005  # 0.5% deviation
            self.risk_per_trade = 0.05
            self.max_positions = 2
            self.atr_lookback = 100
            
        elif self.strategy == 'wynn':
            # Momentum breakout
            self.momentum_window = 500  # 500 ticks
            self.volume_threshold = 1.5
            self.risk_per_trade = 0.03
            self.max_positions = 2
            
        elif self.strategy == 'scalper':
            # Micro scalping
            self.spread_threshold = 0.001  # 0.1% spread
            self.profit_target = 0.002  # 0.2%
            self.stop_loss = 0.001  # 0.1%
            self.risk_per_trade = 0.01
            self.max_positions = 5
            self.hold_time_max = 60  # 60 seconds max hold
            
        elif self.strategy == 'mm':
            # Market making
            self.spread_target = 0.002
            self.position_limit = 1.0
            self.risk_per_trade = 0.02
            
    def start(self):
        """Start receiving ticks."""
        multi_feed.register_callback(self._on_tick)
        logger.info(f"🚀 {self.name} started - listening for {self.symbol} ticks")
        
    def stop(self):
        """Stop agent."""
        # Callbacks can't be unregistered easily, just stop processing
        logger.info(f"⏹️  {self.name} stopped")
        
    def _on_tick(self, tick: Tick):
        """Handle incoming tick (called for every trade on any exchange)."""
        if tick.symbol != self.symbol:
            return
            
        start_time = time.time_ns()
        
        # Store tick
        self.price_buffer.append({
            'price': tick.price,
            'size': tick.size,
            'side': tick.side,
            'timestamp': tick.timestamp,
            'exchange': tick.exchange
        })
        
        self.ticks_received += 1
        
        # Analyze and trade
        signal = self._analyze()
        
        if signal:
            self._execute(signal)
            
        # Track latency
        latency_ms = (time.time_ns() - start_time) / 1_000_000
        self.tick_times.append(latency_ms)
        if len(self.tick_times) >= 100:
            self.avg_latency_ms = statistics.mean(self.tick_times)
        
        self.last_decision_time = datetime.now()
        
    def _get_prices(self) -> List[float]:
        """Get price list from buffer."""
        return [t['price'] for t in self.price_buffer]
        
    def _calculate_vwap(self, lookback: int = 100) -> Optional[float]:
        """Calculate VWAP from recent ticks."""
        if len(self.price_buffer) < lookback:
            return None
            
        recent = list(self.price_buffer)[-lookback:]
        pv_sum = sum(t['price'] * t['size'] for t in recent)
        v_sum = sum(t['size'] for t in recent)
        
        return pv_sum / v_sum if v_sum > 0 else None
        
    def _calculate_atr(self, period: int = 100) -> float:
        """Calculate ATR from tick data."""
        if len(self.price_buffer) < period + 1:
            return self.price_buffer[-1]['price'] * 0.01 if self.price_buffer else 100
            
        prices = self._get_prices()
        returns = [abs(prices[i] - prices[i-1]) for i in range(1, len(prices))]
        return statistics.mean(returns[-period:]) if returns else 100
        
    def _analyze(self) -> Optional[Dict]:
        """Analyze current market and return signal."""
        if len(self.price_buffer) < 100:
            return None  # Need more data
            
        if self.strategy == 'kotegawa':
            return self._analyze_kotegawa()
        elif self.strategy == 'wynn':
            return self._analyze_wynn()
        elif self.strategy == 'scalper':
            return self._analyze_scalper()
        elif self.strategy == 'mm':
            return self._analyze_market_maker()
            
        return None
        
    def _analyze_kotegawa(self) -> Optional[Dict]:
        """Mean reversion analysis on tick data."""
        prices = self._get_prices()
        current = prices[-1]
        
        # Calculate VWAP (instead of SMA)
        vwap = self._calculate_vwap(self.ma_period)
        if not vwap:
            return None
            
        atr = self._calculate_atr(self.atr_lookback)
        deviation = (current - vwap) / vwap
        
        # Entry: Price significantly below VWAP
        if deviation <= -self.deviation_threshold and len(self.open_positions) == 0:
            return {
                'action': 'buy',
                'price': current,
                'reason': f'VWAP deviation: {deviation*100:.2f}%',
                'stop_loss': current - (atr * 1.5),
                'take_profit': vwap,
                'size_pct': self.risk_per_trade
            }
            
        # Exit: Price back to VWAP
        for pos in self.open_positions[:]:
            if deviation >= -0.001:  # Within 0.1% of VWAP
                return {
                    'action': 'sell',
                    'price': current,
                    'reason': 'Returned to VWAP',
                    'position': pos
                }
            elif current <= pos.get('stop_loss', 0):
                return {
                    'action': 'sell',
                    'price': current,
                    'reason': 'Stop loss',
                    'position': pos
                }
                
        return None
        
    def _analyze_wynn(self) -> Optional[Dict]:
        """Momentum breakout analysis."""
        prices = self._get_prices()
        current = prices[-1]
        
        if len(prices) < self.momentum_window + 10:
            return None
            
        # Calculate momentum
        old_price = prices[-self.momentum_window]
        momentum = (current - old_price) / old_price
        
        # Calculate volume surge
        recent_volume = sum(t['size'] for t in list(self.price_buffer)[-50:])
        older_volume = sum(t['size'] for t in list(self.price_buffer)[-100:-50])
        volume_ratio = recent_volume / older_volume if older_volume > 0 else 1
        
        atr = self._calculate_atr(50)
        
        # Entry: Strong momentum + volume
        if momentum > 0.005 and volume_ratio > self.volume_threshold and len(self.open_positions) == 0:
            return {
                'action': 'buy',
                'price': current,
                'reason': f'Momentum: {momentum*100:.2f}%, Vol: {volume_ratio:.1f}x',
                'stop_loss': current - (atr * 2),
                'take_profit': current + (atr * 4),
                'size_pct': self.risk_per_trade
            }
            
        # Exit
        for pos in self.open_positions[:]:
            if current <= pos.get('stop_loss', 0):
                return {'action': 'sell', 'price': current, 'reason': 'Stop loss', 'position': pos}
            elif current >= pos.get('take_profit', float('inf')):
                return {'action': 'sell', 'price': current, 'reason': 'Take profit', 'position': pos}
                
        return None
        
    def _analyze_scalper(self) -> Optional[Dict]:
        """Micro scalping on spread."""
        # Get order book for spread
        book = multi_feed.get_order_book(self.symbol, 'Coinbase')
        if not book or not book.bids or not book.asks:
            return None
            
        best_bid = book.bids[0].price
        best_ask = book.asks[0].price
        spread = (best_ask - best_bid) / ((best_ask + best_bid) / 2)
        
        current = self.price_buffer[-1]['price']
        
        # Entry: When spread is tight
        if spread < self.spread_threshold and len(self.open_positions) < self.max_positions:
            # Buy at bid, sell quickly
            return {
                'action': 'buy',
                'price': best_bid,
                'reason': f'Spread: {spread*100:.3f}%',
                'stop_loss': best_bid * (1 - self.stop_loss),
                'take_profit': best_bid * (1 + self.profit_target),
                'size_pct': self.risk_per_trade,
                'entry_time': datetime.now()
            }
            
        # Exit: Quick profit or time out
        for pos in self.open_positions[:]:
            hold_time = (datetime.now() - pos['entry_time']).total_seconds()
            
            if current >= pos['take_profit']:
                return {'action': 'sell', 'price': current, 'reason': 'Quick profit', 'position': pos}
            elif current <= pos['stop_loss']:
                return {'action': 'sell', 'price': current, 'reason': 'Stop hit', 'position': pos}
            elif hold_time > self.hold_time_max:
                return {'action': 'sell', 'price': current, 'reason': 'Time exit', 'position': pos}
                
        return None
        
    def _analyze_market_maker(self) -> Optional[Dict]:
        """Market making strategy."""
        # Simple implementation - bid/ask around mid
        book = multi_feed.get_order_book(self.symbol, 'Coinbase')
        if not book or not book.bids or not book.asks:
            return None
            
        mid = (book.bids[0].price + book.asks[0].price) / 2
        
        # Quote slightly better than market
        # In real implementation, would place limit orders
        return None
        
    def _execute(self, signal: Dict):
        """Execute trading signal instantly."""
        if signal['action'] == 'buy':
            self._enter_position(signal)
        elif signal['action'] == 'sell':
            self._exit_position(signal)
            
    def _enter_position(self, signal: Dict):
        """Enter a position."""
        if len(self.open_positions) >= self.max_positions:
            return
            
        price = signal['price']
        risk_amount = self.balance * signal['size_pct']
        stop_distance = price - signal.get('stop_loss', price * 0.98)
        
        if stop_distance <= 0:
            return
            
        position_size = risk_amount / stop_distance
        
        position = {
            'entry_time': datetime.now(),
            'entry_price': price,
            'size': position_size,
            'stop_loss': signal.get('stop_loss'),
            'take_profit': signal.get('take_profit'),
            'reason': signal['reason']
        }
        
        self.open_positions.append(position)
        self.balance -= position_size * price * 0.0005  # 5bps taker fee
        
        logger.info(f"🔵 {self.name}: BUY {self.symbol} {position_size:.4f} @ ${price:,.2f} | {signal['reason']}")
        
    def _exit_position(self, signal: Dict):
        """Exit a position."""
        position = signal.get('position')
        if not position:
            return
            
        exit_price = signal['price']
        entry_price = position['entry_price']
        size = position['size']
        
        pnl = size * (exit_price - entry_price)
        pnl -= size * exit_price * 0.001  # Fees
        
        self.balance += size * exit_price * 0.999
        self.total_pnl += pnl
        
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
            
        self.open_positions.remove(position)
        
        emoji = "🟢" if pnl > 0 else "🔴"
        logger.info(f"{emoji} {self.name}: SELL {self.symbol} @ ${exit_price:,.2f} | P&L: ${pnl:,.2f} ({signal['reason']})")
        
    def get_status(self) -> Dict:
        """Get current agent status."""
        total_trades = self.winning_trades + self.losing_trades
        win_rate = self.winning_trades / total_trades * 100 if total_trades > 0 else 0
        
        # Calculate unrealized P&L
        unrealized = 0
        if self.open_positions and self.price_buffer:
            current = self.price_buffer[-1]['price']
            for pos in self.open_positions:
                unrealized += pos['size'] * (current - pos['entry_price'])
                
        return {
            'name': self.name,
            'symbol': self.symbol,
            'strategy': self.strategy,
            'balance': self.balance,
            'unrealized_pnl': unrealized,
            'total_pnl': self.total_pnl,
            'open_positions': len(self.open_positions),
            'total_trades': total_trades,
            'win_rate': win_rate,
            'avg_latency_ms': self.avg_latency_ms,
            'ticks_received': self.ticks_received
        }


class UltraTradingManager:
    """Manager for ultra-low latency agents."""
    
    def __init__(self):
        self.agents: Dict[str, UltraAgent] = {}
        self.running = False
        
    def create_agent(self, name: str, symbol: str, strategy: str,
                     initial_balance: float = 10000.0) -> UltraAgent:
        """Create and start a new agent."""
        agent = UltraAgent(name, symbol, strategy, initial_balance)
        self.agents[name] = agent
        return agent
        
    def start_all(self):
        """Start all agents."""
        self.running = True
        symbols = list(set(a.symbol for a in self.agents.values()))
        
        # Start multi-feed
        multi_feed.start(symbols)
        
        # Start agents
        for agent in self.agents.values():
            agent.start()
            
        logger.info(f"🚀 Ultra-trading started: {len(self.agents)} agents, {len(symbols)} symbols")
        
    def stop_all(self):
        """Stop all agents."""
        self.running = False
        for agent in self.agents.values():
            agent.stop()
        multi_feed.stop()
        
    def get_status(self) -> List[Dict]:
        """Get status for all agents."""
        return [agent.get_status() for agent in self.agents.values()]


# Global manager
ultra_manager = UltraTradingManager()
