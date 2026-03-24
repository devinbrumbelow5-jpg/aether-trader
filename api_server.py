#!/usr/bin/env python3
"""
Simple API server to feed live data to the dashboard.
"""

from flask import Flask, jsonify, send_from_directory
import threading
import time
from datetime import datetime
import sys
import os

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.ultra_rest_feed import production_feed
from agents.production_agents import production_manager

app = Flask(__name__)

# Add CORS headers manually
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Store latest data
latest_data = {
    'prices': {},
    'agents': [],
    'timestamp': None
}

def update_data_loop():
    """Background thread to update data."""
    while True:
        try:
            # Get latest prices
            prices = production_feed.get_all_prices()
            latest_data['prices'] = {
                symbol: {
                    'price': tick.price,
                    'bid': tick.bid,
                    'ask': tick.ask,
                    'change': tick.change_24h,
                    'volume': tick.volume_24h
                }
                for symbol, tick in prices.items()
            }
            
            # Get agent status
            latest_data['agents'] = production_manager.get_status()
            latest_data['timestamp'] = datetime.now().isoformat()
            
        except Exception as e:
            print(f"Error updating data: {e}")
        
        time.sleep(1)  # Update every second

@app.route('/')
def index():
    """Serve the dashboard."""
    return send_from_directory('visualization', 'enhanced_dashboard.html')

@app.route('/api/prices')
def get_prices():
    """Get current prices."""
    return jsonify(latest_data['prices'])

@app.route('/api/agents')
def get_agents():
    """Get agent status."""
    return jsonify(latest_data['agents'])

@app.route('/api/status')
def get_status():
    """Get system status."""
    return jsonify({
        'timestamp': latest_data['timestamp'],
        'connected': production_feed.running,
        'symbols': list(latest_data['prices'].keys()),
        'agent_count': len(latest_data['agents'])
    })

if __name__ == '__main__':
    print("🚀 Starting API server...")
    
    # Start data collection
    production_feed.subscribe(['BTC', 'ETH', 'SOL', 'XRP'])
    production_feed.start()
    
    # Start background updater
    updater = threading.Thread(target=update_data_loop)
    updater.daemon = True
    updater.start()
    
    print("📊 Data feed started")
    print("🌐 Dashboard available at: http://localhost:5000")
    print("📡 API endpoints:")
    print("  - /api/prices")
    print("  - /api/agents")
    print("  - /api/status")
    
    # Run Flask server
    app.run(host='0.0.0.0', port=5000, debug=False)
