# Aether Social Scraper - Setup Instructions

## Prerequisites

- Chrome browser installed
- Logged into Reddit and Twitter in Chrome
- Python 3.8+ installed

## Installation

### Step 1: Install Python Dependencies

Open terminal/command prompt and run:

```bash
pip install selenium requests
```

### Step 2: Download ChromeDriver

1. Check your Chrome version (Chrome menu → Help → About Google Chrome)
2. Download matching ChromeDriver from: https://chromedriver.chromium.org/downloads
3. Extract and place chromedriver in your PATH or same folder as the script

**Alternative (auto-install):**
```bash
pip install webdriver-manager
```

### Step 3: Configure the Script

Edit `aether_social_scraper.py` and update:

```python
# Line 15 - Update with your Aether server IP
self.aether_server = "http://YOUR_SERVER_IP:5000/api/social_data"
```

### Step 4: Ensure You're Logged In

1. Open Chrome
2. Go to https://reddit.com and login
3. Go to https://twitter.com and login
4. Keep Chrome closed (script will open it)

## Running

### Windows:
```bash
cd path\to\social_automation
python aether_social_scraper.py
```

### Mac/Linux:
```bash
cd path/to/social_automation
python3 aether_social_scraper.py
```

## Output

Data saved to:
- Windows: `C:\Users\YOURNAME\aether_social_data\`
- Mac: `~/aether_social_data/`
- Linux: `~/aether_social_data/`

Files created:
- `reddit_YYYYMMDD_HHMM.json` - Reddit posts
- `twitter_YYYYMMDD_HHMM.json` - Twitter tweets
- `sentiment_analysis_YYYYMMDD_HHMM.json` - Sentiment summary

## Automation (Optional)

### Windows Task Scheduler:
1. Open Task Scheduler
2. Create Basic Task
3. Trigger: Every 30 minutes
4. Action: Start a program
5. Program: `python.exe`
6. Arguments: `aether_social_scraper.py`
7. Start in: Full path to script folder

### Mac/Linux Cron:
```bash
# Edit crontab
crontab -e

# Add line (runs every 30 minutes):
*/30 * * * * cd /path/to/script && python3 aether_social_scraper.py
```

## Troubleshooting

### "Chrome not found"
- Make sure Chrome is installed
- Update the profile path in the script

### "Not logged in"
- Login to Reddit/Twitter in Chrome first
- Don't use incognito/private mode

### "chromedriver not found"
- Download from https://chromedriver.chromium.org/
- Add to PATH or place in same folder

### Rate limited
- Increase delay between scrapes (change `time.sleep()` values)
- Don't run too frequently (max every 15 minutes recommended)

## Security Notes

- Script only reads data, doesn't post
- Credentials stay in your Chrome profile
- Data is stored locally on your machine
- No data sent to external servers (unless you configure endpoint)

## Support

For issues, check:
1. Chrome version matches ChromeDriver
2. Logged into Reddit/Twitter
3. Python dependencies installed
4. Script has necessary permissions
