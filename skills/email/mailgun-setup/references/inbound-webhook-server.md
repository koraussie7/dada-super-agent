# Mailgun Inbound Email Webhook Server

Minimal Python `http.server` that receives forwarded emails from Mailgun routes and saves them to disk.

## Server Script

Place this at `/root/.hermes/hermes-agent/mailgun_webhook.py`:

```python
#!/usr/bin/env python3
import json, os, sys, cgi
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from datetime import datetime

LOG_DIR = "/var/log/mailgun-emails"
os.makedirs(LOG_DIR, exist_ok=True)

class MailgunHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_type = self.headers.get("Content-Type", "")
        content_len = int(self.headers.get("Content-Length", 0))
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        info = {"timestamp": timestamp}
        
        try:
            if "multipart/form-data" in content_type:
                form = cgi.FieldStorage(fp=self.rfile, headers=self.headers,
                    environ={"REQUEST_METHOD": "POST"})
                for key in form:
                    if hasattr(form[key], 'value'):
                        info[key] = str(form[key].value)[:10000]
            else:
                body = self.rfile.read(content_len).decode("utf-8", errors="replace")
                params = parse_qs(body)
                for key in params:
                    info[key] = params[key][0][:10000]
        except Exception as e:
            info["parse_error"] = str(e)
        
        with open(os.path.join(LOG_DIR, f"email_{timestamp}.json"), "w") as f:
            json.dump(info, f, indent=2, ensure_ascii=False)
        
        print(f"\n=== EMAIL [{timestamp}] ===")
        print(f"  From: {info.get('from', '?')}")
        print(f"  To: {info.get('recipient', info.get('to', '?'))}")
        print(f"  Subject: {info.get('subject', '?')}")
        body = info.get('body-plain', info.get('stripped-text', ''))[:2000]
        if body:
            print(f"  Body: {body[:500]}")
        
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"OK")
    
    def log_message(self, format, *args):
        sys.stderr.write(f"[mailgun] {args}\n")

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8088
    server = HTTPServer(("127.0.0.1", port), MailgunHandler)
    print(f"Listening on 0.0.0.0:{port}")
    print(f"Logs: {LOG_DIR}/")
    server.serve_forever()
```

## Caddy Reverse Proxy

Add to Caddyfile:
```
handle_path /mailgun/* {
    reverse_proxy localhost:8088
}
```

## Running

```bash
# Start in background
python3 /root/.hermes/hermes-agent/mailgun_webhook.py 8088 &

# Or via systemd
```

## Testing

```bash
# Simulate a Mailgun POST:
curl -X POST -d "from=test@test.com&recipient=dm1@yourdomain.com&subject=Test&body-plain=Hello" \
  http://127.0.0.1:8088/

# Check captured emails:
cat /var/log/mailgun-emails/email_*.json | grep -E '"from"|"subject"|"body-plain"'
```

## DM Verification Email Watcher

For Dailymotion account creation, set up a cron job that checks for new verification emails:

Script at `~/.hermes/scripts/dm_email_watcher.py`:
```python
#!/usr/bin/env python3
"""Check for new DM verification emails and print them."""
import json, os, glob, time

LOG_DIR = "/var/log/mailgun-emails"
STATE_FILE = os.path.expanduser("~/.dm_email_watcher_last")

last_check = 0
if os.path.exists(STATE_FILE):
    with open(STATE_FILE) as f:
        last_check = float(f.read().strip())

new_files = sorted(glob.glob(os.path.join(LOG_DIR, "email_*.json")),
                   key=os.path.getmtime)

found = []
for f in new_files:
    mtime = os.path.getmtime(f)
    if mtime <= last_check:
        continue
    with open(f) as fp:
        data = json.load(fp)
    frm = data.get("from", "").lower()
    if "dailymotion" in frm:
        code = data.get("subject", "").split()[0] if data.get("subject") else "?"
        print(f"📧 DM Verification: {code}")
        print(f"  From: {data.get('from', '?')}")
        print(f"  To: {data.get('recipient', data.get('to', '?'))}")
        print(f"  Subject: {data.get('subject', '?')}")
        print(f"  Body: {data.get('body-plain', data.get('stripped-text', ''))[:1000]}")
        found.append(True)

with open(STATE_FILE, "w") as f:
    f.write(str(time.time()))

if not found:
    # Silent exit — no new DM emails
    pass
```

Register as a cron job:
```bash
hermes cron create --name "DM Email Watcher" --schedule "every 1m" \
  --script dm_email_watcher.py --no-agent
```
