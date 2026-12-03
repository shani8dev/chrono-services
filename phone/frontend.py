"""Which window shows the phone: a desktop shell's own, or plain notifications.

The engines are the same on every desktop; what differs is who draws a ringing
call, whose name a notification carries, and which app a "Call back" button
opens. That is configuration, set by the package that provides the UI, never
code in the engines:

- ``shell``: the desktop shell draws the call card (``call_state``) and opens
  its own Calls and Messages through its IPC (Chrono Shell).
- ``desktop``: a ringing line is a desktop notification with Answer and Decline,
  and the buttons open a separate app (``open-command``, e.g. Shani Link's
  window) - GNOME, Plasma, COSMIC.

Files: ``*.conf`` in ``/usr/lib/chrono-services/phone.conf.d/`` (packages) and
``/etc/chrono-services/phone.conf.d/`` (the administrator), read in name order
with ``/etc`` last, so a later file wins key by key. ``CHRONO_PHONE_CONF_DIRS``
(colon-separated) replaces the directories, for tests. Lines are
``key = value``; ``#`` starts a comment.

Keys: ``frontend`` (shell | desktop, default desktop), ``app-name``,
``desktop-entry``, ``open-command`` (desktop: the app to open with
``--dial NUMBER`` or ``--message NUMBER``), ``shell-ipc`` (shell: the IPC
command, default ``qs``). ``CHRONO_PHONE_FRONTEND`` overrides ``frontend``.
"""

from __future__ import annotations

import os
from pathlib import Path

DIRS = ("/usr/lib/chrono-services/phone.conf.d", "/etc/chrono-services/phone.conf.d")
DEFAULTS = {
    "frontend": "desktop",
    "app-name": "Phone",
    "desktop-entry": "",
    "open-command": "",
    "shell-ipc": "qs",
}


def _dirs() -> "list[str]":
    named = os.environ.get("CHRONO_PHONE_CONF_DIRS", "")
    return [d for d in named.split(":") if d] if named else list(DIRS)


def load() -> "dict[str, str]":
    """The merged configuration; unreadable or malformed lines are skipped."""
    out = dict(DEFAULTS)
    for d in _dirs():
        try:
            files = sorted(p for p in Path(d).glob("*.conf") if p.is_file())
        except OSError:
            continue
        for f in files:
            try:
                text = f.read_text(encoding="utf-8")
            except OSError:
                continue
            for raw in text.splitlines():
                line = raw.split("#", 1)[0].strip()
                if "=" not in line:
                    continue
                key, value = (s.strip() for s in line.split("=", 1))
                if key in DEFAULTS:
                    out[key] = value
    forced = os.environ.get("CHRONO_PHONE_FRONTEND", "").strip()
    if forced:
        out["frontend"] = forced
    if out["frontend"] not in ("shell", "desktop"):
        out["frontend"] = "desktop"
    return out


def kind() -> str:
    """``shell`` or ``desktop``, read now (so a test or a new package takes effect)."""
    return load()["frontend"]


def is_shell() -> bool:
    return kind() == "shell"
