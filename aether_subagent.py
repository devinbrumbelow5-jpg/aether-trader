#!/usr/bin/env python3
"""
AETHER SUB-AGENT WRAPPER
Reports status back to parent session via files
"""

import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from Aether_Commander import AetherCommander
import time
import json
from datetime import datetime

class SubAgentAether(AetherCommander):
    """Aether that reports back like a sub-agent."""
    
    def report_status(self, message: str):
        """Write status to file for parent to read."""
        status = {
            'timestamp': datetime.now().isoformat(),
            'message': message,
            'cycle': self.cycle_count,
            'active_bots': len([b for b in self.bots.values() if b.active]),
            'total_pnl': sum(b.total_pnl for b in self.bots.values()),
            'total_trades': sum(b.trades for b in self.bots.values())
        }
        
        with open('/root/.openclaw/workspace/pro-trader/logs/subagent_status.json', 'w') as f:
            json.dump(status, f)
        
        # Also print for logs
        print(f"[SUBAGENT-REPORT] {message}", flush=True)
    
    def run(self):
        """Run with sub-agent reporting."""
        self.report_status("Aether Sub-Agent starting...")
        
        # Modified loop with reporting
        trading_counter = 0
        
        try:
            while True:
                self.run_trading_cycle()
                trading_counter += 1
                
                if trading_counter % 6 == 0:
                    self.cycle_count += 1
                    report = self.generate_report()
                    self.report_status(f"Cycle {self.cycle_count} complete. {report}")
                    
                    if self.cycle_count % 5 == 0:
                        self.optimize_bots()
                        self.report_status("Optimization complete")
                    
                    self.save_performance()
                
                time.sleep(10)
                
        except KeyboardInterrupt:
            self.report_status("Shutting down...")
            self.save_performance()

if __name__ == '__main__':
    aether = SubAgentAether()
    aether.run()
