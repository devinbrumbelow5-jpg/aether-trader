#!/usr/bin/env python3
"""
Aether Trading System Watchdog
Monitors trading system health and auto-restarts on failure
"""

import subprocess
import time
import logging
import os
import signal
import sys
from datetime import datetime
from pathlib import Path

# Setup logging
log_dir = Path('/root/.openclaw/workspace/pro-trader/logs')
log_dir.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [WATCHDOG] %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'watchdog.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TradingSystemWatchdog:
    """Monitors and auto-restarts trading system."""
    
    def __init__(self):
        self.check_interval = 60  # Check every 60 seconds
        self.restart_cooldown = 300  # 5 min cooldown between restarts
        self.max_restarts = 5  # Max restarts per hour
        self.restart_count = 0
        self.last_restart = None
        self.db_path = '/root/.openclaw/workspace/Aether-Trader/data/commander.db'
        
    def is_trading_system_running(self) -> bool:
        """Check if trading system processes are alive."""
        try:
            # Check for aether_super_system.py
            result = subprocess.run(
                ['pgrep', '-f', 'aether_super_system.py'],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                logger.warning("Trading system process not found")
                return False
            
            # Check for browser_automation.py
            result = subprocess.run(
                ['pgrep', '-f', 'browser_automation.py'],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                logger.warning("Browser automation not found")
                return False
                
            # Check Chrome processes
            result = subprocess.run(
                ['pgrep', '-f', 'chrome-headless-shell'],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                logger.warning("Chrome browser not found")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking system status: {e}")
            return False
    
    def check_recent_trading_activity(self) -> bool:
        """Check if there have been trades in the last 15 minutes."""
        try:
            result = subprocess.run(
                ['sqlite3', self.db_path,
                 "SELECT COUNT(*) FROM trades WHERE timestamp > datetime('now', '-15 minutes');"],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                trade_count = int(result.stdout.strip())
                if trade_count > 0:
                    logger.debug(f"Recent trading activity: {trade_count} trades in last 15 min")
                    return True
                else:
                    logger.warning("No trades in last 15 minutes - may indicate stale system")
                    return False
            return True  # If can't check, assume OK
        except Exception as e:
            logger.error(f"Error checking trading activity: {e}")
            return True
    
    def kill_existing_processes(self):
        """Kill all trading-related processes."""
        logger.info("Killing existing trading processes...")
        processes = [
            'aether_super_system.py',
            'browser_automation.py',
            'chrome-headless-shell'
        ]
        for proc in processes:
            subprocess.run(['pkill', '-9', '-f', proc], capture_output=True)
        time.sleep(2)  # Wait for processes to die
    
    def start_trading_system(self) -> bool:
        """Start the trading system."""
        try:
            logger.info("Starting trading system...")
            
            # Change to pro-trader directory
            os.chdir('/root/.openclaw/workspace/pro-trader')
            
            # Start the super system
            subprocess.Popen(
                ['nohup', 'python3', 'aether_super_system.py'],
                stdout=open('logs/super_system.log', 'a'),
                stderr=subprocess.STDOUT,
                preexec_fn=os.setsid
            )
            
            logger.info("Trading system start command issued")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start trading system: {e}")
            return False
    
    def can_restart(self) -> bool:
        """Check if we can restart (rate limiting)."""
        if self.last_restart is None:
            return True
        
        time_since_restart = (datetime.now() - self.last_restart).total_seconds()
        
        # Reset counter after 1 hour
        if time_since_restart > 3600:
            self.restart_count = 0
            return True
        
        # Check cooldown
        if time_since_restart < self.restart_cooldown:
            logger.warning(f"Restart cooldown active: {self.restart_cooldown - time_since_restart:.0f}s remaining")
            return False
        
        # Check max restarts
        if self.restart_count >= self.max_restarts:
            logger.error(f"Max restarts ({self.max_restarts}) reached. Manual intervention required.")
            return False
        
        return True
    
    def restart_system(self):
        """Perform a full system restart."""
        if not self.can_restart():
            return False
        
        logger.warning(f"🚨 RESTARTING TRADING SYSTEM (attempt {self.restart_count + 1}/{self.max_restarts})")
        
        # Kill existing
        self.kill_existing_processes()
        
        # Wait
        time.sleep(3)
        
        # Start new
        if self.start_trading_system():
            self.restart_count += 1
            self.last_restart = datetime.now()
            logger.info(f"✅ Trading system restarted successfully")
            return True
        else:
            logger.error("❌ Failed to restart trading system")
            return False
    
    def get_system_health(self) -> dict:
        """Get comprehensive system health status."""
        health = {
            'timestamp': datetime.now().isoformat(),
            'processes_running': self.is_trading_system_running(),
            'recent_activity': self.check_recent_trading_activity(),
            'restarts_today': self.restart_count,
            'status': 'HEALTHY'
        }
        
        if not health['processes_running']:
            health['status'] = 'CRITICAL - No Processes'
        elif not health['recent_activity']:
            health['status'] = 'WARNING - No Recent Trades'
        
        return health
    
    def run_health_check(self):
        """Single health check cycle."""
        health = self.get_system_health()
        
        if health['status'] == 'HEALTHY':
            logger.info("✅ System healthy - All processes running with recent trading activity")
            return True
        
        elif health['status'].startswith('WARNING'):
            logger.warning(f"⚠️ {health['status']}")
            # Don't restart yet, just warn
            return True
        
        elif health['status'].startswith('CRITICAL'):
            logger.error(f"🚨 {health['status']}")
            self.restart_system()
            return False
        
        return True
    
    def run(self):
        """Main watchdog loop."""
        logger.info("=" * 60)
        logger.info("AETHER TRADING SYSTEM WATCHDOG STARTED")
        logger.info(f"Check interval: {self.check_interval}s")
        logger.info(f"Max restarts per hour: {self.max_restarts}")
        logger.info(f"Restart cooldown: {self.restart_cooldown}s")
        logger.info("=" * 60)
        
        # Initial health check
        self.run_health_check()
        
        while True:
            try:
                time.sleep(self.check_interval)
                self.run_health_check()
                
            except KeyboardInterrupt:
                logger.info("Watchdog stopped by user")
                break
            except Exception as e:
                logger.error(f"Watchdog error: {e}")
                time.sleep(10)  # Short sleep on error

if __name__ == '__main__':
    watchdog = TradingSystemWatchdog()
    watchdog.run()
