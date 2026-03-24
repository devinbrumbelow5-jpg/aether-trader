import ccxt
import requests
import json
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd
import os

class AetherAPIIntel:
    def __init__(self):
        self.exchange = ccxt.coinbase() # Public endpoints only — no API key needed
        self.data_dir = "browser_data"
        os.makedirs(self.data_dir, exist_ok=True)

    def get_fear_greed(self):
        try:
            r = requests.get("https://api.alternative.me/fng/", timeout=10)
            data = r.json()['data'][0]
            return {"value": int(data['value']), "classification": data['value_classification'], "timestamp": datetime.now().isoformat()}
        except:
            return {"value": 50, "classification": "Neutral", "timestamp": datetime.now().isoformat()}

    def get_trending(self):
        try:
            r = requests.get("https://api.coingecko.com/api/v3/search/trending", timeout=10)
            return r.json()['coins'][:10]
        except:
            return []

    def get_ohlcv(self, symbol="BTC", limit=24):
        try:
            ohlcv = self.exchange.fetch_ohlcv(f"{symbol}/USD", "1h", limit=limit)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            return df
        except:
            return pd.DataFrame()

    def generate_chart(self, symbol="BTC"):
        df = self.get_ohlcv(symbol)
        if df.empty:
            return
        plt.figure(figsize=(10, 5))
        plt.plot(df['timestamp'], df['close'], label=f'{symbol} Price')
        plt.title(f"Aether {symbol} 24h Chart")
        plt.legend()
        plt.grid(True)
        filename = f"{self.data_dir}/chart_{symbol}_{datetime.now().strftime('%H%M')}.png"
        plt.savefig(filename)
        plt.close()

    def save_to_browser_data(self):
        ts = datetime.now().strftime('%Y%m%d_%H%M')
        intel = {
            "fear_greed": self.get_fear_greed(),
            "trending": self.get_trending(),
            "prices": {s: self.exchange.fetch_ticker(f"{s}/USD")['last'] for s in ['BTC','ETH','SOL','XRP']}
        }
        with open(f"{self.data_dir}/fear_greed_{ts}.json", "w") as f: json.dump(intel["fear_greed"], f)
        with open(f"{self.data_dir}/trending_{ts}.json", "w") as f: json.dump(intel["trending"], f)
        with open(f"{self.data_dir}/latest_market_data_{ts}.json", "w") as f: json.dump(intel, f)
        for sym in ['BTC','ETH','SOL','XRP']:
            self.generate_chart(sym)
        print(f"[AETHER API] Data saved at {ts}")
