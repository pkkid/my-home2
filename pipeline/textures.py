"""Turns a material's pictures into two GPU-ready files: color.ktx2, and surface.ktx2 with the
bump direction in red and green and the roughness in blue.

Color is ETC1S at its best setting, five times smaller than UASTC. From half a meter away nobody could tell them apart, not even on wood and marble. ETC1S would
make blocks out of bumps, so surfaces are UASTC at half the size, which cannot be seen either. Only pictures to look at and to read stay as they are. Pictures are
first sized to what a visitor can see: "texels_per_m" in material.json, 600 unless a material
needs more. Compressed textures also take a quarter of the graphics memory.
"""
import math, pathlib, struct, subprocess, tempfile
import cv2, numpy as np

KTX = pathlib.Path(__file__).resolve().parent.parent / ".tools/ktx/bin/ktx"

# Nobody gets closer than about 40 cm, where a meter fills some 2,000 pixels. Things to read may be finer.
CLOSE, PRINTED = 2000, ("art-", "label-", "panel-", "print-", "clock-", "paper-", "screen-", "cooktop-", "globe-", "microwave-", "cloth-bound-")


def side(meters, density, have):
    return min(2 ** math.ceil(math.log2(max(meters * density * 0.85, 64))), 2 ** round(math.log2(have)))


def shape(f):
    """Width and height, without reading the whole picture if it is a PNG."""
    with f.open("rb") as h: b = h.read(24)
    return struct.unpack(">II", b[16:24]) if b[:4] == b"\x89PNG" else cv2.imread(str(f)).shape[1::-1]


FINE = ["--encode", "uastc", "--uastc-quality", "1", "--uastc-rdo", "--uastc-rdo-l", "1", "--zstd", "19"]; GOOD = ["--encode", "basis-lz", "--clevel", "3", "--qlevel", "255"]; ROUGH = ["--encode", "basis-lz", "--clevel", "4", "--qlevel", "230"]      # rough is five times smaller, for copies that are only seen from afar


def create(img, dst, color, how=FINE):
    with tempfile.TemporaryDirectory() as t:
        png = pathlib.Path(t) / "in.png"; cv2.imwrite(str(png), img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        subprocess.run([str(KTX), "create", "--format", "R8G8B8_SRGB" if color else "R8G8B8_UNORM", "--assign-tf", "srgb" if color else "linear",
                        "--assign-primaries", "bt709", "--generate-mipmap", "--mipmap-wrap", "wrap", *how, str(png), str(dst.with_suffix(".part"))], check=True, capture_output=True, text=True)
    dst.with_suffix(".part").replace(dst)


def compress(src, spec, out):
    """Returns the names written. Skips pictures that have not changed."""
    files = spec.get("files", {}); made = []
    read = lambda k: cv2.imread(str(src / files[k]), cv2.IMREAD_COLOR)
    def fit(img, size):
        return cv2.resize(img, size, interpolation=cv2.INTER_AREA) if img.shape[1::-1] != size else img
    printed = spec["id"].startswith(PRINTED)
    def size(have, part=1):
        m = spec.get("size_m", [1, 1]); d = spec.get("texels_per_m", 600)
        if min(m) >= 0.2 and not printed: d = min(d, CLOSE)
        s = tuple(side(a, d, n) for a, n in zip(m, have)); return s if part == 1 or max(s) < 1024 else tuple(max(n // part, 4) for n in s)
    def stale(dst, keys, part=1):
        """After changing create(), run  touch -d 2000-01-01 build/pack/materials/*/{color,surface}.ktx2  before packing."""
        if not dst.exists() or dst.stat().st_mtime < max((src / files[k]).stat().st_mtime for k in keys): return True
        with dst.open("rb") as f: return struct.unpack("<II", f.read(28)[20:]) != size(shape(src / files[keys[0]]), part)
    if "color" in files:
        if stale(out / "color.ktx2", ["color"]):
            c = read("color"); create(fit(c, size(c.shape[1::-1])), out / "color.ktx2", True, FINE if printed else GOOD)
        made.append("color")
    keys = [k for k in ("normal", "roughness") if k in files]; half = 1 if printed else 2
    if keys:
        if stale(out / "surface.ktx2", keys, half):
            first = read(keys[0]); s = size(first.shape[1::-1], half); flat = np.full((s[1], s[0]), 128, np.uint8)
            n = fit(first, s) if "normal" in files else None
            r = fit(read("roughness"), s)[..., 1] if "roughness" in files else flat
            # OpenCV keeps blue first.
            create(np.dstack([r, n[..., 1] if n is not None else flat, n[..., 2] if n is not None else flat]), out / "surface.ktx2", False)
        made.append("surface")
    return made
