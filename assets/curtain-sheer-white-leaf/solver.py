"""A small cloth solver for bedding, in numpy: a sheet as an even grid of points that keep their distances (position based dynamics).
It is made for large sheets with thousands of small gathers: every edge has its own length, so a tuck is simply a place where the
cloth is shorter, and a full, loose place is one where it is longer. No chance is involved: the same input always gives the same folds."""
import numpy as np


def _solve(P, W, a, b, L, stiff, push=1.0):
    """Moves the two ends of every edge in one independent family toward their proper distance. push below 1: the cloth gives way when squeezed."""
    A, B, wa, wb = P[a], P[b], W[a][..., None], W[b][..., None]; d = B - A; n = np.sqrt((d * d).sum(-1, keepdims=True)) + 1e-9; L = L[..., None] if isinstance(L, np.ndarray) else L
    e = (n - L); e = np.where(e < 0, e * push, e); c = d * (stiff * e / (n * np.maximum(wa + wb, 1e-9))); P[a] = A + c * wa; P[b] = B - c * wb


def families(m, n):
    """Independent sets of edges: slices for one end, the other end, and the edge arrays they read."""
    def pair(du, dv):
        out = []; au, av = slice(0, n - du) if du >= 0 else slice(-du, n), slice(0, m - dv)
        for p in (0, 1):                                    # edges that do not share points: every other step along the direction
            if dv: r = np.arange(m - dv); r = r[(r // dv) % 2 == p]; c = np.arange(n - abs(du)) + max(0, -du); out.append((np.ix_(r, c), np.ix_(r + dv, c + du), np.ix_(r, c - max(0, -du))))
            else: c = np.arange(n - du); c = c[(c // du) % 2 == p]; r = np.arange(m); out.append((np.ix_(r, c), np.ix_(r, c + du), np.ix_(r, c)))
        return out
    return {"u": pair(1, 0), "v": pair(0, 1), "s": pair(1, 1), "t": pair(-1, 1), "uu": pair(2, 0), "vv": pair(0, 2)}


def settle(P, step, steps, iters=12, scale=None, hit=None, goal=None, hold=0.0, gravity=9.8, dt=1 / 60, drag=.03, bend=.12, shear=.35, push=1.0, fixed=None, each=None):
    """P[v][u] points, `step` apart when flat. scale: how much larger (or smaller) the cloth is at each point. hit(P, before) pushes points out of
    things. goal, hold: a shape the filling pulls it to, and how much of the way per step. bend: how stiff it is against folding, 0 to 1."""
    P = P.astype(np.float64).copy(); m, n = P.shape[:2]; V = np.zeros_like(P); W = np.ones((m, n)); F = families(m, n); s = np.ones((m, n)) if scale is None else scale
    if fixed is not None: W = np.where(fixed, 0., 1.)
    avg = lambda f: step * (s[f[0]] + s[f[1]]) / 2; L = {k: [avg(f) * {"s": 2 ** .5, "t": 2 ** .5, "uu": 2, "vv": 2}.get(k, 1) for f in fs] for k, fs in F.items()}
    hold = hold[..., None] if isinstance(hold, np.ndarray) else hold; g = np.array([0, 0, -gravity])
    for k in range(steps):
        before = P.copy(); V = V * (1 - drag) + g * dt * W[..., None]; V *= np.minimum(1, .02 / dt / np.maximum(np.linalg.norm(V, axis=-1, keepdims=True), 1e-9) * 1.0); P = P + V * dt
        if goal is not None: P += (goal - P) * hold
        for i in range(iters):
            for key, st in (("uu", bend), ("vv", bend), ("s", shear), ("t", shear), ("u", 1.), ("v", 1.)):
                for f, l in zip(F[key], L[key]): _solve(P, W, f[0], f[1], l, st, push if len(key) == 1 else 1.)
            if hit and i % 3 == 2: P = hit(P, before)
        if hit: P = hit(P, before)
        V = (P - before) / dt
        if each: each(k, P)
    return P


def rounded_block(lo, hi, r, grip=.5):
    """A solid block with round edges for the cloth to lie on. grip: how much it keeps the cloth from sliding, 0 to 1."""
    c, h = (np.array(lo) + hi) / 2, (np.array(hi) - lo) / 2 - r
    def hit(P, before):
        q = P - c; a = np.abs(q) - h; out = np.maximum(a, 0); d = np.sqrt((out * out).sum(-1)); inside = np.max(a, -1); dist = np.where(inside > 0, d, inside) - r; bad = dist < 0
        if not bad.any(): return P
        Q = q[bad]; A = a[bad]; O = out[bad]; D = d[bad][:, None]; sg = np.where(Q < 0, -1., 1.); k = np.argmax(A, -1); flat = np.zeros_like(Q); flat[np.arange(len(Q)), k] = 1
        N = np.where(D > 1e-6, O / np.maximum(D, 1e-9), flat) * sg; X = P[bad] - N * dist[bad][:, None]; m = X - before[bad]; m -= N * (m * N).sum(-1, keepdims=True); P[bad] = X - m * grip; return P
    return hit


def resample(Q, m, n):
    """The same sheet with m x n points, smoothly."""
    def cubic(A, size, axis):
        A = np.moveaxis(A, axis, 0); x = np.linspace(0, len(A) - 1, size); i = np.clip(np.floor(x).astype(int), 0, len(A) - 2); t = (x - i).reshape((-1,) + (1,) * (A.ndim - 1)); g = lambda k: A[np.clip(i + k, 0, len(A) - 1)]
        p0, p1, p2, p3 = g(-1), g(0), g(1), g(2); return np.moveaxis(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3), 0, axis)
    return cubic(cubic(Q, m, 0), n, 1)


def normals(P): N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); return N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)


def blur(A, times):
    for _ in range(times): B = np.pad(A, ((1, 1), (1, 1)) + ((0, 0),) * (A.ndim - 2), mode="edge"); A = (B[:-2, 1:-1] + B[2:, 1:-1] + B[1:-1, :-2] + B[1:-1, 2:] + 4 * B[1:-1, 1:-1]) / 8
    return A
