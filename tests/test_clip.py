"""Round-trip the MIDI clips users import into a DAW, without an audio device."""
from copy import deepcopy

import mido
import numpy as np
import pytest

from harmonia import SR, clip
from harmonia.database import Library


@pytest.fixture
def score():
    return {
        "mode": "Balanced", "key": "D", "scale": "Minor", "engine": "CPU",
        "bpm": 90, "meter": "6/8", "duration": 4,
        "chords": [
            dict(start=0, end=1, notes=[50, 53, 57]),
            dict(start=1, end=1.5, notes=[]),
            dict(start=1.5, end=2, notes=[48, 52, 55]),
        ],
        "bass": [dict(start=.25, end=2, note=38)],
        "melody": [dict(start=.5, end=.75, note=69)],
    }


@pytest.fixture
def parts():
    return {
        "hum": {"notes": [dict(start=.5, end=1.25, note=69, velocity=103)]},
        "poly": {"notes": [
            dict(start=.25, end=1.5, note=62, velocity=66),
            dict(start=.25, end=1., note=65, velocity=97),
        ]},
    }


def readback(path, score, groups):
    clip.write(path, score, groups)
    mid = mido.MidiFile(path)
    assert mid.ticks_per_beat == 960
    assert not any(m.type == "program_change" for tr in mid.tracks for m in tr)
    metadata = mid.tracks[0]
    assert [m.tempo for m in metadata if m.type == "set_tempo"] == [666667]
    assert [(m.numerator, m.denominator) for m in metadata
            if m.type == "time_signature"] == [(6, 8)]
    assert mid.length == pytest.approx(4., abs=.00036)
    return mid


def events(track, channel):
    elapsed = 0
    messages = []
    held = set()
    for m in track:
        assert m.time >= 0
        elapsed += m.time
        if m.is_meta:
            continue
        assert m.channel == channel
        if m.type == "note_on":
            assert m.note not in held and m.velocity > 0
            held.add(m.note)
        else:
            assert m.type == "note_off" and m.velocity == 0
            held.remove(m.note)
        messages.append((elapsed, m.note, m.velocity))
    assert not held
    assert track[-1].type == "end_of_track" and elapsed == 5760
    return messages


@pytest.mark.parametrize("source, name, expected", [
    ("hum", "Voice", [(720, 71, 103), (1800, 71, 0)]),
    ("poly", "Audio", [(360, 64, 66), (360, 67, 97), (1440, 67, 0), (2160, 64, 0)]),
    ("arrangement", "Melody", [(720, 71, 88), (1080, 71, 0)]),
])
def test_single_part_smf0(tmp_path, score, parts, source, name, expected):
    original = deepcopy((score, parts))
    groups = clip.select(score, parts, source, ["melody"], shift=2)
    assert (score, parts) == original
    mid = readback(tmp_path / "Giai điệu.mid", score, groups)
    assert mid.type == 0 and [t.name for t in mid.tracks] == [name]
    assert events(mid.tracks[0], 0) == expected


def test_separate_arrangement_tracks_smf1(tmp_path, score):
    groups = clip.select(score, {}, "arrangement", ["melody", "bass", "chords"], shift=-2)
    mid = readback(tmp_path / "parts.mid", score, groups)
    assert mid.type == 1
    assert [t.name for t in mid.tracks] == ["Tempo", "Chords", "Bass", "Melody"]
    assert all(m.is_meta for m in mid.tracks[0])
    assert events(mid.tracks[1], 0) == [
        (0, 48, 88), (0, 51, 88), (0, 55, 88),
        (1440, 48, 0), (1440, 51, 0), (1440, 55, 0),
        (2160, 46, 88), (2160, 50, 88), (2160, 53, 88),
        (2880, 46, 0), (2880, 50, 0), (2880, 53, 0),
    ]
    assert events(mid.tracks[2], 1) == [(360, 36, 88), (2880, 36, 0)]
    assert events(mid.tracks[3], 2) == [(720, 67, 88), (1080, 67, 0)]


