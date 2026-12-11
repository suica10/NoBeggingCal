"""SysTrayIcon window-procedure guard regressions (#573).

pywin32 requires message-map handlers (called directly from its WndProc)
to always return an int. The guard must log and fall back instead of
letting an exception escape or a None slip through.
"""

import sys
import types

for _name in ("win32api", "win32con", "win32gui"):
    sys.modules.setdefault(_name, types.ModuleType(_name))

from DisplayCAL import systrayicon  # noqa: E402
from DisplayCAL.systrayicon import SysTrayIcon, _wndproc_handler  # noqa: E402


class FakeTray:
    """Fake tray exercising the guard decorator directly."""

    @_wndproc_handler(0)
    def raising(self, hwnd, msg, wparam, lparam):
        """Always raises."""
        raise RuntimeError("boom")

    @_wndproc_handler(1)
    def returning_none(self, hwnd, msg, wparam, lparam):
        """Returns None."""
        return None

    @_wndproc_handler(0)
    def returning_int(self, hwnd, msg, wparam, lparam):
        """Returns an int."""
        return 7


def test_guard_returns_fallback_on_exception(capsys):
    """Exceptions are logged and replaced by the fallback int."""
    assert FakeTray().raising(0, 0, 0, 0) == 0
    captured = capsys.readouterr()
    assert "exception in window procedure" in captured.out
    assert "boom" in captured.err


def test_guard_returns_fallback_on_none():
    """A None return is replaced by the fallback int."""
    assert FakeTray().returning_none(0, 0, 0, 0) == 1


def test_guard_passes_through_int():
    """Int returns pass through unchanged."""
    assert FakeTray().returning_int(0, 0, 0, 0) == 7


def test_all_message_map_handlers_are_guarded():
    """All four SysTrayIcon message-map handlers carry the guard."""
    for name in ("OnCommand", "OnDestroy", "OnTaskbarCreated", "OnTaskbarNotify"):
        handler = SysTrayIcon.__dict__[name]
        assert hasattr(handler, "__wrapped__"), name


def test_on_destroy_still_posts_quit_when_destroy_fails(monkeypatch):
    """OnDestroy posts the quit message even if Destroy() raises."""
    posted = []
    monkeypatch.setattr(
        systrayicon.win32gui, "PostQuitMessage", posted.append, raising=False
    )
    icon = SysTrayIcon.__new__(SysTrayIcon)

    def boom():
        raise RuntimeError("destroy failed")

    icon.Destroy = boom
    assert icon.OnDestroy(0, 0, 0, 0) == 0
    assert posted == [0]
