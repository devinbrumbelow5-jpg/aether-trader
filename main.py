#!/usr/bin/env python3
"""
Pro Trading Platform - Main Application
A professional-grade cryptocurrency paper trading platform with AI agents.

Usage:
    python main.py --mode backtest --symbol BTC --strategy ma_crossover
    python main.py --mode paper --balance 10000 --agents all
    python main.py --mode dashboard
    python main.py --mode learn
"""

import argparse
import sys
import logging
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import json

# Import core modules
from core.database import db
from core.data_fetcher import data_fetcher

# Import strategy modules
from strategies.builder import strategy_builder, StrategyConfig
from strategies.indicators import indicators

# Import analysis modules
from analysis.backtest_engine import backtest_engine, BacktestResult
from analysis.learning_loop import learning_loop

# Import risk module
from risk.calculator import risk_calculator

# Import alert module
from alerts.system import alert_system, AlertType

# Import agent module
from agents.trading_agents import (
    agent_manager, KotegawaMeanReversionAgent,
    WynnMomentumAgent, RotterScalpingAgent
)

# Import visualization
from visualization.charts import chart_generator

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/trading.log')
    ]
)
logger = logging.getLogger(__name__)


def setup_directories():
    """Create necessary directories."""
    dirs = ['data', 'data/cache', 'data/charts', 'logs', 'strategies/config']
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)
    logger.info("Directories initialized")


def run_backtest(args):
    """Run backtest for a strategy."""
    logger.info(f"Starting backtest: {args.strategy} on {args.symbol}")
    
    # Fetch data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=args.days)
    
    data = data_fetcher.fetch_data(
        args.symbol, 
        args.timeframe,
        start=start_date,
        end=end_date
    )
    
    if data.empty:
        logger.error(f"No data available for {args.symbol}")
        return
    
    # Calculate indicators
    data = indicators.calculate_all(data)
    
    # Run backtest based on strategy type
    result = None
    
    if args.strategy == 'ma_crossover':
        result = backtest_engine.run_ma_crossover_backtest(
            data, args.symbol,
            fast_period=args.fast or 20,
            slow_period=args.slow or 50,
            ma_type=args.ma_type or 'sma'
        )
    elif args.strategy == 'rsi':
        result = backtest_engine.run_rsi_backtest(
            data, args.symbol,
            period=args.rsi_period or 14,
            oversold=args.oversold or 30,
            overbought=args.overbought or 70
        )
    elif args.strategy == 'bollinger':
        result = backtest_engine.run_bollinger_backtest(
            data, args.symbol,
            period=args.bb_period or 20,
            std_dev=args.bb_std or 2.0
        )
    elif args.strategy == 'kotegawa':
        agent = KotegawaMeanReversionAgent(
            args.symbol, args.timeframe, args.balance
        )
        result = agent.run_backtest(data)
    elif args.strategy == 'wynn':
        agent = WynnMomentumAgent(
            args.symbol, args.timeframe, args.balance
        )
        result = agent.run_backtest(data)
    elif args.strategy == 'rotter':
        agent = RotterScalpingAgent(
            args.symbol, args.timeframe, args.balance
        )
        result = agent.run_backtest(data)
    
    if result:
        # Display results
        print("\n" + "="*60)
        print("BACKTEST RESULTS")
        print("="*60)
        print(f"Strategy: {args.strategy}")
        print(f"Symbol: {args.symbol}")
        print(f"Period: {args.days} days")
        print(f"Initial Balance: ${args.balance:,.2f}")
        print(f"Final Balance: ${result.metrics.get('final_balance', args.balance):,.2f}")
        print(f"Total Return: {result.metrics.get('total_return', 0):.2f}%")
        print(f"Total Trades: {result.metrics.get('total_trades', 0)}")
        print(f"Win Rate: {result.metrics.get('win_rate', 0)*100:.1f}%")
        print(f"Profit Factor: {result.metrics.get('profit_factor', 0):.2f}")
        print(f"Sharpe Ratio: {result.metrics.get('sharpe_ratio', 0):.2f}")
        print(f"Max Drawdown: {result.metrics.get('max_drawdown_percent', 0):.2f}%")
        print("="*60 + "\n")
        
        # Save to database
        config = {
            'strategy': args.strategy,
            'symbol': args.symbol,
            'timeframe': args.timeframe,
            'days': args.days
        }
        backtest_engine.save_result(
            result, args.strategy, args.symbol, args.timeframe,
            start_date, end_date, config
        )
        
        # Generate charts
        chart_path = chart_generator.create_performance_dashboard({
            'equity_curve': result.equity_curve,
            'timestamps': result.equity_timestamps,
            'trades': [],
            'metrics': result.metrics
        })
        logger.info(f"Chart saved: {chart_path}")


