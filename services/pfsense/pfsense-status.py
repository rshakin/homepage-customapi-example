#!/usr/bin/env python3
"""pfSense status endpoint for Homepage (stdlib only, GET only). Uses the community "pfSense REST API" package (pfrest, API v2).

Calls: GET /api/v2/status/system, GET /api/v2/status/gateways, GET /api/v2/system/version   (header X-API-Key). The JSON answers are {"code":200,"data":...}.
GET /status -> flat JSON:
  gws     "state,name,delay_ms,loss_pct,jitter_ms,monitor_ip;..."   state U online, W online but loss >= 5 % or delay >= 100 ms, D down / pending / not online
  cpu, mem, temp (percent, percent, C), uptime_s, version, gw_up, gw_total
If the API answers 401/403 this service stops calling for 10 minutes, so a wrong key can never trip pfSense's login protection.
Env: PFSENSE_URL (default https://pfsense.example.lan), PFSENSE_API_KEY, PFSENSE_VERIFY_TLS=0 (lab: pfSense has a self-signed certificate), HOST, PORT.
"""
import json, os, re, ssl, sys, time, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # statuslib.py: next to this file once installed, one folder up in the repo
from statuslib import clean, num, serve

BASE = os.environ.get("PFSENSE_URL", "https://pfsense.example.lan").rstrip("/"); KEY = os.environ.get("PFSENSE_API_KEY", "")
_ctx = ssl.create_default_context()
if os.environ.get("PFSENSE_VERIFY_TLS", "1") == "0": _ctx.check_hostname = False; _ctx.verify_mode = ssl.CERT_NONE
_state = {"blocked_until": 0}


def get(path):
    req = urllib.request.Request(BASE + path, headers={"X-API-Key": KEY})
    try:
        with urllib.request.urlopen(req, context=_ctx, timeout=20) as r: return json.loads(r.read().decode()).get("data")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403): _state["blocked_until"] = time.time() + 600
        raise


def gateway_row(g):
    status = str(g.get("status") or "unknown"); delay, loss, jitter = num(g.get("delay")), num(g.get("loss"), 0), num(g.get("stddev"))
    pending = "pending" in (str(g.get("delay")) + str(g.get("loss")) + str(g.get("substatus"))).lower()
    down = status != "online" or pending or loss >= 100
    return "%s,%s,%.1f,%.1f,%.1f,%s" % ("D" if down else "W" if loss >= 5 or delay >= 100 else "U", clean(g.get("name", "?")), delay, loss, jitter, clean(g.get("monitorip", "")))


def uptime_s(text):
    m = re.match(r"(\d+) Days? (\d+) Hours? (\d+) Minutes? (\d+) Seconds?", str(text))
    return int(m.group(1)) * 86400 + int(m.group(2)) * 3600 + int(m.group(3)) * 60 + int(m.group(4)) if m else -1


def build():
    if time.time() < _state["blocked_until"]: return {"error": "key rejected, paused 10 min"}
    sysd, gws = get("/api/v2/status/system") or {}, get("/api/v2/status/gateways") or []
    rows = [gateway_row(g) for g in gws]
    return {"gws": ";".join(rows), "gw_total": len(rows), "gw_up": sum(1 for r in rows if r[0] != "D"), "cpu": round(num(sysd.get("cpu_usage")), 1),
            "mem": round(num(sysd.get("mem_usage")), 1), "temp": int(num(sysd.get("temp_c"))), "uptime_s": uptime_s(sysd.get("uptime")),
            "version": clean((get("/api/v2/system/version") or {}).get("version", "?"))}


if __name__ == "__main__":
    serve(build, 8703, interval=10)
