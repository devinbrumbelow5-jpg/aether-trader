"""
Alert System for the Pro Trading Platform.
Handles price alerts, technical indicator alerts, and notifications.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum
import threading
import time
import pandas as pd

from core.database import db
from core.data_fetcher import data_fetcher
from strategies.indicators import indicators

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """Types of alerts."""
    PRICE_ABOVE = "price_above"
    PRICE_BELOW = "price_below"
    PRICE_CHANGE_PERCENT = "price_change_percent"
    RSI_OVERSOLD = "rsi_oversold"
    RSI_OVERBOUGHT = "rsi_overbought"
    MA_CROSSOVER_BULLISH = "ma_crossover_bullish"
    MA_CROSSOVER_BEARISH = "ma_crossover_bearish"
    VOLUME_SPIKE = "volume_spike"
    BREAKOUT = "breakout"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"
    CUSTOM = "custom"


class AlertCondition(Enum):
    """Alert condition operators."""
    GREATER_THAN = "gt"
    LESS_THAN = "lt"
    EQUALS = "eq"
    GREATER_THAN_EQUAL = "gte"
    LESS_THAN_EQUAL = "lte"
    CROSSES_ABOVE = "crosses_above"
    CROSSES_BELOW = "crosses_below"


@dataclass
class Alert:
    """Alert data structure."""
    alert_id: str
    symbol: str
    alert_type: AlertType
    condition: AlertCondition
    trigger_value: float
    created_at: datetime
    status: str = "active"
    triggered_at: Optional[datetime] = None
    trigger_price: Optional[float] = None
    notification_sent: bool = False
    metadata: Optional[Dict] = None


class AlertSystem:
    """Comprehensive alert system for trading."""
    
    def __init__(self, check_interval: int = 60):
        """
        Initialize alert system.
        
        Args:
            check_interval: Seconds between alert checks
        """
        self.check_interval = check_interval
        self.active_alerts: Dict[str, Alert] = {}
        self.callbacks: List[Callable] = []
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._price_history: Dict[str, List[Dict]] = {}
        
        # Load existing active alerts from database
        self._load_active_alerts()
        
        logger.info("AlertSystem initialized")
    
    def _load_active_alerts(self):
        """Load active alerts from database."""
        alerts = db.get_active_alerts()
        for alert_data in alerts:
            alert = Alert(
                alert_id=alert_data['alert_id'],
                symbol=alert_data['symbol'],
                alert_type=AlertType(alert_data['alert_type']),
                condition=AlertCondition(alert_data['condition']),
                trigger_value=alert_data['trigger_value'],
                created_at=alert_data['created_at'],
                status=alert_data['status']
            )
            self.active_alerts[alert.alert_id] = alert
        
        logger.info(f"Loaded {len(self.active_alerts)} active alerts")
    
    def create_price_alert(self, symbol: str, target_price: float,
                          direction: str = "above") -> str:
        """
        Create a price alert.
        
        Args:
            symbol: Trading symbol
            target_price: Target price to trigger alert
            direction: 'above' or 'below'
        
        Returns:
            Alert ID
        """
        alert_type = AlertType.PRICE_ABOVE if direction == "above" else AlertType.PRICE_BELOW
        condition = AlertCondition.GREATER_THAN_EQUAL if direction == "above" else AlertCondition.LESS_THAN_EQUAL
        
        alert_id = db.create_alert(
            symbol=symbol,
            alert_type=alert_type.value,
            condition=condition.value,
            trigger_value=target_price
        )
        
        # Load from DB to get full data
        alerts = db.get_active_alerts()
        for alert_data in alerts:
            if alert_data['alert_id'] == alert_id:
                alert = Alert(
                    alert_id=alert_data['alert_id'],
                    symbol=alert_data['symbol'],
                    alert_type=alert_type,
                    condition=condition,
                    trigger_value=target_price,
                    created_at=datetime.now(),
                    status="active"
                )
                self.active_alerts[alert_id] = alert
                break
        
        logger.info(f"Created price alert for {symbol} at ${target_price:.2f} ({direction})")
        return alert_id
    
    def create_rsi_alert(self, symbol: str, threshold: float,
                         condition: str = "oversold") -> str:
        """
        Create an RSI-based alert.
        
        Args:
            symbol: Trading symbol
            threshold: RSI threshold value
            condition: 'oversold' (below) or 'overbought' (above)
        
        Returns:
            Alert ID
        """
        alert_type = AlertType.RSI_OVERSOLD if condition == "oversold" else AlertType.RSI_OVERBOUGHT
        
        alert_id = db.create_alert(
            symbol=symbol,
            alert_type=alert_type.value,
            condition="lt" if condition == "oversold" else "gt",
            trigger_value=threshold
        )
        
        logger.info(f"Created RSI alert for {symbol} at {threshold} ({condition})")
        return alert_id
    
    def create_ma_crossover_alert(self, symbol: str, fast_period: int = 20,
                                   slow_period: int = 50,
                                   direction: str = "bullish") -> str:
        """
        Create a moving average crossover alert.
        
        Args:
            symbol: Trading symbol
            fast_period: Fast MA period
            slow_period: Slow MA period
            direction: 'bullish' or 'bearish'
        
        Returns:
            Alert ID
        """
        alert_type = AlertType.MA_CROSSOVER_BULLISH if direction == "bullish" else AlertType.MA_CROSSOVER_BEARISH
        
        alert_id = db.create_alert(
            symbol=symbol,
            alert_type=alert_type.value,
            condition="crosses_above" if direction == "bullish" else "crosses_below",
            trigger_value=0.0  # Not used for crossovers
        )
        
        logger.info(f"Created MA crossover alert for {symbol} ({direction})")
        return alert_id
    
    def create_volume_spike_alert(self, symbol: str, 
                                   multiplier: float = 2.0) -> str:
        """
        Create a volume spike alert.
        
        Args:
            symbol: Trading symbol
            multiplier: Volume multiplier vs average
        
        Returns:
            Alert ID
        """
        alert_id = db.create_alert(
            symbol=symbol,
            alert_type=AlertType.VOLUME_SPIKE.value,
            condition=AlertCondition.GREATER_THAN.value,
            trigger_value=multiplier
        )
        
        logger.info(f"Created volume spike alert for {symbol} (>{multiplier}x avg)")
        return alert_id
    
    def create_stop_loss_alert(self, symbol: str, entry_price: float,
                               stop_loss_price: float) -> str:
        """
        Create a stop loss alert.
        
        Args:
            symbol: Trading symbol
            entry_price: Entry price
            stop_loss_price: Stop loss price
        
        Returns:
            Alert ID
        """
        alert_id = db.create_alert(
            symbol=symbol,
            alert_type=AlertType.STOP_LOSS.value,
            condition=AlertCondition.LESS_THAN_EQUAL.value,
            trigger_value=stop_loss_price
        )
        
        logger.info(f"Created stop loss alert for {symbol} at ${stop_loss_price:.2f}")
        return alert_id
    
    def create_take_profit_alert(self, symbol: str, target_price: float) -> str:
        """
        Create a take profit alert.
        
        Args:
            symbol: Trading symbol
            target_price: Target price
        
        Returns:
            Alert ID
        """
        alert_id = db.create_alert(
            symbol=symbol,
            alert_type=AlertType.TAKE_PROFIT.value,
            condition=AlertCondition.GREATER_THAN_EQUAL.value,
            trigger_value=target_price
        )
        
        logger.info(f"Created take profit alert for {symbol} at ${target_price:.2f}")
        return alert_id
    
    def delete_alert(self, alert_id: str) -> bool:
        """Delete an alert."""
        if alert_id in self.active_alerts:
            del self.active_alerts[alert_id]
            logger.info(f"Alert {alert_id} deleted")
            return True
        return False
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts."""
        return list(self.active_alerts.values())
    
    def get_alert(self, alert_id: str) -> Optional[Alert]:
        """Get a specific alert."""
        return self.active_alerts.get(alert_id)
    
    def register_callback(self, callback: Callable[[Alert, Dict], None]):
        """Register a callback for triggered alerts."""
        self.callbacks.append(callback)
        logger.info(f"Callback registered. Total callbacks: {len(self.callbacks)}")
    
    def _check_price_alerts(self, symbol: str, current_price: float, 
                           previous_price: float) -> List[Alert]:
        """Check price-based alerts."""
        triggered = []
        
        for alert_id, alert in self.active_alerts.items():
            if alert.symbol != symbol:
                continue
            
            if alert.alert_type == AlertType.PRICE_ABOVE:
                if current_price >= alert.trigger_value and previous_price < alert.trigger_value:
                    triggered.append(alert)
            
            elif alert.alert_type == AlertType.PRICE_BELOW:
                if current_price <= alert.trigger_value and previous_price > alert.trigger_value:
                    triggered.append(alert)
        
        return triggered
    
    def _check_indicator_alerts(self, symbol: str, data: pd.DataFrame) -> List[Alert]:
        """Check technical indicator alerts."""
        triggered = []
        
        for alert_id, alert in self.active_alerts.items():
            if alert.symbol != symbol:
                continue
            
            if alert.alert_type == AlertType.RSI_OVERSOLD:
                if 'rsi' in data.columns and len(data) >= 2:
                    current_rsi = data['rsi'].iloc[-1]
                    previous_rsi = data['rsi'].iloc[-2]
                    if current_rsi <= alert.trigger_value and previous_rsi > alert.trigger_value:
                        triggered.append(alert)
            
            elif alert.alert_type == AlertType.RSI_OVERBOUGHT:
                if 'rsi' in data.columns and len(data) >= 2:
                    current_rsi = data['rsi'].iloc[-1]
                    previous_rsi = data['rsi'].iloc[-2]
                    if current_rsi >= alert.trigger_value and previous_rsi < alert.trigger_value:
                        triggered.append(alert)
            
            elif alert.alert_type == AlertType.MA_CROSSOVER_BULLISH:
                if len(data) >= 2 and 'sma_20' in data.columns and 'sma_50' in data.columns:
                    prev = data.iloc[-2]
                    curr = data.iloc[-1]
                    if prev['sma_20'] < prev['sma_50'] and curr['sma_20'] > curr['sma_50']:
                        triggered.append(alert)
            
            elif alert.alert_type == AlertType.MA_CROSSOVER_BEARISH:
                if len(data) >= 2 and 'sma_20' in data.columns and 'sma_50' in data.columns:
                    prev = data.iloc[-2]
                    curr = data.iloc[-1]
                    if prev['sma_20'] > prev['sma_50'] and curr['sma_20'] < curr['sma_50']:
                        triggered.append(alert)
            
            elif alert.alert_type == AlertType.VOLUME_SPIKE:
                if 'volume_ratio' in data.columns:
                    current_ratio = data['volume_ratio'].iloc[-1]
                    if current_ratio >= alert.trigger_value:
                        triggered.append(alert)
        
        return triggered
    
    def _trigger_alert(self, alert: Alert, trigger_data: Dict):
        """Process a triggered alert."""
        alert.status = "triggered"
        alert.triggered_at = datetime.now()
        alert.trigger_price = trigger_data.get('price')
        
        # Update database
        db.trigger_alert(alert.alert_id, trigger_data.get('price', 0))
        
        # Notify callbacks
        for callback in self.callbacks:
            try:
                callback(alert, trigger_data)
            except Exception as e:
                logger.error(f"Callback error: {e}")
        
        # Remove from active alerts
        if alert.alert_id in self.active_alerts:
            del self.active_alerts[alert.alert_id]
        
        logger.info(f"Alert triggered: {alert.alert_id} for {alert.symbol}")
    
    def check_alerts(self, symbol: str, current_price: float,
                     previous_price: float, data: pd.DataFrame):
        """Manually check alerts for a symbol."""
        # Check price alerts
        triggered = self._check_price_alerts(symbol, current_price, previous_price)
        
        # Check indicator alerts
        triggered.extend(self._check_indicator_alerts(symbol, data))
        
        for alert in triggered:
            trigger_data = {
                'price': current_price,
                'previous_price': previous_price,
                'timestamp': datetime.now()
            }
            self._trigger_alert(alert, trigger_data)
        
        return len(triggered)
    
    def _monitoring_loop(self):
        """Background monitoring loop."""
        logger.info("Alert monitoring started")
        
        while self._running:
            try:
                # Get unique symbols with active alerts
                symbols = set(alert.symbol for alert in self.active_alerts.values())
                
                for symbol in symbols:
                    try:
                        # Get current price
                        quote = data_fetcher.get_quote(symbol)
                        current_price = quote.get('price')
                        
                        if current_price is None:
                            continue
                        
                        # Get historical data for indicators
                        data = data_fetcher.fetch_data(symbol, '1h', use_cache=True)
                        if not data.empty:
                            data = indicators.calculate_all(data)
                        
                        # Check alerts
                        previous_price = self._price_history.get(symbol, {}).get('price', current_price)
                        self.check_alerts(symbol, current_price, previous_price, data)
                        
                        # Update price history
                        self._price_history[symbol] = {
                            'price': current_price,
                            'timestamp': datetime.now()
                        }
                    
                    except Exception as e:
                        logger.error(f"Error checking alerts for {symbol}: {e}")
                
                # Sleep until next check
                time.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"Alert monitoring error: {e}")
                time.sleep(5)
        
        logger.info("Alert monitoring stopped")
    
    def start_monitoring(self):
        """Start background alert monitoring."""
        if self._running:
            logger.warning("Monitoring already running")
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self._thread.start()
        logger.info("Alert monitoring started")
    
    def stop_monitoring(self):
        """Stop background alert monitoring."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Alert monitoring stopped")


# Global alert system
alert_system = AlertSystem()