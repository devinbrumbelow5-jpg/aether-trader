#!/usr/bin/env python3
"""
Live API server for operational dashboard.
Serves real Coinbase data to the frontend.
"""

from flask import Flask, jsonify, send_from_directory
import threading
import time
import json
from datetime import datetime

app = Flask(__name__)

# Import our trading system
import sys
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader')

from core.production_feed import production_feed
from agents.production_agents import production_manager

# Live data store
live_data = {
    'prices': {},
    'agents': [],
    'connected': False,
    'last_update': None
}

def update_loop():
    """Background thread to update live data."""
    print("Starting data collection...")
    
    # Start the feed
    production_feed.subscribe(['BTC', 'ETH', 'SOL'])
    production_feed.start()
    
    while True:
        try:
            # Get prices
            prices = production_feed.get_all_prices()
            live_data['prices'] = {
                symbol: {
                    'price': tick.price,
                    'bid': tick.bid,
                    'ask': tick.ask,
                    'change': tick.change_24h,
                    'volume': tick.volume_24h,
                    'timestamp': tick.timestamp.isoformat()
                }
                for symbol, tick in prices.items()
            }
            
            # Get agents
            live_data['agents'] = production_manager.get_status()
            live_data['connected'] = production_feed.running
            live_data['last_update'] = datetime.now().isoformat()
            
        except Exception as e:
            print(f"Error: {e}")
        
        time.sleep(2)  # Update every 2 seconds

@app.route('/')
def index():
    """Serve the operational dashboard."""
    return send_from_directory('.', 'operational_dashboard.html')

@app.route('/api/data')
def get_data():
    """Get all live data."""
    return jsonify(live_data)

@app.route('/api/prices')
def get_prices():
    """Get just prices."""
    return jsonify(live_data['prices'])

@app.route('/api/agents')
def get_agents():
    """Get agent status."""
    return jsonify(live_data['agents'])

if __name__ == '__main__':
    print("🚀 Starting LIVE Trading Dashboard")
    print("Connecting to Coinbase...")
    
    # Start data collection
    collector = threading.Thread(target=update_loop)
    collector.daemon = True
    collector.start()
    
    print("✅ Data feed started")
    print("🌐 Dashboard: http://localhost:5000")
    print("")
    
    # Run server
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
