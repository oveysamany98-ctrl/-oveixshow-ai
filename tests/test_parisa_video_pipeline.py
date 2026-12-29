import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import soundfile as sf
except ImportError:
    np = None
    sf = None

from parisa_video_pipeline import compose_parisa_narration


@unittest.skipIf(np is None or sf is None, "numpy and soundfile are installed in the dedicated TTS test workflow")
class ParisaVideoPipelineTests(unittest.TestCase):
    def test_composes_intro_logo_silence_and_main_in_exact_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            intro = np.full(12000, 0.1, dtype=np.float32)
            main = np.full(6000, 0.2, dtype=np.float32)
            sf.write(root / "intro.wav", intro, 24000, subtype="PCM_16")
            sf.write(root / "main.wav", main, 24000, subtype="PCM_16")
            result = compose_parisa_narration(
                root / "intro.wav", root / "main.wav", 1.0, root / "composite.wav"
            )
            audio, rate = sf.read(root / "composite.wav", dtype="float32")
            self.assertEqual(rate, 24000)
            self.assertEqual(len(audio), 24000 + round(8.04 * 24000) + 6000)
            self.assertGreater(float(np.max(np.abs(audio[:24000]))), 0.05)
            self.assertLess(float(np.max(np.abs(audio[24000:24000 + round(8.04 * 24000)]))), 1e-5)
            self.assertGreater(float(np.max(np.abs(audio[-6000:]))), 0.1)
            self.assertAlmostEqual(result["logo_silence_seconds"], 8.04, places=2)

    def test_rejects_intro_longer_than_selected_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sf.write(root / "intro.wav", np.ones(40000, dtype=np.float32) * 0.1, 24000)
            sf.write(root / "main.wav", np.ones(12000, dtype=np.float32) * 0.1, 24000)
            with self.assertRaisesRegex(ValueError, "longer than the selected"):
                compose_parisa_narration(
                    root / "intro.wav", root / "main.wav", 1.0, root / "out.wav"
                )


if __name__ == "__main__":
    unittest.main()
