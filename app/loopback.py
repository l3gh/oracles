"""WASAPI playback capture and the GPLv3 upstream note detection algorithm."""
import json
import wave
from dataclasses import dataclass
from math import gcd
from pathlib import Path
from time import monotonic


@dataclass(frozen=True)
class PlaybackDevice:
    index: int
    name: str


def playback_devices():
    import pyaudiowpatch as audio

    with audio.PyAudio() as host:
        wasapi = host.get_host_api_info_by_type(audio.paWASAPI)
        default = wasapi['defaultOutputDevice']
        if default >= 0:
            default = host.get_default_wasapi_loopback()['index']
        devices = sorted(host.get_loopback_device_info_generator(),
                         key=lambda device: device['index'] != default)
    return [PlaybackDevice(device['index'], device['name'].removesuffix(' [Loopback]'))
            for device in devices]


RATE = 44100


def mono_at_detector_rate(data, channels, rate):
    import numpy as np
    from scipy.signal import resample_poly

    samples = np.frombuffer(data, dtype='<i2').reshape(-1, channels).mean(axis=1)
    divisor = gcd(rate, RATE)
    return resample_poly(samples, RATE // divisor, rate // divisor)


def reference_notes(source):
    notes = {}
    for note in 'CDEFGAB':
        with wave.open(str(source / 'samples' / f'{note}.wav'), 'rb') as sample:
            samples = mono_at_detector_rate(sample.readframes(sample.getnframes()),
                                            sample.getnchannels(), sample.getframerate())
        notes[note] = samples / samples.max()
    return notes


def detect_notes(samples, references):
    import numpy as np
    from scipy.signal import correlate

    peak = samples.max()
    if peak <= 0:
        return []
    samples = samples / peak
    times, notes = [], []
    for note, reference in references.items():
        hits = np.flatnonzero(correlate(samples, reference) >= 500)
        seconds = np.unique(hits // RATE)
        times.extend(seconds)
        notes.extend([note] * len(seconds))
    return [notes[i] for i in np.argsort(times)]


def capture(source, encounter, index, name):
    import numpy as np
    import pyaudiowpatch as audio

    references = reference_notes(source)
    mapping = json.loads((source / f'{encounter}.json').read_text())
    timeout = 16 if encounter == 'templar' else 10
    blocks, order = [], []
    longest = 0
    last_note = monotonic()
    destination = Path('sequence.txt')
    with audio.PyAudio() as host:
        device = host.get_device_info_by_index(index)
        if not device['isLoopbackDevice'] or device['name'] != name + ' [Loopback]':
            raise ValueError(f'Playback device changed. Refresh and select {name} again.')
        rate = int(device['defaultSampleRate'])
        channels = device['maxInputChannels']
        frames = rate // 2
        with host.open(format=audio.paInt16, channels=channels, rate=rate, input=True,
                       input_device_index=index, frames_per_buffer=frames) as stream:
            print(f'Listening to {name}', flush=True)
            while stream.is_active():
                data = stream.read(frames, exception_on_overflow=False)
                blocks.append(mono_at_detector_rate(data, channels, rate))
                if len(blocks) < 10:
                    continue
                detected = detect_notes(np.concatenate(blocks), references)
                new_order = list(dict.fromkeys(order + detected))
                if len(new_order) > len(order):
                    longest = max(longest, len(new_order))
                    last_note = monotonic()
                order = new_order
                if monotonic() - last_note >= timeout:
                    blocks, order = [], []
                elif order and len(order) >= longest:
                    destination.write_text('-'.join(str(mapping[note]) for note in order))
