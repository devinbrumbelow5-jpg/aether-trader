#!/usr/bin/env python3
# AGENT 1: TRADING BOT MANAGER
import time
import sys
sys.path.insert(0, '.')

from agents.production_agents import production_manager
from core.production_feed import production_feed

print("[AGENT-TRADING] Starting...")

# Create agents
for name, sym, strat in [
    ('Kotegawa_BTC', 'BTC', 'kotegawa'),
    ('Kotegawa_ETH', 'ETH', 'kotegawa'),
    ('Wynn_BTC', 'BTC', 'wynn'),
    ('Wynn_ETH', 'ETH', 'wynn'),
    ('Wynn_SOL', 'SOL', 'wynn'),
    ('Wynn_XRP', 'XRP', 'wynn'),
    ('Scalper_BTC', 'BTC', 'scalper'),
    ('Scalper_ETH', 'ETH', 'scalper')
]:
    production_manager.create(name, sym, strat, 10000)
    print(f"[AGENT-TRADING] Created: {name}")

# Start feed
production_feed.subscribe(['BTC', 'ETH', 'SOL', 'XRP'])
production_feed.start()
production_manager.start_all()

print("[AGENT-TRADING] All systems operational")

# Monitor loop
while True:
    time.sleep(300)  # 5 min
    total_trades = sum(a.total_trades for a in production_manager.agents.values())
    total_pnl = sum(a.total_pnl for a in production_manager.agents.values())
    print(f"[AGENT-TRADING] Trades: {total_trades}, PnL: ${total_pnl:.2f}")
