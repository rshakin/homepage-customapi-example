"""Test with a fake `nvidia-smi` shell script that prints canned CSV (no GPU needed). Run: python3 services/nvidia-smi/test_nvidia.py"""
import importlib.util, os, stat, tempfile, unittest

d = tempfile.mkdtemp(); fake = os.path.join(d, "nvidia-smi")
open(fake, "w").write('#!/bin/sh\n[ "$1" = "--query-gpu=name,temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw,fan.speed" ] || exit 3\n'
                      'echo "Example GPU 24GB, 63, 41, 5120, 24576, 187.35, 55"\necho "Second GPU, 84, 99, 100, 8192, [N/A], [N/A]"\n')
os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR); os.environ["NVIDIA_SMI"] = fake
spec = importlib.util.spec_from_file_location("ns", os.path.join(os.path.dirname(__file__), "nvidia-smi-status.py")); ns = importlib.util.module_from_spec(spec); spec.loader.exec_module(ns)


class T(unittest.TestCase):
    def test_build(self):
        r = ns.build()
        self.assertEqual(r["gpus"], "U,Example GPU 24GB,63,41,5120,24576,187,55;W,Second GPU,84,99,100,8192,-1,-1")   # hot GPU is W, [N/A] is -1
        self.assertEqual((r["count"], r["temp"], r["util"], r["mem_pct"], r["power"]), (2, 63, 41, 20.8, 187))


if __name__ == "__main__": unittest.main()
