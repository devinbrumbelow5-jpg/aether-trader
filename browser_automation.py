#!/usr/bin/env python3
"""
AETHER BROWSER AUTOMATION SYSTEM
Real-time market monitoring via browser automation
"""

import asyncio
from playwright.async_api import async_playwright
import json
from datetime import datetime
import os

class AetherBrowser:
    """Browser automation for market intelligence."""
    
    def __init__(self):
        self.data_dir = '/root/.openclaw/workspace/pro-trader/browser_data'
        os.makedirs(self.data_dir, exist_ok=True)
        
    async def init_browser(self):
        """Initialize headless browser."""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=['--no-sandbox', '--disable-dev-shm-usage']
        )
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Browser initialized")
        
    async def get_coinbase_prices(self):
        """Scrape Coinbase prices."""
        page = await self.context.new_page()
        try:
            await page.goto('https://www.coinbase.com/price', timeout=30000)
            await page.wait_for_load_state('networkidle')
            
            # Extract prices
            prices = await page.evaluate('''() => {
                const data = {};
                const rows = document.querySelectorAll('[data-testid="asset-row"]');
                rows.forEach(row => {
                    const symbol = row.querySelector('[data-testid="asset-symbol"]')?.textContent?.trim();
                    const price = row.querySelector('[data-testid="asset-price"]')?.textContent?.trim();
                    const change = row.querySelector('[data-testid="asset-change"]')?.textContent?.trim();
                    if (symbol && price) {
                        data[symbol] = {price: price, change: change || 'N/A'};
                    }
                });
                return data;
            }''')
            
            await page.close()
            
            # Save data
            timestamp = datetime.now().isoformat()
            filename = f"{self.data_dir}/coinbase_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
            with open(filename, 'w') as f:
                json.dump({'timestamp': timestamp, 'prices': prices}, f, indent=2)
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Coinbase prices saved: {len(prices)} assets")
            return prices
            
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Error: {e}")
            await page.close()
            return {}
    
    async def get_coinmarketcap_trends(self):
        """Get trending coins from CoinMarketCap."""
        page = await self.context.new_page()
        try:
            await page.goto('https://coinmarketcap.com/trending/', timeout=30000)
            await page.wait_for_load_state('networkidle')
            
            trends = await page.evaluate('''() => {
                const data = [];
                const rows = document.querySelectorAll('table tr');
                rows.forEach((row, idx) => {
                    if (idx === 0) return; // Skip header
                    const cells = row.querySelectorAll('td');
                    if (cells.length >= 3) {
                        const name = cells[1]?.textContent?.trim();
                        const price = cells[3]?.textContent?.trim();
                        const change24h = cells[4]?.textContent?.trim();
                        if (name) {
                            data.push({name, price, change24h});
                        }
                    }
                });
                return data.slice(0, 10); // Top 10
            }''')
            
            await page.close()
            
            # Save
            filename = f"{self.data_dir}/trending_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
            with open(filename, 'w') as f:
                json.dump({'timestamp': datetime.now().isoformat(), 'trending': trends}, f, indent=2)
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Trending coins: {len(trends)} captured")
            return trends
            
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Error: {e}")
            await page.close()
            return []
    
    async def screenshot_tradingview(self, symbol='BTC'):
        """Screenshot TradingView chart."""
        page = await self.context.new_page()
        try:
            url = f'https://www.tradingview.com/chart/?symbol=COINBASE%3A{symbol}USD'
            await page.goto(url, timeout=45000)
            await page.wait_for_load_state('networkidle')
            await asyncio.sleep(3)  # Wait for chart to render
            
            # Screenshot
            screenshot_path = f"{self.data_dir}/chart_{symbol}_{datetime.now().strftime('%H%M')}.png"
            await page.screenshot(path=screenshot_path, full_page=False)
            
            await page.close()
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Screenshot saved: {screenshot_path}")
            return screenshot_path
            
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Error: {e}")
            await page.close()
            return None
    
    async def check_fear_greed(self):
        """Check Crypto Fear & Greed Index."""
        page = await self.context.new_page()
        try:
            await page.goto('https://alternative.me/crypto/fear-and-greed-index/', timeout=30000)
            await page.wait_for_load_state('networkidle')
            
            # Get index value
            index_data = await page.evaluate('''() => {
                const value = document.querySelector('.fng-value')?.textContent?.trim();
                const classification = document.querySelector('.fng-classification')?.textContent?.trim();
                return {value: value || 'N/A', classification: classification || 'N/A'};
            }''')
            
            await page.close()
            
            # Save
            filename = f"{self.data_dir}/fear_greed_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
            with open(filename, 'w') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'index': index_data
                }, f, indent=2)
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Fear & Greed: {index_data['value']} - {index_data['classification']}")
            return index_data
            
        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Error: {e}")
            await page.close()
            return {}
    
    async def run_monitoring_cycle(self):
        """Run one full monitoring cycle."""
        print("\n" + "="*60)
        print(f"AETHER BROWSER MONITOR - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60)
        
        # 1. Get Coinbase prices
        prices = await self.get_coinbase_prices()
        
        # 2. Get trending coins
        trends = await self.get_coinmarketcap_trends()
        
        # 3. Fear & Greed index
        fear_greed = await self.check_fear_greed()
        
        # 4. Screenshot BTC chart
        chart = await self.screenshot_tradingview('BTC')
        
        # Summary report
        report = {
            'timestamp': datetime.now().isoformat(),
            'prices': prices,
            'trending': trends,
            'fear_greed': fear_greed,
            'chart_path': chart
        }
        
        # Save summary
        summary_file = f"{self.data_dir}/latest_market_data.json"
        with open(summary_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Cycle complete. Data saved to {summary_file}")
        return report
    
    async def continuous_monitor(self, interval_seconds=300):
        """Run continuous monitoring."""
        print("\n" + "="*60)
        print("AETHER BROWSER AUTOMATION - STARTING")
        print(f"Monitoring every {interval_seconds} seconds")
        print("="*60 + "\n")
        
        await self.init_browser()
        
        try:
            while True:
                await self.run_monitoring_cycle()
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Sleeping {interval_seconds}s...")
                await asyncio.sleep(interval_seconds)
        except KeyboardInterrupt:
            print("\nShutting down browser automation...")
        finally:
            await self.browser.close()
            await self.playwright.stop()

if __name__ == '__main__':
    aether_browser = AetherBrowser()
    asyncio.run(aether_browser.continuous_monitor(interval_seconds=300))  # Every 5 minutes