def test_same_tick_collisions_and_restrikes(tmp_path, score):
    # Two attacks collapse to one MIDI tick. Keep the louder, longer event.
    # A later attack of the same pitch must first end the active note.
    notes = [(.75, 1.25, 60, 143), (0, .25, 60, 50), (.0001, 1, 60, 85),
             (1.25, 1.25001, 60, 0), (1.5, 1.6, 60, 20)]
    mid = readback(tmp_path / "attacks.mid", score, [("Audio", notes)])
    assert events(mid.tracks[0], 0) == [
        (0, 60, 85), (1080, 60, 0), (1080, 60, 127), (1800, 60, 0),
        (1800, 60, 1), (1801, 60, 0), (2160, 60, 20), (2304, 60, 0),
    ]


def test_selection_guards(score, parts):
    score["melody"] = []
    assert [n for n, _ in clip.select(score, {}, "arrangement", ["bass", "melody"])] == ["Bass"]
    for source in ("hum", "poly", "arrangement", "invalid"):
        with pytest.raises(ValueError, match="Chưa tìm thấy nốt"):
            clip.select(score, {"hum": {"notes": []}}, source, ["melody"])
    for pitch, shift in ((127, 1), (0, -1)):
        parts["hum"]["notes"][0]["note"] = pitch
        with pytest.raises(ValueError, match="MIDI"):
            clip.select(score, parts, "hum", [], shift)


def test_monitor_seek_and_release():
    monitor = clip.Monitor([("Voice", [(.25, 2.985, 69, 98)])])
    whole = monitor.render(0, 4 * SR)
    assert whole.shape == (4 * SR, 2) and whole.dtype == np.float32
    assert np.array_equal(whole[:, 0], whole[:, 1])
    assert np.isfinite(whole).all() and np.abs(whole).max() <= 1
    assert not whole[:SR // 4].any()
    assert np.argmax(abs(np.fft.rfft(whole[SR:2*SR, 0]))) == 440
    assert whole[3*SR:3*SR+100].any()
    assert not whole[round(2.985*SR) + monitor.release:].any()
    cuts = [0, SR - 1, SR + 7, 2 * SR, 2 * SR + 200, 3 * SR, 4 * SR]
    # Read pieces in reverse order to prove a seek needs no earlier playback.
    chunks = [monitor.render(a, b) for a, b in reversed(list(zip(cuts, cuts[1:])))]
    np.testing.assert_array_equal(np.concatenate(chunks[::-1]), whole)
    assert monitor.render(SR, SR).shape == (0, 2)
    assert not monitor.render(24 * SR, 25 * SR).any()


def test_monitor_velocity_and_mixed_parts():
    low = ("Voice", [(0, .8, 69, 25)])
    high = ("Voice", [(0, .8, 69, 100)])
    quiet = clip.Monitor([low]).render(0, SR)
    loud = clip.Monitor([high]).render(0, SR)
    assert 0 < np.linalg.norm(quiet) < np.linalg.norm(loud)
    mixed = clip.Monitor([high, ("Bass", [(0, .8, 45, 100)])]).render(0, SR)
    spectrum = abs(np.fft.rfft(mixed[:, 0]))
    assert spectrum[110] > .5 * spectrum.max() and spectrum[440] > .5 * spectrum.max()


def test_note_cache_is_independent_and_deleted_per_song(tmp_path, score, parts):
    library = Library(tmp_path)
    path = tmp_path / "Thu thử.wav"
    path.touch()
    library.put("song", path, score, .14)
    assert library.notes("song", "poly") is None
    for mode in ("poly", "hum"):
        library.notes("song", mode, parts[mode])
    library.notes("other", "poly", parts["poly"])
    edited = dict(score, bpm=122)
    library.put("song", path, edited)
    reopened = Library(tmp_path)
    assert reopened.notes("song", "hum") == parts["hum"]
    assert reopened.notes("song", "poly") == parts["poly"]
    reopened.notes("song", "poly", {"notes": []})
    assert library.notes("song", "poly") == {"notes": []}
    assert library.notes("song", "hum") == parts["hum"]
    assert library.get("song", "Balanced") == edited
    assert library.get("song", "Balanced", original=True) == score
    library.remove("song")
    assert reopened.notes("song", "hum") is None
    assert reopened.notes("song", "poly") is None
    assert reopened.notes("other", "poly") == parts["poly"]
    assert reopened.get("song", "Balanced") is None and path.exists()
