"""The arm of each person in one piece, from the fingertips to the shoulder, still coarse: the arm of MakeHuman's body (CC0) with the numbers of that person, on that person's own bones.

    uv run -q --with numpy --with scipy --with opencv-python-headless python assets/people/arm/base.py [person-a ...]

The cartoon style (toon.py) gives the bodies plain, evenly tapered arms. Here that step is left out, so elbow, forearm, and wrist keep their shapes, while every joint stays where the clothes and the
movements expect it. All of them have the same points in the same order. So what is sculpted and painted once on the plain arm (plain.npz) fits everybody. Writes build/arms/<id>.npz.
Everything is in the axes of the right hand: from the wrist, y to the fingers, z out of the back of the hand, the thumb toward -x.
"""
import json, pathlib, re, sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import ConvexHull
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[2]; sys.path[:0] = [str(HERE.parent)]; OUT = ROOT / "build/arms"
import toon
from body import WEIGHTS
from human import Human
from rig import IX, skeleton
from skin import PLAIN

HAND = np.load(ROOT / "assets/hand-open/hand-base.npz"); FINGER = {f"f{i}{x}": [f"finger{i}-{k}"] for i in range(1, 6) for k, x in ((1, "a"), (2, "b"), (3, "c"))}
BONES = {"shoulder": ["clavicle", "shoulder01"], "arm": ["upperarm01"], "armtwist": ["upperarm02"], "forearm": ["lowerarm01", "lowerarm02"], "hand": ["wrist"], **{f"palm{i + 1}": [f"metacarpal{i}"] for i in (1, 2, 3, 4)}, **FINGER}; NAMES = list(BONES)
ALL = json.loads((HERE / "arms.json").read_text())
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def cut(h):
    """Which faces and points of the body belong to the right arm. The same for everybody."""
    W = np.zeros((20000, len(NAMES)))
    for k, n in enumerate(NAMES):
        for q in BONES[n]:
            for i, x in WEIGHTS.get(q + ".R", []): W[i, k] += x
    much = W[:, 1:].sum(1); use = [j for j, (f, g) in enumerate(zip(h.faces, h.groups)) if g == "body" and len(f) == 4 and all(much[i] > 0.12 for i in f)]; ids = np.unique([i for j in use for i in h.faces[j]]); new = {i: k for k, i in enumerate(ids)}
    w = W[ids]; w[:, 0] = np.maximum(w[:, 0], 1 - w[:, 1:].sum(1)).clip(0); w /= w.sum(1, keepdims=True); return ids, np.array([[new[i] for i in h.faces[j]] for j in use]), np.array([h.vt[h.uvs[j]] for j in use]), w


def joints(h):
    J = lambda n: h.joint(f"r-{n}"); out = {"shoulder": (h.joint("r-clavicle"), J("shoulder")), "arm": (J("shoulder"), J("elbow")), "armtwist": (J("shoulder") * 0.45 + J("elbow") * 0.55, J("elbow")), "forearm": (J("elbow"), J("hand"))}
    k = {i: J(f"finger-{i}-1") for i in range(1, 6)}; out["hand"] = (J("hand"), np.mean([k[i] for i in (2, 3, 4, 5)], 0)); out |= {f"palm{i}": (J("hand") * 0.75 + k[i] * 0.25, k[i]) for i in (2, 3, 4, 5)}
    for i in range(1, 6): out |= {f"f{i}{x}": (J(f"finger-{i}-{n}"), J(f"finger-{i}-{n + 1}")) for n, x in enumerate("abc", 1)}
    return np.array([out[n] for n in NAMES])


def places(v, j):
    """Where points lie along the arm (0 shoulder, 1 elbow, 2 wrist, more on the hand) and the nearest point on the line through its joints."""
    S, E = j[NAMES.index("arm")]; H = j[NAMES.index("forearm")][1]; far = lambda a, b, hi: np.clip((v - a) @ (b - a) / ((b - a) @ (b - a)), -1, hi)[:, None]; u, w = far(S, E, 1), far(E, H, 9).clip(0); a, b = S + u * (E - S), E + w * (H - E)
    low = np.linalg.norm(v - b, axis=1) < np.linalg.norm(v - a, axis=1); return np.where(low, 1 + w[:, 0], u[:, 0]), np.where(low[:, None], b, a)


def girth(v, F, c, d):
    """How far it is around the arm, like a tape measure, at c across d."""
    s = (v - c) @ d; a, b = F.ravel(), np.roll(F, -1, 1).ravel(); m = s[a] * s[b] < 0; a, b = a[m], b[m]; k = (s[a] / (s[a] - s[b]))[:, None]; q = v[a] + k * (v[b] - v[a]) - c; q = q[np.linalg.norm(q, axis=1) < 0.11]; x = unit(np.cross(d, [0.3, 0, 1])); return ConvexHull(np.stack([q @ x, q @ np.cross(x, d)], 1)).area


def measured(v, F, j, at, want):
    """Makes the arm as thick as it should be at every place, without changing the shape of its cross section."""
    S, E = j[NAMES.index("arm")]; H = j[NAMES.index("forearm")][1]
    for _ in range(3):
        have = np.array([girth(v, F, *((S + t * (E - S), unit(E - S)) if t < 1 else (E + (t - 1) * (H - E), unit(H - E)))) * 1000 for t in at]); x, mid = places(v, j); k = PchipInterpolator([0, 0.18, *at, 2.12, 2.3], [1, 1 + 0.6 * (want[0] / have[0] - 1), *(want / have), 1, 1], extrapolate=False)(x.clip(0, 2.3)); v = mid + (v - mid) * k[:, None]
    return v


