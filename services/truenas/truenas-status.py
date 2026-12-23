#!/usr/bin/env python3
"""TrueNAS status endpoint for Homepage. UNTESTED SKETCH for the API calls (see docs/endpoints/truenas.md); the cpu_temp() logic is unit-tested.

Needs ONE third-party package: `pip install websockets` (the TrueNAS API is JSON-RPC 2.0 over a WebSocket; the old REST API is removed in 26.04).
Uses a READ-ONLY user's API key and only query methods. TrueNAS revokes an API key that is ever used over plain HTTP: use wss:// only.
GET /status -> flat JSON:
  drives   "state,name,temp_c,size_gb,0;..."   state U ok, W hot (>= WARM_C), D no temperature   (last field is a placeholder: no power-on hours in this API)
  pool, pool_status, pool_used_pct, cpu (percent), cpu_temp (C or null), alerts (warnings and above), version
Env: TRUENAS_URL (default wss://truenas.example.lan/api/current), TRUENAS_API_KEY, TRUENAS_VERIFY_TLS=0 (lab: self-signed certificate), WARM_C, HOST, PORT.
"""
import json, os, ssl, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # statuslib.py: next to this file once installed, one folder up in the repo
from statuslib import serve

URL = os.environ.get("TRUENAS_URL", "wss://truenas.example.lan/api/current"); KEY = os.environ.get("TRUENAS_API_KEY", "")
WARM = float(os.environ.get("WARM_C", "50")); _last_temp = {"at": 0, "val": None}


def cpu_temp(rep, now=None):
    """CPU package temperature in C from reporting.get_data rows, or None.
    GOTCHA: do not trust the API's own aggregations.mean for this graph. The query window ends at "now" and the newest row (the second
    still being written) is all zeros; that makes the aggregation return nothing on about every other refresh (a tile then shows -1 or 0 C).
    So: average the real samples yourself, ignore zero/null/absurd rows (keep 1..125 C), and keep the last good value for 5 minutes so a
    gap never shows as a fake number. After 5 minutes without a real sample the answer is None (the tile should show "-")."""
    now = time.time() if now is None else now
    for g in rep:
        if g.get("name") != "cputemp": continue
        leg = g.get("legend") or []
        col = leg.index("cpu") if "cpu" in leg else -1
        vals = [r[col] for r in (g.get("data") or []) if col > 0 and len(r) > col and isinstance(r[col], (int, float)) and 1 <= r[col] <= 125]
        if vals: _last_temp.update(at=now, val=sum(vals) / len(vals))
    return _last_temp["val"] if _last_temp["val"] is not None and now - _last_temp["at"] < 300 else None


def drive_rows(disks, temps):
    rows = []
    for d in sorted(disks, key=lambda d: (d.get("type") != "SSD", d["name"])):          # NVMe/SSD first
        t = temps.get(d["name"])
        state = "D" if not isinstance(t, (int, float)) else "W" if t >= WARM else "U"
        rows.append("%s,%s,%d,%d,0" % (state, d["name"].replace(",", " "), t if isinstance(t, (int, float)) else -1, round((d.get("size") or 0) / 1e9)))
    return rows


def rpc_session():
    from websockets.sync.client import connect                      # imported here so the tests run without the package
    ctx = ssl.create_default_context()
    if os.environ.get("TRUENAS_VERIFY_TLS", "1") == "0": ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    ws = connect(URL, ssl=ctx, open_timeout=15, max_size=None); n = [0]

    def call(method, params=None):
        n[0] += 1; ws.send(json.dumps({"jsonrpc": "2.0", "id": n[0], "method": method, "params": params or []}))
        while True:
            r = json.loads(ws.recv())
            if r.get("id") == n[0]:
                if "error" in r: raise RuntimeError(method)           # do not print r["error"]: it can echo request details
                return r["result"]
    if call("auth.login_with_api_key", [KEY]) is not True: raise RuntimeError("login refused")
    return ws, call


def build():
    ws, call = rpc_session()
    try:
        pools, disks = call("pool.query"), call("disk.query")
        temps = call("disk.temperatures", [[], {}])
        now = int(time.time())
        rep = call("reporting.get_data", [[{"name": "cpu"}, {"name": "cputemp"}], {"start": now - 30, "end": now}])
        cpu = next(((g.get("aggregations") or {}).get("mean") or {} for g in rep if g.get("name") == "cpu"), {}).get("cpu")
        p = pools[0] if pools else {}
        alerts = [a for a in call("alert.list") if a.get("level") in ("WARNING", "ERROR", "CRITICAL", "ALERT", "EMERGENCY")]
        t = cpu_temp(rep)
        return {"drives": ";".join(drive_rows(disks, temps or {})), "pool": p.get("name", "-"), "pool_status": p.get("status", "?"),
                "pool_used_pct": round(100.0 * p.get("allocated", 0) / p["size"], 1) if p.get("size") else None, "cpu": round(cpu, 1) if cpu is not None else None,
                "cpu_temp": round(t) if t is not None else None, "alerts": len(alerts), "version": call("system.info").get("version", "?")}
    finally:
        ws.close()


if __name__ == "__main__":
    serve(build, 8702, interval=30)
