#!/usr/bin/env -S uv run --quiet --with numpy --with scipy --with opencv-python-headless python
"""Grows plants from plants/<id>.json into build/plants/<id>/plant.{json,bin}.

    pipeline/grow.py <plant id> ...

A plant is a wood mesh plus batches of sprigs. A sprig is a small mesh (a twig with leaves,
a flower on its stem) placed many times. Cycles and the browser both read these files.

Sway data, so nothing slides or stretches:
  wood vertex and sprig:  flex1, phase1  main limb: grows from zero where it leaves the trunk
                          flex2, phase2  side branch: grows from zero where it leaves the limb
  sprig vertex:           bend, zero at the base, and flutter plus its own phase for leaves
Axes match the house: x right, y back, z up, meters, origin at the ground.
"""
import json, pathlib, sys
import numpy as np
from scipy.spatial import cKDTree

ROOT = pathlib.Path(__file__).resolve().parent.parent
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
srgb = lambda h: np.array([((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in bytes.fromhex(h.lstrip("#"))])


def frame(z, spin):
    """Rotation whose z axis is z and whose x axis is turned by spin."""
    z = unit(np.asarray(z, float)); a = np.array([1.0, 0, 0]) if abs(z[2]) > 0.9 else np.array([0, 0, 1.0])
    x = unit(np.cross(a, z)); y = np.cross(z, x)
    return np.stack([x * np.cos(spin) + y * np.sin(spin), -x * np.sin(spin) + y * np.cos(spin), z], 1)


class Mesh:
    """Small triangle mesh with the extra data sprigs need."""
    def __init__(self):
        self.p, self.n, self.uv, self.c, self.s, self.i = [], [], [], [], [], []

    def add(self, p, n, uv, c, sway, tris):
        """sway: (bend, flutter, phase, thickness) per vertex. Thickness 0 lets light through, 1 blocks it."""
        o = sum(map(len, self.p)); k = len(p)
        self.p.append(np.asarray(p, float)); self.n.append(np.broadcast_to(n, (k, 3)).astype(float)); self.uv.append(np.asarray(uv, float))
        self.c.append(np.broadcast_to(c, (k, 3)).astype(float)); self.s.append(np.broadcast_to(sway, (k, 4)).astype(float)); self.i.append(np.asarray(tris) + o)

    def arrays(self):
        f = lambda a: np.concatenate(a).astype(np.float32)
        return {"position": f(self.p), "normal": f(self.n), "uv": f(self.uv), "color": f(self.c), "sway": f(self.s), "index": np.concatenate(self.i).astype(np.uint32).reshape(-1)}


def tube(m, pts, radii, color, sides=4, sway=None, cap=False):
    pts = np.asarray(pts, float); n = len(pts); t = unit(np.gradient(pts, axis=0)); R = frame(t[0], 0)
    P, N, UV = [], [], []
    for k in range(n):
        x = unit(R[:, 0] - t[k] * (R[:, 0] @ t[k])); R = np.stack([x, np.cross(t[k], x), t[k]], 1)
        a = np.arange(sides + 1) / sides * 2 * np.pi
        d = np.cos(a)[:, None] * R[:, 0] + np.sin(a)[:, None] * R[:, 1]
        P.append(pts[k] + d * radii[k]); N.append(d); UV.append(np.stack([a / (2 * np.pi), np.full(sides + 1, k / (n - 1))], 1))
    s = sides + 1; T = [[k * s + j, k * s + j + 1, (k + 1) * s + j + 1, k * s + j, (k + 1) * s + j + 1, (k + 1) * s + j] for k in range(n - 1) for j in range(sides)]
    sw = np.repeat(sway, s, 0) if sway is not None else (0, 0, 0, 1)
    m.add(np.concatenate(P), np.concatenate(N), np.concatenate(UV), color, sw, np.reshape(T, (-1, 3)))


def leaf(m, base, direction, up, length, width, color, sway, outline, fold=0.35, droop=0.25, rng=None, detail=2):
    """A real leaf surface: two halves folded along the midrib, curving down toward the tip."""
    d = unit(np.asarray(direction, float)); side = unit(np.cross(d, up)); up = np.cross(side, d)
    ts = np.linspace(0, 1, detail + 2)
    w = np.interp(ts, np.linspace(0, 1, len(outline)), outline) * width / 2
    P, N, UV, S, T = [], [], [], [], []
    bend, flutter, phase, thick = sway
    for k, t in enumerate(ts):
        mid = np.asarray(base) + d * length * (t - 0.12 * droop * t * t) - up * droop * length * t * t * 0.6
        tang = unit(d - up * droop * 1.2 * t); nrm = unit(np.cross(side, tang))
        if k in (0, len(ts) - 1):
            rows = [(mid, nrm, 0.5)]
        else:
            lift = nrm * w[k] * fold
            rows = [(mid - side * w[k] + lift, unit(nrm + side * fold), 0), (mid, nrm, 0.5), (mid + side * w[k] + lift, unit(nrm - side * fold), 1)]
        for q, nn, u in rows:
            P.append(q); N.append(nn); UV.append((u, t)); S.append((bend, flutter * (0.15 + 0.85 * t), phase, thick))
    for k in range(1, len(ts) - 2):
        a, b = 1 + (k - 1) * 3, 1 + k * 3
        T += [(a, a + 1, b + 1), (a, b + 1, b), (a + 1, a + 2, b + 2), (a + 1, b + 2, b + 1)]
    z = 1 + (len(ts) - 3) * 3; tip = len(P) - 1
    T += [(0, 2, 1), (0, 3, 2), (z, z + 1, tip), (z + 1, z + 2, tip)]
    m.add(P, N, UV, color, S, T)


# ---------------------------------------------------------------- wood

def colonize(cfg, rng):
    """Branches grow toward free space in the crown, the way real ones compete for light."""
    c = cfg["crown"]; H0, H1 = c["base"], c["top"]; prof = np.array(c["profile"], float)
    n = c["points"]; pts = []
    while len(pts) < n:
        t = rng.random(n); r = np.interp(t, np.linspace(0, 1, len(prof)), prof) * c["radius"]
        q = np.sqrt(rng.random(n)) ** c.get("shell", 0.7); a = rng.random(n) * 2 * np.pi
        lump = 1 + 0.16 * np.sin(a * 3 + t * 5 + c.get("seed", 0)) + 0.1 * np.sin(a * 5 - t * 9)
        keep = rng.random(n) < (r / c["radius"]) ** 2
        p = np.stack([np.cos(a) * r * q * lump, np.sin(a) * r * q * lump, H0 + t * (H1 - H0)], 1)
        pts += list(p[keep])
    A = np.array(pts[:n]); step = c["step"]
    P, parent = [], []
    for s in range(cfg.get("stems", 1)):
        a = s * 2.4 + rng.random(); lean = cfg.get("lean", 0.03)
        p = np.array([np.cos(a), np.sin(a), 0]) * (0 if cfg.get("stems", 1) == 1 else cfg.get("spread", 0.08) * np.sqrt(s + 0.5)); last = -1
        d = unit(np.array([np.cos(a) * lean, np.sin(a) * lean, 1.0]))
        while True:
            P.append(p); parent.append(last); last = len(P) - 1
            if p[2] >= H0 * (1 if cfg.get("stems", 1) == 1 else rng.uniform(0.5, 1.1)): break
            d = unit(d + rng.normal(0, 0.035, 3) * [1, 1, 0.2] + [0, 0, 0.02]); p = p + d * step
    alive = np.ones(len(A), bool)
    for _ in range(c.get("rounds", 400)):
        tree = cKDTree(np.array(P)); dist, near = tree.query(A[alive])
        ok = dist < c["reach"]
        if not ok.any(): break
        pull = {}
        for q, i in zip(A[alive][ok], near[ok]): pull.setdefault(int(i), []).append(unit(q - P[i]))
        grown = 0
        for i, v in pull.items():
            back = unit(P[i] - P[parent[i]]) if parent[i] >= 0 else np.array([0, 0, 1.0])
            d = unit(np.mean(v, 0) + back * c.get("momentum", 0.35) + np.array([0, 0, c.get("rise", 0.12)]) + rng.normal(0, 0.12, 3))
            q = P[i] + d * step
            if tree.query(q)[0] < step * 0.45: continue
            P.append(q); parent.append(i); grown += 1
        if not grown: break
        alive[alive] = cKDTree(np.array(P)).query(A[alive])[0] > c["kill"]
    return np.array(P), np.array(parent)


def structure(P, parent, cfg):
    n = len(P); kids = [[] for _ in range(n)]
    for i, p in enumerate(parent):
        if p >= 0: kids[p].append(i)
    e, tip = cfg.get("pipe", 2.35), cfg.get("tip_radius", 0.0032)
    r = np.zeros(n)
    for i in range(n - 1, -1, -1):
        r[i] = (sum(r[k] ** e for k in kids[i]) ** (1 / e) if kids[i] else tip)
    r *= cfg["trunk_radius"] / r[0] if cfg.get("trunk_radius") else 1
    r = np.maximum(r, tip)
    # The thickest child continues a branch. Others start a new one.
    order, branch, along = np.zeros(n, int), np.zeros(n, int), np.zeros(n)
    limb, side = np.full(n, -1), np.full(n, -1); f1, f2 = np.zeros(n), np.zeros(n); nb = 0
    for i in range(n):
        p = parent[i]
        if p < 0: branch[i] = nb; nb += 1; continue
        main = kids[p][int(np.argmax([r[k] for k in kids[p]]))] == i; L = np.linalg.norm(P[i] - P[p]); along[i] = along[p] + L
        if main: branch[i], order[i] = branch[p], order[p]
        else: branch[i], order[i] = nb, order[p] + 1; nb += 1
        limb[i], side[i] = limb[p], side[p]
        if order[i] >= 1 and limb[i] < 0: limb[i] = branch[i]
        if order[i] >= 2 and side[i] < 0: side[i] = branch[i]
        thin = 0.02 / (0.02 + r[i])
        f1[i] = f1[p] + (L * (0.35 + thin) if limb[i] >= 0 else 0); f2[i] = f2[p] + (L * (0.35 + thin) if side[i] >= 0 else 0)
    ph = np.random.default_rng(5).random(nb + 1)
    flex = np.stack([f1, ph[limb], f2, ph[side]], 1)
    return kids, r, branch, flex, along


def wood(P, parent, kids, r, branch, flex, along, cfg):
    m = {"p": [], "n": [], "uv": [], "f": [], "i": []}; o = 0
    for b in range(branch.max() + 1):
        ids = np.flatnonzero(branch == b)
        if len(ids) < 1 or r[ids[0]] < cfg.get("wood_min", 0.0045): continue
        chain = ([parent[ids[0]]] if parent[ids[0]] >= 0 else []) + list(ids)
        if len(chain) < 2: continue
        pts, rad, fl, al = P[chain], r[chain].copy(), flex[chain], along[chain]
        if parent[ids[0]] >= 0: rad[0] = min(rad[1] * 1.35, r[chain[0]])
        # Smooth the kinks left by growing in steps.
        for _ in range(2):
            pts = pts.copy(); pts[1:-1] = pts[1:-1] * 0.5 + (pts[:-2] + pts[2:]) * 0.25
        keep = [0] + [k for k in range(1, len(pts) - 1) if rad[k] > 0.02 or k % 2 == 0] + [len(pts) - 1]
        pts, rad, fl, al = pts[keep], rad[keep], fl[keep], al[keep]
        if parent[ids[0]] < 0:                                        # root flare
            rad = rad * (1 + 0.55 * np.exp(-pts[:, 2] / 0.16))
        sides = int(np.clip(round(3 + rad.max() * 130), 3, 16)); t = unit(np.gradient(pts, axis=0)); R = frame(t[0], 0); s = sides + 1
        turns = max(1, round(rad.max() * 2 * np.pi / cfg.get("bark_m", 0.5) * 1.0)); wide = 2 * np.pi * rad.max() / turns
        for k in range(len(pts)):
            x = unit(R[:, 0] - t[k] * (R[:, 0] @ t[k])); R = np.stack([x, np.cross(t[k], x), t[k]], 1)
            a = np.arange(s) / sides * 2 * np.pi; d = np.cos(a)[:, None] * R[:, 0] + np.sin(a)[:, None] * R[:, 1]
            lump = 1 + (0.05 * np.sin(a * 3 + al[k] * 4) + 0.03 * np.sin(a * 7 - al[k] * 9)) * (rad[k] > 0.03)
            m["p"].append(pts[k] + d * (rad[k] * lump)[:, None]); m["n"].append(d)
            m["uv"].append(np.stack([a / (2 * np.pi) * turns, np.full(s, al[k] / wide)], 1)); m["f"].append(np.repeat(fl[k][None], s, 0))
        j = np.arange(sides)
        for k in range(len(pts) - 1):
            q = o + k * s + j; m["i"].append(np.stack([q, q + 1, q + s + 1, q, q + s + 1, q + s], 1).reshape(-1))
        o += len(pts) * s
    f = lambda a: np.concatenate(a).astype(np.float32)
    return {"position": f(m["p"]), "normal": f(m["n"]), "uv": f(m["uv"]), "flex": f(m["f"]), "index": np.concatenate(m["i"]).astype(np.uint32)}


# ---------------------------------------------------------------- sprigs

def twig(cfg, rng, detail):
    """A thin shoot with leaves set around it."""
    t = cfg["leaves"]; m = Mesh(); L = t["twig"]; bark = srgb(t.get("stem", "#6b5a44"))
    zig = np.cumsum(rng.normal(0, 0.05, (5, 3)) * [1, 1, 0.1], 0) * L * 0.6; zig -= zig[0]
    line = np.stack([np.zeros(5), np.zeros(5), np.linspace(0, L, 5)], 1) + zig
    if detail > 0:
        tube(m, line[::2], np.linspace(1, 0.45, 3) * t.get("twig_radius", 0.0016), bark, 3, [(x, 0, 0, 1) for x in (0, 0.25, 1)])
    for k in range(t["count"]):
        u = 1.0 if k == t["count"] - 1 else (k + 0.7) / t["count"]
        p = np.array([np.interp(u, np.linspace(0, 1, 5), line[:, a]) for a in range(3)])
        a = k * (np.pi if t.get("opposite") else 2.39996) + (k // 2 * np.pi / 2 if t.get("opposite") else 0) + rng.normal(0, 0.3)
        tilt = np.radians(rng.normal(t.get("angle", 55), 12)) * (0.35 if u == 1 else 1)
        d = np.array([np.cos(a) * np.sin(tilt), np.sin(a) * np.sin(tilt), np.cos(tilt)])
        size = rng.normal(1, 0.14) * (0.72 + 0.5 * np.sin(np.pi * min(u + 0.15, 1)))
        c = srgb(t["color"]) * np.exp(rng.normal(0, 0.10)) * np.exp(rng.normal(0, 0.05, 3)); young = max(0, u - 0.6) * t.get("young", 0.5)
        c = c * (1 - young) + srgb(t.get("young_color", "#a9c45c")) * young
        stalk = t.get("stalk", 0.02) * size; q = p + d * stalk
        if detail > 1 and stalk > 0.004:
            tube(m, [p, q], [0.0007, 0.0007], c * 0.9, 3, [(u * u, 0, 0, 1), (u * u, 0, 0, 1)])
        leaf(m, q, d, unit(np.array([0, 0, 1.0]) + rng.normal(0, 0.25, 3)), t["length"] * size, t["width"] * size, c, (u * u, 1, rng.random(), 0),
             t["outline"], t.get("fold", 0.3), t.get("droop", 0.3) * rng.uniform(0.5, 1.6), detail=2 if detail > 1 else 1)
    return m.arrays()


def crown_light(cells, pos, density):
    """How much open sky each sprig sees, by marching through the leaf density."""
    lo = pos.min(0) - 0.3; size = 0.16; dim = np.ceil((pos.max(0) + 0.3 - lo) / size).astype(int) + 1
    g = np.zeros(dim); np.add.at(g, tuple(((cells - lo) / size).astype(int).T), 1); g *= density
    k = np.arange(40) + 0.5; z = 1 - k / 40 * 0.97; a = k * 2.39996; dirs = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
    out, bent = np.zeros(len(pos)), np.zeros((len(pos), 3)); w = 0
    for d in dirs:
        tau = np.zeros(len(pos))
        for s in np.arange(0.5, 26) * size:
            q = ((pos + d * s - lo) / size).astype(int); ok = ((q >= 0) & (q < dim)).all(1)
            tau[ok] += g[tuple(q[ok].T)]
        v = np.exp(-tau); out += v * (0.3 + 0.7 * d[2]); bent += v[:, None] * d; w += 0.3 + 0.7 * d[2]
    return out / w, unit(bent)


def quat(R):
    w = np.sqrt(max(0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2; x = np.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = np.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2; z = np.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    return [np.copysign(x, R[2, 1] - R[1, 2]), np.copysign(y, R[0, 2] - R[2, 0]), np.copysign(z, R[1, 0] - R[0, 1]), w]


def place(cfg, P, parent, r, flex, rng):
    """Twigs along every thin branch, spiraling around it and reaching outward and up."""
    t = cfg["leaves"]; pos, rot, scale, fl = [], [], [], []; a = 0.0
    axis = np.array([0, 0, 1.0]); mid = P[r < t["max_radius"]].mean(0)
    for i in np.flatnonzero((r < t["max_radius"]) & (parent >= 0)):
        d = unit(P[i] - P[parent[i]]); L = np.linalg.norm(P[i] - P[parent[i]])
        for _ in range(rng.poisson(L / t["spacing"])):
            a += 2.39996; F = frame(d, a); tilt = np.radians(rng.normal(t.get("twig_angle", 48), 14))
            out = unit((P[i] - mid) * [1, 1, 0.5])
            z = unit(F[:, 0] * np.sin(tilt) + d * np.cos(tilt) + axis * t.get("reach_up", 0.15) + out * t.get("reach_out", 0.3))
            s = rng.uniform(0, 1); pos.append(P[parent[i]] * (1 - s) + P[i] * s); rot.append(quat(frame(z, rng.random() * 6.28))); scale.append(rng.uniform(0.75, 1.2)); fl.append(flex[parent[i]] * (1 - s) + flex[i] * s * 1.0 if flex[parent[i], 1] == flex[i, 1] and flex[parent[i], 3] == flex[i, 3] else flex[i])
    return np.array(pos), np.array(rot), np.array(scale), np.array(fl)


def grow(pid):
    cfg = json.loads((ROOT / "plants" / f"{pid}.json").read_text()); rng = np.random.default_rng(cfg.get("seed", 1))
    out = {"id": pid, "height": 0, "batches": []}; arrays = {}
    if "form" in cfg:                                              # trees and woods with painted leaves
        from grow_trees import grow_form
        grow_form(pid, cfg, rng, out, arrays)
    elif "crown" in cfg:
        P, parent = colonize(cfg, rng); kids, r, branch, flex, along = structure(P, parent, cfg)
        w = wood(P, parent, kids, r, branch, flex, along, cfg); out["wood"] = {"material": cfg["bark"], "tris": len(w["index"]) // 3}
        arrays.update({f"wood.{k}": v for k, v in w.items()})
        pos, rot, scale, fl = place(cfg, P, parent, r, flex, rng)
        area = cfg["leaves"]["count"] * cfg["leaves"]["length"] * cfg["leaves"]["width"] * 0.6
        light, bent = crown_light(pos, pos, area * 0.5 / 0.16 ** 2)
        kinds = cfg["leaves"].get("kinds", 3); kind = rng.integers(0, kinds, len(pos))
        for k in range(kinds):
            sel = np.flatnonzero(kind == k); rng.shuffle(sel)            # any first part of the list is an even thinning
            b = {"count": len(sel), "lods": []}; name = f"b{k}"
            for d in (2, 1, 0):
                s = twig(cfg, np.random.default_rng(100 + k), d); b["lods"].append(len(s["index"]) // 3)
                arrays.update({f"{name}.lod{2 - d}.{q}": v for q, v in s.items()})
            arrays.update({f"{name}.offset": pos[sel].astype(np.float32), f"{name}.turn": rot[sel].astype(np.float32), f"{name}.flex": fl[sel].astype(np.float32),
                           f"{name}.look": np.column_stack([scale[sel], light[sel], rng.random(len(sel)), np.zeros(len(sel))]).astype(np.float32), f"{name}.open": bent[sel].astype(np.float32)})
            out["batches"].append({"name": name, **b})
        out["height"] = float(pos[:, 2].max()); out["radius"] = float(np.linalg.norm(pos[:, :2], axis=1).max())
        print(f"{pid}: {len(P)} branch points, {out['wood']['tris']} wood triangles, {len(pos)} twigs, {len(pos) * cfg['leaves']['count']} leaves, height {out['height']:.1f} m, light {light.min():.2f} to {light.max():.2f}")
    else:
        from grow_flowers import patch
        patch(cfg, rng, out, arrays)
    save(pid, cfg, out, arrays)


def save(pid, cfg, out, arrays):
    d = ROOT / "build/plants" / pid; d.mkdir(parents=True, exist_ok=True); blob, table = b"", {}
    for k, v in arrays.items():
        v, scale = v if isinstance(v, tuple) else (v, None)       # small whole numbers and what to multiply them with
        if v.dtype == np.uint32 and v.max() < 65536: v = v.astype(np.uint16)
        blob += b"\0" * (-len(blob) % 4); table[k] = {"at": len(blob), "type": v.dtype.name, "size": v.shape[1] if v.ndim > 1 else 1, "count": len(v), **({"scale": scale} if scale else {})}; blob += v.tobytes()
    out["arrays"] = table; out["sway"] = cfg.get("sway", {}); (d / "plant.bin").write_bytes(blob); (d / "pressed.bin").unlink(missing_ok=True); (d / "plant.json").write_text(json.dumps(out))


if __name__ == "__main__":
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    for pid in sys.argv[1:]: grow(pid)
