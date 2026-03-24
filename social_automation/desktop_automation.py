#!/usr/bin/env python3
"""
DESKTOP AUTOMATION for Social Media
Controls YOUR actual browser with existing logins
"""

import pyautogui
import time
import json
import os
from datetime import datetime
import subprocess

class DesktopAutomation:
    """Controls your actual desktop browser."""
    
    def __init__(self):
        self.data_dir = '/root/.openclaw/workspace/pro-trader/social_data'
        os.makedirs(self.data_dir, exist_ok=True)
        pyautogui.FAILSAFE = True  # Move mouse to corner to abort
        pyautogui.PAUSE = 0.5
    
    def screenshot(self, filename):
        """Take screenshot of desktop."""
        screenshot = pyautogui.screenshot()
        path = f"{self.data_dir}/{filename}_{datetime.now().strftime('%H%M%S')}.png"
        screenshot.save(path)
        return path
    
    def open_chrome(self, url):
        """Open Chrome with URL."""
        # Try to open Chrome
        subprocess.Popen(['google-chrome', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(3)
    
    def open_firefox(self, url):
        """Open Firefox with URL."""
        subprocess.Popen(['firefox', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(3)
    
    def click_at(self, x, y):
        """Click at screen coordinates."""
        pyautogui.click(x, y)
        time.sleep(0.5)
    
    def type_text(self, text):
        """Type text."""
        pyautogui.typewrite(text, interval=0.05)
        time.sleep(0.5)
    
    def press_key(self, key):
        """Press a key."""
        pyautogui.press(key)
        time.sleep(0.5)
    
    def find_and_click(self, image_path, confidence=0.8):
        """Find image on screen and click it."""
        try:
            location = pyautogui.locateOnScreen(image_path, confidence=confidence)
            if location:
                center = pyautogui.center(location)
                pyautogui.click(center)
                return True
        except:
            pass
        return False
    
    def scrape_reddit_logged_in(self):
        """Scrape Reddit while logged in via desktop browser."""
        print("[DESKTOP] Opening Reddit in your browser...")
        self.open_chrome('https://www.reddit.com/r/CryptoCurrency/')
        
        # Wait for page to load (user should already be logged in)
        time.sleep(5)
        
        # Screenshot for verification
        screenshot = self.screenshot('reddit_desktop')
        print(f"[DESKTOP] Screenshot saved: {screenshot}")
        
        # Scroll to load more content
        pyautogui.scroll(-5, 960, 600)  # Scroll down
        time.sleep(2)
        pyautogui.scroll(-5, 960, 600)
        time.sleep(2)
        
        # Another screenshot
        screenshot2 = self.screenshot('reddit_scrolled')
        print(f"[DESKTOP] Scrolled screenshot saved: {screenshot2}")
        
        print("[DESKTOP] Reddit scraping complete - review screenshots for data")
        return [screenshot, screenshot2]
    
    def scrape_twitter_logged_in(self):
        """Scrape Twitter while logged in via desktop browser."""
        print("[DESKTOP] Opening Twitter in your browser...")
        self.open_chrome('https://twitter.com/search?q=%24BTC%20OR%20%24ETH%20OR%20crypto&f=live')
        
        time.sleep(5)
        
        screenshot = self.screenshot('twitter_desktop')
        print(f"[DESKTOP] Screenshot saved: {screenshot}")
        
        # Scroll for more tweets
        pyautogui.scroll(-5, 960, 600)
        time.sleep(2)
        pyautogui.scroll(-5, 960, 600)
        time.sleep(2)
        
        screenshot2 = self.screenshot('twitter_scrolled')
        print(f"[DESKTOP] Scrolled screenshot saved: {screenshot2}")
        
        print("[DESKTOP] Twitter scraping complete - review screenshots for data")
        return [screenshot, screenshot2]
    
    def create_template_images(self):
        """Guide user to create template images for clicking."""
        guide = """
DESKTOP AUTOMATION SETUP GUIDE
==============================

To automate clicks on specific buttons, I need template images.

STEP 1: Take screenshots of these elements:
- Reddit: New Post button, upvote arrow
- Twitter: Tweet button, search bar

STEP 2: Save them to:
- /root/.openclaw/workspace/pro-trader/social_data/templates/

STEP 3: Name them:
- reddit_newpost.png
- reddit_upvote.png
- twitter_tweet.png
- twitter_search.png

Then I can find and click them automatically.

For now, I'll take full-page screenshots and you can review them.
        """
        print(guide)
        
        # Create templates directory
        os.makedirs(f"{self.data_dir}/templates", exist_ok=True)
    
    def run_test(self):
        """Test desktop automation."""
        print("\n" + "="*60)
        print("DESKTOP AUTOMATION TEST")
        print("="*60)
        print("\nThis will open Chrome and take screenshots.")
        print("Make sure you're logged into Reddit/Twitter in Chrome.")
        print("\nStarting in 5 seconds...")
        time.sleep(5)
        
        # Test Reddit
        print("\n[TEST] Opening Reddit...")
        self.scrape_reddit_logged_in()
        
        time.sleep(2)
        
        # Test Twitter
        print("\n[TEST] Opening Twitter...")
        self.scrape_twitter_logged_in()
        
        print("\n" + "="*60)
        print("TEST COMPLETE")
        print("="*60)
        print(f"\nScreenshots saved to: {self.data_dir}")
        print("Review them to see the scraped data.")

if __name__ == '__main__':
    desktop = DesktopAutomation()
    desktop.create_template_images()
    
    # Run test if user confirms
    response = input("\nRun desktop automation test? (yes/no): ")
    if response.lower() == 'yes':
        desktop.run_test()
    else:
        print("Test cancelled. Run 'desktop.run_test()' when ready.")
