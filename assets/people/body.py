"""What is bare of a person: head, hands, and arms, laid out flat for the skin picture, with the masks the painter needs."""
import numpy as np
from human import Human, DATA, base
import json, re
import toon
from skin import PLAIN, smooth, noise

LASH = {"up": range(14742, 14751), "low": range(14751, 14760)}; LASH["up"], LASH["low"] = [*LASH["up"], 14760, 14761, 14762, 14763, 14764], [*LASH["low"], 14765, 14767, 14768]
EYE = range(14598, 14670)
WEIGHTS = json.loads((DATA / "rigs/standard/weights.default.json").read_text())["weights"]
UP = np.array([0, 0, 1.0])


def weight(names):
    w = np.zeros(20000)
    for n in names:
        for i, x in WEIGHTS.get(n, []): w[i] += x
    return w


def rim(h, wide=1.13):
    """The edge of the open left eye, as two lines from the nose outward."""
    c = h.V[list(EYE)].mean(0); out = {}
    for k in ("up", "low"):
        p = h.V[LASH[k]]; r = np.linalg.norm(p - c, axis=1); p = p[r < r.min() * wide]; out[k] = p[np.argsort(p[:, 0])]
    return out


def along(line, t):
    """Points on a line at shares t of its length, bent smoothly."""
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); d /= d[-1]
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(d, line)(np.clip(t, 0, 1))


def distance(p, line, n=60):
    from scipy.spatial import cKDTree
    return cKDTree(along(line, np.linspace(0, 1, n))).query(p)[0]


def hairline(p, s):
    """How far a point on the plain head is above the hairline, in meters. s: heights in millimeters relative to the usual line."""
    c = np.array([0, -0.055, 0]); a = np.degrees(np.arctan2(np.abs(p[:, 0]), -(p[:, 1] - c[1])))
    ang = [0, 22, 42, 58, 66, 74, 84, 96, 112, 135, 160, 180]
    z = np.array([1.6575, 1.6580, 1.6545, 1.640, 1.612, 1.588, 1.588, 1.606, 1.572, 1.545, 1.530, 1.527])
    z = z + np.interp(ang, [0, 42, 66, 84, 112, 180], [s.get(k, 0) / 1000 for k in ("front", "temple", "side", "ear", "behind", "nape")])
    from scipy.interpolate import PchipInterpolator
    return p[:, 2] - PchipInterpolator(ang, z)(a)


