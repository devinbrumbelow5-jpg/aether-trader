#!/usr/bin/env python3
"""
Dashboard server - binds to all interfaces for remote access.
"""

import http.server
import socketserver
import os

PORT = 8080
DIRECTORY = "/root/.openclaw/workspace/pro-trader"

class MyHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    
    def log_message(self, format, *args):
        pass  # Suppress logs

if __name__ == "__main__":
    # Allow reuse of address
    socketserver.TCPServer.allow_reuse_address = True
    
    with socketserver.TCPServer(("0.0.0.0", PORT), MyHandler) as httpd:
        print(f"🚀 Dashboard Server Running")
        print(f"🌐 Access at: http://YOUR_IP:{PORT}/visualization/enhanced_dashboard.html")
        print(f"📁 Serving from: {DIRECTORY}")
        print(f"⏹️  Press Ctrl+C to stop")
        print()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n✅ Server stopped")
