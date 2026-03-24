#!/usr/bin/env python3
"""
AETHER REPORTER - 15 Minute Trading Reports
Generates concise reports from trading system
"""

import json
import sqlite3
import requests
from datetime import datetime
import sys

DB_PATH = '/root/.openclaw/workspace/pro-trader/data/trading.db'
LOG_PATH = '/root/.openclaw/workspace/pro-trader/logs/commander.log'

def get_dashboard_stats():
    """Fetch from dashboard API."""
    try:
        r = requests.get('http://localhost:5000/api/stats', timeout=5)
        return r.json()
    except:
        return None

def get_db_stats():
    """Get from SQLite."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM trades')
        trades = cursor.fetchone()[0]
        
        cursor.execute('SELECT COALESCE(SUM(pnl), 0) FROM trades')
        pnl = cursor.fetchone()[0]
        
        conn.close()
        return {'trades': trades, 'pnl': pnl}
    except:
        return None

def get_recent_log():
    """Get last 20 lines from commander log."""
    try:
        with open(LOG_PATH, 'r') as f:
            lines = f.readlines()
            return lines[-20:]
    except:
        return []

def generate_report():
    """Generate full report."""
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    print(f"""
╔══════════════════════════════════════════════════════════════════╗
║     AETHER TRADING REPORT - {now}     ║
╠══════════════════════════════════════════════════════════════════╣""")
    
    # Dashboard Stats (Most Reliable)
    stats = get_dashboard_stats()
    if stats:
        print(f"""║ 📊 DASHBOARD METRICS                                             ║
║ ─────────────────────────────────────────────────────────────────║
║   Total P&L:     ${stats['total_pnl']:>10,.2f}                                   ║
║   Total Trades: {stats['total_trades']:>10}                                     ║
║   Win Rate:      {stats['win_rate']:>10.1f}%                                   ║
║   Active Bots:   {stats['active_bots']:>10}/{stats['total_bots']}                                       ║
║   Balance:       ${stats['total_balance']:>10,.2f}                                   ║
║   Uptime:        {stats['uptime']:>10}                                    ║""")
        
        # Best/Worst
        print(f"""║ ─────────────────────────────────────────────────────────────────║
║   🏆 Best Bot:    {stats['best_bot'][:20]:<20}                             ║""")
        for bot in stats['bot_heatmap']:
            if bot['color'] == '#ff1744':  # Red = worst
                print(f"║   ⚠️  Worst Bot:   {bot['name'][:20]:<20} {bot['pnl']:>12}              ║")
                break
    else:
        print("║ ⚠️  Dashboard not responding                                    ║")
    
    # Database Stats (Backup)
    db = get_db_stats()
    if db:
        print(f"""║ ─────────────────────────────────────────────────────────────────║
║   💾 DB Trades:   {db['trades']:>10}                                     ║
║   💾 DB P&L:      ${db['pnl']:>10,.2f}                                   ║""")
    
    print("""╚══════════════════════════════════════════════════════════════════╝""")
    
    return stats

if __name__ == '__main__':
    generate_report()
