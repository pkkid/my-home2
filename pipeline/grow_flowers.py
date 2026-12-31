"""Flower patches for grow.py. Each stem with its leaves and bloom is one sprig that bends from its base."""
import json
import numpy as np
from grow import ROOT, Mesh, crown_light, frame, leaf, quat, srgb, tube, unit

PETAL = [0.35, 0.85, 1.0, 0.9, 0.0]


def curve(h, lean, rng, n=7):
    """A stem that leans a little and straightens toward the light."""
    a = rng.random() * 6.28; t = np.linspace(0, 1, n); off = lean * h * (1 - (1 - t) ** 2) * 0.9
    side = np.array([np.cos(a), np.sin(a), 0]); wob = np.sin(t * 5 + rng.random() * 6) * h * 0.008
    return np.stack([np.zeros(n), np.zeros(n), t * h * (1 - 0.2 * lean)], 1) + side * off[:, None] + np.array([-side[1], side[0], 0]) * wob[:, None]


def at(line, t):
    n = len(line) - 1; k = min(int(t * n), n - 1); f = t * n - k
    return line[k] * (1 - f) + line[k + 1] * f, unit(line[k + 1] - line[k])


def bend(t): return t ** 1.7


def salvia(m, k, rng, d):
    h = k["height"]; line = curve(h, 0.22, rng); green, purple, dark = srgb(k["green"]), srgb(k["color"]), srgb(k["calyx"])
    pts = line[::1 if d == 2 else 3]; t = np.linspace(0, 1, len(pts))
    tube(m, pts, 0.0021 * (1 - 0.6 * t), green * 0.8, 4 if d == 2 else 3, np.stack([bend(t), 0 * t, 0 * t, 0 * t + 1], 1))
    for j in range(6 if d else 4):
        u = 0.06 + j * 0.075; p, ax = at(line, u); R = frame(ax, j * np.pi / 2 + rng.normal(0, 0.2)); s = (1.2 - u * 1.3) * rng.uniform(0.85, 1.15)
        for sg in (1, -1):
            leaf(m, p, R[:, 0] * sg + ax * 0.75, ax, 0.062 * s, 0.024 * s, green * np.exp(rng.normal(0, 0.09, 3)), (bend(u), 0.6, rng.random(), 0), [0.15, 0.95, 1, 0.75, 0], 0.4, 0.55, detail=2 if d == 2 else 1)
    whorls = (13, 9, 6)[2 - d]
    for j in range(whorls):
        u = 0.55 + 0.45 * (j + 0.4) / whorls; p, ax = at(line, min(u, 0.995)); grow = 1 - 0.75 * ((u - 0.55) / 0.45) ** 2; n = (7, 5, 4)[2 - d]
        for q in range(n):
            R = frame(ax, q / n * 6.283 + j * 0.45 + rng.normal(0, 0.15)); out = R[:, 0] * 0.95 + ax * (0.45 + 0.5 * (1 - grow))
            c = purple * np.exp(rng.normal(0, 0.16)) * (0.75 + 0.35 * grow); sw = (bend(u), 0.12, rng.random(), 0.15); L = (0.0125 * grow + 0.003) * (1 if d == 2 else 1.35)
            leaf(m, p + R[:, 0] * 0.0015, out, ax, L * 0.55, 0.0042 * grow + 0.0015, dark, sw, [0.6, 1, 0.7, 0], 0.5, 0.1, detail=1)
            leaf(m, p + unit(out) * L * 0.35, out + ax * 0.25, ax, L, (0.0075 * grow + 0.001) * (1 if d == 2 else 1.3), c, sw, [0.4, 1, 0.9, 0.2], 0.55, 0.5, detail=1)