def run_paper_trading(args):
    """Run paper trading simulation."""
    logger.info("Starting paper trading mode")
    
    symbols = args.symbols.split(',') if args.symbols else ['BTC', 'ETH']
    
    # Create agents
    if args.agents == 'all' or 'kotegawa' in args.agents:
        for symbol in symbols:
            agent = agent_manager.create_kotegawa_agent(
                symbol, args.timeframe, args.balance
            )
            logger.info(f"Created Kotegawa agent for {symbol}")
    
    if args.agents == 'all' or 'wynn' in args.agents:
        for symbol in symbols:
            agent = agent_manager.create_wynn_agent(
                symbol, args.timeframe, args.balance
            )
            logger.info(f"Created Wynn agent for {symbol}")
    
    if args.agents == 'all' or 'rotter' in args.agents:
        for symbol in symbols:
            agent = agent_manager.create_rotter_agent(
                symbol, args.timeframe, args.balance
            )
            logger.info(f"Created Rotter agent for {symbol}")
    
    # Run backtest simulation for paper trading
    data_dict = {}
    for symbol in symbols:
        data = data_fetcher.fetch_data(
            symbol, args.timeframe,
            start=datetime.now() - timedelta(days=365)
        )
        if not data.empty:
            data = indicators.calculate_all(data)
            data_dict[symbol] = data
    
    # Run all agent backtests
    results = agent_manager.run_all_backtests(symbols, data_dict)
    
    # Display results
    print("\n" + "="*60)
    print("PAPER TRADING RESULTS")
    print("="*60)
    
    for agent_name, result in results.items():
        agent = agent_manager.get_agent(agent_name)
        if agent:
            print(f"\nAgent: {agent_name}")
            print(f"  Strategy: {agent.config.strategy_type}")
            print(f"  Symbol: {agent.config.symbol}")
            print(f"  Trades: {agent.trade_count}")
            print(f"  Win Rate: {agent.calculate_win_rate()*100:.1f}%")
            print(f"  Total P&L: ${agent.total_pnl:,.2f}")
            print(f"  Final Balance: ${agent.balance:,.2f}")
            print(f"  Return: {((agent.balance / args.balance) - 1)*100:.2f}%")
    
    print("="*60 + "\n")


def run_dashboard(args):
    """Generate trading dashboard."""
    logger.info("Generating dashboard")
    
    dashboard_path = chart_generator.create_full_dashboard()
    print(f"\nDashboard generated: {dashboard_path}")
    print("Open this file in your web browser to view the dashboard.\n")


def run_learning(args):
    """Run learning loop analysis."""
    logger.info("Running learning loop")
    
    strategies = db.get_all_strategies()
    
    if not strategies:
        print("\nNo strategies found. Run backtests first.\n")
        return
    
    for strategy in strategies:
        result = learning_loop.check_and_learn(strategy['name'])
        if result:
            print(f"\nLearning analysis for {strategy['name']}:")
            print(f"  Trades analyzed: {result['trades_analyzed']}")
            print(f"  Mistakes found: {len(result['mistakes_identified'])}")
            print(f"  Adjustments suggested: {len(result['parameter_adjustments'])}")
    
    # Print full report
    report = learning_loop.get_learning_report()
    print("\n" + report)


