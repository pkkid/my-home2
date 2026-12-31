"""Trees, shrubs, and ferns with painted leaves, for grow.py. A plant with "form" in its file comes here.

form "crown"    trees and shrubs with leaves: trunks and big limbs are laid out first, then branches grow toward free space
form "conifer"  a straight trunk with branches in tiers. habit: hemlock (flat drooping sprays), spruce (hanging branchlets), pine (tufts)
form "fern"     fronds in a vase
form "grove"    several grown plants joined into one, for the woods. See woods.py

Extra data in build/plants/<id>/plant.json, all optional for a plant:
  leafmap   folder with leaves.png and leaves-shape.png (pipeline/leaves.py). The uv of a sprig is a place in it, its color only
            tints it. uv x below 0 means no picture
  steps     lod: distances from the crown's edge, in meters, where the simpler versions begin. Twigs change one by one over the last
            third before each. thin: from where to where fewer twigs are shown, down to which share
  under     what the back of a leaf multiplies its color with
  wood.lods triangles of the nearest wood and of the simpler ones in wood.lod1.* and wood.lod2.*
  arrays with a scale hold small whole numbers that get multiplied by it
"""
import json, pathlib
import numpy as np
from scipy.spatial import cKDTree
from grow import Mesh, crown_light, frame, quat, unit
from leaves import LEAF, SPRAY, TWIG, TWIGS, arrangement, lin, uv

ROOT = pathlib.Path(__file__).resolve().parent.parent; MAP = "leaves-trees"
cells = lambda: json.loads((ROOT / "build/plants" / MAP / "cells.json").read_text())


# ---------------------------------------------------------------- numbers kept small

def small(a, scale, kind=np.int16):
    top = np.iinfo(kind).max; a = np.asarray(a, float)
    if np.abs(a).max(initial=0) / scale > top: raise SystemExit(f"{np.abs(a).max()} does not fit with a step of {scale}")
    return np.round(a / scale).astype(kind), scale


def shape_arrays(name, m):
    a = m if isinstance(m, dict) else m.arrays()
    return {f"{name}.position": small(a["position"], 1 / 16000), f"{name}.normal": small(a["normal"], 1 / 127, np.int8), f"{name}.uv": small(a["uv"], 1 / 16000), f"{name}.color": small(a["color"], 1 / 8000), f"{name}.sway": small(a["sway"], 1 / 8000), f"{name}.index": a["index"]}


# ---------------------------------------------------------------- sprigs

def flat(m, cell, rows, cols, place, sway, color=(1, 1, 1), crop=(0, 1, 1)):
    """A bent sheet with one picture. place(x, y) gives position and normal for a spot in meters on the picture. crop: lowest and highest part of its height, and share of its width."""
    mw, mh = cell[4], cell[5]; P, N, UV, S = [], [], [], []
    for y in np.linspace(crop[0], crop[1], rows) * mh:
        for x in np.linspace(-.5, .5, cols) * mw * crop[2]: p, n = place(x, y); P.append(p); N.append(n); UV.append(uv(cell, x, y)); S.append(sway(y / mh))
    T = [t for r in range(rows - 1) for c in range(cols - 1) for a in [r * cols + c] for t in ((a, a + 1, a + cols + 1), (a, a + cols + 1, a + cols))]
    m.add(np.array(P), unit(np.array(N)), UV, color, S, [t[::-1] for t in T])                                  # the front looks along +y


def leaf_twig(C, kind, k, stem=2):
    """A twig with single leaves."""
    m = Mesh(); line, leaves = arrangement(kind, k); L = TWIG[kind]["L"]; rng = np.random.default_rng(k + 5); wide = min(1.0, max(x for x, _ in LEAF[kind]["half"]) * 2.06 / 1.10)
    r = .0022 if L > .22 else .0018; pts = line[[0, 3, 6]]
    m.add(np.concatenate([pts + [w, 0, 0] for w in (-r, r)]), (0, 1, 0), -np.ones((6, 2)), lin(TWIG[kind]["stem"]), (0, 0, 0, 1), [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)])
    for f in leaves:
        y = f["along"]; z = unit(f["face"] - y * (y @ f["face"])); right = np.cross(z, y); s = f["length"]; ph = rng.random()
        # Sides lifted a little along the midrib, tip hanging a little.
        flat(m, C[f"{kind}-leaf-{f['look']}"], 2, 3 if stem > 2 else 2, lambda u, v, y=y, z=z, s=s, x=right, b=f["base"]: (b + (y * (v - .05) + x * u + z * (.22 * abs(u) - .16 * (v - .05) ** 2)) * s, z - x * np.sign(u) * (.30 if stem > 2 else .12) * (abs(u) > .01) + y * .1), lambda v, ph=ph: (0, .15 + .85 * v, ph, 0), f["tint"], (0, 1, wide))
    return m


def card_twig(C, kind, k, cols=3):
    """The same twig as one bent picture."""
    m = Mesh(); L = TWIG[kind]["L"]; c = C[f"{kind}-twig-{k}"]
    flat(m, c, 2, cols, lambda x, y: (np.array([x, -.10 * L * min(y / L, 1.3) ** 2 - .16 * abs(x) + .02, y]), np.array([np.sign(x) * .30 * (abs(x) > .01), 1, .06])), lambda v: (0, .45 * v, .37 * k, .12)); return m


def spray(C, kind, k, rows, cols, fold, droop):
    """A spray of needles. fold: how far its sides hang, droop: how far its tip hangs, as shares of its size."""
    m = Mesh(); c = C[f"{kind}-{k}"]; h = c[5]; w = c[4]
    flat(m, c, rows, cols, lambda x, y: (np.array([x * (1 - .15 * fold), -droop * h * (y / h) ** 2 - fold * abs(x), y * (1 - .3 * droop)]), np.array([np.sign(x) * fold * (abs(x) > .01), 1, 2 * droop * y / h])), lambda v: (0, .22 * v, .31 * k, .45)); return m


