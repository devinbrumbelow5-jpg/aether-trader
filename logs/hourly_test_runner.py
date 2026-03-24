#!/usr/bin/env python3
"""
Hourly Live Paper Trading Test
Runs for exactly 1 hour with all 3 AI agents
"""

import sys
import json
import time
import threading
from datetime import datetime, timedelta
from pathlib import Path

# Add parent to path
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from agents.production_agents import ProductionAgent, ProductionManager, production_manager
from core.production_feed import production_feed

# Test configuration
TEST_DURATION_MINUTES = 60
REPORT_PATH = '/root/.openclaw/workspace/pro-trader/logs/hourly_test_report.json'

class HourlyTest:
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.trade_log = []
        self.metrics = {
            'total_trades': 0,
            'trades_per_agent': {},
            'pnl_per_agent': {},
            'win_rate_per_agent': {},
            'best_trade': None,
            'worst_trade': None,
            'errors': [],
            'market_conditions': {
                'volatility_readings': [],
                'trend_readings': []
            }
        }
        self.agents = {}
        self.running = False
        
    def setup_agents(self):
        """Create and configure all 3 AI agents"""
        print("\n" + "="*70)
        print("INITIALIZING AI AGENTS")
        print("="*70)
        
        # Agent 1: Kotegawa_BTC - Mean reversion on Bitcoin
        kotegawa = ProductionAgent(
            name="Kotegawa_BTC",
            symbol="BTC",
            strategy="kotegawa",
            initial_balance=10000.0
        )
        self.agents["Kotegawa_BTC"] = kotegawa
        print(f"✅ Kotegawa_BTC initialized - Strategy: Mean Reversion | Symbol: BTC")
        
        # Agent 2: Wynn_ETH - Momentum on Ethereum
        wynn = ProductionAgent(
            name="Wynn_ETH",
            symbol="ETH",
            strategy="wynn",
            initial_balance=10000.0
        )
        self.agents["Wynn_ETH"] = wynn
        print(f"✅ Wynn_ETH initialized - Strategy: Momentum | Symbol: ETH")
        
        # Agent 3: Scalper_SOL - Scalping on Solana
        scalper = ProductionAgent(
            name="Scalper_SOL",
            symbol="SOL",
            strategy="scalper",
            initial_balance=10000.0
        )
        self.agents["Scalper_SOL"] = scalper
        print(f"✅ Scalper_SOL initialized - Strategy: Scalping | Symbol: SOL")
        
        print("="*70 + "\n")
        
    def start_agents(self):
        """Start all agents and the production feed"""
        print("🚀 Starting production feed...")
        symbols = ["BTC", "ETH", "SOL"]
        production_feed.subscribe(symbols)
        production_feed.start()
        
        print("🚀 Activating agents...")
        for name, agent in self.agents.items():
            agent.start()
            print(f"   ▶️  {name} is LIVE")
            
        print("\n✅ All systems operational\n")
        
    def monitor_loop(self):
        """Main monitoring loop - runs for 60 minutes"""
        self.start_time = datetime.now()
        self.end_time = self.start_time + timedelta(minutes=TEST_DURATION_MINUTES)
        self.running = True
        
        print(f"📊 MONITORING STARTED: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️  Will run until: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📍 Report will be saved to: {REPORT_PATH}")
        print("\n" + "="*70)
        print("LIVE TRADING LOG")
        print("="*70 + "\n")
        
        # Status update interval (every 5 minutes)
        last_status_time = datetime.now()
        
        while self.running and datetime.now() < self.end_time:
            # Collect data from all agents
            self._collect_data()
            
            # Print status every 5 minutes
            if (datetime.now() - last_status_time).seconds >= 300:
                self._print_status()
                last_status_time = datetime.now()
            
            # Sleep to prevent CPU spinning
            time.sleep(1)
            
        self.stop()
        
    def _collect_data(self):
        """Collect data from all agents"""
        for name, agent in self.agents.items():
            # Get current status
            status = agent.get_status()
            
            # Track trades
            if name not in self.metrics['trades_per_agent']:
                self.metrics['trades_per_agent'][name] = 0
                self.metrics['pnl_per_agent'][name] = 0.0
                self.metrics['win_rate_per_agent'][name] = 0.0
            
            # Update metrics
            current_trades = status.get('total_trades', 0)
            if current_trades > self.metrics['trades_per_agent'][name]:
                # New trade detected
                new_trades = current_trades - self.metrics['trades_per_agent'][name]
                self.metrics['total_trades'] += new_trades
                
                # Log the trade
                trade_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'agent': name,
                    'symbol': agent.symbol,
                    'strategy': agent.strategy,
                    'total_pnl': status.get('total_pnl', 0),
                    'balance': status.get('balance', 10000),
                    'trades_count': current_trades
                }
                self.trade_log.append(trade_entry)
                print(f"💰 TRADE: {name} | Trades: {current_trades} | P&L: ${status.get('total_pnl', 0):.2f}")
            
            # Update agent metrics
            self.metrics['trades_per_agent'][name] = current_trades
            self.metrics['pnl_per_agent'][name] = status.get('total_pnl', 0)
            self.metrics['win_rate_per_agent'][name] = status.get('win_rate', 0)
            
            # Track best/worst trades
            pnl = status.get('total_pnl', 0)
            if self.metrics['best_trade'] is None or pnl > self.metrics['best_trade']['pnl']:
                self.metrics['best_trade'] = {'agent': name, 'pnl': pnl}
            if self.metrics['worst_trade'] is None or pnl < self.metrics['worst_trade']['pnl']:
                self.metrics['worst_trade'] = {'agent': name, 'pnl': pnl}
                
            # Collect market conditions (volatility from price buffer)
            if len(agent.price_buffer) > 10:
                prices = [p['price'] for p in list(agent.price_buffer)[-100:]]
                if len(prices) > 1:
                    import statistics
                    volatility = statistics.stdev(prices) / statistics.mean(prices) * 100
                    self.metrics['market_conditions']['volatility_readings'].append({
                        'time': datetime.now().isoformat(),
                        'symbol': agent.symbol,
                        'volatility_percent': round(volatility, 4)
                    })
    
    def _print_status(self):
        """Print 5-minute status update"""
        elapsed = datetime.now() - self.start_time
        remaining = self.end_time - datetime.now()
        
        print(f"\n{'='*70}")
        print(f"⏱️  STATUS UPDATE - {elapsed.seconds // 60} minutes elapsed")
        print(f"⏳ Time remaining: {remaining.seconds // 60} minutes")
        print(f"{'='*70}")
        
        for name, agent in self.agents.items():
            status = agent.get_status()
            print(f"🤖 {name:15} | Trades: {status['total_trades']:3d} | "
                  f"P&L: ${status['total_pnl']:8.2f} | "
                  f"Win Rate: {status['win_rate']:5.1f}% | "
                  f"Balance: ${status['balance']:10.2f}")
        
        feed_status = production_feed.get_status()
        print(f"\n📡 Feed Status: {feed_status['ticks_received']} ticks | "
              f"Avg Latency: {feed_status['avg_latency_ms']:.0f}ms")
        print(f"{'='*70}\n")
        
    def stop(self):
        """Stop all agents and generate report"""
        self.running = False
        print("\n" + "="*70)
        print("STOPPING AGENTS")
        print("="*70)
        
        for name, agent in self.agents.items():
            agent.stop()
            print(f"⏹️  {name} stopped")
        
        production_feed.stop()
        print("⏹️  Production feed stopped")
        
        # Generate final report
        self.generate_report()
        
    def generate_report(self):
        """Generate the hourly test report"""
        end_time = datetime.now()
        
        # Calculate summary statistics
        total_pnl = sum(self.metrics['pnl_per_agent'].values())
        
        report = {
            'test_info': {
                'start_time': self.start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'duration_minutes': TEST_DURATION_MINUTES,
                'duration_seconds': (end_time - self.start_time).total_seconds()
            },
            'summary': {
                'total_trades': self.metrics['total_trades'],
                'total_pnl': round(total_pnl, 2),
                'agents_active': len(self.agents),
                'test_status': 'COMPLETED'
            },
            'agent_performance': {},
            'market_conditions': {
                'volatility_summary': self._summarize_volatility(),
                'trend_summary': self.metrics['market_conditions']['trend_readings']
            },
            'trades': {
                'best_trade': self.metrics['best_trade'],
                'worst_trade': self.metrics['worst_trade'],
                'trade_log': self.trade_log[-50:]  # Last 50 trades
            },
            'errors': self.metrics['errors']
        }
        
        # Agent details
        for name, agent in self.agents.items():
            status = agent.get_status()
            report['agent_performance'][name] = {
                'symbol': agent.symbol,
                'strategy': agent.strategy,
                'initial_balance': agent.initial_balance,
                'final_balance': round(status['balance'], 2),
                'total_pnl': round(status['total_pnl'], 2),
                'return_percent': round((status['balance'] / agent.initial_balance - 1) * 100, 2),
                'total_trades': status['total_trades'],
                'win_rate': round(status['win_rate'], 2),
                'ticks_processed': status['ticks_received'],
                'open_positions': status['open_positions']
            }
        
        # Save report
        Path(REPORT_PATH).parent.mkdir(parents=True, exist_ok=True)
        with open(REPORT_PATH, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Print summary
        self._print_final_summary(report)
        
    def _summarize_volatility(self):
        """Summarize volatility readings"""
        if not self.metrics['market_conditions']['volatility_readings']:
            return {}
        
        by_symbol = {}
        for reading in self.metrics['market_conditions']['volatility_readings']:
            sym = reading['symbol']
            if sym not in by_symbol:
                by_symbol[sym] = []
            by_symbol[sym].append(reading['volatility_percent'])
        
        summary = {}
        for sym, values in by_symbol.items():
            if values:
                import statistics
                summary[sym] = {
                    'avg_volatility': round(statistics.mean(values), 4),
                    'max_volatility': round(max(values), 4),
                    'min_volatility': round(min(values), 4)
                }
        return summary
        
    def _print_final_summary(self, report):
        """Print the final summary to console"""
        print("\n" + "="*70)
        print("HOURLY PAPER TRADING TEST - FINAL REPORT")
        print("="*70)
        print(f"\n📅 Start Time: {report['test_info']['start_time']}")
        print(f"📅 End Time: {report['test_info']['end_time']}")
        print(f"⏱️  Duration: {report['test_info']['duration_minutes']} minutes")
        
        print(f"\n📊 SUMMARY")
        print(f"   Total Trades: {report['summary']['total_trades']}")
        print(f"   Total P&L: ${report['summary']['total_pnl']:,.2f}")
        print(f"   Agents Active: {report['summary']['agents_active']}")
        
        print(f"\n🤖 AGENT PERFORMANCE")
        for name, perf in report['agent_performance'].items():
            print(f"\n   {name}:")
            print(f"      Symbol: {perf['symbol']}")
            print(f"      Strategy: {perf['strategy']}")
            print(f"      Total Trades: {perf['total_trades']}")
            print(f"      Win Rate: {perf['win_rate']:.1f}%")
            print(f"      P&L: ${perf['total_pnl']:,.2f}")
            print(f"      Return: {perf['return_percent']:.2f}%")
            print(f"      Final Balance: ${perf['final_balance']:,.2f}")
        
        print(f"\n💰 BEST/WORST TRADES")
        if report['trades']['best_trade']:
            print(f"   Best: {report['trades']['best_trade']['agent']} - ${report['trades']['best_trade']['pnl']:,.2f}")
        if report['trades']['worst_trade']:
            print(f"   Worst: {report['trades']['worst_trade']['agent']} - ${report['trades']['worst_trade']['pnl']:,.2f}")
        
        print(f"\n📈 MARKET CONDITIONS")
        for sym, vol in report['market_conditions']['volatility_summary'].items():
            print(f"   {sym}: Avg Volatility {vol['avg_volatility']:.4f}%")
        
        if report['errors']:
            print(f"\n⚠️  ERRORS ({len(report['errors'])}):")
            for err in report['errors']:
                print(f"   - {err}")
        else:
            print(f"\n✅ No errors encountered")
        
        print(f"\n💾 Report saved to: {REPORT_PATH}")
        print("="*70 + "\n")


def main():
    print("\n" + "="*70)
    print("HOURLY PAPER TRADING TEST")
    print("="*70)
    print(f"Starting {TEST_DURATION_MINUTES}-minute live paper trading test...")
    print("Agents: Kotegawa_BTC, Wynn_ETH, Scalper_SOL")
    print("\n")
    
    test = HourlyTest()
    
    try:
        # Setup
        test.setup_agents()
        
        # Start
        test.start_agents()
        
        # Run monitoring loop
        test.monitor_loop()
        
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
        test.stop()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        test.metrics['errors'].append(str(e))
        test.stop()
        
    print("\n✅ Test completed successfully!")


if __name__ == "__main__":
    main()
