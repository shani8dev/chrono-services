"""The package is imported from this checkout, by tests and by the services and
scripts they start; the frontend is the desktop one unless a test says shell."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["PYTHONPATH"] = os.pathsep.join(
    p for p in (str(ROOT), os.environ.get("PYTHONPATH", "")) if p)
os.environ["CHRONO_PHONE_CONF_DIRS"] = str(ROOT / "tests" / "fixtures" / "desktop-conf")
os.environ.pop("CHRONO_PHONE_FRONTEND", None)

# Never the person's own buses: a test that asks the phone service would
# otherwise D-Bus-activate the real one, and a Bluetooth read would reach the
# real adapter. A test that wants a bus starts a private one and names it
# (test_service.py, fake_bluez.py).
_NOWHERE = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "chrono-phone-tests-no-bus")
os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={_NOWHERE}"
os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = f"unix:path={_NOWHERE}"

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _forget_the_phone_book():
    """The phone's contacts one test read stay in that test: a later test's
    call history must not be named from them."""
    yield
    from phone import contacts
    contacts.remember_phone_book([])
