"""The detector must stay identical to the Forex repository (release 2.0.0): CI fails if a detector file changes."""

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_detector.py"


class DetectorFingerprintTests(unittest.TestCase):
    def test_detector_files_match_recorded_hashes(self):
        spec = importlib.util.spec_from_file_location("verify_detector", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.main([]), 0, "detector code changed: see the output above (scripts/verify_detector.py)")


if __name__ == "__main__":
    unittest.main()
