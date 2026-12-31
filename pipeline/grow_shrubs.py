#!/usr/bin/env -S uv run --quiet --with numpy --with scipy --with shapely python
"""Grows the garden plants near the house, from plants/<id>.json into build/plants/<id>/plant.{json,bin}.

    pipeline/grow_shrubs.py <plant id> ...       or: pipeline/grow_shrubs.py all

Every plant whose file has "garden" is grown here. Leaves come from one shared picture (materials/leaves-garden), copied to
build/plants/leaves-garden/. Shrubs have a "form": how stems rise ("stems", "path"), where the crown is ("clouds"), and how
branches fill it ("fill"). "sprigs" lists what grows on thin branches: shoots with leaves, needle sprays, flowers. Low
plants have "herbs" (see grow_flowers.py), alone, or scattered over the outline of a bed.
Extras in plant.json that grow.py does not write: leafmap, steps, fill, gloss, wood.lods (see pipeline/grow_trees.py).
"""
import json, math, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
from scipy.spatial import cKDTree
from grow import Mesh, ROOT, crown_light, frame, quat, save, srgb, structure, tube, unit, wood

SHEET = ROOT / "materials/leaves-garden"; CELL = json.loads((SHEET / "cells.json").read_text())["cells"]; UP = np.array([0, 0, 1.0]); GOLD = 2.39996
BARE = np.array([-1.0, 0.0])                                     # uv of parts without a picture


# ---------------------------------------------------------------- leaves

def widths(cell, rows, memo={}):
    """How far a leaf's flat pieces reach left and right in each row, so that nothing of the picture is cut off."""
    if (cell, rows) not in memo:
        H = np.array(CELL[cell]["hull"]); k = np.linspace(0, 1, len(H)); side = np.stack([0.5 - H[:, 0], H[:, 1] - 0.5], 1) + 0.01; w = np.array([side[round(t * (len(H) - 1))] for t in np.linspace(0, 1, rows + 1)]).clip(0.02)
        q = k * rows; i = np.minimum(q.astype(int), rows - 1); f = q - i
        for _ in range(60):
            for s in (0, 1):
                short = side[:, s] - (w[i, s] * (1 - f) + w[i + 1, s] * f); j = short.argmax()
                if short[j] > 0.004: g = f[j]; add = short[j] / (g * g + (1 - g) ** 2); w[i[j], s] += add * (1 - g); w[i[j] + 1, s] += add * g
        memo[cell, rows] = np.stack([np.maximum(0.5 - w[:, 0], 0), np.minimum(0.5 + w[:, 1], 1)], 1)
    return memo[cell, rows]


def surf(m, base, d, up, cell, L, sway, tint=1.0, rows=2, cols=3, fold=0.22, droop=0.3, stand=None, wide=1.0):
    """One leaf, spray, or petal from the picture. It curves down toward its tip (droop, radians in all) and folds along its rib.
    sway: bend, flutter, phase, thickness. stand: how much the tip bends more than the base, for blades that rise from the ground."""
    c = CELL[cell]; u0, v0, u1, v1 = c["uv"]; W = widths(cell, rows); A = c["aspect"] * L * wide; d = unit(np.asarray(d, float)); side = unit(np.cross(d, up)); n = np.cross(side, d); base = np.asarray(base, float)
    ts = np.linspace(0, 1, rows + 1); P, N, UV, S, T = [], [], [], [], []; bend, flutter, phase, thick = sway; cf, sf = math.cos(fold), math.sin(fold)
    for j, t in enumerate(ts):
        lo, hi = W[j]
        a = droop * t; p = base + (d * (math.sin(a) / droop) - n * ((1 - math.cos(a)) / droop)) * L if abs(droop) > 1e-3 else base + d * L * t; nn = n * math.cos(a) + d * math.sin(a); b = bend + (stand or 0) * t ** 1.7
        for x in (lo, 0.5, hi) if cols == 3 else (lo, hi):
            w = (x - 0.5) * A; P.append(p + side * w * cf + nn * abs(w) * sf); N.append(unit(nn - side * np.sign(w) * fold * 1.1)); UV.append((u0 + x * (u1 - u0), v0 + t * (v1 - v0))); S.append((b, flutter * (0.15 + 0.85 * t), phase, thick))
    for j in range(rows):
        for i in range(cols - 1): q = j * cols + i; T += [(q, q + 1, q + cols + 1), (q, q + cols + 1, q + cols)]
    m.add(P, N, UV, np.clip(tint, 0, 4), S, T)