def daisy(m, k, rng, d):
    h = k["height"]; line = curve(h, 0.3, rng); green = srgb(k["green"]); pts = line[::1 if d == 2 else 3]; t = np.linspace(0, 1, len(pts))
    tube(m, pts, 0.0016 * (1 - 0.3 * t), green * 0.85, 4 if d == 2 else 3, np.stack([bend(t), 0 * t, 0 * t, 0 * t + 1], 1))
    for j in range(5 if d else 3):
        u = 0.05 + j * 0.13; p, ax = at(line, u); R = frame(ax, j * 2.4); s = 1.25 - u
        leaf(m, p, R[:, 0] + ax * 0.9, ax, 0.07 * s, 0.014 * s, green * np.exp(rng.normal(0, 0.09, 3)), (bend(u), 0.5, rng.random(), 0), [0.3, 0.6, 1, 0.8, 0], 0.35, 0.6, detail=1)
    p, ax = at(line, 1.0); a = rng.random() * 6.28; ax = unit(ax + np.array([np.cos(a), np.sin(a), 0.4]) * 0.45); n = (19, 13, 9)[2 - d]; W = srgb(k["color"])
    for q in range(n):
        R = frame(ax, (q + rng.normal(0, 0.12)) / n * 6.283); L = 0.0205 * rng.uniform(0.92, 1.08)
        leaf(m, p + R[:, 0] * 0.0055 + ax * 0.001, R[:, 0] + ax * rng.normal(0.16, 0.08), ax, L, 0.0062 * 19 / n, W * rng.uniform(0.93, 1.0), (1, 0.06, rng.random(), 0.35), PETAL, 0.12, 0.25, detail=1 if d < 2 else 2)
    R = frame(ax, 0); s = 12 if d == 2 else 7; ring = np.arange(s) / s * 6.283; P, N, UV, T = [], [], [], []
    for r, z in ((0.0078, 0.0), (0.006, 0.0034), (0.003, 0.0046)):
        dirs = np.cos(ring)[:, None] * R[:, 0] + np.sin(ring)[:, None] * R[:, 1]; P.append(p + dirs * r + ax * z); N.append(unit(dirs * r * 90 + ax * 0.7)); UV.append(np.tile([0.5, 0.5], (s, 1)))
    P.append((p + ax * 0.0048)[None]); N.append(ax[None]); UV.append([[0.5, 0.5]])
    for b in range(2): T += [t for j in range(s) for t in ((b * s + j, b * s + (j + 1) % s, (b + 1) * s + (j + 1) % s), (b * s + j, (b + 1) * s + (j + 1) % s, (b + 1) * s + j))]
    T += [(2 * s + j, 2 * s + (j + 1) % s, 3 * s) for j in range(s)]
    m.add(np.concatenate(P), np.concatenate(N), np.concatenate(UV), srgb(k["center"]), (1, 0, 0, 1), T)


def clump(m, k, rng, d):
    """Low leaves that hide the soil and the feet of the stems."""
    h = k["height"]; n = (15, 11, 8)[2 - d]; green = srgb(k["green"])
    for j in range(n):
        a = j * 2.39996 + rng.normal(0, 0.2); tilt = np.radians(rng.uniform(22, 66)); L = h * rng.uniform(0.7, 1.2)
        out = np.array([np.cos(a) * np.sin(tilt), np.sin(a) * np.sin(tilt), np.cos(tilt)]); base = np.array([np.cos(a), np.sin(a), 0]) * rng.uniform(0, 0.02); o = sum(map(len, m.p))
        leaf(m, base, out, np.array([0, 0, 1.0]), L, k["width"] * rng.uniform(0.8, 1.2) * (15 / n) ** 0.5, green * np.exp(rng.normal(0, 0.13)) * np.exp(rng.normal(0, 0.05, 3)), (0, 0.3, rng.random(), 0), [0.2, 0.7, 1.0, 0.8, 0], 0.3, 0.75, detail=3 if d == 2 else 1)
        for part in range(len(m.p)):                                  # these leaves bend along their own length
            if sum(map(len, m.p[:part])) >= o: m.s[part][:, 0] = m.uv[part][:, 1] ** 1.6 * 0.6


