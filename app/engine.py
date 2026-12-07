"""Adapter for the supplied detector. No console or terminal interaction."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from loopback import PlaybackDevice, playback_devices


def resources():
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1])) / 'original'


def input_devices():
    import sounddevice as sd
    # Legacy detector uses PortAudio host API 0 (MME), with global device IDs.
    devices = sd.query_devices()
    return ([(device, f'{device.name} (playback)') for device in playback_devices()] +
            [(i, d['name']) for i, d in enumerate(devices)
             if d['hostapi'] == 0 and d['max_input_channels'] > 0])


class Engine:
    def __init__(self, source=None):
        self.source = Path(source) if source else resources()
        self.process = None
        self.folder = None
        self.log = None

    def start(self, encounter, device):
        if encounter not in ('templar', 'atheon'):
            raise ValueError('Choose Templar or Atheon.')
        playback = isinstance(device, PlaybackDevice)
        if not playback and (not isinstance(device, int) or device < 0):
            raise ValueError('Choose an audio input.')
        if self.process is not None:
            raise RuntimeError('Stop the current session first.')
        if not playback and not (self.source / 'prophet.exe').is_file():
            raise FileNotFoundError('The bundled audio detector is missing.')
        self.folder = Path(tempfile.mkdtemp(prefix='oracles-'))
        try:
            if playback:
                command = [sys.executable]
                if not getattr(sys, 'frozen', False):
                    command.append(str(Path(__file__).with_name('main.py').resolve()))
                command.extend(['--playback-detector', str(self.source.resolve()),
                                encounter, str(device.index), device.name])
            else:
                shutil.copytree(self.source / 'samples', self.folder / 'samples')
                for name in ('templar.json', 'atheon.json'):
                    shutil.copy2(self.source / name, self.folder / name)
                (self.folder / 'device.txt').write_text(str(device), encoding='ascii')
                command = [str(self.source / 'prophet.exe')]
            self.log = open(self.folder / 'detector.log', 'w+b')
            # A frozen parent must not pass its PyInstaller extraction identity
            # to this independently frozen legacy application.
            env = None if playback else {k: v for k, v in os.environ.items()
                                         if not k.startswith('_PYI') and k != '_MEIPASS2'}
            self.process = subprocess.Popen(
                command, cwd=self.folder, stdin=subprocess.DEVNULL if playback else subprocess.PIPE,
                stdout=self.log, stderr=self.log,
                creationflags=subprocess.CREATE_NO_WINDOW, env=env)
            if not playback:
                self.process.stdin.write((encounter + '\n').encode('ascii'))
                self.process.stdin.close()
        except Exception:
            self.stop()
            raise

    def raw_sequence(self):
        if self.folder is None:
            return None
        try:
            return (self.folder / 'sequence.txt').read_text().strip()
        except (OSError, UnicodeError):
            return None

    @staticmethod
    def parse_sequence(text):
        parts = text.split('-') if text else []
        return parts if all(p in '1234567' and len(p) == 1 for p in parts) else []

    def sequence(self):
        return self.parse_sequence(self.raw_sequence())

    def error(self):
        if self.folder is None:
            return ''
        try:
            return (self.folder / 'detector.log').read_text(errors='replace')[-4000:]
        except OSError:
            return ''

    def stop(self, diagnostics=None):
        pid = self.process.pid if self.process is not None else None
        if self.process is not None:
            # The legacy one-file executable has a bootloader AND child process.
            if self.process.poll() is None:
                subprocess.run(['taskkill', '/PID', str(self.process.pid), '/T', '/F'],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            self.process.wait(timeout=10)
            self.process = None
        if self.log:
            self.log.close()
            self.log = None
        if self.folder:
            try:
                if diagnostics is not None and pid is not None:
                    shutil.copyfile(self.folder / 'detector.log', diagnostics / f'detector-{pid}.log')
            finally:
                shutil.rmtree(self.folder, ignore_errors=True)
                self.folder = None
