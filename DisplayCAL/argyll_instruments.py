"""Supported instruments and their properties for Argyll CMS.

It provides utilities for managing instrument names, removing vendor prefixes,
and mapping instrument names to canonical forms.
"""

from __future__ import annotations

import ctypes
import glob
import os
import re
import sys

from DisplayCAL.util_str import strtr

instruments = {
    # instrument names from Argyll source spectro/insttypes.c
    #
    # vid: USB Vendor ID
    #
    # pid: USB Product ID
    #
    # hid: Is the device a USB HID (Human Interface Device) class device?
    #
    # spectral: Does the instrument support spectral readings?
    #
    # adaptive_mode: Does the instrument support adaptive emissive readings?
    #
    # highres_mode: Does the instrument support high-res spectral readings?
    #
    # projector_mode: Does the instrument support a special projector mode?
    #
    # sensor_cal: Does the instrument need to calibrate its sensor by putting
    #             it on a reference tile or black surface?
    #             A value of False for sensor_cal means the instrument can be
    #             left on the display
    #             A value of True for sensor_cal means the instrument must be
    #             removed from the display for sensor calibration if it cannot
    #             be skipped
    #
    # skip_sensor_cal: Can the sensor calibration be skipped?
    #
    # integration_time: Approx. integration time (seconds) for black and white,
    #                   based on measurements on wide-gamut IPS display with
    #                   0.23 cd/m2 black and 130 cd/m2 white level, rounded to
    #                   multiple of .1 seconds.
    #                   Instruments which I don't own have been estimated.
    #
    # refresh: Can the instrument do refresh rate measurements?
    #
    # spectral_cal: Does the instrument support spectral sample (CCSS)
    #               calibration?
    #
    # A missing key, or a value of None, means unknown/not tested
    #
    # Instruments can have an id (short string) that is different than the
    # long instrument name. In case no id is given, the instrument name is
    # the same as the id.
    # TODO: Update instrument names from Argyll 2.3.0
    "DTP92": {
        "usb_ids": [{"vid": 0x0765, "pid": 0xD092, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "refresh": True,
    },
    "DTP94": {
        "usb_ids": [{"vid": 0x0765, "pid": 0xD094, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": False,
        "skip_sensor_cal": False,  # DTP94 instrument access fails
        # when using -N option to skip automatic sensor calibration
        # (dispread -D9 output: "Setting no-sensor_calibrate failed
        # with 'Unsupported function'")
        "integration_time": [4.0, 1.1],  # Estimated
        "refresh": True,
    },
    "Spectrolino": {
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
    },
    "SpectroScan": {
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
    },
    "SpectroScanT": {
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
    },
    "Spectrocam": {
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": None,
    },
    "i1 Display": {  # Argyll 1.3.5 and earlier
        "usb_ids": [{"vid": 0x0670, "pid": 0x0001, "hid": False}],
        "id": "i1D1",
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": False,
        "skip_sensor_cal": False,
        "integration_time": [4.0, 1.0],  # Using i1D2 values
        "refresh": True,
    },
    "i1 Display 1": {  # Argyll 1.3.6 and newer
        "usb_ids": [{"vid": 0x0670, "pid": 0x0001, "hid": False}],
        "id": "i1D1",
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": False,
        "integration_time": [4.0, 1.0],  # Using i1D2 values
        "refresh": True,
    },
    "i1 Display 2": {  # Argyll 1.3.6 and newer
        "usb_ids": [{"vid": 0x0971, "pid": 0x2003, "hid": False}],
        "id": "i1D2",
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": False,
        "skip_sensor_cal": False,  # i1 Display 2 instrument access fails
        # when using -N option to skip automatic sensor calibration
        # (dispread -D9 output: "Setting no-sensor_calibrate failed
        # with 'Unsupported function'")
        "integration_time": [4.0, 1.0],  # Measured
        "refresh": True,
    },
    "i1 DisplayPro, ColorMunki Display": {
        "usb_ids": [{"vid": 0x0765, "pid": 0x5020, "hid": True}],
        "id": "i1D3",
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": False,
        "skip_sensor_cal": False,
        "measurement_mode_map": {"c": "r", "l": "n"},
        "integration_time": [2.6, 0.2],  # Measured
        "refresh": True,
        "spectral_cal": True,
    },
    "i1 Monitor": {  # like i1Pro
        "usb_ids": [{"vid": 0x0971, "pid": 0x2001, "hid": False}],
        "spectral": True,
        "adaptive_mode": True,
        "highres_mode": True,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        "integration_time": [9.2, 3.9],  # Using i1 Pro values
        "refresh": True,
    },
    "i1 Pro": {
        "usb_ids": [{"vid": 0x0971, "pid": 0x2000, "hid": False}],
        "spectral": True,
        "adaptive_mode": True,
        "highres_mode": True,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        "integration_time": [9.2, 3.9],  # Measured (i1 Pro Rev. A)
        "refresh": True,
    },
    "i1 Pro 2": {
        "usb_ids": [{"vid": 0x0971, "pid": 0x2000, "hid": False}],
        "spectral": True,
        "adaptive_mode": True,
        "highres_mode": True,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        "integration_time": [9.2, 3.9],  # Using i1 Pro values
        "refresh": True,
    },
    "i1 Pro 3": {
        "usb_ids": [{"vid": 0x0765, "pid": 0x6009, "hid": False}],
        "spectral": True,
        "adaptive_mode": True,
        "highres_mode": True,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        "integration_time": [9.2, 3.9],  # Still just using i1 Pro values
        "refresh": True,
    },
    "ColorHug": {
        "usb_ids": [
            {"vid": 0x04D8, "pid": 0xF8DA, "hid": True},
            {"vid": 0x273F, "pid": 0x1001, "hid": True},
        ],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [1.8, 0.8],  # Measured (ColorHug #660)
        "refresh": True,
    },
    "ColorHug2": {
        "usb_ids": [{"vid": 0x273F, "pid": 0x1004, "hid": True}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [2.0, 0.6],  # Measured (ColorHug2 prototype #2)
        "refresh": True,
    },
    "ColorMunki": {
        "usb_ids": [
            {"vid": 0x0971, "pid": 0x2007, "hid": False},
            {"vid": 0x0765, "pid": 0x6008, "hid": False},  # ColorMunki i1Studio
        ],
        "spectral": True,
        "adaptive_mode": True,
        "highres_mode": True,
        "projector_mode": True,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        "integration_time": [9.2, 3.9],  # Using i1 Pro values
        "refresh": True,
    },
    "Colorimtre HCFR": {
        "usb_ids": [
            {"vid": 0x04DB, "pid": 0x005B, "hid": False},  # V3.1
            {"vid": 0x04D8, "pid": 0xFE17, "hid": False},  # V4.0
        ],
        "id": "HCFR",
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
    },
    "ColorMunki Smile": {  # Argyll 1.5.x and newer
        "usb_ids": [{"vid": 0x0765, "pid": 0x6003, "hid": False}],
        "id": "Smile",
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": False,
        "skip_sensor_cal": False,
        "integration_time": [4.0, 1.0],  # Using i1D2 values
    },
    "EX1": {
        "usb_ids": [{"vid": 0x2457, "pid": 0x4000, "hid": False}],
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        "integration_time": [9.2, 3.9],  # Using i1 Pro values
    },
    "K-10": {
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [1.1, 0.1],  # Using i1D3 values halved
        "refresh": True,
    },
    "Spyder1": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0100, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [10.5, 2.3],  # Using Spyder3 values
    },
    "Spyder2": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0200, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [10.5, 2.3],  # Using Spyder3 values
        "refresh": True,
    },
    "Spyder3": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0300, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "measurement_mode_map": {"c": "r", "l": "n"},
        "integration_time": [10.5, 2.3],  # Estimated
        "refresh": True,
    },
    "Spyder4": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0400, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "measurement_mode_map": {"c": "r", "l": "n"},
        "integration_time": [10.5, 2.3],  # Using Spyder3 values
        "refresh": True,
        "spectral_cal": True,
    },
    "Spyder5": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0500, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "measurement_mode_map": {"c": "r", "l": "n"},
        "integration_time": [10.5, 2.3],  # Using Spyder3 values
        "refresh": True,
        "spectral_cal": True,
    },
    "SpyderX": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0A00, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,  # Not yet officially, but likely supported in future
        "integration_time": [1.6, 1.6],
        "refresh": False,
    },
    "SpyderX2": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0A0B, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        # Theoretical: spydX2_reset (0.5s) + fixed integration (0.714s) = 1.214s
        "integration_time": [1.2, 1.2],
        "refresh": False,
    },
    "Spyder 2024": {
        "usb_ids": [{"vid": 0x085C, "pid": 0x0A0B, "hid": False}],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": True,
        "skip_sensor_cal": True,
        # Theoretical: spydX2_reset (0.5s) + fixed integration (0.714s) = 1.214s
        "integration_time": [1.2, 1.2],
        "refresh": False,
    },
    "Huey": {
        "usb_ids": [
            {"vid": 0x0971, "pid": 0x2005, "hid": True},
            {"vid": 0x0765, "pid": 0x5001, "hid": True},  # HueyL
            {"vid": 0x0765, "pid": 0x5010, "hid": True},  # HueyL
        ],
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [4.0, 1.0],  # Using i1D2 values
    },
    "specbos": {
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "measurement_mode_map": {"c": "r", "l": "n"},
        "integration_time": [3.3, 0.8],  # Estimated, VERY rough
        "refresh": True,
    },
    "specbos 1201": {
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [10.3, 2.8],  # Estimated, VERY rough
        "refresh": True,
    },
    "spectraval": {
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": False,
        "projector_mode": False,
        "sensor_cal": None,
        "skip_sensor_cal": None,
        "integration_time": [3.3, 0.8],  # Estimated, VERY rough
        "refresh": True,
    },
    "Dummy Meter / Hires & Projector": {
        # dummy instrument, just for testing
        "spectral": False,
        "adaptive_mode": False,
        "highres_mode": True,
        "projector_mode": True,
        "sensor_cal": False,
        "skip_sensor_cal": False,
    },
    "Dummy Spectro / Hires & Projector": {
        # dummy instrument, just for testing
        "spectral": True,
        "adaptive_mode": False,
        "highres_mode": True,
        "projector_mode": True,
        "sensor_cal": True,
        "skip_sensor_cal": True,
    },
    "Dummy Meter / Adaptive, Hires & Projector": {
        # dummy instrument, just for testing
        "spectral": False,
        "adaptive_mode": True,
        "highres_mode": True,
        "projector_mode": True,
        "sensor_cal": False,
        "skip_sensor_cal": False,
    },
    "Dummy Spectro / Adaptive, Hires & Projector": {
        # dummy instrument, just for testing
        "spectral": True,
        "adaptive_mode": True,
        "highres_mode": True,
        "projector_mode": True,
        "sensor_cal": True,
        "skip_sensor_cal": True,
    },
}

