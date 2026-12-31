#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with numba python
"""Turns light measured at points (pipeline/bl/walls.py) into light maps:  pipeline/soft.py <folder> <size> <layer> <base layer or -> ...

Between the points the light follows a plane, fitted to its neighbors. The shade in corners comes from ao.guide, the same clean one for all light. Where <layer>.fine lies beside the points, the same
light measured at every texel, it adds what the points are too far apart for, such as the shadow of a chair leg. Small differences are dirt. With a base, only the change from it is worked out, and all detail comes
from the light map of the base. Neither closed shades nor open doors can then bring dirt of their own.
"""
import math, pathlib, sys
from itertools import groupby
import numpy as np
from numba import njit, prange
from scipy import ndimage
from scipy.spatial import cKDTree
TURN, SHADE = 0.13, 0.8                  # meters: how much a surface that faces another way counts as being elsewhere, and what the shade in a corner takes from the light unless the light says otherwise
NEAR, WIDE = 0.22, 0.50                  # how far brightness and color are softened
LAMP, DAY, EDGE = (-1, 0), (0.03, 0.09), (0.14, 0.36)      # how far texels and points may differ: up to the first number it is dirt, from the second on it is real. For lamps on open surfaces, where the texels always count,
                                         # for daylight, which gets dim far from the windows, and beside edges, where texels are dirty. They are logarithms: 0.36 is 43 percent


@njit(parallel=True, cache=True)
def slopes(K, y, shade, near, dist, r, alike):
    """For every point the plane through the light around it: value, slope in x, y, z, and what shade does. Neighbors much brighter or darker do not count."""
    m = len(K); out = np.zeros((m, 5, y.shape[1]), np.float32)
    for i in prange(m):
        A = np.zeros((5, 5)); B = np.zeros((5, y.shape[1])); f = np.empty(5); f[0] = 1; mid = y[i].mean()
        for k in range(near.shape[1]):
            j = near[i, k]
            if j >= m: continue
            w = math.exp(-(dist[i, k] / r) ** 2 * 1.5) * math.exp(-((y[j].mean() - mid) / alike) ** 2)
            for c in range(3): f[1 + c] = (K[j, c] - K[i, c]) / r
            f[4] = shade[j]
            for a in range(5):
                for b in range(5): A[a, b] += w * f[a] * f[b]
                for c in range(y.shape[1]): B[a, c] += w * f[a] * y[j, c]
        t = A[0, 0]
        for a in range(1, 4): A[a, a] += t * 0.05
        A[4, 4] += t * 0.02; B[4] += t * 0.02 * SHADE; s = np.linalg.solve(A, B)
        for c in range(y.shape[1]): s[4, c] = min(max(s[4, c], 0.0), 1.3); out[i, :, c] = s[:, c]
    return out


@njit(parallel=True, cache=True)
def lay(P, K, S, shade, back, w, r):
    out = np.empty((len(P), S.shape[2]), np.float32)
    for t in prange(len(P)):
        for c in range(S.shape[2]):
            v = 0.0
            for k in range(back.shape[1]):
                j = back[t, k]; q = S[j, 0, c] + S[j, 4, c] * shade[t]
                for a in range(3): q += S[j, 1 + a, c] * min(max((P[t, a] - K[j, a]) / r, -0.6), 0.6)
                v += w[t, k] * q
            out[t, c] = v
    return out


