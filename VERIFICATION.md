# Verification, 2026-11-11

- Built a Windows GUI-subsystem single-file executable using PyInstaller. The original detector is included as a resource and starts with CREATE_NO_WINDOW, with stdin/stdout/stderr redirected.
- Three unit tests passed: invalid encounter/device rejection, missing detector cleanup/error, and sequence parsing including missing/partial/invalid files.
- Launched the packaged executable and inspected the real desktop window. Encounter and MME input selectors, Start, Stop and Show overlay are graphical controls. VB-CABLE input was enumerated and selected. No terminal window appeared in desktop window inventory.
- Templar packaged-app test: played supplied A, F and D WAV files to the VB-CABLE playback endpoint. The hidden detector wrote 1-2-3 and the real app displayed that sequence.
- Switched to Atheon in the GUI and started a second session. Sequence updates arrived and were displayed. Shared cable audio was not isolated from other applications, so this is not a precise Atheon classification benchmark.
- Stop removed the detector processes. Closing the main window during the second active session also removed the detector processes.
- Original files remain unchanged. No website deployment or public release was performed.
- Final rebuilt executable was launched again. Verified its live sequence display, Templar path markers, and opening/closing the resizable map overlay. The final shared-cable sample run included an earlier background detection followed by 1-2-3; cable input was not exclusively controlled. Main-window Close stopped the detector again.
- PE subsystem is Windows GUI (2), not console. Final local executable is 117,316,149 bytes; SHA-256 `f12cf7f06fc1cc7f5a42e834297f1552be207cdb8d8eb4aff36e5d60042693f0`.

No controlled raid playthrough, clean-PC installation, code-signing or antivirus reputation check is claimed. Existing detector accuracy limitations remain.

## Original overlay restoration

Restored the compact map-left/callouts-right layout and original colors, colored oracle rings and order badges. The overlay is borderless, 50% opaque, fixed at 600×330 at screen +40+40, topmost and click-through. It has no drag/resize controls. Show/Hide overlay in the main app controls visibility.

Native Windows/Tk inspection passed for geometry, opacity, override-redirect and the layered, transparent and no-activate extended styles. Rendered both encounter maps and a Templar 1-2-3 sequence in the native probe. Rebuilt and launched the packaged executable, visually reviewed the restored overlay, and clicked the main app's encounter dropdown through the overlay; the underlying dropdown opened successfully. No detector changes were made. The earlier build fingerprint above is historical and does not identify this rebuilt executable.

Removed the overlay's outer padding, Tk border widths, native frame/edge styles and Windows compositor border. A native probe confirmed no frame/edge flags, zero canvas inset, and retained 50% opacity and click-through. The Windows executable was rebuilt for this change.

Removed the full subtitle beneath the Oracles heading and the old product name from visible error text, current README copy and repository description. Original reference files and the detector's internal filename remain preserved. Rebuilt the windowed executable.

## Detector source comparison, 2026-11-12

Extracted the original executable's embedded `main`, `model` and `resource_path` Python 3.9 code objects. Compiling source files from upstream revision `65f9c587b0f42f7bb292be5cdf8394ba23393710` with CPython 3.9.13 produced matching bytecode, constants, names, variables and flags recursively, excluding file paths and line-number metadata. That revision is preserved in `third_party/detector-matched/`. The previously pinned later revision has a different encounter prompt. Third-party dependency versions and reproducibility of the complete executable remain unverified.

## Trial diagnostics, 2026-12-06

- Built and opened the windowed executable. Six unit tests passed.
- Exercised the Tk controls with VB-CABLE. Verified Templar replay, Atheon selection and live start/stop, the error for choosing a microphone for replay, and detector process cleanup after replay and Stop.
- Two synthetic Templar replays expected `1-2-3` and reported `1-2-6-3`. The built-in test recorded the first mismatch at position 3. A silent replay returned no sequence. The bundled F chime alone returned `2-6` when `2` was expected. This reproduced the extra detection through VB-CABLE with a single chime.
- These checks used bundled chimes and generated silence. No game-audio trial was run.

## Windows playback capture, 2026-12-06

- Built and opened the windowed executable. The Windows default playback device was Speakers (Bowers & Wilkins Px7 S2e).
- The packaged detector captured synthetic chimes played through the Px7 and wrote encounter output for both Templar and Atheon. The Templar sample through the graphical controls produced an extra 6, also seen in the earlier VB-CABLE trial.
- Exercised both encounter selections with the Px7 through the Tk controls. Start opened the device, Stop exited the worker, and an unavailable device produced a detector error dialog. Ten unit tests passed.
- These checks verified the playback route using synthetic audio. Destiny 2 encounter audio and raid accuracy remain unverified.

## Extra oracle fix, 2027-01-01

**Cause.** The playback detector scaled the audio by its loudest sample, then accepted every note whose raw correlation reached a fixed value of 500. The F and G chimes share overtones and score 557 against each other, so one of them always reported both. On Templar that added 6 after 2, or 2 after 6. On Atheon it mixed 5 and 6.

**Fix.** The playback detector now filters to 1000-3000 Hz, scores each note on a scale that ignores volume, and keeps only the best match within half a second of an onset. Each part of the stream is checked once. The encounter timing is unchanged.

Synthetic checks, using the bundled chimes:

- Every chime alone gave only its own oracle, on both encounters. The old code failed for F and G on both.
- 170 of 170 random orders were correct on the final detector. They covered 1 to 7 chimes, both encounters, spacing from 1.0 to 2.25 seconds, volume from 0.1% to 100%, and added white or pink noise up to 5 dB louder than the chimes.
- On a smaller set without added noise, the old code got 5 of 19 orders right.
- The new regression tests in `tests/test_loopback.py` fail on the old code and pass on the new code. Nine unit tests passed.

Recorded game audio, replayed through the detector code without the app:

- 20 recorded Templar waves of three to six oracles were checked against the game's own repeat of each order. The fixed detector got 20 right and the old code got 12. One of them was an opening wave the old code read as `2-6-1-3` instead of `6-1-3`.
- Nine of those waves, and some of the audio without chimes, were also used to choose the filter. The other 11 waves were not.
- About seven more waves, all from one long and noisy recording, were left out because fight noise hid at least one note in both plays. ORACLES misses notes in waves like those.
- About 2.1 hours of other recorded audio produced no callouts.
- The recordings contain no Atheon encounter and no seven-oracle wave. They stay private and are not in this repository.

Packaged Windows app, using synthetic chimes through VB-CABLE:

- **Test sample** passed on the playback input with `1-2-3` for Templar and `3-5-2` for Atheon.
- Live listening showed `3-6-1`. After **Reset after wipe** cleared the map, it showed `7-4-1-3-6-5-2`. On the overlay, the large Templar numbers matched the shooting order and the small badges matched the positions.
- Stop, Reset and closing the window while listening left no detector processes. This was checked for both detectors on close.
- Choosing a microphone for **Test sample** and ending the detector process each showed an error dialog.
- The original detector, used for inputs without **(playback)**, still adds the extra oracle. It gave `1-2-6-3` and `3-5-6-2` for the same samples. It is a fixed executable and was not changed.

**Not tested.** No live raid was run with this version. Accuracy during a fight, Atheon game audio, seven-oracle game audio, a clean PC and antivirus reputation are unverified. The executable is not signed.