vendors = [
    "ColorVision",
    "Datacolor",
    "GretagMacbeth",
    "Hughski",
    "Image Engineering",
    "JETI",
    "Klein",
    "X-Rite",
    "Xrite",
]


def get_canonical_instrument_name(
    instrument_name: bytes | str,
    replacements: None | dict = None,
    inverse: bool = False,
) -> str:
    """Get canonical instrument name.

    This function removes vendor names from the instrument name and replaces
    the instrument name with a canonical name if it is found in the
    replacements dictionary.

    Args:
        instrument_name (bytes, str): Instrument name to be canonicalized.
        replacements (dict): Dictionary of replacements. The keys are the
            canonical names and the values are the instrument names to be
            replaced. If None, no replacements are made.
        inverse (bool): If True, the replacements are inverted. The keys are
            the instrument names and the values are the canonical names. If
            False, the replacements are not inverted. Default is False.

    Returns:
        str: Canonical instrument name.
    """
    replacements = replacements or {}
    if inverse:
        replacements = dict(zip(iter(replacements.values()), iter(replacements.keys())))
    return strtr(remove_vendor_names(instrument_name), replacements)


def remove_vendor_names(txt: str) -> str:
    """Remove vendor names from the instrument name.

    Args:
        txt (bytes, str): Instrument name to be processed.

    Returns:
        str: Instrument name without vendor names.
    """
    for vendor in vendors:
        if isinstance(txt, bytes):
            txt = re.sub(
                re.compile(re.escape(bytes(vendor, "utf-8")) + rb"\s*", re.I), b"", txt
            )
        elif isinstance(txt, str):
            txt = re.sub(re.compile(re.escape(vendor) + r"\s*", re.I), "", txt)
            txt = txt.strip()
    return txt


