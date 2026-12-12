---
name: "Harmonia 2.2.0 · Liquid Glass on Windows"
description: "Bilingual Windows workspace for chord detection, voice transcription and MIDI export."
colors:
  signal: "#a4e2ff"
  audio: "#c6baff"
  sage: "#79f3d1"
  amber: "#ffcb8c"
  paper: "#fbfcff"
  muted: "#edf3fb"
  rule: "#edf6ff30"
  danger: "#ffbdc0"
  wave: "#080c1852"
  glass: "#e9f4ff10"
  wash: "#0d13226e"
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
    fontSize: "1.25rem"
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
  frame:
    height: "38px"
    rounded: "{rounded.capsule}"
    textColor: "{colors.paper}"
    backgroundColor: "{colors.glass}"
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
    height: "37px"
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

# Harmonia 2.2.0 · Liquid Glass on Windows

The recording, waveform, chord lane and piano roll share one clock. Keep the music readable as the window moves across the desktop. Highlight changes in the recording without moving the controls a musician needs to reach.

## Window and layout

- Reserve 38 px for a floating title bar with the library toggle, analysis details and window controls. Empty space starts a native drag. Keep all eight resize edges available in the restored window.
- Use a 228 px library, a 58 px track header and a 74 px transport at the default size. The waveform spans the work area above the editor and inspector. Expanding the piano roll hides the inspector.
- Leave 12 px between surfaces. Allow 10 px on compact screens and 14 px on wide screens. At 1100 px or less, open the library as a drawer below the title bar. Retain the waveform, editor, inspector and transport at 940 × 650.
- Use 23 px corners on panels, 26 px on the transport, 13 px on waveform and roll frames, and a 12 px bezel around the keyboard. Keep Play circular and the segmented controls pill-shaped.

## Typography and color

Use local Segoe UI Variable Text with Segoe UI as the fallback. Check Vietnamese accents and English labels in both languages. Set chord and vocal pitch readouts at 32 px, track titles at 20 px, body text at 14 px, controls at 13 px and labels at 12 px. Tabular numerals keep changing times steady.

Use lavender for harmony, mint for bass and apricot for melody. Pair colors with labels and strike through muted layers. Ice blue marks played audio, the active chord and MIDI actions. Show a recording status and elapsed time beside the rose indicator. The current section adds a subtle tint to the workspace and transport through `--music-rgb`.

## How the glass works

Windows composites the live desktop behind a frameless WinForms window. The pywebview host keeps the WebView2 surface transparent. Use **Clear Liquid** by default and **Smoked Glass** for busy backgrounds. Preview either in **Settings → Glass mode**. Save the choice locally, or restore the previous tint on dismissal.

Inside WebView2, `ui/optics.js` builds a rounded rectangle or capsule normal map from each surface's size, radius and bevel. Red and green encode horizontal and vertical offsets. SVG `feImage` loads the map for `feDisplacementMap`. Keep the center neutral for ordinary panels and magnify the rail or waveform beneath a slider thumb. The filter samples only pixels rendered within Harmonia. Windows handles the visible desktop behind it.

In `ui/optics.css`, use a 1 px rim with a warm upper-left glint and cool inner reflection at the opposite edge. Give elevated surfaces a soft shadow. Keep a dark 32% backing behind waveform and piano roll data. Limit overlapping backdrop filters to two layers and leave blur radii constant.

## Interaction

- **Pointer.** Update the highlight once per animation frame on the active surface and control. Compress a pressed button to 97% and intensify its rim. Redraw only affected chord chips when the pointer crosses the timeline.
- **Tabs and instruments.** Move one shared lens per selector. Stretch it in transit and let it settle over the selected item in 320 ms. Enlarge the active label slightly. Measure button bounds again after resizing or switching languages.
- **Transport.** Preserve native range inputs for keyboard and assistive technology. Enlarge the handle on press and return it on release or cancellation. Open the Speed, Pitch and Transpose slider from its trigger. Show the pending value, apply once on confirmation and discard on Escape. Keep monitoring pitch separate from the transpose setting that changes exported notes.
- **Dialogs.** Expand from the triggering control when its position is known. Keep the source and selected layers consistent for MIDI preview and export. Start microphone recording only after explicit activation.

## Accessibility and performance

Keep keyboard focus visible. Respect reduced motion by skipping decorative transitions while the playhead continues to report playback time. Use solid surfaces when transparency is disabled, unavailable or incompatible with high contrast. Retain native range controls in forced colors.

Target 60 playback updates per second. Reuse the waveform envelopes, reveal the played portion by clipping and draw the cursor independently of the note grid. Cache optical maps and refresh them on size changes. Verify desktop composition with `tests.ui_native`, then check edge displacement, tab movement, slider expansion and compact layout with `tests.ui_optics`. Test both languages against light and dark backgrounds.
