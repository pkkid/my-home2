"""Finds the joint angles that lay the hand around a thing. Not part of the build: it was run once, and its numbers stand in poses.json.

    uv run --with numpy --with scipy assets/hand-open/fit_pose.py drink remote dart
"""
import json, sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from handpose import *

V, W, F = BASE["points"].astype(float), BASE["weights"].astype(float), BASE["faces"]
N = np.zeros_like(V); fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
for k in range(4): np.add.at(N, F[:, k], fn)
N /= np.linalg.norm(N, axis=1, keepdims=True)
PAD = {f"f{i}{x}": np.where((W[:, B[f"f{i}{x}"]] > 0.6) & (N @ FRAME[i][1] < -0.8))[0] for i in range(1, 6) for x in "abc"}
PAD["palm"] = np.where((V[:, 1] > 0.035) & (V[:, 1] < 0.098) & (N[:, 2] < -0.75) & (V[:, 0] > -0.03))[0]
RADIUS = {1: (0.0095, 0.0088), 2: (0.0080, 0.0070), 3: (0.0082, 0.0072), 4: (0.0078, 0.0068), 5: (0.0068, 0.0060)}


NAMES = [("turn", 3), ("at", 3), ("wrist", 3), ("f1", 5), ("f2", 4), ("f3", 4), ("f4", 4), ("f5", 4), ("cup", 1)]
# how far each number may wander from its starting value before it costs something, and hard limits for the joints
SOFT = dict(turn=[25] * 3, at=[0.03] * 3, wrist=[25, 20, 40], f1=[25, 25, 25, 20, 20], f2=[8, 25, 25, 15], f3=[6, 25, 25, 15], f4=[7, 25, 25, 15], f5=[9, 25, 25, 15], cup=[8])
LOW = dict(wrist=[-60, -25, -80], f1=[-40, -50, -50, -6, -12], f2=[-22, -15, 0, 0], f3=[-14, -15, 0, 0], f4=[-14, -15, 0, 0], f5=[-14, -15, 0, 0], cup=[0])
HIGH = dict(wrist=[60, 35, 80], f1=[50, 50, 50, 55, 70], f2=[14, 80, 95, 60], f3=[14, 80, 95, 60], f4=[16, 85, 95, 60], f5=[25, 85, 95, 60], cup=[18])


def pack(p): return np.concatenate([np.atleast_1d(np.asarray(p[n], float)) for n, _ in NAMES])
def unpack(x):
    out, k = {}, 0
    for n, c in NAMES: out[n] = x[k:k + c].tolist() if c > 1 else float(x[k]); k += c
    return out


