"""Test against a mock Proxmox API (stdlib http.server on localhost). Run: python3 services/proxmox/test_proxmox.py"""
import json, os, sys, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

RES = [{"type": "node", "node": "pve1", "status": "online"}, {"type": "node", "node": "pve2", "status": "offline"},
       {"type": "lxc", "vmid": 100, "name": "web", "node": "pve1", "status": "running", "cpu": 0.032, "mem": 851443712, "maxmem": 2147483648},
       {"type": "qemu", "vmid": 200, "name": "test,vm", "node": "pve2", "status": "stopped", "cpu": 0, "mem": 0, "maxmem": 4294967296},
       {"type": "storage", "storage": "local", "node": "pve1", "disk": 61, "maxdisk": 100}]
SEEN = {}


class Mock(BaseHTTPRequestHandler):
    def do_GET(self):
        SEEN["auth"] = self.headers.get("Authorization"); SEEN.setdefault("paths", []).append(self.path)
        data = {"data": RES if self.path.endswith("/cluster/resources") else {"version": "8.4.1"}}
        b = json.dumps(data).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass


srv = HTTPServer(("127.0.0.1", 0), Mock); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(PVE_URL="http://127.0.0.1:%d" % srv.server_port, PVE_TOKEN_ID="u@pve!t", PVE_TOKEN_SECRET="not-a-real-secret")
sys.path.insert(0, os.path.dirname(__file__)); import importlib.util
spec = importlib.util.spec_from_file_location("ps", os.path.join(os.path.dirname(__file__), "proxmox-status.py")); ps = importlib.util.module_from_spec(spec); spec.loader.exec_module(ps)


class T(unittest.TestCase):
    def test_build(self):
        d = ps.build()
        self.assertEqual(d["guests"], "U,web,100,pve1,3.2,812,2048,lxc;D,test vm,200,pve2,0.0,0,4096,qemu")   # comma in a name was cleaned
        self.assertEqual((d["running"], d["total"], d["nodes_online"], d["nodes_total"], d["storage_max_pct"]), (1, 2, 1, 2, 61.0))
        self.assertTrue(SEEN["auth"].startswith("PVEAPIToken=u@pve!t="))
        self.assertTrue(all(p.startswith("/api2/json/") for p in SEEN["paths"]))     # GET only, the two documented URLs


if __name__ == "__main__": unittest.main()
