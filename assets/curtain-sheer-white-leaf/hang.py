"""Hangs the sheer cloth: gathered on a rod, pulled together by a cord at 0.79 m, touching itself, the wall, and the floor but passing through nothing.
Writes surface.npz (left panel) and surface-right.npz, which the two assets read. The same input always gives the same folds.
Run: pipeline/capped.sh 3 uv run -q --with numpy --with scipy assets/curtain-sheer-white-leaf/hang.py [left] [right]"""
import pathlib, sys, time
import numpy as np
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from solver import settle, blur
FLAT, ROD, TIE, STEP, HEAD = .98, 2.070, .79, .0112, 2.036          # flat width, rod, cord, grid, underside of the pocket


def start(seed):
    """Gathered at the top: many small folds of uneven width that run straight down and merge."""
    rng = np.random.default_rng(seed); n, m = round(FLAT / STEP) + 1, round((HEAD + .012) / STEP) + 1; u = np.linspace(0, 1, n); z = np.linspace(-.012, HEAD, m)
    w = np.abs(np.interp(u, np.linspace(0, 1, 15), rng.uniform(.55, 1.5, 15))); f = np.cumsum(w); f = f / f[-1] * 13; g = np.cumsum(np.interp(u, np.linspace(0, 1, 9), rng.uniform(.6, 1.4, 9))); g = g / g[-1] * 7
    x = -.169 + .338 * u; top = .0095 * np.interp(u, np.linspace(0, 1, 12), rng.uniform(.6, 1.25, 12)) * np.sin(2 * np.pi * f); low = .024 * np.interp(u, np.linspace(0, 1, 9), rng.uniform(.6, 1.2, 9)) * np.sin(2 * np.pi * g + 1)
    t = np.clip((HEAD - z) / .5, 0, 1)[:, None]; t = t * t * (3 - 2 * t); y = top * (1 - t) + (low + .25 * top) * t; return np.dstack([np.broadcast_to(x, (m, n)), y, np.broadcast_to(z[:, None], (m, n))]).copy()


def apart(P, near=.0062, rounds=2):
    """Cloth that comes too close to another part of itself is pushed apart."""
    m, n = P.shape[:2]
    for _ in range(rounds):
        Q = P.reshape(-1, 3); q = cKDTree(Q).query_pairs(near, output_type="ndarray")
        if not len(q): return P
        a, b = q.T; far = np.maximum(np.abs(a // n - b // n), np.abs(a % n - b % n)) > 2; a, b = a[far], b[far]; d = Q[b] - Q[a]; l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; c = d / l * (near - l) * .25; D = np.zeros_like(Q); np.add.at(D, a, -c); np.add.at(D, b, c); k = np.zeros(len(Q)); np.add.at(k, a, 1); np.add.at(k, b, 1); P = P + (D / np.maximum(np.sqrt(k), 1)[:, None]).reshape(m, n, 3)
    return P


def hang(seed):
    P = start(seed); m, n = P.shape[:2]; pin = np.zeros((m, n), bool); pin[-1] = True; rest = np.linspace(-.012, HEAD, m); belt = np.abs(rest - TIE - .012) < .013; state = {"a": .19, "b": .045, "cx": 0.}
    far = (np.arange(m - 1, -1, -1) * STEP)[:, None]                                # no point hangs lower than its thread is long
    def hit(P, before):
        P = apart(P, rounds=1); d = P - P[-1:]; l = np.linalg.norm(d, axis=2); P = P[-1:] + d * np.where(l > far, far / np.maximum(l, 1e-9), 1)[..., None]; P[..., 1] = np.minimum(P[..., 1], .060); low = P[..., 2] < .0015; P[..., 2] = np.maximum(P[..., 2], .0015); P[low, :2] = before[low, :2] + (P[low, :2] - before[low, :2]) * .5
        B = P[belt]; x, y = (B[..., 0] - state["cx"]) / state["a"], (B[..., 1] - .004) / state["b"]; r = np.sqrt(x * x + y * y); s = np.where(r > 1, 1 / np.maximum(r, 1e-9), 1); B[..., 0], B[..., 1] = state["cx"] + x * s * state["a"], .004 + y * s * state["b"]
        if state["a"] < .1: B[..., 2] += (TIE + (rest[belt] - TIE - .012)[:, None] - B[..., 2]) * .3
        P[belt] = B; return P
    kw = dict(iters=9, gravity=4.0, hit=hit, fixed=pin, bend=.05, shear=.22, dt=1 / 60, push=1.0)
    t = time.time(); P = settle(P, STEP, 60, drag=.05, **kw); print("free", round(time.time() - t), flush=True)
    for k in range(26): q = (k + 1) / 26; q = q * q * (3 - 2 * q); state.update(a=.19 + (.056 - .19) * q, b=.045 + (.031 - .045) * q, cx=-.092 * q); P = settle(P, STEP, 5, drag=.06, **kw)
    print("tied", round(time.time() - t), flush=True); P = settle(P, STEP, 90, drag=.05, **kw); P = settle(P, STEP, 30, drag=.25, **kw); print("still", round(time.time() - t), np.ptp(P, (0, 1)), flush=True); return P


for name, seed, out in (("left", 4, "surface"), ("right", 9, "surface-right")):
    if len(sys.argv) < 2 or name in sys.argv[1:]: np.savez_compressed(HERE / f"{out}.npz", P=blur(hang(seed), 3).astype(np.float32), flat=FLAT, step=STEP)
