"""The cartoon style that all characters share: what makes a head, a face, and a figure drawn instead of real.

A person whose file has a "toon" part gets it. The numbers in STYLE are the style itself and the same for everybody; a person's own "toon" part may change
any of them, and adds what makes them that person. Nothing here is fitted to a photo: only broad things, such as a round face or wide-set eyes.

Everything is said on the plain body (skin.PLAIN), like the painting of the skin, so it lands in the right place on every body.
"""
import numpy as np
from scipy.spatial import cKDTree

STYLE = {
    "head": 1.36,            # how much larger the head is than in life. The body gets smaller for it, the height stays
    "neck": 0.86,            # how slim the neck is
    "eyes": 1.40,            # how much larger the eyes are than the head already makes them
    "eyes_apart_mm": 1.0, "eyes_deep_mm": 8.0, "eyes_down_mm": 1.0,
    "nose": 0.90, "nose_mm": 5.0,      # nose_mm: how far its round tip comes forward
    "eyes_tilt_mm": 0.0, "ears": 0.8,
               # how large the nose is
    "nose_wide": 0.95, "nostrils": 0.8,      # nostrils: how much of them is smoothed away
    "mouth": 0.92, "mouth_up_mm": 4.5, "smile_mm": 5.0, "lips_mm": 1.0,
    "lip_paint": 0.72,       # how much of the lips is painted, seen from the line between them
    "calm": 14,              # how often the face is smoothed: folds and small bones go, broad shapes stay
    "cheeks_mm": 3.5, "jaw": 1.02, "chin_mm": -3.0, "crown_mm": -1.0,
    "hands": 0.93, "fingers_mm": 0.5,
    # The figure. The body is built with its arms hanging, the way it stands most of the time, so shoulders and sleeves are not squeezed into balls when it does.
    "arm_out": 13, "arm_ahead": 1, "fore_out": 7, "fore_ahead": 15, "hand_in": 12,      # degrees from straight down, and how far the back of the hand turns to the front
    "slope_mm": 13, "narrow_mm": 9,       # how far the shoulders come down and in
    "arms": 0.92, "legs": 0.96, "even": 0.72,      # how thick arms and legs are, and how closely they follow one smooth taper instead of muscles and bones
    "plain": 26,             # how often the trunk is smoothed
    "iris": 0.58,            # the radius of the iris over that of the eyeball
    "pores": 0.12,           # how much of the fine bumps of the skin is left
    "folds": 0.90,           # how much of the small folds and mottling of the cloth is left
    "shade": 0.85,            # how dark the baked shade in the folds and hems of the cloth is
    "weave": 0.85,           # how much of the weave of the cloth is seen
}


LIDS = [*range(14742, 14766), 14767, 14768]      # points along the edges of the left lids


def style(spec): return {**STYLE, **spec["toon"]} if spec.get("toon") else None


def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def grow(V, factor, mask, about, k):
    """Makes a region larger or smaller around a place. factor: what happens to a small step inside it, for shapes that are added later."""
    s = 1 + mask[:, None] * (np.broadcast_to(np.asarray(k, float), 3) - 1); return about + (V - about) * s, factor * s


def head_mask(R):
    """1 on the head, 0 on the body. The border runs from under the chin up to the nape."""
    return smooth(-0.020, 0.034, R[:, 2] - (1.462 + 0.44 * (R[:, 1] + 0.12))) * (np.abs(R[:, 0]) < 0.12)


