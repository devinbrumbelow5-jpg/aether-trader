"""
AI Trading Agents implementing strategies from top traders.
- Takashi Kotegawa: Mean reversion strategy
- James Wynn: Momentum breakout strategy
- Paul Rotter: Scalping strategy
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

from core.database import db
from core.data_fetcher import data_fetcher
from strategies.indicators import indicators
from strategies.builder import strategy_builder, StrategyConfig
from analysis.backtest_engine import BacktestResult, Trade

logger = logging.getLogger(__name__)


class AgentStatus(Enum):
    """Trading agent status."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"


@dataclass
class AgentConfig:
    """AI Agent configuration."""
    name: str
    strategy_type: str
    symbol: str
    timeframe: str
    initial_balance: float
    risk_per_trade: float
    max_positions: int
    parameters: Dict[str, Any]


class BaseTradingAgent:
    """Base class for all trading agents."""
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self.status = AgentStatus.IDLE
        self.balance = config.initial_balance
        self.trades: List[Trade] = []
        self.open_positions: List[Dict] = []
        self.trade_count = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_pnl = 0
        self.equity_curve: List[float] = []
        self.max_drawdown = 0
        self.peak_balance = config.initial_balance
        
        logger.info(f"Agent {config.name} initialized with ${config.initial_balance:,.2f}")
    
    def update_equity(self):
        """Update equity curve and drawdown."""
        current_equity = self.balance
        for pos in self.open_positions:
            # Calculate unrealized P&L
            unrealized = pos.get('unrealized_pnl', 0)
            current_equity += unrealized
        
        self.equity_curve.append(current_equity)
        
        if current_equity > self.peak_balance:
            self.peak_balance = current_equity
        
        drawdown = (self.peak_balance - current_equity) / self.peak_balance
        if drawdown > self.max_drawdown:
            self.max_drawdown = drawdown
    
    def calculate_win_rate(self) -> float:
        """Calculate current win rate."""
        total = self.winning_trades + self.losing_trades
        return self.winning_trades / total if total > 0 else 0
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get agent performance summary."""
        return {
            'agent_name': self.config.name,
            'strategy_type': self.config.strategy_type,
            'total_trades': self.trade_count,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': self.calculate_win_rate(),
            'total_pnl': self.total_pnl,
            'current_balance': self.balance,
            'return_pct': ((self.balance / self.config.initial_balance) - 1) * 100,
            'max_drawdown': self.max_drawdown * 100,
            'avg_trade_pnl': self.total_pnl / self.trade_count if self.trade_count > 0 else 0,
        }
    
    def save_performance(self):
        """Save agent performance to database."""
        performance = self.get_performance_summary()
        performance['initial_balance'] = self.config.initial_balance
        performance['status'] = self.status.value
        db.save_agent_performance(performance)
        logger.info(f"Performance saved for {self.config.name}")


class KotegawaMeanReversionAgent(BaseTradingAgent):
    """
    Takashi Kotegawa's Mean Reversion Strategy.
    
    Strategy: Buy when price is 20% below 25-day SMA.
    Exit when price returns to SMA or reaches stop loss.
    Known as the "J-Com strategy" from the famous $100M trade.
    """
    
    def __init__(self, symbol: str, timeframe: str = '1d',
                 initial_balance: float = 10000.0,
                 deviation_threshold: float = 0.20,
                 ma_period: int = 25):
        config = AgentConfig(
            name=f"Kotegawa_{symbol}",
            strategy_type="mean_reversion_kotegawa",
            symbol=symbol,
            timeframe=timeframe,
            initial_balance=initial_balance,
            risk_per_trade=0.05,  # 5% risk per trade
            max_positions=3,
            parameters={
                'ma_period': ma_period,
                'deviation_threshold': deviation_threshold,
                'take_profit_ma': True,
                'stop_loss_multiplier': 1.5
            }
        )
        super().__init__(config)
        self.deviation_threshold = deviation_threshold
        self.ma_period = ma_period
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Analyze market data for mean reversion signals."""
        if len(data) < self.ma_period + 5:
            return {'signal': 'hold', 'reason': 'insufficient_data'}
        
        # Calculate indicators
        data['sma'] = indicators.sma(data['close'], self.ma_period)
        data['atr'] = indicators.atr(data['high'], data['low'], data['close'], 14)
        
        current = data.iloc[-1]
        price = current['close']
        sma = current['sma']
        atr = current['atr']
        
        if pd.isna(sma) or pd.isna(atr):
            return {'signal': 'hold', 'reason': 'no_data'}
        
        # Calculate deviation from SMA
        deviation = (price - sma) / sma
        
        signal_data = {
            'signal': 'hold',
            'price': price,
            'sma': sma,
            'deviation': deviation,
            'deviation_pct': deviation * 100,
            'atr': atr
        }
        
        # Entry signal: price significantly below SMA
        if deviation <= -self.deviation_threshold and len(self.open_positions) == 0:
            signal_data['signal'] = 'buy'
            signal_data['reason'] = f'Price {abs(deviation)*100:.1f}% below SMA'
            signal_data['stop_loss'] = price - (1.5 * atr)
            signal_data['take_profit'] = sma
        
        # Exit signal: price near or above SMA
        for pos in self.open_positions:
            if deviation >= -0.02:  # Within 2% of SMA
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Price returned to SMA'
                signal_data['position'] = pos
                break
            elif price <= pos.get('stop_loss', 0):
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Stop loss triggered'
                signal_data['position'] = pos
                break
        
        return signal_data
    
    def execute_signal(self, signal: Dict[str, Any]):
        """Execute trading signal."""
        if signal['signal'] == 'buy':
            self._enter_position(signal)
        elif signal['signal'] == 'sell':
            self._exit_position(signal)
    
    def _enter_position(self, signal: Dict[str, Any]):
        """Enter a long position."""
        if len(self.open_positions) >= self.config.max_positions:
            return
        
        price = signal['price']
        risk_amount = self.balance * self.config.risk_per_trade
        stop_distance = price - signal['stop_loss']
        
        if stop_distance <= 0:
            return
        
        position_size = risk_amount / stop_distance
        
        position = {
            'entry_time': datetime.now(),
            'entry_price': price,
            'size': position_size,
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'risk_amount': risk_amount,
            'unrealized_pnl': 0
        }
        
        self.open_positions.append(position)
        self.balance -= position_size * price * 0.001  # Commission
        
        trade = Trade(
            entry_time=datetime.now(),
            exit_time=None,
            symbol=self.config.symbol,
            side='long',
            entry_price=price,
            exit_price=None,
            quantity=position_size
        )
        self.trades.append(trade)
        
        logger.info(f"Kotegawa: Entered LONG at ${price:.2f}, Size: {position_size:.4f}")
    
    def _exit_position(self, signal: Dict[str, Any]):
        """Exit a position."""
        position = signal.get('position')
        if not position:
            return
        
        exit_price = signal['price']
        entry_price = position['entry_price']
        size = position['size']
        
        pnl = size * (exit_price - entry_price) * 0.998  # After commission
        pnl_percent = ((exit_price - entry_price) / entry_price) * 100
        
        self.balance += size * exit_price * 0.998
        self.total_pnl += pnl
        
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
        
        self.trade_count += 1
        self.open_positions.remove(position)
        
        # Update last trade
        if self.trades:
            self.trades[-1].exit_time = datetime.now()
            self.trades[-1].exit_price = exit_price
            self.trades[-1].pnl = pnl
            self.trades[-1].pnl_percent = pnl_percent
            self.trades[-1].exit_reason = signal['reason']
        
        logger.info(f"Kotegawa: Exited at ${exit_price:.2f}, P&L: ${pnl:.2f} ({signal['reason']})")
    
    def run_backtest(self, data: pd.DataFrame) -> BacktestResult:
        """Run backtest on historical data."""
        result = BacktestResult()
        self.balance = self.config.initial_balance
        self.trades = []
        self.open_positions = []
        
        for i in range(self.ma_period + 10, len(data)):
            window = data.iloc[:i+1]
            signal = self.analyze(window)
            self.execute_signal(signal)
            self.update_equity()
        
        # Close any open positions
        if self.open_positions:
            final_price = data['close'].iloc[-1]
            for pos in self.open_positions:
                pnl = pos['size'] * (final_price - pos['entry_price'])
                self.total_pnl += pnl
                self.trades[-1].exit_time = data.index[-1]
                self.trades[-1].exit_price = final_price
                self.trades[-1].pnl = pnl
            
            self.open_positions = []
        
        result.trades = self.trades
        result.equity_curve = self.equity_curve
        result.calculate_metrics(self.config.initial_balance)
        
        return result


