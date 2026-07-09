# Python HTTP API Server for Dashboards

Minimal Python HTTP API server (stdlib `http.server`) for a dashboard backend that calls CLI tools. No Flask/FastAPI required.

## Minimal Server Skeleton

```python
#!/usr/bin/env python3
import json, subprocess, os, sys
from http.server import HTTPServer, BaseHTTPRequestHandler

class APIHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        path = self.path.rstrip('/')

        if path.endswith('/api/run'):
            # Parse request
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length) if length else b'{}'
            req = json.loads(body)

            # CORS headers
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            # Execute command
            cmd = ['/path/to/cli', '-p', req.get('prompt', '')]
            try:
                result = subprocess.run(cmd, capture_output=True,
                                        text=True, timeout=600)
                out = result.stdout.strip()
                self.wfile.write(json.dumps({
                    "ok": True, "output": out or "(no output)"
                }).encode())
            except subprocess.TimeoutExpired:
                self.wfile.write(json.dumps({
                    "ok": False, "error": "Timeout 600s"
                }).encode())
            except Exception as e:
                self.wfile.write(json.dumps({
                    "ok": False, "error": str(e)
                }).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        sys.stderr.write(f"LOG: {args}\n")

port = int(os.environ.get('API_PORT', '8765'))
server = HTTPServer(('127.0.0.1', port), APIHandler)
sys.stderr.write(f'Starting API on port {port}\n')
server.serve_forever()
```

## Key Patterns

### CORS
Every POST handler must set `Access-Control-Allow-Origin: *` for browser fetch to work.

### Caddy Reverse Proxy + Prefix Stripping

```caddyfile
# Caddy strips /dashboard prefix before proxying to server
@dash_api path /dashboard/api/*
handle @dash_api {
    uri strip_prefix /dashboard
    reverse_proxy localhost:8765 {
        transport http {
            read_timeout 600s
            write_timeout 600s
        }
    }
}
```

The Python server receives `/api/run`, not `/dashboard/api/run`.

### Frontend Integration

```javascript
const resp = await fetch('/dashboard/api/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ agent: 'oc', prompt: prompt })
});
const data = await resp.json();
```

### Timeout Chain

| Layer | Timeout | Where to Set |
|-------|---------|-------------|
| Cloudflare | 100s default | Enterprise plan for longer |
| Caddy | read/write_timeout 600s | `transport http` block |
| Python API | `subprocess.run(..., timeout=600)` | Python code |
| CLI tool | Variable | Model provider latency |

The Caddy timeout must be ≥ Python timeout. Cloudflare 100s limit means requests >100s need streaming or polling.

## Port Management

- Always check for existing processes on the port before starting: `ss -tlnp | grep <PORT>`
- Old servers from other projects may be holding the port — kill them: `pkill -f "path/to/old/server.py"`
- Verify after start: `curl -s http://127.0.0.1:<PORT>/run`