def bloom(C, k=0):
    m = Mesh(); c = C["bloom-0"]; flat(m, c, 2, 3, lambda x, y: (np.array([x, .25 * abs(x), y - .046]), np.array([-np.sign(x) * .3 * (abs(x) > .001), 1, 0])), lambda v: (0, .3, .5, .3)); return m


def frond(C, k, rows, cols):
    """One fern leaf that rises and arches over."""
    m = Mesh(); c = C[f"fern-{k}"]; h = c[5]; t = np.linspace(0, 1, 40); g = np.radians(6 + 74 * t ** 1.9); arc = np.r_[[[0, 0]], np.cumsum(np.stack([np.cos(g), -np.sin(g)], 1)[:-1] * h / 39, 0)]      # up, and away from the middle
    def at(x, y): u = np.clip(y / h, 0, 1); z, o = (np.interp(u, t, arc[:, a]) for a in (0, 1)); a = np.interp(u, t, g); n = np.array([0, np.cos(a), np.sin(a)]); return np.array([x, o, z]) + n * -.22 * abs(x), n + np.array([np.sign(x) * .3 * (abs(x) > .01), 0, 0])
    flat(m, c, rows, cols, at, lambda v: (v ** 1.6, .25 * v, .4 * k, .1), crop=(0, 1, .62)); return m


def sprigs(C, key):
    """The nearest, the middle, and the far version of one sprig."""
    kind, k = key.rsplit("-", 1); k = int(k); near = kind.endswith("!"); kind = kind.rstrip("!")            # hazel! has round stems, for trees seen from close up
    if kind.endswith("~"): kind = kind[:-1]; a = card_twig(C, kind, k, 2); return [a, a, a]      # deep in the woods single leaves are never seen
    if kind in TWIG: return [leaf_twig(C, kind, k, 3 if near else 2), card_twig(C, kind, k, 3 if near else 2), card_twig(C, kind, k, 2)]
    if kind == "hemlock": return [spray(C, kind, k, 3, 2, 0, .16), spray(C, kind, k, 2, 2, 0, .10), spray(C, kind, k, 2, 2, 0, .08)]
    if kind == "spruce": return [spray(C, kind, k, 2, 3, .85, 0), spray(C, kind, k, 2, 2, 0, 0), spray(C, kind, k, 2, 2, 0, 0)]
    if kind == "pine": return [spray(C, kind, k, 2, 3, .5, 0), spray(C, kind, k, 2, 3, .5, 0), spray(C, kind, k, 2, 2, 0, 0)]
    if kind == "bloom": return [bloom(C)] * 3
    if kind == "fern": return [frond(C, k, 7, 3), frond(C, k, 5, 2), frond(C, k, 3, 2)]
    raise SystemExit(f"no sprig called {key}")


# ---------------------------------------------------------------- wood from strands

class Strand:
    """One branch: points, radii, how it sways, and how far along the tree each point is."""
    def __init__(self, p, r, flex=None, along=None, trunk=False):
        self.p, self.r, self.trunk = np.asarray(p, float), np.asarray(r, float), trunk; n = len(self.p)
        self.flex = np.zeros((n, 4)) if flex is None else np.asarray(flex, float); self.along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))] if along is None else np.asarray(along, float)


def wood(strands, cfg, level, size):
    """level 0 is the nearest. Texture keeps its real size on every branch."""
    P, NN, UV, F, I = [], [], [], [], []; o = 0; least = (cfg.get("wood_min", .0045), cfg.get("wood_mid", .019), cfg.get("wood_far", .045))[level]; least = min(least, max(b.r.max() for b in strands) * .8); rng = np.random.default_rng(3); flare = cfg.get("flare", .6)
    for b in strands:
        if b.r.max() < least or len(b.p) < 2: continue
        keep = np.ones(len(b.p), bool)
        if not b.trunk or level:
            last = 0; tol = (.12, .35, .8)[level] if b.r.max() < .06 else (.02, .20, .6)[level]
            for i in range(1, len(b.p) - 1):
                far = b.along[i] - b.along[last]; keep[i] = far > tol and (level < 2 or far > .8)
                if keep[i]: last = i
        p, r, f, al = b.p[keep], b.r[keep], b.flex[keep], b.along[keep]
        sides = int(np.clip(round((3 + r.max() * 80, 3 + r.max() * 26, 3 + r.max() * 12)[level]), 3, (20, 9, 5)[level])); s = sides + 1; t = unit(np.gradient(p, axis=0)); R = frame(t[0], rng.random() * 6.28); circ = 2 * np.pi * np.mean(r); u1 = circ / size[0]; u1 = max(1, round(u1)) if circ > size[0] * .3 else u1; a = np.arange(s) / sides * 2 * np.pi; ph = rng.random(3) * 6.28; u0 = rng.random(); ring = []
        for k in range(len(p)):
            x = unit(R[:, 0] - t[k] * (R[:, 0] @ t[k])); R = np.stack([x, np.cross(t[k], x), t[k]], 1); d = np.cos(a)[:, None] * R[:, 0] + np.sin(a)[:, None] * R[:, 1]; w = np.full(s, r[k])
            if r[k] > .03 and level < 2: w = w * (1 + .035 * np.sin(a * 3 + al[k] * 2.3 + ph[0]) + .022 * np.sin(a * 5 - al[k] * 3.7 + ph[1]))
            if b.trunk and flare: g = np.exp(-np.maximum(p[k][2], 0) / (1.1 * max(b.r[0], .06))); w = w * (1 + flare * g * (1 + .45 * np.sin(a * 5 + ph[1]) + .25 * np.sin(a * 3 + ph[2])))
            ring.append(p[k] + d * w[:, None]); UV.append(np.stack([u0 + a / (2 * np.pi) * u1, np.full(s, al[k] / size[1])], 1)); F.append(np.repeat(f[k][None], s, 0))
        G = np.array(ring); across = np.roll(G[:, :-1], -1, 1) - np.roll(G[:, :-1], 1, 1); up = np.gradient(G[:, :-1], axis=0) if len(G) > 1 else 0; n = unit(np.cross(across, up)); n = np.concatenate([n, n[:, :1]], 1); P.append(G.reshape(-1, 3)); NN.append(n.reshape(-1, 3)); j = np.arange(sides)
        for k in range(len(p) - 1): q = o + k * s + j; I.append(np.stack([q, q + 1, q + s + 1, q, q + s + 1, q + s], 1).reshape(-1))
        o += len(p) * s
    c = np.concatenate; return dict(position=c(P), normal=c(NN), uv=c(UV), flex=c(F), index=c(I).astype(np.uint32))


