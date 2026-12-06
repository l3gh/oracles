# ORACLES

![Windows](https://img.shields.io/badge/platform-Windows-0078D4)
![Python](https://img.shields.io/badge/Python-3.14-3776AB)
[![License: GPLv3](https://img.shields.io/badge/license-GPLv3-blue)](LICENSE)

A Windows companion for oracle encounters in Destiny 2's Vault of Glass. Choose your encounter and game-audio input, then follow the detected oracle order on a small overlay.

## What it does

- Supports Templar and Atheon.
- Starts from one executable, with graphical controls and no visible terminals.
- Displays the detected sequence in the app and on an always-on-top overlay.
- Keeps the overlay half-transparent, click-through and fixed in the upper-left corner.
- Shows the encounter map, with numbered sequence markers for Templar.
- Stops the background detector when you select Stop or close the app.

## Getting started

[ORACLES v0.1.0 for Windows](https://github.com/l3gh/oracles/releases/tag/v0.1.0) supports recording inputs such as VB-CABLE. For direct playback capture, open `dist/Oracles.exe` after building the current source.

1. Select your headphones or speakers as the game's output in Windows.
2. Open ORACLES and choose **Templar** or **Atheon**.
3. Select the same device marked **(playback)** in ORACLES. If you use [VB-CABLE](https://vb-audio.com/Cable/), you can still select **CABLE Output**.
4. Select **Start listening**. Allow the detector time to start before beginning the encounter.
5. Select **Show overlay** to display the map and callouts. Use **Hide overlay** in the main app to hide it.

The final seven-oracle Templar order stays on the map while you shoot. To start another attempt, select **Reset after wipe**. This clears the map and restarts listening on the same input.

Playback capture hears everything Windows plays through that device, including voice chat and notifications. Keep unrelated audio away from that device when possible.

### Debug a trial

Select **Save trial diagnostics** before **Start listening** for a live attempt. **Reset after wipe** keeps recording in the same trial folder and starts a fresh detector. When you're done, select **Open trial folder**.

To repeat a recorded attempt, choose the encounter and a playback device or **CABLE Output**, then select **Replay WAV…** and choose a mono or stereo 16-bit PCM WAV. ORACLES plays it through the selected route after a six-second startup delay, listens for five more seconds after playback, and saves the trial automatically.

Select **Test sample** for a quick check with the bundled chimes. The app shows the expected and detected order when they differ and saves the first mismatch in the trace.

Each trial saves `events.jsonl` and a detector log per process under `%LOCALAPPDATA%\ORACLES\trials`. Start with `playback_started` for the audio time origin and `sequence_observed` for detector output. Subtract their `elapsed_s` values to compare a detection with the same point in the WAV, allowing for audio buffering and the app's polling interval. The trace also records resets, playback errors, and detector exits. Trial folders store diagnostic text and the selected WAV's filename. The built-in test also saves its generated WAV.

The overlay is 600 × 330 pixels, positioned 40 pixels from the upper-left corner. It has no border and does not intercept mouse clicks. Borderless or windowed game display may be needed for it to remain visible.

## Build from source

Use Windows with Python 3.14 installed. From the repository root:

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
./build.ps1
```

The build produces `dist/Oracles.exe`. Build files and runtime sessions are excluded from Git.

To run the focused tests:

```powershell
.venv/Scripts/python -m unittest discover -s tests -v
```

## Known limitations

ORACLES uses the supplied detector for recording inputs and adapts its note correlation and encounter timing for playback capture. Repeated notes and background audio can cause missing or incorrect callouts.

Packaged-app checks cover startup, encounter selection, sample audio through VB-CABLE, sequence updates and shutdown. A controlled full-raid accuracy test has not been completed. See [verification notes](VERIFICATION.md) for the exact checks.

## Credits

ORACLES is maintained by [Leah / l3gh](https://github.com/l3gh), with a new graphical launcher, integrated overlay and single-executable packaging.

The audio detector comes from **[Prophet](https://github.com/PyrexPi/prophet), created by [PyrexPi](https://github.com/PyrexPi)**. Thanks also to upstream contributors [dracco1993](https://github.com/dracco1993) and [moverholt5](https://github.com/moverholt5). ORACLES is a separate project and is not presented as their official release.

The supplied Templar map credits **Destiny Raider**. Encounter maps and audio samples were supplied with the upstream tool. Destiny 2 and its game assets belong to **Bungie**. This is an independent community tool.

See [credits and third-party notices](CREDITS.md) for provenance and dependency acknowledgements.

## License

ORACLES code is distributed under [GNU GPLv3](LICENSE), retaining the upstream detector's GPLv3 license. Third-party libraries and game assets retain their respective notices and rights.

The preserved input files are in [`original/`](original/). The older [detector source snapshot](third_party/detector-matched/PROVENANCE.md) matches the bundled detector's three application modules at bytecode level. A later upstream snapshot is also retained in [`third_party/detector/`](third_party/detector/). The exact bundled dependency versions and a reproducible full binary build remain unverified.
