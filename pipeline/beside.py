#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy python
"""Finds, for every texel of a light map that lies beside an edge, others that lie along the same edge, and for hidden ones the open ones around them. Called by bl/bake.py.

    pipeline/beside.py <folder of the light map> <size> <texels per meter, or 0>

In: position.guide, normal.guide, hidden.guide, share.guide, ao.guide. Out: beside.npz with rim, rim_near, rim_w, rim_far (texels from the edge) and hid, hid_near, hid_w. Weights add up to 1.
An edge is where a piece of the map ends or where something else covers the surface, such as a door trim on a wall.
"""
import pathlib, sys
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

REACH, ALONG, MANY, SHADE = 3.5, 10, 64, 0.2                                       # texels from the edge that are averaged, how far along it, and how much darker a neighbor may lie


def main(folder, size, texels):
    pos, nor = (np.fromfile(folder / f"{k}.guide", np.float32).reshape(size, size, 3) for k in ("position", "normal")); nor = nor * 2 - 1
    used = np.abs(np.linalg.norm(nor, axis=-1) - 1) < 0.2; hidden = np.fromfile(folder / "hidden.guide", np.uint8).reshape(size, size).astype(bool) & used; open_ = used & ~hidden
    P, N = pos.reshape(-1, 3), nor.reshape(-1, 3)
    if not texels:                                                 # how far apart two neighbors usually are
        e = np.linalg.norm(np.diff(pos, axis=1), axis=-1)[used[:, 1:] & used[:, :-1]]; texels = 1 / np.median(e)
    t = 1 / texels; far = ndimage.distance_transform_edt(open_).ravel(); rim = np.flatnonzero(open_.ravel() & (far < REACH))
    level = lambda i, q, to: np.exp(-(np.einsum("tkc,tc->tk", P[to] - P[i][:, None], N[i]) / q) ** 2)      # something just behind has light of its own
    def look(i, among, key, k, reach, soft, flat):
        d, n = cKDTree(key(among)).query(key(i), k=k, distance_upper_bound=reach, workers=-1); ok = np.isfinite(d); n[~ok] = 0; n = among[n]; return n, np.where(ok, soft(d), 0) * level(i, flat, n)
    # Turning away counts as distance. So does lying nearer to the edge, but only in a corner. Along a free edge, such as that of a picture, light does not change.
    dark = np.fromfile(folder / "ao.guide", np.float32); deep = np.clip(dark / np.maximum(np.fromfile(folder / "share.guide", np.float32), 0.05), 0, 1); step = far * np.clip((0.8 - ndimage.minimum_filter(np.where(open_, dark.reshape(size, size), 1), 5).ravel()) / 0.3, 0.05, 1)
    r = ALONG * t; near, w = look(rim, np.flatnonzero(open_.ravel() & (far < REACH * 2)), lambda i: np.hstack([P[i], N[i] * r * 2, step[i, None] * r * 0.9]), MANY, r, lambda d: np.exp(-(d / r) ** 2 * 2), 0.0015)
    # A knob or a book has a shadow of its own. Only spots that lie equally deep in the shade are averaged, or the light from farther along would wash it away.
    w *= np.exp(-((deep[near] - deep[rim][:, None]) / SHADE) ** 2); w[near == rim[:, None]] = np.maximum(w[near == rim[:, None]], 1e-3); w /= w.sum(1, keepdims=True)
    hid, src = np.flatnonzero(hidden), rim; near_h, w_h = look(hid, src, lambda i: np.hstack([P[i], N[i] * t * 5]), 12, max(t * 6, 0.05), lambda d: 1 / (d + t * 0.5) ** 2, 0.006); lone = w_h.sum(1) < 1e-6
    if lone.any():                                                 # whole surfaces inside something else. Nobody sees them, but they must not be black, because the maps are blurred a little on their way to the screen
        n = cKDTree(np.hstack([P[src], N[src] * 0.02])).query(np.hstack([P[hid[lone]], N[hid[lone]] * 0.02]), workers=-1)[1]; near_h[lone] = src[n][:, None]; w_h[lone] = 1
    w_h /= w_h.sum(1, keepdims=True); np.savez(folder / "beside.npz", rim=rim.astype(np.int32), rim_near=near.astype(np.int32), rim_w=w.astype(np.float32), rim_far=far[rim].astype(np.float32), hid=hid.astype(np.int32), hid_near=near_h.astype(np.int32), hid_w=w_h.astype(np.float32))
    print(f"  {folder.name}: {len(rim) / used.sum():.0%} of the texels lie beside an edge, {lone.sum()} belong to surfaces nobody can see")


if __name__ == "__main__": main(pathlib.Path(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]))
