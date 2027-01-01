# ORACLES

![Windows](https://img.shields.io/badge/platform-Windows-0078D4)
![Python](https://img.shields.io/badge/Python-3.14-3776AB)
[![License: GPLv3](https://img.shields.io/badge/license-GPLv3-blue)](LICENSE)

A Windows companion for oracle encounters in Destiny 2's Vault of Glass. Choose your encounter and the device that plays your game audio, then follow the detected oracle order on a small overlay.

**[Download and setup guide](https://l3gh.com/tools/oracle/)** | [All releases](https://github.com/l3gh/oracles/releases)

> **ORACLES can be wrong.** It can miss notes or mix them up, and notes can repeat on the second oracle wave. Bungie didn't make or approve this tool.

## What it does

- Supports Templar and Atheon.
- Starts from one executable, with graphical controls and no visible terminals.
- Displays the detected sequence in the app and on an always-on-top overlay.
- Keeps the overlay half-transparent, click-through and fixed in the upper-left corner.
- Shows the encounter map, with the shooting order numbered on the Templar map.
- Listens to audio and draws an overlay. It sends no input to the game and doesn't read game memory.
- Stops the background detector when you select Stop or close the app.

## Getting started

These steps are for ORACLES v0.2.0. You don't need Python or VB-CABLE.

1. Download the ZIP, extract it, then open `Oracles.exe`. The app isn't signed, so Windows may show a warning before it opens.
2. Set Destiny 2 to **Borderless Windowed** or **Windowed**. The overlay may not show over exclusive fullscreen.
3. In ORACLES, choose **Templar** or **Atheon**.
4. Under **Game audio input**, choose the headphones or speakers you hear the game through. Pick the entry marked **(playback)**. If the device isn't listed, connect it and select **Refresh**.
5. Select **Show overlay**. The map appears in the upper-left corner of the main screen.
6. Select **Start listening**, then wait about 20 seconds for the status to say **Detector running** before you start the encounter.
7. Follow the order as the chimes play. On the Templar map, the large number is the shooting order. The small badge is the oracle's position number.
8. After a wipe, select **Reset after wipe** and wait for **Detector running** again. This clears the map and listens on the same device.

Select **Stop** or close the app when you're done. The final seven-oracle Templar order stays on the map while you shoot.

Select **Test sample** to check the app before a raid. It plays three chimes through the selected device. Templar should show `1-2-3` and Atheon should show `3-5-2`.

ORACLES hears everything Windows plays through the chosen device, including voice chat, music and notifications. Move other audio to another device if you can. Keep the game's sound on, because a muted game gives ORACLES nothing to hear.

If you use [VB-CABLE](https://vb-audio.com/Cable/), choose **CABLE Input (playback)**. Entries without **(playback)**, including **CABLE Output**, use the older detector. It can add an oracle that wasn't played.

### Debug a trial

Select **Save trial diagnostics** before **Start listening** for a live attempt. **Reset after wipe** keeps recording in the same trial folder and starts a fresh detector. When you're done, select **Open trial folder**.

To repeat a recorded attempt, choose the encounter and a playback device (or **CABLE Output** to test the older detector), then select **Replay WAV…** and choose a mono or stereo 16-bit PCM WAV. ORACLES plays it through the selected route after a six-second startup delay, listens for five more seconds after playback, and saves the trial automatically.

Select **Test sample** for a quick check with the bundled chimes. The app shows the expected and detected order when they differ and saves the first mismatch in the trace.

Each trial saves `events.jsonl` and a detector log per process under `%LOCALAPPDATA%\ORACLES\trials`. Start with `playback_started` for the audio time origin and `sequence_observed` for detector output. Subtract their `elapsed_s` values to compare a detection with the same point in the WAV, allowing for audio buffering and the app's polling interval. The trace also records resets, playback errors, and detector exits. Trial folders store diagnostic text and the selected WAV's filename. The built-in test also saves its generated WAV.

The overlay is 600 × 330 pixels, positioned 40 pixels from the upper-left corner. It has no border and does not intercept mouse clicks.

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

ORACLES can miss notes or mix them up. Loud fights, voice chat and music make that more likely. Notes can repeat on the second oracle wave. If a callout looks wrong, trust what you hear and see in the game.

Inputs marked **(playback)** use the ORACLES detector, which compares each chime with all the reference notes and keeps the best match. Other inputs use the original detector supplied with the upstream tool. That detector confuses two similar chimes and can add an extra oracle, such as `1-2-6-3` for `1-2-3`. It is a fixed program that this project can't patch.

The detector has been checked with synthetic chimes and with recorded Templar audio. It has not been measured in a live raid, and there was no recorded Atheon audio to check. See [verification notes](VERIFICATION.md) for the exact checks.

## Credits

ORACLES is maintained by [Leah / l3gh](https://github.com/l3gh), with a new graphical launcher, integrated overlay and single-executable packaging.

The audio detector comes from **[Prophet](https://github.com/PyrexPi/prophet), created by [PyrexPi](https://github.com/PyrexPi)**. Thanks also to upstream contributors [dracco1993](https://github.com/dracco1993) and [moverholt5](https://github.com/moverholt5). ORACLES is a separate project and is not presented as their official release.

The supplied Templar map credits **Destiny Raider**. Encounter maps and audio samples were supplied with the upstream tool. Destiny 2 and its game assets belong to **Bungie**. This is an independent community tool.

See [credits and third-party notices](CREDITS.md) for provenance and dependency acknowledgements.

## License

ORACLES code is distributed under [GNU GPLv3](LICENSE), retaining the upstream detector's GPLv3 license. Third-party libraries and game assets retain their respective notices and rights.

The preserved input files are in [`original/`](original/). The older [detector source snapshot](third_party/detector-matched/PROVENANCE.md) matches the bundled detector's three application modules at bytecode level. A later upstream snapshot is also retained in [`third_party/detector/`](third_party/detector/). The exact bundled dependency versions and a reproducible full binary build remain unverified.
