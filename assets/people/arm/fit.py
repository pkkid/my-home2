"""Finds the joint angles that lay each person's own hand around a thing. Not part of the build: it was run once, and its numbers stand in grips.json.

    uv run -q --with numpy --with scipy python assets/people/arm/fit.py person-a:rung person-d:remote ...

How people hold these things, checked with photographs:
rung     Overhand. The palm lies on the near side and the top, the fingers close over the top and the far side, the thumb closes from below, on the side of the body's middle, and its tip comes to the forefinger.
         An upright bar is held the same way with the thumb on top.
remote   It lies in the fingers. The palm is under it and at its side, the thumb is on top over the buttons, the forefinger supports it from below, the others close around the far edge.
stick    Like rung, around something thinner. Brooms, wrenches, and brushes are held this way, with the thumb toward the upper end.
foam     Like rung, around the thick soft grip of the walker, closed tightly.
drink    The can stands in the hand: fingers around the far side, thumb around the near side, the little finger low.
edge     Something flat, like a plate: four fingers below it, the thumb on top near the rim.
side     A carton: the palm at its side, the thumb on the near face, the fingers on the far face.
card     A picture: the thumb in front, the fingers behind it.
lift     The lower corner of something tall or heavy: the fingers below it carry, the thumb lies up its side.
burger   The thumb below, the fingers on top.
snack    A s'more, held like a sandwich: the thumb below, forefinger and middle finger on top, the other two curl beside it.
dart     Between the pads of the thumb and two fingers. open: the hand at ease, not fitted to anything.
"""
import json, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from hand import *
HERE = pathlib.Path(__file__).resolve().parent; FILE = HERE / "grips.json"
NAMES = [("turn", 3), ("at", 3), ("wrist", 3), ("f1", 5), ("f2", 4), ("f3", 4), ("f4", 4), ("f5", 4), ("cup", 1)]
SOFT = dict(turn=[25] * 3, at=[0.03] * 3, wrist=[14, 10, 40], f1=[18, 18, 18, 20, 20], f2=[4, 25, 25, 15], f3=[3, 25, 25, 15], f4=[3, 25, 25, 15], f5=[4, 25, 25, 15], cup=[6])
LOW = dict(wrist=[-50, -20, -80], f1=[-30, -50, -45, -4, -8], f2=[-9, -10, 0, 0], f3=[-6, -10, 0, 0], f4=[-6, -10, 0, 0], f5=[-8, -10, 0, 0], cup=[0]); HIGH = dict(wrist=[60, 32, 80], f1=[50, 50, 45, 55, 75], f2=[7, 88, 102, 62], f3=[6, 88, 102, 62], f4=[7, 90, 102, 62], f5=[11, 92, 100, 62], cup=[16])
RADIUS = {1: 0.0091, 2: 0.0077, 3: 0.0079, 4: 0.0075, 5: 0.0065}
pack = lambda p: np.concatenate([np.atleast_1d(np.asarray(p[n], float)) for n, _ in NAMES])
def unpack(x):
    out, k = {}, 0
    for n, c in NAMES: out[n] = x[k:k + c].tolist() if c > 1 else float(x[k]); k += c
    return out
def basis(fingers, back): y = unit(np.array(fingers, float)); z = np.array(back, float); z = unit(z - y * (y @ z)); return Rotation.from_matrix(np.stack([np.cross(y, z), y, z], 1)).as_rotvec(degrees=True).tolist()


START = {
    "rung": dict(turn=basis((0, 0.75, 0.65), (0, -0.65, 0.75)), at=[0.0, -0.085, -0.026], wrist=[15, 5, 0], f1=[20, -20, 0, 25, 30], f2=[0, 48, 68, 36], f3=[0, 50, 70, 38], f4=[0, 52, 70, 38], f5=[0, 54, 66, 36], cup=8),
    "remote": dict(turn=basis((-0.6, 0.8, 0.0), (0.45, 0.1, -0.87)), at=[0.074, -0.105, -0.022], wrist=[5, 8, 0], f1=[0, -35, 0, 15, 15], f2=[0, 5, 25, 12], f3=[0, 14, 45, 22], f4=[0, 16, 48, 25], f5=[0, 18, 48, 25], cup=6)}
