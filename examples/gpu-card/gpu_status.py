#!/usr/bin/env python3
"""gpu_status.py - a tiny read-only status service for the Homepage GPU card.

Python standard library only. It runs `nvidia-smi --query-gpu=... --format=csv` (and `--query-compute-apps=...`), turns the
answer into flat JSON and serves it:

    GET /gpu            first GPU            (GET /gpu?gpu=1 for the second one, and so on)
    GET /health         "ok"

Settings come from environment variables (all optional):

    HOST             address to listen on          default 127.0.0.1  (use 0.0.0.0 inside a container)
    PORT             port                          default 8701
    CACHE_SECONDS    reuse one nvidia-smi answer   default 2          (several browsers/widgets never hammer the driver)
    GPU_MASK_APPS    1 = show "process-1", "process-2" instead of real process names   default 0
    GPU_SMI_FIXTURE  path to a saved CSV answer, to try the card on a machine WITHOUT a GPU (see fixtures/)
    GPU_APPS_FIXTURE path to a saved apps CSV answer (optional, same idea)

It only reads. There is no write or control endpoint, and it never needs root.
"""
import csv
import io
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8701"))
CACHE_SECONDS = float(os.environ.get("CACHE_SECONDS", "2"))
MASK_APPS = os.environ.get("GPU_MASK_APPS", "0") == "1"
SMI_FIXTURE = os.environ.get("GPU_SMI_FIXTURE")
APPS_FIXTURE = os.environ.get("GPU_APPS_FIXTURE")

# (nvidia-smi query field, our JSON key). Run `nvidia-smi --help-query-gpu` for the full list on your driver.
# The ORDER matters: it is the column order of the CSV answer.
FIELDS = [
    ("index", "index"),
    ("uuid", "uuid"),                          # only used to match the apps list to the GPU; never put in the output
    ("name", "name"),
    ("utilization.gpu", "load"),               # %
    ("utilization.memory", "mem_busy"),        # % of time the memory bus was busy
    ("utilization.encoder", "enc"),            # % video encoder
    ("utilization.decoder", "dec"),            # % video decoder
    ("memory.used", "mem_used_mb"),            # MiB
    ("memory.total", "mem_total_mb"),          # MiB
    ("temperature.gpu", "temp"),               # degrees C
    ("temperature.memory", "mem_temp"),        # degrees C, many cards answer N/A
    ("power.draw", "power"),                   # W
    ("power.limit", "power_limit"),            # W
    ("fan.speed", "fan"),                      # % (nvidia-smi has no rpm)
    ("clocks.sm", "sm_mhz"),                   # MHz
    ("clocks.mem", "mem_mhz"),                 # MHz
    ("pstate", "pstate"),                      # P0 (busy) .. P8 (idle)
    ("driver_version", "driver"),
]
SMI_GPU = ["nvidia-smi", "--query-gpu=" + ",".join(f for f, _ in FIELDS), "--format=csv,noheader,nounits"]
SMI_APPS = ["nvidia-smi", "--query-compute-apps=gpu_uuid,pid,process_name,used_memory", "--format=csv,noheader,nounits"]

_cache = {"at": 0.0, "data": None}
_lock = threading.Lock()


def num(text):
    """'30.49' -> 30.49, '210' -> 210, 'N/A' / '[N/A]' / '[Not Supported]' -> None."""
    text = text.strip()
    try:
        value = float(text)
    except ValueError:
        return None
    return int(value) if value.is_integer() else round(value, 1)


def run(cmd, fixture):
    if fixture:
        with open(fixture, encoding="utf-8") as fh:
            return fh.read()
    return subprocess.run(cmd, capture_output=True, text=True, timeout=8, check=True).stdout


def rows(text):
    return [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), skipinitialspace=True) if r]


def clean(text):
    """The card packs everything into one text field, so keep our separators out of names."""
    for ch in "|;:":
        text = text.replace(ch, "_")
    return text.strip()


def read_all():
    apps_by_gpu = {}
    try:
        for n, r in enumerate(rows(run(SMI_APPS, APPS_FIXTURE))):
            if len(r) >= 4:
                name = os.path.basename(r[2]) or r[2]
                apps_by_gpu.setdefault(r[0], []).append({"name": name, "mb": num(r[3]) or 0})
    except (OSError, subprocess.SubprocessError):
        pass                                     # no apps list is not an error: the card just shows none
    gpus = []
    for r in rows(run(SMI_GPU, SMI_FIXTURE)):
        if len(r) != len(FIELDS):
            continue
        g = {key: r[i] for i, (_, key) in enumerate(FIELDS)}
        uuid = g.pop("uuid")
        for key in ("load", "mem_busy", "enc", "dec", "mem_used_mb", "mem_total_mb", "temp", "mem_temp", "power",
                    "power_limit", "fan", "sm_mhz", "mem_mhz"):
            g[key] = num(g[key])
        g["index"] = int(g["index"])
        g["pstate"] = g["pstate"] if g["pstate"].startswith("P") else None
        apps = sorted(apps_by_gpu.get(uuid, []), key=lambda a: -a["mb"])
        if MASK_APPS:
            apps = [{"name": "process-%d" % (i + 1), "mb": a["mb"]} for i, a in enumerate(apps)]
        g["apps"] = apps
        g["card"] = pack(g)
        gpus.append(g)
    return gpus


def pack(g):
    """One text field for the whole card (Homepage maps ONE field to ONE value box). Order = what custom.js reads:
    name|load|used|total|temp|vram temp|power|power limit|fan|core clock|memory clock|encoder|decoder|pstate|driver|app:MiB;app:MiB"""
    def f(v):
        return "" if v is None else str(v)
    parts = [clean(g["name"]), g["load"], g["mem_used_mb"], g["mem_total_mb"], g["temp"], g["mem_temp"], g["power"], g["power_limit"],
             g["fan"], g["sm_mhz"], g["mem_mhz"], g["enc"], g["dec"], g["pstate"], clean(g["driver"] or "")]
    apps = ";".join("%s:%s" % (clean(a["name"]), a["mb"]) for a in g["apps"])
    return "|".join(f(p) for p in parts) + "|" + apps


def snapshot():
    with _lock:
        if _cache["data"] is None or time.time() - _cache["at"] > CACHE_SECONDS:
            _cache["data"], _cache["at"] = read_all(), time.time()
        return _cache["data"]


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="application/json"):
        raw = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/health":
            return self.reply(200, "ok", "text/plain")
        if url.path != "/gpu":
            return self.reply(404, json.dumps({"error": "not found"}))
        try:
            want = int(parse_qs(url.query).get("gpu", ["0"])[0])
            gpus = snapshot()
        except ValueError:
            return self.reply(400, json.dumps({"error": "gpu must be a number"}))
        except (OSError, subprocess.SubprocessError) as exc:
            return self.reply(503, json.dumps({"error": "nvidia-smi failed: %s" % exc.__class__.__name__}))
        for g in gpus:
            if g["index"] == want:
                return self.reply(200, json.dumps(dict(g, gpus=len(gpus))))
        self.reply(404, json.dumps({"error": "no GPU with index %d" % want}))

    def log_message(self, *args):                # keep the journal quiet
        pass


if __name__ == "__main__":
    print("gpu_status listening on %s:%d" % (HOST, PORT), flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
