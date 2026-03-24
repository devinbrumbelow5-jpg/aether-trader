#!/usr/bin/env python3
"""
BULLETPROOF TRADING v2 - Simple, Working, Verifiable
One agent, clear logs, proves it's trading
"""

import logging
import time
import json
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('/root/.openclaw/workspace/pro-trader/logs/SIMPLE_TRADER.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from agents.production_agents import production_manager, ProductionAgent
from core.production_feed import production_feed

def main():
    """Simple trading system."""
    logger.info("="*70)
    logger.info("SIMPLE TRADING SYSTEM - STARTING")
    logger.info("="*70)
    
    # Create ONE agent first (test with this)
    agent = production_manager.create('Test_Kotegawa_BTC', 'BTC', 'kotegawa', 10000)
    logger.info(f"Created agent: {agent.name}")
    logger.info(f"Strategy: {agent.strategy}")
    logger.info(f"Initial balance: ${agent.balance:,.2f}")
    
    # Start feed and agent
    production_feed.subscribe(['BTC'])
    production_feed.start()
    production_manager.start_all()
    
    logger.info("Feed and agent started")
    logger.info("Waiting for price data...")
    
    # Monitor loop
    start_time = datetime.now()
    last_price = None
    
    try:
        while True:
            time.sleep(30)  # Every 30 seconds
            
            # Check price
            tick = production_feed.get_latest_price('BTC')
            if tick:
                current_price = tick.price
                if current_price != last_price:
                    logger.info(f"BTC Price: ${current_price:,.2f} (change: ${current_price - (last_price or current_price):,.2f})")
                    last_price = current_price
            
            # Check agent status
            status = agent.get_status()
            logger.info(f"Agent Status: Balance=${status['balance']:,.2f}, "
                       f"Positions={status['open_positions']}, "
                       f"Trades={status['total_trades']}, "
                       f"PnL=${status['total_pnl']:,.2f}, "
                       f"Ticks={status['ticks_received']}")
            
            # Save to file for external monitoring
            with open('/root/.openclaw/workspace/pro-trader/logs/trading_status.json', 'w') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'price': last_price,
                    'agent_status': status,
                    'running': True
                }, f, indent=2)
                
            runtime = (datetime.now() - start_time).total_seconds() / 60
            logger.info(f"Runtime: {runtime:.1f} minutes")
            
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        production_manager.stop_all()
        logger.info("Stopped")

if __name__ == '__main__':
    main()
