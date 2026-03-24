#!/usr/bin/env python3
"""
Pro Trading Platform - Flask Backend
Live Coinbase API Integration with Fallbacks
"""

from flask import Flask, render_template, jsonify, send_from_directory
import requests
import json
import random
from datetime import datetime, timedelta, timezone
import threading
import time
import os

app = Flask(__name__, template_folder='templates', static_folder='static')

# Cache for live prices and candle data
price_cache = {}
candle_cache = {}
cache_lock = threading.Lock()
last_prices = {}  # For calculating changes

# Coinbase API endpoints
COINBASE_API_URL = "https://api.exchange.coinbase.com"

# Supported symbols with fallback data
SYMBOLS = ['BTC', 'ETH', 'SOL', 'XRP', 'ADA']
TIMEFRAMES = {
    '1m': 60,
    '5m': 300,
    '15m': 900,
    '1H': 3600,
    '4H': 14400,
    '1D': 86400
}

# Initial fallback prices (will be updated with real data)
FALLBACK_PRICES = {
    'BTC': 68500.00,
    'ETH': 3550.00,
    'SOL': 145.00,
    'XRP': 0.62,
    'ADA': 0.45
}

def generate_mock_candles(symbol, timeframe='1H', count=100):
    """Generate realistic mock candle data"""
    base_price = FALLBACK_PRICES.get(symbol, 100)
    candles = []
    
    granularity = TIMEFRAMES.get(timeframe, 3600)
    now = datetime.now(timezone.utc)
    
    for i in range(count, 0, -1):
        timestamp = int((now - timedelta(seconds=granularity * i)).timestamp())
        
        # Random walk
        change = (random.random() - 0.5) * base_price * 0.02
        open_price = base_price + change
        high = open_price + random.random() * base_price * 0.015
        low = open_price - random.random() * base_price * 0.015
        close = open_price + (random.random() - 0.5) * base_price * 0.01
        volume = random.random() * 1000 + 100
        
        candles.append({
            'time': timestamp,
            'open': round(open_price, 2),
            'high': round(high, 2),
            'low': round(low, 2),
            'close': round(close, 2),
            'volume': round(volume, 4)
        })
        
        base_price = close
    
    return candles

def generate_mock_order_book(symbol):
    """Generate realistic mock order book"""
    base_price = price_cache.get(symbol, {}).get('price', FALLBACK_PRICES.get(symbol, 100))
    
    asks = []
    bids = []
    
    for i in range(1, 15):
        ask_price = base_price + (i * base_price * 0.001)
        bid_price = base_price - (i * base_price * 0.001)
        
        ask_size = round(random.random() * 2 + 0.1, 4)
        bid_size = round(random.random() * 2 + 0.1, 4)
        
        asks.append([str(round(ask_price, 2)), str(ask_size)])
        bids.append([str(round(bid_price, 2)), str(bid_size)])
    
    return {'asks': asks, 'bids': bids, 'sequence': int(time.time())}

def fetch_live_price(symbol):
    """Fetch live price from Coinbase API with fallback"""
    try:
        response = requests.get(
            f"{COINBASE_API_URL}/products/{symbol}-USD/ticker",
            timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            price = float(data.get('price', 0))
            
            # Store for change calculation
            if symbol in price_cache:
                last_prices[symbol] = price_cache[symbol].get('price', price)
            
            return {
                'symbol': symbol,
                'price': price,
                'bid': float(data.get('bid', price * 0.9999)),
                'ask': float(data.get('ask', price * 1.0001)),
                'volume': float(data.get('volume', random.random() * 10000)),
                'change_24h': float(data.get('change_24h', 0)),
                'timestamp': datetime.now().isoformat()
            }
    except Exception as e:
        print(f"⚠️  Using fallback for {symbol}: {e}")
    
    # Fallback with slight random variation
    base = FALLBACK_PRICES.get(symbol, 100)
    fallback_price = base + (random.random() - 0.5) * base * 0.01
    
    if symbol in price_cache:
        last_prices[symbol] = price_cache[symbol].get('price', fallback_price)
    
    return {
        'symbol': symbol,
        'price': fallback_price,
        'bid': fallback_price * 0.9999,
        'ask': fallback_price * 1.0001,
        'volume': random.random() * 10000,
        'change_24h': (random.random() - 0.5) * 5,
        'timestamp': datetime.now().isoformat(),
        'is_fallback': True
    }

def fetch_candles(symbol, timeframe='1H', limit=100):
    """Fetch candle data from Coinbase API with fallback"""
    try:
        granularity = TIMEFRAMES.get(timeframe, 3600)
        end = datetime.now(timezone.utc)
        start = end - timedelta(seconds=granularity * limit)
        
        response = requests.get(
            f"{COINBASE_API_URL}/products/{symbol}-USD/candles",
            params={
                'granularity': granularity,
                'start': start.isoformat(),
                'end': end.isoformat()
            },
            timeout=10
        )
        
        if response.status_code == 200:
            candles = response.json()
            if candles and len(candles) > 0:
                formatted = []
                for c in reversed(candles):
                    formatted.append({
                        'time': c[0],
                        'low': c[1],
                        'high': c[2],
                        'open': c[3],
                        'close': c[4],
                        'volume': c[5]
                    })
                return formatted
    except Exception as e:
        print(f"⚠️  Using fallback candles for {symbol}: {e}")
    
    return generate_mock_candles(symbol, timeframe, limit)

def fetch_order_book(symbol):
    """Fetch order book from Coinbase API with fallback"""
    try:
        response = requests.get(
            f"{COINBASE_API_URL}/products/{symbol}-USD/book",
            params={'level': 2},
            timeout=5
        )
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"⚠️  Using fallback order book for {symbol}: {e}")
    
    return generate_mock_order_book(symbol)

