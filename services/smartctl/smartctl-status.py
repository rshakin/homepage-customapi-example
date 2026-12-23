#!/usr/bin/env python3
"""Drive temperatures and health from smartmontools (stdlib only). Read-only: only `smartctl --scan` and `smartctl -j -H -A -n standby DEV` are run.

GET /status -> flat JSON:
  drives   "state,name,temp_c,size_gb,power_on_hours;..."   state U ok, W warm (>= WARM_C) or SMART failing, D unknown/standby/no answer
  count, hottest, failing
The text format is exactly what the "Drives" block of this repo's custom.js draws as coloured squares.
Env: SMARTCTL (default smartctl), WARM_C (default 50), SKIP (comma list of device names to ignore, e.g. "sr0"), HOST, PORT.
`-n standby` keeps sleeping disks asleep (smartctl exits 2 and the drive is shown as D with temp -1 instead of spinning it up).
"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # statuslib.py: next to this file once installed, one folder up in the repo
from statuslib import serve

SMART = os.environ.get("SMARTCTL", "smartctl"); WARM = float(os.environ.get("WARM_C", "50")); SKIP = set(filter(None, os.environ.get("SKIP", "").split(",")))


def run(args):
    # smartctl's exit code is a bit mask (bit 0 command line, 1 open failed/standby, 2 SMART command failed, 3 disk failing ...): the JSON is still valid, so do not use check=True
    p = subprocess.run([SMART, "-j"] + args, capture_output=True, text=True, timeout=30)
    try: return json.loads(p.stdout or "{}")
    except ValueError: return {}


def drive_row(name, j):
    temp = (j.get("temperature") or {}).get("current")
    passed = (j.get("smart_status") or {}).get("passed")
    size = round((j.get("user_capacity") or {}).get("bytes", 0) / 1e9) or round((j.get("nvme_total_capacity") or 0) / 1e9)
    hours = (j.get("power_on_time") or {}).get("hours", -1)
    if not isinstance(temp, (int, float)) or temp <= 0: state, temp = "D", -1               # asleep, USB bridge without SMART, or no answer
    else: state = "W" if (temp >= WARM or passed is False) else "U"
    return state, name, int(temp), size, hours


def build():
    devs = [d["name"] for d in (run(["--scan"]).get("devices") or []) if d.get("name", "").split("/")[-1] not in SKIP]
    rows = [drive_row(n.split("/")[-1], run(["-H", "-A", "-n", "standby", n])) for n in devs]
    temps = [r[2] for r in rows if r[2] > 0]
    return {"drives": ";".join("%s,%s,%d,%d,%s" % r for r in rows), "count": len(rows), "hottest": max(temps or [-1]), "failing": sum(1 for r in rows if r[0] == "W" and r[2] < WARM)}


if __name__ == "__main__":
    serve(build, 8705, interval=60)
