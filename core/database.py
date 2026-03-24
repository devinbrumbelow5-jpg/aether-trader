"""
Database module for the Pro Trading Platform.
Handles all SQLite operations for trades, strategies, alerts, and performance data.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class Database:
    """SQLite database manager for trading data."""
    
    def __init__(self, db_path: str = "data/trading.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()
        logger.info(f"Database initialized at {self.db_path}")
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_tables(self):
        """Initialize all database tables."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Price data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS price_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    timeframe TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, timestamp, timeframe)
                )
            """)
            
            # Trades table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id TEXT UNIQUE NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL CHECK(side IN ('buy', 'sell')),
                    entry_price REAL NOT NULL,
                    exit_price REAL,
                    quantity REAL NOT NULL,
                    entry_time DATETIME NOT NULL,
                    exit_time DATETIME,
                    pnl REAL,
                    pnl_percent REAL,
                    strategy TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    stop_loss REAL,
                    take_profit REAL,
                    status TEXT DEFAULT 'open' CHECK(status IN ('open', 'closed', 'cancelled')),
                    exit_reason TEXT,
                    commission REAL DEFAULT 0.001,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Strategies table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS strategies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    type TEXT NOT NULL,
                    config TEXT NOT NULL,
                    description TEXT,
                    parameters TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Backtest results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS backtest_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_name TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    start_date DATETIME NOT NULL,
                    end_date DATETIME NOT NULL,
                    initial_balance REAL NOT NULL,
                    final_balance REAL NOT NULL,
                    total_return REAL NOT NULL,
                    total_trades INTEGER NOT NULL,
                    winning_trades INTEGER NOT NULL,
                    losing_trades INTEGER NOT NULL,
                    win_rate REAL NOT NULL,
                    profit_factor REAL,
                    sharpe_ratio REAL,
                    max_drawdown REAL,
                    max_drawdown_percent REAL,
                    avg_trade_return REAL,
                    avg_win REAL,
                    avg_loss REAL,
                    largest_win REAL,
                    largest_loss REAL,
                    equity_curve TEXT,
                    trades_data TEXT,
                    config TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Alerts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id TEXT UNIQUE NOT NULL,
                    symbol TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    condition TEXT NOT NULL,
                    trigger_value REAL,
                    trigger_price REAL,
                    status TEXT DEFAULT 'active' CHECK(status IN ('active', 'triggered', 'disabled')),
                    triggered_at DATETIME,
                    notification_sent BOOLEAN DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Portfolio table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS portfolio (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    total_balance REAL NOT NULL,
                    available_balance REAL NOT NULL,
                    allocated_balance REAL NOT NULL,
                    unrealized_pnl REAL DEFAULT 0,
                    open_positions INTEGER DEFAULT 0,
                    daily_pnl REAL DEFAULT 0,
                    weekly_pnl REAL DEFAULT 0,
                    monthly_pnl REAL DEFAULT 0
                )
            """)
            
            # Position sizing table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS position_sizing (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    atr REAL,
                    volatility REAL,
                    position_size REAL,
                    risk_amount REAL,
                    risk_percent REAL,
                    kelly_fraction REAL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Learning/optimization log
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS learning_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    analysis_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                    trades_analyzed INTEGER,
                    strategy_name TEXT,
                    performance_summary TEXT,
                    mistakes_identified TEXT,
                    parameter_adjustments TEXT,
                    backtest_improvement REAL,
                    notes TEXT
                )
            """)
            
            # AI Agent performance
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_name TEXT NOT NULL,
                    strategy_type TEXT NOT NULL,
                    start_date DATETIME,
                    end_date DATETIME,
                    total_trades INTEGER DEFAULT 0,
                    winning_trades INTEGER DEFAULT 0,
                    losing_trades INTEGER DEFAULT 0,
                    win_rate REAL,
                    total_pnl REAL DEFAULT 0,
                    avg_trade_pnl REAL,
                    max_drawdown REAL,
                    sharpe_ratio REAL,
                    current_balance REAL,
                    initial_balance REAL,
                    status TEXT DEFAULT 'active',
                    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            logger.info("Database tables initialized")
    
    # Price data operations
    def save_price_data(self, symbol: str, timeframe: str, data: List[Dict[str, Any]]):
        """Save OHLCV price data."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            for row in data:
                cursor.execute("""
                    INSERT OR REPLACE INTO price_data 
                    (symbol, timestamp, open, high, low, close, volume, timeframe)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    symbol,
                    row['timestamp'],
                    row['open'],
                    row['high'],
                    row['low'],
                    row['close'],
                    row['volume'],
                    timeframe
                ))
            conn.commit()
            logger.debug(f"Saved {len(data)} price records for {symbol}")
    
    def get_price_data(self, symbol: str, timeframe: str, 
                       start: Optional[datetime] = None,
                       end: Optional[datetime] = None) -> List[Dict]:
        """Retrieve price data for a symbol."""
        with self._get_connection() as conn:
            query = """
                SELECT * FROM price_data 
                WHERE symbol = ? AND timeframe = ?
            """
            params = [symbol, timeframe]
            
            if start:
                query += " AND timestamp >= ?"
                params.append(start)
            if end:
                query += " AND timestamp <= ?"
                params.append(end)
            
            query += " ORDER BY timestamp ASC"
            
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    # Trade operations
    def save_trade(self, trade: Dict[str, Any]) -> str:
        """Save a trade to the database."""
        trade_id = trade.get('trade_id', f"TRADE_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(str(trade)) % 10000}")
        
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO trades 
                (trade_id, symbol, side, entry_price, quantity, entry_time, 
                 strategy, timeframe, stop_loss, take_profit, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade_id,
                trade['symbol'],
                trade['side'],
                trade['entry_price'],
                trade['quantity'],
                trade['entry_time'],
                trade['strategy'],
                trade.get('timeframe', '1d'),
                trade.get('stop_loss'),
                trade.get('take_profit'),
                trade.get('status', 'open')
            ))
            conn.commit()
        
        logger.info(f"Trade saved: {trade_id}")
        return trade_id
    
    def close_trade(self, trade_id: str, exit_price: float, 
                    exit_time: datetime, exit_reason: str = "manual"):
        """Close an open trade."""
        with self._get_connection() as conn:
            # Get trade details
            cursor = conn.execute(
                "SELECT * FROM trades WHERE trade_id = ?", (trade_id,)
            )
            trade = cursor.fetchone()
            
            if not trade:
                logger.error(f"Trade {trade_id} not found")
                return
            
            # Calculate P&L
            entry_price = trade['entry_price']
            quantity = trade['quantity']
            side = trade['side']
            commission = trade.get('commission', 0.001)
            
            if side == 'buy':
                pnl = (exit_price - entry_price) * quantity * (1 - commission * 2)
                pnl_percent = ((exit_price - entry_price) / entry_price) * 100
            else:
                pnl = (entry_price - exit_price) * quantity * (1 - commission * 2)
                pnl_percent = ((entry_price - exit_price) / entry_price) * 100
            
            conn.execute("""
                UPDATE trades 
                SET exit_price = ?, exit_time = ?, pnl = ?, pnl_percent = ?,
                    status = 'closed', exit_reason = ?
                WHERE trade_id = ?
            """, (exit_price, exit_time, pnl, pnl_percent, exit_reason, trade_id))
            conn.commit()
            
            logger.info(f"Trade {trade_id} closed with P&L: ${pnl:.2f}")
    
    def get_open_trades(self, strategy: Optional[str] = None) -> List[Dict]:
        """Get all open trades."""
        with self._get_connection() as conn:
            query = "SELECT * FROM trades WHERE status = 'open'"
            params = []
            if strategy:
                query += " AND strategy = ?"
                params.append(strategy)
            
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_trade_history(self, strategy: Optional[str] = None,
                          limit: int = 100) -> List[Dict]:
        """Get closed trade history."""
        with self._get_connection() as conn:
            query = "SELECT * FROM trades WHERE status = 'closed'"
            params = []
            if strategy:
                query += " AND strategy = ?"
                params.append(strategy)
            query += " ORDER BY exit_time DESC LIMIT ?"
            params.append(limit)
            
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    # Strategy operations
    def save_strategy(self, name: str, strategy_type: str, config: Dict,
                      description: str = "", parameters: Optional[Dict] = None):
        """Save a strategy configuration."""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO strategies 
                (name, type, config, description, parameters, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name,
                strategy_type,
                json.dumps(config),
                description,
                json.dumps(parameters) if parameters else None,
                datetime.now()
            ))
            conn.commit()
            logger.info(f"Strategy saved: {name}")
    
    def get_strategy(self, name: str) -> Optional[Dict]:
        """Get strategy configuration."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM strategies WHERE name = ?", (name,)
            )
            row = cursor.fetchone()
            if row:
                data = dict(row)
                data['config'] = json.loads(data['config'])
                if data['parameters']:
                    data['parameters'] = json.loads(data['parameters'])
                return data
            return None
    
    def get_all_strategies(self) -> List[Dict]:
        """Get all strategies."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM strategies")
            strategies = []
            for row in cursor.fetchall():
                data = dict(row)
                data['config'] = json.loads(data['config'])
                if data['parameters']:
                    data['parameters'] = json.loads(data['parameters'])
                strategies.append(data)
            return strategies
    
    # Backtest results operations
    def save_backtest_result(self, result: Dict[str, Any]) -> int:
        """Save backtest results."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                INSERT INTO backtest_results 
                (strategy_name, symbol, timeframe, start_date, end_date, 
                 initial_balance, final_balance, total_return, total_trades,
                 winning_trades, losing_trades, win_rate, profit_factor,
                 sharpe_ratio, max_drawdown, max_drawdown_percent, avg_trade_return,
                 avg_win, avg_loss, largest_win, largest_loss, equity_curve,
                 trades_data, config)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                result['strategy_name'],
                result['symbol'],
                result['timeframe'],
                result['start_date'],
                result['end_date'],
                result['initial_balance'],
                result['final_balance'],
                result['total_return'],
                result['total_trades'],
                result['winning_trades'],
                result['losing_trades'],
                result['win_rate'],
                result.get('profit_factor'),
                result.get('sharpe_ratio'),
                result.get('max_drawdown'),
                result.get('max_drawdown_percent'),
                result.get('avg_trade_return'),
                result.get('avg_win'),
                result.get('avg_loss'),
                result.get('largest_win'),
                result.get('largest_loss'),
                json.dumps(result.get('equity_curve')),
                json.dumps(result.get('trades_data')),
                json.dumps(result.get('config'))
            ))
            conn.commit()
            logger.info(f"Backtest result saved: {result['strategy_name']}")
            return cursor.lastrowid
    
    def get_backtest_results(self, strategy_name: Optional[str] = None) -> List[Dict]:
        """Get backtest results."""
        with self._get_connection() as conn:
            query = "SELECT * FROM backtest_results"
            params = []
            if strategy_name:
                query += " WHERE strategy_name = ?"
                params.append(strategy_name)
            query += " ORDER BY created_at DESC"
            
            cursor = conn.execute(query, params)
            results = []
            for row in cursor.fetchall():
                data = dict(row)
                if data['equity_curve']:
                    data['equity_curve'] = json.loads(data['equity_curve'])
                if data['trades_data']:
                    data['trades_data'] = json.loads(data['trades_data'])
                if data['config']:
                    data['config'] = json.loads(data['config'])
                results.append(data)
            return results
    
    # Alert operations
    def create_alert(self, symbol: str, alert_type: str, condition: str,
                     trigger_value: Optional[float] = None) -> str:
        """Create a new alert."""
        alert_id = f"ALERT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(symbol + condition) % 10000}"
        
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO alerts (alert_id, symbol, alert_type, condition, trigger_value)
                VALUES (?, ?, ?, ?, ?)
            """, (alert_id, symbol, alert_type, condition, trigger_value))
            conn.commit()
        
        logger.info(f"Alert created: {alert_id}")
        return alert_id
    
    def get_active_alerts(self) -> List[Dict]:
        """Get all active alerts."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM alerts WHERE status = 'active'")
            return [dict(row) for row in cursor.fetchall()]
    
    def trigger_alert(self, alert_id: str, trigger_price: float):
        """Mark an alert as triggered."""
        with self._get_connection() as conn:
            conn.execute("""
                UPDATE alerts 
                SET status = 'triggered', triggered_at = ?, trigger_price = ?
                WHERE alert_id = ?
            """, (datetime.now(), trigger_price, alert_id))
            conn.commit()
    
    # Portfolio operations
    def save_portfolio_snapshot(self, data: Dict[str, Any]):
        """Save portfolio snapshot."""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO portfolio 
                (total_balance, available_balance, allocated_balance,
                 unrealized_pnl, open_positions, daily_pnl, weekly_pnl, monthly_pnl)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['total_balance'],
                data['available_balance'],
                data['allocated_balance'],
                data.get('unrealized_pnl', 0),
                data.get('open_positions', 0),
                data.get('daily_pnl', 0),
                data.get('weekly_pnl', 0),
                data.get('monthly_pnl', 0)
            ))
            conn.commit()
    
    def get_portfolio_history(self, days: int = 30) -> List[Dict]:
        """Get portfolio history."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM portfolio 
                WHERE timestamp >= datetime('now', '-{} days')
                ORDER BY timestamp ASC
            """.format(days))
            return [dict(row) for row in cursor.fetchall()]
    
    # Learning log operations
    def save_learning_analysis(self, analysis: Dict[str, Any]):
        """Save learning analysis."""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT INTO learning_log 
                (trades_analyzed, strategy_name, performance_summary,
                 mistakes_identified, parameter_adjustments, backtest_improvement, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                analysis['trades_analyzed'],
                analysis['strategy_name'],
                json.dumps(analysis['performance_summary']),
                json.dumps(analysis['mistakes_identified']),
                json.dumps(analysis['parameter_adjustments']),
                analysis['backtest_improvement'],
                analysis.get('notes', '')
            ))
            conn.commit()
    
    def get_learning_history(self, limit: int = 50) -> List[Dict]:
        """Get learning history."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM learning_log 
                ORDER BY analysis_date DESC LIMIT ?
            """, (limit,))
            results = []
            for row in cursor.fetchall():
                data = dict(row)
                data['performance_summary'] = json.loads(data['performance_summary'])
                data['mistakes_identified'] = json.loads(data['mistakes_identified'])
                data['parameter_adjustments'] = json.loads(data['parameter_adjustments'])
                results.append(data)
            return results
    
    # Agent performance operations
    def save_agent_performance(self, performance: Dict[str, Any]):
        """Save agent performance data."""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO agent_performance 
                (agent_name, strategy_type, start_date, end_date, total_trades,
                 winning_trades, losing_trades, win_rate, total_pnl, avg_trade_pnl,
                 max_drawdown, sharpe_ratio, current_balance, initial_balance, status, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                performance['agent_name'],
                performance['strategy_type'],
                performance.get('start_date'),
                performance.get('end_date'),
                performance.get('total_trades', 0),
                performance.get('winning_trades', 0),
                performance.get('losing_trades', 0),
                performance.get('win_rate'),
                performance.get('total_pnl', 0),
                performance.get('avg_trade_pnl'),
                performance.get('max_drawdown'),
                performance.get('sharpe_ratio'),
                performance.get('current_balance'),
                performance.get('initial_balance'),
                performance.get('status', 'active'),
                datetime.now()
            ))
            conn.commit()
    
    def get_agent_performance(self, agent_name: str) -> Optional[Dict]:
        """Get agent performance."""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM agent_performance WHERE agent_name = ?
            """, (agent_name,))
            row = cursor.fetchone()
            return dict(row) if row else None


# Global database instance
db = Database()