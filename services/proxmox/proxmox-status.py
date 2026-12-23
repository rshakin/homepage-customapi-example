#!/usr/bin/env python3
"""Proxmox VE status endpoint for Homepage (stdlib only, read-only, GET requests only).

Calls ONE Proxmox API URL: GET /api2/json/cluster/resources (works on a single node too) plus GET /api2/json/version.
GET /status -> flat JSON:
  guests   "state,name,vmid,node,cpu_pct,mem_used_mb,mem_max_mb,type;..."   state U running, D stopped; type lxc or qemu
  running, total (guests), nodes_online, nodes_total, storage_max_pct (fullest storage), version
Env (names only; values live in the EnvironmentFile): PVE_URL (default https://pve.example.lan:8006), PVE_TOKEN_ID, PVE_TOKEN_SECRET,
PVE_CA_FILE (optional CA to trust) or PVE_VERIFY_TLS=0 (lab only), HOST, PORT.
"""
import json, os, ssl, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.environ.get("PVE_URL", "https://pve.example.lan:8006").rstrip("/") + "/api2/json"
AUTH = "PVEAPIToken=%s=%s" % (os.environ.get("PVE_TOKEN_ID", ""), os.environ.get("PVE_TOKEN_SECRET", ""))
HOST, PORT = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8701"))
_ctx = ssl.create_default_context(cafile=os.environ.get("PVE_CA_FILE") or None)
if os.environ.get("PVE_VERIFY_TLS", "1") == "0":
    _ctx.check_hostname = False; _ctx.verify_mode = ssl.CERT_NONE
_cache = {"at": 0, "data": {"error": "starting"}}


def get(path):
    req = urllib.request.Request(BASE + path, headers={"Authorization": AUTH})
    with urllib.request.urlopen(req, context=_ctx, timeout=15) as r:
        return json.load(r)["data"]


def clean(s):      # the packed text uses , ; as separators, so they must never appear in a name
    return str(s).replace(",", " ").replace(";", " ").strip()


def build():
    res = get("/cluster/resources")
    guests = sorted((r for r in res if r.get("type") in ("qemu", "lxc")), key=lambda r: r.get("vmid", 0))
    nodes = [r for r in res if r.get("type") == "node"]
    stores = [r for r in res if r.get("type") == "storage" and r.get("maxdisk")]
    items = ["%s,%s,%s,%s,%.1f,%d,%d,%s" % ("U" if g.get("status") == "running" else "D", clean(g.get("name", "?")), g.get("vmid"), clean(g.get("node", "?")),
             100.0 * (g.get("cpu") or 0), (g.get("mem") or 0) // 2**20, (g.get("maxmem") or 0) // 2**20, g["type"]) for g in guests]
    return {"guests": ";".join(items), "running": sum(1 for g in guests if g.get("status") == "running"), "total": len(guests),
            "nodes_online": sum(1 for n in nodes if n.get("status") == "online"), "nodes_total": len(nodes),
            "storage_max_pct": round(max([100.0 * s.get("disk", 0) / s["maxdisk"] for s in stores] or [0]), 1),
            "version": (get("/version") or {}).get("version", "?")}


def refresh_loop():
    while True:
        try: _cache.update(at=time.time(), data=build())
        except Exception as e: _cache.update(at=time.time(), data={"error": type(e).__name__})   # never put the exception text in output: it can hold URLs
        time.sleep(15)


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = _cache["data"] if self.path.startswith("/status") else {"ok": True} if self.path.startswith("/health") else None
        if body is None: self.send_error(404); return
        data = json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def log_message(self, *a): pass


if __name__ == "__main__":
    threading.Thread(target=refresh_loop, daemon=True).start()
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
