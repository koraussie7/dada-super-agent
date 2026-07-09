#!/usr/bin/env python3
"""Simple HTTP server to receive Mailgun forwarded emails."""
import json
import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime

LOG_DIR = "/var/log/mailgun-emails"
os.makedirs(LOG_DIR, exist_ok=True)

class MailgunHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save raw body
        raw_path = os.path.join(LOG_DIR, f"email_{timestamp}.raw")
        with open(raw_path, "wb") as f:
            f.write(body)
        
        # Parse form data
        try:
            from urllib.parse import parse_qs
            params = parse_qs(body.decode("utf-8", errors="replace"))
            
            info = {
                "timestamp": timestamp,
                "from": params.get("from", [""])[0],
                "to": params.get("recipient", [""])[0],
                "subject": params.get("subject", [""])[0],
                "body-plain": params.get("body-plain", [""])[0][:5000],
                "body-html": params.get("body-html", [""])[0][:5000],
            }
            
            info_path = os.path.join(LOG_DIR, f"email_{timestamp}.json")
            with open(info_path, "w") as f:
                json.dump(info, f, indent=2, ensure_ascii=False)
            
            print(f"\n=== NEW EMAIL [{timestamp}] ===")
            print(f"From: {info['from']}")
            print(f"To: {info['to']}")
            print(f"Subject: {info['subject']}")
            print(f"Body: {info['body-plain'][:2000]}")
            print("=" * 40)
        except Exception as e:
            print(f"Error parsing email: {e}")
        
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    
    def log_message(self, format, *args):
        sys.stderr.write(f"[mailgun-webhook] {args}\n")

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8088
    server = HTTPServer(("127.0.0.1", port), MailgunHandler)
    print(f"Mailgun email receiver listening on 127.0.0.1:{port}")
    print(f"Emails saved to {LOG_DIR}/")
    server.serve_forever()
