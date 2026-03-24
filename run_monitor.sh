#!/bin/bash
# Run this script every 10 minutes via cron or while loop

cd /root/.openclaw/workspace/pro-trader
python3 monitor_aether.py
