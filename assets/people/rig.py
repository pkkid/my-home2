"""The skeleton that all people share: 60 bones, and how much each one moves every point of the body.

Every bone has its y axis along the bone. On the spine and the head x is to the person's left and z to the front. On the legs z is to the
front as well. On the arms z is the side of the back of the hand. Because these axes come from the joints of each person, one turn of a bone means the
same pose for everybody, and all people can share their clips. Feet and toes lie flat, and the lids turn around the middle of the eye, x to the left, to blink.
"""
import re
import numpy as np
from body import WEIGHTS, EYE

FINGERS = ["thumb", "index", "middle", "ring", "little"]
_mid = {"hips": ["root", "pelvis.L", "pelvis.R", "spine05"], "spine": ["spine04", "spine03"], "chest": ["spine02", "breast.L", "breast.R"], "upchest": ["spine01"], "neck": ["neck01", "neck02"], "head": None}
_side = {"clavicle": ["clavicle", "shoulder01"], "arm": ["upperarm01"], "armtwist": ["upperarm02"], "fore": ["lowerarm01"], "foretwist": ["lowerarm02"], "hand": ["wrist"] + [f"metacarpal{i}" for i in range(1, 5)],
         **{f"{n}{j}": [f"finger{i + 1}-{j}"] for i, n in enumerate(FINGERS) for j in (1, 2, 3)}, "thigh": ["upperleg01", "upperleg02"], "shin": ["lowerleg01", "lowerleg02"], "foot": ["foot"], "toe": [f"toe{i}-{j}" for i in range(1, 6) for j in (1, 2, 3)]}
_parent = {"hips": None, "spine": "hips", "chest": "spine", "upchest": "chest", "neck": "upchest", "head": "neck", "eye": "head", "lid": "head", "clavicle": "upchest", "arm": "clavicle", "armtwist": "arm", "fore": "arm", "foretwist": "fore", "hand": "fore", "thigh": "hips", "shin": "thigh", "foot": "shin", "toe": "foot", **{f"{n}{j}": f"{n}{j - 1}" if j > 1 else "hand" for n in FINGERS for j in (1, 2, 3)}}
BONES = [*_mid, "eye_l", "eye_r", "lid_l", "lid_r"] + [f"{b}_{s}" for s in "lr" for b in _side]
PARENT = [-1 if _parent[b.rsplit("_", 1)[0]] is None else BONES.index(q if (q := _parent[b.rsplit("_", 1)[0]]) in BONES else f"{q}_{b[-1]}") for b in BONES]
IX = {b: i for i, b in enumerate(BONES)}


def weights():
    """For every point of the base mesh, its share of each bone."""
    W = np.zeros((20000, len(BONES))); used = set()
    def add(bone, names):
        for n in names:
            used.add(n)
            for i, x in WEIGHTS.get(n, []): W[i, IX[bone]] += x
    for b, n in _mid.items():
        if n: add(b, n)
    for s, t in (("l", ".L"), ("r", ".R")):
        for b, n in _side.items(): add(f"{b}_{s}", [q + t for q in n])
    add("head", [n for n in WEIGHTS if n not in used and n not in ("eye.L", "eye.R")]); add("eye_l", ["eye.L"]); add("eye_r", ["eye.R"])
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9), W.sum(1) > 0.01


def arms(points):
    """How much of the arm and hand is in the movement of these points of the base mesh, from 0 to 1."""
    if "arms" not in _known: W, _ = weights(); _known["arms"] = W[:, [i for b, i in IX.items() if b.split("_")[0].rstrip("123") in ("arm", "armtwist", "fore", "foretwist", "hand", *FINGERS)]].sum(1)
    return _known["arms"][points]
_known = {}


unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def frame(y, z):
    """Axes with y along the bone and z as close to the wanted side as possible, as columns."""
    y = unit(y); x = unit(np.cross(y, z)); return np.stack([x, y, np.cross(x, y)], -1)


