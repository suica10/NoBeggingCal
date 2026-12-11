"""Audio backend initialization regressions."""

from __future__ import annotations

import importlib
import sys
import types
from types import SimpleNamespace

import pytest

from DisplayCAL import audio

pytest.importorskip("pyglet")


def test_init_pyglet_blocks_gstreamer_decoder(monkeypatch: pytest.MonkeyPatch) -> None:
    """pyglet must not load its GStreamer decoder (#1022).

    The decoder runs a GLib main loop on the default main context in a
    background thread, which then dispatches wx's GTK timers off the main
    thread.
    """
    monkeypatch.delitem(sys.modules, "pyglet.media.codecs.gstreamer", raising=False)
    # _init_pyglet() sets these, have monkeypatch restore them afterwards
    for name in ("_SERVER", "_LIB", "_LIB_VERSION"):
        monkeypatch.setattr(audio, name, getattr(audio, name))

    audio._init_pyglet()

    assert audio._LIB == "pyglet"
    assert sys.modules["pyglet.media.codecs.gstreamer"] is None
    with pytest.raises(ImportError):
        importlib.import_module("pyglet.media.codecs.gstreamer")


def _fake_driver(class_name: str, module: str) -> object:
    return type(class_name, (), {"__module__": module})()


def test_is_silent_pyglet_driver() -> None:
    """Only pyglet's silent driver class is detected as silent."""
    silent = _fake_driver("SilentDriver", "pyglet.media.drivers.silent.adaptation")
    assert audio._is_silent_pyglet_driver(silent) is True
    real = _fake_driver("OpenALDriver", "pyglet.media.drivers.openal.adaptation")
    assert audio._is_silent_pyglet_driver(real) is False
    assert audio._is_silent_pyglet_driver(None) is False


def _fake_pyglet(driver: object) -> types.ModuleType:
    pyglet = types.ModuleType("pyglet")
    pyglet.version = "2.1.19"
    pyglet.lib = SimpleNamespace(LibraryLoader=SimpleNamespace())
    pyglet.options = {}
    media = types.ModuleType("pyglet.media")
    media.get_audio_driver = lambda: driver
    pyglet.media = media
    return pyglet


@pytest.mark.parametrize(
    "driver",
    [
        _fake_driver("SilentDriver", "pyglet.media.drivers.silent.adaptation"),
        _fake_driver("OpenALDriver", "pyglet.media.drivers.openal.adaptation"),
    ],
    ids=("silent", "real"),
)
def test_init_pyglet_fails_over_when_driver_is_silent(
    monkeypatch: pytest.MonkeyPatch, driver: object
) -> None:
    """A silent pyglet driver must not count as a working backend (#454).

    With the silent driver, _init_pyglet clears _LIB/_SERVER so init()
    falls through to the next backend instead of swallowing the failure.
    """
    monkeypatch.setitem(sys.modules, "pyglet", _fake_pyglet(driver))
    monkeypatch.setattr(
        audio, "_import_pyglet_media_keeping_app_delegate", lambda: None
    )
    for name in ("_SERVER", "_LIB", "_LIB_VERSION"):
        monkeypatch.setattr(audio, name, getattr(audio, name))

    audio._init_pyglet()

    if audio._is_silent_pyglet_driver(driver):
        assert audio._LIB is None
        assert audio._SERVER is None
    else:
        assert audio._LIB == "pyglet"
        assert audio._SERVER is not None
