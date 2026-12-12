# 🌐 ravn-webapps

Lanzadores universales de aplicaciones web (`.desktop`), iconos normalizados en estándar XDG hicolor y ejecutor de runtime agnóstico (`ravn-launch-webapp`) para la estación de trabajo **RaVN** sobre Arch Linux.

---

## 🎯 Propósito

Este repositorio desacopla completamente las aplicaciones web del fork de Omarchy y de dotfiles locales de usuario:
1. **Disponibilidad Multiusuario:** Se instalan en `/usr/share/applications/` y `/usr/share/icons/`, quedando inmediatamente visibles para cualquier usuario del sistema (`omarchy`, `niri`, `nyxuri`, etc.).
2. **Independencia de Upstream:** Al extraerse de `fo-omarchy`, se eliminan de raíz los conflictos de `git rebase` contra upstream (`quattro`).
3. **Lanzador Agnóstico (`ravn-launch-webapp`):** Detecta automáticamente el navegador Chromium instalado (`google-chrome`, `brave`, `edge`, `chromium`) y ejecuta en modo app (`--app=<url>`) con soporte de aislamiento de cgroups en Wayland vía `uwsm-app`.

---

## 📦 Instalación

### Vía Pacman (Recomendado)
Distribuido mediante el repositorio personal de pacman:
```bash
sudo pacman -S ravn-webapps
```

### Desde el Código Fuente
```bash
make install DESTDIR=/
```

### En el usuario, sin sudo

Si el paquete ya dejó `ravn-launch-webapp` en el PATH, podés instalar solo los lanzadores y los iconos en tu `$HOME`:

```bash
make install-user
# y para quitarlos:
make uninstall-user
```

Eso copia los `.desktop` a `~/.local/share/applications` y los iconos a `~/.local/share/icons/hicolor/{256x256,48x48}/apps`. No instala `bin/`. Para una prueba en un home ficticio: `make install-user HOME=/tmp/prueba`.

---

## Agregar una webapp

Para añadir un lanzador de navegador nuevo, desde la raíz del repo (hace falta ImageMagick 7, el comando `magick`):

```bash
make new-webapp NAME=Daybook URL=https://haku.25asab015.workers.dev/en_US/
# o con un icono local o remoto:
make new-webapp NAME=Daybook URL=https://haku.25asab015.workers.dev/en_US/ ICON=./mi-icono.png
```

El script hace cuatro cosas:

1. Escribe `applications/<NAME>.desktop` en el formato de las demás webapps de navegador (`Exec=ravn-launch-webapp "<url>"`, `StartupNotify`, `StartupWMClass`).
2. Calcula el `StartupWMClass` con la regla de Chrome: `chrome-<host>__<ruta>-Default`. Se descartan la query y el fragmento; cada `/` de la ruta se reemplaza por `_` (la barra inicial no cuenta). Ejemplos: `https://luma.com/home` → `chrome-luma.com__home-Default`; `https://haku.25asab015.workers.dev/en_US/` → `chrome-haku.25asab015.workers.dev__en_US_-Default`; `https://github.com/robert-flo?tab=repositories` → `chrome-github.com__robert-flo-Default`.
3. Guarda la fuente en `icons/src` y genera siempre PNG de 256 y 48 en `icons/hicolor`. Si no pasás `ICON`, busca en la página un `<link rel="apple-touch-icon">` o `rel="icon"` y prefiere un PNG. Si el archivo es un SVG con CSS (`prefers-color-scheme`) o una marca sobre fondo transparente, lo rasteriza sobre un fondo claro redondeado para que el lanzador no lo pierda en un tema oscuro.
4. El identificador del icono se deriva del nombre, igual que en `scripts/generate_icons.py` (`Daybook` → `daybook`). Si choca con un `.desktop` o un icono que ya está en el repo, o con uno que ya proveen `omarchy` u `omarchy-settings` (lista más abajo), el script se niega a escribirlo: hay que elegir un nombre distinto. No reutilices un id que el tema de iconos ya traiga.

Los PNG son los que hay que publicar: un SVG con `<style>` y `@media (prefers-color-scheme)` no lo muestra bien el lanzador.

Quickshell (`clavis`) carga los iconos al arrancar. Después de instalar uno nuevo, reiniciá el shell para verlo y podés validar todas las webapps:

```bash
make install-user
make reload-clavis   # reinicia clavis-shell.service (o qs -c clavis -n)
make verify          # valida StartupWMClass, duplicados e iconos del repo
make verify-dock     # valida además el emparejamiento real en Quickshell/Clavis
```

---

## 📄 Licencia

MIT License — Roberto Flores.

## Iconos que provee omarchy-settings

Este paquete **no** debe instalar ningún archivo que ya instale `omarchy` u
`omarchy-settings` (pacman aborta con *conflicting files*). Los iconos
hicolor de basecamp, battle-net, chatgpt, disk-usage, docker, google-contacts,
google-maps, google-messages, google-photos, hey, imv, netflix, omarchy-discord,
retro-gaming, whatsapp, windows, x, youtube y zoom los trae upstream; los
`.desktop` de aquí los usan por nombre. El release de
`omarchy-personal-repo` falla si algún `ravn-*` se solapa con esos paquetes.
