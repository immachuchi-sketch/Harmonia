"""Regression checks for WebView resources, waveform extraction and UI state."""
import json
import numpy as np
import pytest
from harmonia import interface,SR


def test_local_assets_and_script_order():
    html=interface.page()
    assert "/*STYLE*/" not in html and "/*APP*/" not in html
    assert html.index("const strings=")<html.index("function timeline()")<html.index("function showTab(")<html.index("async function boot(")
    assert "<script src=" not in html and "connect-src 'none'" in html


def test_preferences_roundtrip(tmp_path,monkeypatch):
    monkeypatch.setattr(interface,"HOME",tmp_path)
    initial=interface.preferences()
    assert initial["language"]=="vi" and initial["first"] is True and initial["glass"]=="smoked"
    interface.preferences({"language":"en","glass":"smoked","last":"x"*64,"ignored":2,"first":False})
    interface.preferences({"language":"fr","glass":"heavy","rail":False,"last":"a"*65,"first":"true"})
    values={"language":"en","glass":"smoked","last":"x"*64,"rail":False,"first":False}
    assert interface.preferences()==values
    path=tmp_path/"interface.json"
    assert json.loads(path.read_text())==values
    path.write_text("invalid")
    assert interface.preferences()==initial


def test_preferences_upgrade(tmp_path,monkeypatch):
    monkeypatch.setattr(interface,"HOME",tmp_path)
    path=tmp_path/"interface.json"
    for prior in ({"language":"en"},{"language":"en","glass":None}):
        path.write_text(json.dumps(prior))
        loaded=interface.preferences()
        assert loaded["language"]=="en" and loaded["glass"]=="smoked"
    interface.preferences({"glass":"smoked"})
    interface.preferences({"glass":"clear"})
    assert interface.preferences()=={**loaded,"glass":"clear"}


def test_waveform_stereo_and_zoom():
    samples=np.zeros((200,2),"f4")
    samples[40:42]=[[.75,-1],[0,.5]]
    values=interface.waveform(samples,40/SR,104/SR,32)
    assert len(values)==32
    assert values[0][:2]==[22500,-30000]
    assert values[0][2]==pytest.approx(30000*np.sqrt((.75**2+1+.25)/4),abs=1)
    assert values[1:]==[[0]*3]*31
    assert len(interface.waveform(samples,-1,3,300))==len(samples)


def test_waveform_bounds():
    assert interface.waveform(None,0,1,400)==[]
    data=np.ones((5000,2),"f4")
    assert interface.waveform(data,1,0,0)==[]
    assert len(interface.waveform(data,0,1,500000))==4800
    assert interface.waveform(data,0,1/SR,100)==[[30000]*3]
