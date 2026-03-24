"""
Data fetching module for cryptocurrency and stock price data.
Uses yfinance as primary source with fallback options.
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from pathlib import Path
import logging
import time
import requests

logger = logging.getLogger(__name__)

# Crypto mapping for yfinance (Yahoo Finance symbols)
CRYPTO_SYMBOLS = {
    'BTC': 'BTC-USD',
    'ETH': 'ETH-USD',
    'BNB': 'BNB-USD',
    'SOL': 'SOL-USD',
    'ADA': 'ADA-USD',
    'XRP': 'XRP-USD',
    'DOT': 'DOT-USD',
    'DOGE': 'DOGE-USD',
    'AVAX': 'AVAX-USD',
    'MATIC': 'MATIC-USD',
    'LINK': 'LINK-USD',
    'UNI': 'UNI-USD',
    'LTC': 'LTC-USD',
    'ATOM': 'ATOM-USD',
    'ETC': 'ETC-USD',
}

TIMEFRAME_MAP = {
    '1m': ('1d', '1m'),      # 1 day range for 1m data
    '5m': ('5d', '5m'),      # 5 days for 5m data
    '15m': ('15d', '15m'),   # 15 days for 15m data
    '1h': ('30d', '1h'),     # 30 days for 1h data
    '4h': ('60d', '1h'),     # 60 days for 4h (resampled from 1h)
    '1d': ('1y', '1d'),      # 1 year for daily
    '1wk': ('5y', '1wk'),    # 5 years for weekly
}


class DataFetcher:
    """Fetch and cache price data from multiple sources."""
    
    def __init__(self, cache_dir: str = "data/cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.rate_limit_delay = 0.5  # seconds between requests
        self.last_request_time = 0
        logger.info("DataFetcher initialized")
    
    def _rate_limit(self):
        """Apply rate limiting."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = time.time()
    
    def _get_cache_path(self, symbol: str, timeframe: str) -> Path:
        """Get cache file path."""
        return self.cache_dir / f"{symbol}_{timeframe}.parquet"
    
    def _load_from_cache(self, symbol: str, timeframe: str,
                         start: Optional[datetime] = None,
                         end: Optional[datetime] = None) -> Optional[pd.DataFrame]:
        """Try to load data from cache."""
        cache_path = self._get_cache_path(symbol, timeframe)
        if not cache_path.exists():
            return None
        
        try:
            df = pd.read_parquet(cache_path)
            df.index = pd.to_datetime(df.index)
            
            # Filter by date if requested
            if start:
                if df.index.tz is not None:
                    start = pd.Timestamp(start).tz_localize('UTC') if start.tzinfo is None else pd.Timestamp(start)
                else:
                    start = pd.Timestamp(start).tz_localize(None) if hasattr(start, 'tzinfo') else pd.Timestamp(start)
                df = df[df.index >= start]
            if end:
                if df.index.tz is not None:
                    end = pd.Timestamp(end).tz_localize('UTC') if end.tzinfo is None else pd.Timestamp(end)
                else:
                    end = pd.Timestamp(end).tz_localize(None) if hasattr(end, 'tzinfo') else pd.Timestamp(end)
                df = df[df.index <= end]
            
            logger.debug(f"Loaded {len(df)} records from cache for {symbol}")
            return df
        except Exception as e:
            logger.warning(f"Cache load failed: {e}")
            return None
    
    def _save_to_cache(self, symbol: str, timeframe: str, df: pd.DataFrame):
        """Save data to cache."""
        try:
            cache_path = self._get_cache_path(symbol, timeframe)
            df.to_parquet(cache_path)
            logger.debug(f"Saved {len(df)} records to cache for {symbol}")
        except Exception as e:
            logger.warning(f"Cache save failed: {e}")
    
    def _standardize_symbol(self, symbol: str) -> str:
        """Convert symbol to Yahoo Finance format."""
        symbol = symbol.upper().replace('-USD', '').replace('/USD', '')
        if symbol in CRYPTO_SYMBOLS:
            return CRYPTO_SYMBOLS[symbol]
        return symbol
    
    def fetch_data(self, symbol: str, timeframe: str = '1d',
                   start: Optional[datetime] = None,
                   end: Optional[datetime] = None,
                   use_cache: bool = True) -> pd.DataFrame:
        """
        Fetch historical price data.
        
        Args:
            symbol: Trading pair (e.g., 'BTC', 'ETH', 'BTC-USD')
            timeframe: One of '1m', '5m', '15m', '1h', '4h', '1d', '1wk'
            start: Start date (defaults to 1 year ago)
            end: End date (defaults to now)
            use_cache: Whether to use cached data
            
        Returns:
            DataFrame with OHLCV data
        """
        symbol = self._standardize_symbol(symbol)
        
        if end is None:
            end = datetime.now()
        if start is None:
            if timeframe == '1m':
                start = end - timedelta(days=1)
            elif timeframe == '5m':
                start = end - timedelta(days=5)
            elif timeframe == '15m':
                start = end - timedelta(days=15)
            elif timeframe == '1h':
                start = end - timedelta(days=30)
            elif timeframe == '4h':
                start = end - timedelta(days=60)
            else:
                start = end - timedelta(days=365)
        
        # Try cache first
        if use_cache:
            cached = self._load_from_cache(symbol, timeframe, start, end)
            if cached is not None and len(cached) > 0:
                return cached
        
        # Fetch from Yahoo Finance
        self._rate_limit()
        
        try:
            if timeframe not in TIMEFRAME_MAP:
                raise ValueError(f"Invalid timeframe: {timeframe}")
            
            period, interval = TIMEFRAME_MAP[timeframe]
            
            # For 4h, we fetch 1h and resample
            if timeframe == '4h':
                ticker = yf.Ticker(symbol)
                df = ticker.history(period='60d', interval='1h')
            else:
                ticker = yf.Ticker(symbol)
                df = ticker.history(period=period, interval=interval)
            
            if df.empty:
                logger.warning(f"No data returned for {symbol}")
                return pd.DataFrame()
            
            # Standardize column names
            df.columns = [c.lower().replace(' ', '_') for c in df.columns]
            df = df.rename(columns={
                'open': 'open',
                'high': 'high',
                'low': 'low',
                'close': 'close',
                'volume': 'volume'
            })
            
            # Resample 4h from 1h
            if timeframe == '4h':
                df = df.resample('4H').agg({
                    'open': 'first',
                    'high': 'max',
                    'low': 'min',
                    'close': 'last',
                    'volume': 'sum'
                }).dropna()
            
            # Add timestamp column
            df['timestamp'] = df.index
            
            # Filter to requested range (ensure same timezone)
            # Normalize dataframe index to UTC for consistent comparison
            if df.index.tz is not None:
                df.index = df.index.tz_convert('UTC')
            
            # Convert start/end to UTC timestamps
            start_ts = pd.Timestamp(start).tz_localize('UTC') if start.tzinfo is None else pd.Timestamp(start).tz_convert('UTC')
            end_ts = pd.Timestamp(end).tz_localize('UTC') if end.tzinfo is None else pd.Timestamp(end).tz_convert('UTC')
            
            df = df[(df.index >= start_ts) & (df.index <= end_ts)]
            
            # Cache the data
            self._save_to_cache(symbol, timeframe, df)
            
            logger.info(f"Fetched {len(df)} records for {symbol} ({timeframe})")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()
    
    def fetch_multiple(self, symbols: List[str], timeframe: str = '1d',
                       start: Optional[datetime] = None,
                       end: Optional[datetime] = None) -> Dict[str, pd.DataFrame]:
        """Fetch data for multiple symbols."""
        results = {}
        for symbol in symbols:
            df = self.fetch_data(symbol, timeframe, start, end)
            if not df.empty:
                results[symbol] = df
            time.sleep(self.rate_limit_delay)  # Rate limiting between symbols
        return results
    
    def get_latest_price(self, symbol: str) -> Optional[float]:
        """Get the latest price for a symbol."""
        try:
            symbol = self._standardize_symbol(symbol)
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return info.get('regularMarketPrice') or info.get('previousClose')
        except Exception as e:
            logger.error(f"Error getting latest price for {symbol}: {e}")
            return None
    
    def get_quote(self, symbol: str) -> Dict[str, Any]:
        """Get full quote information."""
        try:
            symbol = self._standardize_symbol(symbol)
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            return {
                'symbol': symbol,
                'price': info.get('regularMarketPrice'),
                'change': info.get('regularMarketChange'),
                'change_percent': info.get('regularMarketChangePercent'),
                'volume': info.get('regularMarketVolume'),
                'market_cap': info.get('marketCap'),
                'high_24h': info.get('regularMarketDayHigh'),
                'low_24h': info.get('regularMarketDayLow'),
                'timestamp': datetime.now()
            }
        except Exception as e:
            logger.error(f"Error getting quote for {symbol}: {e}")
            return {}


# Global data fetcher instance
data_fetcher = DataFetcher()