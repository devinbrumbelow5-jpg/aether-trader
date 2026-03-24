#!/bin/bash
# Start dashboard server
cd /root/.openclaw/workspace/pro-trader
python3 -m http.server 7777 &
echo "Dashboard starting on port 7777..."
echo "Open: http://localhost:7777/simple_dashboard.html"