def rigid(a, b):
    """The turn and shift that lay points a on points b."""
    ca, cb = a.mean(0), b.mean(0); U, _, Vt = np.linalg.svd((a - ca).T @ (b - cb)); R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T; return R, cb - R @ ca


def nails_up(v, f, J, plain=None):
    """Where the back of each fingertip looks: carried over from the plain hand by the points of the last bone."""
    if plain is None: return HAND["nail_up"]
    out = []
    for i in range(1, 6): m = plain["weights"][:, NAMES.index(f"f{i}c")] > 0.9; R, _ = rigid(plain["points"][m], v[m]); d = unit(J[NAMES.index(f"f{i}c")][1] - J[NAMES.index(f"f{i}c")][0]); n = R @ plain["nail_up"][i - 1]; out.append(unit(n - d * (n @ d)))
    return np.array(out)


def make(who, plain=None):
    if who == "plain":
        h = Human(PLAIN)
    else:
        spec = json.loads((HERE.parent / f"{who}.json").read_text()); own = ALL[who]; spec["body"]["shapes"] = {**spec["body"].get("shapes", {}), **own.get("shapes", {})}; h = Human(spec["body"]); spec["toon"] = {**spec["toon"], "even": 0, "fingers_mm": 0}; toon.shape(h, Human(PLAIN), spec)
    ids, F, UV, W = cut(h); drawn = None
    if who != "plain":      # the arm that the clothes were made for: they grow by as much as the arm does (web/src/engine/limb.ts)
        spec = json.loads((HERE.parent / f"{who}.json").read_text()); old = Human(spec["body"]); toon.shape(old, Human(PLAIN), spec); drawn = old.V[ids]
    V, J = h.V[ids], joints(h); M, _ = skeleton(h); hand = M[IX["hand_r"]]
    if who == "plain":      # onto the hand that the held things were fitted with, whose sculpting and painting is written in its own axes
        key = lambda u: tuple(np.round(np.asarray(u, float) * 1e5).astype(int).tolist()); corner = {key(u): (f, k) for f, q in enumerate(HAND["uv0"]) for k, u in enumerate(q)}; pairs = [(F[f, k], HAND["faces"][corner[t][0], corner[t][1]]) for f, q in enumerate(UV) for k, u in enumerate(q) if (t := key(u)) in corner]; a, b = np.array(pairs).T; own = W[a][:, [NAMES.index("forearm")]].sum(1) < 0.3
        size = np.linalg.norm(HAND["points"][b[own]] - HAND["points"][b[own]].mean(0)) / np.linalg.norm(V[a[own]] - V[a[own]].mean(0)); R, t = rigid(V[a[own]] * size, HAND["points"][b[own]]); print("plain: size", round(float(size), 4), "left over mm", round(float(np.abs(V[a[own]] * size @ R.T + t - HAND["points"][b[own]]).max() * 1000), 3)); at = lambda p: p * size @ R.T + t
    else: at = lambda p: (p - hand[:3, 3]) @ hand[:3, :3]
    v, j = at(V), at(J)
    if who != "plain": v = measured(v, F, j, np.array(ALL["at"]), np.array(own["girth"]))
    out = dict(points=v, faces=F, uv0=UV, weights=W, joints=j, bones=np.array(NAMES), nail_up=nails_up(v, F, j, plain), body=ids)
    if who == "plain": out["elbow"] = unit(R @ M[IX["arm_r"]][:3, 2]); near = {int(i): int(k) for i, k in zip(a, b)}; q = np.array([near.get(i, -1) for i in range(len(v))]); keep = np.clip(1 - 3 * W[:, NAMES.index("forearm")] - 3 * W[:, 0] - 3 * W[:, 1:3].sum(1), 0, 1) * (q >= 0); out["points"] = v + (HAND["points"][q] - v) * keep[:, None]      # the hand itself is the very same
    if who != "plain": T = np.eye(4); T[:3, :3], T[:3, 3] = hand[:3, :3].T, -hand[:3, :3].T @ hand[:3, 3]; out["rig"] = np.array([T @ M[IX[b]] for b in RIG]); out["root"] = hand; out["drawn"] = at(drawn); print(who, "shoulder moved by", np.round((skeleton(old)[0][IX["arm_r"]][:3, 3] - M[IX["arm_r"]][:3, 3]) * 1000, 2).tolist(), "mm")
    OUT.mkdir(parents=True, exist_ok=True); np.savez(OUT / f"{who}.npz", **out); L = lambda b: round(float(np.linalg.norm(np.diff(j[NAMES.index(b)], axis=0))) * 1000); print(who, len(v), "points", len(F), "faces, bones in mm:", L("arm"), L("forearm"), "hand", round(float(v[:, 1].max()) * 1000)); return out


RIG = [f"{b}_r" for b in ("arm", "armtwist", "fore", "foretwist", "hand")] + [f"{n}{j}_r" for n in ("thumb", "index", "middle", "ring", "little") for j in (1, 2, 3)]      # the bones of the body that this arm hangs on
if __name__ == "__main__":
    plain = make("plain")
    for w in sys.argv[1:] or sorted(p.stem for p in HERE.parent.glob("person-?.json")): make(w, plain)