def wood_arrays(strands, cfg, out, arrays):
    size = json.loads((ROOT / "materials" / cfg["bark"] / "material.json").read_text()).get("size_m", [1, 1]); lods = []
    for level in range(3):
        w = wood(strands, cfg, level, size); lods.append(len(w["index"]) // 3); n = "wood" if level == 0 else f"wood.lod{level}"; keep_wood(arrays, n, w)
    out["wood"] = {"material": cfg["bark"], "tris": lods[0], "lods": lods}


def keep_wood(arrays, n, w):
    w["uv"] = w["uv"] - np.floor(w["uv"].min(0)); arrays.update({f"{n}.position": small(w["position"], .0009), f"{n}.normal": small(unit(w["normal"]), 1 / 127, np.int8), f"{n}.uv": small(w["uv"], .0012), f"{n}.flex": small(w["flex"], .0008), f"{n}.index": w["index"]})


# ---------------------------------------------------------------- trees with leaves

def spline(pts, step, rng, wob):
    p = np.asarray(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(3, int(d[-1] / step)); m = np.linspace(0, d[-1], n + 1); from_ = lambda a: np.interp(m, d, a); q = np.stack([from_(p[:, k]) for k in range(3)], 1)
    for _ in range(max(2, int(.7 / step))): q[1:-1] = q[1:-1] * .5 + (q[:-2] + q[2:]) * .25
    w = np.cumsum(rng.normal(0, 1, (n + 1, 3)) * [1, 1, 0], 0); w -= np.linspace(0, 1, n + 1)[:, None] * w[-1]; return q + w * wob * step


def envelope(c):
    prof = np.array(c["profile"], float); at, lean = np.array(c.get("at", [0, 0]), float), np.array(c.get("lean", [0, 0]), float); ts = np.linspace(0, 1, len(prof))
    def out(p):                                                                        # 0 on the axis, 1 on the outside
        p = np.atleast_2d(p); t = (p[:, 2] - c["base"]) / (c["top"] - c["base"]); R = np.interp(t, ts, prof, left=0, right=0) * c["radius"]; mid = at + np.clip(t, 0, 1)[:, None] * lean; q = p[:, :2] - mid; a = np.arctan2(q[:, 1], q[:, 0]); lump = 1 + .16 * np.sin(a * 3 + t * 6 + c.get("seed", 0)) + .13 * np.sin(a * 5 - t * 11 + 2 * c.get("seed", 0)); return np.linalg.norm(q, axis=1) / np.maximum(R * lump, 1e-3)
    return out


def leaders(cfg, rng):
    """Most big trees have no single trunk to the top: a few meters up it divides into thick limbs that rise side by side."""
    v = cfg.get("leaders"); c = cfg["crown"]
    if not v: return
    at, lean = np.array(c.get("at", [0, 0]), float), np.array(c.get("lean", [0, 0]), float); turn = v.get("turn", 0)
    for n, t in enumerate(list(cfg["trunks"])):
        q = np.array(t["path"], float); top = q[-1][2]
        for i in range(v["n"]):
            z = v["z"][0] + (v["z"][1] - v["z"][0]) * (i + rng.random() * .6) / v["n"]; o = np.array([np.interp(z, q[:, 2], q[:, a]) for a in range(3)]); a = turn + n * 1.3 + i * 6.283 / v["n"] + rng.normal(0, .25); w = np.array([np.cos(a), np.sin(a), 0]); R = c["radius"] * v.get("spread", .5) * rng.uniform(.8, 1.15); h = top - z; share = rng.uniform(.80, 1.0); drift = np.r_[lean * .5, 0]
            cfg["trunks"].append({"path": [o, o + w * R * .22 + [0, 0, h * .14], o + w * R * .60 + drift * .4 + [0, 0, h * .42], o + w * R + drift + [0, 0, h * share]], "r": t["r"] * v.get("thick", .58) * rng.uniform(.85, 1.1), "from": n})


def crown_tree(cfg, rng):
    leaders(cfg, rng)
    c, step = cfg["crown"], cfg["crown"]["step"]; P, parent, root = [], [], []; out = envelope(c); trunk = []
    def add(pts, last, main):
        ids = []
        for q in pts: P.append(np.asarray(q, float)); parent.append(last); last = len(P) - 1; trunk.append(main); ids.append(last)
        return ids
    mid = lambda z: np.array(c.get("at", [0, 0]), float) + np.clip((z - c["base"]) / (c["top"] - c["base"]), 0, 1) * np.array(c.get("lean", [0, 0]), float); lines = []
    for n, t in enumerate(cfg["trunks"]):
        q = spline(t["path"], step, rng, cfg.get("wobble", .10)); f = t.get("from")
        if f is None: ids = add(q, -1, n); root.append(ids[0])
        else: k = min(lines[f], key=lambda i: np.linalg.norm(P[i] - q[0])); ids = [k] + add(q[1:], k, n)
        lines.append(ids)
    L = cfg.get("limbs", {}); turn = rng.random() * 6.28
    for n, ids in enumerate(lines):
        m = L.get("n", 0) if not isinstance(L.get("n"), list) else L["n"][n]; z0, z1 = L.get("z", [0, 0]); hi = min(z1, P[ids[-1]][2])
        for i in range(m):
            z = z0 + (hi - z0) * (i + rng.uniform(.1, .9)) / m; k = min(ids, key=lambda j: abs(P[j][2] - z)); turn += 2.39996 + rng.normal(0, .35); u = (z - z0) / max(hi - z0, .1); e = np.radians(L["up"][0] + (L["up"][1] - L["up"][0]) * u + rng.normal(0, 6))
            away = np.zeros(2)
            if len(lines) > 1: away = P[ids[-1]][:2] - np.mean([P[l[-1]] for l in lines], 0)[:2]; away = away / max(np.linalg.norm(away), .3)      # trunks that share a crown keep to their own side
            h = unit(np.r_[np.array([np.cos(turn), np.sin(turn)]) + away * .8, 0]); d = np.array([h[0] * np.cos(e), h[1] * np.cos(e), np.sin(e)]); q, last = P[k], k; far = L.get("reach", .72) * rng.uniform(.8, 1.1); kink = rng.normal(0, 1, 3)
            for s in range(80):
                kink = kink * .8 + rng.normal(0, .55, 3); d = unit(d + np.array([0, 0, L.get("curl", .03)]) + kink * L.get("wander", .035)); q = q + d * step
                if out(q)[0] > far and q[2] > c["base"] or q[2] > c["top"] - .3 or np.linalg.norm(q[:2] - mid(q[2])) > c["radius"] * far * 1.1: break
                last = add([q], last, -1)[0]
    wave = rng.normal(0, 1, (7, 3)); wave = unit(wave) * rng.uniform(.8, 1.5, (7, 1)) * 6.283 / c.get("clump", 2.2); phase = rng.random(7) * 6.283; clump = lambda q: np.sin(q @ wave.T + phase).sum(1); gap = np.quantile(clump(rng.uniform(-1, 1, (4000, 3)) * c["radius"] * 2), c.get("gaps", .38))      # leaves grow in masses with gaps between them
    A = []; lo, hi = c["base"], c["top"]; at, lean = np.array(c.get("at", [0, 0]), float), np.array(c.get("lean", [0, 0]), float)
    while len(A) < c["points"]:
        q = np.column_stack([rng.uniform(-1.25, 1.25, (4000, 2)) * c["radius"], rng.uniform(lo, hi, 4000)]); q[:, :2] += at + ((q[:, 2] - lo) / (hi - lo))[:, None] * lean; f = out(q); A += list(q[(f < 1) & (rng.random(4000) < np.clip(f, 0, 1) ** c.get("shell", 1.0) + .06) & (clump(q) > gap)])
    A = np.array(A[:c["points"]]); alive = cKDTree(np.array(P)).query(A)[0] > c["kill"]
    for _ in range(c.get("rounds", 160)):
        if not alive.any(): break
        B = np.array(P); dist, near = cKDTree(B).query(A[alive]); ok = dist < c["reach"]
        if not ok.any(): ok = dist <= np.partition(dist, min(20, len(dist) - 1))[min(20, len(dist) - 1)]
        w = unit(A[alive][ok] - B[near[ok]]); pull = np.zeros_like(B); np.add.at(pull, near[ok], w); ids = np.unique(near[ok]); par = np.array(parent)[ids]; back = np.where(par[:, None] >= 0, unit(B[ids] - B[np.maximum(par, 0)]), [0, 0, 1.0])
        d = unit(unit(pull[ids]) + back * c.get("momentum", .4) + [0, 0, c.get("rise", .1)] + rng.normal(0, .11, (len(ids), 3))); q = B[ids] + d * step; free = cKDTree(B).query(q)[0] > step * .5; free &= np.array(P)[ids][:, 2] > cfg.get("clear", 0)
        if not free.any(): break
        for i, v in zip(ids[free], q[free]): add([v], int(i), -1)
        alive[alive] = cKDTree(np.array(P)).query(A[alive])[0] > c["kill"]
    return np.array(P), np.array(parent), np.array(trunk), root, lines


def measure(P, parent, trunk, root, lines, cfg, rng):
    """Radius, sway, and branch of every point."""
    n = len(P); kids = [[] for _ in range(n)]; [kids[p].append(i) for i, p in enumerate(parent) if p >= 0]; tip, e = cfg.get("tip_radius", .0035), cfg.get("pipe", 2.1); r = np.zeros(n); order = np.argsort(-np.arange(n)); dist = np.zeros(n)
    count = np.zeros(n)
    for i in order: count[i] = sum(count[k] for k in kids[i]) or 1
    seen = np.zeros(n, bool); r = tip * count ** (1 / e)
    for ids, t in zip(lines, cfg["trunks"]):                                            # trunks have the thickness they were measured with, and taper into the branches
        q = P[ids]; al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = al / al[-1]; end = r[ids[-1]]; want = np.maximum(t["r"] * (1 - u) ** cfg.get("taper", .62) + end * u, r[ids] * u); r[ids] = np.where(np.arange(len(ids)) == 0, r[ids] if t.get("from") is not None else want, want)
    for i in range(n):                                                                 # no branch is thicker than what carries it
        if parent[i] >= 0 and trunk[i] < 0: r[i] = min(r[i], r[parent[i]] * (.62 if trunk[parent[i]] >= 0 else .97)); r[i] = max(r[i], tip * .8)
    branch, along, start = np.full(n, -1), np.zeros(n), []; limb, side = np.full(n, -1), np.full(n, -1); f1, f2 = np.zeros(n), np.zeros(n)
    for i in range(n):
        p = parent[i]
        if p < 0: branch[i] = len(start); start.append(i); continue
        L = np.linalg.norm(P[i] - P[p]); along[i] = along[p] + L; go = [k for k in kids[p]]; main = (trunk[i] >= 0 and trunk[p] == trunk[i]) or (trunk[i] < 0 and trunk[p] < 0 and go[int(np.argmax([r[k] for k in go]))] == i)
        if main: branch[i] = branch[p]
        else: branch[i] = len(start); start.append(i)
        limb[i], side[i] = limb[p], side[p]
        if trunk[i] < 0:
            if limb[i] < 0: limb[i] = branch[i]
            elif side[i] < 0 and not main: side[i] = branch[i]
        thin = .02 / (.02 + r[i]); f1[i] = f1[p] + (L * (.35 + thin) if limb[i] >= 0 else 0); f2[i] = f2[p] + (L * (.35 + thin) if side[i] >= 0 else 0)
    ph = rng.random(len(start) + 1); flex = np.stack([f1, ph[limb], f2, ph[side]], 1); strands = []
    ids_of = [[] for _ in start]; [ids_of[b].append(i) for i, b in enumerate(branch)]
    for ids in ids_of:
        p = parent[ids[0]]; chain = ([p] if p >= 0 else []) + ids
        if len(chain) < 2: continue
        q, rr = P[chain].copy(), r[chain].copy(); main = trunk[ids[0]] >= 0
        if p >= 0: rr[0] = min(rr[1] * (1.12 if main else 1.45), r[p])
        for _ in range(0 if main else 2): q[1:-1] = q[1:-1] * .5 + (q[:-2] + q[2:]) * .25
        fl = flex[chain].copy()
        if p >= 0: fl[0, 1], fl[0, 3] = fl[1, 1], fl[1, 3]
        strands.append(Strand(q, rr, fl, along[chain], trunk=main and p < 0))
    return r, flex, strands


def upright(z, up, spin=0.0):
    """Rotation with z along the twig and y, the face of its leaves, as near to `up` as it gets."""
    z = unit(np.asarray(z, float)); y = np.asarray(up, float) - z * (up @ z); y = np.array([0, 0, 1.0]) - z * z[2] if np.linalg.norm(y) < .05 else y; y = unit(y); x = np.cross(y, z)
    if spin: x, y = x * np.cos(spin) + y * np.sin(spin), y * np.cos(spin) - x * np.sin(spin)
    return np.stack([x, y, z], 1)


class Leaves:
    """Collects where every sprig goes."""
    def __init__(self): self.rows = {}

    def add(self, key, p, R, size, flex): self.rows.setdefault(key, []).append((*p, *quat(R), size, *flex))

    def finish(self, out, arrays, C, rng, area, cull=0.0, most=0, inner=0.0):
        """cull: share of the darkest twigs that die off, most: how many are left at most, inner: share of the rest, again the darkest, that are only pictures of twigs."""
        rows = {k: np.array(v) for k, v in self.rows.items()}; every = np.concatenate(list(rows.values())); light, _ = crown_light(every[:, :3], every[:, :3], area * .5 / .16 ** 2)
        if most: cull = max(cull, 1 - most / len(every))
        if cull: keep = light >= np.quantile(light, cull)                               # twigs deep in the shade die off
        else: keep = np.ones(len(every), bool)
        i = 0; dim = np.quantile(light[keep], inner) if inner else -1; coarse = {}
        for key, v in rows.items():
            sel = np.flatnonzero(keep[i:i + len(v)]); l = light[i:i + len(v)]; i += len(v); rng.shuffle(sel); kind, k = key.rsplit("-", 1); deep = sel[l[sel] < dim] if kind.rstrip("!") in TWIG and kind != "ivy" else sel[:0]
            if len(deep): coarse.setdefault(f"{kind.rstrip('!')}~-{int(k) % 2}", []).append((v[deep], l[deep])); sel = sel[l[sel] >= dim]
            lay(out, arrays, C, key, v[sel], l[sel], rng.random(len(sel)))
        for key, parts in coarse.items(): v, l = (np.concatenate([p[a] for p in parts]) for a in (0, 1)); o = rng.permutation(len(v)); lay(out, arrays, C, key, v[o], l[o], rng.random(len(o)))
        h = every[keep]; out["height"] = float(h[:, 2].max()); out["radius"] = float(np.linalg.norm(h[:, :2], axis=1).max()); return int(keep.sum())


def lay(out, arrays, C, key, v, light, tone, reach=0):
    b = {"name": f"b{len(out['batches'])}", "sprig": key, "count": len(v), "lods": []}
    for d, m in enumerate(sprigs(C, key)): a = shape_arrays(f"{b['name']}.lod{d}", m); arrays.update(a); b["lods"].append(len(a[f"{b['name']}.lod{d}.index"]) // 3)
    n = b["name"]; arrays.update({f"{n}.offset": small(v[:, :3], .0009), f"{n}.turn": small(v[:, 3:7], 1 / 32000), f"{n}.flex": small(v[:, 8:12], .0008), f"{n}.look": small(np.column_stack([v[:, 7], light, tone, np.full(len(v), reach)]), 1 / 8000)}); out["batches"].append(b)


def crown(cfg, rng, out, arrays):
    C = cells(); P, parent, trunk, root, lines = crown_tree(cfg, rng); r, flex, strands = measure(P, parent, trunk, root, lines, cfg, rng); wood_arrays(strands, cfg, out, arrays); t = cfg["leaves"]; kind = t["kind"]; mid = np.array([*np.array(cfg["crown"].get("at", [0, 0])) + np.array(cfg["crown"].get("lean", [0, 0])) * .5, 0]); leaves = Leaves()
    thin = np.flatnonzero((r < t.get("max_radius", .014)) & (parent >= 0) & (trunk < 0)); lens = np.linalg.norm(P[thin] - P[parent[thin]], axis=1); cull = t.get("cull", .22); inner = t.get("inner", 0); most = t["twigs"] / (1 - inner); each = most / (1 - cull) / lens.sum(); a = 0.0; base = kind.rstrip("~!")
    for i, L in zip(thin, lens):
        d = unit(P[i] - P[parent[i]]); f = flex[i]; end = not (parent == i).any()
        for q in range(rng.poisson(L * each) + (1 if end else 0)):
            a += 2.39996; F = frame(d, a); tilt = np.radians(rng.normal(46, 13)) * (.3 if end and q == 0 else 1); away = unit((P[i] - mid) * [1, 1, .0]); z = unit(F[:, 0] * np.sin(tilt) + d * np.cos(tilt) + np.array([0, 0, t.get("lift", .10)]) + away * t.get("out", .35)); s = 1.0 if end and q == 0 else rng.random(); up = np.array([0, 0, 1.0]) + away * .35 + rng.normal(0, t.get("mess", .30), 3)
            leaves.add(f"{kind}-{rng.integers(TWIGS)}", P[parent[i]] * (1 - s) + P[i] * s, upright(z, up), t.get("size", 1) * rng.uniform(.82, 1.18), f)
            if t.get("bloom") and rng.random() < t["bloom"]: R = upright(z, up); leaves.add("bloom-0", P[i] + z * TWIG[base]["L"] * .9 + R[:, 1] * .02, upright(rng.normal(0, 1, 3), up), rng.uniform(.85, 1.1), f)
    if cfg.get("ivy"): ivy(cfg["ivy"], strands, leaves, rng)
    w = TWIG[base]; n = leaves.finish(out, arrays, C, rng, w["n"] * w["leaf"] ** 2 * .45 * t.get("size", 1) ** 2 * cfg.get("dense", 1), cull, most, inner); return n * w["n"], len(P)


def ivy(v, strands, leaves, rng):
    """Leaves that climb a trunk in long tongues."""
    s = next(b for b in strands if b.trunk)
    for _ in range(v["twigs"]):
        a = rng.choice(3) * 2.1 + v.get("turn", 0) + rng.normal(0, .55); top = v["top"] * (.55 + .45 * np.sin(a * 1.5) ** 2); z = top * rng.random() ** 1.25; k = int(np.argmin(abs(s.p[:, 2] - z))); t = unit(s.p[min(k + 1, len(s.p) - 1)] - s.p[max(k - 1, 0)]); F = frame(t, 0); o = F[:, 0] * np.cos(a) + F[:, 1] * np.sin(a)
        leaves.add(f"ivy-{rng.integers(TWIGS)}", s.p[k] + o * s.r[k] * 1.02 + t * rng.uniform(-.1, .1), upright(t + o * .12 + rng.normal(0, .35, 3), o + rng.normal(0, .15, 3)), rng.uniform(.75, 1.15), (0, 0, 0, 0))


# ---------------------------------------------------------------- conifers

def conifer(cfg, rng, out, arrays):
    C = cells(); leaves = Leaves(); strands = []; habit = cfg["habit"]; H = cfg["height"]; k = cfg["branches"]; n_spray = SPRAY[habit][0]; tilt = np.array(cfg.get("tilt", [0, 0]), float)
    for t in cfg.get("trunks", [{"at": [0, 0], "top": [0, 0], "r": cfg["trunk_radius"], "height": H}]):
        h = t["height"]; z = np.linspace(0, h, int(h / .22)); u = z / h; w = np.cumsum(rng.normal(0, .012, (len(z), 2)), 0); w -= np.linspace(0, 1, len(z))[:, None] * w[-1]; xy = np.array(t["at"], float) + (np.array(t["top"], float) + tilt - t["at"]) * (u ** t.get("bow", .8))[:, None] + w; line = np.column_stack([xy, z]); rad = np.maximum(t["r"] * (1 - u) ** .82, .006); strands.append(Strand(line, rad, trunk=True)); at = lambda q: np.array([np.interp(q, z, line[:, a]) for a in range(3)])
        heights = []; q = k["from"]
        if habit == "hemlock":
            while q < h - .15: heights.append((q, 1)); q += k["gap"] * (1.1 - .55 * q / h) * rng.uniform(.5, 1.5)
        else:
            while q < h - .2: heights += [(q + rng.normal(0, .04), 1)] * (k["ring"] + int(rng.integers(-1, 2))) + [(q + k["gap"] * v, .62) for v in rng.random(k.get("between", 0))]; q += k["gap"] * (1.12 - .55 * q / h) * rng.uniform(.9, 1.1)
        turn = rng.random() * 6.28; apart = np.array(t["top"], float) - np.mean([v["top"] for v in cfg.get("trunks", [t])], 0)
        for q, share in heights:
            u = max(0, (q - k["from"]) / (h - k["from"])); turn += 2.39996 + rng.normal(0, .3); away = np.array([np.cos(turn), np.sin(turn), 0]); L = k["length"] * np.interp(u, np.linspace(0, 1, len(k["profile"])), k["profile"]) * share * (rng.uniform(.50, 1.15) if habit == "hemlock" else rng.uniform(.66, 1.12))
            if np.linalg.norm(apart) > .1: L *= 1 + .45 * np.dot(unit(apart), away[:2]) * (u < .75)          # neighbors shade each other's inner side
            if u > .05 or habit != "pine": pass
            if L < .12: continue
            boughs(habit, k, at(q), away, L, u, rng, strands, leaves, n_spray, float(np.interp(q, z, rad)))
        for _ in range(cfg.get("stubs", 0)):                                            # dead stubs on the bare trunk
            q = rng.uniform(.5, k["from"] + 1.5); a = rng.random() * 6.28; d = unit(np.array([np.cos(a), np.sin(a), rng.uniform(-.25, .25)])); L = rng.uniform(.12, .75); p = at(q); strands.append(Strand([p, p + d * L * .5, p + d * L + [0, 0, -.05 * L]], [.011, .008, .003]))
        for j in range(3): leaves.add(f"{habit}-{j % n_spray}", at(h - .1 - .12 * j), upright(np.array([rng.normal(0, .25), rng.normal(0, .25), 1.0]), np.array([np.cos(j * 2.1), np.sin(j * 2.1), .2])), .8, (0, 0, 0, 0))
    wood_arrays(strands, cfg, out, arrays); return leaves.finish(out, arrays, C, rng, dict(hemlock=.045, spruce=.075, pine=.05)[habit] * cfg.get("dense", 1), cfg.get("cull", 0)), len(strands)


def boughs(habit, k, root, away, L, u, rng, strands, leaves, n_spray, trunk_r):
    """One branch with everything on it."""
    n = max(5, int(L / .16)); s = np.linspace(0, 1, n); low, high = k["pitch"]; e = np.radians(low + (high - low) * u ** 1.3 + rng.normal(0, 6)); side = np.array([-away[1], away[0], 0]); wander = np.cumsum(rng.normal(0, .05, n)) * .6
    if habit == "hemlock": g = e - np.radians(24) * s ** 1.5 * (1 - .4 * u)                                 # rises a little, then the end hangs
    elif habit == "spruce": g = e - np.radians(26) * np.sin(s * np.pi * .75) + np.radians(40) * np.clip(s - .55, 0, 1) ** 1.2 / .45 ** 1.2 * (1 - .5 * u)       # sags, then the end turns up
    else: g = e + np.radians(22) * s
    d = np.cos(g)[:, None] * (away * np.cos(wander)[:, None] + side * np.sin(wander)[:, None]) + np.sin(g)[:, None] * np.array([0, 0, 1.0]); p = root + np.r_[[[0, 0, 0]], np.cumsum(d[:-1] * L / (n - 1), 0)]; r0 = min(.0065 + .0085 * L, trunk_r * .5); r = r0 * (1 - s) ** .8 + .0022; ph = rng.random(); f1 = np.r_[0, np.cumsum(L / (n - 1) * (.35 + .02 / (.02 + r[1:])))]; flex = np.column_stack([f1, np.full(n, ph), np.zeros((n, 2))]); strands.append(Strand(p, r, flex))
    at = lambda v: (np.array([np.interp(v, s, p[:, a]) for a in range(3)]), unit(np.array([np.interp(v, s, d[:, a]) for a in range(3)])), np.interp(v, s, f1)); pick = lambda: f"{habit}-{rng.integers(n_spray)}"; up = np.array([0, 0, 1.0])
    if habit == "hemlock":
        m = max(2, int(L * (1 - .22) / k["side_gap"]))
        for j in range(m):
            v = .22 + .76 * (j + rng.random() * .7) / m; q, t, f = at(v); sg = 1 if j % 2 else -1; reach = min(.95, .16 + .40 * L * (1 - v) * 1.15) * rng.uniform(.65, 1.15); h = unit(np.cross(up, t)) * sg; a = np.radians(rng.normal(58 - 16 * v, 7)); w = unit(t * np.cos(a) + h * np.sin(a)); p2 = rng.random(); steps = max(1, int(round(reach / k["spray_gap"]))); far = q; prev = [q]
            for i in range(steps + 1):
                g = f + i * .06; hang = np.radians(8 + 22 * (i / (steps + .01)) + 10 * v); z = unit(w * np.cos(hang) - up * np.sin(hang)); turn = rng.normal(0, 14) + (0 if i == steps else (24 if i % 2 else -24)); c, x = np.cos(np.radians(turn)), np.sin(np.radians(turn)); z2 = unit(z * c + np.cross(up, z) * x)
                leaves.add(pick(), far, upright(z2, up + rng.normal(0, .20, 3) + away * .15), rng.uniform(.80, 1.12) * (1 if L > .8 else .8), (g, ph, i * k["spray_gap"] * 1.1, p2)); far = far + z * k["spray_gap"]; prev.append(far)
            if reach > .5: e = [0, len(prev) // 2, len(prev) - 2]; strands.append(Strand([prev[i] for i in e], [.0055, .004, .0022], [(f + i * .06, ph, i * k["spray_gap"] * 1.1, p2) for i in e]))
        q, t, f = at(.94); leaves.add(pick(), q, upright(t - up * .25, up), .95, (f, ph, 0, 0))
    elif habit == "spruce":
        m = max(3, int(L * .82 / k["side_gap"])); own = k.get("hang", 1.0)
        for j in range(m):
            v = .16 + .83 * (j + rng.random()) / m; q, t, f = at(v); sg = 1 if j % 2 else -1; h = unit(np.cross(up, t)) * sg; p2 = rng.random(); wide = rng.uniform(.02, .34) * min(1, L * (1 - v) + .35); o = q + h * wide - up * wide * .2; inner = 1 - v
            hang = np.radians(np.clip(rng.normal(74, 9) - 40 * v ** 4 - 34 * u, 5, 88)); z = unit((t * .6 + h * .8) * np.cos(hang) - up * np.sin(hang)); size = rng.uniform(.72, 1.18) * own * (1 - .35 * u)
            face = unit(h * .7 + away * .6 + rng.normal(0, .4, 3)); leaves.add(pick(), o, upright(z, face), size, (f, ph, wide + .15, p2))
            if inner > .25 and u < .7 and rng.random() < .45: leaves.add(pick(), o + z * .36 * size, upright(unit(z - up * .4), unit(face + rng.normal(0, .5, 3))), size * .9, (f, ph, wide + .5, p2))
        for v in np.arange(.30, 1.0, .30 / max(L, .6)): q, t, f = at(v); leaves.add(pick(), q, upright(unit(t + unit(np.cross(up, t)) * rng.normal(0, .5) + up * .05), up + rng.normal(0, .25, 3)), .8 * (1 - .3 * u), (f, ph, 0, 0))
        q, t, f = at(.97); leaves.add(pick(), q, upright(t, up), .75, (f, ph, 0, 0))
    else:
        m = max(3, int(L * .75 / k["side_gap"]))
        for j in range(m):
            v = .28 + .71 * (j + rng.random()) / m; q, t, f = at(v); sg = 1 if j % 2 else -1; h = unit(np.cross(up, t)) * sg; reach = .22 + .34 * L * (1 - v) * rng.uniform(.5, 1.2); w = unit(t * .75 + h * .7 + up * .22); p2 = rng.random(); e2 = q + w * reach; strands.append(Strand([q, q + w * reach * .5, e2], [.0055, .0045, .003], [(f, ph, 0, p2), (f, ph, reach * .5, p2), (f, ph, reach, p2)]))
            for i in range(max(1, int(reach / .20)) + 1): o = q + w * max(.1, reach - i * .20); leaves.add(pick(), o, upright(unit(w + up * rng.uniform(.1, .5) + rng.normal(0, .3, 3)), up + rng.normal(0, .35, 3)), rng.uniform(.8, 1.15), (f, ph, reach, p2))
        q, t, f = at(.97); leaves.add(pick(), q, upright(t, up), 1, (f, ph, 0, 0))


# ---------------------------------------------------------------- ferns

def fern(cfg, rng, out, arrays):
    C = cells(); leaves = Leaves(); n = cfg["fronds"]
    for j in range(n):
        a = j / n * 6.283 + rng.normal(0, .16); away = np.array([np.cos(a), np.sin(a), 0]); lean = rng.uniform(.10, .38) if j % 3 else .02; z = unit(np.array([0, 0, 1.0]) + away * lean)
        # The front of a frond is its upper side, which looks at the middle of the plant.
        leaves.add(f"fern-{rng.integers(2)}", away * rng.uniform(.01, .05), upright(z, -away), cfg.get("size", 1) * rng.uniform(.78, 1.1), (0, rng.random(), 0, rng.random()))
    m = leaves.finish(out, arrays, C, rng, .05); out["height"] = max(out["height"], .7 * cfg.get("size", 1)); out["radius"] = .6 * cfg.get("size", 1)
    for b in out["batches"]: a, s = arrays[f"{b['name']}.look"]; a[:, 3] = round(.5 * cfg.get("size", 1) / s)
    return m, 0


# ---------------------------------------------------------------- everything

FORMS = {"crown": crown, "conifer": conifer, "fern": fern}


def grow_form(pid, cfg, rng, out, arrays):
    if cfg["form"] == "grove": from woods import grove; return grove(pid, cfg, out, arrays)
    leaves, parts = FORMS[cfg["form"]](cfg, rng, out, arrays); tinted(cfg, out, arrays); extras(cfg, out); report(pid, out, f"{leaves} leaves or sprays, {parts} branch parts")


def tinted(cfg, out, arrays):
    """tint: three numbers that the color of every leaf is multiplied with, for garden kinds of another color."""
    if "tint" not in cfg: return
    for b in out["batches"]:
        for d in range(3):
            k = f"{b['name']}.lod{d}.color"; v = arrays[k]; a, s = v if isinstance(v, tuple) else (v, None); top = np.iinfo(a.dtype).max if a.dtype.kind in "iu" else np.inf; c = np.array(a, float); c[:, :3] = c[:, :3] * cfg["tint"]; grow = max(1.0, c.max() / top) if s else 1.0; c = np.clip(c / grow, 0, top); c = (np.round(c) if a.dtype.kind in "iu" else c).astype(a.dtype); arrays[k] = (c, s * grow) if s else c


def extras(cfg, out):
    out["leafmap"] = MAP; out["steps"] = cfg.get("steps", {"lod": [9, 30], "thin": [18, 70, .22]})
    for k in ("under", "gloss", "fill"):
        if k in cfg: out[k] = cfg[k]


def report(pid, out, words):
    lods = [sum(b["count"] * b["lods"][d] for b in out["batches"]) + (out["wood"]["lods"][d] if "wood" in out else 0) for d in range(3)]; far = sum(b["count"] * b["lods"][2] for b in out["batches"]) * out["steps"]["thin"][2] + (out["wood"]["lods"][2] if "wood" in out else 0)
    out["tris"] = [*lods, round(far)]; print(f"{pid}: {out['height']:.1f} m high, radius {out['radius']:.1f} m, {words}; triangles {lods[0]}, {lods[1]}, {lods[2]}, thinned {far:.0f}")
