#!/usr/bin/env -S uv run --quiet --with numpy --with opencv-python-headless python
"""Splits a sky photo into a sun (or moon) and the sky without it.

The sun is cast live in the browser, and the sky is baked, so neither is counted twice.
Writes into materials/<sky>/: sky-nosun.hdr, used by both Cycles and the browser,
and adds "sun" to material.json with direction, color, and irradiance.
Directions use Blender axes at zero rotation: x right, y back, z up.

material.json may ask for changes to the photo under "graded": tint (times red, green, blue), fade (how much of the color goes),
and a sun of its own: elevation_deg and irradiance.
"""
import json, os, pathlib, sys
import cv2, numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
LUM = np.array([0.2126, 0.7152, 0.0722])


def dirs(h, w):
    # Matches Blender's equirectangular environment mapping.
    v, u = np.mgrid[0:h, 0:w]
    phi = -((u + 0.5) / w * 2 * np.pi - np.pi)      # azimuth
    theta = np.pi / 2 - (v + 0.5) / h * np.pi       # elevation
    d = np.stack([np.cos(theta) * np.cos(phi), np.cos(theta) * np.sin(phi), np.sin(theta)], -1)
    return d, np.cos(theta) * (np.pi / h) * (2 * np.pi / w)


for sky in sys.argv[1:]:
    folder = ROOT / "materials" / sky
    img = cv2.imread(str(folder / "sky.hdr"), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float64)
    h, w, _ = img.shape
    d, omega = dirs(h, w)
    lum = img @ LUM
    up = d[..., 2] > 0
    y, x = np.unravel_index(np.argmax(np.where(up, cv2.GaussianBlur(lum, (0, 0), 3), 0)), lum.shape)
    ang = np.degrees(np.arccos(np.clip(d @ d[y, x], -1, 1)))
    # Grow the disc until the ring outside it is close to the sky a little further out.
    ref = np.median(lum[(ang > 8) & (ang < 10)])
    radius = next((r for r in np.arange(0.5, 6, 0.25)
                   if np.median(lum[(ang > r) & (ang < r + 0.3)]) < ref * 4), 6)
    disc = ang < radius
    ring = (ang >= radius) & (ang < radius + 0.7)
    fill = np.median(img[ring], axis=0)
    excess = np.clip(img[disc] - fill, 0, None) * omega[disc][:, None]
    irradiance = excess.sum(0)
    weight = excess @ LUM
    direction = (d[disc] * weight[:, None]).sum(0); direction /= np.linalg.norm(direction)
    clean = img.copy()
    soft = np.clip((ang - radius) / 0.7, 0, 1)[..., None]
    clean = np.where(ang[..., None] < radius + 0.7, np.minimum(img, fill) * (1 - soft) + clean * soft, clean)
    meta = json.loads((folder / "material.json").read_text()); own = meta.get("graded", {})
    if own:
        clean = clean * (1 - own["fade"]) + (clean @ LUM)[..., None] * own["fade"]; clean = clean * np.array(own["tint"])
        e = np.radians(own["elevation_deg"]); direction = np.array([*(direction[:2] / np.linalg.norm(direction[:2]) * np.cos(e)), np.sin(e)]); irradiance = np.array(own["irradiance"])
    sky_e = (clean[up] * (omega * d[..., 2])[up][:, None]).sum(0)
    small = cv2.resize(clean.astype(np.float32), (2048, 1024), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(folder / "sky-nosun.hdr"), np.ascontiguousarray(small[..., ::-1]))
    meta["sun"] = {"direction": [round(float(v), 5) for v in direction],
                   "elevation_deg": round(float(np.degrees(np.arcsin(direction[2]))), 2),
                   "irradiance": [round(float(v), 5) for v in irradiance],
                   "disc_deg": float(radius)}
    meta["sky_irradiance_up"] = [round(float(v), 5) for v in sky_e]
    (folder / "material.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{sky}: el {meta['sun']['elevation_deg']} disc {radius} sunE {irradiance.round(3)} skyE {sky_e.round(3)} max {img.max():.0f}")
    prev = np.clip((clean / (clean[up] @ LUM).mean() * 0.35), 0, 1) ** (1 / 2.2)
    os.makedirs(ROOT / "build/skies", exist_ok=True)
    cv2.imwrite(str(ROOT / f"build/skies/{sky}.jpg"), cv2.resize((prev[..., ::-1] * 255).astype(np.uint8), (900, 450), interpolation=cv2.INTER_AREA))