def shape(h, ref, spec):
    """Changes a finished Human in place."""
    s = style(spec); R = ref.V[:len(h.V)]; V = h.V.copy(); k = h.scale / 0.1; f = np.ones_like(V); mm = k / 1000; eyes = range(14598, 14670); body = [q for q, g in zip(h.faces, h.groups) if g == "body"]
    e0 = R[list(eyes)].mean(0); x, y, z = np.abs(R[:, 0]), R[:, 1], R[:, 2]; m = R * [0, 1, 1] + np.stack([x, 0 * x, 0 * x], -1); face = head_mask(R) * smooth(-0.045, -0.085, y); near = lambda c, r: np.exp(-(((m - c) / r) ** 2).sum(-1))
    nose = near([0, -0.150, 1.562], [0.021, 0.034, 0.024]); lips = near([0, -0.145, 1.5229], [0.034, 0.03, 0.0125]); rim = smooth(0.017, 0.013, np.linalg.norm((m - e0) * [1, 0.7, 1.25], axis=1))
    # Both halves of the face are made alike first. On a simple face, every small difference shows.
    head = np.flatnonzero(head_mask(R) > 0); d, other = cKDTree(R).query(R[head] * [-1, 1, 1]); ok = d < 1e-4; V[head[ok]] = (V[head[ok]] + V[other[ok]] * [-1, 1, 1]) / 2
    # Folds and small bones are smoothed away. The edges of the lids and the line between the lips stay.
    a = np.array([(q[i], q[(i + 1) % len(q)]) for q in body for i in range(len(q))]); many = np.maximum(np.bincount(a.ravel(), minlength=len(V)), 1)[:, None]; ear = smooth(0.070, 0.078, x) * head_mask(R); soft = np.clip(np.maximum(face * (1 - 0.92 * rim) * (1 - 0.97 * lips), 0.55 * ear), 0, 1)[:, None] * 0.6; on = np.isin(np.arange(len(V)), a.ravel())[:, None]
    def calm(V, soft, times):
        for _ in range(times): t = np.zeros_like(V); np.add.at(t, a[:, 0], V[a[:, 1]]); np.add.at(t, a[:, 1], V[a[:, 0]]); V = V + np.where(on, (t / many - V) * soft, 0)
        return V
    V = calm(V, soft, s["calm"]); V = calm(V, (near([0, -0.152, 1.549], [0.017, 0.03, 0.010]) * 0.6 * s["nostrils"])[:, None], 12)
    # Broad shapes of the face. Things around the eyes that belong to no skin, such as eyeballs and lashes, move with their place.
    side = np.sign(R[:, 0]); c = V[list(eyes)].mean(0); cheek = near([0.040, -0.112, 1.548], [0.024, 0.05, 0.021]); out = np.stack([side * 0.55, 0 * x - 0.80, 0 * x + 0.15], -1); V += out * (cheek * s["cheeks_mm"] * mm)[:, None]
    low = smooth(1.555, 1.478, z) * head_mask(R); V[:, 0] *= 1 - low * (1 - s["jaw"]); V[:, 2] -= smooth(1.515, 1.475, z) * face * s["chin_mm"] * mm; V[:, 2] += smooth(1.60, 1.70, z) * s["crown_mm"] * mm
    p = np.array([0, V[(nose > 0.9) & on[:, 0]][:, 1].max() + 0.004, V[(nose > 0.9) & on[:, 0]][:, 2].mean()]); V, f = grow(V, f, nose, p, [s["nose"] * s["nose_wide"], s["nose"], s["nose"]])
    V[:, 1] -= near([0, -0.158, 1.5585], [0.0125, 0.04, 0.0115]) * s["nose_mm"] * mm
    p = V[(lips > 0.8) & on[:, 0]].mean(0) * [0, 1, 1]; V, f = grow(V, f, near([0, -0.145, 1.5229], [0.036, 0.04, 0.017]), p, [s["mouth"], 1, s["mouth"]]); at = near([0, -0.145, 1.5229], [0.040, 0.04, 0.020]); V[:, 2] += at * (s["mouth_up_mm"] + s["smile_mm"] * (np.clip(x / 0.022, 0, 1.5) ** 2 - 0.4)) * mm; V[:, 1] -= near([0, -0.150, 1.5229], [0.017, 0.02, 0.010]) * s["lips_mm"] * mm
    # The eyes grow with their lids around the middle of each eyeball, so lids still close over them.
    d = np.linalg.norm((m - e0) * [1, 0.8, 1], axis=1); eye = smooth(0.0365, 0.0145, d) * (y < e0[1] + 0.024)
    for q in (1, -1): w = eye * (side == q); V, f = grow(V, f, w, c * [q, 1, 1], s["eyes"]); V += w[:, None] * [q * s["eyes_apart_mm"] * mm, s["eyes_deep_mm"] * mm, 0]; V[:, 2] += w * mm * (s["eyes_tilt_mm"] * np.clip((x - e0[0]) / 0.013, -1, 1) - s["eyes_down_mm"])
    ring = smooth(0.0150, 0.0185, d) * (y < -0.05) * (1 - lips) * face * (1 - 0.75 * nose); V = calm(V, (0.62 * ring)[:, None], 30); lid = cKDTree(R[LIDS]).query(m)[0]; under = smooth(0.0035, 0.0070, lid) * smooth(0.050, 0.036, d) * smooth(e0[2] - 0.0010, e0[2] - 0.0050, z) * (y < -0.05) * (1 - lips) * face * (1 - 0.9 * nose); V = calm(V, (0.7 * under)[:, None], 90)      # no bags under the eyes, no folds beside the mouth
    edge = np.abs(V[(ear > 0.02) & (ear < 0.2) & on[:, 0], 0]).mean(); V[:, 0] -= side * ear * np.maximum(np.abs(V[:, 0]) - edge, 0) * (1 - s["ears"])
    # The upper lids go around the eyeball when they close, so no part of them may be nearer to its middle than its surface.
    from rig import lids
    old, h.V, h.stretch = h.V, V, f; LW, _ = lids(h); h.V = old
    for q, (t, g) in enumerate(zip((1, -1), LW.T)): e = V[list(eyes)].mean(0) * [t, 1, 1]; R_ = np.linalg.norm(V[list(eyes)] - V[list(eyes)].mean(0), axis=1).mean(); a_ = V - e; far = np.linalg.norm(a_, axis=1); go = smooth(0.0, 0.12, g) * on[:, 0]; V = V + a_ / np.maximum(far, 1e-9)[:, None] * (np.maximum(R_ * 1.045 - far, 0) * go)[:, None]
    V = close_lips(close_lips(V, R, body), R, body)
    # Then the whole head, and the neck.
    top = head_mask(R); joint = h.joint("head") * [0, 1, 1]; neck = smooth(1.395, 1.44, z) * (1 - top) * (np.abs(R[:, 0]) < 0.10) * smooth(0.10, 0.07, x); mid = np.array([0, joint[1], 0]); V, f = grow(V, f, neck, mid, [s["neck"], s["neck"], 1]); V, f = grow(V, f, top, joint, s["head"])
    # Hands: simple, with rounder fingers. Then arms, shoulders, and legs.
    for q, t in ((1, "l"), (-1, "r")): wrist, tip = ref.joint(f"{t}-hand"), ref.joint(f"{t}-finger-3-4"); w = smooth(-0.02, 0.03, (R - wrist) @ (tip - wrist) / np.linalg.norm(tip - wrist)) * (np.linalg.norm(R - (wrist + tip) / 2, axis=1) < 0.16); V, f = grow(V, f, w, h.joint(f"{t}-hand"), s["hands"]); V += w[:, None] * normals(V, body) * s["fingers_mm"] * mm
    V = figure(h, V, R, s, body, calm, on)
    # Back to the height the person has.
    low_, high_ = V[h.body, 2].min(), V[h.body, 2].max(); n = (h.V[h.body, 2].max() - h.V[h.body, 2].min()) / (high_ - low_); V = (V - [0, 0, low_]) * n
    h.scale *= n; h.low = 0.0; h.V = V; h.V0 = np.stack([V[:, 0], V[:, 2], -V[:, 1]], -1) / h.scale; h.stretch = f


