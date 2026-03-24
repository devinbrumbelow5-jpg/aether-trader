#!/usr/bin/env python3
"""
Reddit Posting Manager
Handles automated posting, engagement, and growth for Reddit
"""

import time
import json
from datetime import datetime, timedelta
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('../../logs/reddit_manager.log'),
        logging.StreamHandler()
    ]
)

class RedditManager:
    def __init__(self):
        self.credentials = {
            'username': 'Solopreneur-vic',
            'password': 'Nido156021?'
        }
        self.posts_made = []
        self.comments_made = []
        self.karma_gained = 0
        
    def get_posting_schedule(self):
        """Weekly posting schedule."""
        return {
            'monday': [
                {'subreddit': 'Notion', 'type': 'value_post', 'time': '10:00'},
            ],
            'tuesday': [
                {'subreddit': 'freelance', 'type': 'story_post', 'time': '14:00'},
            ],
            'wednesday': [
                {'subreddit': 'passive_income', 'type': 'launch_update', 'time': '11:00'},
            ],
            'thursday': [
                {'subreddit': 'Notion', 'type': 'helpful_comment', 'time': 'various'},
            ],
            'friday': [
                {'subreddit': 'freelance', 'type': 'case_study', 'time': '13:00'},
            ],
            'saturday': [
                {'subreddit': 'passive_income', 'type': 'income_report', 'time': '12:00'},
            ],
            'sunday': [
                {'subreddit': 'Notion', 'type': 'resource_share', 'time': '15:00'},
            ]
        }
    
    def warm_up_account(self):
        """Week 1: Build karma before promoting."""
        actions = [
            {'action': 'comment', 'subreddit': 'Notion', 'posts_per_day': 5},
            {'action': 'comment', 'subreddit': 'freelance', 'posts_per_day': 3},
            {'action': 'comment', 'subreddit': 'productivity', 'posts_per_day': 2},
            {'action': 'upvote', 'subreddit': 'Notion', 'target_karma': 50},
        ]
        return actions
    
    def get_value_post_template(self):
        """High-value posts that build reputation."""
        templates = [
            {
                'title': 'How I organized my freelance business (template + system)',
                'body': '''After 2 years of chaos, I finally got organized.

**The Problem:**
5 apps, 12 spreadsheets, zero clarity.

**My Solution:**
Built a complete system in Notion:

• Client CRM with pipeline
• Project tracking with deadlines
• Content calendar (because marketing never stops)
• Revenue dashboard (know your numbers)
• Task management that actually works

**The Result:**
✓ 10+ hours/week saved on admin
✓ Never missed a deadline again
✓ Actually know which clients are profitable
✓ Consistent content output

**Want to steal my system?**

I turned this into a template. Not posting the link yet (don't want to spam), but happy to share if there's interest.

Anyone else struggle with freelance organization? What's your setup?''',
                'subreddit': 'freelance'
            },
            {
                'title': '[Resource] I analyzed 20+ Notion business templates - here\'s what works',
                'body': '''I've been researching Notion templates for business use. Here's what I found:

**What separates good from great:**

1. **Specific use case** - "For freelancers" > "For productivity"
2. **Connected databases** - Everything talks to everything
3. **Automated status** - Projects move themselves
4. **Mobile-friendly** - Check on the go
5. **Actually used by creator** - Not theory

**Pricing insights:**
• $7-15: Entry level, one use case
• $19-39: Professional, multi-database
• $49-99: Complete systems

**Best marketing channels:**
1. Pinterest (SEO, ranks for months)
2. Twitter (build in public)
3. Reddit (community first)

**Red flags:**
• Generic screenshots
• No testimonials
• Creator doesn't actually use it

I'm building something based on these insights. Anyone interested in beta testing?

Happy to share more findings if helpful!''',
                'subreddit': 'Notion'
            }
        ]
        return templates
    
    def generate_daily_report(self):
        """Daily activity summary."""
        return {
            'date': datetime.now().isoformat(),
            'posts_made': len(self.posts_made),
            'comments_made': len(self.comments_made),
            'karma_gained': self.karma_gained,
            'next_action': self.get_next_action()
        }
    
    def get_next_action(self):
        """Determine next best action based on account status."""
        if len(self.posts_made) < 10:
            return 'warm_up: Build karma with helpful comments'
        elif len(self.posts_made) < 20:
            return 'soft_launch: Share value post with template mention'
        else:
            return 'active_promotion: Regular posting schedule'
    
    def export_schedule(self):
        """Export posting schedule for execution."""
        schedule = {
            'week_1': self.warm_up_account(),
            'week_2': [
                {'day': 'monday', 'action': 'value_post', 'subreddit': 'freelance'},
                {'day': 'wednesday', 'action': 'value_post', 'subreddit': 'Notion'},
                {'day': 'friday', 'action': 'engagement', 'subreddit': 'passive_income'},
            ],
            'week_3_onwards': self.get_posting_schedule()
        }
        
        with open('../../logs/reddit_schedule.json', 'w') as f:
            json.dump(schedule, f, indent=2)
        
        return schedule

if __name__ == '__main__':
    manager = RedditManager()
    schedule = manager.export_schedule()
    print(f"Reddit Schedule Created: {len(schedule)} weeks planned")
    print(f"Next Action: {manager.get_next_action()}")
