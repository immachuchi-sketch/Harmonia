---
name: "Harmonia 2.1 · Liquid Glass on Windows"
description: "Bilingual Windows workspace for chord detection, voice transcription and MIDI export."
colors:
  signal: "#a4e2ff"
  audio: "#c6baff"
  sage: "#79f3d1"
  amber: "#ffcb8c"
  paper: "#fbfcff"
  muted: "#e2e9f1"
  rule: "#edf6ff30"
  danger: "#ffbdc0"
  wave: "#0a0e1a52"
  glass: "#ffffff14"
  wash: "#0f162657"
  smoked: "#090f1ba8"
  ink: "#071d31"
  save: "#6ecaffcd"
  mic-icon: "#ffb3bf"
  recording: "#ff8092"
  bezel: "#070d1c66"
  field: "#04091536"
  sheet: "#19202ecf"
typography:
  current-chord:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "2rem"
    fontWeight: 640
    lineHeight: 1.25
    letterSpacing: "-.035em"
  vocal-note:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "2rem"
    fontWeight: 640
    lineHeight: 1.13
    letterSpacing: "-.025em"
  headline:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "1.375rem"
    fontWeight: 620
    lineHeight: 1.25
    letterSpacing: "-.025em"
  title:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 620
    lineHeight: 1.32
    letterSpacing: "-.015em"
  body:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: ".875rem"
    fontWeight: 400
    lineHeight: 1.42
  library-action:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: ".875rem"
    fontWeight: 580
    lineHeight: 1.3
  control:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: ".8125rem"
    fontWeight: 550
    lineHeight: 1.3
  primary:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: ".8125rem"
    fontWeight: 650
    lineHeight: 1.3
  label:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: ".75rem"
    fontWeight: 400
    lineHeight: 1.42
  layer:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: ".75rem"
    fontWeight: 470
    lineHeight: 1.3
rounded:
  panel: "23px"
  dock: "26px"
  wave: "13px"
  bezel: "12px"
  capsule: "999px"
  circle: "50%"
spacing:
  compact: "10px"
  group: "12px"
  wide: "14px"
  workspace: "16px"
  inspector: "18px"
components:
  panel:
    backgroundColor: "{colors.glass}"
    textColor: "{colors.paper}"
    rounded: "{rounded.panel}"
  button-primary:
    backgroundColor: "{colors.save}"
    textColor: "{colors.ink}"
    rounded: "{rounded.capsule}"
    typography: "{typography.primary}"
    padding: "8px 17px"
    height: "40px"
  button-play:
    backgroundColor: "{colors.save}"
    textColor: "{colors.ink}"
    rounded: "{rounded.circle}"
    size: "47px"
  editor-tabs:
    textColor: "{colors.muted}"
    rounded: "{rounded.capsule}"
    typography: "{typography.control}"
    padding: "4px 13px"
    height: "31px"
  layer-toggle:
    textColor: "{colors.muted}"
    rounded: "{rounded.capsule}"
    typography: "{typography.layer}"
    padding: "4px 7px"
  search:
    backgroundColor: "{colors.field}"
    textColor: "{colors.paper}"
    rounded: "{rounded.capsule}"
    padding: "8px 8px 8px 35px"
  dialog:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.paper}"
    rounded: "{rounded.panel}"
    width: "426px"
    padding: "20px 24px 24px"
---

# Design System: Harmonia 2.1 · Liquid Glass on Windows

## Overview

The recording, waveform and piano roll share one clock. Transparent WebView2 content lets the Windows compositor carry nearby desktop colors through the studio. Local shading keeps chord symbols and note boundaries readable as the window moves.

## Colors

Pair lavender chords, mint bass and apricot melody with text labels. Strike through disabled layers. Use ice blue for playback, the active chord and MIDI actions. Pair the rose recording light with a status label and elapsed time.

## Typography

Segoe UI Variable Text supports full Vietnamese accents. The 32 px chord or sung pitch leads the inspector. Use a 22 px track name, 14 px body, 13 px controls and 12 px labels. Use tabular time values to keep the transport still as playback advances.

## Layout

The default 1360 × 870 window has a 228 px library, a 76 px track header and a full-width 76 px dock. Leave 12 px gaps, shrinking to 10 px in compact windows. At 1100 px or below the library becomes a drawer. At 940 × 650 retain the waveform, editor, inspector and transport. Expanding the piano roll hides the inspector.

## Elevation & Depth

Windows supplies Acrylic or blur behind the frameless host. Clear glass adds a 34% tint. Smoked glass increases it to 66%. Preview either tint in Settings and save the choice locally. Use a solid background when system transparency is unavailable.

Panels combine a white wash, 24 px backdrop blur, 180% saturation, a 1 px diagonal highlight strongest at top left and a soft shadow. Keep a 32% dark backing behind the wave and roll. Keep blur constant and shade only the layers that need contrast.

## Shapes

Use 23 px corners on panels and 26 px on the dock. Keep the waveform inset at 13 px, the keyboard in a 12 px bezel and transport actions in capsules. Give the circular play key a 47 px diameter at default size.

## Components

- The brand and open header space move the window. Keep native resize edges clear. Align minimize, maximize or restore, and close at the upper right.
- The track header pairs editable key, tempo and meter with Save MIDI. Play and Save MIDI share a blue tint and lit upper edge.
- A measured highlight moves between tabs and instrument labels in 260 ms. Reduced motion removes the transition. Draw the playhead independently of the note grid.
- The voice inspector shows pitch, time range and velocity. Begin recording only after explicit microphone activation.

## Do's and Don'ts

- Keep MIDI preview and export on the same source and selected layers.
- Check both languages over bright and dark backgrounds.
- Do not capture a desktop image to create the backdrop.
- Do not animate blur during playback.
