"""Paints the skin of the arm, from the fingertips to the shoulder: color, bumps, and roughness, all worked out in 3D on the plain arm, so that nothing shows at the seams.
No light and no shadow is painted. Everybody shares it and brings their own tone. materials/skin-hand did the same for the hand alone; hand and arm use the same recipes.

    .tools/blender/blender -b --factory-startup -P assets/people/arm/dense.py
    uv run -q --with numpy --with pillow --with scipy materials/skin-arm/make.py"""
import json, pathlib, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / "assets/hand-open"))
from handpose import B, FRAME, JOINT, unit
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2048; D = np.load(ROOT / "build/arms/plain-dense.npz"); PLACES = np.load(ROOT / "build/arms/plain-places.npz"); SIZE = float(D["size"]); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rng = np.random.default_rng(7); HAIRY = 0.20

# ---- where every texel lies on the hand
f, uv = D["f"], D["uv"]; W = PLACES["hand"]; fingers = np.stack([sum(W[:, B[f"f{i}{x}"]] for x in "abc") for i in range(1, 6)], 1); tips = np.stack([W[:, B[f"f{i}c"]] for i in range(1, 6)], 1)
data = np.concatenate([D["p"] * 1000, D["n"], D["soft"], fingers, tips, PLACES["places"]], 1).astype(np.float32); C = data.shape[1]; K = max(4, round(N / 2048 * 10)); where, values = [], []
for a in (np.arange(K) + 0.5) / K:
    for b in (np.arange(K) + 0.5) / K:
        w = np.array([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], np.float32); t = np.einsum("k,fkj->fj", w, uv); where.append(np.clip((t[:, 0] * N).astype(np.int32), 0, N - 1) + N * np.clip(((1 - t[:, 1]) * N).astype(np.int32), 0, N - 1)); values.append(w)
where = np.concatenate(where); count = np.bincount(where, minlength=N * N).astype(np.float32); total = np.stack([np.bincount(where, np.concatenate([data[f, c] @ w for w in values]), minlength=N * N) for c in range(C)], 1).astype(np.float32); del where
on = count > 0; near = distance_transform_edt(~on.reshape(N, N), return_distances=True, return_indices=True); far, (iy, ix) = near[0], near[1]; hold = (far < 12).ravel(); src = (iy * N + ix).ravel()
total[on] /= count[on][:, None]; T = total[src]; T[~hold] = 0; P, NS, NM, FI, TI, PL = T[:, :3], T[:, 3:6], T[:, 6:9], T[:, 9:14], T[:, 14:19], T[:, 19:23]; ok = np.where(hold)[0]; P, NS, NM, FI, TI, PL = P[ok], NS[ok], NM[ok], FI[ok], TI[ok], PL[ok]
for v in (NS, NM): v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
print("texels", len(ok), "per mm", N / SIZE / 1000)


def noise(size, seed, stretch=(1, 1, 1), octaves=1):
    """Smooth 3D noise on the hand, mean 0, spread 1. size: how big its spots are, in mm."""
    out = np.zeros(len(P), np.float32); amp = 1
    for o in range(octaves):
        g = np.random.default_rng(seed + o).normal(size=(48, 48, 48)).astype(np.float32); q = P / (size * 0.5 ** o * np.array(stretch)); out += amp * map_coordinates(g, q.T + 100, order=1 if size * 0.5 ** o < 1.7 else 3, mode="grid-wrap", prefilter=False) ; amp *= 0.55
    return (out - out.mean()) / out.std()


def cells(size, seed):
    """Distance to the borders of irregular cells, 0 on a border and 1 in the middle, for the fine net of lines on skin."""
    g = np.random.default_rng(seed); tree = cKDTree(P[g.choice(len(P), int(AREA / (size * size)), replace=False)]); d = tree.query(P, k=2, workers=8)[0]; return np.clip((d[:, 1] - d[:, 0]) / (size * 0.55), 0, 1).astype(np.float32)


