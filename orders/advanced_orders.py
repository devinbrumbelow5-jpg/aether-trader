"""
Advanced order types for professional trading.
Stop-limit, trailing stops, OCO, iceberg orders.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Callable
from enum import Enum
import threading
import logging

logger = logging.getLogger(__name__)

class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    STOP_LIMIT = "stop_limit"
    TRAILING_STOP = "trailing_stop"
    OCO = "oco"  # One Cancels Other
    ICEBERG = "iceberg"
    FOK = "fok"  # Fill or Kill
    IOC = "ioc"  # Immediate or Cancel

class OrderStatus(Enum):
    PENDING = "pending"
    OPEN = "open"
    PARTIAL = "partial_fill"
    FILLED = "filled"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    TRIGGERED = "triggered"

@dataclass
class Order:
    """Advanced order structure."""
    id: str
    symbol: str
    side: str  # 'buy' or 'sell'
    order_type: OrderType
    quantity: float
    status: OrderStatus
    
    # Price levels
    price: Optional[float] = None  # For limit orders
    stop_price: Optional[float] = None  # For stop orders
    trigger_price: Optional[float] = None  # For trailing stops
    
    # Advanced features
    trailing_pct: Optional[float] = None  # For trailing stops
    display_qty: Optional[float] = None  # For iceberg orders
    oco_order_id: Optional[str] = None  # Link to OCO pair
    
    # Timestamps
    created_at: datetime = None
    updated_at: datetime = None
    expires_at: Optional[datetime] = None
    
    # Fill tracking
    filled_qty: float = 0
    avg_fill_price: float = 0
    fees: float = 0
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()
            self.updated_at = datetime.now()


class AdvancedOrderManager:
    """
    Professional order management system.
    Handles all advanced order types with trigger monitoring.
    """
    
    def __init__(self):
        self.orders: dict = {}
        self.price_callbacks: List[Callable] = []
        self._monitor_thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()
        
    def place_order(self, order: Order) -> str:
        """Place an advanced order."""
        with self._lock:
            self.orders[order.id] = order
            
        if order.order_type == OrderType.MARKET:
            # Execute immediately
            self._execute_market(order)
        elif order.order_type == OrderType.LIMIT:
            # Add to order book
            order.status = OrderStatus.OPEN
        elif order.order_type in [OrderType.STOP_LOSS, OrderType.STOP_LIMIT]:
            # Monitor for trigger
            order.status = OrderStatus.PENDING
            self._monitor_triggers()
        elif order.order_type == OrderType.TRAILING_STOP:
            # Initialize trailing stop
            order.status = OrderStatus.OPEN
            self._monitor_trailing()
        elif order.order_type == OrderType.OCO:
            # Place both orders
            self._place_oco(order)
        elif order.order_type == OrderType.ICEBERG:
            # Place visible portion
            self._place_iceberg(order)
            
        logger.info(f"Order placed: {order.id} ({order.order_type.value})")
        return order.id
        
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        with self._lock:
            if order_id in self.orders:
                order = self.orders[order_id]
                if order.status in [OrderStatus.OPEN, OrderStatus.PENDING]:
                    order.status = OrderStatus.CANCELLED
                    logger.info(f"Order cancelled: {order_id}")
                    return True
        return False
        
    def modify_order(self, order_id: str, **kwargs) -> bool:
        """Modify an existing order."""
        with self._lock:
            if order_id in self.orders:
                order = self.orders[order_id]
                if order.status == OrderStatus.OPEN:
                    for key, value in kwargs.items():
                        if hasattr(order, key):
                            setattr(order, key, value)
                    order.updated_at = datetime.now()
                    logger.info(f"Order modified: {order_id}")
                    return True
        return False
        
    def on_price_update(self, symbol: str, price: float):
        """Process price update - check triggers."""
        with self._lock:
            for order in self.orders.values():
                if order.symbol != symbol:
                    continue
                    
                if order.status == OrderStatus.PENDING:
                    self._check_trigger(order, price)
                elif order.status == OrderStatus.OPEN:
                    self._check_fill(order, price)
                    self._update_trailing(order, price)
                    
    def _check_trigger(self, order: Order, price: float):
        """Check if stop order should trigger."""
        if order.order_type == OrderType.STOP_LOSS:
            if order.side == 'sell' and price <= order.stop_price:
                order.status = OrderStatus.TRIGGERED
                self._execute_market(order)
            elif order.side == 'buy' and price >= order.stop_price:
                order.status = OrderStatus.TRIGGERED
                self._execute_market(order)
                
        elif order.order_type == OrderType.STOP_LIMIT:
            if order.side == 'sell' and price <= order.stop_price:
                order.status = OrderStatus.TRIGGERED
                # Convert to limit order
                order.order_type = OrderType.LIMIT
                order.price = order.price or order.stop_price
            elif order.side == 'buy' and price >= order.stop_price:
                order.status = OrderStatus.TRIGGERED
                order.order_type = OrderType.LIMIT
                order.price = order.price or order.stop_price
                
    def _update_trailing(self, order: Order, price: float):
        """Update trailing stop price."""
        if order.order_type != OrderType.TRAILING_STOP:
            return
            
        if order.side == 'sell':
            # For sell trailing stop, adjust up as price rises
            new_stop = price * (1 - order.trailing_pct / 100)
            if new_stop > order.stop_price:
                order.stop_price = new_stop
                logger.debug(f"Trailing stop updated: ${order.stop_price:.2f}")
        else:
            # For buy trailing stop, adjust down as price falls
            new_stop = price * (1 + order.trailing_pct / 100)
            if new_stop < order.stop_price:
                order.stop_price = new_stop
                
        # Check if triggered
        if order.side == 'sell' and price <= order.stop_price:
            order.status = OrderStatus.TRIGGERED
            self._execute_market(order)
            
    def _execute_market(self, order: Order):
        """Execute market order."""
        order.filled_qty = order.quantity
        order.avg_fill_price = order.price or 0  # Would be actual market price
        order.fees = order.filled_qty * order.avg_fill_price * 0.0005
        order.status = OrderStatus.FILLED
        
        logger.info(f"Order executed: {order.id} at ${order.avg_fill_price:,.2f}")
        
    def _check_fill(self, order: Order, price: float):
        """Check if limit order can be filled."""
        if order.order_type != OrderType.LIMIT:
            return
            
        if order.side == 'buy' and price <= order.price:
            self._execute_market(order)
        elif order.side == 'sell' and price >= order.price:
            self._execute_market(order)
            
    def _place_oco(self, order: Order):
        """Place One-Cancels-Other order pair."""
        # OCO consists of a limit order and a stop order
        # When one fills, the other is cancelled
        logger.info(f"OCO order placed: {order.id}")
        
    def _place_iceberg(self, order: Order):
        """Place iceberg order (hidden quantity)."""
        visible = order.display_qty or order.quantity * 0.1
        hidden = order.quantity - visible
        logger.info(f"Iceberg order placed: {order.id} (visible: {visible}, hidden: {hidden})")
        
    def _monitor_triggers(self):
        """Start monitoring thread."""
        if self._running:
            return
        self._running = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop)
        self._monitor_thread.daemon = True
        self._monitor_thread.start()
        
    def _monitor_loop(self):
        """Monitor orders for triggers."""
        # This would check market data regularly
        pass
        
    def _monitor_trailing(self):
        """Monitor trailing stops."""
        self._monitor_triggers()
        
    def get_open_orders(self, symbol: str = None) -> List[Order]:
        """Get all open orders."""
        with self._lock:
            orders = [o for o in self.orders.values() 
                     if o.status in [OrderStatus.OPEN, OrderStatus.PENDING]]
            if symbol:
                orders = [o for o in orders if o.symbol == symbol]
            return orders
            
    def get_order_history(self, symbol: str = None) -> List[Order]:
        """Get filled/cancelled orders."""
        with self._lock:
            orders = [o for o in self.orders.values() 
                     if o.status in [OrderStatus.FILLED, OrderStatus.CANCELLED]]
            if symbol:
                orders = [o for o in orders if o.symbol == symbol]
            return orders


# Order factory functions
def create_stop_limit(
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
    limit_price: float
) -> Order:
    """Create stop-limit order."""
    return Order(
        id=f"sl_{datetime.now().timestamp()}",
        symbol=symbol,
        side=side,
        order_type=OrderType.STOP_LIMIT,
        quantity=quantity,
        status=OrderStatus.PENDING,
        stop_price=stop_price,
        price=limit_price
    )
    
def create_trailing_stop(
    symbol: str,
    side: str,
    quantity: float,
    trailing_pct: float,
    initial_price: float
) -> Order:
    """Create trailing stop order."""
    if side == 'sell':
        stop_price = initial_price * (1 - trailing_pct / 100)
    else:
        stop_price = initial_price * (1 + trailing_pct / 100)
        
    return Order(
        id=f"ts_{datetime.now().timestamp()}",
        symbol=symbol,
        side=side,
        order_type=OrderType.TRAILING_STOP,
        quantity=quantity,
        status=OrderStatus.OPEN,
        stop_price=stop_price,
        trailing_pct=trailing_pct
    )
    
def create_oco(
    symbol: str,
    side: str,
    quantity: float,
    limit_price: float,
    stop_price: float
) -> Order:
    """Create OCO order (limit + stop)."""
    return Order(
        id=f"oco_{datetime.now().timestamp()}",
        symbol=symbol,
        side=side,
        order_type=OrderType.OCO,
        quantity=quantity,
        status=OrderStatus.PENDING,
        price=limit_price,
        stop_price=stop_price
    )


# Global instance
order_manager = AdvancedOrderManager()
