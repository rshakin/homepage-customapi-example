"""Test with a fake `smartctl` (shell script printing canned JSON like the real tool). Run: python3 services/smartctl/test_smartctl.py"""
import importlib.util, os, stat, tempfile, unittest

d = tempfile.mkdtemp(); fake = os.path.join(d, "smartctl")
open(fake, "w").write('''#!/bin/sh
case "$*" in
 *--scan*) echo '{"devices":[{"name":"/dev/nvme0n1"},{"name":"/dev/sda"},{"name":"/dev/sdb"},{"name":"/dev/sdc"},{"name":"/dev/sr0"}]}' ;;
 *nvme0n1*) echo '{"temperature":{"current":38},"smart_status":{"passed":true},"nvme_total_capacity":500107862016,"power_on_time":{"hours":3100}}' ;;
 *sda*) echo '{"temperature":{"current":41},"smart_status":{"passed":true},"user_capacity":{"bytes":8001563222016},"power_on_time":{"hours":20100}}' ;;
 *sdb*) echo '{"temperature":{"current":44},"smart_status":{"passed":false},"user_capacity":{"bytes":8001563222016},"power_on_time":{"hours":20100}}'; exit 8 ;;
 *sdc*) echo '{"smartctl":{"exit_status":2}}'; exit 2 ;;
esac
''')
os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR); os.environ.update(SMARTCTL=fake, SKIP="sr0")
spec = importlib.util.spec_from_file_location("sm", os.path.join(os.path.dirname(__file__), "smartctl-status.py")); sm = importlib.util.module_from_spec(spec); spec.loader.exec_module(sm)


class T(unittest.TestCase):
    def test_build(self):
        r = sm.build()
        self.assertEqual(r["drives"], "U,nvme0n1,38,500,3100;U,sda,41,8002,20100;W,sdb,44,8002,20100;D,sdc,-1,0,-1")   # failing SMART = W even when cool, standby = D
        self.assertEqual((r["count"], r["hottest"], r["failing"]), (4, 44, 1))


if __name__ == "__main__": unittest.main()