def create_default_strategy_configs():
    """Create default strategy configuration files."""
    config_dir = Path("strategies/config")
    config_dir.mkdir(parents=True, exist_ok=True)
    
    # Kotegawa Mean Reversion
    kotegawa = strategy_builder.create_mean_reversion_strategy(
        "Kotegawa_BTC", "BTC", "1d",
        ma_period=25, deviation_threshold=0.20
    )
    strategy_builder.save_strategy_to_file(kotegawa, config_dir / "kotegawa_btc.json")
    db.save_strategy(kotegawa.name, kotegawa.type, kotegawa.to_dict(), 
                     kotegawa.description, kotegawa.parameters)
    
    # Wynn Momentum
    wynn = strategy_builder.create_breakout_strategy(
        "Wynn_BTC", "BTC", "1h",
        lookback=20, volume_multiplier=1.5
    )
    strategy_builder.save_strategy_to_file(wynn, config_dir / "wynn_btc.json")
    db.save_strategy(wynn.name, wynn.type, wynn.to_dict(),
                     wynn.description, wynn.parameters)
    
    # Rotter Scalping
    rotter = strategy_builder.create_ma_crossover_strategy(
        "Rotter_BTC", "BTC", "5m",
        fast_period=10, slow_period=20, ma_type='ema'
    )
    strategy_builder.save_strategy_to_file(rotter, config_dir / "rotter_btc.json")
    db.save_strategy(rotter.name, rotter.type, rotter.to_dict(),
                     rotter.description, rotter.parameters)
    
    # RSI Strategy
    rsi = strategy_builder.create_rsi_strategy(
        "RSI_BTC", "BTC", "1h",
        period=14, oversold=30, overbought=70
    )
    strategy_builder.save_strategy_to_file(rsi, config_dir / "rsi_btc.json")
    db.save_strategy(rsi.name, rsi.type, rsi.to_dict(),
                     rsi.description, rsi.parameters)
    
    logger.info("Default strategy configs created")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Pro Trading Platform - Professional Cryptocurrency Trading System'
    )
    
    parser.add_argument('--mode', choices=['backtest', 'paper', 'dashboard', 'learn'],
                       default='dashboard', help='Operating mode')
    parser.add_argument('--symbol', default='BTC', help='Trading symbol (e.g., BTC, ETH)')
    parser.add_argument('--symbols', help='Comma-separated list of symbols')
    parser.add_argument('--strategy', default='ma_crossover',
                       help='Strategy name (ma_crossover, rsi, bollinger, kotegawa, wynn, rotter)')
    parser.add_argument('--timeframe', default='1d',
                       help='Timeframe (1m, 5m, 15m, 1h, 4h, 1d)')
    parser.add_argument('--days', type=int, default=365,
                       help='Number of days for backtest')
    parser.add_argument('--balance', type=float, default=10000.0,
                       help='Initial balance')
    parser.add_argument('--agents', default='all',
                       help='Agents to run (all, kotegawa, wynn, rotter)')
    
    # Strategy-specific parameters
    parser.add_argument('--fast', type=int, help='Fast MA period')
    parser.add_argument('--slow', type=int, help='Slow MA period')
    parser.add_argument('--ma-type', choices=['sma', 'ema'], help='MA type')
    parser.add_argument('--rsi-period', type=int, help='RSI period')
    parser.add_argument('--oversold', type=int, help='RSI oversold level')
    parser.add_argument('--overbought', type=int, help='RSI overbought level')
    parser.add_argument('--bb-period', type=int, help='Bollinger Bands period')
    parser.add_argument('--bb-std', type=float, help='Bollinger Bands std dev')
    
    args = parser.parse_args()
    
    # Setup
    setup_directories()
    create_default_strategy_configs()
    
    # Run based on mode
    try:
        if args.mode == 'backtest':
            run_backtest(args)
        elif args.mode == 'paper':
            run_paper_trading(args)
        elif args.mode == 'dashboard':
            run_dashboard(args)
        elif args.mode == 'learn':
            run_learning(args)
    except Exception as e:
        logger.error(f"Error in {args.mode} mode: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    main()