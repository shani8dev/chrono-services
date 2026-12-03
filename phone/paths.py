"""Where the phone service keeps things, and an honest sentence for a missing helper.

The XDG homes are resolved per call, never at import, so a test (or a sandbox)
relocates everything by setting the variable. The phone link's identity lives
in the generic ~/.local/state/kdeconnect, where it always did: the phones that
paired with this computer know it by that, so it never moves.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

# the helper binaries this package runs, and the Arch package that has each
_PACKAGES = {
    "rtl_fm": "rtl-sdr",
    "rtl_test": "rtl-sdr",
    "ir-ctl": "v4l-utils",
    "ir-keytable": "v4l-utils",
    "nfc-list": "libnfc",
    "nfc-scan-device": "libnfc",
    "nfc-mfultralight": "libnfc",
    "nfc-emulate-forum-tag4": "libnfc",
    "adb": "android-tools",
    "scrcpy": "scrcpy",
    "bluetoothctl": "bluez-utils",
    "busctl": "systemd",
    "wpctl": "wireplumber",
    "pw-cat": "pipewire",
    "pw-play": "pipewire",
    "irsend": "lirc",
    "ffmpeg": "ffmpeg",
    "gatttool": "bluez-deprecated-tools",
}


def _home(var: str, *fallback: str) -> Path:
    configured = os.environ.get(var, "")
    if configured and os.path.isabs(configured):
        return Path(configured)
    return Path.home().joinpath(*fallback)


def data_home() -> Path:
    return _home("XDG_DATA_HOME", ".local", "share")


def state_home() -> Path:
    return _home("XDG_STATE_HOME", ".local", "state")


def config_home() -> Path:
    return _home("XDG_CONFIG_HOME", ".config")


#: The folder this service keeps its files in, under each XDG home.
APP = "chrono-phone"


def cache_home() -> Path:
    return _home("XDG_CACHE_HOME", ".cache")


def config_dir() -> Path:
    return config_home() / APP


def data_dir() -> Path:
    return data_home() / APP


def state_dir() -> Path:
    return state_home() / APP


def cache_dir() -> Path:
    return cache_home() / APP


#: What the shell's homes held for the phone before this service had its own
#: (the shell keeps its other files there, so only these move), and the new
#: name where one changed.
_FROM_SHELL = {
    "config": {"phone.json": "settings.json", "sip-accounts.json": None, "landline.json": None},
    "data": {"contacts": None, "calls.json": None, "landline-calls.json": None},
    "state": {"clipboard-origin.json": None},
    "cache": {"landline-contacts.json": None},
}


def migrate_old_state() -> None:
    """Move the earlier homes' files into this service's own, once, quietly.

    Before there was one phone service, Shani Link kept everything under
    ``shani-link/`` and the shell kept the phone's files beside its own under
    ``shani-shell/``. People upgrading keep their contacts, call history, line
    accounts and switches. Nothing is overwritten (what is already here wins),
    and a marker makes every later start a no-op. This is the only place the
    old folder names may appear.
    """
    marker = config_dir() / "migrated"
    if marker.exists():
        return
    homes = {"config": config_home(), "data": data_home(), "state": state_home(),
             "cache": cache_home()}
    try:
        for kind, home in homes.items():
            new = home / APP
            moves = [(home / "shani-shell" / name, new / (rename or name))
                     for name, rename in _FROM_SHELL[kind].items()]
            old_link = home / "shani-link"
            if old_link.is_dir():
                moves += [(entry, new / entry.name) for entry in old_link.iterdir()]
            for src, dst in moves:
                if src.exists() and not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(src), str(dst))
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
    except OSError:
        pass  # a migration must never stop the service from starting


def tool_missing(binary: str, purpose: str) -> str:
    """What could not be done, and which package would do it."""
    return f"Cannot {purpose}: `{binary}` is not installed (package: {_PACKAGES.get(binary, 'the one that provides it')})."
