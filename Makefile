PREFIX ?= /usr
DESTDIR ?=
USER_SHARE = $(DESTDIR)$(HOME)/.local/share

.PHONY: all icons verify verify-dock reload-clavis install uninstall clean new-webapp install-user uninstall-user

all:
	@echo "ravn-webapps listo para instalar."

icons:
	python3 scripts/generate_icons.py

verify:
	python3 scripts/verify-webapps.py

verify-dock:
	python3 scripts/verify-webapps.py --quickshell

reload-clavis:
	@if systemctl --user is-active --quiet clavis-shell.service 2>/dev/null; then \
		systemctl --user restart clavis-shell.service; \
	elif command -v qs >/dev/null 2>&1; then \
		qs -c clavis -n; \
	fi

new-webapp:
	@if [ -z "$(NAME)" ] || [ -z "$(URL)" ]; then \
		echo "Uso: make new-webapp NAME=Nombre URL=https://ejemplo.com/ [ICON=ruta-o-url]" >&2; \
		exit 1; \
	fi
	python3 scripts/new-webapp "$(NAME)" "$(URL)" $(if $(ICON),"$(ICON)")

install:
	install -d $(DESTDIR)$(PREFIX)/bin
	install -m 755 bin/ravn-launch-webapp $(DESTDIR)$(PREFIX)/bin/
	install -m 755 bin/ravn-webapp-handler-hey $(DESTDIR)$(PREFIX)/bin/
	install -m 755 bin/ravn-webapp-handler-zoom $(DESTDIR)$(PREFIX)/bin/
	install -d $(DESTDIR)$(PREFIX)/share/applications
	install -m 644 applications/*.desktop $(DESTDIR)$(PREFIX)/share/applications/
	install -d $(DESTDIR)$(PREFIX)/share/icons/hicolor/256x256/apps
	install -d $(DESTDIR)$(PREFIX)/share/icons/hicolor/48x48/apps
	install -m 644 icons/hicolor/256x256/apps/*.png $(DESTDIR)$(PREFIX)/share/icons/hicolor/256x256/apps/
	install -m 644 icons/hicolor/48x48/apps/*.png $(DESTDIR)$(PREFIX)/share/icons/hicolor/48x48/apps/
	@if ls icons/hicolor/scalable/apps/*.svg >/dev/null 2>&1; then \
		install -d $(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps; \
		install -m 644 icons/hicolor/scalable/apps/*.svg $(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/; \
	fi

uninstall:
	rm -f $(DESTDIR)$(PREFIX)/bin/ravn-launch-webapp
	rm -f $(DESTDIR)$(PREFIX)/bin/ravn-webapp-handler-hey
	rm -f $(DESTDIR)$(PREFIX)/bin/ravn-webapp-handler-zoom
	for f in applications/*.desktop; do \
		rm -f $(DESTDIR)$(PREFIX)/share/applications/$$(basename $$f); \
	done

# Instala solo .desktop e iconos en el home del usuario. No toca bin/:
# ravn-launch-webapp lo aporta el paquete.
install-user:
	install -d $(USER_SHARE)/applications
	install -m 644 applications/*.desktop $(USER_SHARE)/applications/
	install -d $(USER_SHARE)/icons/hicolor/256x256/apps
	install -d $(USER_SHARE)/icons/hicolor/48x48/apps
	install -m 644 icons/hicolor/256x256/apps/*.png $(USER_SHARE)/icons/hicolor/256x256/apps/
	install -m 644 icons/hicolor/48x48/apps/*.png $(USER_SHARE)/icons/hicolor/48x48/apps/
	@for f in icons/hicolor/256x256/apps/*.png; do \
		rm -f "$(USER_SHARE)/icons/hicolor/scalable/apps/$$(basename "$$f" .png).svg"; \
	done
	@if ls icons/hicolor/scalable/apps/*.svg >/dev/null 2>&1; then \
		install -d $(USER_SHARE)/icons/hicolor/scalable/apps; \
		install -m 644 icons/hicolor/scalable/apps/*.svg $(USER_SHARE)/icons/hicolor/scalable/apps/; \
	fi
	@if command -v update-desktop-database >/dev/null 2>&1; then \
		update-desktop-database "$(USER_SHARE)/applications" 2>/dev/null || true; \
	fi
	@if command -v gtk-update-icon-cache >/dev/null 2>&1; then \
		gtk-update-icon-cache -f -t "$(USER_SHARE)/icons/hicolor" 2>/dev/null || true; \
	fi

uninstall-user:
	for f in applications/*.desktop; do \
		rm -f "$(USER_SHARE)/applications/$$(basename "$$f")"; \
	done
	for f in icons/hicolor/256x256/apps/*.png; do \
		rm -f "$(USER_SHARE)/icons/hicolor/256x256/apps/$$(basename "$$f")"; \
	done
	for f in icons/hicolor/48x48/apps/*.png; do \
		rm -f "$(USER_SHARE)/icons/hicolor/48x48/apps/$$(basename "$$f")"; \
	done
	@for f in icons/hicolor/256x256/apps/*.png; do \
		rm -f "$(USER_SHARE)/icons/hicolor/scalable/apps/$$(basename "$$f" .png).svg"; \
	done
	@if ls icons/hicolor/scalable/apps/*.svg >/dev/null 2>&1; then \
		for f in icons/hicolor/scalable/apps/*.svg; do \
			rm -f "$(USER_SHARE)/icons/hicolor/scalable/apps/$$(basename "$$f")"; \
		done; \
	fi
	@if command -v update-desktop-database >/dev/null 2>&1; then \
		update-desktop-database "$(USER_SHARE)/applications" 2>/dev/null || true; \
	fi
	@if command -v gtk-update-icon-cache >/dev/null 2>&1; then \
		gtk-update-icon-cache -f -t "$(USER_SHARE)/icons/hicolor" 2>/dev/null || true; \
	fi

clean:
	@echo "Clean completed."
