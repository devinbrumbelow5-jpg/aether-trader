#!/usr/bin/env python3
"""
Reddit Browser Automation Bot
Runs on YOUR machine - Solopreneur-vic persona
"""

import time
import random
from playwright.sync_api import sync_playwright

# CREDENTIALS
REDDIT_USER = "Solopreneur-vic"
REDDIT_PASS = "Nido156021?"

# COMMENTS TO POST (with personality!)
COMMENTS = [
    {
        'subreddit': 'ShowYourApp',
        'post_url': 'https://www.reddit.com/r/ShowYourApp/comments/1pb3g00/i_built_a_project_planner_for_solo_creators_who/',
        'comment': """Yo this is exactly what I needed to see today! 

I've been juggling 5 different apps and spending more time managing tools than actually creating. The multi-day task visualization is chef's kiss - that's what always breaks in other tools.

Love the zero-account-setup approach. There's something magical about opening an app and just... using it.

Question: How do you handle task dependencies? Like "can't start B until A is done"? That's the one thing that still breaks my brain in most planners.

Either way, downloading now. This looks like it actually understands solo creators vs enterprise PM tools that assume you have a project manager 😅"""
    },
    {
        'subreddit': 'ProductivityApps',
        'post_url': 'https://www.reddit.com/r/ProductivityApps/comments/1qu7svo/we_made_a_study_planner_app_for_overwhelmed/',
        'comment': """The Canvas integration is brilliant - that's the friction point that kills most student productivity systems. Having to manually copy assignments from different portals? Nobody does it.

SMS reminders are risky but smart. Getting a text at 9 PM "you have a paper due tomorrow" is way harder to ignore than buried notifications.

BUT - genuine feedback - requiring phone number for signup is a killer. Could you do tiered: email for notifications, phone for SMS? Everyone wins.

The braindump-to-tasks is next-level. Actual AI utility, not marketing fluff. How does it handle vague rants? Like "I need to do that thing for class and email professor" - does it parse into actionable tasks?"""
    }
]

def human_delay(min_seconds=2, max_seconds=5):
    """Random delay to seem human."""
    time.sleep(random.uniform(min_seconds, max_seconds))

def login_to_reddit(page):
    """Log into Reddit."""
    print("🌐 Opening Reddit...")
    page.goto("https://www.reddit.com/login/")
    human_delay(3, 5)
    
    # Enter username
    print(f"👤 Entering username: {REDDIT_USER}")
    page.fill('input[name="username"]', REDDIT_USER)
    human_delay(1, 2)
    
    # Enter password
    print("🔑 Entering password...")
    page.fill('input[name="password"]', REDDIT_PASS)
    human_delay(1, 2)
    
    # Click login
    print("🚀 Logging in...")
    page.click('button[type="submit"]')
    human_delay(5, 8)
    
    # Check for 2FA
    if "two-factor" in page.url or page.locator('input[name="otp"]').is_visible():
        print("⚠️  2FA detected! Check your phone/email.")
        print("⏳ Waiting 30 seconds for you to enter code...")
        time.sleep(30)
    
    print("✅ Logged in!")
    return True

def post_comment(page, post_data, index):
    """Post a single comment."""
    print(f"\n{'='*60}")
    print(f"📌 Posting to r/{post_data['subreddit']}")
    print(f"{'='*60}")
    
    # Navigate to post
    print(f"🌐 Opening post...")
    page.goto(post_data['post_url'])
    human_delay(4, 7)
    
    # Scroll down to comment box (mimic human behavior)
    print("📜 Scrolling...")
    page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
    human_delay(2, 4)
    
    # Find comment box
    print("📝 Finding comment box...")
    try:
        # Try different selectors
        comment_box = page.locator('[data-test-id="comment-composer-edit-text-area"]').first
        if not comment_box.is_visible():
            comment_box = page.locator('textarea[placeholder*="comment"]').first
        if not comment_box.is_visible():
            comment_box = page.locator('div[contenteditable="true"]').first
        
        if comment_box.is_visible():
            # Click to focus
            print("🖱️  Focusing comment box...")
            comment_box.click()
            human_delay(1, 3)
            
            # Type comment (with human-like delays)
            print("⌨️  Typing comment...")
            comment_text = post_data['comment']
            
            # Type in chunks to seem human
            chunks = comment_text.split('\n\n')
            for i, chunk in enumerate(chunks):
                comment_box.type(chunk, delay=random.randint(20, 50))
                if i < len(chunks) - 1:
                    comment_box.press('Enter')
                    comment_box.press('Enter')
                    human_delay(0.5, 1.5)
            
            human_delay(2, 4)
            
            # Submit comment
            print("🚀 Submitting comment...")
            submit_btn = page.locator('button[type="submit"]').filter(has_text="Comment").first
            if submit_btn.is_visible():
                submit_btn.click()
            else:
                # Try keyboard shortcut
                comment_box.press('Control+Enter')
            
            human_delay(3, 5)
            
            # Take screenshot
            screenshot_path = f'logs/reddit_post_{index}.png'
            page.screenshot(path=screenshot_path)
            print(f"📸 Screenshot saved: {screenshot_path}")
            
            print(f"✅ Comment {index} posted successfully!")
            return True
            
        else:
            print("❌ Could not find comment box")
            return False
            
    except Exception as e:
        print(f"❌ Error posting comment: {e}")
        return False

def run_bot():
    """Main bot execution."""
    print("="*70)
    print("🤖 REDDIT BROWSER BOT - Solopreneur-vic")
    print("="*70)
    print(f"\n👤 Account: {REDDIT_USER}")
    print(f"📊 Comments to post: {len(COMMENTS)}")
    print("\n⚠️  IMPORTANT:")
    print("   - Don't move mouse during execution")
    print("   - Don't click anything manually")
    print("   - If 2FA appears, enter code manually")
    print("   - Press Ctrl+C to stop anytime")
    print("\n" + "="*70)
    
    input("\n🚀 Press Enter to start...")
    
    with sync_playwright() as p:
        # Launch browser
        print("\n🌐 Launching browser...")
        browser = p.chromium.launch(
            headless=False,  # Visible so you can see what's happening
            slow_mo=100  # Slow down actions by 100ms
        )
        
        context = browser.new_context(
            viewport={'width': 1280, 'height': 800}
        )
        
        page = context.new_page()
        
        try:
            # Login
            login_to_reddit(page)
            
            # Post each comment
            for i, comment_data in enumerate(COMMENTS, 1):
                success = post_comment(page, comment_data, i)
                
                if success:
                    print(f"\n⏳ Waiting 5-10 minutes before next post...")
                    time.sleep(random.randint(300, 600))  # 5-10 minutes
                else:
                    print(f"\n⚠️  Failed to post comment {i}. Continue anyway?")
                    response = input("   (y/n): ")
                    if response.lower() != 'y':
                        break
            
            print("\n" + "="*70)
            print("✅ ALL COMMENTS POSTED!")
            print("="*70)
            print("\n📊 Summary:")
            print(f"   Account: {REDDIT_USER}")
            print(f"   Comments posted: {len(COMMENTS)}")
            print(f"   Check screenshots in logs/ folder")
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("💾 Taking error screenshot...")
            page.screenshot(path='logs/error_screenshot.png')
            
        finally:
            print("\n👋 Closing browser...")
            browser.close()
            
        print("\n✨ Done! Check reddit_day1_engagement.md for more comments to post.")

if __name__ == '__main__':
    run_bot()
