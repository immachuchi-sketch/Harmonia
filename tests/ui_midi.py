"""Windows MIDI integration smoke test. Run python -m tests.ui_midi <scratch dir>.

Drive real WebView2 controls, the PCM decoder, both transcription engines,
monitor synthesis and SMF writer. Replace both sound devices and file dialogs.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace

import mido
import numpy as np

PITCHES = [60, 62, 64, 67, 65, 64, 62, 60]
RATE = 48000


def phrase():
    t = np.arange(int(.52 * RATE)) / RATE
    attack = np.clip(t / .025, 0, 1) * np.clip((.52 - t) / .04, 0, 1)
    parts = []
    for n in PITCHES:
        frequency = 440 * 2 ** ((n - 69) / 12)
        phase = 2 * np.pi * frequency * t + .11 * np.sin(2 * np.pi * 5 * t)
        y = .38 * attack * (np.sin(phase) + .17 * np.sin(2 * phase))
        parts.extend([np.zeros(int(.105 * RATE)), y])
    return np.concatenate(parts).astype("f4")[:, None]


class VirtualMic:
    opened = []

    def __init__(self, callback, **settings):
        assert settings["channels"] == 1 and settings["samplerate"] == RATE
        self.active = False
        self.callback = callback
        self.opened.append(self)

    def start(self):
        self.active = True

    def feed(self):
        assert self.active
        data = phrase()
        for i in range(0, len(data), 1024):
            chunk = data[i:i + 1024]
            self.callback(chunk, len(chunk), None, False)

    def close(self):
        self.active = False


class SilentOutput:
    def __init__(self, samplerate, **settings):
        self.rate = samplerate

    def start(self):
        pass

    def write(self, block):
        time.sleep(len(block) / self.rate)

    def close(self):
        pass


def screenshot(window, path):
    from System import Action
    from System.IO import FileMode, FileStream
    from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat as Fmt

    time.sleep(.5)
    stream = FileStream(str(path), FileMode.Create)
    tasks = []

    def capture():
        tasks.append(window.native.webview.CoreWebView2.CapturePreviewAsync(Fmt.Png, stream))

    try:
        window.native.Invoke(Action(capture))
        assert tasks[0].Wait(12000), path
    finally:
        stream.Close()
    assert path.stat().st_size > 1000, path


def read_notes(path, expected_type):
    midi = mido.MidiFile(str(path))
    assert midi.type == expected_type and midi.ticks_per_beat == 960
    assert any(msg.type == "set_tempo" for msg in midi.tracks[0])
    assert any(msg.type == "time_signature" for msg in midi.tracks[0])
    pitches = []
    for track in midi.tracks:
        active = {}
        now = 0
        for msg in track:
            now += msg.time
            if msg.type == "note_on" and msg.velocity:
                assert msg.note not in active
                active[msg.note] = now
                pitches.append(msg.note)
            elif msg.type in ("note_on", "note_off"):
                assert active.pop(msg.note) < now
        assert not active
    assert pitches
    return midi, pitches


def run(base):
    base.mkdir(parents=True, exist_ok=True)
    if any(base.iterdir()):
        base = Path(tempfile.mkdtemp(dir=base, prefix="qa-midi-"))
    home = base / "library"
    home.mkdir()
    os.environ["HARMONIA_HOME"] = str(home)
    (home / "interface.json").write_text('{"first":false,"language":"vi"}', encoding="utf8")
    import webview
    import main
    from harmonia import HOME, microphone, playback, practice
    assert HOME == home
    report = base / "ui.txt"
    source = base / "Mưa qua hiên.wav"
    practice.practice(source)
    endpoint = dict(name="Studio Mic", index=0, hostapi=0, max_input_channels=1,
                    default_samplerate=RATE)
    microphone.sd = SimpleNamespace(
        query_devices=lambda *a, **kw: endpoint if a or kw else [endpoint],
        query_hostapis=lambda: [{"name": "Test"}],
        InputStream=VirtualMic,
        PortAudioError=RuntimeError,
    )
    playback.sd = SimpleNamespace(OutputStream=SilentOutput)

    def record(value):
        with report.open("a", encoding="utf8") as log:
            print(value, file=log, flush=True)

    def check(studio):
        w = webview.windows[0]
        js = w.evaluate_js

        def expect(condition, timeout=8):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                if js("Boolean(" + condition + ")"):
                    return
                time.sleep(.08)
            raise AssertionError(condition + " / " + js("document.body.innerText.slice(-700)"))

        def click(selector):
            sel = "document.querySelector(" + json.dumps(selector) + ")"
            expect(f"{sel} && !{sel}.disabled")
            js(sel + ".click()")

        def change(selector, value, event="change"):
            js(f"""{{let el=document.querySelector({json.dumps(selector)});
                el.value={json.dumps(value)};el.dispatchEvent(new Event('{event}',{{bubbles:true}}))}}""")

        def snap(name):
            screenshot(w, base / (name + ".png"))
            record([name, js("""[innerWidth,innerHeight,...['body','footer','#roll','#inspector']
                 .map(k=>{const e=document.querySelector(k);return [e.scrollWidth-e.clientWidth,
                 e.scrollHeight-e.clientHeight]})]""")])

        def save(name, kind):
            path = base / (name + ".mid")
            w.create_file_dialog = lambda *a, **kw: str(path)
            click("#saveMidi")
            end = time.monotonic() + 10
            while not path.exists() and time.monotonic() < end:
                time.sleep(.07)
            assert path.is_file(), js("document.body.innerText.slice(-500)")
            midi, pitches = read_notes(path, kind)
            record(f"{name}.mid / SMF {midi.type} / {len(pitches)} notes")
            return midi, pitches

        def open_audio():
            w.create_file_dialog = lambda *a, **kw: [str(source)]
            click("[data-act=file]")
            expect("d && !d.voice && d.midi.poly?.notes.length && !busy", 60)
            expect("midiSource==='poly' && detail?.length")
            click("[data-tab=roll]")

        try:
            expect("typeof ready!=='undefined' && ready && document.body.classList.contains('ready')")
            assert not VirtualMic.opened
            open_audio()
            change("#scrub", 38600, "input")
            expect("Math.abs(pos-11.58)<.06")
            snap("poly")
            change("#vol", 0, "input")
            expect("!pending")
            assert studio.player.volume == 0
            click("#monitor")
            time.sleep(.35)
            assert studio.player.monitor is not None
            if not js("playing"):
                click("#play")
            expect("playing && pos>11.8")
            click("#play")
            expect("!playing")
            click("#monitor")
            time.sleep(.35)
            assert studio.player.monitor is None
            if js("playing"):
                click("#play")
                expect("!playing")
            _, played = save("poly", 0)
            assert sorted(played) == sorted(js("d.midi.poly.notes.map(n=>n[2])"))
            change("#source", "arrangement")
            expect("midiSource==='arrangement'")
            click("[data-act=language]")
            expect("document.documentElement.lang==='en'")
            snap("arrangement")
            before = js("document.querySelector('#notes').clientWidth")
            click("#fullRoll")
            expect(f"document.querySelector('#notes').clientWidth>{before}")
            snap("expanded")
            click("#fullRoll")
            expect(f"document.querySelector('#notes').clientWidth==={before}")
            midi, _ = save("arrangement", 1)
            assert [tr.name for tr in midi.tracks[1:]] == ["Chords", "Bass", "Melody"]
            assert {m.channel for tr in midi.tracks for m in tr if m.type == "note_on"} == {0, 1, 2}
            click("[data-layer='0']")
            click("[data-layer='1']")
            expect("activeGroups.length===1&&activeGroups[0]==='melody'")
            _,melody=save("melody",0)
            assert melody==js("d.melody.map(n=>n.note)")
            change("#source","hum")
            expect("midiSource==='hum'&&d.midi.hum&&!busy&&!loadingSource",30)
            change("#source","arrangement")
            click("[data-layer='0']")
            click("[data-layer='1']")
            click("[data-act=language]")
            expect("document.documentElement.lang==='vi'")
            click("[data-act=mic]")
            expect("document.querySelector('dialog').open && document.querySelector('#micDevice')")
            assert not VirtualMic.opened
            click("#accept")
            end = time.monotonic() + 6
            while not VirtualMic.opened and time.monotonic() < end:
                time.sleep(.08)
            assert VirtualMic.opened
            device = VirtualMic.opened[-1]
            device.feed()
            assert studio.mic.state()["level"] > 0
            snap("microphone")
            click("#accept")
            expect("d?.voice && d.midi.hum?.notes.length && !busy && midiSource==='hum'", 45)
            assert not device.active
            take = studio.path
            assert take.exists() and take.parent == studio.takes
            assert len(studio.db.songs()) == 1
            change("#scrub",6800,"input")
            expect("pos>.3&&vocalIndex===0")
            snap("voice")
            w.resize(955,670)
            time.sleep(.4)
            snap("voiceSmall")
            expect("document.querySelector('#voiceInspector').scrollHeight<=document.querySelector('#voiceInspector').clientHeight")
            w.resize(1360,870)
            click("[data-act=next]")
            expect("vocalIndex===1")
            click("[data-act=prev]")
            expect("vocalIndex===0")
            _, hummed = save("voice", 0)
            assert hummed == PITCHES, hummed
            open_audio()
            assert not take.exists() and source.exists()
            click("[data-act=mic]")
            expect("document.querySelector('dialog').open")
            click("#accept")
            expect("recording")
            device=VirtualMic.opened[-1]
            click(".buttons [data-act=close]")
            expect("!recording")
            time.sleep(.3)
            assert not device.active and not studio.capturing
            record("Reopen, monitor, isolated synthetic microphone and discard OK")
            record("OK")
        except Exception:
            record(traceback.format_exc())
        finally:
            w.destroy()

    create, start = webview.create_window, webview.start
    studios = []
    def isolated(*a, **kw):
        studios.append(kw["js_api"]._studio)
        return create(*a, focus=False, **kw)
    webview.create_window = isolated
    webview.start = lambda **kw: start(lambda: check(studios[0]), **kw)
    main.main()
    if not report.read_text(encoding="utf8").endswith("OK\n"):
        raise SystemExit(1)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