AREA = len(ok) * (SIZE * 1000 / N) ** 2; back = step(-0.25, 0.35, NM[:, 2]) * (1 - FI.sum(1)); height = np.zeros(len(P), np.float32); red = np.zeros(len(P), np.float32); dark = np.zeros(len(P), np.float32);
top = np.zeros(len(P), np.float32)                                    # 1 on the back of fingers, 0 on their inside
for i in range(1, 6): top += FI[:, i - 1] * step(-0.75, 0.25, NM @ FRAME[i][1])
inside = np.clip(1 - back - top, 0, 1) ** 1.3; arm = 1 - step(-25, 10, P[:, 1]); inside = np.where(arm > 0, inside * (1 - 0.75 * arm), inside); wob = [noise(s, 40 + k) for k, s in enumerate((9, 3.2, 1.3))]


def groove(d, width, depth, color=1.0):
    """A crease: a narrow valley with soft shoulders."""
    global height, red, dark
    m = np.where(np.abs(d) < width * 6)[0]; d = d[m]; depth = depth[m]; v = np.exp(-(d / width) ** 2); height[m] += depth * (0.22 * np.exp(-((np.abs(d) - 2.3 * width) / (1.3 * width)) ** 2) - v); red[m] += color * 0.55 * np.exp(-(d / (width * 2.0)) ** 2) * depth; dark[m] += color * 0.46 * np.exp(-(d / (width * 0.8)) ** 2) * depth


# ---- creases of the finger joints
everything = (P, NM, FI, wob, height, red, dark)
for i in range(1, 6):
    P, NM, FI, wob, height, red, dark = everything; near_ = np.where(FI[:, i - 1] > 0.02)[0]; P, NM, FI, wob, height, red, dark = P[near_], NM[near_], FI[near_], [w[near_] for w in wob], height[near_], red[near_], dark[near_]
    d, n, c = FRAME[i]; own = FI[:, i - 1]; mine = own > 0.35
    for x in "bc":
        J = JOINT[B[f"f{i}{x}"]][0] * 1000; prev = JOINT[B[f"f{i}{x}"]]; before = {"b": f"f{i}a", "c": f"f{i}b"}[x]; along = unit(unit(prev[1] - prev[0]) + unit(JOINT[B[before]][1] - JOINT[B[before]][0])); up = unit(n - along * (n @ along)); across = np.cross(along, up); q = P - J; s, u, z = q @ along, q @ across, q @ up; r = 7.5 if x == "b" else 6.5; r *= {1: 1.15, 5: 0.82}.get(i, 1)
        ang = np.arctan2(u, z); w1 = wob[0] * 0.35 + wob[1] * 0.28 + wob[2] * 0.09; dorsal = np.where(mine, step(0.0, 0.55, np.cos(ang)), 0) * step(0.35, 0.8, own); palmar = np.where(mine, step(-0.05, 0.4, -np.cos(ang)), 0) * step(0.35, 0.8, own)
        big = x == "b" and i > 1 or x == "c" and i == 1                                       # the large folds of the middle joint, and of the thumb's end joint
        lines = [(-5.2, 0.45, 0.7), (-3.4, 0.8, 0.9), (-1.7, 1.0, 1.0), (0.0, 0.75, 0.75), (1.6, 0.95, 1.0), (3.2, 0.65, 0.8), (4.7, 0.35, 0.55)] if big else [(-2.4, 0.5, 0.7), (-0.9, 0.8, 0.9), (0.6, 0.6, 0.8), (1.9, 0.35, 0.6)]
        for k, (s0, a, reach) in enumerate(lines):
            g = np.random.default_rng(100 * i + 10 * ord(x) + k); shift, tilt, off = g.normal(0, 0.25), g.normal(0, 0.035), g.normal(0, 1.2); bend = 0.045 * np.sign(s0 - 0.2) * (u - off) ** 2 * 0.55; e = s - s0 - shift - tilt * u + bend + w1
            fade = np.exp(-((u - off) / (r * 0.78 * reach)) ** 4) * dorsal * (0.75 + 0.25 * np.clip(wob[1], -1, 1)); m = fade > 0.01; depth = (0.17 if big else 0.10) * a * fade; groove(np.where(m, e, 99), 0.30, depth, 0.9)
        red += (0.55 if big else 0.34) * np.exp(-(s / 5.5) ** 2 - (u / (r * 0.9)) ** 2) * dorsal * (1 + 0.18 * wob[1]); 
        for s0, a in ([(-1.1, 1.0), (1.0, 0.75)] if x == "b" and i > 1 else [(-0.2, 1.0)]):   # inside of the joint
            e = s - s0 + 1.8 + 0.016 * u * u + w1 * 1.1; groove(np.where(palmar > 0.01, e, 99), 0.42, (0.36 if i > 1 else 0.24) * a * palmar * (0.85 + 0.2 * np.clip(wob[1], -1, 1)), 0.8)
    if i > 1:                                                                                 # where the finger meets the palm
        J = JOINT[B[f"f{i}a"]] * 1000; along = unit(J[1] - J[0]); q = P - J[0]; s, u = q @ along, q @ np.cross(along, (0, 0, 1)); base = {2: 13.5, 3: 13.0, 4: 13.5, 5: 11.5}[i]; palmar = step(0.05, 0.5, -NM @ n) * step(0.25, 0.6, own + 0.25)
        for s0, a in ((base, 1.0), (base + 2.3, 0.6)): groove(np.where((palmar > 0.01) & (np.abs(u) < 11), s - s0 + 0.012 * u * u + w1, 99), 0.40, 0.40 * a * palmar * np.exp(-(u / 9.5) ** 6), 0.8)
    for whole, part in zip(everything[4:], (height, red, dark)): whole[near_] = part