WRAP = {f"f{i}{x}": (-0.0006, w, 0.3) for i in (2, 3, 4, 5) for x, w in (("a", 0.5), ("b", 0.9), ("c", 1.1))}
GRIP = {"rung": (rung, {**WRAP, "f1c": (-0.0006, 1.4, 0.35), "f1b": (0.0005, 0.5, 0.3), "palm": (0.0, 0.7, 0.35)}),
        "remote": (remote, {**{f"f{i}c": (-0.0004, 0.9, 0.3) for i in (3, 4, 5)}, "f2c": (0, 0.5, 0.3), "f2b": (0, 0.6, 0.3), "f2a": (0, 0.5, 0.3), "f3a": (0, 0.5, 0.3), "f4a": (0, 0.4, 0.3), "f1c": (-0.0004, 1.2, 0.3), "palm": (0.0005, 0.5, 0.2)})}


KIT = json.loads((ROOT / "assets/hand-open/poses.json").read_text())
START |= {"stick": START["rung"], "foam": {**START["rung"], "f2": [0, 55, 62, 34], "f3": [0, 57, 64, 35], "f4": [0, 59, 64, 35], "f5": [0, 60, 60, 33], "at": [0.0, -0.080, -0.030]}, "drink": KIT["drink"], "burger": KIT["burger"], "dart": KIT["dart"], "edge": KIT["edge"],
          "side": {**KIT["drink"], "at": [0.022, -0.085, -0.015], "f2": [0, 25, 40, 22], "f3": [0, 28, 42, 23], "f4": [0, 30, 42, 23], "f5": [0, 30, 40, 22]},
          "card": dict(turn=basis((-0.75, 0.15, 0.65), (0.2, 1, 0.1)), at=[0.085, 0.030, -0.075], wrist=[20, 5, 0], f1=[0, -20, 0, 12, 15], f2=[0, 12, 18, 10], f3=[0, 14, 20, 11], f4=[0, 18, 24, 13], f5=[0, 22, 28, 15], cup=5),
          "lift": dict(turn=basis((-0.80, 0.60, 0.05), (0.05, 0.05, -1)), at=[0.070, -0.065, -0.022], wrist=[10, 5, 0], f1=[-15, 0, 0, 8, 8], f2=[0, 4, 10, 6], f3=[0, 5, 12, 7], f4=[0, 6, 14, 8], f5=[0, 8, 16, 9], cup=5),
          "snack": {**KIT["burger"], "at": [0.040, -0.062, -0.040], "f2": [2, 40, 30, 15], "f3": [0, 45, 32, 16], "f4": [0, 55, 60, 30], "f5": [0, 60, 65, 33]}}
PADS = {f"f{i}{x}": (-0.0004, w, 0.3) for i in (2, 3, 4) for x, w in (("b", 0.5), ("c", 1))}
GRIP |= {"stick": (stick, GRIP["rung"][1]), "foam": (foam, {**GRIP["rung"][1], **{f"f{i}a": (-0.0006, 1.3, 0.3) for i in (2, 3, 4, 5)}, "palm": (0.0, 1.4, 0.35)}), "drink": (can, {**{k: (-0.0006, w, s) for k, (_, w, s) in WRAP.items()}, "f1c": (-0.0008, 1.5, 0.35), "f1b": (0, 0.3, 0.2), "palm": (0.0, 0.7, 0.35)}),
         "burger": (burger, {**{f"f{i}{x}": (-0.0006, w, 0.3) for i in (2, 3, 4, 5) for x, w in (("b", 0.5), ("c", 1))}, "f1c": (-0.0006, 1.5, 0.35), "f1b": (0, 0.3, 0.2)}), "edge": (edge, {**PADS, "f5c": (0, 0.4, 0.3), "f1c": (-0.0004, 1.4, 0.3), "f1b": (0, 0.3, 0.2)}),
         "dart": (dart, {"f1c": (-0.0003, 1, 0.2), "f2c": (-0.0003, 1, 0.2), "f3c": (-0.0003, 1, 0.2)}), "side": (THINGS["side"], {**{f"f{i}c": (-0.0004, 1, 0.3) for i in (2, 3, 4, 5)}, "f1c": (-0.0004, 1.4, 0.3), "palm": (0.001, 0.5, 0.3)}),
         "card": (THINGS["card"], {**PADS, "f5c": (0, 0.6, 0.3), "f1c": (-0.0004, 1.4, 0.3)}), "lift": (THINGS["lift"], {**PADS, "f5c": (0, 0.6, 0.3), "f1c": (-0.0002, 1.2, 0.3)}), "snack": (THINGS["snack"], {"f1c": (-0.0004, 1.5, 0.3), "f2c": (-0.0004, 1.2, 0.3), "f3c": (-0.0004, 1.2, 0.3)})}


