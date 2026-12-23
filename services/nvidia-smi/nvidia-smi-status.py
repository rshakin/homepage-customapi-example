#!/usr/bin/env python3
"""NVIDIA GPU status endpoint for Homepage (stdlib only). Runs `nvidia-smi` (read-only query) on the machine that has the GPU.

GET /status -> flat JSON (first GPU in the top-level fields, all GPUs in "gpus"):
  gpus   "state,name,temp_c,util_pct,mem_used_mb,mem_total_mb,power_w,fan_pct;..."   state U ok, W hot (>= WARM_C), D query failed
  temp, util, mem_pct, power, fan, count
Env: NVIDIA_SMI (default nvidia-smi), WARM_C (default 80), HOST, PORT. No secrets are needed.
"""
import json, os, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SMI = os.environ.get("NVIDIA_SMI", "nvidia-smi"); WARM = float(os.environ.get("WARM_C", "80"))
HOST, PORT = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8704"))
FIELDS = "name,temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw,fan.speed"
_cache = {"data": {"error": "starting"}}


def num(s):
    try: return float(s)
    except (TypeError, ValueError): return -1.0      # "[N/A]" (no fan sensor, laptop GPUs ...) becomes -1, the JS shows "-"


def parse(csv_text):
    gpus = []
    for line in csv_text.strip().splitlines():
        f = [x.strip() for x in line.split(",")]
        if len(f) < 7: continue
        name, temp, util, used, total, power, fan = f[0].replace(";", " "), num(f[1]), num(f[2]), num(f[3]), num(f[4]), num(f[5]), num(f[6])
        gpus.append((("W" if temp >= WARM else "U"), name, temp, util, used, total, power, fan))
    return gpus


def build():
    out = subprocess.run([SMI, "--query-gpu=" + FIELDS, "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10, check=True).stdout
    g = parse(out)
    if not g: return {"gpus": "D,none,-1,-1,-1,-1,-1,-1", "count": 0}
    s, name, temp, util, used, total, power, fan = g[0]
    return {"gpus": ";".join("%s,%s,%d,%d,%d,%d,%.0f,%d" % x for x in g), "count": len(g), "temp": int(temp), "util": int(util),
            "mem_pct": round(100.0 * used / total, 1) if total > 0 else -1, "power": round(power), "fan": int(fan)}


def refresh_loop():
    while True:
        try: _cache["data"] = build()
        except Exception as e: _cache["data"] = {"error": type(e).__name__, "gpus": "D,unavailable,-1,-1,-1,-1,-1,-1"}
        time.sleep(5)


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
