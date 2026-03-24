#!/usr/bin/env python3
"""
SOCIAL AUTOMATION MANAGER
Manages Reddit and Twitter for Aether-Trader
"""

import asyncio
import json
from datetime import datetime
import os
import sys

# Add paths
sys.path.insert(0, '/root/.openclaw/workspace/pro-trader/social_automation')

from reddit_automation import RedditAutomation
from twitter_automation import TwitterAutomation

class SocialManager:
    """Manages all social media automation for Aether."""
    
    def __init__(self):
        self.data_dir = '/root/.openclaw/workspace/pro-trader/social_data'
        os.makedirs(self.data_dir, exist_ok=True)
        
        self.reddit = RedditAutomation()
        self.twitter = TwitterAutomation()
        
        self.activity_log = f"{self.data_dir}/social_activity.log"
    
    def log_activity(self, platform, action, details):
        """Log all social media activity."""
        entry = f"[{datetime.now().isoformat()}] [{platform}] {action}: {details}\n"
        with open(self.activity_log, 'a') as f:
            f.write(entry)
        print(entry.strip())
    
    async def run_reddit_cycle(self):
        """Run one Reddit automation cycle."""
        try:
            print("\n" + "="*60)
            print("REDDIT AUTOMATION CYCLE")
            print("="*60)
            
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
                context = await browser.new_context()
                page = await context.new_page()
                
                # Login and scrape
                await self.reddit.login(page)
                
                for subreddit in ['CryptoCurrency', 'Bitcoin', 'ethtrader']:
                    posts = await self.reddit.scrape_crypto_sentiment(page, subreddit)
                    self.log_activity('Reddit', 'Scrape', f"r/{subreddit}: {len(posts)} posts")
                
                await browser.close()
                
        except Exception as e:
            self.log_activity('Reddit', 'Error', str(e))
    
    async def run_twitter_cycle(self):
        """Run one Twitter automation cycle."""
        try:
            print("\n" + "="*60)
            print("TWITTER AUTOMATION CYCLE")
            print("="*60)
            
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
                context = await browser.new_context()
                page = await context.new_page()
                
                # Login and scrape
                await self.twitter.login(page)
                tweets = await self.twitter.scrape_crypto_sentiment(page)
                self.log_activity('Twitter', 'Scrape', f"{len(tweets)} tweets")
                
                await browser.close()
                
        except Exception as e:
            self.log_activity('Twitter', 'Error', str(e))
    
    async def post_aether_update(self, performance_data):
        """Post Aether performance update to both platforms."""
        try:
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
                context = await browser.new_context()
                page = await context.new_page()
                
                # Post to Twitter
                await self.twitter.login(page)
                await self.twitter.post_aether_update(page, performance_data)
                self.log_activity('Twitter', 'Post', 'Aether update drafted')
                
                # Post to Reddit
                await self.reddit.login(page)
                await self.reddit.post_aether_update(page, performance_data)
                self.log_activity('Reddit', 'Post', 'Aether update drafted')
                
                await browser.close()
                
        except Exception as e:
            self.log_activity('Social', 'Error', str(e))
    
    def analyze_sentiment(self):
        """Analyze collected sentiment data."""
        try:
            # Load latest data
            latest_reddit = None
            latest_twitter = None
            
            for fname in sorted(os.listdir(self.data_dir), reverse=True):
                if fname.startswith('reddit_') and fname.endswith('.json'):
                    with open(f"{self.data_dir}/{fname}", 'r') as f:
                        latest_reddit = json.load(f)
                    break
            
            for fname in sorted(os.listdir(self.data_dir), reverse=True):
                if fname.startswith('twitter_') and fname.endswith('.json'):
                    with open(f"{self.data_dir}/{fname}", 'r') as f:
                        latest_twitter = json.load(f)
                    break
            
            # Simple sentiment analysis
            sentiment = {
                'timestamp': datetime.now().isoformat(),
                'reddit_posts': len(latest_reddit['posts']) if latest_reddit else 0,
                'tweets': len(latest_twitter['tweets']) if latest_twitter else 0,
                'analysis': 'Data collected for manual review'
            }
            
            with open(f"{self.data_dir}/sentiment_analysis.json", 'w') as f:
                json.dump(sentiment, f, indent=2)
            
            self.log_activity('Analysis', 'Sentiment', f"Reddit: {sentiment['reddit_posts']}, Twitter: {sentiment['tweets']}")
            
        except Exception as e:
            self.log_activity('Analysis', 'Error', str(e))
    
    async def run_continuous(self, interval_minutes=30):
        """Run continuous social automation."""
        print("\n" + "="*60)
        print("AETHER SOCIAL AUTOMATION MANAGER")
        print("="*60)
        print(f"Monitoring Reddit and Twitter every {interval_minutes} minutes\n")
        
        try:
            while True:
                await self.run_reddit_cycle()
                await self.run_twitter_cycle()
                self.analyze_sentiment()
                
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Cycle complete. Sleeping {interval_minutes} minutes...")
                await asyncio.sleep(interval_minutes * 60)
                
        except KeyboardInterrupt:
            print("\nShutting down social automation...")

if __name__ == '__main__':
    manager = SocialManager()
    asyncio.run(manager.run_continuous(interval_minutes=30))
