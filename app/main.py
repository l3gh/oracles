import os
import sys
import time
import traceback
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk, messagebox
from PIL import Image, ImageTk
from engine import Engine, input_devices, resources
from loopback import PlaybackDevice, capture
from overlay import Overlay
from trial import Replay, Trial, build_sample, first_difference


class App:
    def __init__(self, root):
        self.root = root
        self.engine = Engine()
        self.started = 0
        self.overlay = None
        self.devices = []
        self.trial = None
        self.replay = None
        self.last_trial = None
        self.last_raw = None
        self.expected_sample = None
        root.title('Oracles')
        root.geometry('760x650')
        root.minsize(600, 520)
        root.configure(bg='#211e35')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background='#211e35')
        style.configure('TLabel', background='#211e35', foreground='#eee9f4', font=('Segoe UI', 11))
        style.configure('TButton', font=('Segoe UI', 11), padding=8)
        frame = ttk.Frame(root, padding=24)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='Oracles', font=('Segoe UI', 25, 'bold')).pack(anchor='w', pady=(0, 18))
        ttk.Label(frame, text='Encounter').pack(anchor='w')
        self.encounter = ttk.Combobox(frame, state='readonly', values=['Templar', 'Atheon'])
        self.encounter.set('Templar')
        self.encounter.pack(fill='x', pady=(4, 12))
        self.encounter.bind('<<ComboboxSelected>>', self.change_encounter)
        ttk.Label(frame, text='Game audio input').pack(anchor='w')
        row = ttk.Frame(frame)
        row.pack(fill='x', pady=(4, 8))
        self.device = ttk.Combobox(row, state='readonly')
        self.device.pack(side='left', fill='x', expand=True)
        self.refresh_button = ttk.Button(row, text='Refresh', command=self.refresh)
        self.refresh_button.pack(side='left', padx=(8, 0))
        ttk.Label(frame, text='Select your headphones or speakers to listen to their playback.',
                  wraplength=660).pack(anchor='w')
        actions = ttk.Frame(frame)
        actions.pack(fill='x', pady=16)
        self.start_button = ttk.Button(actions, text='Start listening', command=self.start)
        self.start_button.pack(side='left')
        self.stop_button = ttk.Button(actions, text='Stop', command=self.stop, state='disabled')
        self.stop_button.pack(side='left', padx=8)
        self.reset_button = ttk.Button(actions, text='Reset after wipe',
                                       command=self.reset_listener, state='disabled')
        self.reset_button.pack(side='left', padx=(0, 8))
        self.overlay_button = ttk.Button(actions, text='Show overlay', command=self.show_overlay)
        self.overlay_button.pack(side='left')
        diagnostics = ttk.Frame(frame)
        diagnostics.pack(fill='x', pady=(0, 12))
        self.record_trial = tk.BooleanVar()
        self.record_button = ttk.Checkbutton(diagnostics, text='Save trial diagnostics',
                                             variable=self.record_trial)
        self.record_button.pack(side='left')
        self.replay_button = ttk.Button(diagnostics, text='Replay WAV…', command=self.choose_replay)
        self.replay_button.pack(side='left', padx=8)
        self.sample_button = ttk.Button(diagnostics, text='Test sample',
                                        command=lambda: self.start(sample=True))
        self.sample_button.pack(side='left', padx=(0, 8))
        self.trial_button = ttk.Button(diagnostics, text='Open trial folder',
                                       command=self.open_trial, state='disabled')
        self.trial_button.pack(side='left')
        self.status = tk.StringVar(value='Choose an encounter and audio input to begin.')
        ttk.Label(frame, textvariable=self.status, wraplength=660).pack(anchor='w')
        self.order = tk.StringVar(value='Waiting for oracle sequence')
        ttk.Label(frame, textvariable=self.order, font=('Segoe UI', 20, 'bold')).pack(anchor='w', pady=14)
        self.canvas = tk.Canvas(frame, bg='#171524', highlightthickness=0, height=240)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda _: self.paint())
        self.sequence = []
        self.refresh()
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(250, self.poll)

    def refresh(self):
        previous = self.device.get()
        try:
            self.devices = input_devices()
            names = [f'{name}  [{device.index if isinstance(device, PlaybackDevice) else device}]'
                     for device, name in self.devices]
            self.device['values'] = names
            if names:
                selected = names.index(previous) if previous in names else 0
                self.device.current(selected)
            else:
                self.device.set('')
                self.status.set('No audio inputs found. Connect one, then select Refresh.')
        except Exception as exc:
            self.devices = []
            self.status.set(f'Could not list audio inputs: {exc}')

    def change_encounter(self, _event=None):
        self.sequence = []
        self.order.set('Waiting for oracle sequence')
        self.paint()

    def choose_replay(self):
        path = filedialog.askopenfilename(filetypes=[('PCM WAV audio', '*.wav')])
        if path:
            self.start(recording=path)

    def open_trial(self):
        if self.last_trial:
            try:
                os.startfile(self.last_trial)
            except OSError as exc:
                messagebox.showerror('Could not open trial folder', str(exc))

    def trace(self, event, **details):
        if self.trial:
            try:
                self.trial.record(event, **details)
            except OSError as exc:
                self.trial = None
                messagebox.showerror('Could not save trial diagnostics', str(exc))

    def start(self, recording=None, restarting=False, sample=False):
        index = self.device.current()
        if not 0 <= index < len(self.devices):
            messagebox.showerror('Select audio input', 'Choose an available game audio input first.')
            return
        self.change_encounter()
        encounter = self.encounter.get().lower()
        device, name = self.devices[index]
        try:
            if not restarting and (recording or sample or self.record_trial.get()):
                device_id = device.index if isinstance(device, PlaybackDevice) else device
                self.trial = Trial(encounter, {'id': device_id, 'name': name},
                                   'sample.wav' if sample else recording)
                self.last_trial = self.trial.folder
                self.trial_button['state'] = 'normal'
            if sample:
                recording = self.trial.folder / 'sample.wav'
                build_sample(resources() / 'samples', recording)
                self.expected_sample = {
                    'templar': ['1', '2', '3'],
                    'atheon': ['3', '5', '2'],
                }[encounter]
                self.trace('sample_expected', order=self.expected_sample)
            if recording:
                self.replay = Replay(recording, name, device)
            self.engine.start(encounter, device)
        except Exception as exc:
            self.trace('start_failed', error=str(exc))
            self.stop(reason='start_failed')
            messagebox.showerror('Could not start', str(exc))
            return
        self.trace('detector_started', pid=self.engine.process.pid)
        self.last_raw = None
        if recording:
            self.replay.thread.start()
        self.started = time.monotonic()
        self.status.set('Starting detector…')
        self.start_button['state'] = 'disabled'
        self.stop_button['state'] = 'normal'
        self.reset_button['state'] = 'normal'
        self.encounter['state'] = 'disabled'
        self.device['state'] = 'disabled'
        self.refresh_button['state'] = 'disabled'
        self.record_button['state'] = 'disabled'
        self.replay_button['state'] = 'disabled'
        self.sample_button['state'] = 'disabled'

    def stop(self, reason='user_stop', restarting=False):
        if not restarting and self.replay:
            self.replay.cancel.set()
            for event, at, details in self.replay.pending():
                self.trace(event, at=at, **details)
            self.replay = None
        if self.engine.process:
            self.trace('detector_stopping', pid=self.engine.process.pid, reason=reason,
                       raw_sequence=self.engine.raw_sequence())
        try:
            self.engine.stop(self.trial.folder if self.trial else None)
        except OSError as exc:
            messagebox.showerror('Could not save detector log', str(exc))
        if not restarting:
            self.trace('trial_finished', reason=reason)
            self.trial = None
            self.expected_sample = None
        self.start_button['state'] = 'normal'
        self.stop_button['state'] = 'disabled'
        self.reset_button['state'] = 'disabled'
        self.encounter['state'] = 'readonly'
        self.device['state'] = 'readonly'
        self.refresh_button['state'] = 'normal'
        self.record_button['state'] = 'normal'
        self.replay_button['state'] = 'normal'
        self.sample_button['state'] = 'normal'
        self.status.set('Stopped. Choose settings or start again.')

    def reset_listener(self, reason='wipe_reset'):
        self.stop(reason=reason, restarting=True)
        self.start(restarting=True)

    def poll_replay(self):
        if not self.replay:
            return
        for event, at, details in self.replay.pending():
            self.trace(event, at=at, **details)
            if event == 'playback_started':
                self.status.set(f'Replaying WAV through {self.replay.output_name}.')
            elif event == 'playback_failed':
                self.stop(reason=event)
                messagebox.showerror('WAV playback failed', details['error'])
                return
            elif event == 'replay_finished':
                status = 'Replay finished. Open the trial folder for diagnostics.'
                if self.expected_sample:
                    actual = self.engine.parse_sequence(self.engine.raw_sequence())
                    difference = first_difference(self.expected_sample, actual)
                    self.trace('sample_result', order=actual, first_difference=difference)
                    observed = '-'.join(actual) or 'no sequence'
                    expected = '-'.join(self.expected_sample)
                    status = (f'Sample passed. Detected {observed}.' if difference is None else
                              f'Sample failed. Expected {expected}, detected {observed}.')
                self.stop(reason=event)
                self.status.set(status)
                return

    def poll(self):
        process = self.engine.process
        if process:
            if process.poll() is not None:
                details = self.engine.error()
                self.trace('detector_exited', pid=process.pid, exit_code=process.returncode,
                           log_tail=details)
                self.stop(reason='detector_exited')
                self.status.set('Detector stopped unexpectedly. Check the selected audio input.')
                messagebox.showerror('Detector stopped', 'Try another audio input.\n\n' + details)
            else:
                raw = self.engine.raw_sequence()
                sequence = self.engine.parse_sequence(raw)
                if raw != self.last_raw:
                    self.trace('sequence_observed', raw=raw, order=sequence)
                    self.last_raw = raw
                if (self.encounter.get() == 'Templar' and len(self.sequence) == 7
                        and len(sequence) < 7):
                    # Keep the final order through an incomplete detector write.
                    sequence = self.sequence
                if sequence != self.sequence:
                    self.sequence = sequence
                    self.order.set(' → '.join(sequence) if sequence else 'Waiting for oracle sequence')
                    self.paint()
                if time.monotonic() - self.started > 20:
                    self.status.set('Detector running. Waiting for game audio.' if not sequence else 'Oracle sequence received.')
        self.poll_replay()
        self.root.after(250, self.poll)

    def show_overlay(self):
        if self.overlay:
            self.overlay.destroy()
            self.overlay = None
            self.overlay_button.config(text='Show overlay')
            return
        self.overlay = Overlay(self.root)
        self.overlay_button.config(text='Hide overlay')
        self.paint()

    def paint(self):
        encounter = self.encounter.get().lower()
        filename = 'VaultOfGlass_Templar.png' if encounter == 'templar' else 'VaultOfGlass_Atheon.png'
        canvases = [self.canvas]
        if self.overlay:
            self.overlay.paint(encounter,self.sequence)
        for canvas in canvases:
            image = Image.open(resources() / filename).convert('RGB')
            width, height = image.size
            image.thumbnail((max(1, canvas.winfo_width()), max(1, canvas.winfo_height())))
            canvas.photo = ImageTk.PhotoImage(image)
            canvas.delete('all')
            left = (canvas.winfo_width() - image.width) / 2
            top = (canvas.winfo_height() - image.height) / 2
            canvas.create_image(left, top, anchor='nw', image=canvas.photo)
            if encounter == 'templar':
                # Same coordinates and callout mapping as the supplied overlay.
                locations = {'1': (282,158), '2': (166,360), '3': (239,362),
                             '4': (383,389), '5': (556,363), '6': (607,258), '7': (531,177)}
                points = [(left + locations[n][0]*image.width/width,
                           top + locations[n][1]*image.height/height) for n in self.sequence]
                for a,b in zip(points,points[1:]):
                    canvas.create_line(*a,*b,fill='white',width=2,arrow=tk.LAST)
                for i,(x,y) in enumerate(points):
                    canvas.create_oval(x-12,y-12,x+12,y+12,fill='#211e35',outline='#c5b9e5',width=2)
                    canvas.create_text(x,y,text=str(i+1),fill='white',font=('Segoe UI',10,'bold'))

    def close(self):
        self.stop(reason='window_closed')
        self.root.destroy()


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--playback-detector':
        source, encounter, index, name = sys.argv[2:]
        with open('detector.log', 'a', encoding='utf-8', buffering=1) as log:
            sys.stdout = sys.stderr = log
            try:
                capture(Path(source), encounter, int(index), name)
            except Exception:
                traceback.print_exc()
                sys.exit(1)
        sys.exit(0)
    root = tk.Tk()
    App(root)
    root.mainloop()
