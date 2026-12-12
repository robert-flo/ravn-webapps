#!/usr/bin/env python3
"""Verifica que todas las webapps del repo tengan StartupWMClass e iconos válidos."""

from __future__ import annotations

import argparse
import glob
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from urllib.parse import urlsplit

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLICATIONS = os.path.join(REPO_ROOT, "applications")
DST_256 = os.path.join(REPO_ROOT, "icons", "hicolor", "256x256", "apps")
DST_48 = os.path.join(REPO_ROOT, "icons", "hicolor", "48x48", "apps")
DST_SCALABLE = os.path.join(REPO_ROOT, "icons", "hicolor", "scalable", "apps")

OMARCHY_ICON_IDS = frozenset(
    {
        "basecamp",
        "battle-net",
        "chatgpt",
        "disk-usage",
        "docker",
        "google-contacts",
        "google-maps",
        "google-messages",
        "google-photos",
        "hey",
        "imv",
        "netflix",
        "omarchy-discord",
        "retro-gaming",
        "whatsapp",
        "windows",
        "x",
        "youtube",
        "zoom",
    }
)

SYSTEM_THEME_ICONS = frozenset({"utilities-terminal", "spotify"})

HANDLER_URLS = {
    "ravn-webapp-handler-hey": "https://app.hey.com",
    "ravn-webapp-handler-zoom": "https://app.zoom.us/wc/home",
}


