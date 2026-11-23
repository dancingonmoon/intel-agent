import tempfile
import unittest
from pathlib import Path

from intel import runlock


class RunLockTests(unittest.TestCase):
    def test_second_acquire_is_refused_until_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(runlock.acquire(tmp))
            self.assertFalse(runlock.acquire(tmp))
            runlock.release()
            self.assertTrue(runlock.acquire(tmp))
            runlock.release()
            self.assertTrue((Path(tmp) / "run.lock").exists())


if __name__ == "__main__":
    unittest.main()