KINDS = {"salvia": salvia, "daisy": daisy, "clump": clump}


def patch(cfg, rng, out, arrays):
    rx, ry = cfg["size"]; every, feet = [], []
    for j, k in enumerate(cfg["kinds"]):
        spots = []; tries = 0
        while len(spots) < k["count"] and tries < 60000:
            tries += 1; p = rng.uniform(-1, 1, 2)
            if np.hypot(*p) > 1 - 0.12 * np.sin(np.arctan2(p[1], p[0]) * 3): continue
            p = p * [rx / 2, ry / 2]
            # Real beds are planted in drifts, not mixed evenly.
            drift = 0.5 + 0.5 * np.sin(p[0] * k.get("drift", 3.0) + k.get("shift", 0)) * np.cos(p[1] * 2.6 + k.get("shift", 0))
            if rng.random() > drift ** k.get("clumping", 1.0) or any(np.hypot(*(p - s)) < k["gap"] for s in spots): continue
            spots.append(p)
        every.append(np.array(spots)); feet += [np.array([[*s, z] for s in spots for z in np.arange(0.03, k["height"], 0.07)])]
    cells = np.concatenate(feet); tris = 0
    for j, k in enumerate(cfg["kinds"]):
        spots = every[j]; vs = k.get("variants", 3); pick = rng.integers(0, vs, len(spots))
        for v in range(vs):
            sel = np.flatnonzero(pick == v)
            if not len(sel): continue
            name = f"b{len(out['batches'])}"; b = {"name": name, "count": len(sel), "lods": []}
            for d in (2, 1, 0):
                m = Mesh(); KINDS[k["type"]](m, k, np.random.default_rng(7 + v * 31), d); s = m.arrays(); b["lods"].append(len(s["index"]) // 3)
                arrays.update({f"{name}.lod{2 - d}.{q}": a for q, a in s.items()})
            pos = np.column_stack([spots[sel], np.zeros(len(sel))]); light, bent = crown_light(cells, pos + [0, 0, k["height"] * 0.55], 0.16)
            arrays.update({f"{name}.offset": pos.astype(np.float32), f"{name}.open": bent.astype(np.float32),
                           f"{name}.turn": np.array([quat(frame(unit(np.array([rng.normal(0, 0.07), rng.normal(0, 0.07), 1])), rng.random() * 6.28)) for _ in sel], np.float32),
                           f"{name}.flex": np.column_stack([np.zeros(len(sel)), rng.random(len(sel)), np.zeros(len(sel)), rng.random(len(sel))]).astype(np.float32),
                           f"{name}.look": np.column_stack([rng.normal(1, 0.12, len(sel)).clip(0.7, 1.3), light, rng.random(len(sel)), np.full(len(sel), k["height"])]).astype(np.float32)})
            tris += b["lods"][0] * len(sel); out["batches"].append(b)
    out["height"] = max(k["height"] for k in cfg["kinds"]); out["radius"] = max(rx, ry) / 2
    print(f"{cfg.get('name', 'patch')}: {sum(map(len, every))} stems and clumps, {tris} triangles")


# ---------------------------------------------------------------- low plants with painted leaves, for grow_shrubs.py
#
# One function per species draws one plant (or one part of a big clump), standing at the origin. "herbs" sets many of them out:
#   "clump"    one plant of several parts that lean outward: {"radius": 0.12, "lean": 20}
#   "bed"      plants spread over a bed outline by scatter()
from grow_shrubs import GOLD, UP, batch, disc, hue, rod, surf


def arc(p, a, tilt, L, over, n=6):
    """A stalk that leaves the ground at an angle from upright (degrees) and bends over by `over` degrees along its way."""
    out = np.array([np.cos(a), np.sin(a), 0]); g = np.radians(tilt + over * np.linspace(0, 1, n)); step = L / (n - 1); return np.vstack([p, p + np.cumsum(out * np.sin(g[1:, None]) * step + UP * np.cos(g[1:, None]) * step, 0)])


def rosette(m, k, rng, d):
    """Leaves on their own stalks from one crown: hostas, geraniums, barren strawberry, lamb's ears. Flowers on taller stalks."""
    n = round(k["count"] * (1, 0.85, 0.6)[2 - d]); H = k["height"]; big = (k["count"] / n) ** 0.4
    for j in range(n):
        f = (j + 0.5) / n; a = j * GOLD + rng.normal(0, 0.25); young = 1 - f; tilt = k["tilt"][0] + (k["tilt"][1] - k["tilt"][0]) * f ** 0.8 + rng.normal(0, 5); size = k["leaf"] * (0.62 + 0.38 * np.sin(np.pi * (0.25 + 0.6 * f))) * rng.uniform(0.88, 1.12) * big; stalk = H * (1.0 - 0.45 * f) * rng.uniform(0.85, 1.12) * k.get("stalk", 1.0)
        line = arc(np.array([np.cos(a), np.sin(a), 0]) * k.get("crown", 0.012) * f, a, tilt * 0.55, stalk, tilt * 0.55, 4); c = hue(rng, k, 0.08); t = np.linspace(0, 1, 4) ** 1.6 * 0.7
        if d and stalk > 0.01: rod(m, line if d == 2 else line[::3], k.get("stalk_radius", 0.0022), k.get("stalk_radius", 0.0022) * 0.7, k.get("stem", "#87a35a"), t if d == 2 else t[::3])
        z = unit(line[-1] - line[-2]); out = np.array([np.cos(a), np.sin(a), 0]); aim = unit(z * (1 - k.get("flat", 0.6)) + out * k.get("flat", 0.6) * (0.35 + 0.65 * min(1, tilt / 60)) + UP * 0.12 * young); face = unit(UP + out * -0.15 + rng.normal(0, k.get("loose", 0.16), 3))
        surf(m, line[-1], aim, face, k["cells"][rng.integers(len(k["cells"]))], size, (0.7, 0.5, rng.random(), 0), c, *((k.get("rows", 4), 3) if d == 2 else (2, 3) if d == 1 else (1, 2)), k.get("fold", 0.25), k.get("droop", 0.7) * rng.uniform(0.6, 1.4) * (0.5 + 0.7 * f), stand=0.3)
    b = k.get("flower")
    if b:
        for j in range(max(1, round(b["count"] * (1, 0.8, 0.6)[2 - d]))):
            a = rng.random() * 6.28; line = arc(np.zeros(3), a, rng.uniform(4, b.get("tilt", 24)), b["height"] * rng.uniform(0.8, 1.1), rng.uniform(0, 14), 4); rod(m, line if d == 2 else line[::3], 0.0012, 0.0008, b.get("stem", "#8a9a58"), (np.linspace(0, 1, 4) ** 1.6 * 1.0) if d == 2 else np.array([0, 1.0])); q = line[-1]; ax = unit(np.array([np.cos(a), np.sin(a), 0]) * rng.uniform(0.1, 0.9) + UP + rng.normal(0, 0.15, 3)); disc(m, q, ax, b["cell"], b["radius"] * rng.uniform(0.9, 1.1), (1, 0.3, rng.random(), 0.25), b.get("cup", 0.25), 8 if d == 2 else 4, rng.random() * 6.28, hue(rng, b, 0.04))


def whorled(m, k, rng, d):
    """Pachysandra: a patch of short stems, each with a wheel of leaves at its end and a looser one below."""
    n = k.get("stems", 1)
    for i in range(n):
        a0 = i * GOLD + rng.normal(0, 0.3); r = k.get("patch", 0) * np.sqrt((i + 0.5) / n); H = k["height"] * rng.uniform(0.62, 1.1); foot = np.array([np.cos(a0) * r, np.sin(a0) * r, 0]) + rng.normal(0, 0.012, 3) * [1, 1, 0]; line = arc(foot, rng.random() * 6.28, rng.uniform(2, 18), H, -6, 4); s0 = rng.uniform(0.85, 1.12)
        if d: rod(m, line[::3], 0.0019, 0.0015, k.get("stem", "#7a8f4e"), np.array([0, 0.6]))
        for u, c, s in ((1.0, 6, 1.0), (0.66, 4, 0.92)) if d == 2 else ((1.0, 5, 1.15),):
            p, ax = at(line, u)
            for j in range(c): a = j / c * 6.283 + u * 4 + rng.normal(0, 0.17); g = np.radians(rng.uniform(50, 80) * (0.88 if u == 1 else 1)); z = np.array([np.cos(a) * np.sin(g), np.sin(a) * np.sin(g), np.cos(g)]); surf(m, p + UP * rng.normal(0, 0.004), z, UP, k["cells"][0], k["leaf"] * s * s0 * rng.uniform(0.75, 1.1), (0.6 * u, 0.5, rng.random(), 0), hue(rng, k, 0.09), k.get("rows", 1) if d == 2 and u == 1 else 1, 2, 0.2, rng.uniform(0.3, 0.9))


def catmint(m, k, rng, d):
    """Catmint: thin stems with pairs of gray leaves, each ending in a flower spike. One leaning part of a clump, or with "round" a whole mound."""
    n = round(k["count"] * (1, 0.8, 0.5)[2 - d]); H = k["height"]
    for i in range(n):
        f = (i + 0.5) / n; a = i * GOLD if k.get("round") else rng.normal(0, 0.75); foot = np.array([np.cos(a), np.sin(a), 0]) * k.get("round", 0) * np.sqrt(f) + rng.normal(0, 0.012, 3) * [1, 1, 0]; line = arc(foot, a, 3 + 50 * f + rng.normal(0, 4) if k.get("round") else rng.uniform(4, 40), H * rng.uniform(0.75, 1.05), -14, 6); t = np.linspace(0, 1, 6); L = H * 0.9
        if d: rod(m, line[[0, 2, 5]] if d == 2 else line[::5], 0.0013, 0.0008, k.get("stem", "#8d9b78"), t[[0, 2, 5]] ** 1.7 if d == 2 else np.array([0, 1.0]))
        for j in range((7, 5, 3)[2 - d]):
            u = 0.08 + 0.60 * (j + rng.random() * 0.5) / (7, 5, 3)[2 - d]; p, ax = at(line, u); R = frame(ax, j * np.pi / 2 + rng.random())
            for sg in (1, -1): surf(m, p, R[:, 0] * sg + ax * 0.55, UP + ax * 0.3, k["cells"][0], k["leaf"] * (1.15 - 0.5 * u) * rng.uniform(0.8, 1.15) * (1, 1.15, 1.6)[2 - d], (u ** 1.7, 0.5, rng.random(), 0), hue(rng, k, 0.08), 1, 2, 0.25, 0.5)
        if rng.random() < k.get("flowering", 0.9):
            p, ax = at(line, 0.66); s = k["spike"] * rng.uniform(0.8, 1.15); F = frame(unit(line[-1] - line[-3]), rng.random() * 3)
            for j in range(2 if d else 1): surf(m, p, unit(line[-1] - p), F[:, 0] if j else F[:, 1], k["spikes"][rng.integers(len(k["spikes"]))], s, (0.5, 0.15, rng.random(), 0.3), hue(rng, {}, 0.05), 2 if d == 2 else 1, 2, 0.0, 0.0, stand=0.5)


def blades(m, k, rng, d):
    """Long narrow leaves from the ground: grasses, daffodils, yucca. In a clump each part leans its own way."""
    n = round(k["count"] * (1, 0.6, 0.42)[2 - d]); wide = (k["count"] / n) ** 0.7
    for j in range(n):
        f = (j + 0.5) / n; a = rng.normal(0, k.get("spread", 0.7)) if k.get("part") else j * GOLD + rng.normal(0, 0.2); tilt = np.radians(k["tilt"][0] + (k["tilt"][1] - k["tilt"][0]) * f + rng.normal(0, 4)); L = k["length"] * rng.uniform(0.62, 1.08) * (1 - k.get("shorter", 0.0) * f); out = np.array([np.cos(a), np.sin(a), 0]); z = out * np.sin(tilt) + UP * np.cos(tilt); p = out * k.get("crown", 0.02) * f + rng.normal(0, 0.006, 3) * [1, 1, 0]
        surf(m, p, z, unit(UP * np.sin(tilt) * 1.0 - out * np.cos(tilt) + rng.normal(0, 0.25, 3)), k["cells"][0], L, (0, 0.25, rng.random(), k.get("thick", 0.1)), hue(rng, k, 0.10), ((k.get("rows", 5)), 3, 2)[2 - d], 3 if d == 2 and k.get("rib", True) else 2, k.get("fold", 0.35), k.get("droop", 1.0) * rng.uniform(0.4, 1.5) * (0.5 + 0.8 * f), stand=1.0, wide=wide * k.get("thin", 1.0))


def columbine(m, k, rng, d):
    """Loose leaves of many round leaflets, and nodding flowers with spurs above them."""
    rosette(m, {**k, "flower": None}, rng, d); H = k["tall"]
    for i in range(k["stalks"]):
        a = i * GOLD + rng.random(); line = arc(np.zeros(3), a, rng.uniform(4, 16), H * rng.uniform(0.8, 1.05), 6, 6); t = np.linspace(0, 1, 6) ** 1.6; rod(m, line if d == 2 else line[::5], 0.0014, 0.0009, k.get("stem", "#8a7a68"), t if d == 2 else np.array([0, 1.0]))
        for j in range(3 if d else 2):
            u = 0.70 + 0.15 * j; p, ax = at(line, u); b = a + j * 2.2; h = arc(p, b, 38, 0.075 - 0.012 * j, 105, 5); rod(m, h if d == 2 else h[::4], 0.0008, 0.0006, k.get("stem", "#8a7a68"), 1.0); q = h[-1]; z = unit(h[-1] - h[-2] + [0, 0, -0.25]); R = k["flower_radius"] * rng.uniform(0.9, 1.1); disc(m, q, z, "columbine-front", R, (1, 0.25, rng.random(), 0.25), 0.25, 8 if d == 2 else 4, rng.random() * 6, hue(rng, {}, 0.05))
            if d: disc(m, q + z * R * 0.30, z, "columbine-cup", R * 0.60, (1, 0.25, rng.random(), 0.25), 0.75, 8 if d == 2 else 4, rng.random() * 6, hue(rng, {}, 0.03))
            if d == 2:
                F = frame(z, 0)
                for s in range(5): e = F[:, 0] * np.cos(s * 1.257) + F[:, 1] * np.sin(s * 1.257); rod(m, [q + e * R * 0.28, q + e * R * 0.34 - z * R * 0.45, q + e * R * 0.16 - z * R * 0.85], 0.0024, 0.0008, "#6d63b4", 1.0)
        if d:
            p, ax = at(line, 0.55); surf(m, p, unit(np.array([np.cos(a + 2), np.sin(a + 2), 0.5])), UP, k["cells"][0], k["leaf"] * 0.6, (0.4, 0.5, rng.random(), 0), hue(rng, k, 0.06), 2, 3, 0.2, 0.5)


HERBS = {"rosette": rosette, "whorled": whorled, "catmint": catmint, "blades": blades, "columbine": columbine}


def scatter(outline, mix, seed=1, keep_out=(), inset=0.07, hard=None, reach={}):
    """Sets plants out in a bed the way gardeners do: each kind in uneven groups (drifts), no rows, nothing on top of anything else.

    outline   corners of the bed, [x, y] in house meters
    mix       kinds in order of importance: {"kind": name, "groups": 3, "each": [3, 6], "gap": 0.35, "from_edge": [0.1, 0.6]}
              gap = distance between plants of the kind. from_edge = how far from the edge of the bed the group may stand.
              Instead of groups, "cover": 0.8 spreads the kind over that share of what is left, in soft patches.
    keep_out  [x, y, radius] of shrubs, lights, and anything else in the bed
    hard      shape of everything paved. A plant keeps its leaves off it: reach says how far those of each kind go
    Returns a list of {"kind", "position": [x, y], "rotation": degrees, "scale", "seed"}. The same seed gives the same bed."""
    from shapely import prepare
    from shapely.geometry import Point, Polygon
    rng = np.random.default_rng(seed); bed = Polygon(outline).buffer(0); room = bed.buffer(-inset); prepare(room); x0, y0, x1, y1 = bed.bounds; out = []; taken = [(x, y, r) for x, y, r in keep_out]

    rooms = {k["kind"]: room.difference(hard.buffer(reach.get(k["kind"], 0))) if hard else room for k in mix}; [prepare(r) for r in rooms.values()]

    def free(p, gap, kind, tight=1.0):
        if not rooms[kind].contains(Point(p)): return False
        return all((p[0] - x) ** 2 + (p[1] - y) ** 2 > (r + gap * 0.5 * tight) ** 2 for x, y, r in taken)

    def put(k, p):
        out.append({"kind": k["kind"], "position": [round(float(p[0]), 3), round(float(p[1]), 3)], "rotation": round(float(rng.random() * 360), 1), "scale": round(float(np.clip(rng.normal(1, k.get("vary", 0.11)), 0.72, 1.28)), 3), "seed": int(rng.integers(1 << 30))}); taken.append((p[0], p[1], k["gap"] * 0.5))

    for k in mix:
        if "cover" in k:
            a = rng.random(6) * 6.28; f = lambda p: sum(np.sin(p[0] * c * np.cos(b) + p[1] * c * np.sin(b) + e) for c, b, e in zip((2.1, 3.4, 4.9), a[:3], a[3:])) / 3; test = [f(rng.uniform((x0, y0), (x1, y1))) for _ in range(400)]; level = np.quantile(test, 1 - k["cover"]); misses = 0; soft = 0.18
            while misses < 900:                                       # darts until nothing fits any more
                p = rng.uniform((x0, y0), (x1, y1)); v = f(p)
                if v > level - soft * rng.random() and free(p, k["gap"], k["kind"], k.get("tight", 0.9)): put(k, p); misses = 0
                else: misses += 1
            continue
        lo, hi = k.get("from_edge", [0, 9]); centers = []
        for g in range(k["groups"]):
            best, far = None, -1                                      # the spot farthest from earlier groups of the same kind, out of a few
            for _ in range(500):
                p = rng.uniform((x0, y0), (x1, y1)); e = bed.exterior.distance(Point(p))
                if not (lo <= e <= hi and free(p, k["gap"], k["kind"])): continue
                q = min([np.hypot(*(p - c)) for c in centers] + [2.5 + rng.random()]) * rng.uniform(0.7, 1)
                if q > far: best, far = p, q
            if best is None: continue
            centers.append(best); put(k, best); group = [best]; want = int(rng.integers(k["each"][0], k["each"][1] + 1)); long = rng.random() * 3.14
            for _ in range(want * 60):
                if len(group) >= want: break
                b = group[rng.integers(len(group))]; a = rng.random() * 6.28; s = k["gap"] * rng.uniform(1.0, 1.45); p = b + np.array([np.cos(a), np.sin(a)]) * s * (1 + 0.35 * abs(np.cos(a - long)))
                if free(p, k["gap"], k["kind"], 0.95): put(k, p); group.append(p)
    return out


def soil():
    """Height of the mulch at a spot, from the yard as it is built (build/blockout/yard.npz)."""
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    p = np.unique(np.load(ROOT / "build/blockout/yard.npz")["mulch"].reshape(-1, 3).round(3), axis=0); a, b = LinearNDInterpolator(p[:, :2], p[:, 2]), NearestNDInterpolator(p[:, :2], p[:, 2])
    return lambda x, y: float(v) if np.isfinite(v := a(x, y)) else float(b(x, y))


def paving():
    """The porch slab, walks, stones, decks, and everything else that nothing grows on (paved() in house.py), as the blockout wrote it."""
    from shapely import unary_union
    from shapely.geometry import Polygon
    return unary_union([Polygon(r[0], r[1:]) for r in json.loads((ROOT / "build/blockout/yard.json").read_text())["hard"]])


def herbs(cfg, rng, out, arrays):
    kinds = {k["id"]: k for k in cfg["herbs"]}; spots = []
    if "clump" in cfg:
        c = cfg["clump"]
        for k in cfg["herbs"]:
            n = k.get("parts", 1)
            for j in range(n): f = np.sqrt((j + 0.5) / n) if n > 1 else 0; a = j * GOLD + rng.normal(0, 0.2); spots.append((k["id"], np.array([np.cos(a), np.sin(a), 0]) * c.get("radius", 0) * f, np.radians(c.get("lean", 0)) * f, a, rng.normal(1, 0.08)))
    if "bed" in cfg:
        b = cfg["bed"]; ox, oy = b["origin"]; ground = soil()
        for s in scatter(b["outline"], b["mix"], cfg.get("seed", 1), b.get("keep_out", []), hard=paving(), reach={i: k.get("wide", k["height"]) / 2 for i, k in kinds.items()}): x, y = s["position"][0] - ox, s["position"][1] - oy; spots.append((s["kind"], np.array([x, y, ground(*s["position"]) - 0.004]), rng.random() * 0.10, np.radians(s["rotation"]), s["scale"]))
    if not spots: raise SystemExit("no place for any plant")
    cells = np.concatenate([np.array([s[1] + [0, 0, z] for s in spots if s[0] == i for z in np.arange(0.03, max(k["height"], 0.04), 0.07)]).reshape(-1, 3) for i, k in kinds.items()]); high = 0
    eyes = np.array([s[1] + [0, 0, kinds[s[0]]["height"] * 0.7] for s in spots]); inside = ((cells > eyes.min(0) - 0.28) & (cells < eyes.max(0) + 0.28)).all(1); sky, toward = crown_light(cells[inside], eyes, cfg.get("dense", 0.12)); of = np.array([s[0] for s in spots])
    for i, k in kinds.items():
        mine = [s for s in spots if s[0] == i]
        if not mine: continue
        v = min(k.get("variants", 3), len(mine)); pos = np.array([s[1] for s in mine]); light, bent = sky[of == i], toward[of == i]; turn = []
        for _, _, lean, a, _ in mine: R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]]); T = np.array([[np.cos(lean), 0, np.sin(lean)], [0, 1, 0], [-np.sin(lean), 0, np.cos(lean)]]); turn.append(quat(R @ T))
        turn = np.array(turn); size = np.array([s[4] for s in mine]); pick = np.arange(len(mine)) % v; high = max(high, float((pos[:, 2] + k["height"] * size).max()))
        for j in range(v):
            s = pick == j; n = int(s.sum()); batch(out, arrays, HERBS[k["type"]], k, 300 + 13 * j + cfg.get("seed", 1), n, pos[s], turn[s], size[s], light[s], bent[s], np.column_stack([np.zeros(n), rng.random(n), np.zeros(n), rng.random(n)]), np.full(n, k["height"]), rng)
    p = np.array([s[1] for s in spots]); out["height"] = high if "bed" not in cfg else max(k["height"] for k in kinds.values()); out["radius"] = float(np.hypot(p[:, 0], p[:, 1]).max() + max(k.get("wide", k["height"]) for k in kinds.values())); return ", ".join(f"{sum(s[0] == i for s in spots)} {i}" for i in kinds)


