"""
Learning Loop module for continuous strategy improvement.
Analyzes trades, identifies mistakes, and optimizes parameters.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging
import json

from core.database import db
from strategies.builder import StrategyConfig

logger = logging.getLogger(__name__)


class TradeAnalyzer:
    """Analyze trades to identify patterns and mistakes."""
    
    def __init__(self):
        self.mistake_patterns = {
            'early_exit': 0,
            'late_exit': 0,
            'no_stop_loss': 0,
            'oversized_position': 0,
            'revenge_trading': 0,
            'ignoring_signal': 0,
            'deviation_from_strategy': 0,
        }
        logger.info("TradeAnalyzer initialized")
    
    def analyze_trade_sequence(self, trades: List[Dict]) -> Dict[str, Any]:
        """
        Analyze a sequence of trades for patterns.
        
        Args:
            trades: List of trade dictionaries
        
        Returns:
            Analysis results with identified mistakes and patterns
        """
        if not trades:
            return {'error': 'No trades to analyze'}
        
        df = pd.DataFrame(trades)
        
        # Convert timestamps
        for col in ['entry_time', 'exit_time']:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        
        analysis = {
            'total_trades': len(trades),
            'winning_trades': len(df[df['pnl'] > 0]),
            'losing_trades': len(df[df['pnl'] < 0]),
            'breakeven_trades': len(df[df['pnl'] == 0]),
            'mistakes': [],
            'patterns': {},
            'recommendations': []
        }
        
        # Calculate metrics
        df['duration'] = (df['exit_time'] - df['entry_time']).dt.total_seconds() / 3600  # hours
        df['abs_pnl'] = df['pnl'].abs()
        
        # Identify mistakes
        self._identify_early_exits(df, analysis)
        self._identify_missing_stops(df, analysis)
        self._identify_oversized_positions(df, analysis)
        self._identify_revenge_trading(df, analysis)
        self._identify_deviation_patterns(df, analysis)
        
        # Time-based patterns
        self._analyze_time_patterns(df, analysis)
        
        # Day of week analysis
        self._analyze_day_patterns(df, analysis)
        
        return analysis
    
    def _identify_early_exits(self, df: pd.DataFrame, analysis: Dict):
        """Identify trades that were exited too early."""
        winners = df[df['pnl'] > 0]
        if len(winners) > 0:
            avg_duration = winners['duration'].mean()
            quick_exits = winners[winners['duration'] < avg_duration * 0.3]
            
            if len(quick_exits) > len(winners) * 0.2:  # More than 20%
                analysis['mistakes'].append({
                    'type': 'early_exit',
                    'description': f'{len(quick_exits)} winning trades exited prematurely',
                    'severity': 'medium',
                    'suggestion': 'Consider holding winning trades longer or using trailing stops'
                })
    
    def _identify_missing_stops(self, df: pd.DataFrame, analysis: Dict):
        """Identify trades without proper stop losses."""
        if 'stop_loss' in df.columns:
            no_stop = df[df['stop_loss'].isna() | (df['stop_loss'] == 0)]
            if len(no_stop) > len(df) * 0.1:  # More than 10%
                analysis['mistakes'].append({
                    'type': 'no_stop_loss',
                    'description': f'{len(no_stop)} trades without stop losses',
                    'severity': 'high',
                    'suggestion': 'Always set stop losses before entering trades'
                })
    
    def _identify_oversized_positions(self, df: pd.DataFrame, analysis: Dict):
        """Identify oversized positions."""
        if 'quantity' in df.columns and 'entry_price' in df.columns:
            position_values = df['quantity'] * df['entry_price']
            avg_position = position_values.mean()
            oversized = df[position_values > avg_position * 2]
            
            if len(oversized) > 0:
                analysis['mistakes'].append({
                    'type': 'oversized_position',
                    'description': f'{len(oversized)} trades with excessive position sizes',
                    'severity': 'high',
                    'suggestion': 'Use consistent position sizing based on risk percentage'
                })
    
    def _identify_revenge_trading(self, df: pd.DataFrame, analysis: Dict):
        """Identify revenge trading patterns (trading immediately after losses)."""
        df_sorted = df.sort_values('entry_time')
        df_sorted['prev_pnl'] = df_sorted['pnl'].shift(1)
        df_sorted['time_since_last'] = df_sorted['entry_time'].diff().dt.total_seconds() / 60  # minutes
        
        revenge_trades = df_sorted[
            (df_sorted['prev_pnl'] < 0) & 
            (df_sorted['time_since_last'] < 30)  # Within 30 minutes
        ]
        
        if len(revenge_trades) > 2:
            revenge_win_rate = len(revenge_trades[revenge_trades['pnl'] > 0]) / len(revenge_trades)
            if revenge_win_rate < 0.4:  # Poor performance
                analysis['mistakes'].append({
                    'type': 'revenge_trading',
                    'description': f'{len(revenge_trades)} potential revenge trades with {revenge_win_rate*100:.0f}% win rate',
                    'severity': 'high',
                    'suggestion': 'Take a break after losses. Set minimum time between trades.'
                })
    
    def _identify_deviation_patterns(self, df: pd.DataFrame, analysis: Dict):
        """Identify deviation from strategy patterns."""
        if 'exit_reason' in df.columns:
            manual_exits = df[df['exit_reason'].str.contains('manual|emotion', case=False, na=False)]
            if len(manual_exits) > len(df) * 0.15:
                analysis['mistakes'].append({
                    'type': 'deviation_from_strategy',
                    'description': f'{len(manual_exits)} manual/emotional exits',
                    'severity': 'medium',
                    'suggestion': 'Stick to predetermined exit rules. Use automated exits where possible.'
                })
    
    def _analyze_time_patterns(self, df: pd.DataFrame, analysis: Dict):
        """Analyze performance by time of day."""
        df['hour'] = df['entry_time'].dt.hour
        hourly_performance = df.groupby('hour')['pnl'].agg(['mean', 'count', 'sum'])
        
        best_hours = hourly_performance[hourly_performance['count'] >= 3].nlargest(3, 'mean')
        worst_hours = hourly_performance[hourly_performance['count'] >= 3].nsmallest(3, 'mean')
        
        analysis['patterns']['best_hours'] = best_hours.index.tolist()
        analysis['patterns']['worst_hours'] = worst_hours.index.tolist()
    
    def _analyze_day_patterns(self, df: pd.DataFrame, analysis: Dict):
        """Analyze performance by day of week."""
        df['day_of_week'] = df['entry_time'].dt.day_name()
        daily_performance = df.groupby('day_of_week')['pnl'].agg(['mean', 'count', 'sum'])
        
        analysis['patterns']['day_performance'] = daily_performance.to_dict()


class ParameterOptimizer:
    """Optimize strategy parameters based on performance analysis."""
    
    def __init__(self):
        self.optimization_history = []
        logger.info("ParameterOptimizer initialized")
    
    def optimize_rsi_parameters(self, current_params: Dict, 
                              performance_data: Dict) -> Dict[str, Any]:
        """
        Optimize RSI parameters based on performance.
        
        Args:
            current_params: Current RSI parameters
            performance_data: Performance metrics
        
        Returns:
            Optimized parameters with reasoning
        """
        suggestions = []
        new_params = current_params.copy()
        
        win_rate = performance_data.get('win_rate', 0.5)
        
        # Adjust thresholds based on win rate
        if win_rate < 0.4:
            # Too many losses - widen thresholds
            new_params['oversold'] = max(20, current_params.get('oversold', 30) - 5)
            new_params['overbought'] = min(85, current_params.get('overbought', 70) + 5)
            suggestions.append("Widened RSI thresholds to reduce false signals")
        elif win_rate > 0.7:
            # Too selective - narrow thresholds
            new_params['oversold'] = min(35, current_params.get('oversold', 30) + 5)
            new_params['overbought'] = max(65, current_params.get('overbought', 70) - 5)
            suggestions.append("Narrowed RSI thresholds for more opportunities")
        
        return {
            'current_params': current_params,
            'suggested_params': new_params,
            'reasoning': suggestions,
            'expected_improvement': 'moderate'
        }
    
    def optimize_ma_parameters(self, current_params: Dict,
                              performance_data: Dict) -> Dict[str, Any]:
        """Optimize moving average parameters."""
        suggestions = []
        new_params = current_params.copy()
        
        total_trades = performance_data.get('total_trades', 0)
        
        if total_trades < 10:
            # Too few trades - faster MAs
            new_params['fast_period'] = max(5, current_params.get('fast_period', 20) - 5)
            new_params['slow_period'] = max(15, current_params.get('slow_period', 50) - 10)
            suggestions.append("Reduced MA periods to generate more signals")
        elif total_trades > 50:
            # Too many trades - slower MAs
            new_params['fast_period'] = min(30, current_params.get('fast_period', 20) + 5)
            new_params['slow_period'] = min(70, current_params.get('slow_period', 50) + 10)
            suggestions.append("Increased MA periods to filter noise")
        
        return {
            'current_params': current_params,
            'suggested_params': new_params,
            'reasoning': suggestions,
            'expected_improvement': 'moderate'
        }
    
    def optimize_position_sizing(self, current_risk: float,
                                  performance_data: Dict) -> Dict[str, Any]:
        """Optimize position sizing based on performance."""
        suggestions = []
        new_risk = current_risk
        
        max_drawdown = performance_data.get('max_drawdown', 0)
        sharpe = performance_data.get('sharpe_ratio', 1)
        
        if max_drawdown > 0.15:  # More than 15% drawdown
            new_risk = max(0.005, current_risk * 0.8)
            suggestions.append(f"Reduced risk per trade from {current_risk*100:.1f}% to {new_risk*100:.1f}% due to high drawdown")
        elif sharpe > 2 and max_drawdown < 0.05:
            # Good risk-adjusted returns - can increase size
            new_risk = min(0.05, current_risk * 1.2)
            suggestions.append(f"Increased risk per trade to {new_risk*100:.1f}% based on good Sharpe ratio")
        
        return {
            'current_risk': current_risk,
            'suggested_risk': new_risk,
            'reasoning': suggestions,
            'expected_improvement': 'significant' if max_drawdown > 0.15 else 'minor'
        }


class LearningLoop:
    """
    Main learning loop that continuously analyzes and improves strategies.
    """
    
    def __init__(self, review_interval: int = 10):
        """
        Initialize learning loop.
        
        Args:
            review_interval: Number of trades between reviews
        """
        self.review_interval = review_interval
        self.analyzer = TradeAnalyzer()
        self.optimizer = ParameterOptimizer()
        self.trade_count = 0
        self.last_review_trade_count = 0
        self.learning_history = []
        logger.info(f"LearningLoop initialized (review every {review_interval} trades)")
    
    def check_and_learn(self, strategy_name: str) -> Optional[Dict]:
        """
        Check if learning review is needed and perform analysis.
        
        Args:
            strategy_name: Name of strategy to analyze
        
        Returns:
            Learning analysis results or None if not enough trades
        """
        # Get recent trades
        trades = db.get_trade_history(strategy=strategy_name, limit=self.review_interval * 2)
        
        new_trades = len(trades) - self.last_review_trade_count
        
        if new_trades < self.review_interval:
            return None
        
        logger.info(f"Running learning analysis for {strategy_name} ({len(trades)} trades)")
        
        # Get backtest results for comparison
        backtests = db.get_backtest_results(strategy_name)
        
        # Analyze trades
        analysis = self.analyzer.analyze_trade_sequence(trades[-self.review_interval:])
        
        # Get current strategy config
        strategy = db.get_strategy(strategy_name)
        
        # Optimize parameters
        optimizations = self._generate_optimizations(strategy, analysis)
        
        # Create learning record
        learning_record = {
            'trades_analyzed': self.review_interval,
            'strategy_name': strategy_name,
            'performance_summary': {
                'win_rate': analysis.get('winning_trades', 0) / analysis.get('total_trades', 1),
                'mistakes_count': len(analysis.get('mistakes', [])),
                'avg_pnl': sum(t.get('pnl', 0) for t in trades[-self.review_interval:]) / self.review_interval
            },
            'mistakes_identified': analysis.get('mistakes', []),
            'parameter_adjustments': optimizations,
            'backtest_improvement': self._calculate_improvement(backtests),
            'notes': self._generate_notes(analysis, optimizations)
        }
        
        # Save to database
        db.save_learning_analysis(learning_record)
        
        # Update counters
        self.last_review_trade_count = len(trades)
        self.learning_history.append(learning_record)
        
        logger.info(f"Learning analysis complete for {strategy_name}")
        
        return learning_record
    
    def _generate_optimizations(self, strategy: Optional[Dict], 
                                 analysis: Dict) -> List[Dict]:
        """Generate parameter optimization suggestions."""
        optimizations = []
        
        if not strategy:
            return optimizations
        
        config = strategy.get('config', {})
        strategy_type = strategy.get('type', '')
        
        # Performance metrics for optimization
        perf_data = {
            'win_rate': analysis.get('winning_trades', 0) / analysis.get('total_trades', 1),
            'total_trades': analysis.get('total_trades', 0),
            'max_drawdown': 0.1,  # Placeholder
            'sharpe_ratio': 1.0   # Placeholder
        }
        
        # Type-specific optimizations
        if 'rsi' in strategy_type.lower():
            params = config.get('parameters', {})
            if 'period' in params:
                opt = self.optimizer.optimize_rsi_parameters(params, perf_data)
                optimizations.append(opt)
        
        elif 'ma' in strategy_type.lower() or 'moving' in strategy_type.lower():
            params = config.get('parameters', {})
            if 'fast_period' in params:
                opt = self.optimizer.optimize_ma_parameters(params, perf_data)
                optimizations.append(opt)
        
        # Risk optimization for all strategies
        risk_mgmt = config.get('risk_management', {})
        if 'risk_per_trade' in risk_mgmt:
            opt = self.optimizer.optimize_position_sizing(
                risk_mgmt['risk_per_trade'], perf_data
            )
            optimizations.append(opt)
        
        return optimizations
    
    def _calculate_improvement(self, backtests: List[Dict]) -> float:
        """Calculate backtest improvement over time."""
        if len(backtests) < 2:
            return 0.0
        
        recent_return = backtests[0].get('total_return', 0)
        older_return = backtests[-1].get('total_return', 0)
        
        return recent_return - older_return
    
    def _generate_notes(self, analysis: Dict, optimizations: List[Dict]) -> str:
        """Generate learning notes."""
        notes = []
        
        # Summary of mistakes
        mistakes = analysis.get('mistakes', [])
        if mistakes:
            notes.append(f"Identified {len(mistakes)} trading mistakes:")
            for m in mistakes[:3]:
                notes.append(f"- {m['type']}: {m['suggestion']}")
        
        # Optimization summary
        if optimizations:
            notes.append(f"\nSuggested {len(optimizations)} parameter adjustments")
        
        return "\n".join(notes)
    
    def get_learning_report(self, strategy_name: Optional[str] = None) -> str:
        """Generate a learning report."""
        history = db.get_learning_history(limit=20)
        
        if strategy_name:
            history = [h for h in history if h['strategy_name'] == strategy_name]
        
        if not history:
            return "No learning history available."
        
        report_lines = [
            "=" * 60,
            "LEARNING LOOP REPORT",
            "=" * 60,
            "",
            f"Total Learning Cycles: {len(history)}",
            "",
            "Recent Improvements:",
            "-" * 60
        ]
        
        for record in history[:5]:
            report_lines.append(f"\nStrategy: {record['strategy_name']}")
            report_lines.append(f"Date: {record['analysis_date']}")
            report_lines.append(f"Trades Analyzed: {record['trades_analyzed']}")
            
            perf = record.get('performance_summary', {})
            report_lines.append(f"Win Rate: {perf.get('win_rate', 0)*100:.1f}%")
            report_lines.append(f"Mistakes Found: {perf.get('mistakes_count', 0)}")
            
            if record.get('parameter_adjustments'):
                report_lines.append("Parameter Adjustments:")
                for adj in record['parameter_adjustments']:
                    report_lines.append(f"  - {adj.get('expected_improvement', 'unknown')} improvement expected")
            
            report_lines.append("")
        
        report_lines.append("-" * 60)
        
        return "\n".join(report_lines)


# Global learning loop
learning_loop = LearningLoop()