"""
Risk Calculator module for position sizing, portfolio risk, and VaR calculations.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import logging
from datetime import datetime

from core.database import db
from strategies.indicators import indicators

logger = logging.getLogger(__name__)


@dataclass
class PositionSizingResult:
    """Position sizing calculation result."""
    symbol: str
    position_size: float
    position_value: float
    risk_amount: float
    risk_percent: float
    stop_loss: float
    take_profit: float
    position_units: float
    kelly_fraction: float
    kelly_position_size: float


@dataclass
class RiskMetrics:
    """Portfolio risk metrics."""
    total_exposure: float
    portfolio_heat: float
    var_95: float
    var_99: float
    expected_shortfall: float
    max_concentration: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    beta: float
    correlation_matrix: pd.DataFrame


class RiskCalculator:
    """Comprehensive risk management calculator."""
    
    def __init__(self, risk_per_trade: float = 0.02, max_portfolio_heat: float = 0.25):
        self.risk_per_trade = risk_per_trade
        self.max_portfolio_heat = max_portfolio_heat
        logger.info("RiskCalculator initialized")
    
    def calculate_atr_position_size(self, symbol: str, current_price: float,
                                     account_balance: float, atr: float,
                                     atr_multiplier: float = 2.0,
                                     risk_per_trade: Optional[float] = None) -> PositionSizingResult:
        """
        Calculate position size based on ATR (volatility-based sizing).
        
        Args:
            symbol: Trading symbol
            current_price: Current market price
            account_balance: Total account balance
            atr: Average True Range
            atr_multiplier: Multiplier for stop loss distance
            risk_per_trade: Risk percentage per trade (default: self.risk_per_trade)
        
        Returns:
            PositionSizingResult with all calculations
        """
        if risk_per_trade is None:
            risk_per_trade = self.risk_per_trade
        
        # Calculate stop loss distance
        stop_distance = atr * atr_multiplier
        stop_loss = current_price - stop_distance
        
        # Risk amount
        risk_amount = account_balance * risk_per_trade
        risk_percent = risk_per_trade * 100
        
        # Position sizing
        position_units = risk_amount / stop_distance if stop_distance > 0 else 0
        position_value = position_units * current_price
        position_size = position_value / account_balance
        
        # Take profit (2:1 reward/risk)
        take_profit = current_price + (stop_distance * 2)
        
        # Kelly Criterion
        win_rate = 0.5  # Assume 50% win rate if unknown
        avg_win = stop_distance * 2  # 2:1 RR
        avg_loss = stop_distance
        
        win_loss_ratio = avg_win / avg_loss if avg_loss > 0 else 1
        kelly_fraction = win_rate - ((1 - win_rate) / win_loss_ratio)
        kelly_fraction = max(0, min(kelly_fraction, 0.5))  # Cap at 50%
        
        kelly_position_size = position_units * kelly_fraction
        
        result = PositionSizingResult(
            symbol=symbol,
            position_size=position_size,
            position_value=position_value,
            risk_amount=risk_amount,
            risk_percent=risk_percent,
            stop_loss=stop_loss,
            take_profit=take_profit,
            position_units=position_units,
            kelly_fraction=kelly_fraction,
            kelly_position_size=kelly_position_size
        )
        
        logger.info(f"Position sizing for {symbol}: ${position_value:.2f} "
                   f"({position_size*100:.1f}% of portfolio)")
        
        return result
    
    def calculate_kelly_criterion(self, win_rate: float, avg_win: float,
                                   avg_loss: float, fraction: float = 0.25) -> Dict[str, float]:
        """
        Calculate Kelly Criterion for optimal position sizing.
        
        Args:
            win_rate: Probability of winning (0-1)
            avg_win: Average win amount
            avg_loss: Average loss amount (positive value)
            fraction: Kelly fraction to use (0.25 = quarter Kelly)
        
        Returns:
            Dictionary with Kelly calculations
        """
        if avg_loss <= 0:
            logger.warning("Average loss must be positive")
            return {'kelly_fraction': 0, 'recommended_fraction': 0}
        
        win_loss_ratio = avg_win / avg_loss
        
        # Full Kelly
        kelly_f = win_rate - ((1 - win_rate) / win_loss_ratio)
        kelly_f = max(0, min(kelly_f, 1.0))  # Bound between 0 and 1
        
        # Fractional Kelly (safer)
        recommended = kelly_f * fraction
        
        result = {
            'win_rate': win_rate,
            'win_loss_ratio': win_loss_ratio,
            'kelly_fraction': kelly_f,
            'fractional_kelly': recommended,
            'recommended_fraction': recommended,
        }
        
        logger.info(f"Kelly calculation: Full={kelly_f:.2%}, Recommended={recommended:.2%}")
        
        return result
    
    def calculate_value_at_risk(self, returns: pd.Series, 
                                 confidence_levels: List[float] = [0.95, 0.99]) -> Dict[str, float]:
        """
        Calculate Value at Risk (VaR) using historical simulation.
        
        Args:
            returns: Series of returns
            confidence_levels: Confidence levels for VaR calculation
        
        Returns:
            Dictionary with VaR values
        """
        if len(returns) == 0:
            return {'var_95': 0, 'var_99': 0}
        
        results = {}
        
        # Historical VaR
        for level in confidence_levels:
            var_value = np.percentile(returns, (1 - level) * 100)
            results[f'var_{int(level*100)}'] = abs(var_value)
        
        # Parametric VaR (assuming normal distribution)
        mean = np.mean(returns)
        std = np.std(returns)
        
        for level in confidence_levels:
            var_parametric = mean - (std * np.percentile(np.random.standard_normal(10000), level * 100))
            results[f'var_parametric_{int(level*100)}'] = abs(var_parametric)
        
        # Expected Shortfall (Conditional VaR)
        var_95 = results.get('var_95', 0)
        expected_shortfall = returns[returns <= -var_95].mean() if var_95 > 0 else 0
        results['expected_shortfall'] = abs(expected_shortfall)
        
        logger.info(f"VaR(95%): {results.get('var_95', 0):.2%}, "
                   f"VaR(99%): {results.get('var_99', 0):.2%}")
        
        return results
    
    def calculate_portfolio_heat(self, positions: List[Dict[str, Any]],
                                  account_balance: float) -> Dict[str, float]:
        """
        Calculate portfolio heat (total risk exposure).
        
        Args:
            positions: List of position dicts with symbol, size, entry, stop
            account_balance: Total account balance
        
        Returns:
            Dictionary with portfolio heat metrics
        """
        total_heat = 0
        total_exposure = 0
        max_concentration = 0
        position_risks = []
        
        for pos in positions:
            position_value = pos.get('size', 0) * pos.get('entry_price', 0)
            stop_distance = abs(pos.get('entry_price', 0) - pos.get('stop_loss', 0))
            risk_amount = pos.get('size', 0) * stop_distance
            
            total_heat += risk_amount
            total_exposure += position_value
            
            position_risk_pct = (risk_amount / account_balance) * 100
            position_risks.append({
                'symbol': pos.get('symbol'),
                'risk_amount': risk_amount,
                'risk_percent': position_risk_pct
            })
            
            concentration = position_value / account_balance
            if concentration > max_concentration:
                max_concentration = concentration
        
        portfolio_heat = (total_heat / account_balance) * 100 if account_balance > 0 else 0
        
        result = {
            'total_exposure': total_exposure,
            'total_exposure_percent': (total_exposure / account_balance) * 100,
            'total_heat': total_heat,
            'portfolio_heat': portfolio_heat,
            'max_concentration': max_concentration * 100,
            'position_count': len(positions),
            'position_risks': position_risks,
            'heat_limit': self.max_portfolio_heat * 100,
            'heat_remaining': max(0, (self.max_portfolio_heat * 100) - portfolio_heat)
        }
        
        logger.info(f"Portfolio heat: {portfolio_heat:.1f}% (limit: {self.max_portfolio_heat*100:.1f}%)")
        
        return result
    
    def calculate_correlation_matrix(self, price_data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Calculate correlation matrix for multiple assets.
        
        Args:
            price_data: Dictionary of symbol -> DataFrame with price data
        
        Returns:
            Correlation matrix DataFrame
        """
        returns_data = {}
        
        for symbol, df in price_data.items():
            if 'close' in df.columns:
                returns_data[symbol] = df['close'].pct_change().dropna()
        
        if not returns_data:
            return pd.DataFrame()
        
        # Align all series and create DataFrame
        returns_df = pd.DataFrame(returns_data)
        correlation_matrix = returns_df.corr()
        
        logger.info(f"Calculated correlation matrix for {len(correlation_matrix)} assets")
        
        return correlation_matrix
    
    def find_high_correlation_pairs(self, correlation_matrix: pd.DataFrame,
                                     threshold: float = 0.8) -> List[Tuple[str, str, float]]:
        """
        Find highly correlated asset pairs.
        
        Args:
            correlation_matrix: Correlation matrix
            threshold: Correlation threshold (default 0.8)
        
        Returns:
            List of tuples (symbol1, symbol2, correlation)
        """
        high_corr_pairs = []
        
        symbols = correlation_matrix.columns
        for i in range(len(symbols)):
            for j in range(i + 1, len(symbols)):
                corr = correlation_matrix.iloc[i, j]
                if abs(corr) >= threshold:
                    high_corr_pairs.append((symbols[i], symbols[j], corr))
        
        # Sort by absolute correlation
        high_corr_pairs.sort(key=lambda x: abs(x[2]), reverse=True)
        
        logger.info(f"Found {len(high_corr_pairs)} highly correlated pairs")
        
        return high_corr_pairs
    
    def calculate_risk_adjusted_position(self, symbol: str, 
                                          current_price: float,
                                          account_balance: float,
                                          volatility: float,
                                          target_risk: Optional[float] = None) -> Dict[str, float]:
        """
        Calculate position size adjusted for volatility.
        
        Args:
            symbol: Trading symbol
            current_price: Current price
            account_balance: Account balance
            volatility: Annualized volatility (as decimal)
            target_risk: Target annualized volatility for position
        
        Returns:
            Dictionary with position sizing
        """
        if target_risk is None:
            target_risk = self.risk_per_trade
        
        # Volatility-adjusted position size
        position_value = (account_balance * target_risk) / volatility if volatility > 0 else 0
        position_units = position_value / current_price
        
        result = {
            'symbol': symbol,
            'current_price': current_price,
            'volatility': volatility,
            'target_risk': target_risk,
            'position_value': position_value,
            'position_units': position_units,
            'position_percent': (position_value / account_balance) * 100
        }
        
        logger.info(f"Vol-adjusted position for {symbol}: ${position_value:.2f}")
        
        return result
    
    def calculate_drawdown_metrics(self, equity_curve: pd.Series) -> Dict[str, float]:
        """
        Calculate drawdown-related metrics.
        
        Args:
            equity_curve: Series of equity values
        
        Returns:
            Dictionary with drawdown metrics
        """
        if len(equity_curve) == 0:
            return {}
        
        # Calculate drawdown
        running_max = equity_curve.expanding().max()
        drawdown = (equity_curve - running_max) / running_max
        
        # Maximum drawdown
        max_drawdown = drawdown.min()
        max_drawdown_percent = max_drawdown * 100
        
        # Drawdown duration
        in_drawdown = drawdown < 0
        drawdown_periods = []
        current_start = None
        
        for i, dd in enumerate(in_drawdown):
            if dd and current_start is None:
                current_start = i
            elif not dd and current_start is not None:
                drawdown_periods.append(i - current_start)
                current_start = None
        
        if current_start is not None:
            drawdown_periods.append(len(in_drawdown) - current_start)
        
        avg_drawdown_duration = np.mean(drawdown_periods) if drawdown_periods else 0
        longest_drawdown = max(drawdown_periods) if drawdown_periods else 0
        
        # Recovery factor (total return / max drawdown)
        total_return = (equity_curve.iloc[-1] / equity_curve.iloc[0]) - 1
        recovery_factor = abs(total_return / max_drawdown) if max_drawdown != 0 else 0
        
        result = {
            'max_drawdown': max_drawdown,
            'max_drawdown_percent': max_drawdown_percent,
            'avg_drawdown_duration': avg_drawdown_duration,
            'longest_drawdown': longest_drawdown,
            'recovery_factor': recovery_factor,
            'current_drawdown': drawdown.iloc[-1] * 100
        }
        
        return result
    
    def save_position_sizing(self, result: PositionSizingResult, strategy: str):
        """Save position sizing to database."""
        db_data = {
            'symbol': result.symbol,
            'strategy': strategy,
            'position_size': result.position_size,
            'risk_amount': result.risk_amount,
            'risk_percent': result.risk_percent,
            'kelly_fraction': result.kelly_fraction
        }
        
        with db._get_connection() as conn:
            conn.execute("""
                INSERT INTO position_sizing 
                (symbol, strategy, position_size, risk_amount, risk_percent, kelly_fraction)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                db_data['symbol'], db_data['strategy'], db_data['position_size'],
                db_data['risk_amount'], db_data['risk_percent'], db_data['kelly_fraction']
            ))
            conn.commit()
        
        logger.info(f"Position sizing saved for {result.symbol}")


# Global risk calculator
risk_calculator = RiskCalculator()