def disc(m, p, axis, cell, R, sway, cup=0.3, n=4, spin=0.0, tint=1.0):
    """A flower, a flower head, or a shoot seen from its tip: a shallow cone facing axis. cup > 0: a bowl, < 0: a dome."""
    u0, v0, u1, v1 = CELL[cell]["uv"]; F = frame(axis, spin); a = np.arange(n) / n * 2 * np.pi + np.pi / 4; s = 1 / max(abs(np.cos(a[0])), abs(np.sin(a[0]))) if n == 4 else 1.0
    e = np.stack([np.cos(a), np.sin(a)], 1) * s; e = np.clip(e * (1 if n == 4 else 1.12), -1, 1); r = np.linalg.norm(e, axis=1); P = np.vstack([p, p + R * (e[:, :1] * F[:, 0] + e[:, 1:] * F[:, 1]) + F[:, 2] * (cup * R * r[:, None])])
    N = np.vstack([F[:, 2], unit(F[:, 2] - cup * (e[:, :1] * F[:, 0] + e[:, 1:] * F[:, 1]))]); q = np.vstack([[0, 0], e]) * 0.5 + 0.5; m.add(P, N, np.stack([u0 + q[:, 0] * (u1 - u0), v0 + q[:, 1] * (v1 - v0)], 1), tint, sway, [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)])


def rod(m, pts, r0, r1, color, bend, sides=3):
    """A thin green or brown stem without a picture."""
    o = len(m.uv); pts = np.asarray(pts, float); tube(m, pts, np.linspace(r0, r1, len(pts)), srgb(color) if isinstance(color, str) else color, sides, np.stack([np.broadcast_to(bend, len(pts)), 0 * pts[:, 0], 0 * pts[:, 0], 0 * pts[:, 0] + 1], 1)); m.uv[o] = np.broadcast_to(BARE, m.uv[o].shape).copy()


def strip(m, p, q, w, color, b0, b1):
    """A leaf stalk or flower stalk, too thin to need more than one flat side."""
    d = unit(q - p); s = unit(np.cross(d, UP + [0.31, 0.17, 0])) * w; m.add([p - s, p + s, q + s * 0.8, q - s * 0.8], unit(np.cross(s, d)), [BARE] * 4, srgb(color), [(b0, 0, 0, 1)] * 2 + [(b1, 0, 0, 1)] * 2, [(0, 1, 2), (0, 2, 3)])


def hue(rng, k, lo=0.10): return np.exp(rng.normal(0, lo)) * np.exp(rng.normal(0, 0.035, 3)) * np.array(k.get("tint", [1, 1, 1]))


# ---------------------------------------------------------------- what grows on a branch. z points along the branch, x toward the light

def shoot(m, k, rng, d):
    """A twig with leaves in pairs, one by one, or in a whorl at its end, and perhaps flowers there."""
    L = k["twig"]; full = k["count"]; n = full if d == 2 or "bloom" in k else math.ceil(full * (0.32, 0.55)[d]); zig = np.cumsum(rng.normal(0, 0.05, (5, 3)) * [1, 1, 0.1], 0) * L * 0.6; zig -= zig[0]; line = np.stack([np.zeros(5), np.zeros(5), np.linspace(0, L, 5)], 1) + zig + np.outer(np.linspace(0, 1, 5) ** 2, [k.get("rise", 0.0) * L, 0, 0]); at = lambda u: np.array([np.interp(u, np.linspace(0, 1, 5), line[:, a]) for a in range(3)])
    if d > 0 and L > 0.02: rod(m, line[::2] if d == 2 and k.get("rod", 2) > 1 else line[::4], k.get("twig_radius", 0.0016), k.get("twig_radius", 0.0016) * 0.5, k.get("stem", "#6b5a44"), np.array([0, 0.25, 1]) if d == 2 and k.get("rod", 2) > 1 else np.array([0, 1]))
    kind = k.get("order", "spiral"); size0 = k["leaf"] * (full / n) ** 0.5
    for j in range(n):
        if kind == "pair": q = j // 2; pairs = (n + 1) // 2; u = (q + 0.55) / pairs if j < n - 1 or n % 2 == 0 else 1.0; a = np.pi * j + (q % 2) * np.pi / 2 * k.get("turned", 1.0) + np.pi / 2 + rng.normal(0, 0.2)
        elif kind == "whorl": u = 1 - k.get("whorl", 0.18) * rng.random(); a = j * GOLD + rng.normal(0, 0.2)
        elif kind == "row": u = (j + 0.6) / n; a = np.pi / 2 + np.pi * j + rng.normal(0, 0.25)
        else: u = (j + 0.6) / n; a = j * GOLD + rng.normal(0, 0.3)
        last = j == n - 1 and kind != "whorl"; tilt = np.radians(rng.normal(k.get("angle", 55), 9)) * (0.3 if last and k.get("tip", True) else 1) * (0.55 + 0.45 * (j + 1) / n if kind == "whorl" else 1)
        z = np.array([np.cos(a) * np.sin(tilt), np.sin(a) * np.sin(tilt), np.cos(tilt)]); z = unit(z + np.array([k.get("toward", 0.0), 0, 0])); p = at(min(u, 1)); size = size0 * rng.normal(1, 0.10) * (k.get("small", 0.62) + (1 - k.get("small", 0.62)) * np.sin(np.pi * min(u * 0.75 + 0.2, 1))); stalk = k.get("stalk", 0.1) * size
        name = k["cells"][rng.integers(len(k["cells"]))]; c = hue(rng, k)
        if u > k.get("new_from", 2): name = k["new"][rng.integers(len(k["new"]))]; size *= k.get("new_size", 0.8)
        if d > 1 and stalk > 0.010: strip(m, p, p + z * stalk, 0.0011, k.get("petiole", "#8a9a58"), u * u, u * u)
        face = unit(np.array([k.get("light", 1.2), 0, 0]) + np.array([0, 0, 1.0]) * k.get("lift", 0.5) + rng.normal(0, k.get("loose", 0.28), 3)); surf(m, p + z * stalk, z, face, name, size, (u * u, 1, rng.random(), k.get("thick", 0.0)), c, *((k.get("rows", 3), k.get("cols", 3)) if d == 2 else (k.get("rows1", 1), 3 if k.get("fold1") else 2) if d == 1 else (1, 2)), k.get("fold", 0.22), k.get("droop", 0.4) * rng.uniform(0.5, 1.6))
    if "bloom" in k: bloom(m, k["bloom"], at(1.0), unit(line[-1] - line[-2] + [0.4, 0, 0]), rng, d)


