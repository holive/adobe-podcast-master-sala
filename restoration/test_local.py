"""Offline checks for duration, overlap boundaries, silence and numerical stability."""
import tempfile
import unittest
from pathlib import Path
import numpy as np
import soundfile as sf

from restore import render
from .profile import AdaptiveEQ


class Identity:
    rate = 48000

    def __call__(self, samples):
        return samples


class StreamTests(unittest.TestCase):
    def test_custom_profile(self):
        eq = AdaptiveEQ()
        for length in (13, 48000, 196000):
            silence = np.zeros(length, dtype='f')
            self.assertTrue(np.array_equal(silence, eq(silence)))
            pulse = silence.copy()
            pulse[len(pulse) // 2] = .6
            result = eq(pulse)
            self.assertEqual(result.shape, pulse.shape)
            self.assertTrue(np.isfinite(result).all())
            self.assertGreater(np.max(np.abs(result)), .01)

    def test_overlap(self):
        # Deterministic ramps expose missing or repeated samples at chunk edges.
        for excess in (0, 1, 480, 48000, 99000):
            n = 2 * 8 * Identity.rate + excess
            original = np.linspace(-.75, .75, n, dtype='f')
            for method in ('profile', 'resemble'):
                with self.subTest(excess=excess, method=method), tempfile.TemporaryDirectory() as folder:
                    source, target = [Path(folder) / path for path in ('in.wav', 'out.wav')]
                    sf.write(source, original, Identity.rate, subtype='FLOAT')
                    render(source, target, Identity(), method)
                    restored, rate = sf.read(target)
                    self.assertEqual(rate, Identity.rate)
                    np.testing.assert_allclose(original, restored, rtol=0, atol=1e-7)

    def test_resampling(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = [Path(folder) / path for path in ('in.wav', 'out.wav')]
            n = 44100 * 9 + 13
            sf.write(source, np.zeros((n, 2)), 44100)
            render(source, target, Identity(), 'profile')
            self.assertEqual(sf.info(target).frames, round(n * 48000 / 44100))


    def test_ranges(self):
        from .distant import read_intervals, blend
        self.assertEqual(read_intervals(['1.5-2.5'], 3), [(1.5, 2.5)])
        with self.assertRaises(ValueError):
            read_intervals(['0-1.3', '1.2-1.9'], 2)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'patch.wav'
            sf.write(dest, np.zeros(144000, dtype='f'), 48000, subtype='FLOAT')
            with sf.SoundFile(dest, 'r+') as f:
                blend(f, np.full(48000, .5, dtype='f'), 48000, 96000)
            data, _ = sf.read(dest)
            self.assertTrue(np.all(data[:48001] == 0))
            self.assertTrue(np.all(data[95999:] == 0))
            self.assertEqual(data[72000], .5)


if __name__ == '__main__':
    unittest.main()
