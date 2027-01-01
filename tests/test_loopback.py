import json
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import loopback

SOURCE = Path(__file__).resolve().parents[1] / 'original'
RATE = 48000


def chime(note):
    with wave.open(str(SOURCE / 'samples' / f'{note}.wav'), 'rb') as sample:
        return np.frombuffer(sample.readframes(sample.getnframes()), '<i2').reshape(-1, 2).astype(float)


def mix(notes, start=6.0, gap=1.3, volume=1.0, noise=0.0):
    """Overlapping chimes at the recorded game spacing, over white noise."""
    audio = np.random.default_rng(1).normal(0, noise or 1e-9, (int((start + gap * len(notes) + 4) * RATE), 2))
    for i, note in enumerate(notes):
        samples = chime(note) * volume
        at = int((start + i * gap) * RATE)
        audio[at:at + len(samples)] += samples
    return np.clip(np.rint(audio), -32768, 32767).astype('<i2')


class FakePlayback:
    """Feeds capture() recorded samples and advances its clock with them."""

    def __init__(self, samples):
        self.samples, self.position = samples, 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def get_device_info_by_index(self, _index):
        return {'isLoopbackDevice': True, 'name': 'Test [Loopback]',
                'defaultSampleRate': RATE, 'maxInputChannels': 2}

    def open(self, **_):
        return self

    def is_active(self):
        return self.position < len(self.samples)

    def read(self, frames, **_):
        block = self.samples[self.position:self.position + frames]
        self.position += frames
        return block.tobytes()

    def clock(self):
        return self.position / RATE


def detected(samples, encounter='templar'):
    playback = FakePlayback(samples)
    start = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        try:
            with patch('pyaudiowpatch.PyAudio', return_value=playback), \
                    patch('loopback.monotonic', playback.clock), patch('builtins.print'):
                loopback.capture(SOURCE, encounter, 0, 'Test')
            output = Path('sequence.txt')
            return output.read_text() if output.exists() else ''
        finally:
            os.chdir(start)


def callouts(notes, encounter='templar'):
    mapping = json.loads((SOURCE / f'{encounter}.json').read_text())
    return '-'.join(str(mapping[note]) for note in notes)


class PlaybackDetectionTests(unittest.TestCase):
    def test_each_chime_alone_gives_only_its_own_oracle(self):
        for encounter, notes in [('templar', 'CDEFGAB'), ('atheon', 'CDEFGA')]:
            for note in notes:
                with self.subTest(encounter=encounter, note=note):
                    self.assertEqual(detected(mix(note), encounter), callouts(note, encounter))

    def test_orders_survive_volume_and_noise(self):
        for encounter, notes, volume, noise in [
            ('templar', 'AFD', 1, 0), ('templar', 'DGA', 0.001, 0), ('templar', 'GEABC', 0.05, 150),
            ('templar', 'BCADGEF', 1, 2000), ('atheon', 'AFD', 1, 0), ('atheon', 'GFC', 0.05, 150),
            ('templar', 'CFB', 0.05, 500),
        ]:
            with self.subTest(encounter=encounter, notes=notes, volume=volume):
                self.assertEqual(detected(mix(notes, volume=volume, noise=noise), encounter),
                                 callouts(notes, encounter))

    def test_silence_and_noise_give_no_oracles(self):
        for noise in (0, 1, 3000):
            with self.subTest(noise=noise):
                self.assertEqual(detected(mix('', start=20, noise=noise)), '')


if __name__ == '__main__':
    unittest.main()
