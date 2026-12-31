"""Bed pillows: two sheets sewn together around the edge, filled, and leaning back. Uses the cloth solver in drape.py."""
import math
import numpy as np
import bpy
from bl.common import Matrix, add, material_spec
import clothkit as cloth, drape
from clothkit import wobble


def pillow(name, w, h, mat, triangles, lean, fat, step=.0085, seed=1, flange=0.0, loose=.05, pitch=None, slump=.35, sink=.010, wall=None, steps=80, bend=.02, hold=.012, gravity=2.0, pinch=.8, twist=0.0):
    """w, h: size of the flat cover inside the seam. lean: degrees back from upright. fat: thickness in the middle. flange: flat border outside the seam.
    pitch: half the diagonal of the diamonds, for pinch pleats on the front. slump: how much the filling has sunk to the lower half.
    wall: distance from the lower back edge to an upright wall the top rests against."""
    W, H = w + 2 * flange, h + 2 * flange; nu, nv = round(W / step), round(H / step); u, v = np.linspace(-W / 2, W / 2, nu + 1), np.linspace(-H / 2, H / 2, nv + 1); uu, vv = np.meshgrid(u, v)
    a = math.radians(lean); up, fwd = np.array([0, math.sin(a), math.cos(a)]), np.array([0, -math.cos(a), math.sin(a)]); hem = np.minimum(W / 2 - abs(uu), H / 2 - abs(vv)); inner = np.maximum(hem - flange, 0); sewn = hem <= flange + step * .3
    kx, ky = np.clip(abs(uu) / (w / 2), 0, 1), np.clip(vv / (h / 2), -1, 1); round_ = (1 - kx ** 2.6) ** .55 * (1 - abs(ky) ** 2.4) ** .55; k = 5
    def field(size, s): q = np.array([[wobble((x, y, 0), size, 1.6, s) for x, y in zip(r, t)] for r, t in zip(uu[::k, ::k], vv[::k, ::k])]); return drape.resample(q, *uu.shape)
    T = fat / 2 * round_ * (1 - slump * ky) * (1 + .22 * field(.16, seed) + .12 * field(.08, seed + 3)); top = np.clip(vv / H + .5, 0, 1); drop = .055 * (abs(uu) / (W / 2)) ** 2.6 * top ** 2 - .022 * (1 - (uu / (W / 2) * 1.1 - .12) ** 2) * top ** 2      # the filling holds the middle up, the corners droop
    flat = uu[..., None] * np.array([1, 0, 0]) + (vv + H / 2 - drop * 1.0)[..., None] * up; tilt = twist * uu * vv; ear = .050 * (abs(uu) / (W / 2)) ** 8 * top ** 3
    front, back = flat + fwd * (T + tilt + ear)[..., None], flat - fwd * (T * .85 - tilt - ear)[..., None]
    scale = 1 + loose * (inner > step) * (1 + .5 * field(.2, seed + 7)); scale = scale * (1 - .06 * np.exp(-(inner / .010) ** 2)); fs, holdf = scale.copy(), np.full(uu.shape, hold); holdf += .10 * np.exp(-((W / 2 - abs(uu) + H / 2 - abs(vv)) / .06) ** 2)
    if pitch:
        rng = np.random.default_rng(seed); best = np.full(uu.shape, 9.); turn = np.zeros(uu.shape)
        for i in range(-9, 10):
            for j in range(-9, 10):
                if (i + j) % 2: continue
                x, y = i * pitch + rng.normal(0, .003) + .02, j * pitch + rng.normal(0, .003) + .015; t = rng.uniform(0, 3)
                if abs(x) > w / 2 - .035 or abs(y) > h / 2 - .035: continue
                d = np.hypot(uu - x, vv - y); m = d < best; best[m] = d[m]; turn[m] = t + np.arctan2(vv - y, uu - x)[m]
        d = best; star = np.cos(turn * 3 + .4) * .5 + np.cos(turn * 5 + 1.1) * .5 + np.cos(turn * 8 + 2.3) * .35; puff = .012 * (1 - np.exp(-(d / .06) ** 1.2)) - .008 + .005 * star * np.exp(-((d - .035) / .024) ** 2)
        front = front + fwd * (puff * np.minimum(1, inner / .03))[..., None]; fs = fs * (1 - pinch * np.exp(-(d / .019) ** 4)); holdf += .12 * np.exp(-(d / .008) ** 2)
    P = np.concatenate([front, back], 0).copy(); goal = P.copy(); m = len(v); sc = np.concatenate([fs, scale], 0); hd = np.concatenate([holdf, holdf + hold], 0)[..., None]; V = np.zeros_like(P); F = drape.families(m, nu + 1); hu, hv = W / nu, H / nv; L = []
    for s in (sc[:m], sc[m:]): L.append({key: [np.sqrt(((du * hu) ** 2 + (dv * hv) ** 2)) * (s[f[0]] + s[f[1]]) / 2 for f in fs_] for (key, fs_), (du, dv) in zip(F.items(), ((1, 0), (0, 1), (1, 1), (1, 1), (2, 0), (0, 2)))})
    ones = np.ones((m, nu + 1)); foot = -sink; gap = .0011
    for t in range(steps):
        before = P.copy(); V = V * .88 + np.array([0, 0, -gravity]) / 60; P = P + V / 60; P += (goal - P) * hd
        for i in range(14):
            for q, l in ((P[:m], L[0]), (P[m:], L[1])):
                for key, st in (("uu", bend), ("vv", bend), ("s", .2), ("t", .2), ("u", 1.), ("v", 1.)):
                    for f, ll in zip(F[key], l[key]): drape._solve(q, ones, f[0], f[1], ll, st)
            mid = (P[:m] + P[m:]) / 2; P[:m][sewn] = mid[sewn] + fwd * gap; P[m:][sewn] = mid[sewn] - fwd * gap
            low = P[..., 2] < 0; P[..., 2] = np.where(low, P[..., 2] * .55, P[..., 2])
            if wall is not None: P[..., 1] = np.minimum(P[..., 1], wall)
        V = (P - before) * 60
    A, B = P[:m], P[m:]; edge = np.zeros_like(sewn); edge[0] = edge[-1] = True; edge[:, 0] = edge[:, -1] = True; c = (A + B) / 2; A[edge] = c[edge]; B[edge] = c[edge]
    su, sv = material_spec(mat)["size_m"]; n = nu + 1; idx = np.arange(m * n).reshape(m, n); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); faces = np.concatenate([q, q[:, ::-1] + m * n]); uv0 = np.stack([uu / su, vv / sv], -1).reshape(-1, 2); uv = np.concatenate([uv0, uv0 * (-1, 1) + (.37, .21)])
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], faces.tolist()); lay = me.uv_layers.new(name="UVMap"); lay.data.foreach_set("uv", uv[faces.ravel()].ravel()); o = add(name, me, mat, role="dynamic"); cloth.weld(o, 1e-6); cloth.shade(o); cloth.reduce(o, triangles)
    co = cloth.points(o); lo, hi = co.min(0), co.max(0); mid = (lo + hi) / 2; o.data.transform(Matrix.Translation((-mid[0], -mid[1], -lo[2]))); print(name, "size", (hi - lo).round(3)); return o
