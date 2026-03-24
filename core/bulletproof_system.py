"""
Bulletproof paper trading system.
Comprehensive error handling, monitoring, and safety checks.
"""

import logging
import traceback
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import threading
import json

logger = logging.getLogger(__name__)

class SafetyLevel(Enum):
    STRICT = "strict"      # Conservative - minimal risk
    MODERATE = "moderate"  # Balanced
    AGGRESSIVE = "aggressive"  # Higher risk tolerance

@dataclass
class SafetyCheck:
    """Safety check result."""
    name: str
    passed: bool
    message: str
    severity: str  # 'critical', 'warning', 'info'

class BulletproofTradingEngine:
    """
    Production-grade paper trading with comprehensive safety checks.
    """
    
    def __init__(self, safety_level: SafetyLevel = SafetyLevel.STRICT):
        self.safety_level = safety_level
        self.running = False
        self.errors: List[Dict] = []
        self.warnings: List[Dict] = []
        self.safety_checks: List[SafetyCheck] = []
        
        # Safety limits
        self.max_daily_loss_pct = 5.0  # Stop at 5% daily loss
        self.max_position_size_pct = 10.0  # Max 10% per position
        self.max_open_positions = 5
        self.min_cash_buffer_pct = 20.0  # Keep 20% cash
        
        # Circuit breakers
        self.error_count = 0
        self.max_errors_per_minute = 10
        self.last_error_time = None
        self.circuit_breaker_tripped = False
        
        # Monitoring
        self.start_time = None
        self.trade_count = 0
        self.safety_lock = threading.Lock()
        
        logger.info(f"Bulletproof engine initialized ({safety_level.value} mode)")
    
    def pre_trade_safety_check(self, agent, signal: Dict) -> tuple[bool, List[SafetyCheck]]:
        """
        Comprehensive safety checks before executing any trade.
        Returns: (should_execute, list_of_checks)
        """
        checks = []
        
        # Check 1: Circuit breaker
        if self.circuit_breaker_tripped:
            checks.append(SafetyCheck(
                "circuit_breaker", False,
                "Circuit breaker tripped - too many errors",
                "critical"
            ))
            return False, checks
        
        # Check 2: Daily loss limit
        daily_pnl = self._calculate_daily_pnl(agent)
        daily_loss_pct = (daily_pnl / agent.initial_balance) * 100
        
        if daily_loss_pct <= -self.max_daily_loss_pct:
            checks.append(SafetyCheck(
                "daily_loss_limit", False,
                f"Daily loss limit reached: {daily_loss_pct:.2f}%",
                "critical"
            ))
            return False, checks
        else:
            checks.append(SafetyCheck(
                "daily_loss_limit", True,
                f"Daily loss: {daily_loss_pct:.2f}% (limit: {self.max_daily_loss_pct}%)",
                "info"
            ))
        
        # Check 3: Position size
        risk_amount = agent.balance * signal.get('size_pct', 0.05)
        position_size_pct = (risk_amount / agent.balance) * 100
        
        if position_size_pct > self.max_position_size_pct:
            checks.append(SafetyCheck(
                "position_size", False,
                f"Position too large: {position_size_pct:.2f}% (max: {self.max_position_size_pct}%)",
                "critical"
            ))
            return False, checks
        else:
            checks.append(SafetyCheck(
                "position_size", True,
                f"Position size: {position_size_pct:.2f}%",
                "info"
            ))
        
        # Check 4: Max open positions
        if len(agent.open_positions) >= self.max_open_positions:
            checks.append(SafetyCheck(
                "max_positions", False,
                f"Max positions reached: {len(agent.open_positions)}",
                "warning"
            ))
            return False, checks
        else:
            checks.append(SafetyCheck(
                "max_positions", True,
                f"Open positions: {len(agent.open_positions)}/{self.max_open_positions}",
                "info"
            ))
        
        # Check 5: Cash buffer
        cash_buffer_pct = (agent.balance / agent.initial_balance) * 100
        if cash_buffer_pct < self.min_cash_buffer_pct:
            checks.append(SafetyCheck(
                "cash_buffer", False,
                f"Low cash buffer: {cash_buffer_pct:.2f}% (min: {self.min_cash_buffer_pct}%)",
                "warning"
            ))
        else:
            checks.append(SafetyCheck(
                "cash_buffer", True,
                f"Cash buffer: {cash_buffer_pct:.2f}%",
                "info"
            ))
        
        # Check 6: Data freshness
        if hasattr(agent, 'last_tick_time'):
            tick_age = (datetime.now() - agent.last_tick_time).total_seconds()
            if tick_age > 5:  # Data older than 5 seconds
                checks.append(SafetyCheck(
                    "data_freshness", False,
                    f"Stale data: {tick_age:.1f}s old",
                    "critical"
                ))
                return False, checks
            else:
                checks.append(SafetyCheck(
                    "data_freshness", True,
                    f"Data latency: {tick_age:.2f}s",
                    "info"
                ))
        
        # Check 7: Market volatility (don't trade in extreme volatility)
        if hasattr(agent, 'price_buffer') and len(agent.price_buffer) > 50:
            recent_prices = [p['price'] for p in list(agent.price_buffer)[-50:]]
            volatility = self._calculate_volatility(recent_prices)
            
            if volatility > 0.05:  # 5% volatility
                checks.append(SafetyCheck(
                    "market_volatility", False,
                    f"Extreme volatility: {volatility*100:.2f}%",
                    "warning"
                ))
            else:
                checks.append(SafetyCheck(
                    "market_volatility", True,
                    f"Volatility: {volatility*100:.2f}%",
                    "info"
                ))
        
        return True, checks
    
    def _calculate_daily_pnl(self, agent) -> float:
        """Calculate today's P&L."""
        today = datetime.now().date()
        daily_trades = [t for t in agent.trades 
                         if hasattr(t, 'exit_time') and t.exit_time.date() == today]
        return sum(t.get('pnl', 0) for t in daily_trades)
    
    def _calculate_volatility(self, prices: List[float]) -> float:
        """Calculate price volatility."""
        if len(prices) < 2:
            return 0
        
        returns = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(1, len(prices))]
        if not returns:
            return 0
        
        import statistics
        try:
            return statistics.stdev(returns)
        except:
            return 0
    
    def log_error(self, error: Exception, context: str = ""):
        """Log error with circuit breaker logic."""
        now = datetime.now()
        
        with self.safety_lock:
            # Check error rate
            if self.last_error_time:
                time_since_last = (now - self.last_error_time).total_seconds()
                if time_since_last < 60:
                    self.error_count += 1
                else:
                    self.error_count = 1
            else:
                self.error_count = 1
            
            self.last_error_time = now
            
            # Trip circuit breaker if too many errors
            if self.error_count >= self.max_errors_per_minute:
                self.circuit_breaker_tripped = True
                logger.critical(f"CIRCUIT BREAKER TRIPPED - {self.error_count} errors in 1 minute")
            
            # Log the error
            error_info = {
                'timestamp': now.isoformat(),
                'error': str(error),
                'traceback': traceback.format_exc(),
                'context': context
            }
            self.errors.append(error_info)
            
            logger.error(f"Trading error: {error} | Context: {context}")
    
    def reset_circuit_breaker(self):
        """Reset circuit breaker after cooldown."""
        with self.safety_lock:
            self.circuit_breaker_tripped = False
            self.error_count = 0
            logger.info("Circuit breaker reset")
    
    def get_safety_report(self) -> Dict:
        """Generate comprehensive safety report."""
        return {
            'status': 'TRADING' if not self.circuit_breaker_tripped else 'HALTED',
            'safety_level': self.safety_level.value,
            'uptime': (datetime.now() - self.start_time).total_seconds() if self.start_time else 0,
            'total_errors': len(self.errors),
            'recent_errors': self.errors[-5:] if self.errors else [],
            'circuit_breaker': {
                'tripped': self.circuit_breaker_tripped,
                'error_count': self.error_count,
                'last_error': self.last_error_time.isoformat() if self.last_error_time else None
            },
            'limits': {
                'max_daily_loss_pct': self.max_daily_loss_pct,
                'max_position_size_pct': self.max_position_size_pct,
                'max_open_positions': self.max_open_positions,
                'min_cash_buffer_pct': self.min_cash_buffer_pct
            }
        }


