"""
Backtesting Engine for the Pro Trading Platform.
Provides comprehensive backtesting with walk-forward analysis.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
import logging
from pathlib import Path
import json

from core.database import db
from core.data_fetcher import data_fetcher
from strategies.indicators import indicators

logger = logging.getLogger(__name__)


@dataclass
class Trade:
    """Trade record for backtesting."""
    entry_time: datetime
    exit_time: Optional[datetime]
    symbol: str
    side: str  # 'long' or 'short'
    entry_price: float
    exit_price: Optional[float]
    quantity: float
    pnl: float = 0.0
    pnl_percent: float = 0.0
    exit_reason: str = ""


class BacktestResult:
    """Comprehensive backtest results."""
    
    def __init__(self):
        self.trades: List[Trade] = []
        self.equity_curve: List[float] = []
        self.equity_timestamps: List[datetime] = []
        self.metrics: Dict[str, Any] = {}
        self.parameters: Dict[str, Any] = {}
        
    def calculate_metrics(self, initial_balance: float) -> Dict[str, Any]:
        """Calculate comprehensive performance metrics."""
        if not self.trades:
            return {}
        
        closed_trades = [t for t in self.trades if t.exit_time is not None]
        if not closed_trades:
            return {}
        
        # Basic counts
        total_trades = len(closed_trades)
        winning_trades = sum(1 for t in closed_trades if t.pnl > 0)
        losing_trades = total_trades - winning_trades
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # P&L metrics
        total_pnl = sum(t.pnl for t in closed_trades)
        total_return = (total_pnl / initial_balance) * 100
        
        gross_profit = sum(t.pnl for t in closed_trades if t.pnl > 0)
        gross_loss = abs(sum(t.pnl for t in closed_trades if t.pnl < 0))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Trade statistics
        returns = [t.pnl_percent for t in closed_trades]
        avg_trade_return = np.mean(returns)
        avg_win = np.mean([t.pnl for t in closed_trades if t.pnl > 0]) if winning_trades > 0 else 0
        avg_loss = np.mean([t.pnl for t in closed_trades if t.pnl < 0]) if losing_trades > 0 else 0
        largest_win = max([t.pnl for t in closed_trades if t.pnl > 0], default=0)
        largest_loss = min([t.pnl for t in closed_trades if t.pnl < 0], default=0)
        
        # Drawdown calculation
        peak = initial_balance
        max_drawdown = 0
        max_drawdown_percent = 0
        drawdowns = []
        
        current_balance = initial_balance
        for trade in closed_trades:
            current_balance += trade.pnl
            if current_balance > peak:
                peak = current_balance
            drawdown = peak - current_balance
            drawdown_percent = (drawdown / peak) * 100
            drawdowns.append(drawdown_percent)
            if drawdown > max_drawdown:
                max_drawdown = drawdown
                max_drawdown_percent = drawdown_percent
        
        # Sharpe ratio (assuming 252 trading days)
        if len(returns) > 1:
            returns_array = np.array(returns)
            mean_return = np.mean(returns_array)
            std_return = np.std(returns_array)
            sharpe_ratio = (mean_return / std_return) * np.sqrt(252) if std_return > 0 else 0
        else:
            sharpe_ratio = 0
        
        # Calmar ratio
        calmar_ratio = total_return / max_drawdown_percent if max_drawdown_percent > 0 else 0
        
        self.metrics = {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'total_return': total_return,
            'profit_factor': profit_factor,
            'sharpe_ratio': sharpe_ratio,
            'calmar_ratio': calmar_ratio,
            'max_drawdown': max_drawdown,
            'max_drawdown_percent': max_drawdown_percent,
            'avg_trade_return': avg_trade_return,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'initial_balance': initial_balance,
            'final_balance': initial_balance + total_pnl,
        }
        
        return self.metrics


class BacktestEngine:
    """Professional backtesting engine with walk-forward analysis."""
    
    def __init__(self, initial_balance: float = 10000.0, 
                 commission: float = 0.001,
                 slippage: float = 0.0005):
        self.initial_balance = initial_balance
        self.commission = commission
        self.slippage = slippage
        self.balance = initial_balance
        self.equity_curve = []
        self.trades: List[Trade] = []
        self.position = None
        logger.info(f"BacktestEngine initialized with ${initial_balance:,.2f} balance")
    
    def reset(self):
        """Reset the backtest state."""
        self.balance = self.initial_balance
        self.equity_curve = []
        self.trades = []
        self.position = None
    
    def run_ma_crossover_backtest(self, data: pd.DataFrame, symbol: str,
                                   fast_period: int = 20, slow_period: int = 50,
                                   ma_type: str = 'sma', risk_per_trade: float = 0.02) -> BacktestResult:
        """Run moving average crossover backtest."""
        result = BacktestResult()
        self.reset()
        
        # Calculate indicators
        if ma_type == 'sma':
            data['fast'] = indicators.sma(data['close'], fast_period)
            data['slow'] = indicators.sma(data['close'], slow_period)
        else:
            data['fast'] = indicators.ema(data['close'], fast_period)
            data['slow'] = indicators.ema(data['close'], slow_period)
        
        data['signal'] = np.where(data['fast'] > data['slow'], 1, -1)
        data['position'] = data['signal'].diff()
        
        current_position = 0
        entry_price = 0
        entry_time = None
        quantity = 0
        
        for i in range(1, len(data)):
            current_row = data.iloc[i]
            timestamp = data.index[i]
            
            # Update equity curve
            if current_position != 0:
                unrealized = current_position * quantity * (current_row['close'] - entry_price)
                self.equity_curve.append(self.balance + unrealized)
            else:
                self.equity_curve.append(self.balance)
            result.equity_timestamps.append(timestamp)
            
            # Entry signal
            if current_row['position'] == 2 and current_position == 0:  # Bullish crossover
                if current_position == 0:
                    entry_price = current_row['close'] * (1 + self.slippage)
                    entry_time = timestamp
                    risk_amount = self.balance * risk_per_trade
                    stop_loss = entry_price * 0.95  # 5% stop
                    risk_per_unit = entry_price - stop_loss
                    quantity = risk_amount / risk_per_unit if risk_per_unit > 0 else 0
                    current_position = 1
                    
                    trade = Trade(
                        entry_time=entry_time,
                        exit_time=None,
                        symbol=symbol,
                        side='long',
                        entry_price=entry_price,
                        exit_price=None,
                        quantity=quantity
                    )
                    self.trades.append(trade)
                    logger.debug(f"Entry: LONG at ${entry_price:.2f}, qty: {quantity:.4f}")
            
            # Exit signal
            elif current_row['position'] == -2 and current_position == 1:  # Bearish crossover
                if current_position == 1:
                    exit_price = current_row['close'] * (1 - self.slippage)
                    pnl = quantity * (exit_price - entry_price) * (1 - self.commission * 2)
                    pnl_percent = ((exit_price - entry_price) / entry_price) * 100
                    
                    trade = self.trades[-1]
                    trade.exit_time = timestamp
                    trade.exit_price = exit_price
                    trade.pnl = pnl
                    trade.pnl_percent = pnl_percent
                    trade.exit_reason = 'ma_crossover'
                    
                    self.balance += pnl
                    current_position = 0
                    quantity = 0
                    logger.debug(f"Exit: at ${exit_price:.2f}, P&L: ${pnl:.2f}")
        
        # Close any open position at end
        if current_position != 0:
            final_price = data['close'].iloc[-1]
            trade = self.trades[-1]
            trade.exit_time = data.index[-1]
            trade.exit_price = final_price
            trade.pnl = quantity * (final_price - entry_price) * (1 - self.commission * 2)
            trade.pnl_percent = ((final_price - entry_price) / entry_price) * 100
            self.balance += trade.pnl
        
        result.trades = self.trades
        result.equity_curve = self.equity_curve
        result.calculate_metrics(self.initial_balance)
        
        logger.info(f"Backtest complete: {len(self.trades)} trades, "
                   f"Return: {result.metrics.get('total_return', 0):.2f}%")
        
        return result
    
    def run_rsi_backtest(self, data: pd.DataFrame, symbol: str,
                         period: int = 14, oversold: int = 30, 
                         overbought: int = 70,
                         risk_per_trade: float = 0.02) -> BacktestResult:
        """Run RSI mean reversion backtest."""
        result = BacktestResult()
        self.reset()
        
        # Calculate RSI
        data['rsi'] = indicators.rsi(data['close'], period)
        data['atr'] = indicators.atr(data['high'], data['low'], data['close'], 14)
        
        current_position = 0
        entry_price = 0
        entry_time = None
        quantity = 0
        stop_loss = 0
        take_profit = 0
        
        for i in range(period + 1, len(data)):
            current_row = data.iloc[i]
            timestamp = data.index[i]
            rsi = current_row['rsi']
            
            # Update equity curve
            if current_position != 0:
                unrealized = quantity * (current_row['close'] - entry_price)
                self.equity_curve.append(self.balance + unrealized)
            else:
                self.equity_curve.append(self.balance)
            result.equity_timestamps.append(timestamp)
            
            # Entry on oversold
            if current_position == 0 and rsi < oversold and not pd.isna(rsi):
                entry_price = current_row['close'] * (1 + self.slippage)
                entry_time = timestamp
                atr = current_row['atr'] if not pd.isna(current_row['atr']) else entry_price * 0.02
                
                risk_amount = self.balance * risk_per_trade
                stop_loss = entry_price - (2 * atr)
                take_profit = entry_price + (3 * atr)
                risk_per_unit = entry_price - stop_loss
                quantity = risk_amount / risk_per_unit if risk_per_unit > 0 else 0
                
                current_position = 1
                trade = Trade(
                    entry_time=entry_time,
                    exit_time=None,
                    symbol=symbol,
                    side='long',
                    entry_price=entry_price,
                    exit_price=None,
                    quantity=quantity
                )
                self.trades.append(trade)
                logger.debug(f"Entry: RSI={rsi:.1f}, Price=${entry_price:.2f}")
            
            # Exit conditions
            elif current_position == 1:
                exit_triggered = False
                exit_price = current_row['close'] * (1 - self.slippage)
                exit_reason = ""
                
                if rsi > overbought:
                    exit_triggered = True
                    exit_reason = "rsi_overbought"
                elif current_row['close'] <= stop_loss:
                    exit_triggered = True
                    exit_price = stop_loss
                    exit_reason = "stop_loss"
                elif current_row['close'] >= take_profit:
                    exit_triggered = True
                    exit_price = take_profit
                    exit_reason = "take_profit"
                
                if exit_triggered:
                    pnl = quantity * (exit_price - entry_price) * (1 - self.commission * 2)
                    pnl_percent = ((exit_price - entry_price) / entry_price) * 100
                    
                    trade = self.trades[-1]
                    trade.exit_time = timestamp
                    trade.exit_price = exit_price
                    trade.pnl = pnl
                    trade.pnl_percent = pnl_percent
                    trade.exit_reason = exit_reason
                    
                    self.balance += pnl
                    current_position = 0
                    quantity = 0
                    logger.debug(f"Exit: {exit_reason}, P&L: ${pnl:.2f}")
        
        result.trades = self.trades
        result.equity_curve = self.equity_curve
        result.calculate_metrics(self.initial_balance)
        
        logger.info(f"RSI backtest complete: {len(self.trades)} trades")
        
        return result
    
    def run_bollinger_backtest(self, data: pd.DataFrame, symbol: str,
                                period: int = 20, std_dev: float = 2.0,
                                risk_per_trade: float = 0.02) -> BacktestResult:
        """Run Bollinger Bands mean reversion backtest."""
        result = BacktestResult()
        self.reset()
        
        # Calculate Bollinger Bands
        data['bb_upper'], data['bb_middle'], data['bb_lower'] = indicators.bollinger_bands(
            data['close'], period, std_dev
        )
        data['atr'] = indicators.atr(data['high'], data['low'], data['close'], 14)
        
        current_position = 0
        entry_price = 0
        entry_time = None
        quantity = 0
        
        for i in range(period, len(data)):
            current_row = data.iloc[i]
            timestamp = data.index[i]
            
            # Update equity curve
            if current_position != 0:
                unrealized = quantity * (current_row['close'] - entry_price)
                self.equity_curve.append(self.balance + unrealized)
            else:
                self.equity_curve.append(self.balance)
            result.equity_timestamps.append(timestamp)
            
            # Entry on touch of lower band
            if current_position == 0 and current_row['close'] <= current_row['bb_lower']:
                entry_price = current_row['close'] * (1 + self.slippage)
                entry_time = timestamp
                atr = current_row['atr'] if not pd.isna(current_row['atr']) else entry_price * 0.02
                
                risk_amount = self.balance * risk_per_trade
                stop_loss = entry_price - (1.5 * atr)
                risk_per_unit = entry_price - stop_loss
                quantity = risk_amount / risk_per_unit if risk_per_unit > 0 else 0
                
                current_position = 1
                trade = Trade(
                    entry_time=entry_time,
                    exit_time=None,
                    symbol=symbol,
                    side='long',
                    entry_price=entry_price,
                    exit_price=None,
                    quantity=quantity
                )
                self.trades.append(trade)
            
            # Exit on touch of upper band
            elif current_position == 1 and current_row['close'] >= current_row['bb_upper']:
                exit_price = current_row['close'] * (1 - self.slippage)
                pnl = quantity * (exit_price - entry_price) * (1 - self.commission * 2)
                pnl_percent = ((exit_price - entry_price) / entry_price) * 100
                
                trade = self.trades[-1]
                trade.exit_time = timestamp
                trade.exit_price = exit_price
                trade.pnl = pnl
                trade.pnl_percent = pnl_percent
                trade.exit_reason = "bb_upper_touch"
                
                self.balance += pnl
                current_position = 0
                quantity = 0
        
        result.trades = self.trades
        result.equity_curve = self.equity_curve
        result.calculate_metrics(self.initial_balance)
        
        logger.info(f"Bollinger backtest complete: {len(self.trades)} trades")
        
        return result
    
    def walk_forward_analysis(self, data: pd.DataFrame, symbol: str,
                               strategy_func: Callable, 
                               train_size: int = 252, 
                               test_size: int = 63,
                               **strategy_params) -> List[BacktestResult]:
        """
        Perform walk-forward analysis.
        
        Args:
            data: Full price data
            symbol: Trading symbol
            strategy_func: Strategy backtest function
            train_size: Number of bars for training
            test_size: Number of bars for testing
            **strategy_params: Strategy parameters
        
        Returns:
            List of backtest results for each test period
        """
        results = []
        start_idx = train_size
        
        while start_idx + test_size <= len(data):
            # Training period
            train_data = data.iloc[start_idx - train_size:start_idx]
            # Testing period
            test_data = data.iloc[start_idx:start_idx + test_size]
            
            # Run backtest on test period
            result = strategy_func(test_data, symbol, **strategy_params)
            results.append(result)
            
            start_idx += test_size
        
        logger.info(f"Walk-forward complete: {len(results)} test periods")
        return results
    
    def save_result(self, result: BacktestResult, strategy_name: str, 
                   symbol: str, timeframe: str, start_date: datetime, 
                   end_date: datetime, config: Dict):
        """Save backtest result to database."""
        result_data = {
            'strategy_name': strategy_name,
            'symbol': symbol,
            'timeframe': timeframe,
            'start_date': start_date,
            'end_date': end_date,
            'initial_balance': self.initial_balance,
            'final_balance': result.metrics.get('final_balance', self.initial_balance),
            'total_return': result.metrics.get('total_return', 0),
            'total_trades': result.metrics.get('total_trades', 0),
            'winning_trades': result.metrics.get('winning_trades', 0),
            'losing_trades': result.metrics.get('losing_trades', 0),
            'win_rate': result.metrics.get('win_rate', 0),
            'profit_factor': result.metrics.get('profit_factor', 0),
            'sharpe_ratio': result.metrics.get('sharpe_ratio', 0),
            'max_drawdown': result.metrics.get('max_drawdown', 0),
            'max_drawdown_percent': result.metrics.get('max_drawdown_percent', 0),
            'avg_trade_return': result.metrics.get('avg_trade_return', 0),
            'avg_win': result.metrics.get('avg_win', 0),
            'avg_loss': result.metrics.get('avg_loss', 0),
            'largest_win': result.metrics.get('largest_win', 0),
            'largest_loss': result.metrics.get('largest_loss', 0),
            'equity_curve': result.equity_curve,
            'trades_data': [{'entry_time': t.entry_time.isoformat() if t.entry_time else None,
                            'exit_time': t.exit_time.isoformat() if t.exit_time else None,
                            'symbol': t.symbol, 'side': t.side,
                            'entry_price': t.entry_price, 'exit_price': t.exit_price,
                            'quantity': t.quantity, 'pnl': t.pnl,
                            'pnl_percent': t.pnl_percent, 'exit_reason': t.exit_reason}
                           for t in result.trades],
            'config': config
        }
        
        db.save_backtest_result(result_data)
        logger.info(f"Backtest result saved for {strategy_name}")


# Global backtest engine
backtest_engine = BacktestEngine()