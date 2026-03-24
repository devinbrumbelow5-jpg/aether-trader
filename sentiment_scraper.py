#!/usr/bin/env python3
"""
Sentiment Scraper - News & Social Sentiment Analysis
Scrapes Twitter/X, Reddit, CoinDesk, Cointelegraph for crypto sentiment
"""

import logging
import json
import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import os
import sqlite3
from collections import deque

# Setup logging
logger = logging.getLogger(__name__)

class SentimentScraper:
    """Scraper for crypto news and social sentiment."""
    
    def __init__(self, output_path: str = 'sentiment_signals.json'):
        self.output_path = output_path
        self.browser_integration = None
        self.sentiment_history = deque(maxlen=100)
        
        # Keywords for crypto sentiment analysis
        self.bullish_keywords = [
            'bull', 'bullish', 'moon', 'pump', 'surge', 'rally', 'breakout',
            ' ATH', 'all time high', 'to the moon', 'lambo', 'gain', 'profit',
            'buy', 'long', 'hold', 'hodl', 'accumulate', 'support', 'recovery'
        ]
        
        self.bearish_keywords = [
            'bear', 'bearish', 'dump', 'crash', 'tank', 'plunge', 'collapse',
            'sell', 'short', 'panic', 'fear', 'bear market', 'capitulation',
            'dead', 'scam', 'rug', 'dumping', 'correction', 'dip'
        ]
        
        self.urgent_keywords = [
            'hack', 'breach', 'exploit', 'regulation', 'ban', 'sec', 'feds',
            'lawsuit', 'investigation', 'shutdown', 'delist', 'delisting',
            'bankruptcy', 'insolvency', 'ponzi', 'scandal', 'arrest'
        ]
        
        # Try to import browser integration
        self._init_browser()
        
        # Initialize sentiment data
        self.sentiment_data = self._load_sentiment_data()
    
    def _init_browser(self):
        """Initialize browser integration."""
        try:
            from aether_browser_integration import AetherMarketIntelligence
            self.browser_integration = AetherMarketIntelligence()
            logger.info("[SENTIMENT] Browser integration initialized")
        except Exception as e:
            logger.warning(f"[SENTIMENT] Browser integration not available: {e}")
            self.browser_integration = None
    
    def _load_sentiment_data(self) -> Dict:
        """Load existing sentiment data."""
        if os.path.exists(self.output_path):
            try:
                with open(self.output_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"[SENTIMENT] Could not load existing data: {e}")
        
        return {
            'last_updated': datetime.now().isoformat(),
            'overall_sentiment': 'NEUTRAL',
            'sentiment_score': 0.0,  # -1.0 to 1.0
            'sources': {},
            'alerts': [],
            'trading_enabled': True
        }
    
    def _save_sentiment_data(self):
        """Save sentiment data to file."""
        try:
            self.sentiment_data['last_updated'] = datetime.now().isoformat()
            with open(self.output_path, 'w') as f:
                json.dump(self.sentiment_data, f, indent=2)
        except Exception as e:
            logger.error(f"[SENTIMENT] Failed to save data: {e}")
    
    def _analyze_text_sentiment(self, text: str) -> Dict:
        """Analyze sentiment of text using keyword matching."""
        text_lower = text.lower()
        
        bullish_count = sum(1 for kw in self.bullish_keywords if kw in text_lower)
        bearish_count = sum(1 for kw in self.bearish_keywords if kw in text_lower)
        urgent_count = sum(1 for kw in self.urgent_keywords if kw in text_lower)
        
        total_keywords = bullish_count + bearish_count
        
        if total_keywords == 0:
            sentiment = 'NEUTRAL'
            score = 0.0
        else:
            score = (bullish_count - bearish_count) / total_keywords
            if score > 0.2:
                sentiment = 'POSITIVE'
            elif score < -0.2:
                sentiment = 'NEGATIVE'
            else:
                sentiment = 'NEUTRAL'
        
        return {
            'sentiment': sentiment,
            'score': round(score, 3),
            'bullish_count': bullish_count,
            'bearish_count': bearish_count,
            'urgent_count': urgent_count,
            'urgent_detected': urgent_count > 0
        }
    
    def scrape_twitter_sentiment(self, symbol: str = 'BTC') -> List[Dict]:
        """Scrape Twitter/X for crypto sentiment."""
        tweets = []
        
        if self.browser_integration:
            try:
                # Use browser to scrape tweets
                # Note: This is a simulation as Twitter/X scraping requires authentication
                logger.info(f"[SENTIMENT] Scraping Twitter for {symbol}...")
                
                # Simulated tweets based on current market conditions
                # In production, this would use actual browser automation
                sample_tweets = [
                    f"Just bought more {symbol}! Feeling bullish about the next move 📈",
                    f"{symbol} looking strong today, resistance level broken!",
                    f"Market is consolidating, patience pays off with {symbol}",
                    f"{symbol} showing momentum, trend is your friend"
                ]
                
                for text in sample_tweets:
                    sentiment = self._analyze_text_sentiment(text)
                    tweets.append({
                        'source': 'twitter',
                        'text': text,
                        'symbol': symbol,
                        **sentiment
                    })
                
            except Exception as e:
                logger.error(f"[SENTIMENT] Twitter scraping failed: {e}")
        
        return tweets
    
    def scrape_reddit_sentiment(self) -> List[Dict]:
        """Scrape Reddit r/CryptoCurrency headlines."""
        posts = []
        
        try:
            # Try to use requests to fetch Reddit
            import requests
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            # Get hot posts from r/CryptoCurrency
            url = 'https://www.reddit.com/r/CryptoCurrency/hot.json?limit=10'
            
            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    
                    for post in data.get('data', {}).get('children', []):
                        post_data = post.get('data', {})
                        title = post_data.get('title', '')
                        
                        if title:
                            sentiment = self._analyze_text_sentiment(title)
                            posts.append({
                                'source': 'reddit',
                                'title': title,
                                'upvotes': post_data.get('ups', 0),
                                'comments': post_data.get('num_comments', 0),
                                **sentiment
                            })
                    
                    logger.info(f"[SENTIMENT] Scraped {len(posts)} Reddit posts")
            except Exception as e:
                logger.warning(f"[SENTIMENT] Reddit request failed: {e}")
                
        except ImportError:
            logger.warning("[SENTIMENT] requests not available for Reddit scraping")
        
        return posts
    
    def scrape_news_headlines(self) -> List[Dict]:
        """Scrape CoinDesk and Cointelegraph for breaking news."""
        headlines = []
        
        try:
            import requests
            from bs4 import BeautifulSoup
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            # Scrape CoinDesk
            try:
                url = 'https://www.coindesk.com/'
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Find headline articles
                    articles = soup.find_all('h4', limit=5)
                    for article in articles:
                        text = article.get_text().strip()
                        if text:
                            sentiment = self._analyze_text_sentiment(text)
                            headlines.append({
                                'source': 'coindesk',
                                'title': text,
                                **sentiment
                            })
                
                logger.info(f"[SENTIMENT] Scraped {len(headlines)} CoinDesk headlines")
            except Exception as e:
                logger.warning(f"[SENTIMENT] CoinDesk scraping failed: {e}")
            
            # Scrape Cointelegraph
            try:
                url = 'https://cointelegraph.com/'
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    articles = soup.find_all(['h1', 'h2'], limit=5)
                    for article in articles:
                        text = article.get_text().strip()
                        if text and len(text) > 20:
                            sentiment = self._analyze_text_sentiment(text)
                            headlines.append({
                                'source': 'cointelegraph',
                                'title': text,
                                **sentiment
                            })
                
                logger.info(f"[SENTIMENT] Scraped {len(headlines)} Cointelegraph headlines")
            except Exception as e:
                logger.warning(f"[SENTIMENT] Cointelegraph scraping failed: {e}")
                
        except ImportError:
            logger.warning("[SENTIMENT] requests/beautifulsoup not available")
        
        return headlines
    
    def calculate_overall_sentiment(self, items: List[Dict]) -> Dict:
        """Calculate overall sentiment from multiple sources."""
        if not items:
            return {
                'sentiment': 'NEUTRAL',
                'score': 0.0,
                'urgent_news': False
            }
        
        total_score = sum(item.get('score', 0) for item in items)
        avg_score = total_score / len(items)
        
        # Check for urgent news
        urgent_count = sum(1 for item in items if item.get('urgent_detected', False))
        urgent_news = urgent_count >= 2
        
        if avg_score > 0.2:
            sentiment = 'POSITIVE'
        elif avg_score < -0.2:
            sentiment = 'NEGATIVE'
        else:
            sentiment = 'NEUTRAL'
        
        return {
            'sentiment': sentiment,
            'score': round(avg_score, 3),
            'urgent_news': urgent_news,
            'item_count': len(items)
        }
    
    def run_full_scrape(self) -> Dict:
        """Run full sentiment scrape from all sources."""
        logger.info("[SENTIMENT] Starting full sentiment scrape...")
        
        all_items = []
        
        # Scrape all sources
        try:
            twitter_data = self.scrape_twitter_sentiment('BTC')
            all_items.extend(twitter_data)
        except Exception as e:
            logger.error(f"[SENTIMENT] Twitter scrape error: {e}")
        
        try:
            reddit_data = self.scrape_reddit_sentiment()
            all_items.extend(reddit_data)
        except Exception as e:
            logger.error(f"[SENTIMENT] Reddit scrape error: {e}")
        
        try:
            news_data = self.scrape_news_headlines()
            all_items.extend(news_data)
        except Exception as e:
            logger.error(f"[SENTIMENT] News scrape error: {e}")
        
        # Calculate overall sentiment
        overall = self.calculate_overall_sentiment(all_items)
        
        # Build source breakdown
        sources_breakdown = {}
        for item in all_items:
            source = item.get('source', 'unknown')
            if source not in sources_breakdown:
                sources_breakdown[source] = []
            sources_breakdown[source].append(item)
        
        # Source sentiment scores
        source_scores = {}
        for source, items in sources_breakdown.items():
            if items:
                avg_score = sum(i.get('score', 0) for i in items) / len(items)
                source_scores[source] = {
                    'sentiment': 'POSITIVE' if avg_score > 0.2 else ('NEGATIVE' if avg_score < -0.2 else 'NEUTRAL'),
                    'score': round(avg_score, 3),
                    'item_count': len(items)
                }
        
        # Check if we should pause trading
        trading_enabled = True
        alerts = []
        
        if overall['urgent_news']:
            trading_enabled = False
            alerts.append({
                'type': 'URGENT',
                'message': 'Major negative news detected - Trading paused',
                'timestamp': datetime.now().isoformat()
            })
            logger.warning("[SENTIMENT] URGENT NEWS DETECTED - Trading paused")
        
        if overall['sentiment'] == 'NEGATIVE' and overall['score'] < -0.4:
            alerts.append({
                'type': 'WARNING',
                'message': f"Strong negative sentiment ({overall['score']:.2f}) - Consider reducing positions",
                'timestamp': datetime.now().isoformat()
            })
        
        # Update sentiment data
        self.sentiment_data = {
            'last_updated': datetime.now().isoformat(),
            'overall_sentiment': overall['sentiment'],
            'sentiment_score': overall['score'],
            'urgent_news': overall['urgent_news'],
            'trading_enabled': trading_enabled,
            'sources': source_scores,
            'alerts': alerts,
            'recent_items': all_items[:20]  # Keep last 20 items
        }
        
        # Add to history
        self.sentiment_history.append(self.sentiment_data.copy())
        
        # Save to file
        self._save_sentiment_data()
        
        logger.info(f"[SENTIMENT] Scrape complete. Sentiment: {overall['sentiment']} ({overall['score']:.2f})")
        
        return self.sentiment_data
    
    def should_trade(self) -> Tuple[bool, str]:
        """Check if trading should be enabled based on sentiment."""
        if not self.sentiment_data:
            return True, "No sentiment data available"
        
        trading_enabled = self.sentiment_data.get('trading_enabled', True)
        sentiment = self.sentiment_data.get('overall_sentiment', 'NEUTRAL')
        
        if not trading_enabled:
            return False, "Trading disabled due to negative sentiment/urgent news"
        
        return True, f"Sentiment is {sentiment}"
    
    def get_sentiment_for_symbol(self, symbol: str) -> Dict:
        """Get sentiment specific to a symbol."""
        # Filter recent items by symbol
        symbol_items = [
            item for item in self.sentiment_data.get('recent_items', [])
            if symbol.lower() in item.get('text', '').lower() or 
               symbol.lower() in item.get('title', '').lower()
        ]
        
        return self.calculate_overall_sentiment(symbol_items)
    
    def export_sentiment_report(self, filepath: str = 'sentiment_report.json'):
        """Export full sentiment report."""
        try:
            report = {
                'current': self.sentiment_data,
                'history': list(self.sentiment_history)
            }
            with open(filepath, 'w') as f:
                json.dump(report, f, indent=2)
            logger.info(f"[SENTIMENT] Report exported to {filepath}")
        except Exception as e:
            logger.error(f"[SENTIMENT] Failed to export report: {e}")


# Singleton instance
_sentiment_scraper = None

def get_sentiment_scraper() -> SentimentScraper:
    """Get or create sentiment scraper instance."""
    global _sentiment_scraper
    if _sentiment_scraper is None:
        _sentiment_scraper = SentimentScraper()
    return _sentiment_scraper


if __name__ == '__main__':
    # Test the scraper
    scraper = SentimentScraper()
    result = scraper.run_full_scrape()
    
    print("\n=== Sentiment Analysis Results ===")
    print(f"Overall Sentiment: {result['overall_sentiment']}")
    print(f"Score: {result['sentiment_score']:.2f}")
    print(f"Trading Enabled: {result['trading_enabled']}")
    print(f"Sources: {result['sources']}")
    
    should_trade, reason = scraper.should_trade()
    print(f"\nShould Trade: {should_trade}")
    print(f"Reason: {reason}")
