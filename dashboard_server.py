#!/usr/bin/env python3
"""
Dashboard Server - Performance Dashboard
Flask web server on port 5000 with real-time trading dashboard
"""

import logging
import json
import sqlite3
from datetime import datetime, timedelta
from flask import Flask, render_template_string, jsonify
from threading import Thread
import os
from typing import Dict, List, Optional

# Setup logging
logger = logging.getLogger(__name__)

# HTML Template for dashboard
DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Aether Trading Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #0a0e1a;
            color: #e0e6ed;
            min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, #1a1f3a 0%, #0d1329 100%);
            padding: 20px;
            border-bottom: 2px solid #2d3a6a;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .header h1 {
            font-size: 2rem;
            background: linear-gradient(90deg, #4facfe 0%, #00f2fe 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        .status {
            display: flex;
            gap: 20px;
        }
        .status-item {
            background: #1a1f3a;
            padding: 10px 20px;
            border-radius: 8px;
            border: 1px solid #2d3a6a;
        }
        .status-label {
            font-size: 0.75rem;
            color: #8892b0;
            text-transform: uppercase;
        }
        .status-value {
            font-size: 1.25rem;
            font-weight: bold;
        }
        .status-value.positive { color: #00c853; }
        .status-value.negative { color: #ff1744; }
        .container {
            padding: 20px;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 20px;
        }
        .card {
            background: #1a1f3a;
            border-radius: 12px;
            padding: 20px;
            border: 1px solid #2d3a6a;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
        }
        .card-title {
            font-size: 1.1rem;
            margin-bottom: 15px;
            color: #4facfe;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .card-title::before {
            content: '';
            display: inline-block;
            width: 8px;
            height: 8px;
            background: #00f2fe;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .metric-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
        }
        .metric {
            background: #0d1329;
            padding: 15px;
            border-radius: 8px;
            border: 1px solid #2d3a6a;
        }
        .metric-label {
            font-size: 0.8rem;
            color: #8892b0;
            margin-bottom: 5px;
        }
        .metric-value {
            font-size: 1.5rem;
            font-weight: bold;
        }
        .gauge-container {
            display: flex;
            justify-content: space-around;
            align-items: center;
            padding: 20px 0;
        }
        .gauge {
            text-align: center;
        }
        .gauge-circle {
            width: 100px;
            height: 100px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
            font-weight: bold;
            margin: 0 auto 10px;
            border: 4px solid;
        }
        .gauge-fear { border-color: #ff1744; background: linear-gradient(135deg, rgba(255, 23, 68, 0.2) 0%, transparent 100%); }
        .gauge-greed { border-color: #00c853; background: linear-gradient(135deg, rgba(0, 200, 83, 0.2) 0%, transparent 100%); }
        .gauge-neutral { border-color: #ffd600; background: linear-gradient(135deg, rgba(255, 214, 0, 0.2) 0%, transparent 100%); }
        .gauge-label {
            font-size: 0.9rem;
            color: #8892b0;
        }
        table {
            width: 100%;
            border-collapse: collapse;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #2d3a6a;
        }
        th {
            color: #8892b0;
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.75rem;
        }
        tr:hover {
            background: rgba(255, 255, 255, 0.05);
        }
        .profit { color: #00c853; }
        .loss { color: #ff1744; }
        .heatmap {
            display: grid;
            grid-template-columns: repeat(6, 1fr);
            gap: 5px;
            padding: 10px;
        }
        .heatmap-cell {
            aspect-ratio: 1;
            border-radius: 4px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.7rem;
            font-weight: bold;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .heatmap-cell:hover {
            transform: scale(1.1);
        }
        .log-container {
            height: 300px;
            overflow-y: auto;
            background: #0d1329;
            border-radius: 8px;
            padding: 10px;
            font-family: 'Courier New', monospace;
            font-size: 0.8rem;
        }
        .log-entry {
            padding: 5px 0;
            border-bottom: 1px solid #2d3a6a;
        }
        .log-time { color: #8892b0; }
        .log-profit { color: #00c853; }
        .log-loss { color: #ff1744; }
        .chart-container {
            height: 250px;
            position: relative;
        }
        .footer {
            text-align: center;
            padding: 20px;
            color: #8892b0;
            font-size: 0.8rem;
        }
        .alert {
            background: rgba(255, 23, 68, 0.1);
            border: 1px solid #ff1744;
            color: #ff1744;
            padding: 10px;
            border-radius: 8px;
            margin-bottom: 15px;
        }
        .alert.success {
            background: rgba(0, 200, 83, 0.1);
            border-color: #00c853;
            color: #00c853;
        }
        @media (max-width: 768px) {
            .container {
                grid-template-columns: 1fr;
            }
            .heatmap {
                grid-template-columns: repeat(4, 1fr);
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>⚡ AETHER TRADING DASHBOARD</h1>
        <div class="status">
            <div class="status-item">
                <div class="status-label">Total Balance</div>
                <div class="status-value">${{ "%.2f"|format(total_balance) }}</div>
            </div>
            <div class="status-item">
                <div class="status-label">Starting Capital</div>
                <div class="status-value">${{ "%.2f"|format(starting_capital) }}</div>
            </div>
            <div class="status-item">
                <div class="status-label">Total P&L</div>
                <div class="status-value {{ 'positive' if total_pnl >= 0 else 'negative' }}">${{ "%.2f"|format(total_pnl) }}</div>
            </div>
            <div class="status-item">
                <div class="status-label">Active Bots</div>
                <div class="status-value">{{ active_bots }} / {{ total_bots }}</div>
            </div>
            <div class="status-item">
                <div class="status-label">Win Rate</div>
                <div class="status-value">{{ "%.1f"|format(win_rate) }}%</div>
            </div>
            <div class="status-item">
                <div class="status-label">Uptime</div>
                <div class="status-value">{{ uptime }}</div>
            </div>
        </div>
    </div>

    <div class="container">
        <!-- Live P&L Chart -->
        <div class="card" style="grid-column: span 2;">
            <div class="card-title">Live P&L Chart</div>
            <div class="chart-container">
                <canvas id="pnlChart"></canvas>
            </div>
        </div>

        <!-- Market Sentiment Gauges -->
        <div class="card">
            <div class="card-title">Market Sentiment</div>
            <div class="gauge-container">
                <div class="gauge">
                    <div class="gauge-circle gauge-{{ fear_greed_class }}">{{ fear_greed_index }}</div>
                    <div class="gauge-label">Fear & Greed</div>
                    <div style="font-size: 0.8rem; margin-top: 5px;">{{ fear_greed_label }}</div>
                </div>
                <div class="gauge">
                    <div class="gauge-circle gauge-{{ sentiment_class }}">{{ sentiment_score }}</div>
                    <div class="gauge-label">Sentiment</div>
                    <div style="font-size: 0.8rem; margin-top: 5px;">{{ sentiment_label }}</div>
                </div>
            </div>
        </div>

        <!-- Bot Performance Heatmap -->
        <div class="card">
            <div class="card-title">Bot Performance Heatmap</div>
            <div class="heatmap">
                {% for bot in bot_heatmap %}
                <div class="heatmap-cell" style="background: {{ bot.color }}; color: {{ bot.text_color }}" title="{{ bot.name }}: {{ bot.pnl }}">
                    {{ bot.symbol }}
                </div>
                {% endfor %}
            </div>
        </div>

        <!-- Key Metrics -->
        <div class="card">
            <div class="card-title">Performance Metrics</div>
            <div class="metric-grid">
                <div class="metric">
                    <div class="metric-label">Total Trades</div>
                    <div class="metric-value">{{ total_trades }}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Daily P&L</div>
                    <div class="metric-value {{ 'positive' if daily_pnl >= 0 else 'negative' }}">${{ "%.2f"|format(daily_pnl) }}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Best Bot</div>
                    <div class="metric-value">{{ best_bot }}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Avg Trade</div>
                    <div class="metric-value">${{ "%.2f"|format(avg_trade) }}</div>
                </div>
            </div>
        </div>

        <!-- Open Positions -->
        <div class="card" style="grid-column: span 2;">
            <div class="card-title">Open Positions</div>
            <table>
                <thead>
                    <tr>
                        <th>Bot</th>
                        <th>Symbol</th>
                        <th>Entry Price</th>
                        <th>Strategy</th>
                        <th>P&L</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {% for pos in open_positions %}
                    <tr>
                        <td>{{ pos.bot_name }}</td>
                        <td>{{ pos.symbol }}</td>
                        <td>${{ "%.2f"|format(pos.entry_price) }}</td>
                        <td>{{ pos.strategy }}</td>
                        <td class="{{ 'profit' if pos.pnl >= 0 else 'loss' }}">${{ "%.2f"|format(pos.pnl) }}</td>
                        <td><span style="color: #00c853;">● Active</span></td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        <!-- Trading Activity Log -->
        <div class="card" style="grid-column: span 2;">
            <div class="card-title">Trading Activity Log</div>
            <div class="log-container" id="activityLog">
                {% for log in activity_log %}
                <div class="log-entry">
                    <span class="log-time">[{{ log.time }}]</span>
                    <span class="{{ 'log-profit' if log.pnl > 0 else 'log-loss' if log.pnl < 0 else '' }}">
                        {{ log.message }}
                    </span>
                </div>
                {% endfor %}
            </div>
        </div>
    </div>

    <div class="footer">
        Aether Trading System v2.0 | Auto-refresh every 60 seconds
    </div>

    <script>
        // Initialize P&L Chart
        const ctx = document.getElementById('pnlChart').getContext('2d');
        const pnlChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: {{ pnl_labels | tojson }},
                datasets: [{
                    label: 'Cumulative P&L',
                    data: {{ pnl_data | tojson }},
                    borderColor: '#4facfe',
                    backgroundColor: 'rgba(79, 172, 254, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        display: true,
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#8892b0', maxTicksLimit: 6 }
                    },
                    y: {
                        display: true,
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#8892b0' }
                    }
                },
                interaction: {
                    intersect: false,
                    mode: 'index'
                }
            }
        });

        // Auto-refresh every 60 seconds
        setInterval(() => {
            location.reload();
        }, 60000);
    </script>
</body>
</html>
"""

class DashboardServer:
    """Flask dashboard server for Aether trading system."""
    
    def __init__(self, db_path: str = '/root/.openclaw/workspace/Aether-Trader/data/commander.db'):
        self.app = Flask(__name__)
        self.db_path = db_path
        self.port = 5000
        self.start_time = datetime.now()
        
        self._setup_routes()
        logger.info(f"[DASHBOARD] Dashboard server initialized on port {self.port}")
    
    def _setup_routes(self):
        """Setup Flask routes."""
        
        @self.app.route('/')
        def dashboard():
            """Main dashboard page."""
            data = self._get_dashboard_data()
            return render_template_string(DASHBOARD_TEMPLATE, **data)
        
        @self.app.route('/api/stats')
        def api_stats():
            """API endpoint for stats."""
            return jsonify(self._get_dashboard_data())
        
        @self.app.route('/api/pnl_history')
        def api_pnl_history():
            """API endpoint for P&L history."""
            return jsonify(self._get_pnl_history())
        
        @self.app.route('/api/bots')
        def api_bots():
            """API endpoint for bot status."""
            return jsonify(self._get_bot_status())
        
        @self.app.route('/health')
        def health_check():
            """Health check endpoint."""
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat()
            })
    
    def _get_pnl_history(self) -> Dict:
        """Get P&L history for charting."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get P&L by hour for last 24 hours
            cursor.execute('''
                SELECT 
                    strftime('%H:00', timestamp) as hour,
                    SUM(pnl) as pnl
                FROM trades
                WHERE timestamp > datetime('now', '-1 day')
                GROUP BY hour
                ORDER BY timestamp
            ''')
            
            rows = cursor.fetchall()
            conn.close()
            
            labels = [r[0] for r in rows]
            data = [r[1] or 0 for r in rows]
            
            # Calculate cumulative
            cumulative = []
            total = 0
            for pnl in data:
                total += pnl
                cumulative.append(round(total, 2))
            
            return {
                'labels': labels,
                'data': cumulative
            }
            
        except Exception as e:
            logger.error(f"[DASHBOARD] Failed to get P&L history: {e}")
            return {'labels': [], 'data': []}
    
    def _get_bot_status(self) -> List[Dict]:
        """Get current bot status."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    bot_name,
                    SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as wins,
                    SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losses,
                    SUM(pnl) as total_pnl,
                    COUNT(*) as trades
                FROM trades
                WHERE pnl != 0
                GROUP BY bot_name
                ORDER BY total_pnl DESC
            ''')
            
            bots = []
            for row in cursor.fetchall():
                bots.append({
                    'name': row[0],
                    'wins': row[1],
                    'losses': row[2],
                    'total_pnl': round(row[3], 2),
                    'trades': row[4],
                    'win_rate': round(row[1] / row[4] * 100, 1) if row[4] > 0 else 0
                })
            
            conn.close()
            return bots
            
        except Exception as e:
            logger.error(f"[DASHBOARD] Failed to get bot status: {e}")
            return []
    
    def _get_dashboard_data(self) -> Dict:
        """Get all dashboard data."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Total P&L
            cursor.execute('SELECT SUM(pnl) FROM trades')
            total_pnl = cursor.fetchone()[0] or 0.0
            
            # Starting capital and total balance
            starting_capital = 6000.0  # Initial investment
            total_balance = starting_capital + total_pnl
            
            # Today's P&L
            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute(
                'SELECT SUM(pnl) FROM trades WHERE timestamp LIKE ?',
                (f"{today}%",)
            )
            daily_pnl = cursor.fetchone()[0] or 0.0
            
            # Total trades
            cursor.execute('SELECT COUNT(*) FROM trades WHERE pnl != 0')
            total_trades = cursor.fetchone()[0]
            
            # Win count
            cursor.execute('SELECT COUNT(*) FROM trades WHERE pnl > 0')
            wins = cursor.fetchone()[0]
            
            # Recent trades for activity log
            cursor.execute('''
                SELECT timestamp, bot_name, side, symbol, price, pnl
                FROM trades
                ORDER BY timestamp DESC
                LIMIT 20
            ''')
            
            activity_log = []
            for row in cursor.fetchall():
                ts = row[0].split('T')[1][:8] if 'T' in row[0] else row[0][11:19]
                pnl = row[5] or 0
                msg = f"{row[1]}: {row[2]} {row[3]} @ ${row[4]:.2f}"
                if pnl != 0:
                    msg += f" (P&L: ${pnl:+.2f})"
                activity_log.append({'time': ts, 'message': msg, 'pnl': pnl})
            
            # Bot performance for heatmap
            cursor.execute('''
                SELECT bot_name, SUM(pnl) as total_pnl
                FROM trades
                WHERE pnl != 0
                GROUP BY bot_name
            ''')
            
            bot_heatmap = []
            bot_symbols = {}
            for row in cursor.fetchall():
                pnl = row[1] or 0
                name = row[0]
                symbol = name.split('_')[1] if '_' in name else 'UNK'
                
                # Color based on P&L
                if pnl > 50:
                    color = '#00c853'
                    text_color = '#000'
                elif pnl > 0:
                    color = '#69f0ae'
                    text_color = '#000'
                elif pnl > -20:
                    color = '#ffd600'
                    text_color = '#000'
                elif pnl > -50:
                    color = '#ff6d00'
                    text_color = '#fff'
                else:
                    color = '#ff1744'
                    text_color = '#fff'
                
                bot_heatmap.append({
                    'name': name,
                    'symbol': symbol[:3],
                    'pnl': f"${pnl:.2f}",
                    'color': color,
                    'text_color': text_color
                })
                
                if symbol not in bot_symbols:
                    bot_symbols[symbol] = []
                bot_symbols[symbol].append({'name': name, 'pnl': pnl})
            
            # Find best bot
            best_bot = "None"
            if bot_heatmap:
                best = max(bot_heatmap, key=lambda x: float(x['pnl'].replace('$', '')))
                best_bot = best['name']
            
            # Open positions (bots with no SELL after BUY)
            cursor.execute('''
                SELECT bot_name, symbol, price, side
                FROM trades
                WHERE side = 'BUY'
                AND NOT EXISTS (
                    SELECT 1 FROM trades t2
                    WHERE t2.bot_name = trades.bot_name
                    AND t2.side = 'SELL'
                    AND t2.timestamp > trades.timestamp
                )
                ORDER BY timestamp DESC
            ''')
            
            open_positions = []
            for row in cursor.fetchall():
                open_positions.append({
                    'bot_name': row[0],
                    'symbol': row[1],
                    'entry_price': row[2],
                    'strategy': row[0].split('_')[-1] if '_' in row[0] else 'unknown',
                    'pnl': 0  # Would need current price to calculate
                })
            
            conn.close()
            
            # Calculate win rate
            win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
            
            # Calculate average trade
            avg_trade = total_pnl / total_trades if total_trades > 0 else 0
            
            # Uptime
            uptime_delta = datetime.now() - self.start_time
            uptime_hours = int(uptime_delta.total_seconds() / 3600)
            uptime_mins = int((uptime_delta.total_seconds() % 3600) / 60)
            uptime = f"{uptime_hours}h {uptime_mins}m"
            
            # Get P&L history
            pnl_history = self._get_pnl_history()
            
            # Load Fear & Greed if available
            fear_greed_index = 50
            fear_greed_label = "Neutral"
            fear_greed_class = "neutral"
            try:
                if os.path.exists('browser_data/market_signals.json'):
                    with open('browser_data/market_signals.json', 'r') as f:
                        signals = json.load(f)
                        fg = signals.get('fear_greed', {})
                        fear_greed_index = int(fg.get('value', 50))
                        fear_greed_label = fg.get('classification', 'Neutral')
                        fear_greed_class = 'greed' if fear_greed_index > 55 else ('fear' if fear_greed_index < 45 else 'neutral')
            except:
                pass
            
            # Sentiment
            sentiment_score = 50
            sentiment_label = "Neutral"
            sentiment_class = "neutral"
            try:
                if os.path.exists('sentiment_signals.json'):
                    with open('sentiment_signals.json', 'r') as f:
                        sent = json.load(f)
                        sent_score = sent.get('sentiment_score', 0)
                        sentiment_score = int((sent_score + 1) * 50)  # Convert -1..1 to 0..100
                        sentiment_label = sent.get('overall_sentiment', 'Neutral')
                        sentiment_class = 'greed' if sentiment_score > 55 else ('fear' if sentiment_score < 45 else 'neutral')
            except:
                pass
            
            return {
                'total_pnl': total_pnl,
                'total_balance': total_balance,
                'starting_capital': starting_capital,
                'daily_pnl': daily_pnl,
                'total_trades': total_trades,
                'win_rate': win_rate,
                'active_bots': len([b for b in bot_heatmap if b['color'] != '#ff1744']),
                'total_bots': len(bot_heatmap) if bot_heatmap else 12,
                'uptime': uptime,
                'best_bot': best_bot,
                'avg_trade': avg_trade,
                'bot_heatmap': bot_heatmap,
                'open_positions': open_positions,
                'activity_log': activity_log,
                'pnl_labels': pnl_history.get('labels', []),
                'pnl_data': pnl_history.get('data', []),
                'fear_greed_index': fear_greed_index,
                'fear_greed_label': fear_greed_label,
                'fear_greed_class': fear_greed_class,
                'sentiment_score': sentiment_score,
                'sentiment_label': sentiment_label,
                'sentiment_class': sentiment_class
            }
            
        except Exception as e:
            logger.error(f"[DASHBOARD] Failed to get dashboard data: {e}")
            return {
                'total_pnl': 0,
                'daily_pnl': 0,
                'total_trades': 0,
                'win_rate': 0,
                'active_bots': 0,
                'total_bots': 12,
                'uptime': '0h 0m',
                'best_bot': 'None',
                'avg_trade': 0,
                'bot_heatmap': [],
                'open_positions': [],
                'activity_log': [],
                'pnl_labels': [],
                'pnl_data': [],
                'fear_greed_index': 50,
                'fear_greed_label': 'Neutral',
                'fear_greed_class': 'neutral',
                'sentiment_score': 50,
                'sentiment_label': 'Neutral',
                'sentiment_class': 'neutral'
            }
    
    def start(self, host: str = '0.0.0.0', port: int = 5000, debug: bool = False):
        """Start the dashboard server."""
        self.port = port
        logger.info(f"[DASHBOARD] Starting server on {host}:{port}")
        
        # Run in thread so it doesn't block
        thread = Thread(target=self.app.run, kwargs={
            'host': host,
            'port': port,
            'debug': debug,
            'use_reloader': False
        })
        thread.daemon = True
        thread.start()
        
        return thread
    
    def run_blocking(self, host: str = '0.0.0.0', port: int = 5000, debug: bool = False):
        """Run server blocking (for direct execution)."""
        self.port = port
        logger.info(f"[DASHBOARD] Starting server on {host}:{port}")
        self.app.run(host=host, port=port, debug=debug)


# Singleton instance
_dashboard_server = None

def get_dashboard_server() -> DashboardServer:
    """Get or create dashboard server instance."""
    global _dashboard_server
    if _dashboard_server is None:
        _dashboard_server = DashboardServer()
    return _dashboard_server


if __name__ == '__main__':
    print("=== Aether Dashboard Server ===")
    print("Starting on http://localhost:5000")
    print("Press Ctrl+C to stop")
    
    server = DashboardServer()
    server.run_blocking()
