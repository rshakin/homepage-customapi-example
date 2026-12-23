#!/usr/bin/env python3
"""Docker container status endpoint for Homepage (stdlib only). Read-only: GET /containers/json, GET /containers/<id>/stats, GET /version.

Talks to the Docker Engine API over the unix socket (DOCKER_SOCKET, default /var/run/docker.sock) OR over a read-only socket proxy
(DOCKER_URL=http://docker-proxy:2375). PREFER THE PROXY: access to the raw socket is root on the host, even for "just reading".
GET /status -> flat JSON:
  ctrs    "state,name,cpu_pct,mem_mb;..."   state U running (and healthy if it has a healthcheck), W unhealthy / restarting / paused, D stopped
  running, total, unhealthy, version
CPU % is computed between two polls (the stats call itself gives only counters).
"""
import http.client, json, os, socket, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # statuslib.py: next to this file once installed, one folder up in the repo
from statuslib import clean, serve

SOCK = os.environ.get("DOCKER_SOCKET", "/var/run/docker.sock"); URL = os.environ.get("DOCKER_URL", "")
_prev = {}


class UnixConn(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); self.sock.settimeout(15); self.sock.connect(SOCK)


def get(path):
    if URL:
        u = urllib.parse.urlparse(URL); c = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=15)
    else:
        c = UnixConn("localhost")
    c.request("GET", path); r = c.getresponse(); body = r.read(); c.close()
    if r.status != 200: raise RuntimeError("HTTP %d" % r.status)
    return json.loads(body)


def cpu_pct(cid, st):
    cpu, sysc = st["cpu_stats"]["cpu_usage"]["total_usage"], st["cpu_stats"].get("system_cpu_usage", 0)
    n = st["cpu_stats"].get("online_cpus") or len(st["cpu_stats"]["cpu_usage"].get("percpu_usage") or [1])
    p = _prev.get(cid); _prev[cid] = (cpu, sysc)
    if not p or sysc <= p[1]: return 0.0
    return max(0.0, 100.0 * (cpu - p[0]) / (sysc - p[1]) * n)


def mem_mb(st):
    m = st.get("memory_stats") or {}; s = m.get("stats") or {}
    return max(0, (m.get("usage") or 0) - (s.get("inactive_file") or s.get("cache") or 0)) // 2**20


def build():
    cs = get("/containers/json?all=1"); rows = []
    for c in sorted(cs, key=lambda c: c["Names"][0]):
        name, state, status = clean(c["Names"][0].lstrip("/")), c.get("State"), c.get("Status", "")
        if state == "running":
            st = get("/containers/%s/stats?stream=false&one-shot=true" % c["Id"])
            bad = "(unhealthy)" in status
            rows.append(("W" if bad else "U", name, cpu_pct(c["Id"], st), mem_mb(st)))
        else:
            rows.append(("W" if state in ("restarting", "paused") else "D", name, 0.0, 0))
    return {"ctrs": ";".join("%s,%s,%.1f,%d" % r for r in rows), "running": sum(1 for c in cs if c.get("State") == "running"), "total": len(cs),
            "unhealthy": sum(1 for r in rows if r[0] == "W"), "version": (get("/version") or {}).get("Version", "?")}


if __name__ == "__main__":
    serve(build, 8706, interval=10)
