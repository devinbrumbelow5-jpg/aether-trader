#!/usr/bin/env python3
"""
FAST POLLING TRADER - Multiple assets, 10-second checks
"""

import logging
import time
import sqlite3
from datetime import datetime
from typing import Optional, Dict, List
import statistics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('/root/.openclaw/workspace/pro-trader/logs/FAST_POLLING.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from core.ultra_rest_feed import CoinbaseFeed

class FastTrader:
    """Fast polling trader - checks every 10 seconds."""
    
    def __init__(self, name: str, symbol: str, strategy: str):
        self.name = name
        self.symbol = symbol
        self.strategy = strategy
        self.balance = 10000.0
        self.position = None
        self.trades = 0
        self.total_pnl = 0.0
        self.price_history = []
        self.feed = CoinbaseFeed()
        self.last_price = None
        
        # Ultra-aggressive thresholds
        if strategy == 'kotegawa':
            self.ma_period = 10  # Very short
            self.deviation = 0.0005  # 0.05%
        elif strategy == 'wynn':
            self.momentum_window = 5
            self.momentum_threshold = 0.0003  # 0.03%
        else:  # scalper
            self.profit_target = 0.001  # 0.1%
        
    def get_price(self) -> Optional[float]:
        """Get current price."""
        try:
            tick = self.feed._fetch_tick(self.symbol)
            if tick:
                return tick.price
        except Exception as e:
            logger.debug(f"Price error: {e}")
        return None
    
    def check_signal(self, price: float) -> Optional[str]:
        """Check for trade signal."""
        self.price_history.append(price)
        if len(self.price_history) > 50:
            self.price_history = self.price_history[-50:]
        
        if len(self.price_history) < 5:
            return None
        
        if self.strategy == 'kotegawa':
            # Mean reversion - buy dips
            ma = sum(self.price_history[-self.ma_period:]) / min(len(self.price_history), self.ma_period)
            deviation = (price - ma) / ma
            
            if deviation < -self.deviation and self.position is None:
                return 'BUY'
            elif self.position and (deviation > -self.deviation/3 or price > self.position['entry'] * 1.002):
                return 'SELL'
                
        elif self.strategy == 'wynn':
            # Momentum
            if len(self.price_history) >= self.momentum_window:
                old = self.price_history[-self.momentum_window]
                momentum = (price - old) / old
                
                if momentum > self.momentum_threshold and self.position is None:
                    return 'BUY'
                elif self.position and (momentum < 0 or price > self.position['entry'] * 1.001):
                    return 'SELL'
        
        else:  # scalper
            if self.position is None:
                return 'BUY'
            elif self.position and price > self.position['entry'] * (1 + self.profit_target):
                return 'SELL'
        
        return None
    
    def execute_trade(self, signal: str, price: float):
        """Execute trade."""
        timestamp = datetime.now().strftime('%H:%M:%S')
        
        if signal == 'BUY' and self.position is None:
            self.position = {'entry': price, 'time': timestamp}
            logger.info(f"🔵 {self.name}: BUY {self.symbol} @ ${price:,.2f}")
            self.log_trade('BUY', price, 0)
            
        elif signal == 'SELL' and self.position:
            entry = self.position['entry']
            pnl = price - entry
            self.total_pnl += pnl
            self.trades += 1
            emoji = "🟢" if pnl > 0 else "🔴"
            logger.info(f"{emoji} {self.name}: SELL @ ${price:,.2f} | P&L: ${pnl:,.2f} | Total: ${self.total_pnl:,.2f}")
            self.log_trade('SELL', price, pnl)
            self.position = None
    
    def log_trade(self, side: str, price: float, pnl: float):
        """Log to database."""
        try:
            conn = sqlite3.connect('/root/.openclaw/workspace/pro-trader/data/fast_trades.db')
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
                'INSERT INTO trades VALUES (NULL, ?, ?, ?, ?, ?, ?)',
                (datetime.now().isoformat(), self.name, self.symbol, side, price, pnl)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            pass
    
    def run_cycle(self):
        """One trading cycle."""
        price = self.get_price()
        if price:
            signal = self.check_signal(price)
            if signal:
                self.execute_trade(signal, price)
            
            status = f"HOLD @ ${self.position['entry']:,.2f}" if self.position else "WAITING"
            if self.trades > 0:
                logger.info(f"{self.name} | {self.symbol} | ${price:,.2f} | {status} | Trades: {self.trades} | PnL: ${self.total_pnl:+.2f}")

def main():
    """Main fast trader."""
    logger.info("="*70)
    logger.info("FAST POLLING TRADER - 10 SECOND INTERVALS")
    logger.info("="*70)
    
    # 12 traders across 4 assets
    traders = [
        FastTrader('Fast_KOT_BTC', 'BTC', 'kotegawa'),
        FastTrader('Fast_WYN_BTC', 'BTC', 'wynn'),
        FastTrader('Fast_SCL_BTC', 'BTC', 'scalper'),
        FastTrader('Fast_KOT_ETH', 'ETH', 'kotegawa'),
        FastTrader('Fast_WYN_ETH', 'ETH', 'wynn'),
        FastTrader('Fast_SCL_ETH', 'ETH', 'scalper'),
        FastTrader('Fast_KOT_SOL', 'SOL', 'kotegawa'),
        FastTrader('Fast_WYN_SOL', 'SOL', 'wynn'),
        FastTrader('Fast_SCL_SOL', 'SOL', 'scalper'),
        FastTrader('Fast_KOT_XRP', 'XRP', 'kotegawa'),
        FastTrader('Fast_WYN_XRP', 'XRP', 'wynn'),
        FastTrader('Fast_SCL_XRP', 'XRP', 'scalper'),
    ]
    
    logger.info(f"Started {len(traders)} traders")
    logger.info("Checking prices every 10 seconds...")
    
    cycle = 0
    try:
        while True:
            cycle += 1
            for trader in traders:
                trader.run_cycle()
            
            if cycle % 6 == 0:  # Every minute
                total_trades = sum(t.trades for t in traders)
                total_pnl = sum(t.total_pnl for t in traders)
                logger.info(f"📊 MINUTE SUMMARY | Trades: {total_trades} | PnL: ${total_pnl:+.2f}")
            
            time.sleep(10)
            
    except KeyboardInterrupt:
        logger.info("Stopping...")

if __name__ == '__main__':
    main()
