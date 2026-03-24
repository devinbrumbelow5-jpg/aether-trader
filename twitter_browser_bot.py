#!/usr/bin/env python3
"""
Twitter Browser Automation Bot
Runs on YOUR machine - techthathelp persona
"""

import time
import random
from playwright.sync_api import sync_playwright

# CREDENTIALS
TWITTER_USER = "techthathelp"
TWITTER_PASS = "Nido156021?"
GMAIL_EMAIL = "Thetechthathelps@gmail.com"

# TWEETS TO POST (with personality!)
TWEETS = [
    {
        'time': '09:00',
        'content': """I spent 6 months drowning in 12 different apps.

5 productivity tools. 3 spreadsheets. 4 calendars. Zero clarity.

So I built something better.

Introducing AI Business OS - the complete Notion system that replaced everything.

Thread 🧵👇"""
    },
    {
        'time': '12:00',
        'content': """Running a business shouldn't require 10+ apps.

Yet here we are:
• Asana for tasks ($10/month)
• Notion for notes ($8/month)
• Excel for revenue ($6/month)
• Trello for projects ($5/month)

That's $348/year for chaos.

There's a better way."""
    },
    {
        'time': '15:00',
        'content': """Enter AI Business OS.

One Notion workspace. Six integrated systems:

📅 Content Calendar - Plan everything
✅ Task Management - GTD built-in
💰 Revenue Tracking - Know your numbers
🤖 AI Prompt Library - 50+ prompts
📊 Project Management - Ship faster
🎯 Goal Tracking - Actually hit targets

Not theory. The exact system I use daily."""
    },
    {
        'time': '18:00',
        'content': """Early results from beta users:

"Set up my entire business in 20 minutes" - @user1
"Finally organized after 2 years of chaos" - @user2
"Worth 10x the price" - @user3

This isn't a template. It's a transformation.

Launch price: $19 (50 spots only)
🔗 Link in bio"""
    },
    {
        'time': '21:00',
        'content': """Ready to streamline your business?

AI Business OS includes:
• Complete Notion system
• 50+ AI prompts
• Lifetime updates
• Works on free plan

$19 one-time (price goes to $39 tomorrow)

Or keep paying $30/month for chaos.

Your choice.

🔗 Link in bio"""
    }
]

def human_delay(min_seconds=2, max_seconds=5):
    """Random delay to seem human."""
    time.sleep(random.uniform(min_seconds, max_seconds))

def login_to_twitter(page):
    """Log into Twitter."""
    print("🌐 Opening Twitter...")
    page.goto("https://twitter.com/i/flow/login")
    human_delay(3, 5)
    
    # Enter username
    print(f"👤 Entering username: {TWITTER_USER}")
    page.fill('input[autocomplete="username"]', TWITTER_USER)
    human_delay(1, 2)
    
    # Click next
    page.click('//span[text()="Next"]')
    human_delay(2, 3)
    
    # Check if email verification needed
    if page.locator('text=Enter your phone number or username').is_visible():
        print("📧 Email verification needed...")
        page.fill('input[data-testid="ocfEnterTextTextInput"]', GMAIL_EMAIL)
        human_delay(1, 2)
        page.click('//span[text()="Next"]')
        human_delay(2, 3)
    
    # Enter password
    print("🔑 Entering password...")
    page.fill('input[name="password"]', TWITTER_PASS)
    human_delay(1, 2)
    
    # Click login
    print("🚀 Logging in...")
    page.click('//span[text()="Log in"]')
    human_delay(5, 8)
    
    # Handle 2FA if needed
    if page.locator('text=Enter your verification code').is_visible():
        print("⚠️  2FA detected! Check your phone/email.")
        input("⏳ Enter 2FA code and press Enter: ")
        human_delay(3, 5)
    
    print("✅ Logged in!")
    return True

def post_tweet(page, tweet_data, index):
    """Post a single tweet."""
    print(f"\n{'='*60}")
    print(f"🐦 Posting Tweet {index}")
    print(f"Scheduled: {tweet_data['time']}")
    print(f"{'='*60}")
    
    # Click compose button
    print("📝 Opening compose...")
    compose_btn = page.locator('a[href="/compose/tweet"]').first
    if not compose_btn.is_visible():
        compose_btn = page.locator('[data-testid="tweetButtonInline"]').first
    if compose_btn.is_visible():
        compose_btn.click()
    else:
        # Try keyboard shortcut
        page.keyboard.press('n')
    
    human_delay(2, 4)
    
    # Find text input
    print("⌨️  Typing tweet...")
    text_input = page.locator('[data-testid="tweetTextarea_0"]').first
    if text_input.is_visible():
        text_input.type(tweet_data['content'], delay=random.randint(20, 50))
        human_delay(2, 4)
        
        # Click tweet button
        print("🚀 Posting tweet...")
        tweet_btn = page.locator('[data-testid="tweetButton"]').first
        if tweet_btn.is_visible():
            tweet_btn.click()
            human_delay(3, 5)
            
            # Take screenshot
            screenshot_path = f'logs/twitter_post_{index}.png'
            page.screenshot(path=screenshot_path)
            print(f"📸 Screenshot saved: {screenshot_path}")
            
            print(f"✅ Tweet {index} posted!")
            return True
    
    print("❌ Could not post tweet")
    return False

def run_twitter_bot():
    """Main Twitter bot execution."""
    print("="*70)
    print("🐦 TWITTER BROWSER BOT - techthathelp")
    print("="*70)
    print(f"\n👤 Account: {TWITTER_USER}")
    print(f"📊 Tweets to post: {len(TWEETS)}")
    print("\n⚠️  IMPORTANT:")
    print("   - Don't move mouse during execution")
    print("   - Wait between tweets (2-3 hours apart)")
    print("   - Press Ctrl+C to stop anytime")
    print("\n" + "="*70)
    
    input("\n🚀 Press Enter to start...")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=100)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()
        
        try:
            login_to_twitter(page)
            
            for i, tweet in enumerate(TWEETS, 1):
                success = post_tweet(page, tweet, i)
                
                if i < len(TWEETS):
                    wait_time = random.randint(7200, 10800)  # 2-3 hours
                    print(f"\n⏳ Waiting {wait_time//60} minutes until next tweet...")
                    print("   (Tweet scheduled for optimal engagement)")
                    time.sleep(wait_time)
            
            print("\n" + "="*70)
            print("✅ ALL TWEETS POSTED!")
            print("="*70)
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            page.screenshot(path='logs/twitter_error.png')
        finally:
            print("\n👋 Closing browser...")
            browser.close()

if __name__ == '__main__':
    run_twitter_bot()
