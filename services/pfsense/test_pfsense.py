"""Test against a mock pfSense REST API v2 (shapes taken from the real package's answers, invented values). Run: python3 services/pfsense/test_pfsense.py"""
import importlib.util, json, os, threading, time, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

SYS = {"cpu_usage": 7.5, "mem_usage": 31.2, "temp_c": 48.0, "uptime": "15 Days 0 Hours 3 Minutes 20 Seconds"}
GWS = [{"name": "WAN_DHCP", "status": "online", "delay": "8.4ms", "loss": "0.0%", "stddev": "1.2ms", "monitorip": "198.51.100.1"},
       {"name": "WAN2_DHCP", "status": "online", "delay": "141.0ms", "loss": "6.0%", "stddev": "22.5ms", "monitorip": "203.0.113.1"},
       {"name": "WAN3", "status": "down", "delay": "0.0ms", "loss": "100.0%", "stddev": "0.0ms", "monitorip": "192.0.2.1"}]
SEEN, MODE = [], {"deny": False}


class Mock(BaseHTTPRequestHandler):
    def do_GET(self):
        SEEN.append((self.path, self.headers.get("X-API-Key")))
        if MODE["deny"]: self.send_response(401); self.send_header("Content-Length", "0"); self.end_headers(); return
        d = SYS if "status/system" in self.path else GWS if "status/gateways" in self.path else {"version": "2.7.2-RELEASE"}
        b = json.dumps({"code": 200, "status": "ok", "data": d}).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass


srv = HTTPServer(("127.0.0.1", 0), Mock); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(PFSENSE_URL="http://127.0.0.1:%d" % srv.server_port, PFSENSE_API_KEY="not-a-real-key")
spec = importlib.util.spec_from_file_location("pf", os.path.join(os.path.dirname(__file__), "pfsense-status.py")); pf = importlib.util.module_from_spec(spec); spec.loader.exec_module(pf)


class T(unittest.TestCase):
    def test_build(self):
        r = pf.build()
        self.assertEqual(r["gws"], "U,WAN_DHCP,8.4,0.0,1.2,198.51.100.1;W,WAN2_DHCP,141.0,6.0,22.5,203.0.113.1;D,WAN3,0.0,100.0,0.0,192.0.2.1")
        self.assertEqual((r["gw_total"], r["gw_up"], r["cpu"], r["mem"], r["temp"], r["uptime_s"]), (3, 2, 7.5, 31.2, 48, 1296200))
        self.assertTrue(all(k == "not-a-real-key" for _, k in SEEN))

    def test_rejected_key_pauses_calls(self):
        MODE["deny"] = True; SEEN.clear()
        with self.assertRaises(Exception): pf.build()
        self.assertEqual(pf.build(), {"error": "key rejected, paused 10 min"}); self.assertEqual(len(SEEN), 1)   # second call made no request


if __name__ == "__main__": unittest.main()