def parse_desktop(path: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    in_entry = False
    with open(path, encoding="utf-8", errors="ignore") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("["):
                in_entry = line == "[Desktop Entry]"
                continue
            if in_entry and "=" in line:
                k, v = line.split("=", 1)
                fields.setdefault(k.strip(), v.strip())
    return fields


def expected_wmclass(exec_str: str) -> str | None:
    try:
        tokens = shlex.split(exec_str)
    except ValueError:
        tokens = exec_str.split()

    for tok in tokens:
        if tok.startswith("--class="):
            return tok.split("=", 1)[1]

    # Handlers propios que delegan en ravn-launch-webapp con una URL conocida.
    for handler, url in HANDLER_URLS.items():
        if handler in tokens:
            return wmclass_from_url("chrome", url)

    if any("zen-browser" in t for t in tokens):
        return None

    prefix = None
    if any("ravn-launch-webapp" in t for t in tokens):
        prefix = "chrome"
    elif any("microsoft-edge" in t or "msedge" in t for t in tokens):
        prefix = "msedge"
    elif any("google-chrome" in t or "chromium" in t or "brave" in t for t in tokens):
        prefix = "chrome"

    if not prefix:
        return None

    url = None
    for tok in tokens:
        if tok.startswith("--app="):
            url = tok.split("=", 1)[1]
            break
        if re.match(r"^https?://", tok, re.I):
            url = tok
            break
    if not url:
        return None
    return wmclass_from_url(prefix, url)


def wmclass_from_url(prefix: str, url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or parts.netloc.split("@")[-1].split(":")[0] or "").lower()
    path = parts.path[1:] if parts.path.startswith("/") else parts.path
    path = path.replace("/", "_")
    return f"{prefix}-{host}__{path}-Default"


def check_static() -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warnings: list[str] = []
    wm_owners: dict[str, list[str]] = defaultdict(list)
    webapp_count = 0

    for path in sorted(glob.glob(os.path.join(APPLICATIONS, "*.desktop"))):
        fname = os.path.basename(path)
        fields = parse_desktop(path)
        exec_str = fields.get("Exec", "")
        icon = fields.get("Icon", "")
        wm = fields.get("StartupWMClass", "")

        if not icon:
            errors.append(f"{fname}: falta Icon=")
        elif icon not in OMARCHY_ICON_IDS and icon not in SYSTEM_THEME_ICONS:
            p256 = os.path.join(DST_256, f"{icon}.png")
            p48 = os.path.join(DST_48, f"{icon}.png")
            if not os.path.isfile(p256):
                errors.append(f"{fname}: falta {os.path.relpath(p256, REPO_ROOT)}")
            if not os.path.isfile(p48):
                errors.append(f"{fname}: falta {os.path.relpath(p48, REPO_ROOT)}")

        if wm:
            wm_owners[wm].append(fname)

        expected = expected_wmclass(exec_str)
        if expected is not None:
            webapp_count += 1
            if not wm:
                errors.append(
                    f"{fname}: falta StartupWMClass (esperado: {expected})"
                )
            elif wm != expected:
                errors.append(
                    f"{fname}: StartupWMClass={wm} no coincide con esperado {expected}"
                )

    for wm, owners in sorted(wm_owners.items()):
        if len(owners) > 1:
            errors.append(
                f"StartupWMClass duplicado ({wm}): {', '.join(owners)}"
            )

    if os.path.isdir(DST_SCALABLE):
        for svg in sorted(glob.glob(os.path.join(DST_SCALABLE, "*.svg"))):
            errors.append(
                f"SVG en scalable/apps ({os.path.basename(svg)}): usar solo PNG 256 y 48"
            )

    if shutil.which("magick"):
        for png in sorted(glob.glob(os.path.join(DST_256, "*.png"))):
            out = subprocess.check_output(
                [
                    "magick",
                    png,
                    "-format",
                    "%[fx:mean.a] %[fx:mean.r] %[fx:mean.g] %[fx:mean.b]",
                    "info:",
                ],
                text=True,
            ).strip().split()
            a, r, g, b = map(float, out)
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if a < 0.40 and lum < 0.08:
                errors.append(
                    f"{os.path.relpath(png, REPO_ROOT)}: icono muy oscuro sobre fondo "
                    f"transparente (alpha={a:.2f}, lum={lum:.2f}); aplanar sobre fondo claro"
                )

    return errors, warnings, webapp_count


def check_quickshell() -> list[str]:
    if not shutil.which("qs"):
        return ["qs no está en el PATH; omito verificación en Quickshell"]
    dock_model = "/etc/xdg/quickshell/clavis/Common/functions/DockModel.js"
    if not os.path.isfile(dock_model):
        return [f"no existe {dock_model}; omito verificación en Quickshell"]

    qml = f"""import QtQuick
import Quickshell
import Clavis.Runtime
import "{dock_model}" as DockModel

ShellRoot {{
    Component.onCompleted: IconThemeController.setThemeName("MacTahoe-dark")
    Connections {{
        target: DesktopEntries
        function onApplicationsChanged() {{
            const apps = DesktopEntries.applications.values || [];
            let checked = 0;
            for (const a of apps) {{
                const execStr = String(a.execString || a.exec || "");
                const isWeb = execStr.includes("ravn-launch-webapp")
                    || execStr.includes("ravn-webapp-handler")
                    || (execStr.includes("--app=") && (execStr.includes("chrome") || execStr.includes("edge")));
                if (!isWeb) continue;
                checked++;
                const icon = String(a.icon || "");
                if (!icon || !Quickshell.hasThemeIcon(icon)) {{
                    console.log("QS_ERR: icono no resuelto para " + a.id + " (Icon=" + icon + ")");
                }}
                if (a.startupClass) {{
                    const m = DockModel.applicationForWindow({{ id: 1, appId: a.startupClass, title: a.name }}, apps);
                    if (!m || m.id !== a.id) {{
                        console.log("QS_ERR: DockModel no empareja " + a.id + " (" + a.startupClass + " -> " + (m ? m.id : "NULL") + ")");
                    }}
                }}
            }}
            console.log("QS_CHECKED: " + checked);
        }}
    }}
}}
"""
    errors: list[str] = []
    with tempfile.NamedTemporaryFile("w", suffix=".qml", delete=False) as tf:
        tf.write(qml)
        qml_path = tf.name
    try:
        proc = subprocess.run(
            ["timeout", "--foreground", "-k", "1", "3", "qs", "-p", qml_path, "-n"],
            capture_output=True,
            text=True,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        checked = None
        for line in combined.splitlines():
            if "QS_ERR:" in line:
                errors.append(line.split("QS_ERR:", 1)[1].strip())
            elif "QS_CHECKED:" in line:
                checked = line.split("QS_CHECKED:", 1)[1].strip()
        if checked is None:
            errors.append("no se pudo leer DesktopEntries desde Quickshell")
        else:
            print(f"quickshell: {checked} webapps verificadas contra Clavis DockModel e iconos")
    finally:
        os.unlink(qml_path)
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--quickshell",
        action="store_true",
        help="Valida también iconos y DockModel contra Quickshell/Clavis instalado",
    )
    args = parser.parse_args()

    errors, warnings, webapp_count = check_static()
    for w in warnings:
        print(f"aviso: {w}", file=sys.stderr)

    if args.quickshell:
        errors.extend(check_quickshell())

    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        raise SystemExit(1)

    print(f"ok: {webapp_count} webapps validadas sin errores.")


if __name__ == "__main__":
    main()
