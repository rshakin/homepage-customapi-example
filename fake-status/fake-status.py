#!/usr/bin/env python3
"""Fake status service for the Homepage example. Python standard library only.

GET /status  -> one flat JSON object with invented, slowly wandering values (nothing here is real):
  drives  "state,name,temp_C,size_GB,power_on_hours;..."   state U = ok, W = warm, D = down
  cpu     percent      mem  percent      temp  degrees C
GET /health  -> {"ok": true}

Run:  python3 fake-status.py            (127.0.0.1:8700)   HOST=0.0.0.0 PORT=8700 python3 fake-status.py
"""
import json, os, random, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("HOST", "127.0.0.1"); PORT = int(os.environ.get("PORT", "8700"))
DRIVES = [["nvme0", 500, 3100, 36], ["nvme1", 1000, 5200, 41], ["sda", 8000, 20100, 44], ["sdb", 8000, 20100, 47], ["sdc", 8000, 18400, 49], ["sdd", 8000, 18400, 53]]
_state = {"cpu": 22.0, "mem": 41.0, "temp": [d[3] for d in DRIVES], "down": None, "until": 0}
_lock = threading.Lock()


def wander(x, lo, hi, step):
    return max(lo, min(hi, x + random.uniform(-step, step)))


def snapshot():
    with _lock:
        s = _state; s["cpu"] = wander(s["cpu"], 3, 95, 8); s["mem"] = wander(s["mem"], 20, 85, 2)
        s["temp"] = [wander(t, 30, 66, 2.5) for t in s["temp"]]
        if time.time() > s["until"]:          # now and then one drive pretends to be offline for a minute
            s["down"] = random.randrange(len(DRIVES)) if random.random() < 0.1 else None; s["until"] = time.time() + 60
        items = []
        for i, (name, size, hours, _) in enumerate(DRIVES):
            t = round(s["temp"][i]); st = "D" if s["down"] == i else "W" if t >= 55 else "U"
            items.append("%s,%s,%d,%d,%d" % (st, name, 0 if st == "D" else t, size, hours))
        return {"drives": ";".join(items), "cpu": round(s["cpu"], 1), "mem": round(s["mem"], 1), "temp": round(max(s["temp"]))}


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = snapshot() if self.path.startswith("/status") else {"ok": True} if self.path.startswith("/health") else None
        if body is None: self.send_error(404); return
        data = json.dumps(body).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def log_message(self, *a): pass


if __name__ == "__main__":
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
