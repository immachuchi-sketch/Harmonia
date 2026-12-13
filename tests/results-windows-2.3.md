# Windows 11 x64 · Harmonia 2.3.0

## Packaged app

The unsigned one-file build passed both diagnostic runs from a clean test library, with its bundled model and the optional local CUDA and Demucs runtimes.

- `--self-check` found 96 BPM, 12 chord events and 85 polyphonic notes on both CPU and CUDA. Each saved MIDI file matched its note-on and note-off timeline in ticks. The synthetic three-tone phrase produced MIDI pitches 60, 64 and 67. The arrangement file had four tracks including metadata. Demucs returned four outputs. WebView2 reported Acrylic and eight resize targets.
- `--studio-check` exercised the application window, the three persisted waveform styles, hover, previews, cancel, seeking, A–B looping, per-stem analysis, the source picker and four separate MIDI files. Returning to Full Mix restored the original chords. The 940 × 650 layout fit all four rows.

## Stem results on the generated 30-second practice recording

Each run checked that the four canvases rendered distinct signals in each mode, opened the piano roll, started and stopped MIDI monitoring, saved SMF 0 and compared the set of pitches read by Mido to the corresponding piano roll. Counts below describe detected events, not accuracy. The practice file contains synthesized instruments. It has no reference vocal stem.

| Separation and analysis | Vocals | Bass | Drum hits | Instruments |
| --- | ---: | ---: | ---: | ---: |
| DSP and CPU, source and EXE | 41 | 39 | 249 | 62 |
| DSP and CUDA, source | 41 | 41 | 249 | 61 |
| Hybrid Demucs and CPU, source | 6 | 13 | 144 | 52 |

Drum estimates use note numbers 36, 38 and 42 on General MIDI channel 10. Basic Pitch results are also available from Audio → MIDI. Low-energy notes can differ between processors. Source separation can leak other instruments into the analyzed track.

## Other checks

- All 66 pytest cases passed. Spectral fixtures covered antiphase stereo at 100, 1000 and 8000 Hz, silence, filter pre-roll, single-sample zoom, invalid preferences and bounded percussion events.
- Native compositor checks changed colors behind the window. Median red-minus-blue differences on the two sides changed by +150 and −156. Studio mode switched to a solid native surface. Tests covered all eight resize zones, minimize, maximize, restore, close, the two languages, preview rollback, reduced layouts, glass sliders and tab animation.
- The MIDI and smoke tests exercised the six export formats, an eight-note simulated microphone input, playback, note monitoring, editing, undo, source changes and library reload. Audio devices were simulated. No physical microphone, speaker listening session or FL Studio import was used for these checks.
- M4A, OGG, MP3, FLAC and WAV fixtures decoded to stereo with a measured tone within 1 Hz of 440 Hz. The synthetic chord benchmark ran in all three analysis modes. On 30 GuitarSet accompaniment recordings (946.1 seconds), the root matched for 73.04% of labeled time and root plus simplified quality for 64.43%. These figures describe this subset only.
