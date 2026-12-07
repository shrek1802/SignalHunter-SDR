import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import subprocess, sys, tempfile, time, unittest
from pathlib import Path
from receiver import launch

class ReceiverTests(unittest.TestCase):
    def test_lease_until_child_exit_and_spawn_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p=launch([sys.executable,'-c','import time;time.sleep(20)'],d)
            try:
                with tempfile.TemporaryDirectory() as other:
                    with self.assertRaisesRegex(RuntimeError,'owned'):launch([sys.executable,'-c','pass'],other)
            finally:p.terminate();p.wait(timeout=3)
            with self.assertRaises(FileNotFoundError):launch(['/missing-decoder'],d)
            p=launch([sys.executable,'-c','pass'],d);self.assertEqual(p.wait(timeout=3),0)
    def test_cross_process_and_parent_crash(self):
        with tempfile.TemporaryDirectory() as d:
            # The parent drops its copy while the SDR child inherits its lease.
            p=launch([sys.executable,'-c','import time;time.sleep(20)'],d)
            try:
                p.lease.close()
                with self.assertRaises(RuntimeError):launch([sys.executable,'-c','pass'],d)
            finally:p.terminate();p.wait(timeout=3)
            p=launch([sys.executable,'-c','pass'],d);p.wait(timeout=3)
