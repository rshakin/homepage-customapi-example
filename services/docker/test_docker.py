"""Test against a mock Docker Engine API on a unix socket. Run: python3 services/docker/test_docker.py"""
import importlib.util, json, os, socketserver, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler

CS = [{"Id": "a1", "Names": ["/web"], "State": "running", "Status": "Up 2 hours (healthy)"}, {"Id": "b2", "Names": ["/worker"], "State": "running", "Status": "Up 1 hour (unhealthy)"},
      {"Id": "c3", "Names": ["/backup"], "State": "exited", "Status": "Exited (0) 3 days ago"}]
N = {"n": 0}
def stats(total, system): return {"cpu_stats": {"cpu_usage": {"total_usage": total}, "system_cpu_usage": system, "online_cpus": 4}, "memory_stats": {"usage": 100 * 2**20, "stats": {"inactive_file": 36 * 2**20}}}
CALLS = []


class Mock(BaseHTTPRequestHandler):
    def do_GET(self):
        CALLS.append(self.path)
        if self.path.startswith("/containers/json"): d = CS
        elif "/stats" in self.path: N["n"] += 1; d = stats(1000 + 50 * N["n"], 10000 + 1000 * N["n"])
        else: d = {"Version": "27.3.1"}
        b = json.dumps(d).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass


class UServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer): daemon_threads = True
class Handler(Mock):
    def address_string(self): return "unix"


path = os.path.join(tempfile.mkdtemp(), "docker.sock"); srv = UServer(path, Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["DOCKER_SOCKET"] = path
spec = importlib.util.spec_from_file_location("ds", os.path.join(os.path.dirname(__file__), "docker-status.py")); ds = importlib.util.module_from_spec(spec); spec.loader.exec_module(ds)


class T(unittest.TestCase):
    def test_build(self):
        ds.build(); r = ds.build()                       # CPU needs two polls
        self.assertEqual(r["ctrs"], "D,backup,0.0,0;U,web,20.0,64;W,worker,20.0,64")     # sorted by name; cpu = 50/1000 * 4 cpus * 100 = 20 %; memory = 100 - 36 inactive_file MB = 64
        self.assertEqual((r["running"], r["total"], r["unhealthy"], r["version"]), (2, 3, 1, "27.3.1"))
        self.assertTrue(all(c.startswith(("/containers/", "/version")) for c in CALLS))


if __name__ == "__main__": unittest.main()