def _get_usb_ids_for_instrument(instrument_name: str) -> list[tuple[int, int]]:
    """Return ``(vid, pid)`` pairs known for ``instrument_name``."""
    canonical = get_canonical_instrument_name(instrument_name)
    usb_ids: list[tuple[int, int]] = []
    entry = instruments.get(instrument_name) or instruments.get(canonical)
    if entry and entry.get("usb_ids"):
        usb_ids.extend((usb["vid"], usb["pid"]) for usb in entry["usb_ids"])
        return usb_ids
    for key, info in instruments.items():
        if get_canonical_instrument_name(key) == canonical and info.get("usb_ids"):
            usb_ids.extend((usb["vid"], usb["pid"]) for usb in info["usb_ids"])
    return usb_ids


def _is_usb_device_present_win32(usb_ids: list[tuple[int, int]]) -> bool:
    """Fast check via cfgmgr32 whether any ``(vid, pid)`` is currently present."""
    cfgmgr32 = ctypes.windll.cfgmgr32
    cfgmgr32.CM_Get_Device_ID_List_SizeW.argtypes = [
        ctypes.POINTER(ctypes.c_ulong),
        ctypes.c_wchar_p,
        ctypes.c_ulong,
    ]
    cfgmgr32.CM_Get_Device_ID_List_SizeW.restype = ctypes.c_ulong
    cfgmgr32.CM_Get_Device_ID_ListW.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_wchar_p,
        ctypes.c_ulong,
        ctypes.c_ulong,
    ]
    cfgmgr32.CM_Get_Device_ID_ListW.restype = ctypes.c_ulong

    cm_getidlist_filter_present = 0x00000100
    buf_len = ctypes.c_ulong(0)
    cr = cfgmgr32.CM_Get_Device_ID_List_SizeW(
        ctypes.byref(buf_len), None, cm_getidlist_filter_present
    )
    if cr != 0 or buf_len.value == 0:
        return False
    buf = ctypes.create_unicode_buffer(buf_len.value)
    cr = cfgmgr32.CM_Get_Device_ID_ListW(
        None, buf, buf_len.value, cm_getidlist_filter_present
    )
    if cr != 0:
        return False
    raw = ctypes.wstring_at(buf, buf_len.value).upper()
    return any(f"VID_{vid:04X}&PID_{pid:04X}" in raw for vid, pid in usb_ids)


