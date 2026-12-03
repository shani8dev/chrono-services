"""Who the phone's notifications say they are from.

Every notification the service posts names the app that handles calls on this
desktop - its name and its desktop id - so the desktop draws that app's icon
beside a call or a text, not another app's. The name and id come from the
frontend configuration (``frontend.py``: ``app-name``, ``desktop-entry``), set
by the package that provides the UI; they are read when a notification is
posted, never frozen at import. One place, so the next notification cannot
borrow somebody else's face again (they all said "Shani Chronoa" once).
"""

from __future__ import annotations

from phone import frontend


def app_name() -> str:
    return frontend.load()["app-name"]


def app_entry() -> str:
    return frontend.load()["desktop-entry"]


def __getattr__(name: str) -> str:
    # APP_NAME / APP_ENTRY, for callers written before the frontend existed
    if name == "APP_NAME":
        return app_name()
    if name == "APP_ENTRY":
        return app_entry()
    raise AttributeError(name)


def hints(category: str, **extra) -> dict:
    """The `a{sv}` hints for a Notify call: the category, the desktop id (when
    one is configured), and `extra` (already GLib.Variants)."""
    from gi.repository import GLib

    out = {"category": GLib.Variant("s", category)}
    entry = app_entry()
    if entry:
        out["desktop-entry"] = GLib.Variant("s", entry)
    out.update(extra)
    return out


def send_argv(title: str, body: str, icon: str = "") -> "list[str]":
    """`notify-send`, as this desktop's phone app."""
    argv = ["notify-send", f"--app-name={app_name()}"]
    entry = app_entry()
    if entry:
        argv.append(f"--hint=string:desktop-entry:{entry}")
    if icon:
        argv.append(f"--icon={icon}")
    return argv + [title, body]
