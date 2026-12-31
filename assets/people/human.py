"""The body: MakeHuman's base mesh (CC0) shaped by plain numbers. Only numpy, no Blender.

Everything a person wears is tied to the same mesh, so clothes, shoes, and hair follow whatever the numbers say.
Points come out in meters, in the axes of Blender: x to the person's left, front toward -y, z up, feet on z = 0.
"""
import gzip, json, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / ".tools/people"
DATA = SRC / "mpfb2/src/mpfb/data"
PACKS = SRC / "packs"
_cache = {}


def base():
    """Points, faces with texture coordinates, and the group each face belongs to."""
    if "base" not in _cache:
        V, VT, F, FT, G, g = [], [], [], [], [], None
        for l in open(DATA / "3dobjs/base.obj"):
            p = l.split()
            if not p: continue
            if p[0] == "v": V.append([float(x) for x in p[1:4]])
            elif p[0] == "vt": VT.append([float(x) for x in p[1:3]])
            elif p[0] == "g": g = p[1]
            elif p[0] == "f": a = [q.split("/") for q in p[1:]]; F.append([int(q[0]) - 1 for q in a]); FT.append([int(q[1]) - 1 for q in a]); G.append(g)
        _cache["base"] = np.array(V), np.array(VT), F, FT, G
    return _cache["base"]


def target(path):
    """One shape: which points move, and where to."""
    path = pathlib.Path(path)
    if path not in _cache:
        rows = [l.split() for l in (gzip.open(path, "rt") if path.suffix == ".gz" else open(path)) if l.strip() and not l.startswith("#")]
        _cache[path] = np.array([int(r[0]) for r in rows], int), np.array([[float(x) for x in r[1:4]] for r in rows]).reshape(-1, 3)
    return _cache[path]


def macro(m):
    """The big sliders of MakeHuman as a list of (file, strength), the way MPFB mixes them."""
    parts = json.loads((DATA / "targets/macrodetails/macro.json").read_text())["macrotargets"]
    def mix(kind):
        v = m.get(kind, 0.5)
        for p in parts[kind]["parts"]:
            if p["lowest"] <= v <= p["highest"]:
                k = (v - p["lowest"]) / (p["highest"] - p["lowest"]); return [(n, w) for n, w in ((p["low"], 1 - k), (p["high"], k)) if n and w > 1e-4]
        return []
    out, folder = [], DATA / "targets"
    genders, ages, muscles, weights = (mix(k) for k in ("gender", "age", "muscle", "weight"))
    race = m.get("race", {"caucasian": 1 / 3, "asian": 1 / 3, "african": 1 / 3})
    for g, a in genders:
        for y, b in ages:
            out += [(folder / f"macrodetails/{r}-{g}-{y}.target.gz", a * b * k) for r, k in race.items()]
            for mu, c in muscles:
                for w, d in weights:
                    s, k = f"{g}-{y}-{mu}-{w}", a * b * c * d
                    out.append((folder / f"macrodetails/universal-{s}.target.gz", k))
                    out += [(folder / f"macrodetails/height/{s}-{h}.target.gz", k * e) for h, e in mix("height")]
                    out += [(folder / f"macrodetails/proportions/{s}-{h}.target.gz", k * e) for h, e in mix("proportions")]
                    out += [(folder / f"breast/{s}-{h}-{f}.target.gz", k * e * j) for h, e in mix("cupsize") for f, j in mix("firmness")]
    return [(f, k) for f, k in out if f.exists() and k > 1e-4]


def find(name):
    """A detail shape by its short name, such as nose/nose-point-up."""
    for f in (DATA / f"targets/{name}.target.gz", PACKS / f"faceunits01/targets/faceunits/{name}.target", DATA / f"targets/{name}.target"):
        if f.exists(): return f
    raise SystemExit(f"No shape called {name}")


def pairs(shapes):
    """`eyes/eye-scale-incr` stands for both eyes; `nose/nose-width1` with a negative number for its opposite."""
    for name, k in shapes.items():
        folder, _, leaf = name.rpartition("/"); both = [f"{folder}/{s}-{leaf}" for s in "lr"]
        for n in both if folder and (DATA / f"targets/{both[0]}.target.gz").exists() else [name]: yield find(n), k


class Human:
    def __init__(self, spec):
        """spec: the "body" part of a person's file."""
        raw, self.vt, self.faces, self.uvs, self.groups = base(); V = raw.copy()
        for f, k in [*macro(spec["macro"]), *pairs(spec.get("shapes", {}))]:
            i, d = target(f); V[i] += k * d
        self.V0 = V; body = sorted({i for f, g in zip(self.faces, self.groups) if g == "body" for i in f}); low, high = V[body, 1].min(), V[body, 1].max()
        self.body = np.array(body); self.scale = spec["height_m"] / (high - low); self.low = low; self.V = self.place(V); self.stretch = np.ones_like(V)      # stretch: how much toon.py made each region larger

    def place(self, p): p = np.asarray(p, float) - [0, self.low, 0]; return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * self.scale
    def way(self, d): d = np.asarray(d, float); return np.stack([d[..., 0], -d[..., 2], d[..., 1]], -1) * self.scale

    def shape(self, name):
        """How one more shape would move every point, for blinking and the like."""
        out = np.zeros_like(self.V); i, d = target(find(name)); np.add.at(out, i, self.way(d)); return out * self.stretch

    def joint(self, name): return self.V[sorted({i for f, g in zip(self.faces, self.groups) if g == f"joint-{name}" for i in f})].mean(0)

    def wear(self, folder):
        """A piece made for MakeHuman, fitted to this body: points, faces, texture coordinates, and which body points carry it."""
        folder = pathlib.Path(folder); clo = next(folder.glob("*.mhclo")); refs, rows, on, obj = {}, [], False, None
        for l in open(clo, errors="replace"):
            p = l.split()
            if not p: on = on and not rows; continue
            if p[0] == "obj_file": obj = p[1]
            elif p[0] in ("x_scale", "y_scale", "z_scale"): refs[p[0][0]] = int(p[1]), int(p[2]), float(p[3])
            elif p[0] == "verts": on = True
            elif on:
                try: v = [float(x) for x in p]
                except ValueError: on = not rows; continue
                rows.append((v[:3], v[3:6], v[6:9]) if len(v) >= 9 else ((v[0],) * 3, (1, 0, 0), (0, 0, 0)))
        idx = np.array([r[0] for r in rows], int); w = np.array([r[1] for r in rows]); off = np.array([r[2] for r in rows]); V0 = self.V0
        size = np.array([abs(V0[refs[a][0], k] - V0[refs[a][1], k]) / refs[a][2] if a in refs else 1 for k, a in enumerate("xyz")])
        P = self.place(np.einsum("ij,ijk->ik", w, V0[idx]) + off * size); VT, F, FT = [], [], []
        for l in open(folder / obj):
            p = l.split()
            if not p: continue
            if p[0] == "vt": VT.append([float(x) for x in p[1:3]])
            elif p[0] == "f": a = [q.split("/") for q in p[1:]]; F.append([int(q[0]) - 1 for q in a]); FT.append([int(q[1]) - 1 for q in a])
        return P, F, np.array(VT), FT, idx, w
