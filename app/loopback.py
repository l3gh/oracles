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


CHIME = round(0.85 * RATE)
SEPARATION = RATE // 2
MATCH = 0.3


def chime_band(samples):
    """Keep the overtones that stand out from game rumble and hiss."""
    from scipy.signal import butter, sosfilt

    return sosfilt(butter(2, (1000, 3000), 'bandpass', fs=RATE, output='sos'), samples)


def reference_notes(source, names):
    """Return each note's opening as a unit-energy template."""
    notes = {}
    for note in names:
        with wave.open(str(source / 'samples' / f'{note}.wav'), 'rb') as sample:
            samples = mono_at_detector_rate(sample.readframes(sample.getnframes()),
                                            sample.getnchannels(), sample.getframerate())
        samples = chime_band(samples)[:CHIME]
        notes[note] = samples / (samples @ samples) ** 0.5
    return notes


def detect_notes(samples, references):
    """Name the chimes that start in samples[SEPARATION:-(CHIME + SEPARATION)].

    Chimes share overtones, so one played note also resembles its neighbors.
    Scores are normalized for volume and only the best match around an onset counts.
    """
    import numpy as np
    from scipy.ndimage import maximum_filter1d
    from scipy.signal import correlate

    samples = chime_band(samples)
    energy = np.concatenate(([0], np.cumsum(samples ** 2)))
    level = np.sqrt(np.maximum(energy[CHIME:] - energy[:-CHIME], 1))
    scores = np.array([correlate(samples, reference, mode='valid')
                       for reference in references.values()]) / level
    best = scores.max(axis=0)
    onsets = np.flatnonzero((best >= MATCH)
                            & (best == maximum_filter1d(best, 2 * SEPARATION + 1)))
    onsets = onsets[(onsets >= SEPARATION) & (onsets < best.size - SEPARATION)]
    names = list(references)
    return [names[i] for i in scores[:, onsets].argmax(axis=0)]


def capture(source, encounter, index, name):
    import numpy as np
    import pyaudiowpatch as audio

    mapping = json.loads((source / f'{encounter}.json').read_text())
    references = reference_notes(source, mapping)
    timeout = 16 if encounter == 'templar' else 10
    samples, order = np.zeros(SEPARATION), []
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
                samples = np.concatenate((samples, mono_at_detector_rate(data, channels, rate)))
                checked = samples.size - CHIME + 1 - 2 * SEPARATION
                if checked <= 0:
                    continue
                detected = detect_notes(samples, references)
                samples = samples[checked:]
                if monotonic() - last_note >= timeout:
                    order = []
                new_order = list(dict.fromkeys(order + detected))
                if len(new_order) > len(order):
                    longest = max(longest, len(new_order))
                    last_note = monotonic()
                order = new_order
                if order and len(order) >= longest:
                    destination.write_text('-'.join(str(mapping[note]) for note in order))
