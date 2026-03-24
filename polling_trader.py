#!/usr/bin/env python3
"""
POLLING TRADER - Agents check prices directly
No callbacks, no dependencies, just simple polling
"""

import logging
import time
import sqlite3
from datetime import datetime
from typing import Optional
import statistics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('/root/.openclaw/workspace/pro-trader/logs/POLLING_TRADER.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from core.production_feed import production_feed
from core.ultra_rest_feed import CoinbaseFeed

class PollingTrader:
    """Simple trader that polls for prices every 30 seconds."""
    
    def __init__(self, name: str, symbol: str, strategy: str):
        self.name = name
        self.symbol = symbol
        self.strategy = strategy
        self.balance = 10000.0
        self.position = None
        self.trades = 0
        self.total_pnl = 0.0
        self.price_history = []
        
        # Aggressive thresholds
        if strategy == 'kotegawa':
            self.ma_period = 20  # Short MA
            self.deviation = 0.001  # 0.1% threshold
        elif strategy == 'wynn':
            self.momentum_window = 10
            self.momentum_threshold = 0.0005  # 0.05%
        else:  # scalper
            self.spread_threshold = 0.0003
        
        # Direct feed access
        self.feed = CoinbaseFeed()
        
    def get_price(self) -> Optional[float]:
        """Poll for current price directly."""
        try:
            tick = self.feed._fetch_tick(self.symbol)
            if tick:
                return tick.price
        except Exception as e:
            logger.error(f"Price fetch error: {e}")
        return None
    
    def check_signal(self, price: float) -> Optional[str]:
        """Check if we should trade."""
        self.price_history.append(price)
        if len(self.price_history) > 100:
            self.price_history = self.price_history[-100:]
        
        if len(self.price_history) < 10:
            return None
        
        if self.strategy == 'kotegawa':
            # Mean reversion
            ma = sum(self.price_history[-self.ma_period:]) / min(len(self.price_history), self.ma_period)
            deviation = (price - ma) / ma
            
            if deviation < -self.deviation and self.position is None:
                return 'BUY'
            elif self.position and deviation > -self.deviation/2:
                return 'SELL'
                
        elif self.strategy == 'wynn':
            # Momentum
            if len(self.price_history) >= self.momentum_window:
                old_price = self.price_history[-self.momentum_window]
                momentum = (price - old_price) / old_price
                
                if momentum > self.momentum_threshold and self.position is None:
                    return 'BUY'
                elif self.position and momentum < 0:
                    return 'SELL'
        
        return None
    
    def execute_trade(self, signal: str, price: float):
        """Execute trade and log."""
        if signal == 'BUY' and self.position is None:
            self.position = {'entry': price, 'time': datetime.now()}
            logger.info(f"🔵 {self.name}: BUY {self.symbol} @ ${price:,.2f}")
            self.log_trade('BUY', price, 0)
            
        elif signal == 'SELL' and self.position:
            entry = self.position['entry']
            pnl = price - entry
            self.total_pnl += pnl
            self.trades += 1
            emoji = "🟢" if pnl > 0 else "🔴"
            logger.info(f"{emoji} {self.name}: SELL @ ${price:,.2f} | P&L: ${pnl:,.2f}")
            self.log_trade('SELL', price, pnl)
            self.position = None
    
    def log_trade(self, side: str, price: float, pnl: float):
        """Log to database."""
        try:
            conn = sqlite3.connect('/root/.openclaw/workspace/pro-trader/data/polling_trades.db')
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
            cursor.execute(
                'INSERT INTO trades (timestamp, agent_name, symbol, side, price, pnl) VALUES (?, ?, ?, ?, ?, ?)',
                (datetime.now().isoformat(), self.name, self.symbol, side, price, pnl)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB error: {e}")
    
    def run_cycle(self):
        """One trading cycle."""
        price = self.get_price()
        if price:
            signal = self.check_signal(price)
            if signal:
                self.execute_trade(signal, price)
            status = f"Holding @ ${self.position['entry']:,.2f}" if self.position else "No position"
            logger.info(f"{self.name}: Price=${price:,.2f}, {status}, Trades={self.trades}, PnL=${self.total_pnl:,.2f}")
        else:
            logger.warning(f"{self.name}: No price data")

def main():
    """Main polling trader."""
    logger.info("="*70)
    logger.info("POLLING TRADER - Direct Price Checks")
    logger.info("="*70)
    
    # Create traders
    traders = [
        PollingTrader('Poll_BTC', 'BTC', 'kotegawa'),
        PollingTrader('Poll_ETH', 'ETH', 'wynn'),
    ]
    
    logger.info(f"Created {len(traders)} polling traders")
    logger.info("Checking prices every 30 seconds...")
    
    try:
        while True:
            for trader in traders:
                trader.run_cycle()
            time.sleep(30)
    except KeyboardInterrupt:
        logger.info("Stopping...")

if __name__ == '__main__':
    main()
