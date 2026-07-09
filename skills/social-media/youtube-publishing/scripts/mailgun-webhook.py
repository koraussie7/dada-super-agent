#!/usr/bin/env python3
"""Simple HTTP server to receive Mailgun forwarded emails.
Usage: python3 mailgun_webhook.py [port] [log_dir]

Default: port 8088, /var/log/mailgun-emails/
Run persistently: pm2 start mailgun_webhook.py --interpreter python3 -- 8088
"""
import json, os, sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from datetime import datetime

LOG_DIR = sys.argv[2] if len(sys.argv) > 2 else "/var/log/mailgun-emails"
os.makedirs(LOG_DIR, exist_ok=True)

class MailgunHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save raw
        with open(os.path.join(LOG_DIR, f"email_{ts}.raw"), "wb") as f:
            f.write(body)
        
        # Parse form data (Mailgun sends x-www-form-urlencoded)
        try:
            params = parse_qs(body.decode("utf-8", errors="replace"))
            info = {
                "timestamp": ts,
                "from": params.get("from", [""])[0],
                "to": params.get("recipient", [""])[0],
                "subject": params.get("subject", [""])[0],
                "body-plain": params.get("body-plain", [""])[0][:5000],
                "body-html": params.get("body-html", [""])[0][:5000],
            }
            with open(os.path.join(LOG_DIR, f"email_{ts}.json"), "w") as f:
                json.dump(info, f, indent=2, ensure_ascii=False)
            print(f"\n=== NEW EMAIL [{ts}] ===")
            print(f"From: {info['from']}\nTo: {info['to']}\nSubject: {info['subject']}")
        except Exception as e:
            print(f"Error parsing email: {e}")
        
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        sys.stderr.write(f"[mailgun-webhook] {args}\n")

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8088
    HTTPServer(("127.0.0.1", port), MailgunHandler).serve_forever()
