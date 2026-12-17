---
name: "Harmonia 2 · Liquid Glass"
description: "A bilingual Windows 11 studio for turning recordings and sung melodies into MIDI."
colors:
  signal: "#96dcff"
  audio: "#bcb2ff"
  sage: "#79eed1"
  amber: "#ffc185"
  paper: "#f7fbff"
  muted: "#c1cfe2"
  quiet: "#b5c5de"
  ground: "#0b1323"
  wave: "#0c1425"
  clip: "#273552"
  rule: "#d4e6ff24"
  hover: "#deedff14"
  danger: "#ffa5ae"
  mic-icon: "#ff9cae"
  recording: "#ff8092"
  key-ink: "#071c32"
  field: "#07142766"
  soft-fill: "#c2dbff13"
  soft-hover: "#dcecfe24"
  import-fill: "#cce9ff28"
  meter-well: "#07162880"
  key-pressed: "#77bef1"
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
  suggestion: "10px"
  roll: "12px"
  wave: "14px"
  track: "15px"
  meter: "16px"
  editor: "21px"
  glass: "24px"
  search: "25px"
  transport: "30px"
  capsule: "99px"
  circle: "50%"
spacing:
  icon: "6px"
  action: "8px"
  group: "12px"
  workspace: "16px"
  well: "18px"
  inset: "24px"
components:
  button-primary:
    textColor: "{colors.key-ink}"
    typography: "{typography.primary}"
    rounded: "{rounded.capsule}"
    padding: "8px 15px"
  button-primary-active:
    backgroundColor: "{colors.key-pressed}"
  button-import:
    backgroundColor: "{colors.import-fill}"
    textColor: "{colors.paper}"
    typography: "{typography.library-action}"
    rounded: "{rounded.capsule}"
    padding: "6px 10px"
    height: "38px"
  button-record:
    backgroundColor: "{colors.soft-fill}"
    textColor: "{colors.paper}"
    typography: "{typography.library-action}"
    rounded: "{rounded.capsule}"
    padding: "6px 10px"
    height: "38px"
  button-soft-hover:
    backgroundColor: "{colors.soft-hover}"
  button-play:
    textColor: "{colors.key-ink}"
    rounded: "{rounded.circle}"
    size: "46px"
  search:
    backgroundColor: "{colors.field}"
    textColor: "{colors.paper}"
    rounded: "{rounded.search}"
    padding: "8px 8px 8px 35px"
  editor-tabs:
    textColor: "{colors.muted}"
    typography: "{typography.control}"
    rounded: "{rounded.capsule}"
    padding: "4px 13px"
    height: "33px"
  editor-tabs-active:
    textColor: "{colors.paper}"
  layer-toggle:
    textColor: "{colors.muted}"
    typography: "{typography.layer}"
    rounded: "{rounded.capsule}"
    padding: "4px 7px"
  recording-well:
    backgroundColor: "{colors.meter-well}"
    textColor: "{colors.paper}"
    rounded: "{rounded.meter}"
    padding: "{spacing.well}"
  dialog:
    width: "426px"
    textColor: "{colors.paper}"
    rounded: "{rounded.glass}"
    padding: "20px 24px 24px"
---

# Design System: Harmonia 2 · Liquid Glass

## Overview

**Creative North Star: "Liquid Glass"**

Harmonia keeps a recording, its waveform and its notes in one Windows 11 workspace. The library and playback controls pick up the blue and violet light at the edges of the window. Beneath the playhead, pitch rows and beat lines stay dark and still.

The same visual language serves a full arrangement and a single sung phrase. The inspector gives the current chord or pitch the largest type. Colored notes, a labeled keyboard and aligned time readouts let a player compare what they hear with the MIDI they will take into FL Studio.

**Key Characteristics:**

- Frosted controls around matte musical data.
- One color per musical part, paired with a readable name.
- Compact Vietnamese and English controls with stable musical notation.

## Colors

### Primary

- **Ice blue** marks the played part of the waveform, the active chord, keyboard focus and MIDI monitoring. The main action and play key use a brighter blue gradient with dark lettering.
- **Periwinkle** identifies chord notes and lit chord tones. The unplayed waveform uses two neighboring lavender tones.

### Secondary

- **Mint** identifies bass notes in an arrangement and the input level in the recording dialog.
- **Peach** carries melody notes through the roll, single-note inspector, piano key and velocity bar. In the waveform toolbar it also flags lower confidence.

### Tertiary

- **Rose** marks the microphone icon. A brighter **coral** dot accompanies the live recording label. Error text uses pale pink.

### Neutral

- **Pearl** carries titles, control labels and the timeline cursor. Softer blue grays carry times, instructions and search hints.
- **Midnight blue** grounds the waveform. Slate fills separate chord clips. Translucent blue-white rules divide the inspector, metadata and transport controls from neighboring content.

