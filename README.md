# chrono-services

Desktop services with no UI of their own, shared by every desktop that wants
them: Chrono Shell, the GTK apps on GNOME, Plasma and COSMIC, and Chronoa. The
first domain is **phone**.

## phone

One user service, `chrono-phone`, owns the computer's phone devices and is the
only process that talks to them:

- the landline (JioFiber's SIP line) and other SIP accounts, with calls,
  video and the call history;
- the phone paired over Bluetooth (hands-free calls, texts over MAP, the
  phone's contacts, its internet) and over KDE Connect / adb (screen,
  clipboard, files);
- a voice modem (ModemManager);
- watches (MoYoung over BLE), FM radio, NFC and infrared.

Its UI is whichever frontend the desktop installs (`phone/frontend.py`).

<table>
<tr>
<td align="center" width="50%"><img src="docs/screenshots/shell-incoming-call.webp" alt="An incoming call in Chrono Shell"><br><b>Chrono Shell</b> — the shell's own call card</td>
<td align="center" width="50%"><img src="docs/screenshots/desktop-calls-window.webp" alt="shani-link's Calls page"><br><b>GNOME, Plasma, COSMIC</b> — shani-link's window</td>
</tr>
</table>

*Screenshots from each frontend's own repository, taken with stand-in devices.*

It is on the session bus as **`dev.shani.Phone`** (objects under
`/dev/shani/Phone`: `Landline`, `Calls`, `Contacts`, `Phone`), started on the
first call (D-Bus activation, `chrono-phone.service`). Its files are under
`chrono-phone/` in the XDG config, data, state and cache homes; on first start
it moves what Shani Link (`shani-link/`) and the shell (`shani-shell/`) kept
there before.

### Frontends

The engines are the same everywhere; who draws a ringing call, whose name a
notification carries and which app "Call back" opens is configuration
(`phone/frontend.py`), shipped by the package that provides the UI:

| | `shell` (Chrono Shell) | `desktop` (GNOME, Plasma, COSMIC) |
|---|---|---|
| ringing call | the shell's card (`call_state`) | a notification with Answer / Decline |
| "Call back", "Message" | the shell's Calls / Messages, over its IPC | `open-command` (Shani Link's window) |
| notifications | `app-name`, `desktop-entry` from the config | the same |

Drop-ins: `/usr/lib/chrono-services/phone.conf.d/*.conf` (packages),
`/etc/chrono-services/phone.conf.d/*.conf` (administrator).

## Install and test

```sh
make check
make install DESTDIR=...    # /usr/lib/chrono-services/phone, /usr/bin/chrono-phone, the unit
```

The package is imported as `phone` with `/usr/lib/chrono-services` on
`sys.path`.

History: the phone engines grew in Chronoa, moved to Shani Link, were vendored
into the shell (`bridge/phone`) and are merged here; this repository keeps the
shell copy's history. The tests are Shani Link's engine suite, which pins both
frontends.
