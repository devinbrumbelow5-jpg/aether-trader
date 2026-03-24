#!/usr/bin/env python3
"""
Debug dashboard - capture console errors and screenshots
"""

from playwright.sync_api import sync_playwright
import subprocess
import time

print("🔍 Debugging dashboard...")

# Start server
server = subprocess.Popen(['python3', 'app.py'], 
                          stdout=subprocess.DEVNULL, 
                          stderr=subprocess.DEVNULL)
time.sleep(3)

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # Enable console logging
        context = browser.new_context()
        page = context.new_page()
        
        # Collect console messages
        console_logs = []
        page.on("console", lambda msg: console_logs.append(f"{msg.type}: {msg.text}"))
        
        # Navigate
        print("🌐 Loading dashboard...")
        page.goto('http://localhost:5000')
        time.sleep(5)  # Wait longer for everything to load
        
        # Screenshot
        page.screenshot(path='/tmp/debug_initial.png')
        print("✅ Screenshot saved")
        
        # Check for chart container
        chart_exists = page.is_visible('#mainChart')
        print(f"Chart container visible: {chart_exists}")
        
        # Check canvas inside chart
        canvas_count = len(page.query_selector_all('canvas'))
        print(f"Canvas elements found: {canvas_count}")
        
        # Print console errors
        print("\n📝 Console messages:")
        errors = [log for log in console_logs if 'error' in log.lower() or 'Error' in log]
        if errors:
            for error in errors[:10]:
                print(f"  ❌ {error}")
        else:
            print("  ✅ No errors")
        
        # Print all logs for debugging
        print("\n📝 All console logs:")
        for log in console_logs[:20]:
            print(f"  {log}")
        
        browser.close()
        
finally:
    server.terminate()
    print("\n🧹 Done")