def update_prices_loop():
    """Background thread to update prices every 2 seconds"""
    while True:
        for symbol in SYMBOLS:
            price_data = fetch_live_price(symbol)
            if price_data:
                with cache_lock:
                    price_cache[symbol] = price_data
        time.sleep(0.5)  # 500ms fast updates

def update_candles_loop():
    """Background thread to update candles every 30 seconds"""
    while True:
        for symbol in SYMBOLS:
            for tf in TIMEFRAMES.keys():
                key = f"{symbol}_{tf}"
                candles = fetch_candles(symbol, tf)
                if candles:
                    with cache_lock:
                        candle_cache[key] = candles
        time.sleep(30)

# Start background threads
price_thread = threading.Thread(target=update_prices_loop, daemon=True)
price_thread.start()

candle_thread = threading.Thread(target=update_candles_loop, daemon=True)
candle_thread.start()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/prices')
def get_prices():
    """Get all live prices"""
    with cache_lock:
        # Add last price for change calculation
        result = {}
        for sym, data in price_cache.items():
            result[sym] = {**data}
            if sym in last_prices:
                result[sym]['last_price'] = last_prices[sym]
        return jsonify(result)

@app.route('/api/price/<symbol>')
def get_price(symbol):
    """Get specific symbol price"""
    with cache_lock:
        if symbol.upper() in price_cache:
            return jsonify(price_cache[symbol.upper()])
    return jsonify({'error': 'Price not available'}), 404

@app.route('/api/candles/<symbol>/<timeframe>')
def get_candles(symbol, timeframe):
    """Get candles for symbol and timeframe"""
    key = f"{symbol.upper()}_{timeframe}"
    with cache_lock:
        if key in candle_cache:
            return jsonify(candle_cache[key])
    
    # Fetch fresh if not in cache
    candles = fetch_candles(symbol.upper(), timeframe)
    if candles:
        with cache_lock:
            candle_cache[key] = candles
        return jsonify(candles)
    return jsonify({'error': 'Candles not available'}), 404

@app.route('/api/orderbook/<symbol>')
def get_order_book(symbol):
    """Get order book for symbol"""
    book = fetch_order_book(symbol.upper())
    if book:
        return jsonify(book)
    return jsonify({'error': 'Order book not available'}), 404

@app.route('/api/symbols')
def get_symbols():
    """Get available symbols"""
    return jsonify(SYMBOLS)

@app.route('/api/timeframes')
def get_timeframes():
    """Get available timeframes"""
    return jsonify(list(TIMEFRAMES.keys()))

@app.route('/static/<path:path>')
def send_static(path):
    return send_from_directory('static', path)

if __name__ == '__main__':
    # Initial fetch
    print("🚀 Initializing Pro Trading Platform...")
    print("📊 Fetching initial data from Coinbase...")
    
    for symbol in SYMBOLS:
        price_data = fetch_live_price(symbol)
        if price_data:
            price_cache[symbol] = price_data
            if price_data.get('is_fallback'):
                print(f"⚠️  {symbol}: ${price_data['price']:,.2f} (fallback)")
            else:
                print(f"✅ {symbol}: ${price_data['price']:,.2f}")
        
        candles = fetch_candles(symbol, '1H')
        if candles:
            candle_cache[f"{symbol}_1H"] = candles
    
    print("\n🌐 Starting Flask server on http://localhost:5000")
    print("📈 Dashboard ready at http://localhost:5000")
    print("⚡ Live prices updating every 2 seconds")
    print("="*60)
    
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
