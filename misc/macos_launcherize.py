#!/usr/bin/env python3
"""Turn py2app satellite apps into signable thin launchers (macOS).

py2app builds each DisplayCAL tool (3D LUT Maker, Curve Viewer, ...)
as a small app whose Contents are mostly symlinks into the sibling
DisplayCAL.app (``../../../DisplayCAL.app/Contents/...``).  Ad-hoc
signing tolerates that layout, but Developer ID codesign refuses to
seal a bundle containing symlinks whose destinations are outside the
bundle ("invalid destination for symbolic link in bundle"), which
breaks notarization.

This script rewrites every ``*.app`` in the given folder except
``DisplayCAL.app`` itself, in place, so that it contains no symlinks:

* every symlink is removed (the bundle keeps only its real files:
  Info.plist, the py2app stub binary, Contents/MacOS/python, main.py,
  __boot__.py, site.pyc and its icon);
* a real copy of the stdlib zip (``lib/python311.zip``) is placed in
  the satellite's own Resources/lib, because the py2app stub points
  PYTHONHOME at the satellite's Resources and the interpreter needs
  the stdlib zip there before any boot code runs;
* a real copy of the ``zlib`` extension module is placed in the
  satellite's Resources, because zipimport needs zlib during
  interpreter startup (init_fs_encoding) to decompress the stdlib zip;
* a real copy of libpython (the file the satellite's
  Frameworks/libpython*.dylib symlink pointed at in the sibling
  DisplayCAL.app, ~14 MB) is placed at that same path inside the
  satellite: the py2app stub only accepts a PyRuntimeLocations
  runtime inside its own bundle (a sibling path, even at the
  correct relative depth, is rejected with "A Python runtime not
  could be located" -- measured), so Info.plist stays byte-identical;
* a real copy of the ``xrc`` directory is placed in Resources,
  because DisplayCAL.config treats an app bundle as ISAPP only when
  ``Contents/Resources/xrc`` exists (multiprocessing spawn children
  do not run the satellite's __boot__.py, so this must hold for them
  too);
* Contents/MacOS/python (sys.executable; used by multiprocessing
  spawn) has its Python.framework load command rewritten with
  install_name_tool to the sibling framework, so a spawned child
  loads the sibling's framework directly;
* real copies of the loose Frameworks dylibs that the sibling's
  extension modules link as @executable_path/../Frameworks/...
  (censused with otool at transform time; for Beta 2: libcrypto.3,
  libssl.3, libncursesw.5, libtcl8.6, libtk8.6 -- those names are
  absolute once @executable_path expands to the satellite, so no
  boot-time search-path fix can redirect them to the sibling);
* __boot__.py gets a bootstrap block (right after _reset_sys_path())
  that, at runtime on the user's machine, resolves the sibling
  DisplayCAL.app relative to the satellite's own bundle location and
  repoints RESOURCEPATH/PYTHONHOME/PYTHONPATH, sys.prefix and
  sys.base_prefix at the sibling's Resources, rewrites sys.path
  entries from the satellite's Resources to the sibling's, and patches
  DisplayCAL.config's PYDIR/DATA_DIRS to the sibling Resources so
  language/theme/data files are found (config.PYNAME stays the
  satellite's own name, preserving per-tool single-instance locks).
  If the sibling DisplayCAL.app is missing, the bootstrap prints an
  explanation and exits non-zero instead of crash-looping.

DisplayCAL.app is never modified.  The script is idempotent: a
second run leaves an already-transformed folder unchanged.

Usage: python3 misc/macos_launcherize.py <folder-containing-the-apps>
"""

import os
import re
import shutil
import subprocess
import sys

MAIN_APP = "DisplayCAL.app"
BOOT_MARKER = "nbc-launcherize"