P, NM, FI, wob, height, red, dark = everything


def curve(points, n=10):
    p = np.array(points, float); out = []
    for k in range(len(p) - 1):
        a, b, c, d = p[max(k - 1, 0)], p[k], p[k + 1], p[min(k + 2, len(p) - 1)]
        for t in np.arange(n) / n: out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


def draw(points, w=0.0):
    """Distance to a curve given on x and y in mm, and how far along it."""
    p = curve(points); best, at = np.full(len(P), 99.0, np.float32), np.zeros(len(P), np.float32); lo, hi = p.min(0) - 6, p.max(0) + 6; m = np.where((P[:, 0] > lo[0]) & (P[:, 0] < hi[0]) & (P[:, 1] > lo[1]) & (P[:, 1] < hi[1]))[0]; q = P[m, :2] + np.stack([wob[0][m] * 0.8 + wob[1][m] * 0.3, wob[1][m] * 0.35 - wob[0][m] * 0.5], 1) * w; b, t0 = np.full(len(m), 99.0), np.zeros(len(m)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for k in range(len(p) - 1): e = p[k + 1] - p[k]; t = np.clip((q - p[k]) @ e / (e @ e), 0, 1); d = np.linalg.norm(q - p[k] - t[:, None] * e, axis=1); c = d < b; b[c] = d[c]; t0[c] = (L[k] + t[c] * (L[k + 1] - L[k])) / L[-1]
    best[m], at[m] = b, t0; return best, at


# ---- the lines of the palm and the wrist
palm = step(0.0, 0.45, -NM[:, 2]) * (1 - step(0.5, 0.9, FI.sum(1)))
for pts, depth, width in (([(44, 79), (33, 83), (18, 88), (4, 94), (-6, 103), (-9, 110)], 0.50, 0.50), ([(-34, 86), (-20, 85), (-5, 79), (12, 70), (26, 58), (33, 47)], 0.46, 0.48), ([(-35, 85), (-22, 78), (-11, 66), (-5, 50), (-5, 34), (-9, 18)], 0.55, 0.52), ([(4, 24), (6, 44), (8, 62), (6, 80)], 0.16, 0.40), ([(-22, 60), (-14, 54), (-2, 52)], 0.12, 0.35), ([(38, 66), (28, 68), (20, 66)], 0.14, 0.35), ([(-30, 62), (-24, 48), (-16, 34)], 0.10, 0.4), ([(30, 95), (22, 100), (14, 99)], 0.12, 0.35), ([(10, 40), (20, 52), (30, 70)], 0.09, 0.35)):
    d, t = draw(pts, 1.0); groove(d, width, 0.8 * depth * palm * step(0, 0.12, t) * (1 - step(0.82, 1, t)) * (0.85 + 0.25 * np.clip(wob[1], -1, 1)), 0.75)
under = step(0.1, 0.6, -NM[:, 2])
for y0, depth in ((3.5, 0.17), (-2.5, 0.22), (-8.5, 0.10)): groove(P[:, 1] - y0 - 0.0036 * (P[:, 0]) ** 2 + wob[0] * 0.45 + wob[1] * 0.12, 0.55, depth * under * np.exp(-(P[:, 0] / 16) ** 4) * (0.8 + 0.3 * np.clip(wob[0], -1, 1)), 0.4)
for k in range(9):                                                      # folds where the thumb meets the hand
    g = np.random.default_rng(300 + k); p0 = np.array([-34 + 1.5 * k, 74 - 3.6 * k]); d, t = draw([p0 + g.normal(0, 1, 2), p0 + np.array([6, -4]) + g.normal(0, 1, 2), p0 + np.array([12, -10]) + g.normal(0, 1, 2)], 1.0); groove(d, 0.35, 0.09 * np.sin(np.pi * t) * step(-0.6, 0.0, NM[:, 2]) * (1 - FI[:, 1:].sum(1)), 0.6)

# ---- the arm: loose skin over the point of the elbow, and the folds where the arm bends
at, blue, tip_side, outside = PL.T; O = PLACES["elbow"]; bony = np.exp(-((at - 1.0) / 0.075) ** 2) * step(0.35, 0.85, tip_side); bend = np.exp(-((at - 1.0) / 0.09) ** 2) * step(0.2, 0.8, -tip_side)
for k, x0 in enumerate((0.945, 0.965, 0.982, 1.0, 1.018, 1.036, 1.058)): groove((at - x0) * 245 + wob[0] * 1.5 + wob[1] * 0.5, 0.55, bony * (0.16, 0.24, 0.30, 0.30, 0.26, 0.20, 0.14)[k] * (0.8 + 0.4 * np.clip(wob[0], -1, 1)), 0.6)
for x0, deep_ in ((0.985, 0.30), (1.022, 0.20), (0.945, 0.10)): groove((at - x0) * 245 + wob[0] * 1.2 + wob[1] * 0.4, 0.55, deep_ * bend * (0.8 + 0.3 * np.clip(wob[1], -1, 1)), 0.5)
red += 0.55 * bony * (1 + 0.3 * wob[1])

# ---- fine structure
net, net2 = cells(1.15, 11), cells(0.62, 12); fine = noise(0.55, 21); grain = noise(1.6, 22)
rough_back = np.clip(back + top + 0.7 * arm * (1 - under), 0, 1); height -= rough_back * (0.030 * np.exp(-(net / 0.16) ** 2) + 0.017 * np.exp(-(net2 / 0.22) ** 2)); height += 0.007 * fine * rough_back + 0.010 * grain + 0.030 * wob[1] * inside
height -= inside * (0.016 * np.exp(-(net2 / 0.25) ** 2) + 0.018 * np.exp(-(net / 0.13) ** 2)); height += inside * 0.007 * fine
pick = rng.choice(len(P), int(AREA / 9.0), replace=False); pick = pick[rough_back[pick] > 0.7]; hair = np.exp(-(cKDTree(P[pick]).query(P, workers=8)[0] / 0.24) ** 2); height -= 0.030 * hair * rough_back          # pores of fine hairs

# ---- color, in linear light
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[k:k + 2], 16) for k in (1, 3, 5)]) / 255); srgb = lambda a: (lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055))(np.clip(a, 0, 1))
outer, inner, flush, deep, vein, tan = lin("#c99a80"), lin("#d1a18b"), lin("#c67f69"), lin("#a5614c"), lin("#a8958a"), lin("#b98667")
c = outer * (1 - inside[:, None]) + inner * inside[:, None]; mix = lambda c, to, k: c + (to - c) * np.clip(k, 0, 1)[:, None]
tip = np.zeros(len(P), np.float32)
for i in range(1, 6): d, n, _ = FRAME[i]; s = (P - JOINT[B[f"f{i}c"]][0] * 1000) @ d; L = np.linalg.norm(np.diff(JOINT[B[f"f{i}c"]], axis=0)) * 1000; tip += TI[:, i - 1] * step(0.25 * L, 0.95 * L, s)
knuckle = np.zeros(len(P), np.float32)
for i in (2, 3, 4, 5): J = JOINT[B[f"f{i}a"]][0] * 1000; knuckle += np.exp(-((P[:, 0] - J[0]) / 7.5) ** 2 - ((P[:, 1] - J[1]) / 8.5) ** 2) * step(-0.1, 0.4, NM[:, 2])
web = np.zeros(len(P), np.float32)                                      # between the fingers: the same skin seen through itself
for a, b in ((2, 3), (3, 4), (4, 5)): m = (JOINT[B[f"f{a}a"]].mean(0) + JOINT[B[f"f{b}a"]].mean(0)) * 500; web += np.exp(-(np.linalg.norm((P - m) * [1, 0.8, 0.7], axis=1) / 7.5) ** 2)
heel = np.exp(-(((P[:, 0] - 30) / 13) ** 2 + ((P[:, 1] - 30) / 20) ** 2)) + np.exp(-(((P[:, 0] + 30) / 14) ** 2 + ((P[:, 1] - 48) / 18) ** 2)); pads = np.exp(-((P[:, 1] - 101) / 8) ** 2)
c = mix(c, flush, 0.42 * red + 0.36 * knuckle * (1 + 0.25 * wob[1]) + 0.50 * tip * (0.7 + 0.5 * inside) + 0.30 * web + inside * (0.26 * heel + 0.22 * pads))
c = mix(c, deep, 0.85 * dark + 0.16 * web)
sunny = step(-0.5, 0.7, 0.75 * outside + 0.45 * tip_side) * step(0.45, 0.9, at); c = mix(c, tan, 0.30 * sunny * arm); c = mix(c, inner, 0.35 * arm * (1 - sunny)); c = mix(c, vein, 0.18 * np.clip(blue / 0.55, 0, 1) * (0.8 + 0.25 * wob[0]))      # brown on the outside, paler inside, with veins that show through
c = mix(c, flush, arm * (0.10 * noise(26, 81) + 0.09 * noise(9, 82, octaves=2)))
c = mix(c, tan, rough_back * (0.10 + 0.06 * noise(16, 61) + 0.05 * noise(5, 62))); c = mix(c, flush, 0.055 * noise(4.5, 63, octaves=3) + 0.05 * noise(14, 64) + 0.03); blotch = noise(2.6, 65, octaves=2); c = mix(c, inner, inside * np.clip(blotch - 0.2, 0, 1) * 0.16); c = mix(c, flush, inside * np.clip(-blotch - 0.1, 0, 1) * 0.18)
VEINS = [([(-15, 12), (-10, 34), (-13, 52), (-12, 70), (-15, 88)], 1), ([(14, 8), (12, 30), (17, 46), (11, 62), (9, 80), (10, 95)], 1), ([(30, 14), (27, 38), (30, 56), (28, 74), (29, 90)], 0.9), ([(-10, 34), (1, 45), (17, 46)], 0.7), ([(17, 46), (24, 50), (30, 56)], 0.7), ([(-6, -70), (-12, -40), (-14, -14), (-15, 12)], 0.8), ([(16, -66), (18, -36), (15, -12), (14, 8)], 0.8)]
for pts, a in VEINS: d, t = draw(pts, 0); c = mix(c, vein, 0.32 * a * np.exp(-(d / 2.2) ** 2) * step(0, 0.1, t) * (1 - step(0.85, 1, t)) * step(0.1, 0.6, NM[:, 2]) * (0.8 + 0.2 * wob[0]))
for pts, a in (([(-4, -70), (-3, -40), (0, -14), (2, 6)], 1), ([(9, -70), (7, -44), (9, -20), (6, 0)], 0.8), ([(-3, -40), (3, -30), (7, -44)], 0.6)): d, t = draw(pts, 0.4); c = mix(c, vein, 0.22 * a * np.exp(-(d / 2.0) ** 2) * under * step(0, 0.1, t) * (1 - step(0.7, 1, t)))      # inside of the wrist
spots = rng.choice(len(P), 900, replace=False); spots = spots[rough_back[spots] > 0.6]; sd, si = cKDTree(P[spots]).query(P, workers=8); size = np.random.default_rng(5).gamma(3, 0.16, len(spots)) + 0.2; weight = np.random.default_rng(6).uniform(0.05, 0.28, len(spots)); c = mix(c, lin("#94633f"), weight[si] * np.exp(-(sd / size[si]) ** 2) * rough_back)      # a few faint freckles
c = mix(c, deep, 0.10 * np.exp(-(net / 0.2) ** 2) * rough_back + 0.07 * hair * rough_back); c *= np.exp(0.030 * fine + 0.022 * grain + 0.02 * wob[0])[:, None]