class Body:
    def __init__(self, spec, sleeve=0.55, collar=0.0):
        """sleeve: how much of the arm the clothes cover, from 0 at the shoulder to 1 at the wrist."""
        self.h = h = Human(spec["body"]); self.ref = ref = Human(PLAIN); R = ref.V; self.spec = spec
        if spec.get("toon"): toon.shape(h, ref, spec)
        self.style = toon.style(spec) or {}; self.line = spec["hair"].get("hairline", {})
        arm, hand = weight(["upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L"]), weight([n for n in WEIGHTS if re.match(r"(wrist|finger|metacarpal).*L$", n)])
        a, b = ref.joint("l-shoulder"), ref.joint("l-hand"); reach = ((R - a) @ (b - a)) / ((b - a) @ (b - a)); faces = []
        for f, t, g in zip(h.faces, h.uvs, h.groups):
            if g != "body": continue
            c, u = R[f].mean(0), h.vt[t].mean(0)
            if abs(c[0]) < 0.17 and u[0] > 0.63 and 0.14 < u[1] < 0.83: part = 4 if c[1] > -0.026 and abs(c[0]) < 0.078 or c[2] < 1.44 else 0
            elif c[0] > 0 and u[1] < 0.3 and arm[f].mean() + hand[f].mean() > 0.5: part = 1
            elif c[0] > 0 and arm[f].mean() + hand[f].mean() > 0.5 and reach[f].mean() > sleeve - 0.08 and u[1] > 0.55: part = 2
            elif abs(c[0]) < 0.12 and c[2] > 1.335 and u[0] < 0.63 and u[1] > 0.6: part = 3      # the neck below the piece that holds the head
            else: continue
            if part in (0, 4) and (hairline(R[f], self.line).min() > 0.016): continue          # under the hair, where nobody looks
            if part == 0 and self.inside(R[f]): continue
            faces.append((f, t, part))
        self.faces = faces; self.layout()

    def inside(self, p):
        """The mouth cavity and what lies behind the eyes."""
        c = p.mean(0); eye = self.ref.V[list(EYE)].mean(0)
        if self.spec.get("toon") and c[1] < -0.125 and c[2] < 1.54: return False      # the line between the lips stays closed
        if abs(c[0]) < 0.03 and 1.49 < c[2] < 1.566 and c[1] > -0.139 + 1.2 * abs(c[0]) ** 1.0 * 0.4 and c[1] > -0.135: return abs(c[0]) < 0.026 and c[1] > -0.142 and -0.146 + 8 * c[0] ** 2 < c[1] and c[2] < 1.5645
        return np.linalg.norm(c - eye * [np.sign(c[0]) or 1, 1, 1]) < 0.0152 and c[1] > eye[1] - 0.004

    def layout(self):
        """One picture for all skin. Both hands and arms share theirs."""
        h, R = self.h, self.ref.V; keys, tris, quads = {}, [], []
        def corner(i, t, part): return keys.setdefault((i, t, part), len(keys))
        for f, t, part in self.faces: q = [corner(i, j, part) for i, j in zip(f, t)]; quads.append(q); tris += [[q[0], q[k], q[k + 1]] for k in range(1, len(q) - 1)]
        self.keys = K = np.array(list(keys)); uv = h.vt[K[:, 1]].copy(); out = np.zeros_like(uv); room = {0: (0.004, 0.36, 0.996, 0.996), 1: (0.004, 0.004, 0.42, 0.352), 2: (0.428, 0.004, 0.62, 0.352), 3: (0.628, 0.004, 0.996, 0.145), 4: (0.628, 0.153, 0.996, 0.352)}
        for part, (x0, y0, x1, y1) in room.items():
            m = K[:, 2] == part
            if not m.any(): continue
            u = uv[m]; u = np.stack([u[:, 1], -u[:, 0]], -1) if part in (0, 4) else u
            lo, hi = u.min(0), u.max(0); s = min((x1 - x0) / (hi[0] - lo[0]), (y1 - y0) / (hi[1] - lo[1])); out[m] = (u - lo) * s + [x0, y0] + (np.array([x1 - x0, y1 - y0]) - (hi - lo) * s) * [0.5, 1 if part == 0 else 0.5]
        self.uv, self.tris, self.quads = out, np.array(tris), quads

    def atlas(self, size):
        """Everything the painter asks for."""
        K, R, ref = self.keys, self.ref.V, self.ref; P = R[K[:, 0]]; eye = R[list(EYE)].mean(0); lines = rim(ref); mirror = lambda p: p * [0, 1, 1] + np.abs(p) * [1, 0, 0]
        tri = self.tris; A = self.h.V[K[:, 0]]; area = lambda q: np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
        u3 = np.column_stack([self.uv, np.zeros(len(self.uv))]) * size; ratio = np.sqrt(area(A[tri]) / np.maximum(area(u3[tri]), 1e-9)) * 1000; tex = np.zeros(len(K)); cnt = np.zeros(len(K))
        for k in range(3): np.add.at(tex, tri[:, k], ratio); np.add.at(cnt, tri[:, k], 1)
        tex = np.clip(tex / np.maximum(cnt, 1), 0.05, 1.5); mouth = np.array([0, -0.152, 1.5229]); nose = np.array([0, -0.1636, 1.555]);
        x, z = np.abs(P[:, 0]), P[:, 2]; self.joints = [ref.joint(f"l-finger-{f}-{k}") for f in range(1, 6) for k in ((2, 3) if f > 1 else (2, 3))]; J = np.array(self.joints)
        def knuckle(p): q = mirror(p); return np.clip(sum(np.exp(-(np.linalg.norm(q - j, axis=1) / 0.009) ** 2) for j in J), 0, 1)
        def lid(p): q = mirror(p); return 0.95 * np.exp(-(distance(q, lines["up"]) / 0.0011) ** 2) + 0.42 * np.exp(-(distance(q, lines["low"]) / 0.0008) ** 2)
        corner = (lines["up"][0] + lines["low"][0]) / 2
        def wet(p): q = mirror(p); return np.exp(-(np.linalg.norm(q - corner, axis=1) / 0.0022) ** 2) * 0.9 + 0.5 * np.exp(-(distance(q, lines["low"] + [0, 0.0012, 0.0003]) / 0.0007) ** 2)
        def scalp(p): return smooth(-0.005, 0.009, hairline(p, self.line) + 0.003 * noise(p, 0.005, 41, 2) * (not self.style)) * (p[:, 2] > 1.5) * (np.abs(p[:, 0]) < 0.1) * (1 - np.exp(-(((np.abs(p[:, 0]) - 0.083) / 0.011) ** 2 + ((p[:, 1] + 0.045) / 0.03) ** 2 + ((p[:, 2] - 1.578) / 0.036) ** 2) ** 2))
        return {"uv": self.uv, "tris": self.tris, "plain": P, "part": np.where(K[:, 2] == 4, 0, K[:, 2]).astype(float), "nail": lambda p: nail_mask(mirror(p), ref), "lip": lambda p: lip_mask(p, self.style.get("lip_paint", 1.0)), "deep": lambda p: smooth(-0.1405, -0.1365, p[:, 1]) * (p[:, 1] < -0.08) * (np.abs(p[:, 0]) < 0.026) * (np.abs(p[:, 2] - 1.522) < 0.010) if self.style else np.zeros(len(p)), "texel": tex, "normal": np.zeros((len(K), 3)), "mouth": mouth, "nose": nose, "ear": np.array([0.083, -0.045, 1.578]), "knuckle": knuckle, "lid": lid, "wet": wet, "scalp": scalp, "crease": lambda p: knuckle(p) * np.clip(noise(p, 0.0016, 51, 1), 0, 1)}



