#!/usr/bin/env python3
"""
MULTI-AGENT TRADING SYSTEM with Notifications
8 agents, trade alerts, persistent logging
"""

import logging
import time
import json
import sqlite3
from datetime import datetime
from typing import Dict, List

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('/root/.openclaw/workspace/pro-trader/logs/MULTI_AGENT.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from agents.production_agents import production_manager
from core.production_feed import production_feed

# AGENT CONFIGURATION
AGENTS_CONFIG = [
    ('Aggressive_Kotegawa_BTC', 'BTC', 'kotegawa'),
    ('Aggressive_Kotegawa_ETH', 'ETH', 'kotegawa'),
    ('Aggressive_Wynn_BTC', 'BTC', 'wynn'),
    ('Aggressive_Wynn_ETH', 'ETH', 'wynn'),
    ('Aggressive_Wynn_SOL', 'SOL', 'wynn'),
    ('Aggressive_Wynn_XRP', 'XRP', 'wynn'),
    ('Aggressive_Scalper_BTC', 'BTC', 'scalper'),
    ('Aggressive_Scalper_ETH', 'ETH', 'scalper'),
]

def init_database():
    """Create database for trades."""
    conn = sqlite3.connect('/root/.openclaw/workspace/pro-trader/data/trading.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            agent_name TEXT,
            symbol TEXT,
            side TEXT,
            price REAL,
            size REAL,
            pnl REAL,
            reason TEXT
        )
    ''')
    conn.commit()
    conn.close()
    logger.info("Database initialized")

def log_trade(agent_name: str, symbol: str, side: str, price: float, size: float, pnl: float, reason: str):
    """Log trade to database and notify."""
    conn = sqlite3.connect('/root/.openclaw/workspace/pro-trader/data/trading.db')
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    
    cursor.execute('''
        INSERT INTO trades (timestamp, agent_name, symbol, side, price, size, pnl, reason)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (timestamp, agent_name, symbol, side, price, size, pnl, reason))
    conn.commit()
    conn.close()
    
    # NOTIFICATION LOG
    emoji = "🟢" if side == 'SELL' and pnl > 0 else "🔴" if side == 'SELL' else "🔵"
    notification = f"""
{'='*70}
{emoji} TRADE ALERT - {datetime.now().strftime('%H:%M:%S')}
{'='*70}
Agent: {agent_name}
Symbol: {symbol}
Side: {side}
Price: ${price:,.2f}
Size: {size:.4f}
P&L: ${pnl:,.2f}
Reason: {reason}
{'='*70}
    """
    logger.info(notification)
    
    # Save notification for external alerting
    with open('/root/.openclaw/workspace/pro-trader/logs/trade_alerts.log', 'a') as f:
        f.write(f"{timestamp} | {agent_name} | {side} | {symbol} | ${price:,.2f} | ${pnl:,.2f}\n")

def monitor_trades():
    """Monitor all agents for trade executions."""
    last_trade_counts = {}
    
    while True:
        time.sleep(10)  # Check every 10 seconds
        
        for name, agent in production_manager.agents.items():
            current_trades = agent.winning_trades + agent.losing_trades
            
            if name not in last_trade_counts:
                last_trade_counts[name] = current_trades
            
            if current_trades > last_trade_counts[name]:
                # New trade detected!
                last_trade = agent.trades[-1] if agent.trades else None
                if last_trade:
                    log_trade(
                        agent_name=name,
                        symbol=agent.symbol,
                        side=last_trade.get('side', 'UNKNOWN'),
                        price=last_trade.get('price', 0),
                        size=last_trade.get('size', 0),
                        pnl=last_trade.get('pnl', 0),
                        reason=last_trade.get('reason', 'Unknown')
                    )
                last_trade_counts[name] = current_trades

def main():
    """Main trading system."""
    logger.info("="*70)
    logger.info("MULTI-AGENT TRADING SYSTEM - 8 AGENTS ACTIVE")
    logger.info("="*70)
    
    init_database()
    
    # Create all 8 agents
    symbols = set()
    for name, symbol, strategy in AGENTS_CONFIG:
        production_manager.create(name, symbol, strategy, 10000)
        symbols.add(symbol)
        logger.info(f"Created: {name} ({symbol}, {strategy})")
    
    # Start feed with all symbols
    production_feed.subscribe(list(symbols))
    production_feed.start()
    production_manager.start_all()
    
    logger.info(f"\n{'='*70}")
    logger.info(f"ALL SYSTEMS OPERATIONAL")
    logger.info(f"Agents: {len(AGENTS_CONFIG)}")
    logger.info(f"Assets: {', '.join(symbols)}")
    logger.info(f"Trade notifications: ENABLED")
    logger.info(f"{'='*70}\n")
    
    # Start monitoring in main thread
    monitor_trades()

if __name__ == '__main__':
    main()