class MarketRegimeDetector:
    """
    Detect market conditions and adjust strategy.
    """
    
    def __init__(self):
        self.regime = "unknown"
        self.volatility = 0
        self.trend = "neutral"
        
    def analyze(self, prices: List[float]) -> str:
        """
        Detect market regime.
        Returns: 'trending_up', 'trending_down', 'ranging', 'volatile', 'unknown'
        """
        if len(prices) < 50:
            return "unknown"
        
        import statistics
        
        # Calculate volatility
        returns = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(1, len(prices))]
        self.volatility = statistics.stdev(returns) if len(returns) > 1 else 0
        
        # Calculate trend
        sma_20 = sum(prices[-20:]) / 20
        sma_50 = sum(prices[-50:]) / 50
        
        if sma_20 > sma_50 * 1.02:
            self.trend = "up"
        elif sma_20 < sma_50 * 0.98:
            self.trend = "down"
        else:
            self.trend = "neutral"
        
        # Determine regime
        if self.volatility > 0.03:  # High volatility
            self.regime = "volatile"
        elif self.trend == "up":
            self.regime = "trending_up"
        elif self.trend == "down":
            self.regime = "trending_down"
        else:
            self.regime = "ranging"
        
        return self.regime
    
    def should_trade(self, strategy: str) -> bool:
        """
        Determine if current regime supports the strategy.
        """
        regime_strategy_map = {
            'trending_up': ['wynn', 'momentum'],
            'trending_down': ['short', 'kotegawa'],  # Mean reversion in downtrend
            'ranging': ['kotegawa', 'scalper'],  # Mean reversion works best
            'volatile': ['scalper'],  # Only scalping in high vol
            'unknown': []
        }
        
        allowed = regime_strategy_map.get(self.regime, [])
        return strategy in allowed