def bloom(m, b, p, axis, rng, d):
    """Flowers at the end of a shoot."""
    t = b["type"]; c = np.array(b.get("tint", [1, 1, 1])); R = b["radius"]
    if t == "head":                                                 # a flat or domed head on spreading green rays
        q = p + axis * b.get("stalk", 0.03); rod(m, [p, q], 0.0016, 0.0013, b.get("stem", "#8aa055"), 1.0) if d else None
        if d == 2:
            for j in range(7): a = j / 7 * 6.283 + rng.random() * 0.3; F = frame(axis, a); strip(m, q, q + axis * R * 0.34 + F[:, 0] * R * 0.55, 0.0008, b.get("stem", "#8aa055"), 1.0, 1.0)
        lift = q + axis * R * 0.62; cells = b["cells"]; disc(m, lift, axis, cells[rng.integers(len(cells))], R, (1, 0.15, rng.random(), 0.35), -b.get("dome", 0.22), 8 if d == 2 else 4, rng.random() * 6.28, c * rng.uniform(0.93, 1.03))
        if d == 2: disc(m, lift - axis * R * 0.13, axis, cells[rng.integers(len(cells))], R * 0.93, (1, 0.12, rng.random(), 0.35), -b.get("dome", 0.22) * 1.2, 6, rng.random() * 6.28, c * 0.93)
    elif t == "truss":                                              # azalea: two to four open funnels
        for j in range(b["count"]):
            a = j / b["count"] * 6.283 + rng.normal(0, 0.3); F = frame(axis, a); z = unit(axis + F[:, 0] * rng.uniform(0.45, 0.95)); q = p + z * R * 1.0; tint = c * rng.uniform(0.92, 1.06)
            if d == 2: rod(m, [p, p + z * R * 0.25, q - z * R * 0.12], 0.0012, 0.0030, b.get("tube", "#d98aa6"), 1.0, 4)
            disc(m, q - z * R * 0.12, z, b["cells"][rng.integers(len(b["cells"]))], R, (1, 0.35, rng.random(), 0.8), 0.30, 8 if d == 2 else 4, rng.random() * 6.28, tint)
    elif t == "strings":                                            # pieris
        for j in range(b["count"] if d else 1): a = j * 2.2 + rng.random(); F = frame(axis, a); z = unit(F[:, 0] + axis * 0.35); surf(m, p, z, axis, b["cells"][0], R, (1, 0.5, rng.random(), 0.4), c, 2 if d == 2 else 1, 2, 0.25, b.get("droop", 1.1))


def comb(m, k, rng, d):
    """Spruce: a spray of short shoots, each with needles all around and a star of needles at its end. In May the ends are fresh and pale."""
    L = k["twig"]; todo = [(np.zeros(3), np.array([0, 0, 1.0]), L)]; n = k.get("side", 4) if d else 3
    for j in range(n): u = 0.18 + 0.62 * j / max(n - 1, 1); sg = 1 if j % 2 else -1; a = np.radians(rng.normal(52, 7)); todo.append((np.array([0, 0, L * u]), unit(np.array([rng.normal(0.12, 0.10), sg * np.sin(a), np.cos(a)])), L * (0.72 - 0.34 * u) * rng.uniform(0.85, 1.12)))
    for p, z, l in todo:
        line = np.stack([p, p + z * l * 0.5, p + z * l + [0.06 * l, 0, 0]]); c = hue(rng, k, 0.08) * (1, 0.90, 0.78)[2 - d]; planes = (3, 3, 3)[2 - d]; W = k["needle"] * (1, 1.12, 1.55)[2 - d]; spin = rng.random() * 6.28; b = lambda q: (q[2] / L) ** 2
        if d == 2 and l == L: rod(m, line[::2], k.get("twig_radius", 0.0022), 0.0014, k.get("stem", "#80664a"), np.clip([b(q) for q in line[::2]], 0, 1.5))
        F = frame(z, spin); base, top = line[0], line[2]
        for j in range(planes):
            a = j / planes * 2 * np.pi if d else j * np.pi; r = F[:, 0] * np.cos(a) + F[:, 1] * np.sin(a) - np.array([0.25, 0, 0]) * 0; cell = k["cells"][rng.integers(len(k["cells"]))]; u0, v0, u1, v1 = CELL[cell]["uv"]; v = v0 + (v1 - v0) * min(1, l / (W * 2.2)); nn = unit(np.cross(z, r) * 0.5 + r)
            m.add([base, base + r * W, top + r * W * 0.8, top], [nn] * 4, [(u0, v0), (u1, v0), (u1, v), (u0, v)], c * (0.93 if r[0] < 0 else 1.04), [(b(base), 0.05, 0, 0.5)] * 2 + [(min(b(top), 1.5), 0.05, 0, 0.5)] * 2, [(0, 1, 2), (0, 2, 3)])
        fresh = rng.random() < k.get("fresh", 0.7); star = k["star_new"] if fresh else k["star"]; s = (min(b(top), 1.5), 0.05, 0, 0.45)
        if d == 2 or (d and l == L): disc(m, top - z * W * 0.10, z, star, W * (0.80 if fresh else 0.95), s, 0.45, 5 if d == 2 else 4, rng.random() * 6.28, c * np.array(k.get("star_tint", 1.0)))


