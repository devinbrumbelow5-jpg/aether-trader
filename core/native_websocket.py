"""
Pure Python WebSocket implementation using only built-in modules.
No external dependencies required.
"""

import socket
import ssl
import base64
import hashlib
import json
import struct
import threading
import time
from typing import Callable, Optional
import logging

logger = logging.getLogger(__name__)

class WebSocketClient:
    """
    Minimal WebSocket client using only Python standard library.
    Supports secure (wss://) connections.
    """
    
    def __init__(self, url: str):
        self.url = url
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.on_message: Optional[Callable[[str], None]] = None
        self.on_open: Optional[Callable[[], None]] = None
        self.on_close: Optional[Callable[[], None]] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
        # Parse URL
        if url.startswith('wss://'):
            self.secure = True
            self.host = url[6:].split('/')[0]
            self.path = '/' + '/'.join(url[6:].split('/')[1:]) if '/' in url[6:] else '/'
            self.port = 443
        elif url.startswith('ws://'):
            self.secure = False
            self.host = url[5:].split('/')[0]
            self.path = '/' + '/'.join(url[5:].split('/')[1:]) if '/' in url[5:] else '/'
            self.port = 80
        else:
            raise ValueError(f"Invalid WebSocket URL: {url}")
            
    def connect(self):
        """Establish WebSocket connection."""
        try:
            # Create socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            
            # Wrap with SSL if secure
            if self.secure:
                context = ssl.create_default_context()
                self.socket = context.wrap_socket(sock, server_hostname=self.host)
            else:
                self.socket = sock
                
            # Connect
            self.socket.connect((self.host, self.port))
            
            # Perform WebSocket handshake
            self._handshake()
            
            self.connected = True
            self._running = True
            
            if self.on_open:
                self.on_open()
                
            # Start receive loop
            self._thread = threading.Thread(target=self._receive_loop)
            self._thread.daemon = True
            self._thread.start()
            
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            raise
            
    def _handshake(self):
        """Perform WebSocket handshake."""
        # Generate WebSocket key
        key = base64.b64encode(bytes([0] * 16)).decode()
        
        # Build handshake request
        request = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n"
            f"\r\n"
        )
        
        # Send request
        self.socket.send(request.encode())
        
        # Receive response
        response = b""
        while b"\r\n\r\n" not in response:
            response += self.socket.recv(1024)
            
        response_str = response.decode()
        
        if "101 Switching Protocols" not in response_str:
            raise ConnectionError(f"WebSocket handshake failed: {response_str[:200]}")
            
        logger.debug("WebSocket handshake successful")
        
    def _receive_loop(self):
        """Main receive loop."""
        while self._running:
            try:
                frame = self._read_frame()
                if frame:
                    if frame['opcode'] == 1:  # Text frame
                        if self.on_message:
                            self.on_message(frame['payload'].decode('utf-8'))
                    elif frame['opcode'] == 8:  # Close frame
                        logger.debug("Received close frame")
                        break
                    elif frame['opcode'] == 9:  # Ping
                        self._send_pong(frame['payload'])
                        
            except socket.timeout:
                continue
            except Exception as e:
                if self._running:
                    logger.error(f"Receive error: {e}")
                break
                
        self._cleanup()
        
    def _read_frame(self) -> Optional[dict]:
        """Read a WebSocket frame."""
        # Read header (at least 2 bytes)
        header = self._recv_exactly(2)
        if not header:
            return None
            
        fin = (header[0] & 0x80) != 0
        opcode = header[0] & 0x0f
        masked = (header[1] & 0x80) != 0
        payload_len = header[1] & 0x7f
        
        # Extended payload length
        if payload_len == 126:
            ext_len = self._recv_exactly(2)
            payload_len = struct.unpack('>H', ext_len)[0]
        elif payload_len == 127:
            ext_len = self._recv_exactly(8)
            payload_len = struct.unpack('>Q', ext_len)[0]
            
        # Read mask key if present
        mask_key = None
        if masked:
            mask_key = self._recv_exactly(4)
            
        # Read payload
        payload = self._recv_exactly(payload_len)
        
        # Unmask if necessary
        if mask_key:
            payload = bytes([payload[i] ^ mask_key[i % 4] for i in range(len(payload))])
            
        return {
            'fin': fin,
            'opcode': opcode,
            'payload': payload
        }
        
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
            except:
                return None
        return data
        
    def send(self, message: str):
        """Send text message."""
        if not self.connected:
            raise ConnectionError("Not connected")
            
        payload = message.encode('utf-8')
        
        # Build frame
        frame = bytearray()
        frame.append(0x81)  # FIN=1, opcode=1 (text)
        
        if len(payload) < 126:
            frame.append(len(payload))
        elif len(payload) < 65536:
            frame.append(126)
            frame.extend(struct.pack('>H', len(payload)))
        else:
            frame.append(127)
            frame.extend(struct.pack('>Q', len(payload)))
            
        frame.extend(payload)
        
        self.socket.send(bytes(frame))
        
    def _send_pong(self, payload: bytes):
        """Send pong response."""
        frame = bytearray()
        frame.append(0x8A)  # FIN=1, opcode=10 (pong)
        frame.append(len(payload))
        frame.extend(payload)
        self.socket.send(bytes(frame))
        
    def close(self):
        """Close connection."""
        self._running = False
        
        if self.socket:
            try:
                # Send close frame
                self.socket.send(bytes([0x88, 0x00]))
            except:
                pass
                
        self._cleanup()
        
    def _cleanup(self):
        """Clean up resources."""
        self.connected = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
            
        if self.on_close:
            self.on_close()