class WynnMomentumAgent(BaseTradingAgent):
    """
    James Wynn's Momentum Breakout Strategy.
    
    Strategy: Buy on momentum breakout with volume confirmation.
    Uses volume-weighted momentum and trend confirmation.
    """
    
    def __init__(self, symbol: str, timeframe: str = '1h',
                 initial_balance: float = 10000.0,
                 momentum_period: int = 20,
                 volume_multiplier: float = 1.5):
        config = AgentConfig(
            name=f"Wynn_{symbol}",
            strategy_type="momentum_breakout",
            symbol=symbol,
            timeframe=timeframe,
            initial_balance=initial_balance,
            risk_per_trade=0.03,
            max_positions=2,
            parameters={
                'momentum_period': momentum_period,
                'volume_multiplier': volume_multiplier,
                'atr_multiplier': 3.0
            }
        )
        super().__init__(config)
        self.momentum_period = momentum_period
        self.volume_multiplier = volume_multiplier
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Analyze for momentum breakout."""
        if len(data) < self.momentum_period + 5:
            return {'signal': 'hold'}
        
        # Calculate indicators
        data['sma_20'] = indicators.sma(data['close'], 20)
        data['atr'] = indicators.atr(data['high'], data['low'], data['close'], 14)
        data['volume_sma'] = indicators.sma(data['volume'], 20)
        
        # Calculate momentum (rate of change)
        data['momentum'] = data['close'].pct_change(self.momentum_period) * 100
        
        current = data.iloc[-1]
        prev = data.iloc[-2]
        
        price = current['close']
        atr = current['atr']
        volume_ratio = current['volume'] / current['volume_sma'] if current['volume_sma'] > 0 else 1
        
        signal_data = {
            'signal': 'hold',
            'price': price,
            'volume_ratio': volume_ratio,
            'momentum': current['momentum'],
            'atr': atr
        }
        
        # Breakout conditions
        breakout_high = data['high'].iloc[-self.momentum_period:-1].max()
        
        if (price > breakout_high and 
            volume_ratio >= self.volume_multiplier and
            len(self.open_positions) == 0):
            signal_data['signal'] = 'buy'
            signal_data['reason'] = 'Momentum breakout with volume'
            signal_data['stop_loss'] = price - (atr * 2)
            signal_data['take_profit'] = price + (atr * 4)
        
        # Exit conditions
        for pos in self.open_positions:
            if price <= pos.get('stop_loss', 0):
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Stop loss'
                signal_data['position'] = pos
            elif price >= pos.get('take_profit', float('inf')):
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Take profit'
                signal_data['position'] = pos
            elif price < data['sma_20'].iloc[-1]:
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Below SMA - trend change'
                signal_data['position'] = pos
        
        return signal_data
    
    def execute_signal(self, signal: Dict[str, Any]):
        """Execute trading signal."""
        if signal['signal'] == 'buy':
            self._enter_position(signal)
        elif signal['signal'] == 'sell':
            self._exit_position(signal)
    
    def _enter_position(self, signal: Dict[str, Any]):
        """Enter position on breakout."""
        if len(self.open_positions) >= self.config.max_positions:
            return
        
        price = signal['price']
        risk_amount = self.balance * self.config.risk_per_trade
        stop_distance = price - signal['stop_loss']
        
        if stop_distance <= 0:
            return
        
        position_size = risk_amount / stop_distance
        
        position = {
            'entry_time': datetime.now(),
            'entry_price': price,
            'size': position_size,
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'unrealized_pnl': 0
        }
        
        self.open_positions.append(position)
        self.balance -= position_size * price * 0.001
        
        trade = Trade(
            entry_time=datetime.now(),
            exit_time=None,
            symbol=self.config.symbol,
            side='long',
            entry_price=price,
            exit_price=None,
            quantity=position_size
        )
        self.trades.append(trade)
        
        logger.info(f"Wynn: Breakout LONG at ${price:.2f}, Volume: {signal['volume_ratio']:.1f}x")
    
    def _exit_position(self, signal: Dict[str, Any]):
        """Exit position."""
        position = signal.get('position')
        if not position:
            return
        
        exit_price = signal['price']
        entry_price = position['entry_price']
        size = position['size']
        
        pnl = size * (exit_price - entry_price) * 0.998
        pnl_percent = ((exit_price - entry_price) / entry_price) * 100
        
        self.balance += size * exit_price * 0.998
        self.total_pnl += pnl
        
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
        
        self.trade_count += 1
        self.open_positions.remove(position)
        
        if self.trades:
            self.trades[-1].exit_time = datetime.now()
            self.trades[-1].exit_price = exit_price
            self.trades[-1].pnl = pnl
            self.trades[-1].pnl_percent = pnl_percent
            self.trades[-1].exit_reason = signal['reason']
        
        logger.info(f"Wynn: Exited at ${exit_price:.2f}, P&L: ${pnl:.2f}")
    
    def run_backtest(self, data: pd.DataFrame) -> BacktestResult:
        """Run backtest."""
        result = BacktestResult()
        self.balance = self.config.initial_balance
        self.trades = []
        self.open_positions = []
        
        for i in range(self.momentum_period + 10, len(data)):
            window = data.iloc[:i+1]
            signal = self.analyze(window)
            self.execute_signal(signal)
            self.update_equity()
        
        if self.open_positions:
            final_price = data['close'].iloc[-1]
            for pos in self.open_positions:
                pnl = pos['size'] * (final_price - pos['entry_price'])
                self.total_pnl += pnl
            self.open_positions = []
        
        result.trades = self.trades
        result.equity_curve = self.equity_curve
        result.calculate_metrics(self.config.initial_balance)
        
        return result


class RotterScalpingAgent(BaseTradingAgent):
    """
    Paul Rotter's Scalping Strategy.
    
    Strategy: Quick scalps on order flow and price action.
    Uses tight stops and quick profits.
    """
    
    def __init__(self, symbol: str, timeframe: str = '5m',
                 initial_balance: float = 10000.0):
        config = AgentConfig(
            name=f"Rotter_{symbol}",
            strategy_type="scalping",
            symbol=symbol,
            timeframe=timeframe,
            initial_balance=initial_balance,
            risk_per_trade=0.01,  # 1% risk per trade
            max_positions=5,
            parameters={
                'atr_period': 10,
                'profit_target_atr': 1.0,
                'stop_loss_atr': 0.5,
                'min_volume_ratio': 1.2
            }
        )
        super().__init__(config)
    
    def analyze(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Analyze for scalping opportunities."""
        if len(data) < 20:
            return {'signal': 'hold'}
        
        # Calculate indicators
        data['sma_10'] = indicators.sma(data['close'], 10)
        data['atr'] = indicators.atr(data['high'], data['low'], data['close'], 10)
        data['volume_sma'] = indicators.sma(data['volume'], 10)
        
        current = data.iloc[-1]
        prev = data.iloc[-2]
        
        price = current['close']
        atr = current['atr']
        volume_ratio = current['volume'] / current['volume_sma'] if current['volume_sma'] > 0 else 1
        
        signal_data = {
            'signal': 'hold',
            'price': price,
            'atr': atr,
            'volume_ratio': volume_ratio
        }
        
        # Entry: Price pullback to SMA with volume
        sma_distance = abs(price - current['sma_10']) / current['sma_10']
        
        if (sma_distance < 0.005 and  # Within 0.5% of SMA
            volume_ratio >= 1.2 and
            len(self.open_positions) < self.config.max_positions):
            
            signal_data['signal'] = 'buy'
            signal_data['reason'] = 'Scalp - price at SMA'
            signal_data['stop_loss'] = price - (atr * 0.5)
            signal_data['take_profit'] = price + (atr * 1.0)
        
        # Exit conditions - quick scalps
        for pos in self.open_positions:
            if price <= pos.get('stop_loss', 0):
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Stop loss'
                signal_data['position'] = pos
            elif price >= pos.get('take_profit', float('inf')):
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Take profit'
                signal_data['position'] = pos
            # Time-based exit if held too long
            elif (datetime.now() - pos['entry_time']).seconds > 300:  # 5 min max
                signal_data['signal'] = 'sell'
                signal_data['reason'] = 'Time exit'
                signal_data['position'] = pos
        
        return signal_data
    
    def execute_signal(self, signal: Dict[str, Any]):
        """Execute scalping signal."""
        if signal['signal'] == 'buy':
            self._enter_position(signal)
        elif signal['signal'] == 'sell':
            self._exit_position(signal)
    
    def _enter_position(self, signal: Dict[str, Any]):
        """Enter scalp position."""
        if len(self.open_positions) >= self.config.max_positions:
            return
        
        price = signal['price']
        risk_amount = self.balance * self.config.risk_per_trade
        stop_distance = price - signal['stop_loss']
        
        if stop_distance <= 0:
            return
        
        position_size = risk_amount / stop_distance
        
        position = {
            'entry_time': datetime.now(),
            'entry_price': price,
            'size': position_size,
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'unrealized_pnl': 0
        }
        
        self.open_positions.append(position)
        self.balance -= position_size * price * 0.001
        
        trade = Trade(
            entry_time=datetime.now(),
            exit_time=None,
            symbol=self.config.symbol,
            side='long',
            entry_price=price,
            exit_price=None,
            quantity=position_size
        )
        self.trades.append(trade)
        
        logger.info(f"Rotter: Scalp LONG at ${price:.2f}, SL: ${signal['stop_loss']:.2f}")
    
    def _exit_position(self, signal: Dict[str, Any]):
        """Exit scalp position."""
        position = signal.get('position')
        if not position:
            return
        
        exit_price = signal['price']
        entry_price = position['entry_price']
        size = position['size']
        
        pnl = size * (exit_price - entry_price) * 0.998
        pnl_percent = ((exit_price - entry_price) / entry_price) * 100
        
        self.balance += size * exit_price * 0.998
        self.total_pnl += pnl
        
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
        
        self.trade_count += 1
        self.open_positions.remove(position)
        
        if self.trades:
            self.trades[-1].exit_time = datetime.now()
            self.trades[-1].exit_price = exit_price
            self.trades[-1].pnl = pnl
            self.trades[-1].pnl_percent = pnl_percent
            self.trades[-1].exit_reason = signal['reason']
        
        logger.info(f"Rotter: Scalp exit at ${exit_price:.2f}, P&L: ${pnl:.2f}")
    
    def run_backtest(self, data: pd.DataFrame) -> BacktestResult:
        """Run backtest."""
        result = BacktestResult()
        self.balance = self.config.initial_balance
        self.trades = []
        self.open_positions = []
        
        for i in range(20, len(data)):
            window = data.iloc[:i+1]
            signal = self.analyze(window)
            self.execute_signal(signal)
            self.update_equity()
        
        if self.open_positions:
            final_price = data['close'].iloc[-1]
            for pos in self.open_positions:
                pnl = pos['size'] * (final_price - pos['entry_price'])
                self.total_pnl += pnl
            self.open_positions = []
        
        result.trades = self.trades
        result.equity_curve = self.equity_curve
        result.calculate_metrics(self.config.initial_balance)
        
        return result