def turned(p, about, axis, angle):
    """Points turned around an axis, each by its own angle."""
    q = p - about; c, n = np.cos(angle)[:, None], np.sin(angle)[:, None]; return about + q * c + np.cross(axis, q) * n + axis * (q @ axis)[:, None] * (1 - c)


ARM = ([0.0, 0.25, 0.5, 0.8, 1.0, 1.2, 1.5, 1.8, 2.0], [54, 50, 46, 41, 39, 37.5, 33, 27.5, 25.5])      # how thick a drawn arm is, in millimeters on a body of plain size: 0 shoulder, 1 elbow, 2 wrist
THIGH = ([0.0, 0.2, 0.5, 0.8, 1.0, 1.25, 1.6, 1.85, 2.0], [92, 87, 74, 60, 54, 51, 43, 36, 34])            # and a leg: 0 hip, 1 knee, 2 ankle


def figure(h, V, R, s, body, calm, on):
    """Hangs the arms, slopes the shoulders, and gives arms and legs one even taper. The joints lie between the points, so the skeleton follows by itself."""
    from rig import IX, relax, weights
    W, _ = weights(); W = W[:len(V)]; skin = np.unique(np.concatenate([list(q) for q in body])); inner = ~np.isin(np.arange(len(V)), skin); W[inner] = W[skin][cKDTree(R[skin]).query(R[inner])[1]]; part = lambda *n: W[:, [IX[b] for b in n]].sum(1); k = h.scale
    fingers = [f"{n}{j}" for n in ("thumb", "index", "middle", "ring", "little") for j in (1, 2, 3)]; groups = {}
    for q, g in zip(h.faces, h.groups):
        if g.startswith("joint-"): groups.setdefault(g[6:], set()).update(q)
    J = lambda n: V[sorted(groups[n])].mean(0); unit = lambda v: v / np.linalg.norm(v); rad = np.radians
    for t, q in (("l", 1), ("r", -1)):
        low = part(*[f"{b}_{t}" for b in ("fore", "foretwist", "hand", *fingers)]); arm = low + part(f"arm_{t}", f"armtwist_{t}"); up = np.where(inner, arm, relax(arm[:, None], body, 7)[:, 0]); fore = np.where(inner, low, relax(low[:, None], body, 2)[:, 0]); down = lambda out, ahead: unit(np.array([q * np.tan(rad(out)), -np.tan(rad(ahead)), -1]))
        def swing(V, at, a, b, w): x = np.cross(a, b); return turned(V, at, unit(x), np.arctan2(np.linalg.norm(x), a @ b) * w)
        S, E, H = (J(f"{t}-{n}") for n in ("shoulder", "elbow", "hand")); V = swing(V, S, unit(E - S), down(s["arm_out"], s["arm_ahead"]), up); E, H = J(f"{t}-elbow"), J(f"{t}-hand"); V = swing(V, E, unit(H - E), down(s["fore_out"], s["fore_ahead"]), fore); E, H = J(f"{t}-elbow"), J(f"{t}-hand")
        # The palm turns to the thigh, bit by bit along the lower arm.
        a = unit(H - E); F = [J(f"{t}-finger-{n}-1") for n in (2, 5)]; back = np.cross(F[0] - H, F[1] - H) * q; back = unit(back - a * (back @ a)); goal = np.array([q * np.cos(rad(s["hand_in"])), -np.sin(rad(s["hand_in"])), 0]); goal = unit(goal - a * (goal @ a)); angle = np.arctan2(np.cross(back, goal) @ a, back @ goal); far = smooth(0.05, 0.95, (V - E) @ a / np.linalg.norm(H - E)); V = turned(V, E, a, angle * far * fore)
        V = V + np.stack([-q * s["narrow_mm"] * k / 100 * up, 0 * up, -s["slope_mm"] * k / 100 * up], -1); leg = relax(part(f"thigh_{t}", f"shin_{t}", f"foot_{t}")[:, None], body, 5)[:, 0]
        for (a, b, c), (at, thick), size, w, end in (((f"{t}-shoulder", f"{t}-elbow", f"{t}-hand"), ARM, s["arms"], up, 1.80), ((f"{t}-upper-leg", f"{t}-knee", f"{t}-ankle"), THIGH, s["legs"], leg, 1.72)):
            a, b, c = J(a), J(b), J(c); share = lambda a, b: np.clip(((V - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None]; u, v = share(a, b), share(b, c); p0, p1 = a + u * (b - a), b + v * (c - b); lower = np.linalg.norm(V - p1, axis=1) < np.linalg.norm(V - p0, axis=1); mid = np.where(lower[:, None], p1, p0); x = np.where(lower, 1 + v[:, 0], u[:, 0]); o = V - mid; r = np.linalg.norm(o, axis=1)
            want = np.interp(x, at, thick) * k / 100 * size; V = V + o * ((want / np.maximum(r, 1e-6) - 1) * s["even"] * smooth(0.10, 0.45, x) * smooth(2.0, end, x) * np.clip(w, 0, 1) * ~inner)[:, None]
    # The trunk and the tops of the shoulders lose their bones and muscles.
    m = k / 0.1; low, high = J("l-knee")[2], J("l-shoulder")[2] + 0.05 * m; top = smooth(high, high - 0.05 * m, V[:, 2]) * smooth(low, low + 0.2 * m, V[:, 2]); limb = part(*[f"{b}_{t}" for t in "lr" for b in ("fore", "foretwist", "hand", *fingers)]); return calm(V, (0.55 * top * (1 - np.clip(limb * 2, 0, 1)))[:, None], int(s["plain"]))


def close_lips(V, R, F):
    """Both lips come to the line halfway between them. On the plain body they touch, so points that lie opposite each other there belong together."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    near = (np.abs(R[:, 0]) < 0.034) & (R[:, 1] < -0.125) & (np.abs(R[:, 2] - 1.5229) < 0.020) & np.isin(np.arange(len(R)), np.concatenate([list(q) for q in F])); N = normals(R, F)
    up, low = (np.flatnonzero(near & (n > 0.35) & (np.abs(R[:, 2] - 1.5229) < 0.006)) for n in (-N[:, 2], N[:, 2])); up, low = up[R[up, 2] > 1.5195], low[R[low, 2] < 1.5265]
    d, i = cKDTree(R[low] * [1, 0.6, 1]).query(R[up] * [1, 0.6, 1]); d2, i2 = cKDTree(R[up] * [1, 0.6, 1]).query(R[low] * [1, 0.6, 1])
    A = np.concatenate([up[d < 0.003], up[i2[d2 < 0.003]]]); B = np.concatenate([low[i[d < 0.003]], low[d2 < 0.003]])
    a = np.array([(q[i], q[(i + 1) % len(q)]) for q in F for i in range(len(q)) if near[q[i]] and near[q[(i + 1) % len(q)]]]); G = coo_matrix((np.linalg.norm(R[a[:, 0]] - R[a[:, 1]], axis=1), (a[:, 0], a[:, 1])), (len(R), len(R))).tocsr()
    far = [dijkstra(G, directed=False, indices=np.unique(q), min_only=True) for q in (A, B)]; gap = V[A, 2] - V[B, 2]; out = V.copy(); print("lips:", len(A), "pairs, gap", np.round(np.percentile(gap, [0, 50, 100]) * 1000, 1), "mm")
    for mine, other, at, s in ((far[0], far[1], A, -1), (far[1], far[0], B, 1)):
        q = np.flatnonzero(near & (mine <= other) & (mine < 0.02)); w = np.exp(-(((R[q][:, None] - R[at]) * [1, 0.5, 0.5] / 0.0016) ** 2).sum(-1)) + 1e-12; step = (w * gap).sum(1) / w.sum(1); out[q, 2] += s * step * 0.5 * smooth(0.011, 0.0015, mine[q])
    return out



def normals(V, F):
    from shape import normals as fast
    return fast(V, F)