def plume(m, k, rng, d):
    """Juniper: a feathery tip of several cord sprays that all point the same way."""
    n = (k["count"], max(2, round(k["count"] * 0.62)), max(1, round(k["count"] * 0.34)))[2 - d]; L = k["twig"]; grow = (k["count"] / n) ** 0.35
    if d == 2: rod(m, [(0, 0, 0), (0, 0, L * 0.55)], k.get("twig_radius", 0.002), 0.001, k.get("stem", "#7a5f45"), [0, 0.4])
    for j in range(n):
        u = (j + 0.4) / n; a = j * GOLD + rng.normal(0, 0.3); tilt = np.radians(rng.normal(k.get("angle", 30), 6)) * (1 - 0.75 * u) if j < n - 1 else 0.05; z = np.array([np.cos(a) * np.sin(tilt), np.sin(a) * np.sin(tilt), np.cos(tilt)]); out = unit(np.array([np.cos(a), np.sin(a), 0.25]) + [0.35, 0, 0]); p = np.array([0, 0, L * 0.62 * u * k.get("along", 1.0)]); l = L * rng.uniform(0.62, 0.85) * grow
        c = hue(rng, k, 0.08); surf(m, p, z, out, k["cells"][rng.integers(len(k["cells"]))], l, ((p[2] / L) ** 1.5, 0.25, rng.random(), 0.45), c, 2 if d == 2 else 1, 2, 0.28, -k.get("curl", 0.35) * rng.uniform(0.4, 1.5), stand=0.6)


def fan(m, k, rng, d):
    """Arborvitae: flat fans side by side, standing on edge."""
    n = (k["count"], max(2, round(k["count"] * 0.6)), 1)[2 - d]; L = k["twig"]
    for j in range(n):
        u = (j + 0.5) / n; a = rng.normal(0, 0.30); tilt = np.radians(rng.normal(34, 9)) * (1 if j % 2 else -1) * (1 - 0.8 * u); z = unit(np.array([rng.normal(0, 0.10), np.sin(tilt), np.cos(tilt)])); face = unit(np.array([np.cos(a), np.sin(a), 0.1])); p = np.array([rng.normal(0, 0.012), 0, L * 0.45 * u])
        surf(m, p, z, face, k["cells"][rng.integers(len(k["cells"]))], L * rng.uniform(0.6, 0.85) * (1 if d else 1.35), ((p[2] / L) ** 1.5, 0.2, rng.random(), 0.45), hue(rng, k, 0.08), 2 if d == 2 else 1, 3 if d == 2 else 2, rng.uniform(0.05, 0.25), k.get("droop", 0.3) * rng.uniform(-0.3, 1.6), stand=0.6)


SPRIGS = {"shoot": shoot, "comb": comb, "plume": plume, "fan": fan}


# ---------------------------------------------------------------- branches

