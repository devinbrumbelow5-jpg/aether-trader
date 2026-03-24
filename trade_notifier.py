#!/usr/bin/env python3
"""
TRADE NOTIFIER - Alerts when trades execute
"""

import time
import sqlite3
from datetime import datetime

def check_for_trades():
    """Check database for new trades and notify."""
    conn = sqlite3.connect('/root/.openclaw/workspace/pro-trader/data/trading.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute('SELECT COUNT(*) FROM trades')
        count = cursor.fetchone()[0]
        
        if count > 0:
            cursor.execute('SELECT * FROM trades ORDER BY timestamp DESC LIMIT 1')
            trade = cursor.fetchone()
            if trade:
                print(f"""
{'='*70}
🚨 TRADE EXECUTED - {trade[1]}
{'='*70}
Agent: {trade[2]}
Symbol: {trade[3]}
Side: {trade[4]}
Price: ${trade[5]:,.2f}
Size: {trade[6]:.4f}
P&L: ${trade[7]:,.2f}
Reason: {trade[8]}
{'='*70}
                """)
    except:
        pass
    
    conn.close()

if __name__ == '__main__':
    print("Trade notifier watching...")
    last_count = 0
    
    while True:
        time.sleep(30)  # Check every 30 seconds
        check_for_trades()
