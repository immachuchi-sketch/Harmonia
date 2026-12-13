---
name: "Harmonia 2.3.0 · Studio"
description: "Bilingual Windows workspace for chord detection, stem transcription and MIDI export."
colors:
  paper: "#ffffff"
  ink: "#111111"
  muted: "#d5d5d5"
  ground: "#0b0b0c"
  surface: "#171717"
  glass: "#ffffff0c"
  wash: "#ffffff0b"
  rule: "#ffffff2d"
  low: "#ef8276"
  mid: "#ffe2a1"
  high: "#a2e9d6"
---

# Harmonia Studio

The selected audio source, playhead and chord share one time axis. The track title and export action remain visible while the musician edits, listens or selects a different stem. The active source appears above the timeline and in the caption after separation.

## Material and contrast

- **Monochrome Studio** disables native blur. Charcoal surfaces use hairline borders. Dialogs have solid backgrounds so notes underneath never compete with the labels.
- **Liquid Glass** uses native Windows Acrylic or blur behind transparent WebView2. The app adds a 4.5% white wash, narrow white reflections and neutral shadows. Any chroma behind these surfaces comes from the desktop. WebView2 lenses distort app content only. There is no desktop screenshot loop.
- Windows transparency and contrast preferences take priority. Without native transparency use solid surfaces. Reduced motion removes sliding and spring effects.
- Play, Save MIDI, selected tabs and piano keys use white with dark ink. Active keys also carry a dot. Names, cursor position and selected states remain legible without hue.

## Space and type

Use Segoe UI Variable Text or Segoe UI. Keep Vietnamese diacritics intact. Use aligned numerals for times and measures, compact control labels, and a larger current chord. The custom caption is 38 px high. The outer gap and main gutters use 12 px. Keep interactive elements inside the resize boundary. At 940 × 650 the library collapses and all four stem rows remain visible. Preserve keyboard focus, accessible names and localized tooltips.

## Reading and navigating music

- Render stereo extrema and RMS at display pixel density. Only audio data carries color. Off uses silver, Color map interpolates a log-frequency ramp, and Multiband layers measured low, mid and high amplitudes. The time axis has fine beat rules, a thin cursor and a compact light tooltip. Leave the area behind the waveform transparent at rest and on hover.
- Share the style across the overview, timeline, preview and stem rows. Cache measurements by recording revision, separation, time range, source, width and mode. Move the cursor without recomputing audio.
- Clicking seeks and dragging creates an A–B loop. Changing a stem returns to the piano roll and solos the chosen channel. Save MIDI writes the selected note source. Full Mix restores the main analysis. Never overwrite the original analysis with a separated track.
- Settings previews apply immediately. Save persists the choice and Cancel restores it. Preserve VI and EN layouts in compact windows, maximized windows and dialogs.