class AgentManager:
    """Manager for all trading agents."""
    
    def __init__(self):
        self.agents: Dict[str, BaseTradingAgent] = {}
        logger.info("AgentManager initialized")
    
    def create_kotegawa_agent(self, symbol: str, timeframe: str = '1d',
                                initial_balance: float = 10000.0,
                                **kwargs) -> KotegawaMeanReversionAgent:
        """Create a Kotegawa mean reversion agent."""
        agent = KotegawaMeanReversionAgent(symbol, timeframe, initial_balance, **kwargs)
        self.agents[agent.config.name] = agent
        return agent
    
    def create_wynn_agent(self, symbol: str, timeframe: str = '1h',
                          initial_balance: float = 10000.0,
                          **kwargs) -> WynnMomentumAgent:
        """Create a Wynn momentum agent."""
        agent = WynnMomentumAgent(symbol, timeframe, initial_balance, **kwargs)
        self.agents[agent.config.name] = agent
        return agent
    
    def create_rotter_agent(self, symbol: str, timeframe: str = '5m',
                            initial_balance: float = 10000.0,
                            **kwargs) -> RotterScalpingAgent:
        """Create a Rotter scalping agent."""
        agent = RotterScalpingAgent(symbol, timeframe, initial_balance, **kwargs)
        self.agents[agent.config.name] = agent
        return agent
    
    def get_agent(self, name: str) -> Optional[BaseTradingAgent]:
        """Get agent by name."""
        return self.agents.get(name)
    
    def get_all_agents(self) -> List[BaseTradingAgent]:
        """Get all agents."""
        return list(self.agents.values())
    
    def run_all_backtests(self, symbols: List[str], data_dict: Dict[str, pd.DataFrame]) -> Dict[str, BacktestResult]:
        """Run backtests for all agents on all symbols."""
        results = {}
        
        for agent_name, agent in self.agents.items():
            symbol = agent.config.symbol
            if symbol in data_dict:
                logger.info(f"Running backtest for {agent_name}")
                result = agent.run_backtest(data_dict[symbol])
                results[agent_name] = result
                agent.save_performance()
        
        return results


# Global agent manager
agent_manager = AgentManager()