def cloud(e, rng, n):
    """Points that branches grow toward. Kinds: turned (a turned shape), dome (a skin like an umbrella), tiers (flat layers), flames (several pointed tips)."""
    kind = e["kind"]; out = []; have = 0
    while have < n:
        a = rng.random(n * 2) * 2 * np.pi; q = np.sqrt(rng.random(n * 2)); lump = 1 + e.get("lumps", 0.12) * (np.sin(a * 3 + e.get("turn", 0)) * 0.6 + np.sin(a * 5 + 2 * e.get("turn", 0)) * 0.4)
        if kind == "turned":
            t = rng.random(n * 2); prof = np.array(e["profile"], float); r = np.interp(t, np.linspace(0, 1, len(prof)), prof); keep = rng.random(n * 2) < (r / prof.max()) ** 2; lump = lump + e.get("lumps", 0.12) * np.sin(a * 4 + t * 7) * 0.7; rr = r * q ** e.get("shell", 0.7) * lump * e["radius"]; z = e["base"] + t * (e["top"] - e["base"])
        elif kind == "dome":
            rr = q * e["radius"] * lump; f = rr / e["radius"]; z = e["top"] - (e["top"] - e["rim"]) * np.clip(f, 0, 1.2) ** e.get("power", 2.4) - rng.random(n * 2) * e.get("skin", 0.2) * (0.4 + 0.6 * f) + 0.05 * np.sin(a * 6 + f * 9); keep = np.ones(n * 2, bool)
        elif kind == "tiers":
            T = np.array(e["tiers"], float); i = rng.choice(len(T), n * 2, p=T[:, 1] ** 2 / (T[:, 1] ** 2).sum()); rr = q ** e.get("shell", 0.8) * T[i, 1] * lump * (1 + 0.1 * np.sin(a * 2 + i * 2.1)); z = T[i, 0] + rng.normal(0, e.get("thick", 0.02), n * 2) + e.get("tilt", 0.06) * rr; keep = np.ones(n * 2, bool)
        elif kind == "flames":
            F = np.array(e["flames"], float); v = F[:, 3] ** 2 * (F[:, 4] - F[:, 2]); i = rng.choice(len(F), n * 2, p=v / v.sum()); t = rng.random(n * 2); r = np.interp(t, [0, 0.18, 0.5, 0.8, 1], e.get("profile", [0.55, 1, 0.85, 0.45, 0.05])); keep = rng.random(n * 2) < r ** 2; rr = r * q ** e.get("shell", 0.6) * F[i, 3] * lump; z = F[i, 2] + t * (F[i, 4] - F[i, 2]); lean = t ** 1.3
            p = np.stack([np.cos(a) * rr + F[i, 0] * (0.45 + 0.55 * lean), np.sin(a) * rr + F[i, 1] * (0.45 + 0.55 * lean), z], 1); out.append(p[keep]); have += keep.sum(); continue
        p = np.stack([np.cos(a) * rr * e.get("stretch", 1.0) + e.get("shift", [0, 0])[0], np.sin(a) * rr + e.get("shift", [0, 0])[1], z], 1); out.append(p[keep]); have += keep.sum()
    return np.concatenate(out)[:n]


class Wood:
    """Branch points and what each one grew from."""
    def __init__(s): s.P, s.up = [], []
    def add(s, p, parent): s.P.append(np.asarray(p, float)); s.up.append(parent); return len(s.P) - 1

    def run(s, start, p, d, L, step, rng, up=0.0, sag=0.0, wiggle=0.05, out=None):
        """One branch from a point. up: turns toward the sky, sag: hangs more toward its end."""
        ids = []; n = max(1, round(L / step)); d = unit(np.asarray(d, float)); last = start
        if start < 0: last = s.add(p, -1); ids.append(last)
        for i in range(n): d = unit(d + UP * (up - sag * ((i + 1) / n) ** 1.3) * step * 6 + rng.normal(0, wiggle, 3)); p = p + d * L / n; last = s.add(p, last); ids.append(last)
        return ids