def aims(name, k, a, t, tip, J):
    """Where the lower arm comes from (a), and where the pads of the thumb (t) and the other fingers (tip) belong."""
    arm = lambda x, y, z, w: (a - unit(np.array([x, y, z], float))) * w
    if name == "drink": return np.r_[(unit(t[:2]) - unit(np.array([-0.35, -1]))) * 4, (t[2] - 0.066) * 60, arm(0.30, -0.85, -0.42, 5), (J[3][1][2] - 0.061) * 150]
    if name == "burger": top = np.array([tip[i] for i in (2, 3, 4, 5)]); return np.r_[arm(0.34, -0.80, -0.50, 2), np.maximum(0, t[2] - 0.004) * 300, np.minimum(0, top[:, 2] - 0.052) * 300, (top[1, 1] - 0.022) * 60]
    if name == "edge": low = np.array([tip[i] for i in (2, 3, 4)]); return np.r_[arm(0.36, -0.82, -0.44, 2), np.minimum(0, t[2] - 0.010) * 300, np.maximum(0, low[:, 2] + 0.010) * 300, (t[0] + 0.022) * 80, np.maximum(0, low[:, 0] + 0.03) * 100]
    if name == "side": far = np.array([tip[i] for i in (2, 3, 4, 5)]); return np.r_[arm(0.30, -0.85, -0.42, 4), np.maximum(0, t[1] + 0.042) * 300, np.minimum(0, far[:, 1] - 0.042) * 300, np.maximum(0, far[:, 0] + 0.008) * 100, (t[0] + 0.028 * k) * 80, (t[2] - far[1, 2]) * 30]
    if name == "card": back = np.array([tip[i] for i in (2, 3, 4, 5)]); return np.r_[arm(0.40, -0.66, -0.64, 3), np.maximum(0, t[1] + 0.009) * 300, np.minimum(0, back[:, 1] - 0.009) * 300, np.maximum(0, back[:3, 0] + 0.03) * 100, (t[0] + 0.024) * 80, (t[2] - 0.03) * 20]
    if name == "lift": low = np.array([tip[i] for i in (2, 3, 4, 5)]); return np.r_[arm(0.42, -0.80, -0.42, 3), np.maximum(0, low[:, 2] + 0.0) * 300, np.maximum(0, low[:3, 0] + 0.045) * 100, np.minimum(0, t[2] - 0.022) * 200, np.minimum(0, t[0]) * 300, t[1] * 20]
    if name == "snack": return np.r_[arm(0.36, -0.78, -0.50, 3), np.maximum(0, t[2] + 0.011) * 400, np.minimum(0, tip[2][2] - 0.011) * 400, np.minimum(0, tip[3][2] - 0.011) * 400, (t[:2] - [-0.022, 0.0]) * 90, (tip[2][:2] - [-0.024, 0.012]) * 70, (tip[3][:2] - [-0.024, -0.006]) * 70]
    return np.zeros(0)
