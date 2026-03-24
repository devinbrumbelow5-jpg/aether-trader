import praw, json, os
from datetime import datetime

class AetherSocialAPI:
    def __init__(self):
        cred_dir = "/root/.openclaw/credentials/"
        with open(cred_dir + "reddit_credentials.json") as f: self.reddit_creds = json.load(f)
        try:
            self.reddit = praw.Reddit(
                client_id=self.reddit_creds.get('client_id', 'placeholder'),
                client_secret=self.reddit_creds.get('client_secret', 'placeholder'),
                user_agent="AetherTrader"
            )
        except:
            self.reddit = None

    def get_social_sentiment(self, limit=20):
        if not self.reddit:
            return []
        try:
            posts = [p.title + " " + (p.selftext or "") for p in self.reddit.subreddit('CryptoCurrency').hot(limit=limit)]
            return posts
        except Exception as e:
            print(f"[SOCIAL] Reddit error: {e}")
            return []

    def get_sentiment_score(self, posts):
        """Analyze posts for bull/bear sentiment."""
        if not posts:
            return 0, 0, 0
        bullish_words = ['bull', 'moon', 'pump', 'buy', 'long', 'ath', 'surge', 'breakout', 'green']
        bearish_words = ['bear', 'dump', 'crash', 'sell', 'short', 'panic', 'red', 'tank', 'liquidation']
        
        bull_count = sum(1 for p in posts if any(w in p.lower() for w in bullish_words))
        bear_count = sum(1 for p in posts if any(w in p.lower() for w in bearish_words))
        
        total = len(posts)
        if total == 0:
            return 0, 0, 0
        
        bull_pct = (bull_count / total) * 100
        bear_pct = (bear_count / total) * 100
        score = bull_pct - bear_pct
        
        return bull_pct, bear_pct, score

    def post_update(self, message, platform="reddit"):
        print(f"[SOCIAL] Update ready: {message[:100]}... (manual approval recommended)")
