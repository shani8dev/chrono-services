PREFIX ?= /usr
LIB = $(DESTDIR)$(PREFIX)/lib/chrono-services

all:

check:
	PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests

install:
	install -d $(LIB)/phone.conf.d
	cd . && find phone -name '__pycache__' -prune -o -type f -print | while read f; do \
		install -Dm644 "$$f" "$(LIB)/$$f"; done
	install -Dm644 data/phone.conf.d/README $(LIB)/phone.conf.d/README
	install -Dm755 bin/chrono-phone $(DESTDIR)$(PREFIX)/bin/chrono-phone
	install -Dm644 data/systemd/chrono-phone.service $(DESTDIR)$(PREFIX)/lib/systemd/user/chrono-phone.service
	install -Dm644 data/dbus/dev.shani.Phone.service $(DESTDIR)$(PREFIX)/share/dbus-1/services/dev.shani.Phone.service

.PHONY: all check install
