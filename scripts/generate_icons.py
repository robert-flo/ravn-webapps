#!/usr/bin/env python3
"""
Genera y normaliza los iconos hicolor a partir de los archivos en icons/src/.
Las fuentes SVG se copian a scalable/ y también se rasterizan a PNG de 256 y 48.
No se emiten los iconos que ya instalan omarchy u omarchy-settings (ver README).
"""
import os, glob, re, shutil, subprocess

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(REPO_ROOT, "icons", "src")
DST_256 = os.path.join(REPO_ROOT, "icons", "hicolor", "256x256", "apps")
DST_48 = os.path.join(REPO_ROOT, "icons", "hicolor", "48x48", "apps")
DST_SCALABLE = os.path.join(REPO_ROOT, "icons", "hicolor", "scalable", "apps")

# Misma lista que scripts/new-webapp y que el README.
OMARCHY_ICON_IDS = frozenset({
    "basecamp", "battle-net", "chatgpt", "disk-usage", "docker",
    "google-contacts", "google-maps", "google-messages", "google-photos",
    "hey", "imv", "netflix", "omarchy-discord", "retro-gaming",
    "whatsapp", "windows", "x", "youtube", "zoom",
})

os.makedirs(DST_256, exist_ok=True)
os.makedirs(DST_48, exist_ok=True)
os.makedirs(DST_SCALABLE, exist_ok=True)

def svg_density(src, min_px):
    """Rasteriza el SVG al menos a min_px de lado, no al ancho intrínseco (p. ej. 64)."""
    out = subprocess.check_output(
        ["magick", "identify", "-format", "%w %h", src], text=True
    ).strip()
    w, h = map(int, out.split())
    longest = max(w, h, 1)
    return max(72, round(72 * min_px / longest))

def rasterize(src, dest_dir, size, icon_id):
    extra = []
    if os.path.splitext(src)[1].lower() == ".svg":
        # 2x el destino, para que un SVG de 64 px no se agrande borroso.
        extra = ["-density", str(svg_density(src, max(size, 256))), "-background", "none"]
    subprocess.run(
        ["magick", *extra, src, "-thumbnail", f"{size}x{size}", "-background", "transparent",
         "-gravity", "center", "-extent", f"{size}x{size}", f"PNG32:{dest_dir}/{icon_id}.png"],
        check=True,
    )

for icon in glob.glob(f"{SRC_DIR}/*"):
    fname = os.path.basename(icon)
    base, ext = os.path.splitext(fname)
    icon_id = re.sub(r"[^a-zA-Z0-9]+", "-", base).lower().strip("-")
    if icon_id in OMARCHY_ICON_IDS:
        continue
    if ext.lower() == ".svg":
        shutil.copy2(icon, os.path.join(DST_SCALABLE, f"{icon_id}.svg"))
    rasterize(icon, DST_256, 256, icon_id)
    rasterize(icon, DST_48, 48, icon_id)

print("Icons normalized successfully.")
