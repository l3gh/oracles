import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from engine import resources
from trial import Replay, build_sample, first_difference


class TrialTests(unittest.TestCase):
    def test_bundled_sample_can_be_opened_for_replay(self):
        playback_device = {'hostapi': 0, 'max_output_channels': 2,
                           'name': 'CABLE Input (VB-Audio Virtual Cable)'}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sample.wav'
            build_sample(resources() / 'samples', path)
            with patch('sounddevice.query_devices', return_value=[playback_device]):
                replay = Replay(path, 'CABLE Output (VB-Audio Virtual Cable)')
            self.assertEqual(replay.path, str(path))

    def test_first_difference_reports_extra_missing_and_wrong_oracles(self):
        expected = ['1', '2', '3']
        self.assertIsNone(first_difference(expected, expected))
        for observed, position, want, got in [
            (['1', '2', '6', '3'], 3, '3', '6'),
            (['1', '2', '3', '6'], 4, None, '6'),
            (['1', '2'], 3, '3', None),
        ]:
            with self.subTest(observed=observed):
                self.assertEqual(first_difference(expected, observed),
                                 {'position': position, 'expected': want, 'observed': got})
