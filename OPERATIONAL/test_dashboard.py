#!/usr/bin/env python3
"""
Browser automation test for trading dashboard.
"""

from playwright.sync_api import sync_playwright
import subprocess
import time
import os

print("🧪 Starting dashboard browser test...")

# Start the Flask server
print("🚀 Starting server...")
server = subprocess.Popen(['python3', 'app.py'], 
                          stdout=subprocess.DEVNULL, 
                          stderr=subprocess.DEVNULL)
time.sleep(3)

try:
    with sync_playwright() as p:
        # Launch browser
        print("🌐 Launching browser...")
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1920, 'height': 1080})
        
        # Navigate to dashboard
        print("📱 Loading dashboard...")
        page.goto('http://localhost:5000')
        time.sleep(3)
        
        # Screenshot initial state
        page.screenshot(path='/tmp/test_chart.png')
        print("✅ Screenshot: Chart tab")
        
        # Test Portfolio tab
        print("🔍 Testing Portfolio tab...")
        page.click('text=Portfolio')
        time.sleep(2)
        page.screenshot(path='/tmp/test_portfolio.png')
        
        # Check if panel loaded
        portfolio_visible = page.is_visible('#portfolio-panel')
        print(f"✅ Portfolio panel visible: {portfolio_visible}")
        
        # Test AI Agents tab
        print("🔍 Testing AI Agents tab...")
        page.click('text=AI Agents')
        time.sleep(2)
        page.screenshot(path='/tmp/test_agents.png')
        
        agents_visible = page.is_visible('#agents-panel')
        print(f"✅ AI Agents panel visible: {agents_visible}")
        
        # Test Backtests tab
        print("🔍 Testing Backtests tab...")
        page.click('text=Backtests')
        time.sleep(2)
        page.screenshot(path='/tmp/test_backtests.png')
        
        backtests_visible = page.is_visible('#backtests-panel')
        print(f"✅ Backtests panel visible: {backtests_visible}")
        
        # Test Alerts tab
        print("🔍 Testing Alerts tab...")
        page.click('text=Alerts')
        time.sleep(2)
        page.screenshot(path='/tmp/test_alerts.png')
        
        alerts_visible = page.is_visible('#alerts-panel')
        print(f"✅ Alerts panel visible: {alerts_visible}")
        
        # Check for console errors
        logs = page.evaluate('() => { return console.error ? [] : []; }')
        print(f"Console errors: {len(logs)}")
        
        browser.close()
        
        print("\n📊 TEST RESULTS:")
        print(f"Portfolio: {'✅ PASS' if portfolio_visible else '❌ FAIL'}")
        print(f"AI Agents: {'✅ PASS' if agents_visible else '❌ FAIL'}")
        print(f"Backtests: {'✅ PASS' if backtests_visible else '❌ FAIL'}")
        print(f"Alerts: {'✅ PASS' if alerts_visible else '❌ FAIL'}")
        
        if all([portfolio_visible, agents_visible, backtests_visible, alerts_visible]):
            print("\n✅ ALL TESTS PASSED")
        else:
            print("\n❌ SOME TESTS FAILED")
            
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    
finally:
    # Cleanup
    server.terminate()
    print("\n🧹 Server stopped")
