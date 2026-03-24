#!/usr/bin/env python3
"""
AGGRESSIVE THRESHOLD TEST - Verify trades actually execute
Lowered thresholds to generate signals quickly
"""

import logging
import time
import json
import sqlite3
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('/root/.openclaw/workspace/pro-trader/logs/AGGRESSIVE_TEST.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from agents.production_agents import production_manager
from core.production_feed import production_feed

def init_db():
    conn = sqlite3.connect('/root/.openclaw/workspace/pro-trader/data/test_trades.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            agent_name TEXT,
            symbol TEXT,
            side TEXT,
            price REAL,
            pnl REAL
        )
    ''')
    conn.commit()
    conn.close()

class AggressiveTestAgent:
    """Simplified agent with very low thresholds to test execution."""
    
    def __init__(self, name, symbol):
        self.name = name
        self.symbol = symbol
        self.balance = 10000
        self.position = None
        self.trades = 0
        self.total_pnl = 0
        self.last_price = None
        
    def on_tick(self, tick):
        """Very aggressive threshold - just 0.05% move triggers trade."""
        if tick.symbol != self.symbol:
            return
            
        current = tick.price
        
        if self.last_price is None:
            self.last_price = current
            return
            
        change_pct = (current - self.last_price) / self.last_price
        
        # VERY AGGRESSIVE: 0.05% move triggers trade
        if abs(change_pct) >= 0.0005:  # 0.05%
            if self.position is None:
                # Buy on any move
                side = 'BUY'
                self.position = {
                    'entry': current,
                    'side': side
                }
                self.trades += 1
                logger.info(f"🔵 {self.name}: {side} {self.symbol} @ ${current:,.2f} (move: {change_pct*100:.3f}%)")
                self.log_trade(side, current, 0)
                
            elif self.position:
                # Sell after any move while in position
                entry = self.position['entry']
                pnl = current - entry
                side = 'SELL'
                self.total_pnl += pnl
                emoji = "🟢" if pnl > 0 else "🔴"
                logger.info(f"{emoji} {self.name}: {side} @ ${current:,.2f} | P&L: ${pnl:,.2f}")
                self.log_trade(side, current, pnl)
                self.position = None
                self.trades += 1
        
        self.last_price = current
    
    def log_trade(self, side, price, pnl):
        conn = sqlite3.connect('/root/.openclaw/workspace/pro-trader/data/test_trades.db')
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO trades (timestamp, agent_name, symbol, side, price, pnl) VALUES (?, ?, ?, ?, ?, ?)',
            (datetime.now().isoformat(), self.name, self.symbol, side, price, pnl)
        )
        conn.commit()
        conn.close()

def main():
    logger.info("="*70)
    logger.info("AGGRESSIVE THRESHOLD TEST - 0.05% MOVE TRIGGERS TRADE")
    logger.info("="*70)
    
    init_db()
    
    # Create simple aggressive agents
    agents = {
        'Test_BTC': AggressiveTestAgent('Test_BTC', 'BTC'),
        'Test_ETH': AggressiveTestAgent('Test_ETH', 'ETH'),
    }
    
    def on_tick(tick):
        for agent in agents.values():
            agent.on_tick(tick)
    
    # Setup feed
    production_feed.subscribe(['BTC', 'ETH'])
    production_feed.register_callback(on_tick)
    production_feed.start()
    
    logger.info("Feed started - waiting for price moves...")
    
    try:
        while True:
            time.sleep(30)
            for name, agent in agents.items():
                logger.info(f"{name}: Trades={agent.trades}, PnL=${agent.total_pnl:,.2f}, "
                           f"Position={'Holding' if agent.position else 'None'}")
    except KeyboardInterrupt:
        logger.info("Stopping...")
        production_feed.stop()

if __name__ == '__main__':
    main()
