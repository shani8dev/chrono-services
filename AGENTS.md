# Agent instructions: chrono-services

Read `README.md` first, and `../shani-shell/docs/SHARED-ARCHITECTURE.md` (the
plan this repository is part of).

## Rules

- **One owner per device.** Only `chrono-phone` talks to a phone, modem, line
  or watch. UIs are clients of `dev.shani.Phone`; never import a stateful engine
  into a UI process.
- **No UI in the engines.** Who shows a call, whose name a notification carries
  and what a button opens is the frontend configuration (`phone/frontend.py`),
  set by the package that provides the UI. Every ringing line goes through
  `phone/ringer.py`; `tests/test_frontend.py` fails if a line posts its own.
- **Data and codes out, words in the UI.** Where a sentence must be returned,
  keep it short and plain.
- **Identifiers stay `dev.shani.*`.** The data home is `chrono-phone/`;
  `paths.migrate_old_state()` is the only place the old folder names appear.
- **The landline media engine** (`phone/landline/ua.py`, `media.py`,
  `video.py`): move or rename imports only, never their internals.
- **Tests never reach the person's buses.** `tests/conftest.py` points the
  session and system bus at nothing; a test that needs a bus starts a private
  `dbus-daemon`. Never weaken that.

## Verify by running

- `make check` (the whole suite, about 4 minutes).
- The service on a private bus, as the tests do (`tests/test_service.py`).
- Real devices are proven only on real hardware: a phone over Bluetooth, the
  JioFiber line, a watch. Say so when a change could not be tried on one.
