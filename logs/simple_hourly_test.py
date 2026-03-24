#!/usr/bin/env python3
"""
Simple Hourly Paper Trading Test
Direct output, runs for exactly 60 minutes
"""

import sys
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from agents.production_agents import ProductionAgent
from core.production_feed import production_feed

TEST_DURATION = 60 * 60  # 60 minutes in seconds
REPORT_PATH = '/root/.openclaw/workspace/pro-trader/logs/hourly_test_report.json'

def main():
    print("\n" + "="*70)
    print("HOURLY PAPER TRADING TEST - Starting")
    print("="*70)
    
    # Create agents
    print("\n🤖 Creating agents...")
    kotegawa = ProductionAgent("Kotegawa_BTC", "BTC", "kotegawa", 10000.0)
    wynn = ProductionAgent("Wynn_ETH", "ETH", "wynn", 10000.0)
    scalper = ProductionAgent("Scalper_SOL", "SOL", "scalper", 10000.0)
    
    agents = {
        "Kotegawa_BTC": kotegawa,
        "Wynn_ETH": wynn,
        "Scalper_SOL": scalper
    }
    
    for name, agent in agents.items():
        print(f"   ✅ {name} - {agent.strategy} on {agent.symbol}")
    
    # Start feed
    print("\n🚀 Starting production feed...")
    production_feed.subscribe(["BTC", "ETH", "SOL"])
    production_feed.start()
    
    # Start agents
    print("🚀 Starting agents...")
    for name, agent in agents.items():
        agent.start()
    
    print("\n✅ All systems operational")
    print("="*70)
    
    # Monitoring
    start_time = datetime.now()
    end_time = start_time + timedelta(seconds=TEST_DURATION)
    
    print(f"\n📊 Test started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"⏱️  Will complete: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n" + "="*70)
    print("LIVE TRADING LOG")
    print("="*70)
    
    # Tracking
    metrics = {
        'total_trades': 0,
        'trades_per_agent': {name: 0 for name in agents},
        'pnl_per_agent': {name: 0 for name in agents},
        'trade_log': []
    }
    
    last_status = time.time()
    
    try:
        while datetime.now() < end_time:
            current_time = datetime.now()
            elapsed = (current_time - start_time).total_seconds()
            remaining = (end_time - current_time).total_seconds()
            
            # Check each agent
            for name, agent in agents.items():
                status = agent.get_status()
                current_trades = status['total_trades']
                
                # Detect new trades
                if current_trades > metrics['trades_per_agent'][name]:
                    metrics['total_trades'] += (current_trades - metrics['trades_per_agent'][name])
                    metrics['trades_per_agent'][name] = current_trades
                    metrics['pnl_per_agent'][name] = status['total_pnl']
                    
                    trade_entry = {
                        'timestamp': current_time.isoformat(),
                        'agent': name,
                        'symbol': agent.symbol,
                        'strategy': agent.strategy,
                        'trades': current_trades,
                        'pnl': status['total_pnl']
                    }
                    metrics['trade_log'].append(trade_entry)
                    
                    print(f"💰 {current_time.strftime('%H:%M:%S')} | {name:15} | "
                          f"Trades: {current_trades:3d} | P&L: ${status['total_pnl']:8.2f}")
                else:
                    metrics['pnl_per_agent'][name] = status['total_pnl']
            
            # Status update every 5 minutes
            if time.time() - last_status >= 300:
                mins_elapsed = int(elapsed / 60)
                mins_remaining = int(remaining / 60)
                
                print(f"\n{'='*70}")
                print(f"⏱️  STATUS UPDATE - {mins_elapsed}m elapsed, {mins_remaining}m remaining")
                print(f"{'='*70}")
                
                for name, agent in agents.items():
                    status = agent.get_status()
                    print(f"🤖 {name:15} | Trades: {status['total_trades']:3d} | "
                          f"P&L: ${status['total_pnl']:8.2f} | Win: {status['win_rate']:5.1f}%")
                
                feed_status = production_feed.get_status()
                print(f"📡 Feed: {feed_status['ticks_received']} ticks | "
                      f"Latency: {feed_status['avg_latency_ms']:.0f}ms")
                print(f"{'='*70}\n")
                
                last_status = time.time()
            
            time.sleep(1)  # Check every second
            
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
    
    # Stop all systems
    print("\n" + "="*70)
    print("STOPPING SYSTEMS")
    print("="*70)
    
    for name, agent in agents.items():
        agent.stop()
        print(f"⏹️  {name} stopped")
    
    production_feed.stop()
    print("⏹️  Production feed stopped")
    
    # Generate report
    end_time = datetime.now()
    total_pnl = sum(metrics['pnl_per_agent'].values())
    
    report = {
        'test_info': {
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_minutes': int((end_time - start_time).total_seconds() / 60),
            'duration_seconds': (end_time - start_time).total_seconds()
        },
        'summary': {
            'total_trades': metrics['total_trades'],
            'total_pnl': round(total_pnl, 2),
            'agents_active': 3,
            'test_status': 'COMPLETED'
        },
        'agent_performance': {}
    }
    
    for name, agent in agents.items():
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
            'ticks_processed': status['ticks_received']
        }
    
    # Save report
    Path(REPORT_PATH).parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, 'w') as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    print("\n" + "="*70)
    print("HOURLY PAPER TRADING TEST - FINAL REPORT")
    print("="*70)
    print(f"\n📅 Start: {report['test_info']['start_time']}")
    print(f"📅 End: {report['test_info']['end_time']}")
    print(f"⏱️  Duration: {report['test_info']['duration_minutes']} minutes")
    
    print(f"\n📊 SUMMARY")
    print(f"   Total Trades: {report['summary']['total_trades']}")
    print(f"   Total P&L: ${report['summary']['total_pnl']:,.2f}")
    
    print(f"\n🤖 AGENT PERFORMANCE")
    for name, perf in report['agent_performance'].items():
        print(f"\n   {name} ({perf['strategy']} on {perf['symbol']}):")
        print(f"      Trades: {perf['total_trades']} | Win Rate: {perf['win_rate']:.1f}%")
        print(f"      P&L: ${perf['total_pnl']:,.2f} | Return: {perf['return_percent']:.2f}%")
        print(f"      Balance: ${perf['initial_balance']:,.2f} → ${perf['final_balance']:,.2f}")
    
    print(f"\n💾 Report saved to: {REPORT_PATH}")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
