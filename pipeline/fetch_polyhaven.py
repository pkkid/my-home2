#!/usr/bin/env python3
"""Fetches CC0 materials and skies from Poly Haven and records where they came from.

    pipeline/fetch_polyhaven.py material <our-id> <polyhaven-id> [2k]
    pipeline/fetch_polyhaven.py sky <our-id> <polyhaven-id> [4k]
    uv run --with pillow --with numpy pipeline/fetch_polyhaven.py dye <our-id> "#rrggbb" [keep]

`dye` gives a fetched material a new average color and keeps its light and dark variation. `keep` (0 to 1) says how
much of the original color differences survive, 0 by default.

Writes materials/<our-id>/ with the texture files and a material.json.
"""
import hashlib, json, pathlib, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.polyhaven.com"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    return urllib.request.urlopen(req, timeout=120).read()


def save(entry, dest):
    data = get(entry["url"])
    if hashlib.md5(data).hexdigest() != entry["md5"]:
        raise SystemExit(f"checksum mismatch for {entry['url']}")
    dest.write_bytes(data)


def main(kind, our_id, their_id, res=None):
    out = ROOT / "materials" / our_id
    out.mkdir(parents=True, exist_ok=True)
    files, info = json.loads(get(f"{API}/files/{their_id}")), json.loads(get(f"{API}/info/{their_id}"))
    meta = {"id": our_id, "source": f"https://polyhaven.com/a/{their_id}", "license": "CC0-1.0",
            "authors": sorted(info.get("authors", {})), "files": {}}
    if kind == "sky":
        res = res or "4k"
        save(files["hdri"][res]["hdr"], out / "sky.hdr")
        meta["files"]["sky"] = "sky.hdr"
    else:
        res = res or "2k"
        if info.get("dimensions"):
            meta["size_m"] = [round(d / 1000, 3) for d in info["dimensions"][:2]]
        for ours, theirs in {"color": "Diffuse", "normal": "nor_gl", "roughness": "Rough"}.items():
            if theirs in files and res in files[theirs]:
                fmt = "jpg" if "jpg" in files[theirs][res] else "png"
                save(files[theirs][res][fmt], out / f"{ours}.{fmt}")
                meta["files"][ours] = f"{ours}.{fmt}"
    meta["resolution"] = res
    (out / "material.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(our_id, meta.get("size_m", ""), ", ".join(meta["files"]))


def dye(our_id, color, keep="0"):
    import numpy as np
    from PIL import Image
    out = ROOT / "materials" / our_id; meta = json.loads((out / "material.json").read_text()); path = out / meta["files"]["color"]
    to = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
    a = to(np.asarray(Image.open(path).convert("RGB"), np.float32) / 255); want = to(np.array([int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    gray = a @ np.array([0.2126, 0.7152, 0.0722], np.float32); own = a / a.mean((0, 1)); k = float(keep)
    a = want * (own * k + (gray / gray.mean())[..., None] * (1 - k)); Image.fromarray((np.clip(back(a), 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=93)
    meta["dyed"] = color; (out / "material.json").write_text(json.dumps(meta, indent=2) + "\n"); print(our_id, "dyed", color)


if __name__ == "__main__":
    dye(*sys.argv[2:]) if sys.argv[1] == "dye" else main(*sys.argv[1:])