def stems(W, f, rng):
    """Stems from the ground and the branches on them, by rule."""
    st = f["step"]; n = f["count"]; lo, hi = f.get("angle", [4, 20]); every = []
    for i in range(n):
        a = i * GOLD + rng.normal(0, 0.25); r = f.get("spread", 0.08) * math.sqrt((i + 0.5) / n); lean = math.radians(lo + (hi - lo) * ((i + 0.5) / n) ** 0.7 + rng.normal(0, 3)); L = rng.uniform(*f["length"]) * (1 - f.get("shorter", 0.0) * (i / n))
        d = [math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean)]; ids = W.run(-1, np.array([math.cos(a) * r, math.sin(a) * r, -0.03]), d, L, st, rng, f.get("up", 0.02), f.get("sag", 0.0), f.get("wiggle", 0.04)); every.append((ids, L, a))
    for lv in f.get("side", []):
        more = []
        for ids, L, a0 in every:
            if len(ids) < 3: continue
            k = rng.poisson(L * (1 - lv.get("from", 0.2)) / lv["every"]) if not lv.get("pairs") else 2 * round(L * (1 - lv.get("from", 0.2)) / lv["every"] / 2)
            for j in range(k):
                q = j // 2 / max(1, k // 2 - 1e-6) if lv.get("pairs") else (j + rng.random()) / max(k, 1); u = min(lv.get("from", 0.2) + (0.98 - lv.get("from", 0.2)) * q, 0.98); i = ids[min(int(u * len(ids)), len(ids) - 1)]; up = W.up[i]
                if up < 0: continue
                d = unit(W.P[i] - W.P[up]); a = (j % 2) * np.pi + (j // 2) * 1.6 + a0 if lv.get("pairs") else a0 + j * GOLD + rng.normal(0, 0.4); g = math.radians(rng.normal(lv.get("angle", 42), 7)); F = frame(d, a); z = d * math.cos(g) + F[:, 0] * math.sin(g); l = L * lv["ratio"] * (1 - lv.get("taper", 0.6) * u) * rng.uniform(0.7, 1.2)
                if l > st * 0.8: more.append((W.run(i, W.P[i], z, l, min(st, l / 2), rng, lv.get("up", 0.05), lv.get("sag", 0.0), lv.get("wiggle", 0.06)), l, a))
        every = more if lv.get("deeper", True) else every + more
    return W


def fill(W, f, A, rng):
    """Branches grow toward free space in the crown (as in grow.py), from the wood that is there already."""
    step, reach, kill = f["step"], f["reach"], f["kill"]; alive = np.ones(len(A), bool)
    for _ in range(f.get("rounds", 200)):
        P = np.array(W.P); tree = cKDTree(P); dist, near = tree.query(A[alive]); ok = dist < reach
        if not ok.any(): break
        pull = {}
        for q, i in zip(A[alive][ok], near[ok]): pull.setdefault(int(i), []).append(unit(q - P[i]))
        grown = 0
        for i, v in pull.items():
            back = unit(P[i] - P[W.up[i]]) if W.up[i] >= 0 else UP; r = P[i] * [1, 1, 0]; d = unit(np.mean(v, 0) + back * f.get("momentum", 0.35) + UP * f.get("rise", 0.1) + (unit(r) * f.get("out", 0.0) if np.linalg.norm(r) > 0.05 else 0) + rng.normal(0, f.get("wiggle", 0.12), 3)); q = P[i] + d * step
            if tree.query(q)[0] < step * 0.45: continue
            W.add(q, i); grown += 1
        if not grown: break
        alive[alive] = cKDTree(np.array(W.P)).query(A[alive])[0] > kill


def skeleton(form, rng):
    W = Wood()
    for path in form.get("paths", []):                                 # stems drawn by hand: [x, y, z] points, "from" names an earlier path and point
        q = np.array(path["points"], float); start = -1
        if "from" in path: start = names[path["from"][0]][min(int(path["from"][1] * len(names[path["from"][0]])), len(names[path["from"][0]]) - 1)]; q = np.vstack([W.P[start], q])
        else: names = {}
        from scipy.interpolate import CubicSpline
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); n = max(2, round(s[-1] / form["step"])); line = CubicSpline(s, q)(np.linspace(0, s[-1], n + 1)) if len(q) > 2 else q[0] + (q[1] - q[0]) * np.linspace(0, 1, n + 1)[:, None]
        line = line + np.concatenate([np.zeros((1, 3)), rng.normal(0, path.get("rough", 0.004), (n, 3))]); ids = []; last = start
        for i, p in enumerate(line):
            if i == 0 and start >= 0: continue
            last = W.add(p, last); ids.append(last)
        names[path["id"]] = ids
    for f in form.get("stems", []): stems(W, {"step": form["step"], **f}, rng)
    if "clouds" in form:
        c = form["clouds"]; A = np.concatenate([cloud(e, rng, e["points"]) for e in c]); fill(W, {"step": form["step"], **form["fill"]}, A, rng)
    for h in form.get("hang", []):                                     # weeping twigs from the outside of the crown
        P = np.array(W.P); r = np.hypot(P[:, 0], P[:, 1]); kids = np.bincount([u for u in W.up if u >= 0], minlength=len(P)); ids = np.flatnonzero((r > h["from"]) & (kids <= 1) & (P[:, 2] > h.get("above", 0.3))); rng.shuffle(ids)
        for i in ids[:h["count"]]:
            o = unit(P[i] * [1, 1, 0]); d = unit(o * rng.uniform(0.5, 1.1) + rng.normal(0, 0.35, 3) + UP * rng.uniform(-0.3, 0.3)); W.run(int(i), P[i], d, min(rng.uniform(*h["length"]), max(0.05, P[i][2] - h.get("floor", 0.25))), h.get("step", form["step"]), rng, 0.0, h.get("sag", 1.6), h.get("wiggle", 0.08))
    P, parent = np.array(W.P), np.array(W.up)
    # The first branch point comes first for every stem. Children always come after their parents.
    return P, parent


# ---------------------------------------------------------------- putting it together

def small(a, scale, kind=np.int16):
    lim = np.iinfo(kind).max; a = np.asarray(a, float); scale = max(scale, float(np.abs(a).max()) / lim); return np.round(a / scale).astype(kind), scale


def keep(arrays, name, a):
    """A shape, in small whole numbers."""
    arrays.update({f"{name}.position": small(a["position"], 1 / 32000), f"{name}.normal": small(a["normal"], 1 / 127, np.int8), f"{name}.uv": small(a["uv"], 1 / 32000), f"{name}.index": a["index"], **({f"{name}.color": small(a["color"], 1 / 16000), f"{name}.sway": small(a["sway"], 1 / 16000)} if "color" in a else {f"{name}.flex": small(a["flex"], 1 / 8000)})})


