#!/usr/bin/env python3
"""
AETHER SOCIAL SCRAPER - Run this on YOUR computer
Scrapes Reddit and Twitter using your logged-in browser session
"""

import json
import time
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests

class AetherSocialScraper:
    """Scrapes social media for Aether trading intelligence."""
    
    def __init__(self):
        self.data_dir = os.path.expanduser('~/aether_social_data')
        os.makedirs(self.data_dir, exist_ok=True)
        
        # Aether server endpoint (update with your server IP)
        self.aether_server = "http://YOUR_SERVER_IP:5000/api/social_data"
        
        self.driver = None
    
    def init_driver(self):
        """Initialize Chrome with your profile."""
        print("[INIT] Starting Chrome with your profile...")
        
        chrome_options = Options()
        
        # Use your existing Chrome profile (you're already logged in)
        # Windows: C:/Users/YOURNAME/AppData/Local/Google/Chrome/User Data
        # Mac: ~/Library/Application Support/Google/Chrome
        # Linux: ~/.config/google-chrome
        
        # Detect OS and set profile path
        import platform
        system = platform.system()
        
        if system == "Windows":
            user_data_dir = os.path.expanduser('~/AppData/Local/Google/Chrome/User Data')
        elif system == "Darwin":  # Mac
            user_data_dir = os.path.expanduser('~/Library/Application Support/Google/Chrome')
        else:  # Linux
            user_data_dir = os.path.expanduser('~/.config/google-chrome')
        
        if os.path.exists(user_data_dir):
            chrome_options.add_argument(f"--user-data-dir={user_data_dir}")
            chrome_options.add_argument("--profile-directory=Default")
            print(f"[INIT] Using Chrome profile: {user_data_dir}")
        else:
            print(f"[WARNING] Chrome profile not found at {user_data_dir}")
            print("[WARNING] You'll need to login manually")
        
        # Additional options for stability
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--window-size=1920,1080")
        
        # Exclude automation flags
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=chrome_options)
        
        # Remove webdriver property
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        print("[INIT] Chrome started successfully")
    
    def scrape_reddit(self):
        """Scrape Reddit r/CryptoCurrency."""
        print("\n[REDDIT] Opening r/CryptoCurrency...")
        
        try:
            self.driver.get("https://www.reddit.com/r/CryptoCurrency/hot/")
            time.sleep(5)  # Wait for load
            
            # Scroll to load more
            for _ in range(3):
                self.driver.execute_script("window.scrollTo(0, window.scrollY + 800)")
                time.sleep(2)
            
            # Extract posts
            posts = []
            post_elements = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="post-container"]')
            
            for post in post_elements[:10]:  # Top 10 posts
                try:
                    title = post.find_element(By.TAG_NAME, 'h3').text
                    upvotes = post.find_element(By.CSS_SELECTOR, '[data-testid="upvote-button"]').find_element(By.XPATH, '..').text
                    
                    posts.append({
                        'title': title,
                        'upvotes': upvotes.split('\n')[0] if '\n' in upvotes else upvotes,
                        'timestamp': datetime.now().isoformat()
                    })
                except:
                    continue
            
            data = {
                'platform': 'reddit',
                'subreddit': 'CryptoCurrency',
                'timestamp': datetime.now().isoformat(),
                'posts': posts
            }
            
            # Save locally
            filename = f"{self.data_dir}/reddit_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            
            print(f"[REDDIT] Scraped {len(posts)} posts")
            return data
            
        except Exception as e:
            print(f"[REDDIT ERROR] {e}")
            return None
    
    def scrape_twitter(self):
        """Scrape Twitter crypto feed."""
        print("\n[TWITTER] Opening crypto feed...")
        
        try:
            self.driver.get("https://twitter.com/search?q=%24BTC%20OR%20%24ETH%20OR%20crypto%20trading&f=live")
            time.sleep(5)
            
            # Scroll for more tweets
            for _ in range(3):
                self.driver.execute_script("window.scrollTo(0, window.scrollY + 800)")
                time.sleep(2)
            
            # Extract tweets
            tweets = []
            tweet_elements = self.driver.find_elements(By.CSS_SELECTOR, 'article')
            
            for tweet in tweet_elements[:10]:
                try:
                    text = tweet.find_element(By.CSS_SELECTOR, '[data-testid="tweetText"]').text
                    author = tweet.find_element(By.CSS_SELECTOR, '[data-testid="User-Names"]').text
                    
                    tweets.append({
                        'author': author.split('·')[0].strip() if '·' in author else author,
                        'text': text[:200] + '...' if len(text) > 200 else text,  # Truncate
                        'timestamp': datetime.now().isoformat()
                    })
                except:
                    continue
            
            data = {
                'platform': 'twitter',
                'search': '$BTC OR $ETH OR crypto',
                'timestamp': datetime.now().isoformat(),
                'tweets': tweets
            }
            
            # Save locally
            filename = f"{self.data_dir}/twitter_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            
            print(f"[TWITTER] Scraped {len(tweets)} tweets")
            return data
            
        except Exception as e:
            print(f"[TWITTER ERROR] {e}")
            return None
    
    def analyze_sentiment(self, reddit_data, twitter_data):
        """Simple sentiment analysis."""
        print("\n[ANALYSIS] Analyzing sentiment...")
        
        bullish_keywords = ['bull', 'pump', 'surge', 'breakout', 'moon', 'ATH', 'buy', 'long']
        bearish_keywords = ['bear', 'dump', 'crash', 'tank', 'sell', 'short', 'panic']
        
        bullish_count = 0
        bearish_count = 0
        
        # Analyze Reddit
        if reddit_data and 'posts' in reddit_data:
            for post in reddit_data['posts']:
                text = post.get('title', '').lower()
                bullish_count += sum(1 for word in bullish_keywords if word in text)
                bearish_count += sum(1 for word in bearish_keywords if word in text)
        
        # Analyze Twitter
        if twitter_data and 'tweets' in twitter_data:
            for tweet in twitter_data['tweets']:
                text = tweet.get('text', '').lower()
                bullish_count += sum(1 for word in bullish_keywords if word in text)
                bearish_count += sum(1 for word in bearish_keywords if word in text)
        
        sentiment_score = (bullish_count - bearish_count) / max(bullish_count + bearish_count, 1)
        
        analysis = {
            'timestamp': datetime.now().isoformat(),
            'bullish_mentions': bullish_count,
            'bearish_mentions': bearish_count,
            'sentiment_score': round(sentiment_score, 2),
            'interpretation': 'bullish' if sentiment_score > 0.1 else 'bearish' if sentiment_score < -0.1 else 'neutral'
        }
        
        # Save analysis
        filename = f"{self.data_dir}/sentiment_analysis_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
        with open(filename, 'w') as f:
            json.dump(analysis, f, indent=2)
        
        print(f"[ANALYSIS] Sentiment: {analysis['interpretation'].upper()} (score: {analysis['sentiment_score']})")
        return analysis
    
    def send_to_aether(self, data):
        """Send data to Aether server (optional)."""
        try:
            # Uncomment when Aether server endpoint is ready
            # response = requests.post(self.aether_server, json=data, timeout=10)
            # print(f"[SYNC] Sent to Aether: {response.status_code}")
            pass
        except:
            pass
    
    def close(self):
        """Close browser."""
        if self.driver:
            print("\n[CLOSE] Closing browser...")
            self.driver.quit()
    
    def run(self):
        """Full scraping cycle."""
        print("="*60)
        print("AETHER SOCIAL SCRAPER")
        print("="*60)
        print(f"Data directory: {self.data_dir}")
        print("\nMake sure you're logged into Reddit and Twitter in Chrome!")
        print("Starting in 5 seconds...\n")
        time.sleep(5)
        
        try:
            self.init_driver()
            
            # Scrape Reddit
            reddit_data = self.scrape_reddit()
            
            # Scrape Twitter
            twitter_data = self.scrape_twitter()
            
            # Analyze
            analysis = self.analyze_sentiment(reddit_data, twitter_data)
            
            print("\n" + "="*60)
            print("SCRAPING COMPLETE")
            print("="*60)
            print(f"\nData saved to: {self.data_dir}")
            print(f"Files created:")
            for f in os.listdir(self.data_dir):
                if datetime.now().strftime('%Y%m%d') in f:
                    print(f"  - {f}")
            
        except KeyboardInterrupt:
            print("\n\n[INTERRUPTED] Stopping...")
        finally:
            self.close()

if __name__ == '__main__':
    scraper = AetherSocialScraper()
    scraper.run()
