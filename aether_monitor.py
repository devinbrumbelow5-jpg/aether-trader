#!/usr/bin/env python3
"""
Aether-Trader Subagent Monitor
Runs every 10 minutes to check system status and log findings.
"""

import subprocess
import datetime
import os
import re

LOG_FILE = "/root/.openclaw/workspace/pro-trader/logs/subagent_activity.log"
AETHER_LOG = "/root/.openclaw/workspace/pro-trader/logs/aether_live.log"

def log_message(msg):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {msg}\n")
    print(f"[{timestamp}] {msg}")

def check_aether_status():
    """Check if Aether_Commander.py is running"""
    try:
        result = subprocess.run(
            ["pgrep", "-f", "Aether_Commander.py"],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            return True, result.stdout.strip()
        return False, None
    except Exception as e:
        return False, str(e)

def read_latest_logs():
    """Read the last 50 lines of aether log"""
    try:
        if os.path.exists(AETHER_LOG):
            with open(AETHER_LOG, "r") as f:
                lines = f.readlines()
                return lines[-50:] if len(lines) > 50 else lines
        return []
    except Exception as e:
        return [f"Error reading log: {e}"]

def parse_pl_from_logs(lines):
    """Extract P&L from log lines"""
    total_pl = 0.0
    active_bots = 0
    
    for line in lines:
        # Look for P&L patterns
        pl_match = re.search(r'P&L:\s*\$?([+-]?\d+\.?\d*)', line)
        if pl_match:
            try:
                total_pl = float(pl_match.group(1))
            except:
                pass
        
        # Count active bots
        if "Active Bots:" in line:
            bot_match = re.search(r'Active Bots:\s*(\d+)', line)
            if bot_match:
                active_bots = int(bot_match.group(1))
    
    return total_pl, active_bots

def main():
    log_message("="*60)
    log_message("AETHER SUBAGENT CHECK-IN")
    log_message("="*60)
    
    # Check if running
    is_running, pid = check_aether_status()
    log_message(f"Is Aether Running: {'YES' if is_running else 'NO'}")
    
    if is_running:
        log_message(f"Process ID: {pid}")
    
    # Read logs
    logs = read_latest_logs()
    
    # Parse stats
    total_pl, active_bots = parse_pl_from_logs(logs)
    log_message(f"Current P&L: ${total_pl:+.2f}")
    log_message(f"Active Bots: {active_bots}/12")
    
    # Show recent trades
    log_message("Recent Activity:")
    recent_trades = [l for l in logs if "BUY" in l or "SELL" in l or "CYCLE" in l][-10:]
    for line in recent_trades:
        line = line.strip()
        if line:
            log_message(f"  {line}")
    
    # Recommendations
    if not is_running:
        log_message("⚠️ CRITICAL: Aether is NOT running! Restart required.")
    elif active_bots < 12:
        log_message(f"⚠️ WARNING: Only {active_bots}/12 bots active")
    elif total_pl < -100:
        log_message(f"⚠️ WARNING: Significant drawdown: ${total_pl:.2f}")
    else:
        log_message("✅ System operating normally")
    
    log_message("="*60)

if __name__ == "__main__":
    main()