NEEDLE = np.stack([0 * (_t := np.linspace(0.001, 0.119, 60)), -_t, 0 * _t], 1); THICK = -dart(NEEDLE)


def fit(job):
    who, name, seed = job
    if name == "open": k = Arm(who).size; return 0, who, name, {**{q: v for q, v in KIT["open"].items()}, "at": np.round(np.array(KIT["open"]["at"]) * k, 5).tolist()}, f"{who} open"
    A = Arm(who); V, W, B, J0, k = A.V, A.W, A.B, A.J, A.size; hand = V[:, 1] > -0.02 * k; V, W, N = V[hand], W[hand], A.N[hand]; thing, touch = GRIP[name]
    pad = {f"f{i}{x}": np.where((W[:, B[f"f{i}{x}"]] > 0.6) & (N @ A.frame[i][1] < -0.75))[0] for i in range(1, 6) for x in "abc"}; pad["palm"] = np.where((V[:, 1] > 0.035 * k) & (V[:, 1] < 0.098 * k) & (N[:, 2] < -0.75) & (V[:, 0] > -0.03 * k))[0]
    start = {q: list(np.array(v) * k) if q == "at" else v for q, v in START[name].items()}; R0 = Rotation.from_rotvec(start["turn"], degrees=True); start["turn"] = [0, 0, 0]; soft = pack({**SOFT, **({"turn": [12] * 3, "at": [0.015] * 3} if name == "remote" else {})}); x0 = pack(start); inf = np.full(3, 1e9); lo, hi = pack({"turn": -inf, "at": -inf, **LOW}), pack({"turn": inf, "at": inf, **HIGH})
    def pose(x): p = unpack(x); p["turn"] = (Rotation.from_rotvec(p["turn"], degrees=True) * R0).as_rotvec(degrees=True).tolist(); return p
    def cost(y, push):
        p = pose(x0 + y * soft); M = A.bones(p); v = A.skin(M, V, W); d = thing(v); r = [y * 0.4, np.minimum(0, d + 0.0010) * push]
        for part, (want, weight, share) in touch.items(): q = np.sort(d[pad[part]]); q = q[:max(2, int(len(q) * share))]; r.append(np.atleast_1d((q.mean() - want) * 400 * weight))
        J = {i: np.array([M[B[f"f{i}{x}"]] @ np.r_[J0[B[f"f{i}{x}"]][0], 1] for x in "abc"] + [M[B[f"f{i}c"]] @ np.r_[J0[B[f"f{i}c"]][1], 1]])[:, :3] for i in range(1, 6)}
        for a, b in ((2, 3), (3, 4), (4, 5), (1, 2), (1, 3)):      # fingers lie side by side and do not pass through each other
            line = lambda i, js, n: np.concatenate([np.linspace(J[i][q], J[i][q + 1], n) for q in js]); gap = np.linalg.norm(line(a, (1, 2), 5)[:, None] - line(b, (1, 2) if a != 1 else (0, 1, 2), 7)[None], axis=2).min(1) - (RADIUS[a] + RADIUS[b]) * k * 0.93; r.append(np.minimum(0, gap) * 500)
            if a != 1: r.append(np.maximum(0, gap - 0.0025 * k) * 90)
        for i in (2, 3, 4, 5): r.append(np.atleast_1d((p[f"f{i}"][3] - 0.55 * p[f"f{i}"][2]) / 12))
        for i in (3, 4): r.append(np.array([(p[f"f{i}"][q] - (p[f"f{i - 1}"][q] + p[f"f{i + 1}"][q]) / 2) / 14 for q in (1, 2)]))      # neighbors bend alike
        a = unit(M[B["forearm"]][:3, :3] @ np.array([0, -1.0, 0])); t = v[pad["f1c"]].mean(0)
        if name not in ("rung", "stick", "foam", "remote", "dart"): r.append(aims(name, k, a, t, {i: v[pad[f"f{i}c"]].mean(0) for i in (2, 3, 4, 5)}, J))
        if name == "dart":      # thumb on the near left, two fingers across from it, the pads flat on the barrel. It is so thin that the skin alone does not notice it going through a finger
            v, n = A.skin(M, V, W, N); D = np.linalg.norm(NEEDLE[:, None] - v[None], axis=2); c = np.argsort(D, axis=1)[:, :3]; r += [np.minimum(0, np.einsum("jkc,jkc->jk", NEEDLE[:, None] - v[c], n[c]).mean(1) - THICK + 0.0005) * 1500, (a - unit(np.array([0.32, -0.60, -0.70]))) * 4]
            for part, y_, u, flat in (("f1c", -0.060, (-0.95, 0, 0.3), 1), ("f2c", -0.052, (0.6, 0, 0.8), 1), ("f3c", -0.042, (0.5, 0, -0.85), 0.3)): u = unit(np.array(u, float)); c = pad[part][np.argsort(np.linalg.norm(V[pad[part]] - V[pad[part]].mean(0), axis=1))[:5]]; m = unit(n[c].mean(0)); r += [(v[c].mean(0) - np.array([0, y_, 0]) - u * 0.0032) * (300, 200, 300), (m + u) * 1.5 * flat]
        if name in ("rung", "stick", "foam"): r.append(np.r_[(unit(t[1:]) - unit(np.array([0.15, -1]))) * 3, (a - unit(np.array([0.12, -0.78, -0.62]))) * 3, (J[3][1][0] - 0.0) * 100, (t[0] - (J[2][3][0] - 0.013 * k)) * 60])
        if name == "foam": r += [(unit(v[pad[f"f{i}c"]].mean(0)[1:]) - unit(np.array([0.92, -0.39]))) * 2 for i in (2, 3, 4, 5)]      # the fingers come all the way around, as on something one pulls at
        if name == "remote": r.append(np.r_[(a - unit(np.array([0.28, -0.85, -0.42]))) * 5, (t[:2] - [0.001, 0.004]) * 120, (J[3][1][1] + 0.012) * 120, np.maximum(0, 0.0185 - t[2]) * 900])
        return np.concatenate(r)
    best = None; L, H = (lo - x0) / soft, (hi - x0) / soft; y = np.zeros(len(x0)) if not seed else np.random.default_rng(seed).normal(0, 0.6, len(x0))      # from several starting points, because the first valley is not always the lowest
    for push in (30, 120, 700): s = least_squares(cost, np.clip(y, L + 1e-6, H - 1e-6), bounds=(L, H), x_scale=1.0, diff_step=1e-3, max_nfev=120, args=(push,)); y = s.x
    p = pose(x0 + y * soft); d = thing(A.skin(A.bones(p), V, W)); text = [f"{who} {name}: cost {s.cost:.2f}, deepest {d.min() * 1000:.2f} mm"] + [f"   {q} {np.round(v, 3).tolist()}" for q, v in p.items()] + ["   touch " + str({q: round(float(np.sort(d[i])[:max(2, len(i) // 3)].mean() * 1000), 1) for q, i in pad.items() if len(i)})]; return s.cost, who, name, {q: np.round(v, 5).tolist() for q, v in p.items()}, "\n".join(text)


if __name__ == "__main__":
    out = json.loads(FILE.read_text()) if FILE.exists() else {}
    with ProcessPoolExecutor(20) as pool:
        got = {}
        for c, who, name, p, text in pool.map(fit, [(*q.split(":"), n) for q in sys.argv[1:] for n in range(6)]): got.setdefault((who, name), []).append((c, p, text))
        for (who, name), all_ in got.items(): c, p, text = min(all_, key=lambda q: q[0]); print("costs", [round(q[0], 1) for q in all_]); out.setdefault(who, {})[name] = p; print(text)
    FILE.write_text("{\n" + ",\n".join(f' "{w}": {{\n' + ",\n".join(f'  "{n}": {json.dumps(p)}' for n, p in sorted(g.items())) + "\n }" for w, g in sorted(out.items())) + "\n}\n")
