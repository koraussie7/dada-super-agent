#!/usr/bin/env python3
"""
Obsidian Sync Server — receives files from a remote sync agent.
Run this on the server side (where the vault lives).

Usage:
  python3 sync-server.py [--port 8777] [--vault ~/obsidian-vault]

The companion agent script (Windows) is at ~/scripts/obsidian-sync-agent.py

Config via environment:
  SYNC_SECRET=hermes-sync-default-key  # shared HMAC key with agent
"""
import os, sys, json, hashlib, hmac, time, logging, base64
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

VAULT_DIR = os.path.expanduser("~/obsidian-vault")
PORT = 8777
SECRET = os.environ.get("SYNC_SECRET", "change-me")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [SYNC] %(message)s")
log = logging.getLogger("sync-server")
os.makedirs(VAULT_DIR, exist_ok=True)

class SyncHandler(BaseHTTPRequestHandler):
    def _auth(self, body):
        sig = self.headers.get("X-Sync-Signature", "")
        expected = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, expected)

    def _ok(self, data):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            return self._ok({"status": "ok", "vault": VAULT_DIR})
        if path == "/list":
            files = []
            for root, _, fnames in os.walk(VAULT_DIR):
                for f in fnames:
                    fp = os.path.join(root, f)
                    files.append({"path": os.path.relpath(fp, VAULT_DIR),
                                  "size": os.path.getsize(fp),
                                  "mtime": os.path.getmtime(fp)})
            return self._ok({"files": files})
        self.send_error(404)

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if not self._auth(body):
            return self.send_error(403, "bad signature")
        data = json.loads(body)
        rel_path = data.get("path", "")
        abs_path = os.path.normpath(os.path.join(VAULT_DIR, rel_path))
        if not abs_path.startswith(os.path.normpath(VAULT_DIR)):
            return self.send_error(403, "path escape")
        content = base64.b64decode(data.get("content", ""))
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        with open(abs_path, "wb") as f:
            f.write(content)
        log.info(f"Uploaded: {rel_path} ({len(content)} bytes)")
        return self._ok({"path": rel_path, "bytes": len(content)})

def main():
    port = int(sys.argv[sys.argv.index("--port")+1]) if "--port" in sys.argv else PORT
    server = HTTPServer(("0.0.0.0", port), SyncHandler)
    log.info(f"Sync server on port {port} → {VAULT_DIR}")
    server.serve_forever()

if __name__ == "__main__":
    main()
