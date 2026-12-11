import ctypes.util
import os

import pytest

from DisplayCAL import _setup
from DisplayCAL._setup import get_data


@pytest.mark.parametrize(
    "tgt_dir, key, pkgname, subkey, excludes",
    [["DisplayCAL", "doc", None, None, ["LICENSE.txt"]]],
)
def test_get_data_returns_relative_paths(tgt_dir, key, pkgname, subkey, excludes):
    """DisplayCAL._setup.get_data() returns relative paths."""
    result = get_data(tgt_dir, key, pkgname, subkey, excludes)
    all_paths = []
    for r in result:
        all_paths += r[1]
    assert all([not os.path.isabs(path) for path in all_paths])


def test_find_windows_openal_files_prefers_lib_dir(monkeypatch, tmp_path):
    """DLLs in DisplayCAL/lib win over find_library (#454)."""
    lib = tmp_path / "lib"
    lib.mkdir()
    (lib / "OpenAL32.dll").write_bytes(b"")
    (lib / "wrap_oal.dll").write_bytes(b"")
    monkeypatch.setattr(_setup, "pydir", str(tmp_path))
    monkeypatch.setattr(ctypes.util, "find_library", lambda name: f"found-{name}")
    assert _setup._find_windows_openal_files() == [
        str(lib / "OpenAL32.dll"),
        str(lib / "wrap_oal.dll"),
    ]


def test_find_windows_openal_files_without_wrap_oal(monkeypatch, tmp_path):
    """OpenAL32 alone is bundled when wrap_oal.dll is unavailable."""
    lib = tmp_path / "lib"
    lib.mkdir()
    (lib / "OpenAL32.dll").write_bytes(b"")
    monkeypatch.setattr(_setup, "pydir", str(tmp_path))
    monkeypatch.setattr(ctypes.util, "find_library", lambda name: None)
    assert _setup._find_windows_openal_files() == [str(lib / "OpenAL32.dll")]


def test_find_windows_openal_files_missing(monkeypatch, tmp_path):
    """No OpenAL anywhere on the build machine yields no files."""
    monkeypatch.setattr(_setup, "pydir", str(tmp_path))
    monkeypatch.setattr(ctypes.util, "find_library", lambda name: None)
    assert _setup._find_windows_openal_files() == []