def fit(name, start, thing, touch, away=0.0012, extra=None, soft=None, clear=0, shake=0):
    """touch: part -> (wanted distance, weight, share of the pad that should touch)."""
    R0 = Rotation.from_rotvec(start["turn"], degrees=True); start = {**start, "turn": [0, 0, 0]}; soft = pack({**SOFT, **(soft or {})}); x0 = pack(start); inf = np.full(3, 1e9)
    lo, hi = pack({"turn": -inf, "at": -inf, **LOW}), pack({"turn": inf, "at": inf, **HIGH}); near = V[:, 1] > -0.02; free = near.copy(); free[np.concatenate([PAD[k] for k in ("f1c", "f2c", "f3c")])] = False
    def pose(x): p = unpack(x); p["turn"] = (Rotation.from_rotvec(p["turn"], degrees=True) * R0).as_rotvec(degrees=True).tolist(); return p
    def cost(y, push):
        x = x0 + y * soft; p = pose(x); M = bones(p); v = skin(M, V, W); d = thing(v); r = [y * 0.35]
        r.append(np.minimum(0, d[near] + away) * push)
        if clear: r.append(np.minimum(0, d[free] - clear) * push)
        for part, (want, weight, share) in touch.items():
            q = np.sort(d[PAD[part]]); q = q[:max(2, int(len(q) * share))]; r.append(np.atleast_1d((q.mean() - want) * 400 * weight))
        J = {i: [M[B[f"f{i}{x}"]] @ np.r_[JOINT[B[f"f{i}{x}"]][0], 1] for x in "abc"] + [M[B[f"f{i}c"]] @ np.r_[JOINT[B[f"f{i}c"]][1], 1]] for i in range(1, 6)}
        for a, b in ((2, 3), (3, 4), (4, 5), (1, 2), (1, 3)):      # fingers do not pass through each other
            A = np.concatenate([np.linspace(J[a][k], J[a][k + 1], 5) for k in (0 if a == 1 else 1, 2)])[:, :3]; C = np.concatenate([np.linspace(J[b][k], J[b][k + 1], 7) for k in ((1, 2) if a != 1 else (0, 1, 2))])[:, :3]
            gap = np.linalg.norm(A[:, None] - C[None], axis=2).min(1) - (RADIUS[a][0] + RADIUS[b][0]) * 0.93; r.append(np.minimum(0, gap) * 500)
            if a != 1: r.append(np.maximum(0, gap - 0.004)[4:] * 60)
        for i in (2, 3, 4, 5): r.append(np.atleast_1d((p[f"f{i}"][3] - 0.55 * p[f"f{i}"][2]) / 15))
        if extra: r.append(extra(p, M, v, J))
        return np.concatenate(r)
    y = np.zeros(len(x0)); L, H = (lo - x0) / soft, (hi - x0) / soft
    if shake: y = np.random.default_rng(shake).normal(0, 0.8, len(x0))
    for push in (60, 200, 700): s = least_squares(cost, np.clip(y, L + 1e-6, H - 1e-6), bounds=(L, H), diff_step=1e-3, max_nfev=30, args=(push,)); y = s.x
    p = pose(x0 + y * soft); M = bones(p); d = thing(skin(M, V, W))
    print(name, "cost", round(s.cost, 2), "deepest", round(d[near].min() * 1000, 2), "mm", *(["pierced", round(pierced(M).min() * 1000, 2)] if name == "dart" else [])); [print("  ", k, np.round(v, 3).tolist()) for k, v in p.items()]
    print("   touch", {k: round(np.sort(d[q])[:max(2, len(q) // 3)].mean() * 1000, 1) for k, q in PAD.items() if len(q)}); return p


def turn(x, y, z): return Rotation.from_matrix(np.stack([x, y, z], 1)).as_rotvec(degrees=True).tolist()
def basis(fingers, back):
    """Hand axes from where the fingers point and where the back of the hand looks."""
    y = unit(np.array(fingers, float)); z = np.array(back, float); z = unit(z - y * (y @ z)); return turn(np.cross(y, z), y, z)


import os
VAR = os.environ.get("VAR", "A")      # two ways to hold a dart; A is the one in poses.json
START = {
    "drink": dict(turn=basis((0, 1, 0.10), (1, -0.12, 0.05)), at=[0.054, -0.078, 0.047], wrist=[8, 12, 0], f1=[-5, -30, 0, 10, 15], f2=[-3, 25, 40, 22], f3=[0, 28, 42, 23], f4=[2, 32, 42, 23], f5=[5, 36, 40, 22], cup=6),
    "remote": dict(turn=basis((-0.6, 0.8, 0.0), (0.45, 0.1, -0.87)), at=[0.074, -0.105, -0.022], wrist=[0, 0, 0], f1=[0, -35, 0, 15, 15], f2=[-3, -8, 18, 9], f3=[0, 4, 45, 22], f4=[2, 6, 48, 25], f5=[5, 8, 48, 25], cup=6),
    "dart": dict(turn=basis((-0.3, 0.6, 0.7), (-0.5, -0.75, 0.4)) if VAR == "B" else basis((-0.3, 0.85, 0.4), (0.6, 0, 0.8)), at=[0.050, -0.105, -0.085] if VAR == "B" else [0.05, -0.12, -0.03], wrist=[0, 0, 0], f1=[-10, -30, 0, 15, 15], f2=[-3, 45, 35, 18], f3=[2, 50, 35, 18], f4=[4, 50, 45, 24], f5=[8, 45, 45, 24], cup=8),
    "burger": dict(turn=basis((-0.55, 0.55, 0.45), (0.65, 0.05, 0.75)), at=[0.105, -0.075, 0.020], wrist=[10, 5, 0], f1=[0, 10, 0, 10, 15], f2=[-3, 25, 35, 18], f3=[0, 28, 38, 20], f4=[2, 30, 38, 20], f5=[5, 30, 38, 20], cup=6),
    "edge": dict(turn=basis((-0.80, 0.60, 0.0), (0.05, 0.15, -1)), at=[0.080, -0.070, -0.030], wrist=[0, 5, 0], f1=[0, -25, 0, 12, 15], f2=[-3, 8, 15, 8], f3=[0, 12, 18, 10], f4=[2, 16, 20, 11], f5=[5, 20, 22, 12], cup=5),
}
START["rung"] = dict(turn=basis((0, 0.75, 0.65), (0, -0.65, 0.75)), at=[0.0, -0.085, -0.026], wrist=[10, 0, 0], f1=[10, -20, 0, 25, 30], f2=[-2, 48, 68, 36], f3=[0, 50, 70, 38], f4=[2, 52, 70, 38], f5=[4, 54, 66, 36], cup=8)
GRIP = {
    "rung": (rung, {**{f"f{i}{x}": (-0.0006, w, 0.3) for i in (2, 3, 4, 5) for x, w in (("a", 0.5), ("b", 0.8), ("c", 1))}, "f1c": (-0.0006, 1.2, 0.3), "palm": (0.0, 0.5, 0.3)}),
    "drink": (can, {**{f"f{i}{x}": (-0.0006, w, 0.3) for i in (2, 3, 4, 5) for x, w in (("a", 0.6), ("b", 0.8), ("c", 1))}, "f1c": (-0.0008, 1.5, 0.35), "f1b": (0.0, 0.3, 0.2), "palm": (0.0, 0.7, 0.35)}),
    "remote": (remote, {**{f"f{i}c": (-0.0004, 0.8, 0.3) for i in (3, 4, 5)}, "f2c": (0, 0.6, 0.3), "f2b": (0, 0.5, 0.3), "f2a": (0, 0.5, 0.3), "f3a": (0, 0.5, 0.3), "f4a": (0, 0.4, 0.3), "f1c": (-0.0004, 1.2, 0.3), "palm": (0.0005, 0.5, 0.2)}),
    "burger": (burger, {**{f"f{i}{x}": (-0.0008, w, 0.3) for i in (2, 3, 4, 5) for x, w in (("b", 0.5), ("c", 1))}, "f1c": (-0.0008, 1.5, 0.35), "f1b": (0.0, 0.3, 0.2)}),
    "edge": (edge, {**{f"f{i}{x}": (-0.0004, w, 0.3) for i in (2, 3, 4) for x, w in (("b", 0.5), ("c", 1))}, "f5c": (0, 0.4, 0.3), "f1c": (-0.0004, 1.4, 0.3), "f1b": (0.0, 0.3, 0.2)}),
    "dart": (dart, {"f1c": (-0.0003, 1, 0.2), "f2c": (-0.0003, 1, 0.2), "f3c": (-0.0003, 1, 0.2)}),
}


LINE = np.stack([0 * (t := np.linspace(0.001, 0.119, 60)), -t, 0 * t], 1); THICK = -dart(LINE)


def pierced(M):
    """How far every point along the middle of the dart stays outside the skin, less its radius. A dart is so thin that points on the skin alone do not notice it going through a finger."""
    v, n = skin(M, V, W, N); D = np.linalg.norm(LINE[:, None] - v[None], axis=2); k = np.argsort(D, axis=1)[:, :3]
    return np.einsum("jkc,jkc->jk", LINE[:, None] - v[k], n[k]).mean(1) - THICK


CONTACT = {"A": (("f1c", -0.060, (-0.95, 0, 0.3), 1), ("f2c", -0.052, (0.6, 0, 0.8), 1), ("f3c", -0.042, (0.5, 0, -0.85), 0.3)), "B": (("f1c", -0.057, (0.85, 0, 0.5), 1), ("f2c", -0.048, (-0.85, 0, -0.5), 1), ("f3c", -0.066, (-0.85, 0, -0.5), 1))}[VAR]


def aim(name):
    def forearm(M): return unit(M[B["forearm"]][:3, :3] @ np.array([0, -1.0, 0]))
    def extra(p, M, v, J):
        a = forearm(M)
        if name == "drink": t = v[PAD["f1c"]].mean(0); return np.r_[(unit(t[:2]) - unit(np.array([-0.35, -1]))) * 4, (t[2] - 0.066) * 60, (a - unit(np.array([0.30, -0.85, -0.42]))) * 5, (J[3][1][2] - 0.061) * 150]
        if name == "rung": t = v[PAD["f1c"]].mean(0); return np.r_[(unit(t[1:]) - unit(np.array([-0.25, -1]))) * 3, (a - unit(np.array([0.20, -0.72, -0.66]))) * 4, (J[3][1][0] - 0.0) * 100]
        if name == "remote": tip = v[PAD["f1c"]].mean(0); return np.r_[(a - unit(np.array([0.28, -0.85, -0.42]))) * 5, (tip[:2] - [0.001, 0.004]) * 120, (J[3][1][1] + 0.012) * 120, np.maximum(0, 0.0185 - tip[2]) * 900]
        if name == "burger": tip = v[PAD["f1c"]].mean(0); top = np.array([v[PAD[f"f{i}c"]].mean(0) for i in (2, 3, 4, 5)]); return np.r_[(a - unit(np.array([0.34, -0.80, -0.50]))) * 2, np.maximum(0, tip[2] - 0.004) * 300, np.minimum(0, top[:, 2] - 0.052) * 300, (top[1, 1] - 0.022) * 60]
        if name == "edge": tip = v[PAD["f1c"]].mean(0); low = np.array([v[PAD[f"f{i}c"]].mean(0) for i in (2, 3, 4)]); return np.r_[(a - unit(np.array([0.36, -0.82, -0.44]))) * 2, np.minimum(0, tip[2] - 0.010) * 300, np.maximum(0, low[:, 2] + 0.010) * 300, (tip[0] + 0.022) * 80, np.maximum(0, low[:, 0] + 0.03) * 100]
        # Dart: the thumb on the near left, index and middle finger across from it, all pads flat on the barrel
        out = [np.minimum(0, pierced(M) + 0.0005) * 1500, (a - unit(np.array([0.32, -0.60, -0.70]))) * 4]; turned = skin(M, V, W, N)[1]
        for k, y, u, flat in CONTACT:
            u = unit(np.array(u, float))
            q = PAD[k][np.argsort(np.linalg.norm(V[PAD[k]] - V[PAD[k]].mean(0), axis=1))[:5]]; at, n = v[q].mean(0), unit(turned[q].mean(0)); out += [(at - np.array([0, y, 0]) - u * 0.0032) * (300, 200, 300), (n + u) * 1.5 * flat]
        return np.concatenate(out)
    return extra


if __name__ == "__main__":
    SHAKE = int(sys.argv.pop()) if sys.argv[-1].isdigit() else 0      # another starting point, for hard cases
    f = HERE / "poses.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:]: thing, touch = GRIP[n]; out[n] = {k: np.round(v, 5).tolist() for k, v in fit(n, START[n], thing, touch, extra=aim(n), soft={"turn": [9] * 3, "at": [0.012] * 3} if n == "remote" else {"wrist": [20, 12, 20], "turn": [35] * 3, "at": [0.03] * 3} if n == "dart" else None, clear=0.0016 if n == "dart" else 0, shake=SHAKE).items()}
    f.write_text("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n")