class PerformanceMonitor:
    """
    Continuous performance monitoring and alerting.
    """
    
    def __init__(self):
        self.metrics: Dict = {}
        self.alerts: List[Dict] = []
        self.benchmarks = {
            'max_drawdown': 0.10,  # 10% max drawdown
            'min_win_rate': 0.40,  # 40% minimum win rate
            'min_profit_factor': 1.0,  # Must be profitable
            'max_avg_loss': 100  # $100 max average loss
        }
    
    def update_metrics(self, agent_stats: List[Dict]):
        """Update performance metrics."""
        total_pnl = sum(a['total_pnl'] for a in agent_stats)
        total_trades = sum(a['total_trades'] for a in agent_stats)
        winning_trades = sum(a['winning_trades'] for a in agent_stats)
        losing_trades = sum(a['losing_trades'] for a in agent_stats)
        
        self.metrics = {
            'timestamp': datetime.now().isoformat(),
            'total_pnl': total_pnl,
            'total_trades': total_trades,
            'win_rate': (winning_trades / total_trades * 100) if total_trades > 0 else 0,
            'profit_factor': self._calc_profit_factor(agent_stats),
            'agents': len(agent_stats)
        }
        
        # Check benchmarks
        self._check_benchmarks()
    
    def _calc_profit_factor(self, agent_stats) -> float:
        """Calculate profit factor (gross profit / gross loss)."""
        total_profit = sum(a['total_pnl'] for a in agent_stats if a['total_pnl'] > 0)
        total_loss = abs(sum(a['total_pnl'] for a in agent_stats if a['total_pnl'] < 0))
        
        return total_profit / total_loss if total_loss > 0 else float('inf')
    
    def _check_benchmarks(self):
        """Check if performance meets benchmarks."""
        if self.metrics.get('win_rate', 0) < self.benchmarks['min_win_rate'] * 100:
            self._alert('WARNING', f"Win rate below benchmark: {self.metrics['win_rate']:.1f}%")
        
        if self.metrics.get('profit_factor', 0) < self.benchmarks['min_profit_factor']:
            self._alert('CRITICAL', f"Strategy unprofitable: PF {self.metrics['profit_factor']:.2f}")
    
    def _alert(self, severity: str, message: str):
        """Create alert."""
        self.alerts.append({
            'timestamp': datetime.now().isoformat(),
            'severity': severity,
            'message': message
        })
        logger.warning(f"[{severity}] {message}")
    
    def get_report(self) -> Dict:
        """Get performance report."""
        return {
            'metrics': self.metrics,
            'benchmarks': self.benchmarks,
            'alerts': self.alerts[-10:],  # Last 10 alerts
            'status': 'HEALTHY' if len(self.alerts) == 0 else 'WARNING'
        }


# Global instances
safety_engine = BulletproofTradingEngine(safety_level=SafetyLevel.STRICT)
regime_detector = MarketRegimeDetector()
performance_monitor = PerformanceMonitor()
