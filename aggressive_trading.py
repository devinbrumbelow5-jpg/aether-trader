#!/usr/bin/env python3
"""
AGGRESSIVE Trading Session - Continuous until stopped.
More sensitive triggers, faster trading.
"""

import logging
import time
import json
from datetime import datetime, timedelta
import threading

# Setup logging first
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/aggressive_session.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from agents.production_agents import production_manager, ProductionAgent
from core.production_feed import production_feed

# More aggressive strategy parameters
AGGRESSIVE_CONFIG = {
    'kotegawa': {
        'ma_period': 100,  # Was 500 - faster signals
        'deviation_threshold': 0.0015,  # Was 0.003 - more sensitive
        'risk_per_trade': 0.08,  # Was 0.05 - bigger positions
        'max_positions': 3,  # Was 2
    },
    'wynn': {
        'momentum_window': 50,  # Was 200 - faster momentum detection
        'volume_threshold': 1.2,  # Was 1.5 - easier to trigger
        'risk_per_trade': 0.06,  # Was 0.03
        'max_positions': 3,  # Was 2
    },
    'scalper': {
        'spread_threshold': 0.002,  # Was 0.001 - slightly tighter
        'profit_target': 0.0015,  # Was 0.002 - quicker profits
        'stop_loss': 0.0008,  # Was 0.001 - tighter stops
        'risk_per_trade': 0.03,  # Was 0.01
        'max_positions': 5,  # Was 3
        'hold_time_max': 30,  # Was 60 seconds - faster turnover
    }
}

logger.info('='*60)
logger.info('🔥 AGGRESSIVE TRADING SESSION - CONTINUOUS')
logger.info('Assets: BTC, ETH, SOL, XRP, ADA')
logger.info('Updates every hour until stopped')
logger.info('='*60)

# Create agents with aggressive settings
AGENTS_CONFIG = [
    {'name': 'Aggressive_Kotegawa_BTC', 'symbol': 'BTC', 'strategy': 'kotegawa', 'balance': 10000},
    {'name': 'Aggressive_Kotegawa_ETH', 'symbol': 'ETH', 'strategy': 'kotegawa', 'balance': 10000},
    {'name': 'Aggressive_Wynn_BTC', 'symbol': 'BTC', 'strategy': 'wynn', 'balance': 10000},
    {'name': 'Aggressive_Wynn_ETH', 'symbol': 'ETH', 'strategy': 'wynn', 'balance': 10000},
    {'name': 'Aggressive_Wynn_SOL', 'symbol': 'SOL', 'strategy': 'wynn', 'balance': 10000},
    {'name': 'Aggressive_Wynn_XRP', 'symbol': 'XRP', 'strategy': 'wynn', 'balance': 10000},
    {'name': 'Aggressive_Scalper_BTC', 'symbol': 'BTC', 'strategy': 'scalper', 'balance': 10000},
    {'name': 'Aggressive_Scalper_ETH', 'symbol': 'ETH', 'strategy': 'scalper', 'balance': 10000},
]

# Create agents using production_manager.create (proper initialization)
for config in AGENTS_CONFIG:
    agent = production_manager.create(
        config['name'],
        config['symbol'],
        config['strategy'],
        config['balance']
    )
    
    # Apply aggressive config
    strategy = config['strategy']
    if strategy in AGGRESSIVE_CONFIG:
        for key, value in AGGRESSIVE_CONFIG[strategy].items():
            setattr(agent, key, value)
    
    logger.info(f"Created agent: {config['name']} for {config['symbol']}")

# Start
production_manager.start_all()

# Track hourly stats
start_time = datetime.now()
hourly_reports = []

logger.info(f'Started at: {start_time}')
logger.info(f'Agents: {len(agents)} active')
logger.info('')

# Run until stopped
try:
    while True:
        time.sleep(3600)  # Every hour
        
        elapsed = datetime.now() - start_time
        hours = int(elapsed.total_seconds() / 3600)
        
        # Get stats
        agent_stats = production_manager.get_status()
        total_trades = sum(a['total_trades'] for a in agent_stats)
        total_pnl = sum(a['total_pnl'] for a in agent_stats)
        open_positions = sum(a['open_positions'] for a in agent_stats)
        
        # Log hourly report
        logger.info('='*60)
        logger.info(f'⏰ HOUR {hours} UPDATE')
        logger.info('='*60)
        logger.info(f'Total Trades: {total_trades}')
        logger.info(f'Total P&L: ${total_pnl:,.2f}')
        logger.info(f'Open Positions: {open_positions}')
        logger.info('')
        logger.info('Per Agent:')
        for stat in agent_stats:
            logger.info(f"  {stat['name']}: {stat['total_trades']} trades, P&L ${stat['total_pnl']:,.2f}")
        logger.info('='*60)
        
        # Save report
        report = {
            'hour': hours,
            'timestamp': datetime.now().isoformat(),
            'total_trades': total_trades,
            'total_pnl': total_pnl,
            'open_positions': open_positions,
            'agents': agent_stats
        }
        hourly_reports.append(report)
        
        with open('logs/hourly_reports.json', 'w') as f:
            json.dump(hourly_reports, f, indent=2)

except KeyboardInterrupt:
    logger.info('='*60)
    logger.info('🛑 SESSION STOPPED BY USER')
    logger.info('='*60)
    
    # Final stats
    agent_stats = production_manager.get_status()
    total_trades = sum(a['total_trades'] for a in agent_stats)
    total_pnl = sum(a['total_pnl'] for a in agent_stats)
    
    logger.info(f'Total Session Trades: {total_trades}')
    logger.info(f'Total Session P&L: ${total_pnl:,.2f}')
    logger.info('Final Agent Status:')
    for stat in agent_stats:
        logger.info(f"  {stat['name']}: {stat['total_trades']} trades, ${stat['total_pnl']:,.2f}")
    
    production_manager.stop_all()
    logger.info('All agents stopped')