# Binance WebSocket using native implementation
class BinanceNativeWS:
    """
    Native Binance WebSocket without external dependencies.
    """
    
    BASE_URL = "wss://stream.binance.com:9443/ws"
    
    SYMBOLS = {
        'BTC': 'btcusdt',
        'ETH': 'ethusdt', 
        'SOL': 'solusdt',
        'ADA': 'adausdt',
        'XRP': 'xrpusdt',
        'DOT': 'dotusdt',
        'DOGE': 'dogeusdt',
        'AVAX': 'avaxusdt',
        'MATIC': 'maticusdt',
        'LINK': 'linkusdt',
        'UNI': 'uniusdt',
        'LTC': 'ltcusdt',
        'BNB': 'bnbusdt',
    }
    
    def __init__(self):
        self.ws: Optional[WebSocketClient] = None
        self.callbacks: list = []
        self.connected = False
        
    def subscribe(self, symbols: list, callback: Callable[[dict], None]):
        """Subscribe to trade stream."""
        self.callbacks.append(callback)
        
        # Build stream URL
        streams = []
        for sym in symbols:
            if sym.upper() in self.SYMBOLS:
                streams.append(f"{self.SYMBOLS[sym.upper()]}@trade")
                
        if not streams:
            return
            
        stream_path = '/'.join(streams)
        url = f"{self.BASE_URL}/{stream_path}"
        
        self.ws = WebSocketClient(url)
        self.ws.on_open = self._on_open
        self.ws.on_message = self._on_message
        self.ws.on_close = self._on_close
        
        # Connect in background
        thread = threading.Thread(target=self._connect)
        thread.daemon = True
        thread.start()
        
    def _connect(self):
        """Connect to WebSocket."""
        try:
            self.ws.connect()
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            
    def _on_open(self):
        """Handle connection open."""
        logger.info("Binance WebSocket connected")
        self.connected = True
        
    def _on_message(self, msg: str):
        """Handle incoming message."""
        try:
            data = json.loads(msg)
            
            # Parse trade data
            if data.get('e') == 'trade':
                parsed = {
                    'symbol': data.get('s', '').replace('USDT', ''),
                    'price': float(data.get('p', 0)),
                    'size': float(data.get('q', 0)),
                    'side': 'buy' if not data.get('m') else 'sell',
                    'time': data.get('T'),
                    'exchange': 'Binance'
                }
                
                for cb in self.callbacks:
                    try:
                        cb(parsed)
                    except Exception as e:
                        logger.error(f"Callback error: {e}")
                        
        except Exception as e:
            logger.error(f"Message parse error: {e}")
            
    def _on_close(self):
        """Handle connection close."""
        logger.info("Binance WebSocket disconnected")
        self.connected = False
        
    def stop(self):
        """Stop connection."""
        if self.ws:
            self.ws.close()


# Global instance
binance_ws = BinanceNativeWS()


if __name__ == "__main__":
    # Test
    import logging
    logging.basicConfig(level=logging.INFO)
    
    def on_trade(data):
        print(f"{data['symbol']}: ${data['price']:,.2f} ({data['side']})")
        
    binance_ws.subscribe(['BTC', 'ETH'], on_trade)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        binance_ws.stop()
