"""The hand's skeleton: turns joint angles into a posed hand. Plain numpy, so that the pose fitter (fit_pose.py) and Blender use the same code.

Rest frame, in meters: origin in the middle of the wrist, +y toward the middle knuckle, +z out of the back of the hand, thumb toward -x.
"""
import pathlib
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
BASE = np.load(HERE / "hand-base.npz")
BONES = [str(b) for b in BASE["bones"]]
B = {n: k for k, n in enumerate(BONES)}
JOINT = BASE["joints"]                                      # bone -> (head, tail)
PARENT = {"forearm": "hand", "hand": None, **{f"palm{i}": "hand" for i in (2, 3, 4, 5)}, "f1a": "hand", "f1b": "f1a", "f1c": "f1b"}
for i in (2, 3, 4, 5): PARENT |= {f"f{i}a": f"palm{i}", f"f{i}b": f"f{i}a", f"f{i}c": f"f{i}b"}
unit = lambda a: a / np.linalg.norm(a)


def rot(axis, deg):
    a = np.radians(deg); x, y, z = unit(np.asarray(axis, float)); c, s = np.cos(a), np.sin(a); C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def frame(i):
    """Of a finger at rest: along the last bone, out of the nail, and the axis that curls it toward the palm."""
    d = unit(JOINT[B[f"f{i}c"]][1] - JOINT[B[f"f{i}c"]][0]); n = BASE["nail_up"][i - 1]; n = unit(n - d * (n @ d)); return d, n, np.cross(d, -n)


FRAME = {i: frame(i) for i in range(1, 6)}


def about(pivot, R):
    m = np.eye(4); m[:3, :3] = R; m[:3, 3] = pivot - R @ pivot; return m


def bones(pose):
    """pose: root = rotation vector in degrees and place of the wrist; wrist = [bend back, toward the little finger, roll];
    f2..f5 = [spread toward the little finger, knuckle, middle joint, last joint]; f1 = [curl, away from the palm, roll, knuckle, last joint]; cup = degrees."""
    M = {}; g = lambda k, n: list(pose.get(k, [0] * n)); r = np.asarray(g("turn", 3), float); a = np.linalg.norm(r)
    root = np.eye(4); root[:3, :3] = rot(r, a) if a > 1e-9 else np.eye(3); root[:3, 3] = g("at", 3); M["hand"] = root
    back, ulnar, roll = g("wrist", 3); w = JOINT[B["hand"]][0]; Rw = rot((1, 0, 0), back) @ rot((0, 0, 1), -ulnar)
    M["forearm"] = root @ about(w, Rw.T @ rot((0, 1, 0), roll))
    cup = pose.get("cup", 0)
    for i, k in ((2, 0), (3, 0.1), (4, 0.5), (5, 1)): M[f"palm{i}"] = root @ about(JOINT[B[f"palm{i}"]][0], rot((1, 0.0, 0), -cup * k) @ rot((0, 1, 0), cup * k * 0.8))
    for i in (2, 3, 4, 5):
        s, k, m, e = g(f"f{i}", 4); d, n, c = FRAME[i]; J = [JOINT[B[f"f{i}{x}"]][0] for x in "abc"]
        M[f"f{i}a"] = M[f"palm{i}"] @ about(J[0], rot((0, 0, 1), -s) @ rot(c, k)); M[f"f{i}b"] = M[f"f{i}a"] @ about(J[1], rot(c, m)); M[f"f{i}c"] = M[f"f{i}b"] @ about(J[2], rot(c, e))
    k, out, tw, m, e = g("f1", 5); d, n, c = FRAME[1]; J = [JOINT[B[f"f1{x}"]][0] for x in "abc"]; along = unit(J[1] - J[0])
    M["f1a"] = root @ about(J[0], rot((0, 0, 1), k) @ rot((0, 1, 0), out) @ rot(along, tw)); M["f1b"] = M["f1a"] @ about(J[1], rot(c, m)); M["f1c"] = M["f1b"] @ about(J[2], rot(c, e))
    return np.stack([M[b] for b in BONES])


def quat(R):
    q = np.empty(4); t = np.trace(R)
    if t > 0: s = np.sqrt(t + 1) * 2; q[:] = [s / 4, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(1 + R[i, i] - R[j, j] - R[k, k]) * 2
        q[0] = (R[k, j] - R[j, k]) / s; q[1 + i] = s / 4; q[1 + j] = (R[j, i] + R[i, j]) / s; q[1 + k] = (R[k, i] + R[i, k]) / s
    return q / np.linalg.norm(q)


def qmul(a, b):
    w, x, y, z = a.T if a.ndim > 1 else a; W, X, Y, Z = b.T if b.ndim > 1 else b
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)


def skin(M, v, w, normals=None):
    """Dual quaternion skinning, which does not pinch joints like plain blending does. The part around the wrist is measured from the hand, so it is stable for any root."""
    ref = quat(M[B["hand"]][:3, :3]); Q = np.array([quat(m[:3, :3]) for m in M]); Q *= np.where(Q @ ref < 0, -1, 1)[:, None]
    D = 0.5 * np.stack([qmul(np.r_[0, m[:3, 3]], q) for m, q in zip(M, Q)]); q, d = w @ Q, w @ D; L = np.linalg.norm(q, axis=1, keepdims=True); q, d = q / L, d / L
    conj = lambda a: a * np.array([1, -1, -1, -1]); t = 2 * qmul(d, conj(q))[:, 1:]
    turn = lambda p: p + 2 * np.cross(q[:, 1:], np.cross(q[:, 1:], p) + q[:, :1] * p)
    return (turn(v) + t) if normals is None else (turn(v) + t, turn(normals))


# How far points are from the things a hand holds, in the axes of each thing. Negative is inside.
def can(p):
    r = np.hypot(p[:, 0], p[:, 1]) - 0.0331; z = np.maximum(-p[:, 2], p[:, 2] - 0.122); return np.maximum(r, z)


def remote(p, r=0.0045):
    q = np.abs(p - [0, 0, 0.0095]) - np.array([0.0225, 0.085, 0.0100]) + r; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def dart(p):
    y = -p[:, 1]; r = np.interp(y, [0, 0.003, 0.012, 0.031, 0.034, 0.055, 0.075, 0.083, 0.108, 0.1085, 0.1200, 0.1500, 0.1501], [0.0001, 0.0007, 0.0012, 0.0012, 0.0031, 0.0037, 0.0033, 0.0026, 0.0025, 0.004, 0.0180, 0.0180, 0.001])
    return np.maximum(np.hypot(p[:, 0], p[:, 2]) - r, np.maximum(y - 0.15, -y))


def burger(p, r=0.012):
    a, z = np.hypot(p[:, 0], p[:, 1]) - 0.050 + r, np.abs(p[:, 2] - 0.030) - 0.030 + r; return np.hypot(np.maximum(a, 0), np.maximum(z, 0)) + np.minimum(np.maximum(a, z), 0) - r


def edge(p, r=0.004):
    """The right edge of something flat, 24 mm thick: a tray, a pack of cheese, a s'more."""
    q = np.abs(p - [-0.15, 0, 0]) - np.array([0.15, 0.15, 0.012]) + r; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def rung(p): return np.maximum(np.hypot(p[:, 1], p[:, 2]) - 0.0163, np.abs(p[:, 0]) - 0.16)      # of the ladder, along x


THINGS = {"drink": can, "remote": remote, "dart": dart, "burger": burger, "edge": edge, "rung": rung}
