#!/bin/bash
# Aether Trading System - Startup Script
# Ensures all components are running

echo "=== AETHER TRADING SYSTEM STARTUP ==="
echo "Timestamp: $(date)"
echo ""

cd /root/.openclaw/workspace/pro-trader

# Kill any existing processes
echo "[1/5] Cleaning up existing processes..."
pkill -f "aether_super_system.py" 2>/dev/null
pkill -f "browser_automation.py" 2>/dev/null
pkill -f "chrome-headless-shell" 2>/dev/null
sleep 2
echo "✓ Cleanup complete"

# Start Dashboard
echo "[2/5] Starting Dashboard Server..."
if pgrep -f "dashboard_server.py" > /dev/null; then
    echo "✓ Dashboard already running"
else
    nohup python3 dashboard_server.py > logs/dashboard.log 2>&1 &
    sleep 2
    if curl -s http://localhost:5000 > /dev/null; then
        echo "✓ Dashboard started on port 5000"
    else
        echo "✗ Dashboard failed to start"
    fi
fi

# Start Trading System
echo "[3/5] Starting Trading System..."
nohup python3 aether_super_system.py > logs/super_system.log 2>&1 &
sleep 5
if pgrep -f "aether_super_system.py" > /dev/null; then
    echo "✓ Trading system started"
else
    echo "✗ Trading system failed to start"
fi

# Start Watchdog
echo "[4/5] Starting Watchdog..."
pkill -f "system_watchdog.py" 2>/dev/null
sleep 1
nohup python3 system_watchdog.py > logs/watchdog.log 2>&1 &
sleep 2
if pgrep -f "system_watchdog.py" > /dev/null; then
    echo "✓ Watchdog started"
else
    echo "✗ Watchdog failed to start"
fi

# Verification
echo ""
echo "[5/5] System Status:"
echo "------------------------"

# Check processes
echo -n "Dashboard Server: "
if curl -s http://localhost:5000 > /dev/null 2>&1; then
    echo "✓ Running (Port 5000)"
else
    echo "✗ Not responding"
fi

echo -n "Trading System:   "
if pgrep -f "aether_super_system.py" > /dev/null; then
    echo "✓ Running"
else
    echo "✗ Not running"
fi

echo -n "Browser:          "
if pgrep -f "browser_automation.py" > /dev/null; then
    echo "✓ Running"
else
    echo "✗ Not running"
fi

echo -n "Watchdog:         "
if pgrep -f "system_watchdog.py" > /dev/null; then
    echo "✓ Running"
else
    echo "✗ Not running"
fi

echo ""
echo "Dashboard URL: http://localhost:5000"
echo ""
echo "To view logs:"
echo "  tail -f logs/dashboard.log    # Dashboard"
echo "  tail -f logs/super_system.log   # Trading System"
echo "  tail -f logs/watchdog.log       # Watchdog Monitor"
echo ""
echo "=== STARTUP COMPLETE ==="
