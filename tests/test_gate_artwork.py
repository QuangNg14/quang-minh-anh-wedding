import hashlib
import unittest
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
APPROVED = ROOT / "scripts" / "artwork" / "approved-gate-top.png"


class GateArtwork(unittest.TestCase):
    def test_shipped_frame_matches_approved_painting(self):
        self.assertEqual(hashlib.sha256(APPROVED.read_bytes()).hexdigest(),
                         "257fb455a238bcc1d3d64b688234173a8e17bf54ba00f0db5fa8d731948325c5")
        with Image.open(APPROVED) as approved, Image.open(ROOT / "assets" / "art" / "frame.webp") as frame:
            self.assertEqual(frame.size, (1672, 938))
            for name, box in {
                "lettering": (796, 130, 856, 205),
                "flowers": (744, 95, 910, 237),
                "stone arch": (684, 237, 997, 306),
            }.items():
                with self.subTest(region=name):
                    left, top, right, bottom = box
                    # The gate-top origin in the shipped frame is (673.98, 51.50).
                    source_box = ((left - 673.98) * 1.77177, (top - 51.50) * 1.77149,
                                  (right - 673.98) * 1.77177, (bottom - 51.50) * 1.77149)
                    expected = approved.convert("RGB").resize((right - left, bottom - top),
                                                              Image.Resampling.LANCZOS, box=source_box)
                    actual = frame.crop(box)
                    self.assertEqual(actual.getchannel("A").getextrema(), (255, 255))
                    error = np.asarray(actual.convert("RGB"), dtype=np.int16) - np.asarray(expected)
                    self.assertLess(np.abs(error).mean(), 5.0)


if __name__ == "__main__":
    unittest.main()
