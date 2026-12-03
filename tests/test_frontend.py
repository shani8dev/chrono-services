"""One engine, two ways to show it: the shell's card and windows, or desktop
notifications and a separate app (phone/frontend.py, phone/ringer.py)."""
import json

import pytest

from phone import frontend, paths


def _conf(tmp_path, monkeypatch, *files):
    d = tmp_path / "conf.d"
    d.mkdir(parents=True)
    for name, text in files:
        (d / name).write_text(text, encoding="utf-8")
    monkeypatch.setenv("CHRONO_PHONE_CONF_DIRS", str(d))
    monkeypatch.delenv("CHRONO_PHONE_FRONTEND", raising=False)
    return d


def test_later_files_win_key_by_key(tmp_path, monkeypatch):
    _conf(tmp_path, monkeypatch,
          ("40-link.conf", "frontend = desktop\napp-name = Shani Link\nopen-command = shani-link-app\n"),
          ("50-shell.conf", "frontend = shell  # the shell draws the card\napp-name = Phone\n"))
    conf = frontend.load()
    assert conf["frontend"] == "shell" and conf["app-name"] == "Phone"
    assert conf["open-command"] == "shani-link-app"      # only set by the earlier file


def test_nothing_configured_is_the_desktop_frontend(tmp_path, monkeypatch):
    _conf(tmp_path, monkeypatch)
    assert frontend.kind() == "desktop" and frontend.load()["desktop-entry"] == ""


def test_a_bad_value_and_unknown_keys_are_ignored(tmp_path, monkeypatch):
    _conf(tmp_path, monkeypatch, ("50.conf", "frontend = sideways\nexec = rm -rf /\nnot a line\n"))
    conf = frontend.load()
    assert conf["frontend"] == "desktop" and "exec" not in conf


def test_the_environment_overrides_the_files(tmp_path, monkeypatch):
    _conf(tmp_path, monkeypatch, ("50.conf", "frontend = desktop\n"))
    monkeypatch.setenv("CHRONO_PHONE_FRONTEND", "shell")
    assert frontend.is_shell()


def test_notifications_carry_the_configured_name(tmp_path, monkeypatch):
    from phone import notify

    _conf(tmp_path, monkeypatch, ("50.conf", "app-name = Phone\ndesktop-entry = dev.shani.Calls\n"))
    argv = notify.send_argv("t", "b")
    assert "--app-name=Phone" in argv and "--hint=string:desktop-entry:dev.shani.Calls" in argv
    assert notify.APP_NAME == "Phone"                   # the old name still answers
    _conf(tmp_path / "2", monkeypatch, ("50.conf", "app-name = Shani Link\n"))
    argv = notify.send_argv("t", "b")
    assert "--app-name=Shani Link" in argv and not any("desktop-entry" in a for a in argv)


def test_the_shell_frontend_rings_on_the_card_not_a_notification(tmp_path, monkeypatch):
    from phone import call_state
    from phone.ringer import Ringer

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("CHRONO_PHONE_FRONTEND", "shell")
    pressed = []
    r = Ringer("landline", lambda c, w: pressed.append((c, w)), bus=object())
    assert r.show("landline", "Asha Patil", "9844444444", "Landline: Asha Patil", "9844444444")
    card = call_state.current()
    assert card["name"] == "Asha Patil" and card["line"] == "landline"
    assert call_state.path().parent.name == "chrono-phone"
    assert r.hide("landline") and call_state.current() == {}
    assert r.hide("landline") is False                   # it was not ringing any more