def batch(out, arrays, make, k, seed, n, pos, rot, scale, light, bent, flex, reach, rng, limit=None):
    """One shape in three versions, and all the places where it stands."""
    if not n: return
    name = f"b{len(out['batches'])}"; b = {"name": name, "count": n, "lods": []}
    for d in (2, 1, 0): m = Mesh(); make(m, k, np.random.default_rng(seed), d); s = m.arrays(); b["lods"].append(len(s["index"]) // 3); keep(arrays, f"{name}.lod{2 - d}", s)
    o = rng.permutation(n)                                           # any first part of the list is an even thinning
    arrays.update({f"{name}.offset": pos[o].astype(np.float32), f"{name}.turn": small(rot[o], 1 / 32767), f"{name}.flex": small(flex[o], 1 / 8000), f"{name}.look": small(np.column_stack([scale, light, rng.random(n), np.broadcast_to(reach, n)])[o], 1 / 8000), f"{name}.open": small(bent[o], 1 / 127, np.int8)}); out["batches"].append(b)


def places(k, P, parent, r, flex, kids, rng, center):
    """Where sprigs of one kind stand: along thin branches ("along") or only at their ends ("ends")."""
    pos, rot, scale, fl = [], [], [], []; a = rng.random() * 6.28; bare = np.array([not c for c in kids]); thin = (r < k.get("max_radius", 0.006)) & (parent >= 0)
    if "above" in k: thin &= P[:, 2] > k["above"]
    if "below" in k: thin &= P[:, 2] < k["below"]
    if "outside" in k: thin &= np.linalg.norm((P - center) * [1, 1, 0.8], axis=1) > k["outside"]
    for i in np.flatnonzero(thin & (bare if k.get("where") == "ends" else True)):
        d = unit(P[i] - P[parent[i]]); L = np.linalg.norm(P[i] - P[parent[i]]); out = (P[i] - center) * [1, 1, k.get("out_z", 0.6)]; out = unit(out) if np.linalg.norm(out) > 1e-6 else UP
        num = int(rng.random() < k.get("share", 1.0)) if k.get("where") == "ends" else rng.poisson(L / k["spacing"] * (1.0 if not bare[i] else 1.3)) + (1 if bare[i] and k.get("ends", True) else 0)
        for j in range(num):
            a += GOLD; end = (k.get("where") == "ends" or (bare[i] and j == 0 and k.get("ends", True))); F = frame(d, a); tilt = np.radians(rng.normal(k.get("twig_angle", 45), 12)) * (0.2 if end else 1)
            z = unit(F[:, 0] * np.sin(tilt) + d * np.cos(tilt) + UP * k.get("reach_up", 0.2) + out * k.get("reach_out", 0.3)); s = 1.0 if end else rng.random(); up = UP * k.get("light_up", 1.0) + out * k.get("light_out", 0.6) + rng.normal(0, k.get("free", 0.25), 3)
            if k.get("face") == "side": up = np.cross(UP, out * [1, 1, 0]) + rng.normal(0, k.get("free", 0.25), 3)
            x = up - z * (up @ z); x = unit(x) if np.linalg.norm(x) > 1e-3 else frame(z, 0)[:, 0]; rot.append(quat(np.stack([x, np.cross(z, x), z], 1))); pos.append(P[parent[i]] * (1 - s) + P[i] * s); scale.append(rng.uniform(*k.get("sizes", [0.8, 1.15])))
            fl.append(flex[parent[i]] * (1 - s) + flex[i] * s if flex[parent[i], 1] == flex[i, 1] and flex[parent[i], 3] == flex[i, 3] else flex[i])
    return tuple(np.array(v, float).reshape(-1, n) for v, n in ((pos, 3), (rot, 4), (scale, 1), (fl, 4)))


def leaf_area(k):
    c = [CELL[n] for n in k["cells"]]; size = k.get("leaf", k.get("twig", 0.1) * 0.75); return np.mean([v["aspect"] * v["cover"] for v in c]) * size ** 2 * k.get("count", 14) if k["type"] != "comb" else k["twig"] * k["needle"] * 6


def shrub(cfg, rng, out, arrays):
    form = cfg["form"]; P, parent = skeleton(form, rng); kids, r, branch, flex, along = structure(P, parent, {"pipe": form.get("pipe", 2.4), "tip_radius": form.get("tip", 0.0018)})
    roots = np.flatnonzero(parent < 0); tip = form.get("tip", 0.0018); k = (form["stem_radius"] - tip) / max(r[roots].max() - tip, 1e-6); r = tip + (r - tip) * k; lods = []
    if form.get("taper"):                                             # canes: thick at the ground, thin at the end, whatever grows on them
        ahead = np.zeros(len(P))
        for i in range(len(P) - 1, 0, -1):
            if parent[i] >= 0: ahead[parent[i]] = max(ahead[parent[i]], ahead[i] + np.linalg.norm(P[i] - P[parent[i]]))
        r = np.maximum(r if r.max() > tip * 1.01 else 0 * r + tip, tip + (form["stem_radius"] - tip) * (ahead / ahead.max()) ** form["taper"])
    for level, (thin, sides) in enumerate(((form.get("wood_min", tip * 1.05), 1), (max(tip * 1.7, 0.0032), 1), (max(tip * 3.5, 0.008), 1))):
        c = {"bark_m": form.get("bark_m", 0.3), "wood_min": thin}; w = wood(P, parent, kids, r, branch, flex, along, c) if (r > thin).any() else None
        if w is None: break
        n = "wood" if level == 0 else f"wood.lod{level}"; keep(arrays, n, w); lods.append(len(w["index"]) // 3)
    out["wood"] = {"material": cfg["bark"], "tris": lods[0], "lods": lods}; ends = P[r < form.get("tip", 0.0018) * 3]; center = np.append(np.median(ends[:, :2], 0), np.quantile(ends[:, 2], form.get("heart", 0.4)))
    sets = [(q, *places(q, P, parent, r, flex, kids, rng, center)) for q in cfg["sprigs"]]; cells = np.concatenate([s[1] for s in sets]); weight = np.concatenate([np.full(len(s[1]), leaf_area(s[0])) for s in sets]); light, bent = crown_light(cells, cells, weight.mean() * form.get("dense", 0.5) / 0.16 ** 2); o = 0; leaves = 0
    for q, pos, rot, scale, fl in sets:
        n = len(pos); v = q.get("variants", 3); pick = rng.integers(0, v, n); li, be = light[o:o + n], bent[o:o + n]; o += n; leaves += n * q.get("count", 1)
        for j in range(v): s = pick == j; batch(out, arrays, SPRIGS[q["type"]], q, 100 + j * 17 + cfg.get("seed", 1), int(s.sum()), pos[s], rot[s], scale[s, 0], li[s], be[s], fl[s], 0.0, rng)
    out["height"] = float(cells[:, 2].max()) + 0.05; out["radius"] = float(np.quantile(np.hypot(cells[:, 0], cells[:, 1]), 0.995)) + 0.05; return f"{len(P)} branch points, {len(cells)} sprigs, about {leaves} leaves, stem {r[roots].max() * 200:.1f} cm, light {light.min():.2f} to {light.max():.2f}"


def grow(pid):
    cfg = json.loads((ROOT / "plants" / f"{pid}.json").read_text()); rng = np.random.default_rng(cfg.get("seed", 1)); out = {"id": pid, "height": 0, "batches": []}; arrays = {}
    if "same_as" in cfg: cfg = merge(json.loads((ROOT / "plants" / f"{cfg['same_as']}.json").read_text()), cfg)
    if "herbs" in cfg:
        from grow_flowers import herbs
        words = herbs(cfg, rng, out, arrays)
    else: words = shrub(cfg, rng, out, arrays)
    h = max(out["height"], 0.3); out["leafmap"] = "leaves-garden"; out["steps"] = cfg.get("steps", {"lod": [round(1.2 + h * 0.9, 1), round(5 + h * 3, 1)], "thin": [round(4 + h * 3, 1), round(20 + h * 12, 1), 0.25]})
    for k in ("fill", "gloss", "under"):
        if k in cfg: out[k] = cfg[k]
    w = out.get("wood", {}).get("lods", [0, 0, 0]); w = w + [0] * (3 - len(w)); out["tris"] = [int(w[d] + sum(b["count"] * b["lods"][d] for b in out["batches"])) for d in range(3)]; out["tris"].append(int(w[2] + sum(b["count"] * b["lods"][2] for b in out["batches"]) * out["steps"]["thin"][2])); save(pid, cfg, out, arrays); d = ROOT / "build/plants/leaves-garden"; d.mkdir(parents=True, exist_ok=True)
    if not (d / "leaves.png").exists() or (d / "leaves.png").stat().st_mtime < (SHEET / "leaves.png").stat().st_mtime: shutil.copy(SHEET / "leaves.png", d / "leaves.png")
    W, H = json.loads((SHEET / "cells.json").read_text())["size"]; box = {k: [round(c["uv"][0] * W), round((1 - c["uv"][3]) * H), round((c["uv"][2] - c["uv"][0]) * W), round((c["uv"][3] - c["uv"][1]) * H)] for k, c in CELL.items()}; text = json.dumps({"unit": 1, **box})      # for pack_leaves
    if not (d / "cells.json").exists() or (d / "cells.json").read_text() != text: (d / "cells.json").write_text(text)
    size = (ROOT / f"build/plants/{pid}/plant.bin").stat().st_size; print(f"{pid}: {out['height']:.2f} m high, {out['radius'] * 2:.2f} m wide, {words}. Triangles {out['tris']}, {len(out['batches'])} batches, {size / 1e6:.2f} MB")


def merge(a, b):
    """b over a, for plants that differ only in their seed or a few numbers."""
    return {**a, **{k: merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v for k, v in b.items() if k != "same_as"}}


if __name__ == "__main__":
    ids = sys.argv[1:]
    if ids == ["all"]: ids = sorted(p.stem for p in (ROOT / "plants").glob("*.json") if json.loads(p.read_text()).get("garden"))
    for pid in ids: grow(pid)