# Injected into each satellite's __boot__.py, immediately after the
# _reset_sys_path() call.  Runs before _chdir_resource(), before
# _setup_ctypes()/_setup_openssl()/_boot_tkinter() (which all derive
# paths from RESOURCEPATH) and before main.py is exec'd by _run().
BOOTSTRAP = r'''

# --- nbc-launcherize: thin-launcher bootstrap -----------------------------
# Added by misc/macos_launcherize.py.  This satellite is a thin launcher:
# it owns no Python library, only the sibling DisplayCAL.app does.
# Resolve that sibling relative to this bundle at runtime and point
# every path the py2app boot sequence (and DisplayCAL itself) derives
# from RESOURCEPATH / sys.prefix at the sibling's Resources.
import os as _nbc_os
import sys as _nbc_sys


def _nbc_main_resources():
    _own = _nbc_os.path.abspath(_nbc_os.environ.get("RESOURCEPATH", ""))
    # <apps>/<Satellite>.app/Contents/Resources -> <apps>
    _apps = _nbc_os.path.dirname(
        _nbc_os.path.dirname(_nbc_os.path.dirname(_own))
    )
    _main_app = _nbc_os.path.join(_apps, "DisplayCAL.app")
    _main_res = _nbc_os.path.join(_main_app, "Contents", "Resources")
    if not _nbc_os.path.isdir(_main_res):
        print(
            "DisplayCAL.app not found next to this application "
            f"(expected at {_main_app}).\n"
            "This tool is part of the DisplayCAL bundle: keep it in "
            "the same folder as DisplayCAL.app and launch it again.",
            file=_nbc_sys.stderr,
        )
        raise SystemExit(1)
    return _own, _main_app, _main_res


_NBC_OWN_RES, _NBC_MAIN_APP, _NBC_MAIN_RES = _nbc_main_resources()


def _nbc_rewrite(paths, own, new):
    _own_real = _nbc_os.path.realpath(own)
    _out = []
    for _p in paths:
        if _p:
            _real = _nbc_os.path.realpath(_p)
            if _real == _own_real or _real.startswith(_own_real + _nbc_os.sep):
                _p = new + _real[len(_own_real):]
        if _p not in _out:
            _out.append(_p)
    return _out


_nbc_sys.path[:] = _nbc_rewrite(_nbc_sys.path, _NBC_OWN_RES, _NBC_MAIN_RES)
for _suffix in (
    "lib/python311.zip",
    "lib/python3.11",
    "lib/python3.11/lib-dynload",
    "lib/python3.11/setuptools/_vendor",
):
    _cand = _nbc_os.path.join(_NBC_MAIN_RES, _suffix)
    if _nbc_os.path.exists(_cand) and _cand not in _nbc_sys.path:
        _nbc_sys.path.append(_cand)
_nbc_sys.prefix = _NBC_MAIN_RES
_nbc_sys.base_prefix = _NBC_MAIN_RES
_nbc_os.environ["RESOURCEPATH"] = _NBC_MAIN_RES
_nbc_os.environ["PYTHONHOME"] = _NBC_MAIN_RES
_nbc_os.environ["PYTHONPATH"] = _NBC_MAIN_RES

# DisplayCAL.config derives PYDIR (and with it DATA_DIRS, where the
# lang/theme/ti1/ref data files are looked up) from sys.executable's
# bundle -- i.e. this satellite's Resources, which no longer holds
# the data.  Point it at the sibling's Resources.  PYNAME (from
# sys.executable) is deliberately left alone: it names this tool and
# keys the per-tool single-instance lock/IPC identity.
try:
    import DisplayCAL.config as _nbc_cfg

    _nbc_cfg.PYDIR = _NBC_MAIN_RES
    _nbc_cfg.ISAPP = True
    _nbc_cfg.DATA_DIRS = _nbc_rewrite(
        list(_nbc_cfg.DATA_DIRS), _NBC_OWN_RES, _NBC_MAIN_RES
    )
except Exception:
    pass
del _nbc_os, _nbc_sys
# --- end nbc-launcherize bootstrap ----------------------------------------
'''


def fail(msg):
    print(f"macos_launcherize: error: {msg}", file=sys.stderr)
    raise SystemExit(1)


def remove_symlinks(app):
    """Remove every symlink under app; return the count removed."""
    removed = 0
    for root, dirs, files in os.walk(app, followlinks=False):
        for name in list(dirs):
            path = os.path.join(root, name)
            if os.path.islink(path):
                os.unlink(path)
                dirs.remove(name)
                removed += 1
        for name in files:
            path = os.path.join(root, name)
            if os.path.islink(path):
                os.unlink(path)
                removed += 1
    return removed


def copy_real(src, dst):
    """Copy src (file or dir tree) to dst if dst does not exist yet."""
    if os.path.exists(dst):
        return False
    if os.path.isdir(src):
        shutil.copytree(src, dst)
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    return True


