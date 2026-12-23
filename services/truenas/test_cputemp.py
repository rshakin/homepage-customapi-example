"""Unit test of the cpu_temp() gotcha with invented reporting rows. Run: python3 services/truenas/test_cputemp.py"""
import importlib.util, os, unittest

spec = importlib.util.spec_from_file_location("tn", os.path.join(os.path.dirname(__file__), "truenas-status.py")); tn = importlib.util.module_from_spec(spec); spec.loader.exec_module(tn)
LEG = ["time", "cpu"]
def rep(*rows): return [{"name": "cputemp", "legend": LEG, "data": [list(r) for r in rows]}]


class T(unittest.TestCase):
    def setUp(self): tn._last_temp.update(at=0, val=None)

    def test_zero_rows_are_ignored_and_real_rows_averaged(self):
        self.assertEqual(tn.cpu_temp(rep((1, 46), (2, 48), (3, 0)), now=100), 47.0)       # the newest row is all zeros: dropped, not averaged in

    def test_all_zero_window_keeps_last_good_value(self):
        tn.cpu_temp(rep((1, 50)), now=100)
        self.assertEqual(tn.cpu_temp(rep((2, 0), (3, 0)), now=130), 50.0)                   # gap: still the last good value
        self.assertEqual(tn.cpu_temp(rep((2, None)), now=200), 50.0)

    def test_gap_longer_than_5_minutes_gives_none(self):
        tn.cpu_temp(rep((1, 50)), now=100)
        self.assertIsNone(tn.cpu_temp(rep((2, 0)), now=100 + 301))

    def test_absurd_values_are_ignored(self):
        self.assertIsNone(tn.cpu_temp(rep((1, 0.0), (2, 300)), now=100))

    def test_drive_rows(self):
        rows = tn.drive_rows([{"name": "sda", "type": "HDD", "size": 8001563222016}, {"name": "nvme0n1", "type": "SSD", "size": 500107862016}, {"name": "sdb", "type": "HDD", "size": 1}], {"sda": 52, "nvme0n1": 36})
        self.assertEqual(rows, ["U,nvme0n1,36,500,0", "W,sda,52,8002,0", "D,sdb,-1,0,0"])


if __name__ == "__main__": unittest.main()
