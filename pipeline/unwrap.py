#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with xatlas==0.0.11 python
"""Lays the surfaces of one light map out flat, as large as they fit. Called by pack_atlas in bl/common.py.

    pipeline/unwrap.py <meshes.npz> <size> <out.npz>

In: v<k> points in house coordinates and t<k> triangles. Out: uv<k>, one pair per triangle corner, and texels, the texels per meter.
Bevels stay attached to their face, which leaves far fewer gaps than Blender's own packing.
"""
import subprocess, sys, tempfile, pathlib
import numpy as np, xatlas


def layout(d, size, texels):
    a = xatlas.Atlas(); n = sum(f.startswith("v") for f in d.files)
    for k in range(n): a.add_mesh(d[f"v{k}"], d[f"t{k}"])
    c = xatlas.ChartOptions(); c.max_cost = 4; p = xatlas.PackOptions(); p.padding = 2; p.bilinear = True; p.resolution = size; p.texels_per_unit = texels; a.generate(c, p)
    if a.atlas_count != 1: return None
    out = {"texels": np.array(texels)}
    for k in range(n):
        back, tri, uv = a.get_mesh(k); assert (back[tri] == d[f"t{k}"]).all(), "triangles changed order"
        uv = uv * (a.width, a.height) / size; out[f"uv{k}"] = uv[tri].astype(np.float32)
    return out


if __name__ == "__main__":
    d = np.load(sys.argv[1]); size = int(sys.argv[2])
    if len(sys.argv) > 4:                                              # one trial, in its own process
        r = layout(d, size, float(sys.argv[4])); sys.exit(0 if r and (np.savez(sys.argv[3], **r) or True) else 3)
    area = 0
    for f in d.files:
        if f[0] == "t": p = d["v" + f[1:]][d[f]]; area += np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum() / 2
    full = (size * size / area) ** 0.5; lo, hi = 0.35, 0.99; best = None
    with tempfile.TemporaryDirectory() as tmp:
        for _ in range(2):                                             # six sizes at once, then six more around the best
            tries = np.linspace(lo, hi, 6); jobs = [(t, subprocess.Popen([sys.executable, __file__, sys.argv[1], str(size), f"{tmp}/{t:.4f}.npz", str(full * t)])) for t in tries]
            good = [t for t, j in jobs if j.wait() == 0]; step = tries[1] - tries[0]
            if not good: hi, lo = lo, lo * 0.4; continue
            best = max(good); lo, hi = best, best + step
            pathlib.Path(sys.argv[3]).write_bytes(pathlib.Path(f"{tmp}/{best:.4f}.npz").read_bytes())
    if best is None: raise SystemExit("the surfaces do not fit")
