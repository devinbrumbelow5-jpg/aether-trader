import os
import pickle
import numpy as np
import pandas as pd
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from datetime import datetime, timedelta
import ccxt

class AetherMLPredictor:
    def __init__(self):
        self.model_path = "models/lstm_price_model.pkl"
        self.scaler_path = "models/scaler.pkl"
        self.exchange = ccxt.coinbase()
        self.model = None
        self.scaler = None
        self.load_or_train()

    def load_or_train(self):
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            with open(self.model_path, 'rb') as f: self.model = pickle.load(f)
            with open(self.scaler_path, 'rb') as f: self.scaler = pickle.load(f)
            print("[ML] Model loaded")
        else:
            self.train_model()

    def compute_indicators(self, df):
        df['MA10'] = df['close'].rolling(10).mean()
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = -delta.where(delta < 0, 0).rolling(14).mean()
        rs = gain / loss
        df['RSI'] = 100 - 100 / (1 + rs)
        df['ATR'] = (df['high'] - df['low']).rolling(14).mean()
        return df.dropna()

    def train_model(self):
        since = int((datetime.now() - timedelta(days=30)).timestamp() * 1000)
        ohlcv = self.exchange.fetch_ohlcv('BTC/USD', '1h', since=since, limit=720)
        df = pd.DataFrame(ohlcv, columns=['ts','open','high','low','close','vol'])
        df = self.compute_indicators(df)
        X = df[['close','MA10','RSI','ATR']].values[:-1]
        y = df['close'].values[1:]
        self.scaler = StandardScaler().fit(X)
        X_scaled = self.scaler.transform(X)
        self.model = MLPRegressor(hidden_layer_sizes=(100,50), max_iter=500, random_state=42)
        self.model.fit(X_scaled, y)
        os.makedirs("models", exist_ok=True)
        with open(self.model_path, 'wb') as f: pickle.dump(self.model, f)
        with open(self.scaler_path, 'wb') as f: pickle.dump(self.scaler, f)
        print("[ML] Model trained & saved")

    def retrain(self):
        self.train_model()
        print("[ML] Retrained on latest data")

    def predict_price(self, symbol='BTC'):
        ohlcv = self.exchange.fetch_ohlcv(f"{symbol}/USD", '1h', limit=20)
        df = pd.DataFrame(ohlcv, columns=['ts','open','high','low','close','vol'])
        df = self.compute_indicators(df)
        if len(df) < 1 or not self.model:
            return "neutral", 0.5
        features = df[['close','MA10','RSI','ATR']].values[-1:].reshape(1,-1)
        scaled = self.scaler.transform(features)
        pred = self.model.predict(scaled)[0]
        current = df['close'].iloc[-1]
        direction = "up" if pred > current * 1.001 else "down" if pred < current * 0.999 else "neutral"
        confidence = min(abs((pred - current) / current), 1.0)
        return direction, round(confidence, 3)
