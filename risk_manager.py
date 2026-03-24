"""
Risk Manager - Advanced Risk Management System
Portfolio heat monitoring, Kelly Criterion, ATR stop-losses, circuit breakers
"""
import logging
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import sqlite3
import os

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class Position:
    symbol: str
    side: str # 'BUY' or 'SELL'
    entry_price: float
    size: float
    timestamp: datetime
    stop_loss: float = None
    take_profit: float = None

class RiskManager:
    _instance = None # For singleton

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(RiskManager, cls).__new__(cls)
        return cls._instance

    def __init__(self, max_exposure=0.8, max_daily_loss=500, max_drawdown=0.10,
                 db_path: str = '/root/.openclaw/workspace/Aether-Trader/data/commander.db',
                 **kwargs): # ← Accept and ignore extra args like account_balance
        # Ignore legacy args for compatibility
        if 'account_balance' in kwargs:
            logger.info("Ignoring legacy account_balance parameter (using DB equity tracking)")

        self.db_path = db_path
        self.positions: Dict[str, Position] = {} # symbol -> Position (expand key if needed)

        self.daily_stats = {
            'date': datetime.now().date(),
            'total_pnl': 0.0,
            'trades': 0,
            'losses': 0,
            'wins': 0
        }

        # Risk limits
        self.max_portfolio_heat = max_exposure
        self.max_drawdown_pct = max_drawdown * 100 # to percent
        self.max_daily_loss = max_daily_loss
        self.kelly_fraction = 0.5

        # State
        self.circuit_breaker_triggered = False
        self.starting_equity = 6000.0  # 12 bots × $500 = $6,000 total account
        self.peak_equity = self.starting_equity

        self._ensure_db_schema()
        self._load_state()

    def _ensure_db_schema(self):
        try:
            conn = sqlite3.connect(self.db_path, timeout=15)
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    symbol TEXT,
                    side TEXT,
                    price REAL,
                    size REAL,
                    pnl REAL DEFAULT 0
                )
            ''')
            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"DB schema creation failed: {e}")
        finally:
            conn.close()

    def _load_state(self):
        try:
            conn = sqlite3.connect(self.db_path, timeout=15)
            cursor = conn.cursor()
            cursor.execute("SELECT SUM(pnl) FROM trades")
            total_pnl = cursor.fetchone()[0] or 0.0
            self.starting_equity += total_pnl # Cumulative adjustment
            self.peak_equity = max(self.peak_equity, self.starting_equity)
        except Exception as e:
            logger.warning(f"Could not load equity state: {e}")
        finally:
            conn.close()

    def calculate_atr(self, prices: List[float], period: int = 14) -> float:
        if len(prices) < period + 1:
            return 0.0
        tr_values = []
        for i in range(1, len(prices)):
            high = prices[i]
            low = prices[i]
            prev_close = prices[i-1]
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            tr_values.append(tr)
        return np.mean(tr_values[-period:]) if tr_values else 0.0

    def calculate_adx(self, prices: List[float], period: int = 14) -> Tuple[float, float, float]:
        if len(prices) < period * 2:
            return 25.0, 25.0, 25.0
        returns = np.diff(prices) / prices[:-1]
        volatility = np.std(returns) if len(returns) > 0 else 0.01
        plus_di = 25.0 + (volatility * 100)
        minus_di = 25.0 - (volatility * 100)
        adx = abs(plus_di - minus_di)
        return adx, plus_di, minus_di

    def detect_market_regime(self, prices: List[float]) -> str:
        adx, _, _ = self.calculate_adx(prices)
        atr = self.calculate_atr(prices, 14)
        if len(prices) >= 30:
            recent_atr = self.calculate_atr(prices[-30:], 14)
            avg_atr = np.mean([self.calculate_atr(prices[max(0, i):i+15], 14)
                               for i in range(0, len(prices), 15) if i+15 <= len(prices)])
            atr_spike = recent_atr > avg_atr * 1.5 if avg_atr > 0 else False
        else:
            atr_spike = False
        if atr_spike:
            return 'VOLATILE'
        elif adx > 25:
            return 'TRENDING'
        return 'RANGING'

    def calculate_kelly_criterion(self, win_rate: float, avg_win: float, avg_loss: float) -> float:
        if avg_loss <= 0:
            return 0.25
        win_loss_ratio = avg_win / avg_loss
        kelly_pct = win_rate - ((1 - win_rate) / win_loss_ratio)
        return max(0.0, min(kelly_pct * self.kelly_fraction, 0.5))

    def get_position_size(self, symbol: str, entry_price: float,
                          stop_loss: float, account_balance: float) -> Tuple[float, float]:
        try:
            conn = sqlite3.connect(self.db_path, timeout=15)
            cursor = conn.cursor()
            cursor.execute(
                '''SELECT pnl FROM trades
                   WHERE symbol = ? AND pnl != 0
                   ORDER BY timestamp DESC LIMIT 50''',
                (symbol,)
            )
            pnls = [row[0] for row in cursor.fetchall()]
            conn.close()

            if len(pnls) >= 10:
                wins = [p for p in pnls if p > 0]
                losses = [p for p in pnls if p < 0]
                win_rate = len(wins) / len(pnls)
                avg_win = np.mean(wins) if wins else 0
                avg_loss = abs(np.mean(losses)) if losses else 1
                kelly_pct = self.calculate_kelly_criterion(win_rate, avg_win, avg_loss)
            else:
                kelly_pct = 0.02

            risk_amount = account_balance * kelly_pct
            price_risk = abs(entry_price - stop_loss) / entry_price if stop_loss and entry_price else 0.02
            position_size = risk_amount / price_risk if price_risk > 0 else account_balance * 0.02
            max_position = account_balance * 0.10
            return min(position_size, max_position), kelly_pct

        except Exception as e:
            logger.error(f"Position size calculation failed: {e}")
            return account_balance * 0.02, 0.02

    def get_portfolio_heat(self) -> Tuple[float, float]:
        if not self.positions:
            return 0.0, 0.0
        total_exposure = sum(pos.size * pos.entry_price for pos in self.positions.values())
        current_equity = self.get_current_equity() or 1.0
        heat_ratio = total_exposure / current_equity
        return heat_ratio, total_exposure

    def get_current_equity(self) -> float:
        try:
            conn = sqlite3.connect(self.db_path, timeout=15)
            cursor = conn.cursor()
            cursor.execute('SELECT SUM(pnl) FROM trades')
            result = cursor.fetchone()
            total_pnl = result[0] if result and result[0] is not None else 0.0
            conn.close()
            return self.starting_equity + total_pnl
        except Exception as e:
            logger.warning(f"Equity calculation failed: {e}")
            return self.starting_equity

    def calculate_drawdown(self) -> Tuple[float, float]:
        current_equity = self.get_current_equity()
        if current_equity > self.peak_equity:
            self.peak_equity = current_equity
        drawdown_pct = ((self.peak_equity - current_equity) / self.peak_equity * 100
                       if self.peak_equity > 0 else 0.0)
        return drawdown_pct, current_equity

    def check_circuit_breaker(self) -> Tuple[bool, str]:
        if self.circuit_breaker_triggered:
            return True, "Already triggered"

        if self.daily_stats['total_pnl'] <= -self.max_daily_loss:
            self.circuit_breaker_triggered = True
            return True, f"Daily loss limit reached: ${self.daily_stats['total_pnl']:.2f}"

        drawdown, _ = self.calculate_drawdown()
        if drawdown >= self.max_drawdown_pct:
            self.circuit_breaker_triggered = True
            return True, f"Max drawdown reached: {drawdown:.1f}%"

        return False, ""

    def check_trade_permission(self, symbol: str, side: str, size: float) -> Tuple[bool, str]:
        should_stop, reason = self.check_circuit_breaker()
        if should_stop:
            return False, f"CIRCUIT BREAKER: {reason}"

        if self.daily_stats['total_pnl'] <= -self.max_daily_loss * 0.8:
            return False, f"Approaching daily loss limit: ${self.daily_stats['total_pnl']:.2f}"

        heat_ratio, _ = self.get_portfolio_heat()
        if heat_ratio > self.max_portfolio_heat:
            return False, f"Portfolio heat too high: {heat_ratio:.2%}"

        return True, "Risk check passed"

    def record_trade_pnl(self, pnl: float):
        today = datetime.now().date()
        if today != self.daily_stats['date']:
            self.daily_stats = {
                'date': today,
                'total_pnl': 0.0,
                'trades': 0,
                'losses': 0,
                'wins': 0
            }
            self.circuit_breaker_triggered = False

        self.daily_stats['total_pnl'] += pnl
        self.daily_stats['trades'] += 1
        if pnl > 0:
            self.daily_stats['wins'] += 1
        else:
            self.daily_stats['losses'] += 1

    def update_position(self, symbol: str, side: str, entry_price: float, size: float = 1.0):
        """Update position tracking after a trade."""
        try:
            if symbol in self.positions:
                # Close existing position
                del self.positions[symbol]
            else:
                # Open new position
                self.positions[symbol] = Position(
                    symbol=symbol,
                    side=side,
                    entry_price=entry_price,
                    size=size,
                    timestamp=datetime.now()
                )
        except Exception as e:
            logger.error(f"[RISK] Failed to update position: {e}")


def get_risk_manager(**kwargs):
    """Legacy factory function - returns the singleton instance"""
    return RiskManager(**kwargs)
