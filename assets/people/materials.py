"""Puts the painted pictures of the people into materials/, each with its material.json.

    materials.py <folder> <id> ...
"""
import json, pathlib, sys
import cv2, numpy as np
from cloth import tiles
from hair import strands

ROOT = pathlib.Path(__file__).resolve().parents[2]; OWN = {"source": "made for this project (assets/people/), painted by code", "license": "Original work"}


def write(name, about, files, **more):
    """files: name of the picture and what it holds. Bumps and roughness are stored at half size."""
    out = ROOT / "materials" / name; out.mkdir(exist_ok=True); names = {}
    for k, img in files.items(): n = f"{k}.{'png' if k in ('strands', *[f'cloth-{i}' for i in range(9)]) else 'jpg'}"; cv2.imwrite(str(out / n), img, [cv2.IMWRITE_JPEG_QUALITY, 95] if n.endswith("jpg") else []); names[k] = n
    (out / "material.json").write_text(json.dumps({"id": name, "about": about, **OWN, "color": "#ffffff", "roughness": 0.6, **more, "files": names}, indent=1) + "\n")


def three(folder, stem):
    c, s = cv2.imread(str(folder / f"{stem}-color.png")), cv2.imread(str(folder / f"{stem}-surface.png")); s = cv2.resize(s, (s.shape[1] // 2, s.shape[0] // 2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; x, y = s[..., 2] * 2 - 1, s[..., 1] * 2 - 1; z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1)); n = np.dstack([z, y, x]) * 0.5 + 0.5; return {"color": c, "normal": (n * 255).round().astype(np.uint8), "roughness": np.repeat((s[..., :1] * 255).round().astype(np.uint8), 3, 2)}


def skin(folder, w, name): write(name, f"Skin and eyes of {w}, one picture for the whole body", three(folder, f"{w}-skin"), size_m=[1, 1])
def cloth(folder, w, name): write(name, f"Clothes and shoes of {w}: color, folds, and seams. The cloth itself comes from cloth-people-weave", three(folder, f"{w}-cloth"), size_m=[1, 1])


if __name__ == "__main__":
    for w in sys.argv[2:]: skin(pathlib.Path(sys.argv[1]), w, f"skin-{w}"); cloth(pathlib.Path(sys.argv[1]), w, f"cloth-people-{w[-1]}")
    g, a, n = strands(1024); write("hair-strands", "Locks of hair for all people. Red: light and dark strands, green: where there is hair, blue: spare", {"strands": cv2.resize(np.dstack([n[..., 0], a, g]), (1024, 512), interpolation=cv2.INTER_AREA)}, roughness=0.45)
    write("cloth-people-weave", "Knit, rib, fleece, jersey, denim, sherpa, and waffle close by. Red and green: bumps, blue: light and dark", {f"cloth-{i}": t[..., ::-1] for i, t in enumerate(tiles())}, roughness=0.9); print("materials written")
