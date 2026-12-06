"""Local trial diagnostics and WAV playback through the detector's audio route."""
import json
import os
import wave
from itertools import zip_longest
from pathlib import Path
from queue import Empty, SimpleQueue
from tempfile import mkdtemp
from threading import Event, Thread
from time import monotonic
from loopback import PlaybackDevice


def build_sample(source, destination):
    with wave.open(str(destination), 'wb') as output:
        output.setparams((2, 2, 48000, 0, 'NONE', 'not compressed'))
        for index, note in enumerate('AFD'):
            if index:
                output.writeframes(bytes(48000))
            with wave.open(str(source / f'{note}.wav'), 'rb') as sample:
                output.writeframes(sample.readframes(sample.getnframes()))


def first_difference(expected, actual):
    for position, (want, got) in enumerate(zip_longest(expected, actual), start=1):
        if want != got:
            return {'position': position, 'expected': want, 'observed': got}
    return None


class Trial:
    def __init__(self, encounter, device, recording=None):
        parent = Path(os.environ['LOCALAPPDATA']) / 'ORACLES' / 'trials'
        parent.mkdir(parents=True, exist_ok=True)
        self.folder = Path(mkdtemp(prefix='trial-', dir=parent))
        self.started = monotonic()
        self.events = self.folder / 'events.jsonl'
        self.record('trial_started', encounter=encounter, device=device,
                    recording=Path(recording).name if recording else None)

    def record(self, event, *, at=None, **details):
        elapsed = (monotonic() if at is None else at) - self.started
        line = {'elapsed_s': round(elapsed, 3), 'event': event, **details}
        with self.events.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(line) + '\n')


class Replay:
    def __init__(self, path, input_name, device=None):
        import sounddevice as audio

        self.settings = None
        if isinstance(device, PlaybackDevice):
            wasapi_devices = next(api['devices'] for api in audio.query_hostapis()
                                  if api['name'] == 'Windows WASAPI')
            outputs = [i for i in wasapi_devices
                       if audio.query_devices(i)['name'] == device.name
                       and audio.query_devices(i)['max_output_channels']]
            self.settings = audio.WasapiSettings(auto_convert=True)
            self.output_name = device.name
        elif input_name.startswith('CABLE Output'):
            outputs = [index for index, endpoint in enumerate(audio.query_devices())
                       if endpoint['hostapi'] == 0 and endpoint['max_output_channels'] >= 2
                       and endpoint['name'].startswith('CABLE Input (')]
            self.output_name = 'VB-CABLE'
        else:
            raise ValueError('Select a playback device or CABLE Output for WAV replay.')
        if len(outputs) != 1:
            raise ValueError(f'Could not identify a single playback endpoint for {self.output_name}.')
        self.device = outputs[0]
        self.path = str(path)
        with wave.open(self.path, 'rb') as source:
            if source.getsampwidth() != 2 or source.getnchannels() not in (1, 2):
                raise ValueError('Choose a mono or stereo 16-bit PCM WAV file.')
            if not source.getnframes():
                raise ValueError('The WAV file is empty.')
        self.cancel = Event()
        self.events = SimpleQueue()
        self.thread = Thread(target=self._play, daemon=True)

    def _emit(self, event, **details):
        self.events.put((event, monotonic(), details))

    def _play(self):
        import sounddevice as audio

        try:
            if self.cancel.wait(6):
                return
            with wave.open(self.path, 'rb') as source:
                rate = source.getframerate()
                channels = source.getnchannels()
                with audio.RawOutputStream(device=self.device, samplerate=rate,
                                           channels=channels, dtype='int16',
                                           extra_settings=self.settings) as output:
                    self._emit('playback_started', output_device=self.device, sample_rate=rate,
                               channels=channels, duration_s=source.getnframes() / rate)
                    underflows = 0
                    while not self.cancel.is_set():
                        block = source.readframes(rate // 10 or 1)
                        if not block:
                            break
                        underflows += output.write(block)
            if not self.cancel.is_set():
                self._emit('playback_finished', underflows=underflows)
                if not self.cancel.wait(5):
                    self._emit('replay_finished')
        except Exception as exc:
            self._emit('playback_failed', error=str(exc))

    def pending(self):
        while True:
            try:
                yield self.events.get_nowait()
            except Empty:
                return
