#!/bin/bash
echo "TRADE REPORT - $(date '+%H:%M:%S')"
echo "=================================="
echo ""

# Check for trades in database
if [ -f data/trading.db ]; then
    sqlite3 data/trading.db "SELECT COUNT(*) FROM trades;" 2>/dev/null || echo "0"
    echo ""
    sqlite3 data/trading.db "SELECT * FROM trades ORDER BY timestamp DESC LIMIT 5;" 2>/dev/null || echo "No trades yet"
else
    echo "Database not created yet"
fi

echo ""
echo "--- AGENT STATUS ---"
tail -50 logs/MULTI_AGENT.log 2>/dev/null | grep -E "Status:|Price:|TRADE" | tail -10

echo ""
echo "--- RECENT LOG ---"
tail -20 logs/MULTI_AGENT.log 2>/dev/null
