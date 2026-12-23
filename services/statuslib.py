"""Shared plumbing for the status services in this folder (stdlib only): the tiny HTTP server, the background refresh and two text helpers.
Each service script only writes `build()` (calls its API, returns a flat dict) and calls `serve(build, ...)`.
Install: copy this file next to the service script (for example /opt/<name>-status/), see docs/endpoints/README.md."""
import json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def clean(s):
    """The packed text fields use , and ; as separators: names must never contain them."""
    return str(s).replace(",", " ").replace(";", " ").strip()


def num(v, default=-1.0):
    """Number from text like "12.5ms" or "0.0%"; `default` (-1 = "no value", the JS shows n/a) when there is none."""
    try: return float(re.sub(r"[^0-9.\-]", "", str(v)) or "x")
    except ValueError: return default


def serve(build, default_port, interval=15, on_error=None):
    """GET /status -> the last result of build() (refreshed in a background thread), GET /health -> {"ok": true}.
    A failed build() publishes only {"error": <exception class name>} (exception texts can contain URLs or keys), plus `on_error` if given."""
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", str(default_port)))
    cache = {"data": {"error": "starting"}}

    def refresh():
        while True:
            try: cache["data"] = build()
            except Exception as e: cache["data"] = dict(on_error or {}, error=type(e).__name__)
            time.sleep(interval)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = cache["data"] if self.path.startswith("/status") else {"ok": True} if self.path.startswith("/health") else None
            if body is None: self.send_error(404); return
            data = json.dumps(body).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data)

        def log_message(self, *a): pass

    threading.Thread(target=refresh, daemon=True).start()
    ThreadingHTTPServer((host, port), Handler).serve_forever()