def test_the_desktop_frontend_posts_answer_and_decline(monkeypatch):
    from phone.ringer import Ringer

    monkeypatch.setenv("CHRONO_PHONE_FRONTEND", "desktop")
    posted, closed = [], []

    class Bus:
        def signal_subscribe(self, *a):
            return len(posted) + 1

        def call_sync(self, _bus, _path, _iface, method, params, *rest):
            if method == "Notify":
                posted.append(params.unpack())

                class R:
                    def unpack(self):
                        return (41,)
                return R()
            closed.append(params.unpack())

    pressed = []
    r = Ringer("sip-a", lambda c, w: pressed.append((c, w)), bus=Bus(), action_prefix="sip-")
    assert r.show("sip-a", "Ravi", "123", "Office: Ravi", "123")
    app, _id, _icon, title, body, actions, hints, _t = posted[0]
    assert title == "Office: Ravi" and actions == ["sip-answer", "Answer", "sip-decline", "Decline"]
    assert hints["urgency"] == 2 and hints["resident"] is True and app

    class P:
        def __init__(self, v):
            self.v = v

        def unpack(self):
            return self.v
    r._on_action(None, None, None, None, None, P((99, "sip-answer")))  # someone else's
    r._on_action(None, None, None, None, None, P((41, "landline-answer")))  # another line's
    r._on_action(None, None, None, None, None, P((41, "sip-answer")))
    assert pressed == [("sip-a", "answer")]
    assert r.hide("sip-a") and closed == [(41,)]


def test_a_missed_call_opens_the_shells_window_or_the_configured_app(tmp_path, monkeypatch):
    from phone import missed_call

    log = tmp_path / "ipc.log"
    for name in ("qs", "phone-app"):
        stub = tmp_path / name
        stub.write_text(f'#! /bin/sh\nprintf "{name} %s\\n" "$*" >> {log}\n', encoding="utf-8")
        stub.chmod(0o755)
    monkeypatch.setenv("SHANI_QS", str(tmp_path / "qs"))
    monkeypatch.setenv("CHRONO_PHONE_FRONTEND", "shell")
    missed_call._launch_app(["--message", "+919900000000"])
    _conf(tmp_path, monkeypatch, ("50.conf", f"open-command = {tmp_path / 'phone-app'}\n"))
    missed_call._launch_app(["--dial", "+919911111111"])
    import time
    deadline = time.time() + 5
    while time.time() < deadline and log.read_text().count("\n") < 2:
        time.sleep(0.05)
    got = log.read_text(encoding="utf-8").splitlines()
    assert any(l.startswith("qs ") and "messagesOpen +919900000000" in l for l in got), got
    assert "phone-app --dial +919911111111" in got, got


def test_the_old_homes_move_into_this_services_own_once(tmp_path, monkeypatch):
    for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
        monkeypatch.setenv(var, str(tmp_path / var.lower()))
    cfg, data = tmp_path / "xdg_config_home", tmp_path / "xdg_data_home"
    (cfg / "shani-link").mkdir(parents=True)
    (cfg / "shani-link" / "settings.json").write_text('{"watch-weather-enabled": true}')
    (cfg / "shani-shell").mkdir()
    (cfg / "shani-shell" / "phone.json").write_text('{"from": "shell"}')
    (cfg / "shani-shell" / "settings.json").write_text('{"the shell": "keeps this"}')
    (data / "shani-shell" / "contacts").mkdir(parents=True)
    (data / "shani-shell" / "contacts" / "a.vcf").write_text("BEGIN:VCARD")
    (data / "shani-link").mkdir()
    (data / "shani-link" / "calls.json").write_text("[]")
    paths.migrate_old_state()
    new = cfg / "chrono-phone"
    # the shell's phone.json is the newer copy of the switches: it wins the name
    assert json.loads((new / "settings.json").read_text()) == {"from": "shell"}
    assert (cfg / "shani-link" / "settings.json").exists()       # not overwritten, not lost
    assert (cfg / "shani-shell" / "settings.json").exists()      # the shell's own file stays
    assert (data / "chrono-phone" / "contacts" / "a.vcf").exists()
    assert (data / "chrono-phone" / "calls.json").exists()
    (data / "shani-link" / "later.json").write_text("x")
    paths.migrate_old_state()                                   # once only
    assert not (data / "chrono-phone" / "later.json").exists()


@pytest.mark.parametrize("module", ["incoming_call", "landline", "sip_accounts", "mm_voice"])
def test_every_ringing_line_goes_through_the_ringer(module):
    """No line posts its own call notification or writes the card itself."""
    import importlib
    import inspect

    source = inspect.getsource(importlib.import_module(f"phone.{module}"))
    assert "call.incoming" not in source and "call_state.ring" not in source, module
