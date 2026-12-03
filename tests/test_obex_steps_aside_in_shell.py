"""With the shell frontend, this service's Bluetooth file receiver steps aside
for the shell's own (obexd has one agent slot; two receivers raced for it)."""
from phone import obex_receive as ob


class _On:
    def get_bool(self, key, default):
        return True                    # phone-control-enabled is on


def test_steps_aside_inside_the_shell(monkeypatch):
    monkeypatch.setenv("CHRONO_PHONE_FRONTEND", "shell")
    r = ob.ObexReceiver.__new__(ob.ObexReceiver)
    r.config = _On()
    assert ob.desktop_has_receiver() and r._allowed() is False


def test_keeps_receiving_with_the_desktop_frontend(monkeypatch):
    # what the desktop says it is does not matter, only the frontend does
    for desktop in ("GNOME", "niri", "KDE"):
        monkeypatch.setenv("XDG_CURRENT_DESKTOP", desktop)
        monkeypatch.setenv("CHRONO_PHONE_FRONTEND", "desktop")
        r = ob.ObexReceiver.__new__(ob.ObexReceiver)
        r.config = _On()
        assert not ob.desktop_has_receiver() and r._allowed() is True, desktop
