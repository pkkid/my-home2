"""Turns the photographs of pipeline/bl/cards.py into two compressed pictures: color with an outline, and shape (right, up) with shade."""
import json, pathlib, re, subprocess, tempfile
import cv2, numpy as np
from scipy import ndimage
from textures import KTX

ROOT = pathlib.Path(__file__).resolve().parent.parent


def half(a, w):                                                # averages 2 x 2 pixels, weighted
    s = lambda x: x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]
    return s(a * w[..., None]) / np.maximum(s(w), 1e-6)[..., None]


FINE = ["--encode", "uastc", "--uastc-quality", "1", "--uastc-rdo", "--uastc-rdo-l", "1", "--zstd", "19"]; ROUGH = ["--encode", "basis-lz", "--clevel", "3", "--qlevel", "170"]      # rough is four times smaller, for trees that stand far away


def write(levels, dst, srgb, how=FINE):
    with tempfile.TemporaryDirectory() as t:
        names = []
        for i, img in enumerate(levels): names.append(f"{t}/{i}.png"); cv2.imwrite(names[-1], np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8))
        kind = "R8G8B8A8" if levels[0].shape[2] == 4 else "R8G8B8"
        subprocess.run([str(KTX), "create", "--format", f"{kind}_{'SRGB' if srgb else 'UNORM'}", "--assign-tf", "srgb" if srgb else "linear", "--assign-primaries", "bt709", "--levels", str(len(levels)), *how, *names, str(dst)], check=True, capture_output=True, text=True)


def pack(name, out, levels=6):
    src = ROOT / "build/plants" / name; info = json.loads((src / "cards.json").read_text()); n = len(info["cards"]); out.mkdir(parents=True, exist_ok=True)
    if (out / "shape.ktx2").exists() and (out / "shape.ktx2").stat().st_mtime > max(f.stat().st_mtime for f in (*src.iterdir(), pathlib.Path(__file__))): return
    C, S = [], []
    for k in range(n):
        read = lambda w: cv2.imread(str(src / f"{w}-{k}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        c, s, d = read("color"), read("shape"), read("shade"); a = c[..., 3]; near = ndimage.distance_transform_edt(a < 0.35, return_distances=False, return_indices=True)       # color continues past the outline, so edges never turn dark
        flat = lambda x: np.divide(x[..., :3], x[..., 3:], out=np.zeros_like(x[..., :3]), where=x[..., 3:] > 0.02)[tuple(near)]
        C.append(np.dstack([flat(c), a])); q = flat(s); S.append(np.dstack([flat(d)[..., 1], q[..., 0], q[..., 2]]))                  # blue, green, red: OpenCV keeps blue first. Shade, up, right
    lin = lambda x: np.dstack([x[..., :3] ** 2.2, x[..., 3:]]); cover = [(c[..., 3] > 0.5).mean() for c in C]; mips, shapes = [np.hstack(C)], [np.hstack(S)]
    C = [lin(c) for c in C]
    for _ in range(levels - 1):
        nc, ns = [], []
        for k in range(n):
            w = C[k][..., 3] + 0.004; rgb = half(C[k][..., :3], w); a = half(C[k][..., 3:], np.ones_like(w))[..., 0]; ns.append(half(S[k], w)); nc.append(np.dstack([rgb, a]))
        C, S = nc, ns; show = []
        for k in range(n):                                       # a far tree must not get thinner: keep the share of pixels that count as leaf
            a = C[k][..., 3]; t = np.quantile(a, 1 - cover[k]); show.append(np.dstack([C[k][..., :3] ** (1 / 2.2), np.clip(a * 0.5 / max(t, 0.05), 0, 1)]))
        mips.append(np.hstack(show)); shapes.append(np.hstack(S))
    write(mips, out / "color.ktx2", True, ROUGH); write(shapes, out / "shape.ktx2", False, ROUGH); (out / "cards.json").write_text(json.dumps(info))


def pack_leaves(name, out, levels=8):
    """The leaf picture of painted plants (pipeline/leaves.py): leaves.ktx2 with an outline and leaves-shape.ktx2. In every smaller copy each leaf
    keeps the share of its picture that it covers, or far crowns would get thinner."""
    src = ROOT / "build/plants" / name; out.mkdir(parents=True, exist_ok=True); names = [n for n in ("leaves", "leaves-shape") if (src / f"{n}.png").exists()]
    (out / "leaves.json").write_text(json.dumps([f"{n}{s}" for n in names for s in ("", "-small")]))
    if all((out / f"{n}-small.ktx2").exists() and (out / f"{n}.ktx2").exists() and (out / f"{n}.ktx2").stat().st_mtime > max((src / f"{n}.png").stat().st_mtime, pathlib.Path(__file__).stat().st_mtime) for n in names): return
    img = cv2.imread(str(src / "leaves.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; a = img[..., 3]; near = tuple(ndimage.distance_transform_edt(a < .5, return_distances=False, return_indices=True)); C = np.dstack([img[..., :3][near] ** 2.2, a])
    S = cv2.imread(str(src / "leaves-shape.png"), cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32)[near] / 255 if len(names) > 1 else None; H, W = a.shape; f = src / "cells.json"; cells = json.loads(f.read_text()) if f.exists() else {}; unit = cells.pop("unit", None) or 128
    cells = {k: c for k, c in cells.items() if isinstance(c, list) and len(c) >= 4 and (c[0] + c[2]) * unit <= W and (c[1] + c[3]) * unit <= H}
    airy = [bool(re.match("arborvitae|juniper|spruce-(comb|end)", k)) for k in cells] or [False] * 64      # feathery twigs turn into a veil far away, not into a leaf (airy in plants.ts)
    boxes = [(int(c[1] * unit), int((c[1] + c[3]) * unit), int(c[0] * unit), int((c[0] + c[2]) * unit)) for c in cells.values()] or [(y, y + H // 8, x, x + W // 8) for y in range(0, H, H // 8) for x in range(0, W, W // 8)]
    cover = [(a[b[0]:b[1], b[2]:b[3]] > .5).mean() for b in boxes]; show = lambda c, al: np.dstack([c[..., :3] ** (1 / 2.2), al]); mips, shapes = [show(C, a)], [S]
    for k in range(1, levels):
        w = C[..., 3] + .004; S = half(S, w) if S is not None else None; C = np.dstack([half(C[..., :3], w), half(C[..., 3:], np.ones_like(w))]); al = C[..., 3].copy()
        for (y0, y1, x0, x1), q, soft in zip(boxes, cover, airy):
            if soft: continue
            y0, y1, x0, x1 = (v >> k for v in (y0, y1, x0, x1))
            if y1 > y0 and x1 > x0 and 0 < q < 1: p = C[y0:y1, x0:x1, 3]; al[y0:y1, x0:x1] = np.clip(p * .5 / max(np.quantile(p, 1 - q), .05), 0, 1)
        mips.append(show(C, al)); shapes.append(S)
    for tail, skip in ("", 0), ("-small", 2):                    # the small copies, a quarter as wide, load first
        write(mips[skip:], out / f"leaves{tail}.ktx2", True)
        if S is not None: write(shapes[skip:], out / f"leaves-shape{tail}.ktx2", False)