**The Three Parts Rule.** Keep chords periwinkle, bass mint and melody peach in the roll and its legend. Strike through the name of an excluded part.

## Typography

Use the local Segoe UI Variable Text family with Segoe UI and sans-serif fallbacks. The canvas draws in Segoe UI. Vietnamese accents need room above and below the baseline.

- **Current chord and sung note** (32 px, 640) lead the inspector. The chord scales down in compact views. The sung pitch stays peach.
- **Track name** (22 px, 620) and **dialog title** (17 px, 620) identify the active recording or task.
- **Body** (14 px, 400) sets the reading size. Library actions use the same size at 580.
- **Controls** (13 px, 550) become heavier for the main action (650). **Labels** (12 px) carry metadata and time. The roll uses compact pitch labels (11 px).

**The Clock Rule.** Use tabular numerals for time so the play position can advance without shifting nearby controls.

## Layout

The default library occupies 228 px. A 12 px outer gap and 24 px editor inset separate it from the track header and waveform. The playback shelf spans both columns (78 px high). Below the waveform, the workspace takes the remaining width beside a right inspector (25 vw, clamped to 295–390 px). Expanding the roll hides the inspector and shortens the waveform.

- At widths of 1550 px and above, the library grows to 250 px and the gap to 16 px.
- At 1240 px and below, the library narrows to 204 px. At 1100 px and below it becomes a 238 px overlay. The header offers a compact microphone button while the library is closed.
- At heights of 780 px and below, the playback shelf contracts to 66 px. At 665 px and below, it contracts to 58 px and the waveform to 132 px. Check both languages at the minimum window size (940 × 650 px).
- When the lower editor is 970 px wide or narrower, the preview control keeps its headphones icon and accessible name. Its visible label returns when space permits. Editor headers shrink to 45 px and then 41 px as the panel height crosses 330 px and 285 px.

## Elevation & Depth

The library, playback shelf and temporary overlays share directional inset highlights and a diffuse shadow. Their backing blurs the light field (26 px, 140% saturation). The recording dialog uses a denser blue tint over a dimmed workspace. In reduced transparency mode, use a solid blue base and remove the backdrop filter.

**The Matte Grid Rule.** Keep blur on surrounding controls. Draw the waveform, pitch rows and beat lines on steady dark grounds.

## Shapes

The playback shelf has the broadest corners (30 px). The library and dialogs use 24 px, the editor 21 px, the waveform 14 px and the roll 12 px. Capsule buttons sit beside round transport keys. Note blocks retain nearly square ends (up to 2 px rounding) so their start and end times remain clear.

## Components

### Main actions and playback

Save MIDI and the circular play key share a pale blue gradient, a lit top rim and a short shadow. Hover lightens the fill. Pressing an enabled button scales it to 98% and its icon to 91%. Most controls show a 2 px ice-blue focus outline with a 2 px offset. Disabled buttons and selects fade to 42% opacity.

### Library and fields

The original five-stroke Harmonia mark sits above two full-width actions. Open audio has a brighter fill than Record voice. A dark search field uses a leading magnifier and an ice-blue border on focus. The selected track has a translucent background, a lit top edge and a waveform icon. Hover or keyboard focus reveals removal in place of the duration.

### Workspace navigation

Piano roll, Chords and Stems use labeled icons. The active tab gets an inset highlight, brighter text and an ice-blue icon. The source selector switches among Audio → MIDI, Hum → MIDI and Arrangement. Preview changes what plays. Save MIDI writes the selected notes.

### Piano roll and inspector

In Arrangement, three labeled toggles control the visible parts. For a transcription, show the note count and engine in the same space. Audio → MIDI uses ice blue and Hum → MIDI uses peach. Print a pitch inside a note only when the block exceeds 30 px in width and reaches 10 px in height. Align both playheads to the same instant, allowing for the roll's keyboard gutter.

The chord inspector pairs the symbol with instrument choices and alternate chords. The voice inspector pairs the pitch with its time range, lit key, MIDI number, frequency and velocity. A small speaker button auditions the current selection.

### Recording dialog

A centered sheet (426 px wide) groups the microphone selector, status, elapsed time and input level. The level meter responds over 60 ms. The voice inspector's separate velocity bar responds over 120 ms. A deliberate start action changes the recording controls to discard or stop and create MIDI. The sheet enters over 170 ms from 6 px below its resting position. Reduced motion disables these transitions and the entrance animation.

## Do's and Don'ts

### Do

- Do use the same selected note source and enabled parts for MIDI preview and Save MIDI.
- Do keep the playhead tied to playback time when reducing motion.
- Do preserve song names, pitch spellings and chord symbols when changing language.

### Don't

- Don't use color alone to identify a layer or a recording state.
- Don't start the microphone when the recording dialog opens.
- Don't add imitation window controls inside the Windows frame.