def skeleton(h):
    """Where every bone is on this body: its start, its axes, and where it ends."""
    J = h.joint; head, tail, ax = {}, {}, {}; X, FRONT, UP = np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, 1.0]); mid = lambda p: p * [0, 1, 1]
    hipc = mid((J("l-upper-leg") + J("r-upper-leg")) / 2); s = [mid(J(f"spine-{i}")) for i in (4, 3, 2, 1)]; s.sort(key=lambda p: p[2]); neck, hd = mid(J("neck")), mid(J("head")); top = np.array([0, hd[1], h.V[h.body, 2].max()])
    chain = {"hips": hipc + [0, 0.012, 0.03], "spine": s[1], "chest": s[2], "upchest": s[3], "neck": neck, "head": hd}; names = list(chain)
    for i, n in enumerate(names): head[n] = chain[n]; tail[n] = chain[names[i + 1]] if i < 5 else top; ax[n] = frame(UP, FRONT)       # the spine is upright in all people, so that they stand alike
    for t in "lr":
        k = 1 if t == "l" else -1; j = lambda n: J(f"{t}-{n}")
        c = h.V[list(EYE)].mean(0) * [k, 1, 1]; head[f"eye_{t}"], tail[f"eye_{t}"], ax[f"eye_{t}"] = c, c + FRONT * 0.02, frame(UP, FRONT)
        for q in (head, tail, ax): q[f"lid_{t}"] = q[f"eye_{t}"]
        sh, el, wr = j("shoulder"), j("elbow"), j("hand"); knuckles = [j(f"finger-{f}-1") for f in range(2, 6)]; m = np.mean(knuckles, 0); back = unit(np.cross(knuckles[0] - wr, knuckles[3] - wr)) * k      # out of the back of the hand
        fold = unit(np.cross(el - sh, wr - el)); out = np.cross(fold, wr - sh); out = unit(out) * (1 if out @ np.array([0, 1, 0.3]) > 0 else -1)      # the side the elbow points to
        P = {"clavicle": (j("clavicle"), sh, UP), "arm": (sh, el, out), "armtwist": (sh * 0.45 + el * 0.55, el, out), "fore": (el, wr, out), "foretwist": (el * 0.45 + wr * 0.55, wr, out), "hand": (wr, m, back)}
        for f, n in enumerate(FINGERS):
            q = [j(f"finger-{f + 1}-{i}") for i in (1, 2, 3, 4)]; side = back if f else unit(np.cross(np.cross(q[1] - q[0], q[2] - q[1]), q[3] - q[0]))
            if f == 0 and side @ back < 0 and abs(side @ back) > 0.3: side = -side
            for i in range(3): P[f"{n}{i + 1}"] = (q[i], q[i + 1], side)
        hip, kn, an, ball = j("upper-leg"), j("knee"), j("ankle"), j("foot-1"); toe = j("toe-3-4") if f"joint-{t}-toe-3-4" in h.groups else j("foot-2"); ball = np.array([an[0] * 0.3 + ball[0] * 0.7, ball[1], ball[2]])
        P |= {"thigh": (hip, kn, FRONT), "shin": (kn, an, FRONT), "foot": (an, ball, UP), "toe": (ball, toe, UP)}
        P["foot"], P["toe"] = (an, an + (ball - an) * [1, 1, 0], UP), (ball, ball + (toe - ball) * [1, 1, 0], UP)
        for n, (a, b, side) in P.items(): head[f"{n}_{t}"], tail[f"{n}_{t}"], ax[f"{n}_{t}"] = a, b, frame(b - a, side)
    M = np.zeros((len(BONES), 4, 4)); M[:, 3, 3] = 1
    for i, b in enumerate(BONES): M[i, :3, :3], M[i, :3, 3] = ax[b], head[b]
    return M, np.array([tail[b] for b in BONES])


def lids(h):
    """How far each point of the upper lids goes along when the eyes close, from 0 to 1, for left and right, and the turn that closes them."""
    W, turn = np.zeros((len(h.V), 2)), 0
    wide = 0.03 if np.allclose(h.stretch, 1) else 2.07 * np.linalg.norm(h.V[list(EYE)] - h.V[list(EYE)].mean(0), axis=1).mean()      # how far around the eye the lid reaches
    for k, (s, name) in enumerate(((1, "eyeBlinkLeft"), (-1, "eyeBlinkRight"))):
        c = h.V[list(EYE)].mean(0) * [s, 1, 1]; a = h.V - c; b = a + h.shape(name); near = (np.linalg.norm(a, axis=1) < wide) & (np.linalg.norm(b - a, axis=1) > 1e-5); near[14598:14670 + 72] = False
        t = np.arctan2(b[:, 2], -b[:, 1]) - np.arctan2(a[:, 2], -a[:, 1]); t = np.where(near & (t < 0), -t, 0); m = np.sort(t[near])[-12:].mean(); W[:, k] = np.clip(t / m, 0, 1); turn = max(turn, m)
    if not np.allclose(h.stretch, 1):      # eyes that are drawn larger are open wider, and each part of the upper lid has its own way down to the lower one
        from body import along, rim
        e = rim(h, 1.26); c = h.V[list(EYE)].mean(0); r = np.linalg.norm(h.V[list(EYE)] - c, axis=1).mean(); t = np.linspace(0, 1, 41); lines = [along(e[k], t) - c for k in ("up", "low")]
        at = np.linspace(min(q[:, 0].min() for q in lines), min(q[:, 0].max() for q in lines), 61); up, low = (np.interp(at, q[:, 0], np.arctan2(q[:, 2], -q[:, 1])) for q in lines); way = np.maximum(up - low, 0) * 1.05; turn = way.max(); skin = np.zeros(len(h.V), bool); skin[h.body] = True
        for k, s in enumerate((1, -1)):      # the fold is narrower toward the nose, where the brow comes close
            a = h.V - c * [s, 1, 1]; x = a[:, 0] * s; angle = np.arctan2(a[:, 2], -a[:, 1]); above = angle - np.interp(x, at, up); far = np.linalg.norm(a, axis=1) / r; q = np.clip(1 - (above - 0.07) / np.interp(x, [-0.65 * r, -0.10 * r], [0.12, 0.32]), 0, 1); fade = np.clip((1.68 - far) / 0.24, 0, 1) * (a[:, 1] < 0.1 * r)
            W[:, k] = np.interp(x, np.append(at[0] - 0.16 * r, at), np.append(0, way), right=0) / turn * q * q * (3 - 2 * q) * fade * (skin | (np.abs(above) < 0.25)) * (angle > np.interp(x, at, (up + low) / 2))
            W[14598:14670 + 72, k] = 0
    return W, float(turn)


def relax(W, F, times, keep=0.5):
    """Lets the shares of neighboring points run into each other, so that cloth bends in wide curves."""
    n = len(W); a = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); cnt = np.bincount(np.concatenate([a[:, 0], a[:, 1]]), minlength=n)[:, None]
    for _ in range(times): s = np.zeros_like(W); np.add.at(s, a[:, 0], W[a[:, 1]]); np.add.at(s, a[:, 1], W[a[:, 0]]); W = keep * W + (1 - keep) * s / np.maximum(cnt, 1)
    return W


def four(W):
    """The four strongest bones for each point."""
    i = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, i, 1); w[w < 0.01] = 0; w /= np.maximum(w.sum(1, keepdims=True), 1e-9); i[w == 0] = 0; return i.astype(np.uint8), w.astype(np.float32)
