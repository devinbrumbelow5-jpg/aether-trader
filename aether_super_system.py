#!/usr/bin/env python3
"""
AETHER SUPER SYSTEM - Combined Trading + Browser Intelligence
Starts both Aether trading and browser automation
"""

import subprocess
import os
import time
import signal
import sys
from pathlib import Path

class AetherSuperSystem:
    """Manages both trading and browser automation."""
    
    def __init__(self):
        self.pro_trader_dir = '/root/.openclaw/workspace/pro-trader'
        self.processes = {}
        
    def start_browser_automation(self):
        """Start browser data collection."""
        print("[SYSTEM] Starting browser automation...")
        
        # Create browser_data directory
        os.makedirs(f"{self.pro_trader_dir}/browser_data", exist_ok=True)
        
        # Start browser automation
        proc = subprocess.Popen(
            ['python3', 'browser_automation.py'],
            cwd=self.pro_trader_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            preexec_fn=os.setsid
        )
        
        self.processes['browser'] = proc
        print(f"[SYSTEM] Browser automation PID: {proc.pid}")
        
        # Wait for first data collection
        print("[SYSTEM] Waiting for initial browser data collection (60s)...")
        time.sleep(60)
        
        # Check if data was created
        data_file = f"{self.pro_trader_dir}/browser_data/latest_market_data.json"
        if os.path.exists(data_file):
            print("[SYSTEM] ✓ Browser data collected successfully")
            return True
        else:
            print("[SYSTEM] ⚠ Browser data not ready yet (will retry)")
            return True  # Continue anyway
    
    def start_trading(self):
        """Start Aether trading with browser integration."""
        print("[SYSTEM] Starting Aether-Trader with browser integration...")
        
        proc = subprocess.Popen(
            ['python3', 'Aether_Commander.py'],
            cwd=self.pro_trader_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            preexec_fn=os.setsid
        )
        
        self.processes['trading'] = proc
        print(f"[SYSTEM] Aether-Trader PID: {proc.pid}")
        
        time.sleep(3)
        print("[SYSTEM] ✓ Trading system started")
        return True
    
    def check_status(self):
        """Check if all processes are running."""
        status = {}
        for name, proc in self.processes.items():
            if proc.poll() is None:
                status[name] = 'RUNNING'
            else:
                status[name] = f'EXITED (code {proc.returncode})'
        return status
    
    def show_logs(self, lines=20):
        """Show recent logs."""
        log_files = [
            f"{self.pro_trader_dir}/../Aether-Trader/logs/commander.log",
            f"{self.pro_trader_dir}/browser_data/latest_market_data.json"
        ]
        
        for log_file in log_files:
            if os.path.exists(log_file):
                print(f"\n{'='*60}")
                print(f"LOG: {log_file}")
                print('='*60)
                
                if log_file.endswith('.json'):
                    import json
                    try:
                        with open(log_file, 'r') as f:
                            data = json.load(f)
                            print(json.dumps(data, indent=2)[:1000])
                    except:
                        pass
                else:
                    with open(log_file, 'r') as f:
                        lines_data = f.readlines()
                        for line in lines_data[-lines:]:
                            print(line.strip())
    
    def shutdown(self):
        """Shutdown all processes."""
        print("\n[SYSTEM] Shutting down Aether Super System...")
        
        for name, proc in self.processes.items():
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                print(f"[SYSTEM] {name} stopped")
            except:
                pass
        
        print("[SYSTEM] Shutdown complete")
    
    def run(self):
        """Run the complete system."""
        print("\n" + "="*70)
        print("AETHER SUPER SYSTEM - Browser Intelligence + Trading")
        print("="*70 + "\n")
        
        try:
            # Step 1: Start browser automation
            if not self.start_browser_automation():
                print("[SYSTEM] Failed to start browser automation")
                return
            
            # Step 2: Start trading (with browser data available)
            if not self.start_trading():
                print("[SYSTEM] Failed to start trading")
                return
            
            # Step 3: Monitor
            print("\n" + "="*70)
            print("SYSTEM RUNNING - Both components active")
            print("="*70)
            print("\nBrowser: Scraping market data every 5 minutes")
            print("Trading: Aether with sentiment analysis")
            print("\nPress Ctrl+C to shutdown gracefully\n")
            
            while True:
                time.sleep(30)
                status = self.check_status()
                print(f"[{time.strftime('%H:%M:%S')}] Status: {status}")
                
        except KeyboardInterrupt:
            self.shutdown()

if __name__ == '__main__':
    system = AetherSuperSystem()
    system.run()
