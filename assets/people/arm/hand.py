"""One person's arm as something to pose: the hand kit's joint angles (assets/hand-open/handpose.py) on that person's own bones, with an elbow. Only numpy."""
import pathlib, sys
import numpy as np
from scipy.sparse import coo_matrix
ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT / "assets/hand-open")]; OUT = ROOT / "build/arms"
from handpose import about, rot, unit, quat, qmul, THINGS, rung, remote, can, dart, burger, edge      # noqa


def slab(low, high, r):
    """How far points are from a block with rounded edges."""
    a, b = np.array(low, float), np.array(high, float)
    def f(p): q = np.abs(p - (a + b) / 2) - (b - a) / 2 + r; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f
def stick(p): return np.maximum(np.hypot(p[:, 1], p[:, 2]) - 0.0115, np.abs(p[:, 0]) - 0.4)      # of a broom or another tool, along x
def foam(p): return np.maximum(np.hypot(p[:, 1], p[:, 2]) - 0.0190, np.abs(p[:, 0]) - 0.16)      # the thick grips of the walker, along x
# side: the right side of a carton or box. card: the right edge of a picture that stands. lift: the lower right corner of anything tall. snack: the right rim of a s'more.
THINGS.update(stick=stick, foam=foam, side=slab((-0.19, -0.043, -0.12), (0, 0.043, 0.18), 0.006), card=slab((-0.2, -0.010, -0.05), (0, 0.010, 0.2), 0.003), lift=slab((-0.3, -0.1, 0), (0, 0.1, 0.3), 0.004), snack=slab((-0.066, -0.033, -0.012), (0, 0.033, 0.012), 0.004), open=None)
DIGITS = ["thumb", "index", "middle", "ring", "little"]


def normals(p, f):
    n = np.zeros_like(p); c = np.cross(p[f[:, 2]] - p[f[:, 0]], p[f[:, 3]] - p[f[:, 1]])
    for k in range(4): n += np.stack([np.bincount(f[:, k], c[:, j], minlength=len(p)) for j in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)


def spread(v, faces, times, keep=None):
    """Averages values with their neighbors, over and over."""
    n = len(v); a = np.concatenate([faces.ravel(), np.roll(faces, -1, 1).ravel()]); b = np.concatenate([np.roll(faces, -1, 1).ravel(), faces.ravel()]); key = (n, len(faces), int(faces[-1].sum()))
    if key not in _near: m = coo_matrix((np.ones(len(a)), (a, b)), (n, n)).tocsr(); _near[key] = m.multiply(1 / np.maximum(np.asarray(m.sum(1)), 1)).tocsr()
    m = _near[key]; w = first = np.asarray(v, float).reshape(n, -1)
    for _ in range(times): q = m @ w; w = q if keep is None else q * (1 - keep) + first * keep
    return w.reshape(np.shape(v))
_near = {}


def mush(rest, posed, faces, rounds):
    """Spreads the bending over a wider stretch of skin and gives the lost volume back, as in the hand kit."""
    a, b = spread(rest, faces, rounds), spread(posed, faces, rounds); far = np.zeros(len(rest), int); far[faces.ravel()] = np.roll(faces, -1, 1).ravel()
    def frames(p): n = normals(p, faces); t = p[far] - p; t -= n * (t * n).sum(1, keepdims=True); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12); return np.stack([t, np.cross(n, t), n], 1)
    A, C = frames(a), frames(b); return b + np.einsum("nij,ni->nj", C, np.einsum("nij,nj->ni", A, rest - a))


class Arm:
    def __init__(self, who):
        d = self.d = np.load(OUT / f"{who}.npz"); self.who = who; self.names = [str(b) for b in d["bones"]]; self.B = {n: k for k, n in enumerate(self.names)}; self.V, self.F, self.W, self.J = d["points"].astype(float), d["faces"], d["weights"].astype(float), d["joints"]; self.N = normals(self.V, self.F)
        self.size = float(self.V[:, 1].max()) / 0.1822; self.rig = d["rig"] if "rig" in d else None; self.up = d["nail_up"]; self.frame = {}
        for i in range(1, 6): a, b = self.J[self.B[f"f{i}c"]]; t = unit(b - a); n = self.up[i - 1]; n = unit(n - t * (n @ t)); self.frame[i] = (t, n, np.cross(t, -n))

    def bones(self, pose):
        """Angles as in handpose.py. elbow: more bend than at rest, in degrees."""
        J, B, F, M = self.J, self.B, self.frame, {}; g = lambda k, n: list(pose.get(k, [0] * n)); r = np.asarray(g("turn", 3), float); a = np.linalg.norm(r); root = np.eye(4); root[:3, :3] = rot(r, a) if a > 1e-9 else np.eye(3); root[:3, 3] = g("at", 3); M["hand"] = root
        back, ulnar, roll = g("wrist", 3); w = J[B["hand"]][0]; Rw = rot((1, 0, 0), back) @ rot((0, 0, 1), -ulnar); M["forearm"] = root @ about(w, Rw.T @ rot((0, 1, 0), roll)); S, E = J[B["arm"]]; H = J[B["forearm"]][1]; axis = np.cross(E - S, H - E); up = M["forearm"] @ about(E, rot(axis, -pose.get("elbow", 0)))
        for n in ("shoulder", "arm", "armtwist"): M[n] = up
        cup = pose.get("cup", 0)
        for i, k in ((2, 0), (3, 0.1), (4, 0.5), (5, 1)): M[f"palm{i}"] = root @ about(J[B[f"palm{i}"]][0], rot((1, 0.0, 0), -cup * k) @ rot((0, 1, 0), cup * k * 0.8))
        for i in (2, 3, 4, 5):
            s, k, m, e = g(f"f{i}", 4); d, n, c = F[i]; q = [J[B[f"f{i}{x}"]][0] for x in "abc"]; M[f"f{i}a"] = M[f"palm{i}"] @ about(q[0], rot((0, 0, 1), -s) @ rot(c, k)); M[f"f{i}b"] = M[f"f{i}a"] @ about(q[1], rot(c, m)); M[f"f{i}c"] = M[f"f{i}b"] @ about(q[2], rot(c, e))
        k, out, tw, m, e = g("f1", 5); d, n, c = F[1]; q = [J[B[f"f1{x}"]][0] for x in "abc"]; along = unit(q[1] - q[0]); M["f1a"] = root @ about(q[0], rot((0, 0, 1), k) @ rot((0, 1, 0), out) @ rot(along, tw)); M["f1b"] = M["f1a"] @ about(q[1], rot(c, m)); M["f1c"] = M["f1b"] @ about(q[2], rot(c, e))
        return np.stack([M[b] for b in self.names])

    def skin(self, M, v, w, n=None):
        """Dual quaternion skinning, which does not pinch joints."""
        ref = quat(M[self.B["hand"]][:3, :3]); Q = np.array([quat(m[:3, :3]) for m in M]); Q *= np.where(Q @ ref < 0, -1, 1)[:, None]; D = 0.5 * np.stack([qmul(np.r_[0, m[:3, 3]], q) for m, q in zip(M, Q)]); q, d = w @ Q, w @ D; L = np.linalg.norm(q, axis=1, keepdims=True); q, d = q / L, d / L
        t = 2 * qmul(d, q * np.array([1, -1, -1, -1]))[:, 1:]; turn = lambda p: p + 2 * np.cross(q[:, 1:], np.cross(q[:, 1:], p) + q[:, :1] * p); return turn(v) + t if n is None else (turn(v) + t, turn(n))