# ---- fine hairs on the outer side of the lower arm. Each lies toward the little finger's side of the wrist
tree = cKDTree(P[::2]); g = np.random.default_rng(77); chance = arm * step(0.62, 1.15, at) * step(-0.55, 0.5, outside + 0.25 * tip_side) * (1 - 0.5 * step(1.85, 2.0, at)); root = g.choice(len(P), 3000, replace=False, p=chance / chance.sum()); n0 = NM[root]; way = np.array([0.10, 1.0, 0]) + 0.17 * g.normal(size=(len(root), 3)) + 0.30 * O; way -= n0 * (way * n0).sum(1, keepdims=True); way /= np.linalg.norm(way, axis=1, keepdims=True); side = np.cross(n0, way); long_ = g.uniform(4, 13, len(root)); curl = g.normal(0, 0.014, len(root)); hairs = np.zeros(len(P), np.float32)
for t in np.linspace(0, 1, 52): s = (t * long_)[:, None]; q = P[root] + way * s + side * (curl[:, None] * s * s); d, i = tree.query(q, workers=8); m = d < 0.9; np.maximum.at(hairs, i[m] * 2, np.float32(1 - t ** 2))
H_ = np.zeros(N * N, np.float32); H_[ok] = hairs; H_ = gaussian_filter(H_.reshape(N, N), 0.45).ravel()[ok] * 1.7; smooth = c; c = mix(c, lin("#5a3a28"), HAIRY * np.clip(H_, 0, 1))

