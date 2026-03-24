#!/usr/bin/env python3
"""
Real-time Strategy Monitor & Optimizer
Analyzes market conditions, strategy performance, and auto-adjusts.
"""

import logging
import json
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass
import threading

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/strategy_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class StrategyPerformance:
    """Track strategy performance metrics."""
    name: str
    symbol: str
    trades: int = 0
    wins: int = 0
    losses: int = 0
    total_pnl: float = 0
    avg_profit: float = 0
    avg_loss: float = 0
    win_rate: float = 0
    profit_factor: float = 0
    last_trade_time: Optional[datetime] = None
    volatility_capture: float = 0

@dataclass
class MarketRegime:
    """Current market conditions."""
    symbol: str
    regime: str  # 'trending_up', 'trending_down', 'ranging', 'volatile'
    volatility: float
    trend_strength: float
    volume_profile: str
    timestamp: datetime

class StrategyOptimizer:
    """
    Monitors strategies and auto-adjusts parameters based on performance.
    """
    
    def __init__(self):
        self.strategy_performance: Dict[str, StrategyPerformance] = {}
        self.market_regimes: Dict[str, MarketRegime] = {}
        self.price_history: Dict[str, List[float]] = {}
        self.recommendations: List[Dict] = []
        self.running = False
        
        # Performance thresholds
        self.min_win_rate = 0.40  # 40% minimum
        self.min_profit_factor = 1.0  # Must be profitable
        self.max_drawdown = 0.10  # 10% max drawdown
        
    def analyze_market_regime(self, symbol: str, prices: List[float]) -> MarketRegime:
        """Detect current market regime."""
        if len(prices) < 50:
            return MarketRegime(symbol, 'unknown', 0, 0, 'normal', datetime.now())
        
        # Calculate volatility
        returns = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(1, len(prices))]
        volatility = statistics.stdev(returns) if len(returns) > 1 else 0
        
        # Calculate trend
        sma_20 = sum(prices[-20:]) / 20
        sma_50 = sum(prices[-50:]) / 50
        trend_strength = (sma_20 - sma_50) / sma_50 if sma_50 > 0 else 0
        
        # Determine regime
        if volatility > 0.03:  # High volatility
            regime = 'volatile'
        elif trend_strength > 0.02:
            regime = 'trending_up'
        elif trend_strength < -0.02:
            regime = 'trending_down'
        else:
            regime = 'ranging'
        
        # Volume profile (simplified)
        volume_profile = 'high' if volatility > 0.02 else 'normal'
        
        return MarketRegime(symbol, regime, volatility, trend_strength, volume_profile, datetime.now())
    
    def evaluate_strategy(self, strategy: StrategyPerformance) -> Dict:
        """Evaluate strategy and provide recommendations."""
        issues = []
        recommendations = []
        
        # Check win rate
        if strategy.win_rate < self.min_win_rate and strategy.trades > 10:
            issues.append(f"Low win rate: {strategy.win_rate:.1%} (target: {self.min_win_rate:.0%})")
            recommendations.append("Consider wider stops or more conservative entry criteria")
        
        # Check profitability
        if strategy.profit_factor < self.min_profit_factor and strategy.trades > 10:
            issues.append(f"Unprofitable: PF {strategy.profit_factor:.2f}")
            recommendations.append("Reduce position size or tighten risk management")
        
        # Check trade frequency
        if strategy.trades == 0:
            issues.append("No trades executed - may be too restrictive")
            recommendations.append("Lower entry thresholds or check data feed")
        
        # Check for consecutive losses
        if strategy.losses > 5 and strategy.wins == 0:
            issues.append("Losing streak - strategy may be out of sync with market")
            recommendations.append("Pause trading and reassess market conditions")
        
        return {
            'strategy': strategy.name,
            'issues': issues,
            'recommendations': recommendations,
            'action_required': len(issues) > 0
        }
    
    def recommend_strategy_adjustments(self, regime: MarketRegime) -> List[Dict]:
        """Recommend strategy adjustments based on market regime."""
        recommendations = []
        
        if regime.regime == 'trending_up':
            recommendations.append({
                'strategy': 'wynn',
                'action': 'increase_weight',
                'reason': 'Momentum strategies excel in uptrends'
            })
            recommendations.append({
                'strategy': 'kotegawa',
                'action': 'reduce_weight',
                'reason': 'Mean reversion struggles in strong trends'
            })
            
        elif regime.regime == 'trending_down':
            recommendations.append({
                'strategy': 'kotegawa',
                'action': 'consider_shorting',
                'reason': 'Mean reversion can capture bounces'
            })
            recommendations.append({
                'strategy': 'wynn',
                'action': 'reduce_size',
                'reason': 'Momentum can be choppy in downtrends'
            })
            
        elif regime.regime == 'ranging':
            recommendations.append({
                'strategy': 'kotegawa',
                'action': 'increase_weight',
                'reason': 'Mean reversion works best in ranges'
            })
            recommendations.append({
                'strategy': 'scalper',
                'action': 'increase_frequency',
                'reason': 'Range-bound markets offer scalping opportunities'
            })
            
        elif regime.regime == 'volatile':
            recommendations.append({
                'strategy': 'all',
                'action': 'reduce_size',
                'reason': 'High volatility increases risk'
            })
            recommendations.append({
                'strategy': 'scalper',
                'action': 'tighten_stops',
                'reason': 'Wider ranges require tighter risk control'
            })
        
        return recommendations
    
    def generate_performance_report(self) -> str:
        """Generate comprehensive performance report."""
        report = []
        report.append("=" * 70)
        report.append("📊 STRATEGY PERFORMANCE REPORT")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 70)
        report.append("")
        
        # Strategy Performance
        report.append("🎯 STRATEGY PERFORMANCE:")
        report.append("-" * 70)
        
        for name, strategy in self.strategy_performance.items():
            report.append(f"\n{name} ({strategy.symbol}):")
            report.append(f"  Trades: {strategy.trades} | Wins: {strategy.wins} | Losses: {strategy.losses}")
            report.append(f"  P&L: ${strategy.total_pnl:,.2f} | Win Rate: {strategy.win_rate:.1%}")
            report.append(f"  Avg Profit: ${strategy.avg_profit:.2f} | Avg Loss: ${strategy.avg_loss:.2f}")
            report.append(f"  Profit Factor: {strategy.profit_factor:.2f}")
            
            # Add evaluation
            eval_result = self.evaluate_strategy(strategy)
            if eval_result['action_required']:
                report.append(f"  ⚠️  Issues: {', '.join(eval_result['issues'])}")
                report.append(f"  💡 Recommendations: {', '.join(eval_result['recommendations'])}")
        
        report.append("")
        report.append("=" * 70)
        
        return "\n".join(report)
    
    def log_recommendation(self, recommendation: Dict):
        """Log a recommendation for review."""
        recommendation['timestamp'] = datetime.now().isoformat()
        self.recommendations.append(recommendation)
        
        # Keep only last 100 recommendations
        if len(self.recommendations) > 100:
            self.recommendations = self.recommendations[-100:]
        
        logger.info(f"Recommendation: {recommendation}")
    
    def start_monitoring(self):
        """Start continuous monitoring."""
        self.running = True
        logger.info("🔍 Strategy monitoring started")
        
        while self.running:
            try:
                # Update every 15 minutes
                time.sleep(900)
                
                # Generate report
                report = self.generate_performance_report()
                logger.info("\n" + report)
                
                # Save to file
                with open('logs/performance_report.txt', 'w') as f:
                    f.write(report)
                    
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
    
    def stop(self):
        """Stop monitoring."""
        self.running = False
        logger.info("Monitoring stopped")

# Global instance
optimizer = StrategyOptimizer()

if __name__ == "__main__":
    optimizer.start_monitoring()
