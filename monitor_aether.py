#!/usr/bin/env python3
"""
AETHER AUTONOMOUS MONITOR
Runs every 10 minutes to analyze performance and log insights
"""

import os
import re
import time
import json
from datetime import datetime, timedelta
from collections import defaultdict

LOG_FILE = '/root/.openclaw/workspace/pro-trader/logs/aether_live.log'
MONITOR_LOG = '/root/.openclaw/workspace/pro-trader/logs/ai_monitor.log'

def parse_log():
    """Parse the commander log for performance data."""
    if not os.path.exists(LOG_FILE):
        return None
    
    with open(LOG_FILE, 'r') as f:
        content = f.read()
    
    # Extract cycle reports
    cycles = []
    cycle_pattern = r'CYCLE #(\d+) COMPLETE.*?Active Bots: (\d+).*?Total Trades: (\d+).*?Total P&L: \$([+-]?\d+\.\d+)' 
    
    for match in re.finditer(cycle_pattern, content, re.DOTALL):
        cycles.append({
            'cycle': int(match.group(1)),
            'active_bots': int(match.group(2)),
            'total_trades': int(match.group(3)),
            'total_pnl': float(match.group(4))
        })
    
    # Extract bot performance from top performers section
    bot_performance = defaultdict(lambda: {'trades': 0, 'pnl': 0.0, 'score': 100.0})
    
    # Pattern for individual trades
    trade_pattern = r'([🔵🔴🟢]) (Aether_\w+): (BUY|SELL).*?\$([+-]?[\d,]+\.?\d*)'
    for match in re.finditer(trade_pattern, content):
        emoji, bot_name, side, value = match.groups()
        side = side.strip()
        value_str = value.replace(',', '')
        
        if side == 'SELL' and 'P&L' in content[match.start():match.end()+50]:
            # Extract P&L from the same line context
            pnl_match = re.search(r'P&L: \$([+-]?\d+\.?\d*)', content[match.start():match.end()+100])
            score_match = re.search(r'Score: ([\d.]+)', content[match.start():match.end()+100])
            if pnl_match:
                bot_performance[bot_name]['trades'] += 1
                bot_performance[bot_name]['pnl'] += float(pnl_match.group(1))
            if score_match:
                bot_performance[bot_name]['score'] = float(score_match.group(1))
    
    return {
        'cycles': cycles,
        'bot_performance': dict(bot_performance),
        'timestamp': datetime.now().isoformat()
    }

def analyze_performance(data):
    """Analyze and generate insights."""
    if not data or not data['cycles']:
        return "No data available yet."
    
    latest_cycle = data['cycles'][-1]
    
    # Calculate running stats
    total_pnl = latest_cycle['total_pnl']
    total_trades = latest_cycle['total_trades']
    active_bots = latest_cycle['active_bots']
    
    # Identify best/worst performers
    bot_perf = data['bot_performance']
    if bot_perf:
        sorted_bots = sorted(bot_perf.items(), key=lambda x: x[1]['pnl'], reverse=True)
        best_bot = sorted_bots[0] if sorted_bots else None
        worst_bot = sorted_bots[-1] if len(sorted_bots) > 1 else None
        
        # Check for low scores
        low_score_bots = [name for name, perf in bot_perf.items() if perf['score'] < 50]
    else:
        best_bot = worst_bot = None
        low_score_bots = []
    
    report = f"""
{'='*70}
📊 AETHER MONITOR REPORT - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*70}

📈 CURRENT STATUS:
  Active Bots: {active_bots}
  Total Trades: {total_trades}
  Running P&L: ${total_pnl:+.2f}

🏆 TOP PERFORMER:
  {best_bot[0] if best_bot else 'N/A'}: {best_bot[1]['trades'] if best_bot else 0} trades, ${best_bot[1]['pnl'] if best_bot else 0:+.2f} P&L

⚠️ UNDERPERFORMERS:
  {worst_bot[0] if worst_bot else 'N/A'}: {worst_bot[1]['trades'] if worst_bot else 0} trades, ${worst_bot[1]['pnl'] if worst_bot else 0:+.2f} P&L

🚨 CRITICAL ALERTS:
"""
    
    if low_score_bots:
        report += f"  Bots below 50 score: {', '.join(low_score_bots)}\n"
    else:
        report += "  All bots above critical threshold (score >= 50)\n"
    
    if total_pnl < -100:
        report += f"  ⚠️ P&L below -$100: ${total_pnl:.2f}\n"
    
    report += f"\n{'='*70}\n"
    
    return report

def main():
    """Main monitoring loop."""
    os.makedirs(os.path.dirname(MONITOR_LOG), exist_ok=True)
    
    # Parse and analyze
    data = parse_log()
    report = analyze_performance(data)
    
    # Log to file
    with open(MONITOR_LOG, 'a') as f:
        f.write(report + '\n')
    
    # Also print to console
    print(report)

if __name__ == '__main__':
    main()