class Between:
    def __init__(self, folder, size):
        self.folder, self.size = folder, size; P, N = (np.fromfile(folder / f"{k}.guide", np.float32).reshape(-1, 3) for k in ("position", "normal")); N = N * 2 - 1; self.used = np.flatnonzero(np.abs(np.linalg.norm(N, axis=1) - 1) < 0.2); at = np.fromfile(folder / "points.at", np.int32)
        ao = np.fromfile(folder / "ao.guide", np.float32) / np.maximum(np.fromfile(folder / "share.guide", np.float32), 0.05); hid = np.fromfile(folder / "hidden.guide", np.uint8) > 0; s = np.log(np.clip(ao, 0.2, 1)); q = np.load(folder / "beside.npz"); edge = np.zeros(size * size, np.float32); edge[q["rim"]] = 1; self.edge = edge.reshape(size, size); s[q["hid"]] = (s[q["hid_near"]] * q["hid_w"]).sum(1)      # buried texels get the shade of the open ones beside them
        self.K = np.hstack([P[at], N[at] * TURN]).astype(np.float32); self.P, self.shade, self.mine = P[self.used], s[self.used].astype(np.float32), s[at].astype(np.float32); tree = cKDTree(self.K); self.hood = {}
        
        for r, k in ((NEAR, 170), (WIDE, 780)): k = min(k, len(at)); d, i = tree.query(self.K, k=k, distance_upper_bound=r * 1.7, workers=12); keep = np.unique(np.r_[0:min(k, 24), np.linspace(min(k, 24) - 1, k - 1, 150).astype(int)]); self.hood[r] = i[:, keep].astype(np.int32), np.where(np.isfinite(d), d, 9)[:, keep].astype(np.float32)
        d, i = tree.query(np.hstack([self.P, N[self.used] * TURN]).astype(np.float32), k=min(6, len(at)), workers=12); w = np.exp(-(d / 0.055) ** 2) + 1e-9; self.back, self.w = i.astype(np.int32), (w / w.sum(1, keepdims=True)).astype(np.float32)
        near = self.mine[self.back]; usual = (near * self.w).sum(1); self.shade = np.where(hid[self.used], usual, np.maximum(self.shade, near.min(1) - 0.5)).astype(np.float32)      # a print behind glass or the fins of a heater count as buried, but they are seen
    def soften(self, y, r, shade): none = np.zeros_like; return lay(self.P, self.K, slopes(self.K, y, self.mine if shade else none(self.mine), *self.hood[r], r, 0.7), self.shade if shade else none(self.shade), self.back, self.w, r)
    def seen(self, v, by):
        """Points that ended up inside something, such as between a print and its board, are black. They take the light of their neighbors."""
        i, d = self.hood[NEAR]; g = by.mean(1); i = np.where(d < 9, i, 0); usual = np.nanpercentile(np.where(d < 9, g[i], np.nan), 60, axis=1); bad = np.flatnonzero(g < usual * 0.05); ok = np.where((d[bad] < 9) & (g[i[bad]] > usual[bad, None] * 0.2), 1, np.nan); v = v.copy()
        for c in range(3): v[bad, c] = np.nan_to_num(np.nanmedian(v[i[bad], c] * ok, axis=1))
        return v
    def points(self, layer):
        v = np.fromfile(self.folder / f"{layer}.points", np.float32).reshape(-1, 3); v = self.seen(v, v); i, d = self.hood[NEAR]; w = np.where(d < 9, np.exp(-(d / 0.09) ** 2), 0); i = np.where(d < 9, i, 0); w /= w.sum(1, keepdims=True)      # the mean of logarithms is too dark where there is grain, so the light is averaged a little first
        return np.maximum(np.einsum("pk,pkc->pc", w, v[i]), 0)
    def sharp(self, light, fine, usual):
        """Adds what the texels know and the points do not."""
        n = self.size; mask = np.zeros(n * n, np.float32); mask[self.used] = 1; mask = mask.reshape(n, n); t = max(float(np.median(light[self.used])) * 0.02, 1e-12); q = np.log((np.maximum(fine, 0) + t) / (light + t)).reshape(n, n, 3) * mask[..., None]
        blur = lambda a, r: ndimage.gaussian_filter(a * mask, r, truncate=2.5) / np.maximum(ndimage.gaussian_filter(mask, r, truncate=2.5), 1e-3)
        grey = q.mean(-1); e = blur(self.edge, 1.5); a, b = (o + (c - o) * e for o, c in zip(usual, EDGE)); m = np.clip((np.abs(blur(grey, 1.5)) - a) / (b - a), 0, 1); m = blur(m * m * (3 - 2 * m), 1.0); color = np.stack([blur(q[..., c] - grey, 4) for c in range(3)], -1); return light * np.exp(((grey[..., None] + color) * m[..., None]).reshape(-1, 3))
    def __call__(self, layer, base):
        f = self.folder; v = self.points(layer); out = np.zeros((self.size ** 2, 3), np.float32); tiny = max(float(np.median(v)) * 0.02, 1e-12)
        if base == "-":
            y = np.log(v + tiny).astype(np.float32); grey = y.mean(1, keepdims=True); out[self.used] = np.maximum(np.exp(self.soften(grey, NEAR, True) + self.soften(y - grey, WIDE, False)) - tiny, 0); fine = f / f"{layer}.fine"
            if fine.exists(): out = self.sharp(out, np.fromfile(fine, np.float16).reshape(-1, 3).astype(np.float32), DAY if layer.startswith("day-") else LAMP)
        else:
            less = "+shades-" in layer; y = np.log((v + tiny) / (self.points(base) + tiny)).astype(np.float32); y = np.minimum(y, 0) if less else np.maximum(y, 0); grey = y.mean(1, keepdims=True); q = self.soften(grey, NEAR, False) + self.soften(y - grey, WIDE, False)
            out[self.used] = np.fromfile(f / f"{base}.rgb16f", np.float16).reshape(-1, 3).astype(np.float32)[self.used] * np.exp(np.minimum(q, 0) if less else np.maximum(q, 0))
        if not np.isfinite(out).all(): raise SystemExit(f"bad light: {f.name} {layer}")
        out.astype(np.float16).tofile(f / f"{layer}.rgb16f")


if __name__ == "__main__":
    a = sys.argv[1:]; jobs = [a[i:i + 4] for i in range(0, len(a), 4)]
    for (folder, size), some in groupby(sorted(jobs, key=lambda j: (j[0], j[3] != "-")), key=lambda j: j[:2]):
        b = None; b = Between(pathlib.Path(folder), int(size))
        for _, _, layer, base in some: b(layer, base)