def patch_python_binary(app):
    """Point Contents/MacOS/python at the sibling Python framework."""
    path = os.path.join(app, "Contents", "MacOS", "python")
    if not os.path.isfile(path):
        fail(f"{path}: missing (expected the py2app interpreter binary)")
    with open(path, "rb") as f:
        data = f.read()
    if b"../../../DisplayCAL.app/Contents/Frameworks/" in data:
        return False
    match = re.search(rb"@executable_path/\.\./Frameworks/Python\.framework[^\x00]*", data)
    if not match:
        fail(f"{path}: no @executable_path Python.framework load command found")
    old = match.group(0).decode()
    # @executable_path is Contents/MacOS; the sibling app is three
    # levels up (MacOS -> Contents -> satellite .app -> apps folder).
    new = old.replace(
        "@executable_path/../Frameworks/",
        "@executable_path/../../../DisplayCAL.app/Contents/Frameworks/",
    )
    result = subprocess.run(
        ["install_name_tool", "-change", old, new, path],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        fail(
            f"install_name_tool failed for {path}:\n"
            f"{result.stdout}{result.stderr}"
        )
    return True


def patch_boot(app):
    path = os.path.join(app, "Contents", "Resources", "__boot__.py")
    if not os.path.isfile(path):
        fail(f"{path}: missing")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if BOOT_MARKER in text:
        return False
    anchor = "_reset_sys_path()\n"
    idx = text.find(anchor)
    if idx < 0:
        fail(f"{path}: anchor line {anchor.strip()!r} not found")
    idx += len(anchor)
    text = text[:idx] + BOOTSTRAP + text[idx:]
    # _run() locates main.py via RESOURCEPATH, which the bootstrap
    # repoints at the sibling; keep it reading this satellite's own
    # Resources (saved by the bootstrap) so the tool's own main.py
    # (with its tool argument) is the script that runs.
    run_anchor = '    base = os.environ["RESOURCEPATH"]'
    if run_anchor not in text:
        fail(f"{path}: _run() RESOURCEPATH line not found")
    text = text.replace(
        run_anchor,
        '    base = globals().get("_NBC_OWN_RES") or os.environ["RESOURCEPATH"]',
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


# Fallback if otool is unavailable (measured on the Beta 2 build:
# these are the only @executable_path/../Frameworks loads in the
# sibling library).
FALLBACK_FW_DEPS = {
    "libcrypto.3.dylib",
    "libncursesw.5.dylib",
    "libssl.3.dylib",
    "libtcl8.6.dylib",
    "libtk8.6.dylib",
}


def census_framework_deps(main_app):
    """Loose Frameworks dylibs the sibling's extensions link via
    @executable_path/../Frameworks/<name> (otool -L census)."""
    if shutil.which("otool") is None:
        return set(FALLBACK_FW_DEPS)
    lib_root = os.path.join(main_app, "Contents", "Resources", "lib")
    pattern = re.compile(rb"@executable_path/\.\./Frameworks/([^\s/]+)")
    deps = set()
    for root, _dirs, files in os.walk(lib_root):
        for name in files:
            if not name.endswith(".so"):
                continue
            path = os.path.join(root, name)
            try:
                out = subprocess.run(
                    ["otool", "-L", path], capture_output=True, timeout=60
                ).stdout
            except Exception:
                continue
            for match in pattern.finditer(out):
                dep = match.group(1).decode()
                if dep.endswith(".dylib"):
                    deps.add(dep)
    return deps or set(FALLBACK_FW_DEPS)


def launcherize(app, main_app, fw_deps):
    contents = os.path.join(app, "Contents")
    main_contents = os.path.join(main_app, "Contents")
    for rel in ("Resources/__boot__.py", "Resources/main.py", "MacOS/python", "Info.plist"):
        if not os.path.exists(os.path.join(contents, rel)):
            fail(f"{app}: expected file Contents/{rel} is missing")

    # Remember which libpython/zlib names the symlinks provided, so
    # the real files below land at exactly the paths the stub and
    # the interpreter startup look for.
    fw_dir = os.path.join(contents, "Frameworks")
    libpython_names = [
        n for n in os.listdir(fw_dir)
        if n.startswith("libpython") and n.endswith(".dylib")
    ] if os.path.isdir(fw_dir) else []
    res_dir = os.path.join(contents, "Resources")
    zlib_names = [
        n for n in os.listdir(res_dir)
        if n.startswith("zlib") and n.endswith(".so")
    ]

    removed = remove_symlinks(app)

    # Real PkgInfo (was a symlink into the main app).
    pkginfo = os.path.join(contents, "PkgInfo")
    if not os.path.exists(pkginfo):
        shutil.copy2(os.path.join(main_contents, "PkgInfo"), pkginfo)

    # Real stdlib zip: the interpreter needs it under PYTHONHOME
    # (this satellite's Resources) before __boot__.py runs.
    main_lib = os.path.join(main_contents, "Resources", "lib")
    zips = [n for n in sorted(os.listdir(main_lib)) if n.startswith("python") and n.endswith(".zip")]
    if not zips:
        fail(f"{main_lib}: no python*.zip found to copy")
    for name in zips:
        copy_real(
            os.path.join(main_lib, name),
            os.path.join(contents, "Resources", "lib", name),
        )

    # Real libpython at the path PyRuntimeLocations names (the stub
    # only accepts a runtime inside its own bundle).  Follow the
    # sibling's symlink chain to the real file and copy its bytes.
    main_fw = os.path.join(main_contents, "Frameworks")
    if not libpython_names:
        libpython_names = [
            n for n in sorted(os.listdir(main_fw))
            if n.startswith("libpython") and n.endswith(".dylib")
        ]
    for name in libpython_names:
        copy_real(
            os.path.realpath(os.path.join(main_fw, name)),
            os.path.join(contents, "Frameworks", name),
        )

    # Real copies of the Frameworks dylibs sibling extensions link
    # as @executable_path/../Frameworks/<name>: for a satellite
    # launch that prefix is the satellite's own bundle, so the
    # libraries must physically live there.
    for name in sorted(fw_deps):
        copy_real(
            os.path.realpath(os.path.join(main_fw, name)),
            os.path.join(contents, "Frameworks", name),
        )

    # Real zlib extension module in Resources (zipimport needs it
    # during interpreter startup; see module docstring).
    if not zlib_names:
        zlib_names = [
            n for n in sorted(os.listdir(os.path.join(main_contents, "Resources")))
            if n.startswith("zlib") and n.endswith(".so")
        ]
    for name in zlib_names:
        copy_real(
            os.path.join(main_contents, "Resources", name),
            os.path.join(contents, "Resources", name),
        )

    # Real xrc directory: DisplayCAL.config's ISAPP test looks for
    # Contents/Resources/xrc relative to sys.executable's bundle.
    copy_real(
        os.path.join(main_contents, "Resources", "xrc"),
        os.path.join(contents, "Resources", "xrc"),
    )

    # Drop the now-empty Frameworks directory and any stale signature
    # (signing regenerates _CodeSignature).
    frameworks = os.path.join(contents, "Frameworks")
    if os.path.isdir(frameworks) and not os.listdir(frameworks):
        os.rmdir(frameworks)
    codesig = os.path.join(contents, "_CodeSignature")
    if os.path.isdir(codesig):
        shutil.rmtree(codesig)

    changed = []
    if patch_python_binary(app):
        changed.append("Contents/MacOS/python load command")
    if patch_boot(app):
        changed.append("__boot__.py bootstrap")

    remaining = []
    for root, dirs, files in os.walk(app, followlinks=False):
        for name in dirs + files:
            path = os.path.join(root, name)
            if os.path.islink(path):
                remaining.append(path)
    if remaining:
        fail(f"{app}: symlinks remain: {remaining}")

    print(
        f"{os.path.basename(app)}: removed {removed} symlinks"
        + (f"; patched {', '.join(changed)}" if changed else "; already transformed")
    )


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    folder = argv[1]
    if not os.path.isdir(folder):
        print(f"macos_launcherize: error: {folder} is not a folder", file=sys.stderr)
        return 2
    main_app = os.path.join(folder, MAIN_APP)
    if not os.path.isdir(main_app):
        print(
            f"macos_launcherize: error: {MAIN_APP} not found in {folder}; "
            "refusing to run",
            file=sys.stderr,
        )
        return 2
    apps = sorted(
        os.path.join(folder, name)
        for name in os.listdir(folder)
        if name.endswith(".app")
        and name != MAIN_APP
        and os.path.isdir(os.path.join(folder, name))
    )
    if not apps:
        print(f"macos_launcherize: no satellite .app bundles in {folder}")
        return 0
    fw_deps = census_framework_deps(main_app)
    print(
        "macos_launcherize: sibling extensions link these Frameworks "
        f"dylibs via @executable_path: {', '.join(sorted(fw_deps))}"
    )
    for app in apps:
        launcherize(app, main_app, fw_deps)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
