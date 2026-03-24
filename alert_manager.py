#!/usr/bin/env python3
"""
Alert Manager - Real-Time Alerts System
Sends Telegram alerts for trading events
"""

import logging
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import sqlite3

# Setup logging
logger = logging.getLogger(__name__)

# Default alert configuration
DEFAULT_CONFIG = {
    'telegram': {
        'enabled': False,
        'bot_token': '',
        'chat_id': ''
    },
    'discord': {
        'enabled': False,
        'webhook_url': ''
    },
    'email': {
        'enabled': False,
        'smtp_server': '',
        'smtp_port': 587,
        'username': '',
        'password': '',
        'to_address': ''
    },
    'thresholds': {
        'profit_alert': 50.0,
        'loss_alert': 30.0,
        'performance_drop': 50.0,
        'extreme_fear': 20,
        'extreme_greed': 80
    },
    'alerts_enabled': {
        'profit': True,
        'loss': True,
        'bot_killed': True,
        'system_errors': True,
        'fear_greed_extreme': True,
        'daily_summary': True
    }
}

class AlertManager:
    """Manages real-time alerts for trading events."""
    
    def __init__(self, config_path: str = 'alerts_config.json'):
        self.config_path = config_path
        self.config = self._load_config()
        self.db_path = '/root/.openclaw/workspace/Aether-Trader/data/commander.db'
        self.alert_history = []
        
        logger.info("[ALERTS] Alert Manager initialized")
        if not self.config['telegram']['enabled']:
            logger.warning("[ALERTS] Telegram not configured - alerts will be logged only")
    
    def _load_config(self) -> Dict:
        """Load alert configuration."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    # Merge with defaults
                    merged = DEFAULT_CONFIG.copy()
                    merged.update(config)
                    return merged
            except Exception as e:
                logger.error(f"[ALERTS] Failed to load config: {e}")
        
        # Create default config
        self._save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    
    def _save_config(self, config: Dict):
        """Save alert configuration."""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            logger.error(f"[ALERTS] Failed to save config: {e}")
    
    def configure_telegram(self, bot_token: str, chat_id: str):
        """Configure Telegram alerts."""
        self.config['telegram']['bot_token'] = bot_token
        self.config['telegram']['chat_id'] = chat_id
        self.config['telegram']['enabled'] = bool(bot_token and chat_id)
        self._save_config(self.config)
        logger.info("[ALERTS] Telegram configured")
    
    def send_telegram_message(self, message: str) -> bool:
        """Send message via Telegram."""
        if not self.config['telegram']['enabled']:
            return False
        
        try:
            import requests
            
            token = self.config['telegram']['bot_token']
            chat_id = self.config['telegram']['chat_id']
            
            if not token or not chat_id:
                return False
            
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            payload = {
                'chat_id': chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }
            
            response = requests.post(url, json=payload, timeout=10)
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"[ALERTS] Telegram send failed: {e}")
            return False
    
    def send_discord_message(self, message: str) -> bool:
        """Send message via Discord webhook."""
        if not self.config['discord']['enabled']:
            return False
        
        try:
            import requests
            
            webhook_url = self.config['discord']['webhook_url']
            if not webhook_url:
                return False
            
            payload = {'content': message}
            response = requests.post(webhook_url, json=payload, timeout=10)
            return response.status_code == 204
            
        except Exception as e:
            logger.error(f"[ALERTS] Discord send failed: {e}")
            return False
    
    def send_alert(self, alert_type: str, message: str, details: Dict = None):
        """Send alert through all configured channels."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Format the full message
        full_message = f"🚨 <b>AETHER ALERT</b>\n"
        full_message += f"⏰ {timestamp}\n"
        full_message += f"📢 {alert_type}\n"
        full_message += f"📝 {message}"
        
        if details:
            full_message += f"\n\n📊 Details:\n"
            for key, value in details.items():
                full_message += f"  • {key}: {value}\n"
        
        # Log the alert
        logger.warning(f"[ALERT] {alert_type}: {message}")
        
        # Send to Telegram
        if self.config['alerts_enabled'].get(alert_type.lower().replace(' ', '_'), True):
            self.send_telegram_message(full_message)
            self.send_discord_message(full_message)
        
        # Store in history
        self.alert_history.append({
            'timestamp': timestamp,
            'type': alert_type,
            'message': message,
            'details': details
        })
        
        # Keep only last 100 alerts
        if len(self.alert_history) > 100:
            self.alert_history = self.alert_history[-100:]
    
    def check_profit_alert(self, bot_name: str, pnl: float):
        """Check and send profit alert."""
        threshold = self.config['thresholds']['profit_alert']
        
        if pnl >= threshold and self.config['alerts_enabled']['profit']:
            self.send_alert(
                'PROFIT ALERT',
                f"Bot <b>{bot_name}</b> just made ${pnl:.2f} profit! 🎉",
                {'Profit': f"${pnl:.2f}", 'Threshold': f"${threshold:.2f}"}
            )
    
    def check_loss_alert(self, bot_name: str, pnl: float):
        """Check and send loss alert."""
        threshold = self.config['thresholds']['loss_alert']
        
        if pnl <= -threshold and self.config['alerts_enabled']['loss']:
            self.send_alert(
                'LOSS ALERT',
                f"Bot <b>{bot_name}</b> lost ${abs(pnl):.2f} 📉",
                {'Loss': f"${pnl:.2f}", 'Threshold': f"${threshold:.2f}"}
            )
    
    def send_bot_killed_alert(self, bot_name: str, performance_score: float):
        """Send alert when bot is killed."""
        if self.config['alerts_enabled']['bot_killed']:
            self.send_alert(
                'BOT KILLED',
                f"Bot <b>{bot_name}</b> has been deactivated",
                {'Performance Score': f"{performance_score:.1f}", 'Status': 'DEACTIVATED'}
            )
    
    def send_system_error_alert(self, error_message: str, component: str = "System"):
        """Send system error alert."""
        if self.config['alerts_enabled']['system_errors']:
            self.send_alert(
                'SYSTEM ERROR',
                f"Error in <b>{component}</b>",
                {'Error': error_message[:200]}
            )
    
    def check_fear_greed_alert(self, fear_greed_value: int, fear_greed_label: str):
        """Check and send Fear & Greed extreme alert."""
        if not self.config['alerts_enabled']['fear_greed_extreme']:
            return
        
        if fear_greed_value <= self.config['thresholds']['extreme_fear']:
            self.send_alert(
                'EXTREME FEAR DETECTED',
                f"Fear & Greed Index: <b>{fear_greed_value} ({fear_greed_label})</b>",
                {'Index': fear_greed_value, 'Status': 'EXTREME FEAR', 'Signal': 'Potential buying opportunity'}
            )
        elif fear_greed_value >= self.config['thresholds']['extreme_greed']:
            self.send_alert(
                'EXTREME GREED DETECTED',
                f"Fear & Greed Index: <b>{fear_greed_value} ({fear_greed_label})</b>",
                {'Index': fear_greed_value, 'Status': 'EXTREME GREED', 'Signal': 'Potential selling opportunity'}
            )
    
    def send_daily_summary(self):
        """Send daily trading summary."""
        if not self.config['alerts_enabled'].get('daily_summary', True):
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get today's trades
            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute(
                '''SELECT COUNT(*), SUM(pnl) FROM trades 
                   WHERE timestamp LIKE ? AND pnl != 0''',
                (f"{today}%",)
            )
            
            result = cursor.fetchone()
            trade_count = result[0] or 0
            total_pnl = result[1] or 0.0
            
            cursor.execute(
                '''SELECT COUNT(*) FROM trades 
                   WHERE timestamp LIKE ? AND pnl > 0''',
                (f"{today}%",)
            )
            
            wins = cursor.fetchone()[0] or 0
            conn.close()
            
            # Format summary
            emoji = "🟢" if total_pnl >= 0 else "🔴"
            summary = f"📊 <b>Daily Trading Summary</b>\n\n"
            summary += f"{emoji} Total P&L: ${total_pnl:+.2f}\n"
            summary += f"📈 Total Trades: {trade_count}\n"
            summary += f"✅ Wins: {wins}\n"
            summary += f"❌ Losses: {trade_count - wins}\n"
            
            if trade_count > 0:
                win_rate = (wins / trade_count) * 100
                summary += f"🎯 Win Rate: {win_rate:.1f}%\n"
            
            self.send_telegram_message(summary)
            
        except Exception as e:
            logger.error(f"[ALERTS] Daily summary failed: {e}")
    
    def get_alert_history(self, limit: int = 50) -> List[Dict]:
        """Get recent alert history."""
        return self.alert_history[-limit:]
    
    def test_alerts(self):
        """Test all alert channels."""
        self.send_alert(
            'TEST ALERT',
            'This is a test alert from Aether Trading System',
            {'Test': True, 'Status': 'Working'}
        )
        logger.info("[ALERTS] Test alert sent")


# Singleton instance
_alert_manager = None

def get_alert_manager() -> AlertManager:
    """Get or create alert manager instance."""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager


if __name__ == '__main__':
    # Test alert manager
    manager = AlertManager()
    
    print("=== Alert Manager Test ===")
    print(f"Config file: {manager.config_path}")
    print(f"Telegram enabled: {manager.config['telegram']['enabled']}")
    
    # Test alerts
    manager.check_profit_alert("TestBot", 75.0)
    manager.check_loss_alert("TestBot", -45.0)
    manager.send_bot_killed_alert("TestBot", 45.0)
    manager.check_fear_greed_alert(15, "Extreme Fear")
    manager.check_fear_greed_alert(85, "Extreme Greed")
    
    print("\nTest complete. Check logs for alert messages.")
