"""Show a ringing line and take its answer, the way this desktop does it.

Every line that rings (the paired phone over Bluetooth, the modem, the
landline, a SIP account) shows its call through a `Ringer`, so there is one
implementation of each way to show it:

- ``shell`` frontend: the shell's call card. The call is written to
  ``call_state`` and the shell's Calls window draws Answer/Decline and sends the
  answer back; nothing is posted as a notification.
- ``desktop`` frontend: a resident, urgent desktop notification with Answer and
  Decline. A press calls ``on_action(call, "answer" | "decline")``; the
  notification is closed when the call ends.

The frontend is read when a call rings (``frontend.py``), so the package that
provides the UI decides it.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

NOTIFY_BUS = "org.freedesktop.Notifications"
NOTIFY_PATH = "/org/freedesktop/Notifications"


class Ringer:
    """One line's ringing calls.

    ``bus``: the D-Bus connection to post on (a watcher's own, on its own
    thread), or None for the session bus. ``action_prefix`` keeps each line's
    notification actions apart (``landline-answer``). Signals are dispatched on
    the thread-default main context current when the first notification is
    posted.
    """

    def __init__(self, line: str, on_action: Callable[[str, str], Any],
                 bus: Any = None, action_prefix: str = "", hints: Optional[dict] = None):
        self.line = line
        self.on_action = on_action
        self._bus = bus
        self.prefix = action_prefix
        self.extra_hints = hints or {}
        self.shown: "dict[str, Any]" = {}  # call -> notification id, or True for a card
        self._subs: list = []

    # --- the two ways to show a call -----------------------------------------------

    def show(self, call: str, who: str, number: str, title: str, body: str) -> bool:
        """Ring `call`. False when it could not be shown (no notification server)."""
        if call in self.shown:
            return True
        from phone import frontend

        if frontend.is_shell():
            from phone import call_state

            call_state.ring(call, who, number, self.line)
            self.shown[call] = True
            return True
        nid = self._notify(title, body)
        if nid:
            self.shown[call] = nid
        return bool(nid)

    def hide(self, call: str) -> bool:
        """Stop ringing `call`; False when it was not ringing here."""
        handle = self.shown.pop(call, None)
        if handle is None:
            return False
        if handle is True:
            from phone import call_state

            call_state.clear(call)
        else:
            self._close(handle)
        return True

    def stop(self) -> None:
        for call in list(self.shown):
            self.hide(call)
        bus = self._bus
        for sub in self._subs:
            try:
                bus.signal_unsubscribe(sub)
            except Exception:  # noqa: BLE001 - the bus went first
                pass
        self._subs = []

    # --- the desktop notification --------------------------------------------------

    def _connection(self):
        if self._bus is None:
            from gi.repository import Gio

            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        return self._bus

    def _subscribe(self, bus) -> None:
        if self._subs:
            return
        from gi.repository import Gio

        flags = Gio.DBusSignalFlags.NONE
        self._subs = [
            bus.signal_subscribe(NOTIFY_BUS, NOTIFY_BUS, "ActionInvoked", NOTIFY_PATH, None,
                                 flags, self._on_action),
            bus.signal_subscribe(NOTIFY_BUS, NOTIFY_BUS, "NotificationClosed", NOTIFY_PATH, None,
                                 flags, self._on_closed),
        ]

    def _notify(self, title: str, body: str) -> int:
        from gi.repository import GLib

        from phone import notify

        try:
            bus = self._connection()
            self._subscribe(bus)
            hints = notify.hints("call.incoming", urgency=GLib.Variant("y", 2),
                                 resident=GLib.Variant("b", True), **self.extra_hints)
            actions = [f"{self.prefix}answer", "Answer", f"{self.prefix}decline", "Decline"]
            reply = bus.call_sync(
                NOTIFY_BUS, NOTIFY_PATH, NOTIFY_BUS, "Notify",
                GLib.Variant("(susssasa{sv}i)", (notify.app_name(), 0, "call-start-symbolic",
                                                  title, body, actions, hints, 0)),
                GLib.VariantType.new("(u)"), 0, 5000, None)
            return int(reply.unpack()[0])
        except Exception:  # noqa: BLE001 - no notification server, no card
            logger.warning("%s: could not post the call notification", self.line, exc_info=True)
            return 0

    def _close(self, nid: int) -> None:
        from gi.repository import GLib

        try:
            self._connection().call_sync(NOTIFY_BUS, NOTIFY_PATH, NOTIFY_BUS, "CloseNotification",
                                         GLib.Variant("(u)", (nid,)), None, 0, 2000, None)
        except Exception:  # noqa: BLE001 - already gone
            pass

    def _on_action(self, _conn, _sender, _path, _iface, _signal, params) -> None:
        nid, action = params.unpack()
        call = next((c for c, n in self.shown.items() if n == nid), None)
        if call is None or not action.startswith(self.prefix):
            return
        what = action[len(self.prefix):]
        if what in ("answer", "decline"):
            self.on_action(call, what)

    def _on_closed(self, _conn, _sender, _path, _iface, _signal, params) -> None:
        nid = params.unpack()[0]
        for call, n in list(self.shown.items()):
            if n == nid:
                self.shown.pop(call, None)
