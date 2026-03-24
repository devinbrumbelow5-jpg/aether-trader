"""
Live Trading Agents - Real-time paper trading with Coinbase data.
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
import logging

from core.realtime_data import coinbase_feed, price_aggregator, PriceUpdate
from strategies.indicators import indicators
from agents.trading_agents import BaseTradingAgent, AgentConfig
from analysis.backtest_engine import Trade

logger = logging.getLogger(__name__)


class LiveTradingAgent:
    """
    Real-time trading agent using live Coinbase data.
    Makes decisions on every price update.
    """
    
    def __init__(self, name: str, symbol: str, strategy: str, 
                 initial_balance: float = 10000.0):
        self.name = name
        self.symbol = symbol
        self.strategy = strategy
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.open_positions: List[Dict] = []
        self.trades: List[Trade] = []
        self.price_history: List[PriceUpdate] = []
        self.max_history = 1000  # Keep last 1000 prices
        
        # Performance tracking
        self.total_pnl = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.peak_balance = initial_balance
        self.max_drawdown = 0
        
        # Strategy parameters
        self._setup_strategy()
        
        # Callback registration
        self._callback = None
        
        logger.info(f"LiveAgent {name} initialized for {symbol}")
    
    def _setup_strategy(self):
        """Setup strategy-specific parameters."""
        if self.strategy == 'kotegawa':
            self.ma_period = 25
            self.deviation_threshold = 0.20
            self.risk_per_trade = 0.05
            self.max_positions = 3
        elif self.strategy == 'wynn':
            self.momentum_period = 20
            self.volume_multiplier = 1.5
            self.risk_per_trade = 0.03
            self.max_positions = 2
        elif self.strategy == 'rotter':
            self.risk_per_trade = 0.01
            self.max_positions = 5
        else:
            self.risk_per_trade = 0.02
            self.max_positions = 1
    
    def start(self):
        """Start live trading."""
        self._callback = self._on_price_update
        coinbase_feed.register_callback(self._callback)
        
        # Ensure symbol is in feed
        coinbase_feed.add_symbols([self.symbol])
        
        logger.info(f"LiveAgent {self.name} started")
    
    def stop(self):
        """Stop live trading."""
        if self._callback:
            coinbase_feed.unregister_callback(self._callback)
        logger.info(f"LiveAgent {self.name} stopped")
    
    def _on_price_update(self, update: PriceUpdate):
        """Handle price update."""
        if update.symbol != self.symbol:
            return
        
        # Store price
        self.price_history.append(update)
        if len(self.price_history) > self.max_history:
            self.price_history.pop(0)
        
        # Check for signals
        signal = self._analyze()
        
        if signal:
            self._execute(signal)
        
        # Update equity
        self._update_equity(update)
    
    def _get_price_data(self) -> List[float]:
        """Get closing prices from history."""
        return [p.price for p in self.price_history]
    
    def _analyze(self) -> Optional[Dict]:
        """Analyze current market conditions."""
        if len(self.price_history) < 50:
            return None  # Need more data
        
        prices = self._get_price_data()
        current_price = prices[-1]
        
        if self.strategy == 'kotegawa':
            return self._analyze_kotegawa(prices, current_price)
        elif self.strategy == 'wynn':
            return self._analyze_wynn(prices, current_price)
        elif self.strategy == 'rotter':
            return self._analyze_rotter(prices, current_price)
        
        return None
    
    def _analyze_kotegawa(self, prices: List[float], current: float) -> Optional[Dict]:
        """Kotegawa mean reversion analysis."""
        # Calculate SMA
        sma = sum(prices[-self.ma_period:]) / self.ma_period
        
        # Calculate ATR (simplified)
        if len(prices) >= 15:
            recent = prices[-15:]
            atr = sum([max(recent[i] - recent[i-1], recent[i-1] - recent[i], 
                          abs(recent[i] - recent[i-1])) for i in range(1, len(recent))]) / 14
        else:
            atr = current * 0.02
        
        deviation = (current - sma) / sma
        
        # Entry: Price significantly below SMA
        if deviation <= -self.deviation_threshold and len(self.open_positions) == 0:
            return {
                'action': 'buy',
                'price': current,
                'reason': f'Price {abs(deviation)*100:.1f}% below SMA',
                'stop_loss': current - (1.5 * atr),
                'take_profit': sma
            }
        
        # Exit: Price near SMA
        for pos in self.open_positions[:]:
            if deviation >= -0.02:
                return {
                    'action': 'sell',
                    'price': current,
                    'reason': 'Price returned to SMA',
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
    
    def _analyze_wynn(self, prices: List[float], current: float) -> Optional[Dict]:
        """Wynn momentum breakout analysis."""
        # Calculate momentum (20-period ROC)
        if len(prices) >= self.momentum_period + 1:
            momentum = (current - prices[-self.momentum_period-1]) / prices[-self.momentum_period-1] * 100
        else:
            momentum = 0
        
        # Calculate ATR
        atr = current * 0.015
        
        # Breakout high
        breakout_high = max(prices[-self.momentum_period:-1]) if len(prices) >= self.momentum_period + 1 else current
        
        # Entry: Breakout
        if current > breakout_high and len(self.open_positions) == 0:
            return {
                'action': 'buy',
                'price': current,
                'reason': 'Momentum breakout',
                'stop_loss': current - (atr * 2),
                'take_profit': current + (atr * 4)
            }
        
        # Exit
        for pos in self.open_positions[:]:
            if current <= pos.get('stop_loss', 0):
                return {'action': 'sell', 'price': current, 'reason': 'Stop loss', 'position': pos}
            elif current >= pos.get('take_profit', float('inf')):
                return {'action': 'sell', 'price': current, 'reason': 'Take profit', 'position': pos}
        
        return None
    
    def _analyze_rotter(self, prices: List[float], current: float) -> Optional[Dict]:
        """Rotter scalping analysis."""
        # Quick scalps - requires more granular data
        sma_10 = sum(prices[-10:]) / 10
        atr = current * 0.01
        
        distance = abs(current - sma_10) / sma_10
        
        # Entry: Near SMA
        if distance < 0.005 and len(self.open_positions) < self.max_positions:
            return {
                'action': 'buy',
                'price': current,
                'reason': 'Scalp setup',
                'stop_loss': current - (atr * 0.5),
                'take_profit': current + (atr * 1.0)
            }
        
        # Exit: Quick profit or loss
        for pos in self.open_positions[:]:
            if current <= pos.get('stop_loss', 0):
                return {'action': 'sell', 'price': current, 'reason': 'Stop loss', 'position': pos}
            elif current >= pos.get('take_profit', float('inf')):
                return {'action': 'sell', 'price': current, 'reason': 'Take profit', 'position': pos}
        
        return None
    
    def _execute(self, signal: Dict):
        """Execute trading signal."""
        if signal['action'] == 'buy':
            self._enter_position(signal)
        elif signal['action'] == 'sell':
            self._exit_position(signal)
    
    def _enter_position(self, signal: Dict):
        """Enter a position."""
        if len(self.open_positions) >= self.max_positions:
            return
        
        price = signal['price']
        risk_amount = self.balance * self.risk_per_trade
        stop_distance = price - signal.get('stop_loss', price * 0.98)
        
        if stop_distance <= 0:
            return
        
        position_size = risk_amount / stop_distance
        
        position = {
            'entry_time': datetime.now(),
            'entry_price': price,
            'size': position_size,
            'stop_loss': signal.get('stop_loss', price * 0.98),
            'take_profit': signal.get('take_profit', price * 1.05)
        }
        
        self.open_positions.append(position)
        self.balance -= position_size * price * 0.001  # Commission
        
        trade = Trade(
            entry_time=datetime.now(),
            exit_time=None,
            symbol=self.symbol,
            side='long',
            entry_price=price,
            exit_price=None,
            quantity=position_size
        )
        self.trades.append(trade)
        
        logger.info(f"🔵 {self.name}: BUY {self.symbol} @ ${price:,.2f} | Size: {position_size:.4f}")
    
    def _exit_position(self, signal: Dict):
        """Exit a position."""
        position = signal.get('position')
        if not position:
            return
        
        exit_price = signal['price']
        entry_price = position['entry_price']
        size = position['size']
        
        pnl = size * (exit_price - entry_price) * 0.998  # After commission
        pnl_pct = ((exit_price - entry_price) / entry_price) * 100
        
        self.balance += size * exit_price * 0.998
        self.total_pnl += pnl
        
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
        
        self.open_positions.remove(position)
        
        # Update trade record
        if self.trades:
            self.trades[-1].exit_time = datetime.now()
            self.trades[-1].exit_price = exit_price
            self.trades[-1].pnl = pnl
            self.trades[-1].pnl_percent = pnl_pct
        
        emoji = "🟢" if pnl > 0 else "🔴"
        logger.info(f"{emoji} {self.name}: SELL {self.symbol} @ ${exit_price:,.2f} | P&L: ${pnl:,.2f} ({signal['reason']})")
    
    def _update_equity(self, update: PriceUpdate):
        """Update equity and drawdown."""
        current_equity = self.balance
        
        for pos in self.open_positions:
            unrealized = pos['size'] * (update.price - pos['entry_price'])
            current_equity += pos['size'] * update.price
        
        if current_equity > self.peak_balance:
            self.peak_balance = current_equity
        
        drawdown = (self.peak_balance - current_equity) / self.peak_balance
        if drawdown > self.max_drawdown:
            self.max_drawdown = drawdown
    
    def get_status(self) -> Dict:
        """Get current agent status."""
        total_trades = self.winning_trades + self.losing_trades
        win_rate = self.winning_trades / total_trades if total_trades > 0 else 0
        
        unrealized = 0
        if self.open_positions and self.price_history:
            current = self.price_history[-1].price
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
            'win_rate': win_rate * 100,
            'max_drawdown': self.max_drawdown * 100
        }


class LiveTradingManager:
    """Manager for multiple live trading agents."""
    
    def __init__(self):
        self.agents: Dict[str, LiveTradingAgent] = {}
        self.running = False
    
    def create_agent(self, name: str, symbol: str, strategy: str,
                     initial_balance: float = 10000.0) -> LiveTradingAgent:
        """Create and start a new agent."""
        agent = LiveTradingAgent(name, symbol, strategy, initial_balance)
        self.agents[name] = agent
        return agent
    
    def start_agent(self, name: str):
        """Start an agent."""
        if name in self.agents:
            self.agents[name].start()
    
    def stop_agent(self, name: str):
        """Stop an agent."""
        if name in self.agents:
            self.agents[name].stop()
    
    def start_all(self):
        """Start all agents."""
        self.running = True
        for agent in self.agents.values():
            agent.start()
        
        # Start the feed if not already running
        symbols = [a.symbol for a in self.agents.values()]
        coinbase_feed.start(list(set(symbols)))
    
    def stop_all(self):
        """Stop all agents."""
        self.running = False
        for agent in self.agents.values():
            agent.stop()
        coinbase_feed.stop()
    
    def get_all_status(self) -> List[Dict]:
        """Get status for all agents."""
        return [agent.get_status() for agent in self.agents.values()]


# Global manager
live_manager = LiveTradingManager()