def _is_comport_present_win32(port_name: str) -> bool:
    """Check whether a Windows COM port currently exists in the registry."""
    import winreg

    target = port_name.upper()
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM"
        ) as key:
            idx = 0
            while True:
                try:
                    _name, value, _vtype = winreg.EnumValue(key, idx)
                except OSError:
                    break
                if isinstance(value, str) and value.upper() == target:
                    return True
                idx += 1
    except OSError:
        return False
    return False


def _is_usb_device_present_linux(usb_ids: list[tuple[int, int]]) -> bool:
    """Check sysfs whether any ``(vid, pid)`` USB device is currently present."""
    targets = set(usb_ids)
    for dev_dir in glob.glob("/sys/bus/usb/devices/*"):
        vid_path = os.path.join(dev_dir, "idVendor")
        pid_path = os.path.join(dev_dir, "idProduct")
        if not (os.path.isfile(vid_path) and os.path.isfile(pid_path)):
            continue
        try:
            with (
                open(vid_path, encoding="ascii") as vf,
                open(pid_path, encoding="ascii") as pf,
            ):
                vid = int(vf.read().strip(), 16)
                pid = int(pf.read().strip(), 16)
        except (OSError, ValueError):
            continue
        if (vid, pid) in targets:
            return True
    return False


def is_instrument_present(instrument_name: str) -> bool:
    """Return True if ``instrument_name`` appears to be connected right now.

    Uses lightweight OS queries (``cfgmgr32`` / ``SERIALCOMM`` on Windows,
    ``sysfs`` on Linux) so startup can skip a slow full Argyll port scan when
    the previously used device is still connected. Returns False if presence
    cannot be confirmed (causing a safe fallback to full port enumeration).
    """
    if not instrument_name or not instrument_name.strip():
        return False
    canonical = get_canonical_instrument_name(instrument_name)
    try:
        if sys.platform == "win32" and re.match(r"^COM\d+$", canonical, re.IGNORECASE):
            return _is_comport_present_win32(canonical)
        if sys.platform != "win32" and canonical.startswith("/dev/"):
            return os.path.exists(canonical)
        usb_ids = _get_usb_ids_for_instrument(instrument_name)
        if not usb_ids:
            return False
        if sys.platform == "win32":
            return _is_usb_device_present_win32(usb_ids)
        if sys.platform.startswith("linux"):
            return _is_usb_device_present_linux(usb_ids)
    except Exception:  # noqa: BLE001
        return False
    return False


def should_enumerate_ports_on_startup(
    cfg_instruments: list[str] | tuple[str, ...],
    last_instrument: str,
    force_skip: bool = False,
) -> bool:
    """Return True if a full Argyll port scan should run at startup.

    Skips the slow full port scan when the device used on the previous launch
    is still present; performs a full scan only if no previous device is
    recorded or the previous device is no longer connected.
    """
    if force_skip:
        return False
    if not cfg_instruments or not last_instrument:
        return True
    return not is_instrument_present(last_instrument)
