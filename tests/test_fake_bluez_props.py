"""The fake BlueZ's writable properties, as the shell's Bluetooth device menu
uses them (rename, trust, block, wake; the computer's own name). A fake that
turned a string into a bool would let the shell's live test pass while the
real thing broke - so the fake is held to BlueZ's types here."""
import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib  # noqa: E402

from fake_bluez import HCI, FakeBluez, _path  # noqa: E402

HEADSET = "AA:00:00:00:00:02"


def _bus():
    tb = Gio.TestDBus.new(Gio.TestDBusFlags.NONE)
    tb.up()
    fake = FakeBluez(tb.get_bus_address()).start()
    conn = Gio.DBusConnection.new_for_address_sync(
        tb.get_bus_address(), Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
        | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
    return tb, fake, conn


def _call(conn, path, method, args, sig):
    return conn.call_sync("org.bluez", path, "org.freedesktop.DBus.Properties", method,
                          GLib.Variant(sig, args), None, Gio.DBusCallFlags.NONE, 5000, None)


def _get(conn, path, iface, name):
    return _call(conn, path, "Get", (iface, name), "(ss)").unpack()[0]


def _set(conn, path, iface, name, variant):
    _call(conn, path, "Set", (iface, name, variant), "(ssv)")


def test_device_menu_writes_keep_their_types():
    tb, fake, conn = _bus()
    try:
        fake._loop.get_context().invoke_full(GLib.PRIORITY_DEFAULT, fake._discover_all)
        dev = _path(HEADSET)
        for _ in range(50):
            if dev in fake.objects:
                break
            GLib.usleep(20000)
        _set(conn, dev, "org.bluez.Device1", "Alias", GLib.Variant("s", "Living room"))
        assert _get(conn, dev, "org.bluez.Device1", "Alias") == "Living room"
        _set(conn, dev, "org.bluez.Device1", "Trusted", GLib.Variant("b", True))
        assert _get(conn, dev, "org.bluez.Device1", "Trusted") is True
        _set(conn, dev, "org.bluez.Device1", "WakeAllowed", GLib.Variant("b", True))
        assert _get(conn, dev, "org.bluez.Device1", "WakeAllowed") is True
        # blocking a connected device drops it, as BlueZ does
        fake._loop.get_context().invoke_full(GLib.PRIORITY_DEFAULT,
                                             lambda: fake._set_device(dev, Connected=True) or False)
        GLib.usleep(100000)
        _set(conn, dev, "org.bluez.Device1", "Blocked", GLib.Variant("b", True))
        assert _get(conn, dev, "org.bluez.Device1", "Blocked") is True
        assert _get(conn, dev, "org.bluez.Device1", "Connected") is False
    finally:
        fake.stop()
        tb.down()


def test_adapter_rename():
    tb, fake, conn = _bus()
    try:
        _set(conn, HCI, "org.bluez.Adapter1", "Alias", GLib.Variant("s", "Shani laptop"))
        assert _get(conn, HCI, "org.bluez.Adapter1", "Alias") == "Shani laptop"
        assert _get(conn, HCI, "org.bluez.Adapter1", "Name") == "fake"   # the hardware name stays
    finally:
        fake.stop()
        tb.down()
