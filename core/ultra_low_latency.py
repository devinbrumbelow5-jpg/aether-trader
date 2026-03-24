"""
Ultra-low latency WebSocket implementation.
Target: <50ms latency for professional-grade trading.
"""

import socket
import ssl
import json
import struct
import threading
import time
from collections import deque
from typing import Callable, Optional, Dict, List
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

@dataclass
class UltraTick:
    """Ultra-low latency tick data."""
    symbol: str
    price: float
    size: float
    side: str  # 'buy' or 'sell'
    timestamp: datetime
    exchange: str
    latency_ms: float
    bid: float
    ask: float
    volume_24h: float


class CoinbaseWebSocketDirect:
    """
    Direct Coinbase WebSocket connection.
    No intermediate libraries - raw socket for minimum latency.
    Expected: 20-50ms per tick
    """
    
    WS_HOST = "advanced-trade-ws.coinbase.com"
    WS_PORT = 443
    
    COINBASE_PAIRS = {
        'BTC': 'BTC-USD',
        'ETH': 'ETH-USD',
        'SOL': 'SOL-USD',
        'ADA': 'ADA-USD',
        'DOT': 'DOT-USD',
        'DOGE': 'DOGE-USD',
        'AVAX': 'AVAX-USD',
        'MATIC': 'MATIC-USD',
        'LINK': 'LINK-USD',
        'UNI': 'UNI-USD',
        'LTC': 'LTC-USD',
        'XRP': 'XRP-USD',
    }
    
    def __init__(self):
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.running = False
        self.callbacks: List[Callable[[UltraTick], None]] = []
        self.subscribed_pairs: List[str] = []
        self.tick_buffer = deque(maxlen=10000)
        self._lock = threading.Lock()
        
    def subscribe(self, symbols: List[str]):
        """Subscribe to trading pairs."""
        for sym in symbols:
            if sym.upper() in self.COINBASE_PAIRS:
                self.subscribed_pairs.append(self.COINBASE_PAIRS[sym.upper()])
                
    def connect(self):
        """Establish WebSocket connection with SSL."""
        try:
            logger.info(f"Connecting to Coinbase WebSocket: {self.WS_HOST}")
            
            # Create TCP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            
            # Wrap with SSL
            context = ssl.create_default_context()
            self.socket = context.wrap_socket(sock, server_hostname=self.WS_HOST)
            
            # Connect
            start = time.time()
            self.socket.connect((self.WS_HOST, self.WS_PORT))
            conn_time = (time.time() - start) * 1000
            logger.info(f"TCP+SSL connected in {conn_time:.1f}ms")
            
            # WebSocket handshake
            self._handshake()
            
            # Subscribe to channels
            self._subscribe_channels()
            
            self.connected = True
            self.running = True
            
            # Start receive thread
            self._recv_thread = threading.Thread(target=self._receive_loop)
            self._recv_thread.daemon = True
            self._recv_thread.start()
            
            # Start ping thread
            self._ping_thread = threading.Thread(target=self._ping_loop)
            self._ping_thread.daemon = True
            self._ping_thread.start()
            
            logger.info("WebSocket fully connected and streaming")
            
        except Exception as e:
            logger.error(f"Connection error: {e}")
            self.connected = False
            raise
            
    def _handshake(self):
        """Perform WebSocket upgrade handshake."""
        import base64
        import os
        
        # Generate random WebSocket key
        key = base64.b64encode(os.urandom(16)).decode()
        
        request = (
            f"GET / HTTP/1.1\r\n"
            f"Host: {self.WS_HOST}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n"
            f"\r\n"
        )
        
        self.socket.send(request.encode())
        
        # Receive response
        response = b""
        while b"\r\n\r\n" not in response:
            response += self.socket.recv(1024)
            
        if b"101 Switching Protocols" not in response:
            raise ConnectionError(f"WebSocket handshake failed")
            
        logger.debug("WebSocket handshake successful")
        
    def _subscribe_channels(self):
        """Subscribe to ticker and level2 channels."""
        if not self.subscribed_pairs:
            return
            
        # Subscribe to ticker (price updates)
        ticker_sub = {
            "type": "subscribe",
            "product_ids": self.subscribed_pairs,
            "channel": "ticker"
        }
        self._send_json(ticker_sub)
        
        # Subscribe to level2 (order book)
        level2_sub = {
            "type": "subscribe", 
            "product_ids": self.subscribed_pairs,
            "channel": "level2"
        }
        self._send_json(level2_sub)
        
        logger.info(f"Subscribed to {len(self.subscribed_pairs)} pairs")
        
    def _send_json(self, data: dict):
        """Send JSON data over WebSocket."""
        msg = json.dumps(data)
        self._send_frame(msg, opcode=0x01)  # Text frame
        
    def _send_frame(self, payload: str, opcode: int = 0x01):
        """Send WebSocket frame."""
        data = payload.encode('utf-8')
        
        frame = bytearray()
        frame.append(0x80 | opcode)  # FIN + opcode
        
        # Payload length
        if len(data) < 126:
            frame.append(len(data))
        elif len(data) < 65536:
            frame.append(126)
            frame.extend(struct.pack('>H', len(data)))
        else:
            frame.append(127)
            frame.extend(struct.pack('>Q', len(data)))
            
        frame.extend(data)
        
        self.socket.send(bytes(frame))
        
    def _receive_loop(self):
        """Main receive loop - process incoming messages."""
        while self.running:
            try:
                frame = self._read_frame()
                if not frame:
                    continue
                    
                opcode = frame.get('opcode')
                
                if opcode == 0x01:  # Text
                    self._handle_message(frame['payload'])
                elif opcode == 0x08:  # Close
                    logger.info("Server sent close frame")
                    break
                elif opcode == 0x09:  # Ping
                    self._send_pong()
                    
            except Exception as e:
                if self.running:
                    logger.error(f"Receive error: {e}")
                break
                
        self.connected = False
        logger.info("Receive loop ended")
        
    def _read_frame(self) -> Optional[Dict]:
        """Read WebSocket frame from socket."""
        try:
            # Read header (2 bytes minimum)
            header = self._recv_exactly(2)
            if not header:
                return None
                
            fin = (header[0] & 0x80) != 0
            opcode = header[0] & 0x0f
            masked = (header[1] & 0x80) != 0
            payload_len = header[1] & 0x7f
            
            # Extended payload length
            if payload_len == 126:
                ext = self._recv_exactly(2)
                payload_len = struct.unpack('>H', ext)[0]
            elif payload_len == 127:
                ext = self._recv_exactly(8)
                payload_len = struct.unpack('>Q', ext)[0]
                
            # Skip mask key (server messages aren't masked)
            if masked:
                self._recv_exactly(4)
                
            # Read payload
            payload = self._recv_exactly(payload_len)
            if not payload:
                return None
                
            return {
                'fin': fin,
                'opcode': opcode,
                'payload': payload.decode('utf-8')
            }
            
        except Exception as e:
            logger.error(f"Frame read error: {e}")
            return None
            
    def _recv_exactly(self, n: int) -> Optional[bytes]:
        """Receive exactly n bytes."""
        data = b""
        while len(data) < n:
            try:
                chunk = self.socket.recv(n - len(data))
                if not chunk:
                    return None
                data += chunk
            except socket.timeout:
                continue
        return data
        
    def _handle_message(self, payload: str):
        """Handle incoming message."""
        try:
            data = json.loads(payload)
            msg_type = data.get('type')
            
            if msg_type == 'ticker':
                self._process_ticker(data)
            elif msg_type == 'snapshot':
                self._process_orderbook_snapshot(data)
            elif msg_type == 'l2update':
                self._process_orderbook_update(data)
                
        except Exception as e:
            logger.error(f"Message handling error: {e}")
            
    def _process_ticker(self, data: dict):
        """Process ticker update."""
        try:
            product = data.get('product_id', '')
            symbol = product.replace('-USD', '')
            
            receive_time = time.time()
            
            tick = UltraTick(
                symbol=symbol,
                price=float(data.get('price', 0)),
                size=float(data.get('last_size', 0)),
                side='sell' if data.get('side') == 'sell' else 'buy',
                timestamp=datetime.now(),
                exchange='Coinbase',
                latency_ms=0,  # Will calculate
                bid=float(data.get('best_bid', 0)),
                ask=float(data.get('best_ask', 0)),
                volume_24h=float(data.get('volume_24h', 0))
            )
            
            # Store and notify
            with self._lock:
                self.tick_buffer.append(tick)
                
            for callback in self.callbacks:
                try:
                    callback(tick)
                except Exception as e:
                    logger.error(f"Callback error: {e}")
                    
        except Exception as e:
            logger.error(f"Ticker processing error: {e}")
            
    def _process_orderbook_snapshot(self, data: dict):
        """Process order book snapshot."""
        # Store for order book visualization
        pass
        
    def _process_orderbook_update(self, data: dict):
        """Process incremental order book update."""
        pass
        
    def _send_pong(self):
        """Send pong response."""
        self.socket.send(bytes([0x8A, 0x00]))
        
    def _ping_loop(self):
        """Send periodic ping to keep connection alive."""
        while self.running:
            time.sleep(30)
            if self.connected:
                try:
                    # Send ping frame
                    self.socket.send(bytes([0x89, 0x00]))
                except Exception as e:
                    logger.error(f"Ping error: {e}")
                    
    def register_callback(self, callback: Callable[[UltraTick], None]):
        """Register tick callback."""
        self.callbacks.append(callback)
        
    def stop(self):
        """Stop WebSocket."""
        self.running = False
        if self.socket:
            try:
                self._send_frame("", opcode=0x08)  # Close frame
                self.socket.close()
            except:
                pass
                
    def get_latest_ticks(self, symbol: str) -> List[UltraTick]:
        """Get recent ticks for symbol."""
        with self._lock:
            return [t for t in self.tick_buffer if t.symbol == symbol]


# Global instance
ultra_ws = CoinbaseWebSocketDirect()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    def on_tick(tick):
        print(f"[{tick.exchange}] {tick.symbol}: ${tick.price:,.2f} "
              f"(spread: ${tick.ask-tick.bid:.2f})")
        
    ultra_ws.register_callback(on_tick)
    ultra_ws.subscribe(['BTC', 'ETH'])
    ultra_ws.connect()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        ultra_ws.stop()