def lip_mask(p, k=1.0):
    """1 on the lips of the plain face. Read for each texel, so the border is clean."""
    x, z, y = np.abs(p[:, 0]), p[:, 2], p[:, 1]; w = 0.0252; t = np.clip(x / w, 0, 1); line = 1.5226 - 0.0008 * np.sin(np.pi * t) - 0.0006 * t
    top = line + (0.0124 - 0.0014 * np.exp(-(x / 0.0032) ** 2) + 0.0006 * np.exp(-((x - 0.0062) / 0.0035) ** 2)) * np.clip(1 - t ** 1.9, 0, 1) ** 0.8; low = line - 0.0134 * np.clip(1 - t ** 2.3, 0, 1) ** 0.62
    top, low = line + (top - line) * k, line + (low - line) * k
    return smooth(-0.0009, 0.0009, np.minimum(top - z, z - low)) * smooth(w + 0.0012, w - 0.001, x) * (y < -0.125)


def nail_mask(p, ref):
    """1 on the nails of the plain left hand, by the frame of each last finger bone."""
    out = np.zeros(len(p))
    for f in range(1, 6):
        a, b = ref.joint(f"l-finger-{f}-3"), ref.joint(f"l-finger-{f}-4"); d = b - a; long = np.linalg.norm(d); d /= long
        k, m = ref.joint(f"l-finger-{f}-2"), ref.joint("l-hand"); side = np.cross(ref.joint("l-finger-2-1") - m, ref.joint("l-finger-5-1") - m); side /= np.linalg.norm(side)
        if f == 1: t = np.cross(d, side); n = t / np.linalg.norm(t); n = n if n @ (ref.joint("l-finger-2-1") - ref.joint("l-finger-1-2")) < 0 else -n; n = n * 0.75 + side * SIGN * 0.65
        else: n = side * SIGN
        n = n - d * (n @ d); n /= np.linalg.norm(n); c = np.cross(d, n); q = p - a; x, s, up = q @ c, q @ d, q @ n; half = {1: 0.0062, 5: 0.0040}.get(f, 0.0050)
        u = np.abs(x) / half; s0, s1 = long * 0.62, long * 1.06; edge = np.minimum(np.minimum(half - np.abs(x), (s - s0 - 0.0026 * u ** 3)), 0.004); out = np.maximum(out, smooth(-0.0004, 0.0004, edge) * (up > (-0.011 if f == 1 else -0.0085)) * (s < s1 + 0.004) * (np.abs(x) < half * 1.4))
    return out
SIGN = 1
