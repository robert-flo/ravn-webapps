# AGENTS.md

Guía operativa para agregar, corregir y validar webapps en `ravn-webapps` (Arch Linux + Niri + Clavis/Quickshell).

## Flujo para agregar una webapp

Ejecutá los pasos en orden; no cierres la tarea hasta cumplir todos los criterios de verificación.

1. **Conseguir el mejor icono fuente**
   - Si el sitio entrega un favicon chico (p. ej. 64 px) o bloquea scraping, buscá primero un PNG/SVG oficial de alta resolución (≥ 192 px, ideal 512 px) y pasalo por `ICON=`.
   - Evitá nombres cuyo `icon_id` colisione con `OMARCHY_ICON_IDS` (lista en `scripts/new-webapp` y `scripts/generate_icons.py`): esos iconos los provee `omarchy-settings` y duplicarlos rompe `pacman`.

2. **Generar `.desktop` e iconos**
   ```bash
   make new-webapp NAME="Nombre" URL="https://ejemplo.com/" [ICON="ruta-o-url"]
   ```
   - Produce `applications/<NAME>.desktop`, `icons/src/<NAME>.*` y los PNG en `icons/hicolor/{256x256,48x48}/apps/<icon_id>.png`.
   - Si el nombre lógico lleva `/` (p. ej. `r/unixporn`), usá un nombre de archivo válido sin `/` (p. ej. `Unixporn`).

3. **Inspeccionar visualmente el icono generado**
   - Abrí `icons/hicolor/256x256/apps/<icon_id>.png` con la herramienta de lectura de imágenes.
   - Confirmá cuatro cosas: isotipo legible (no un wordmark horizontal diminuto), bordes limpios, color preservado (sin desaturación a escala de grises) y contraste suficiente sobre dock oscuro. Si la marca es oscura sobre transparencia, aplanala sobre `#f2f2f2` redondeado (512 px, radio 102, marca al 74 %, salida `PNG32:`).

4. **Verificar el `App ID` real en Niri**
   - Lanzá la webapp con el `Exec` real del `.desktop` y consultá `niri msg windows`.
   - Confirmá que el `App ID` real coincide **exactamente** con `StartupWMClass=` en `applications/<NAME>.desktop` (y cerrá la ventana de prueba si no hace falta dejarla abierta).

5. **Instalar en usuario, recargar Clavis y validar todo**
   ```bash
   make verify
   make install-user
   make reload-clavis
   make verify-dock
   ```
   - `make verify` debe terminar en `ok` (0 errores en `.desktop`, `StartupWMClass`, duplicados e iconos).
   - `make verify-dock` debe verificar todas las webapps contra Quickshell (`Quickshell.hasThemeIcon` y `DockModel.applicationForWindow`).
   - Para confirmar también que el icono carga sin fallback en Qt, probá `Quickshell.iconPath("<icon_id>", true)` y comprobá que un `Image` alcanza `Image.Ready` con tamaño no nulo.
   - Si modificaste `Makefile` o la estructura de `icons/`, probá además el empaquetado de `PKGBUILD`:
     ```bash
     rm -rf /tmp/ravn-pkg-test && make install DESTDIR=/tmp/ravn-pkg-test && rm -rf /tmp/ravn-pkg-test
     ```

## Reglas y trampas conocidas

- **Solo PNG en `hicolor/{256x256,48x48}/apps/`**: no agregues `.svg` en `icons/hicolor/scalable/apps/`. Qt/Quickshell falla con SVGs que usan `<style>` CSS o `@media (prefers-color-scheme)` y puede priorizar el SVG sobre el PNG.
- **`StartupWMClass` único**: Clavis (`DockModel.js`) exige coincidencia única (`byClass.length === 1`). Dos `.desktop` con el mismo `StartupWMClass` devuelven `null` y muestran icono genérico en el dock.
- **Puertos en Chrome**: Chromium omite el puerto en el `App ID` (ej. `http://127.0.0.1:18789` emite `chrome-127.0.0.1__-Default`).
- **Chrome Beta y Edge**: `google-chrome-beta` emite el mismo prefijo `chrome-` que Chrome estable; para cuentas paralelas de la misma URL, pasá `--class=chrome-beta-<host>__<ruta>-Default` en `Exec` y declará ese mismo valor en `StartupWMClass`. Para Microsoft Edge usá el prefijo `msedge-`.
- **Caché de iconos de Clavis**: `clavis-shell.service` cachea los iconos en memoria al arrancar; cualquier icono nuevo exige `make reload-clavis` (`systemctl --user restart clavis-shell.service`).
- **Usuario vs. `pacman`**: `make install-user` instala en `~/.local/share` para uso inmediato sin `sudo`. Al publicar un tag nuevo y actualizar el paquete vía `ravn-webapps-arch`, corré `make uninstall-user` para que `~/.local/share/applications` no sombree `/usr/share/applications`.
