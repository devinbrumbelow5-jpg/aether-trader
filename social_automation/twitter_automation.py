#!/usr/bin/env python3
"""
TWITTER/X AUTOMATION for Aether-Trader
Real-time updates and crypto sentiment monitoring
"""

import asyncio
from playwright.async_api import async_playwright
import json
from datetime import datetime
import os

class TwitterAutomation:
    """Automates Twitter for Aether updates and market intel."""
    
    def __init__(self):
        self.creds_file = '/root/.openclaw/credentials/twitter_credentials.json'
        self.data_dir = '/root/.openclaw/workspace/pro-trader/social_data'
        os.makedirs(self.data_dir, exist_ok=True)
        
        with open(self.creds_file, 'r') as f:
            self.creds = json.load(f)
    
    async def login(self, page):
        """Login to Twitter."""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Logging into Twitter...")
        await page.goto('https://twitter.com/i/flow/login')
        await page.fill('input[name="text"]', self.creds['username'])
        await page.click('div[role="button"]:has-text("Next")')
        await page.wait_for_timeout(2000)
        await page.fill('input[name="password"]', self.creds['password'])
        await page.click('div[data-testid="LoginForm_Login_Button"]')
        await page.wait_for_timeout(5000)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Twitter login complete")
    
    async def scrape_crypto_sentiment(self, page):
        """Scrape crypto Twitter sentiment."""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Scraping crypto Twitter...")
        await page.goto('https://twitter.com/search?q=%24BTC%20OR%20%24ETH%20OR%20crypto%20trading&f=live')
        await page.wait_for_timeout(5000)
        
        tweets = await page.evaluate('''() => {
            const data = [];
            const articles = document.querySelectorAll('article');
            articles.forEach((article, idx) => {
                if (idx > 20) return;
                const text = article.querySelector('[data-testid="tweetText"]')?.textContent?.trim();
                const author = article.querySelector('[data-testid="User-Names"]')?.textContent?.trim();
                if (text && text.includes('$')) {
                    data.push({author: author?.split('·')[0]?.trim(), text});
                }
            });
            return data.slice(0, 10);
        }''')
        
        filename = f"{self.data_dir}/twitter_sentiment_{datetime.now().strftime('%H%M')}.json"
        with open(filename, 'w') as f:
            json.dump({'timestamp': datetime.now().isoformat(), 'tweets': tweets}, f, indent=2)
        
        print(f"[{datetime.now().strftime('%H%M')}] Scraped {len(tweets)} crypto tweets")
        return tweets
    
    async def post_aether_update(self, page, performance_data):
        """Post Aether trading update."""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Posting Aether update to Twitter...")
        
        tweet_text = f"""🤖 Aether-Trader Update

📊 P&L: ${performance_data['pnl']:+.2f}
🤖 Active Bots: {performance_data['active_bots']}
⏱️ Uptime: {performance_data['uptime']}

Multi-strategy automated trading across BTC/ETH/SOL/XRP

#CryptoTrading #AlgoTrading #BTC #ETH"""
        
        await page.goto('https://twitter.com/compose/tweet')
        await page.wait_for_timeout(2000)
        await page.fill('div[data-testid="tweetTextarea_0"]', tweet_text)
        await page.wait_for_timeout(1000)
        print(f"[{datetime.now().strftime('%H%M:%S')}] Tweet drafted")
    
    async def run(self):
        """Main automation loop."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
            context = await browser.new_context()
            page = await context.new_page()
            
            await self.login(page)
            await self.scrape_crypto_sentiment(page)
            
            await browser.close()

if __name__ == '__main__':
    twitter = TwitterAutomation()
    asyncio.run(twitter.run())
