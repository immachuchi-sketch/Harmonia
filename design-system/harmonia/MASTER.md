# Harmonia desktop design system

## Principles

The recording is the workspace. Read song, time, current harmony and next action in one glance. Use the native window frame. Never make analysis look more certain than it is. Keep the touchpoints for import, play, correction and export visible. Translation affects labels only. Play and edit operate on the same data in both languages.

## Color and materials

| Token | Value | Role |
| --- | --- | --- |
| Ground | #111317 | Main working surface |
| Rail | #191B20 | Persistent library, transport and floating panels |
| Rule | #30333B | Structure, track and beat dividers |
| Paper | #F1F3F6 | Primary type and piano natural keys |
| Signal | #82E2C7 | Active chord, primary actions, played waveform |
| Audio | #ADA5EA | Recorded waveform and chord tones |

Secondary text uses #A3A9B5. Reserve warm apricot for melody, selected loops or low-confidence cues. Use muted lavender, blue and apricot together with labels to identify regions. Leave large surfaces solid and align their seams. A raised plane is reserved for temporary menus, messages and dialogs. Corners are 4 px on slots, 6 px on controls, 10 px on dialogs, round on Play.

## Typography, spacing and motion

Use local Segoe UI Variable Text, Segoe UI, sans-serif. Labels and buttons 13–14 px, secondary data 12 px, track heading 22 px, chord grid 19 px and selected chord 32 px. Use tabular numerals on changing measurements. Controls are typically 32–36 px on desktop. Use a four-pixel baseline, 8 px among controls and 20–24 px insets. Match header and transport across all states.

Pointer feedback 110 ms, color transitions 150 ms, dialog entry 170 ms ease-out. Never animate the time axis with CSS. Update the time cursor on the compositor, refresh musical data only as the visible interval or selection changes, and do no animation work while idle. Respect reduced motion and keyboard focus.

## Composition

Considered a vertical browser, central grid and full-height inspector. That squeezes the time axis on laptops. The selected layout gives time every available column inside the workspace, then splits notation from the voicing inspector. At narrow widths, the library collapses behind a single accessible button.

    Library     | Track name                Key  Tempo  Meter   Export
                | Progression                    Display   Zoom
                | Ruler / regions / waveform / chord changes
                | Chord sheet / piano roll / mixer  | Chord and notes
                | Four measures per line            | Instrument
    Playback    | Position and overview             | Speed pitch shift level

Drop independent tile outlines. Join four measures on a shared staff, connect playhead, current measure, keys and voicing by one signal color. Use a functional thumbnail of the actual track, with neutral file notation where no measurements exist. Preserve a quiet and direct file-open state if nothing is loaded.
