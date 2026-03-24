#!/usr/bin/env python3
"""
Live Trading Dashboard - Real-time Performance Tracking
"""

from flask import Flask, jsonify, render_template_string
import json
from datetime import datetime
import threading

app = Flask(__name__)

def load_trading_data():
    """Load current trading data."""
    try:
        with open('logs/hourly_reports.json', 'r') as f:
            return json.load(f)
    except:
        return []

@app.route('/')
def dashboard():
    """Live dashboard."""
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Live Trading Dashboard</title>
        <meta http-equiv="refresh" content="30">
        <style>
            body { font-family: Arial; background: #0a0a0a; color: #fff; margin: 0; padding: 20px; }
            .header { background: linear-gradient(90deg, #667eea, #764ba2); padding: 20px; border-radius: 10px; margin-bottom: 20px; }
            .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; }
            .stat-card { background: #1a1a1a; padding: 20px; border-radius: 10px; }
            .stat-value { font-size: 32px; font-weight: bold; }
            .stat-label { color: #888; font-size: 14px; }
            .up { color: #26a69a; }
            .down { color: #ef5350; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { padding: 12px; text-align: left; border-bottom: 1px solid #333; }
            th { color: #888; }
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🔴 LIVE TRADING DASHBOARD</h1>
            <p>Auto-refresh every 30 seconds</p>
        </div>
        
        <div class="stats">
            <div class="stat-card">
                <div class="stat-label">Total Trades</div>
                <div class="stat-value" id="total-trades">--</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Total P&L</div>
                <div class="stat-value" id="total-pnl">--</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Active Agents</div>
                <div class="stat-value">8</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Session Time</div>
                <div class="stat-value" id="session-time">--</div>
            </div>
        </div>
        
        <h2 style="margin-top: 30px;">Agent Performance</h2>
        <table>
            <thead>
                <tr>
                    <th>Agent</th>
                    <th>Symbol</th>
                    <th>Trades</th>
                    <th>P&L</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody id="agent-table">
                <tr><td colspan="5">Loading...</td></tr>
            </tbody>
        </table>
        
        <script>
            async function loadData() {
                try {
                    const response = await fetch('/api/status');
                    const data = await response.json();
                    
                    document.getElementById('total-trades').textContent = data.total_trades || 0;
                    document.getElementById('total-pnl').textContent = '$' + (data.total_pnl || 0).toFixed(2);
                    document.getElementById('total-pnl').className = 'stat-value ' + (data.total_pnl >= 0 ? 'up' : 'down');
                    
                    const tbody = document.getElementById('agent-table');
                    tbody.innerHTML = '';
                    
                    if (data.agents) {
                        data.agents.forEach(agent => {
                            const row = document.createElement('tr');
                            row.innerHTML = `
                                <td>${agent.name}</td>
                                <td>${agent.symbol}</td>
                                <td>${agent.total_trades}</td>
                                <td class="${agent.total_pnl >= 0 ? 'up' : 'down'}">$${agent.total_pnl.toFixed(2)}</td>
                                <td>Active</td>
                            `;
                            tbody.appendChild(row);
                        });
                    }
                } catch (e) {
                    console.error('Error loading data:', e);
                }
            }
            
            loadData();
            setInterval(loadData, 10000); // Refresh every 10 seconds
        </script>
    </body>
    </html>
    ''')

@app.route('/api/status')
def status():
    """API endpoint for live status."""
    data = load_trading_data()
    
    total_trades = 0
    total_pnl = 0
    agents = []
    
    if data and len(data) > 0:
        latest = data[-1]
        total_trades = latest.get('total_trades', 0)
        total_pnl = latest.get('total_pnl', 0)
        agents = latest.get('agents', [])
    
    return jsonify({
        'total_trades': total_trades,
        'total_pnl': total_pnl,
        'agents': agents,
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False)
