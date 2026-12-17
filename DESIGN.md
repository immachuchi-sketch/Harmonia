---
name: "Harmonia 2.6.0 · Studio"
description: "Bilingual Windows workspace for chord detection, stem transcription and MIDI export."
colors:
  paper: "#ffffff"
  ink: "#09090b"
  muted: "#8e8e93"
  ground: "#09090b"
  surface: "#111114"
  glass: "#0a0a0e61"
  wash: "#0a0a0c59"
  rule: "#ffffff17"
  chords: "#ffcc76"
  bass: "#ff6572"
  melody: "#53c7ff"
  low: "#ef8276"
  mid: "#ffe2a1"
  high: "#a2e9d6"
---

# Harmonia Studio

The selected audio source, playhead and chord share one time axis. The track title and export action remain visible while the musician edits, listens or selects a different stem. The active source appears above the timeline and in the caption after separation.

## Playlist and mixer

Use one viewport in seconds for the ruler, waveform, chord lane and stem rows. In the mixer, align the ruler with the first waveform and use the two side gutters for the play position and chord. The overview shows the complete clip. Its central region pans and its ends resize the visible range. Use one vertical playhead across the lanes. The time ruler, snapping and follow state persist across sessions.

Keep solo, mute, gain and WAV/MIDI controls at stable positions. Move cached waveforms immediately during pan and zoom, then refresh the visible range at device resolution. Show the active raw or cleaned version on each processed row. Hide empty stems and retain the original signal when optional separation stages fail. Use a single checkbox row per cleanup step, with a short technical description aligned to the right.

## Producer controls

Keep UVR on the same time axis as the mixer. The three views share a left rail and a single action at the bottom right. Show the selected models first, reveal alternatives on demand and distinguish installed and linked files with text. Keep setup, progress, cancellation and results in the workspace. Output actions are buttons that also accept a drag gesture.

Keep the tempo and downbeat next to the detected meter. Reserve three decimal places for the BPM. Place Grid / Sync beside the ruler selector. Reveal timing adjustments only during calibration. Keep the waveform visible under a narrow anchor line. Distinguish a selected anchor with cyan, and use amber for other anchors. Number the first full measure 1 and label the pickup with a dash. Time follows the audio device's submitted frames, including loop wraps. The animation scheduler only decides when to paint. Use popovers for click level and reversible note filters. Show compact mode and pin in the native title area. The mini player preserves the current audio session. Use the same monochrome symbols, focus rings and glass material in Vietnamese and English.

## Material and contrast

- **Studio Monochrome** is the default. Disable native blur, use obsidian behind elevated charcoal surfaces, and limit hairlines to functional dividers. Dialogs have solid backgrounds so notes underneath never compete with the labels.
- **Clear Liquid Glass** uses native Windows Acrylic or blur behind transparent WebView2. The app adds a 35% dark crystal wash. Only the main panels and primary controls have a specular top edge. Any chroma behind these surfaces comes from the desktop. WebView2 lenses distort app content only. There is no desktop screenshot loop.
- Windows transparency and contrast preferences take priority. Without native transparency use solid surfaces. Reduced motion removes sliding and spring effects.
- Play and Save MIDI use white with dark ink. Tabs keep a muted sliding thumb. Active keys use contrasting dots, with a ring on the root. Names, cursor position and selected states remain legible without hue.

## Space and type

Use Segoe UI Variable Text or Segoe UI. Keep Vietnamese diacritics intact. Use aligned numerals for times and measures, compact control labels, and a larger current chord. The custom caption is 38 px high. Panel gutters use 12 px, with 18 px outer radii and 10–12 px controls. The transport spans 56–60 px. Keep interactive elements inside the resize boundary. At 940 × 650 the library collapses and the mixer scrolls independently to keep its controls accessible. Preserve keyboard focus, accessible names and localized tooltips.

## Reading and navigating music

Use adjacent segments with one device-pixel divider in the chord lane. Fit measured, unsqueezed names or a root and ellipsis. Omit text in narrow cells. Hover reveals the name, degree, timing and score. The cursor stops above the labels. Keep the piano roll grid static and redraw sounding notes on a separate transparent layer.

- Render stereo extrema and RMS at display pixel density. Reserve color for musical content. Use gold for chord tones, coral red for bass and sky blue for melody on both the legend and the piano roll. Preserve these hues when sounding. Use pitch range when an unclassified transcription has no layers. Off uses silver, Color map interpolates a log-frequency ramp, and Multiband layers measured low, mid and high amplitudes. The time axis has fine beat rules, a thin cursor and a compact floating tooltip. Leave the area behind the waveform transparent at rest and on hover.
- Share the style across the overview, timeline, preview and stem rows. Cache measurements by recording revision, separation, time range, source, width and mode. Move the cursor without recomputing audio.
- Clicking seeks and dragging creates an A–B loop. Changing a stem returns to the piano roll and solos the chosen channel. Save MIDI writes the selected note source. Full Mix restores the main analysis. Never overwrite the original analysis with a separated track.
- Settings previews apply immediately. Save persists the choice and Cancel restores it. Preserve VI and EN layouts in compact windows, maximized windows and dialogs.