# ---- bumps as directions: the sculpted folds against the soft shape that the browser shades with, plus everything drawn above
H = np.zeros(N * N, np.float32); H[ok] = height; H = gaussian_filter(H.reshape(N, N), 0.55); px = SIZE * 1000 / N; gx, gy = np.gradient(H, axis=1) / px, np.gradient(H, axis=0) / px
full = np.zeros((N * N, 3), np.float32); full[ok] = P; full = full.reshape(N, N, 3); tu = (np.roll(full, -1, 1) - np.roll(full, 1, 1)).reshape(-1, 3)[ok]; tv = -(np.roll(full, -1, 0) - np.roll(full, 1, 0)).reshape(-1, 3)[ok]
tu -= NM * (tu * NM).sum(1, keepdims=True); L = np.linalg.norm(tu, axis=1); good = (L > 0.5 * px) & (L < 6 * px); tu /= np.maximum(L, 1e-6)[:, None]; hand = np.sign((np.cross(NM, tu) * tv).sum(1)); bt = np.cross(NM, tu) * np.where(hand == 0, 1, hand)[:, None]
tilt = np.stack([(NS * tu).sum(1), (NS * bt).sum(1)], 1) / np.maximum((NS * NM).sum(1), 0.3)[:, None]; tilt[~good] = 0; most = 0.9 - 0.45 * step(0.6, 0.95, TI.max(1))[:, None]; tilt = most * np.tanh(tilt / most);      # calmer around the nails
soft = np.zeros((N, N, 2), np.float32); soft.reshape(-1, 2)[ok] = tilt; nx, ny = soft[..., 0] - gx, soft[..., 1] + gy
edge = distance_transform_edt(far < 1).ravel(); ramp = np.clip((edge.reshape(N, N) - 1) / 3, 0, 1); nx, ny = nx * ramp, ny * ramp                      # flat right at the seams, where neighbors on the map are not neighbors on the hand
n = np.dstack([nx, ny, np.ones((N, N))]); n /= np.linalg.norm(n, axis=2, keepdims=True)
r = 0.50 - 0.045 * (back + top) + 0.05 * inside + 0.09 * np.clip(dark, 0, 1) - 0.035 * tip + 0.028 * grain + 0.018 * fine + 0.03 * noise(7, 71) - 0.03 * knuckle; r = np.clip(r, 0.40, 0.64)
img = np.zeros((N * N, 3)); img[:] = srgb(c.mean(0)); img[ok] = srgb(c); R = np.full(N * N, 0.5); R[ok] = r; LO, HI = 0.35, 0.70
Image.fromarray((img.reshape(N, N, 3) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=93, subsampling=0)
bare = HERE.parent / "skin-arm-smooth"; bare.mkdir(exist_ok=True); plain = np.zeros((N * N, 3)); plain[:] = srgb(smooth.mean(0)); plain[ok] = srgb(smooth); Image.fromarray((plain.reshape(N, N, 3) * 255 + .5).astype(np.uint8)).save(bare / "color.jpg", quality=93, subsampling=0); json.dump({"id": "skin-arm-smooth", "about": "The same skin without the fine hairs. Bumps and roughness come from skin-arm", "source": "painted by materials/skin-arm/make.py", "license": "made for this project", "files": {"color": "color.jpg"}, "color": "#ffffff", "roughness": 0.5}, open(bare / "material.json", "w"), indent=1)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=93, subsampling=0); Image.fromarray(((R.reshape(N, N) - LO) / (HI - LO) * 255 + .5).clip(0, 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=90)
json.dump({"id": "skin-arm", "about": "Skin of everybody's arms and hands. Fits only the texture layout that assets/people/arm/dense.py makes", "source": "painted by make.py in this folder, on a hand made from the MakeHuman base mesh (CC0)", "license": "made for this project", "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}, "color": "#ffffff", "roughness": 0.5, "roughness_range": [LO, HI], "size_m": [round(SIZE, 4)] * 2, "sheen": 0.22, "sheen_color": "#d98a6c", "sheen_roughness": 0.5}, open(HERE / "material.json", "w"), indent=1)
print("mean", srgb(c.mean(0)) * 255, "height", height.min(), height.max(), "bump", np.abs(np.dstack([nx, ny])).mean())
