"""One sheer panel on a rod pocket, tied back with a thin cord. How the cloth hangs comes from hang.py (surface.npz); this adds the pocket on the rod, the ruffle
above it, the hem, the thickness, and the cord. side=1: the straight edge is on the left as seen from the room; -1: on the right.
Closed, the same points hang straight down over half of the window, and the cord dangles loose at the outer edge."""
import math, pathlib
import numpy as np
from bl.common import *
from bl.covers import Two, folds
from solver import resample
HERE = pathlib.Path(__file__).resolve().parent
CLOTH, TIE, ROD, RAD, H, WIDE = "fabric-sheer-leaf", .79, 2.070, .0125, 2.10, .86           # heights of cord and rod, the rod's radius, top of the ruffle, width when closed


def curve(points, per=6):
    p = np.array(points, float); n = (len(p) - 1) * per + 1; t = np.linspace(0, len(p) - 1, n); i = np.clip(t.astype(int), 0, len(p) - 2); u = (t - i)[:, None]; g = lambda k: p[np.clip(i + k, 0, len(p) - 1)]
    return .5 * (2 * g(0) + (g(1) - g(-1)) * u + (2 * g(-1) - 5 * g(0) + 4 * g(1) - g(2)) * u ** 2 + (3 * g(0) - g(-1) - 3 * g(1) + g(2)) * u ** 3)


def panel(side=1, seed=4, file="surface.npz"):
    d = np.load(HERE / file); Q, flat, step = d["P"].astype(float), float(d["flat"]), float(d["step"]); m0 = len(Q); n = 81; rest = np.linspace(-.012, -.012 + (m0 - 1) * step, m0)
    want = np.concatenate([np.linspace(0, .70, 10), np.linspace(.70, .90, 11)[1:], np.linspace(.90, 1.75, 12)[1:], np.linspace(1.75, rest[-1], 7)[1:]]); want = (want - want[0]) / (want[-1] - want[0]) * (rest[-1] - rest[0]) + rest[0]
    fine = resample(Q, 4 * m0 - 3, n); i = np.interp(want, np.linspace(rest[0], rest[-1], len(fine)), np.arange(len(fine))); a = np.floor(i).astype(int).clip(0, len(fine) - 2); P = fine[a] + (i - a)[:, None, None] * (fine[a + 1] - fine[a]); u = np.linspace(0, 1, n); top = P[-1].copy()
    zs = np.array([ROD - .026, ROD - .018, ROD - .009, ROD, ROD + .009, ROD + .017, ROD + .021, ROD + .026, H]); bulge = np.sqrt(np.clip(1 - ((zs - ROD) / .027) ** 2, 0, 1))
    def pocket(top):
        """The cloth in front of the rod with the ruffle above it, and the cloth behind the rod."""
        wave = top[:, 1]; front = np.dstack([np.broadcast_to(top[:, 0], (9, n)) + (zs[:, None] > ROD + .022) * .0012 * np.sin(2 * np.pi * 6 * u + 1), wave * .75 * np.where(zs > ROD + .022, 1.15, .85 - .25 * bulge)[:, None] - bulge[:, None] * (RAD + .0068), np.broadcast_to(zs[:, None], (9, n))]).copy()
        front[-1, :, 2] -= .0022 * (1 + np.sin(2 * np.pi * 7.3 * u + 2 * np.sin(9 * u))); r = slice(0, 7); back = front[r].copy(); back[..., 1] = wave * (.85 - .25 * bulge[r])[:, None] * .75 + bulge[r][:, None] * (RAD + .0068) + .0014; return front, back
    # ---- closed: the outer edge stays where it is, and the cloth reaches to the middle of the window
    tall = P[-1, 0, 2]; shut = folds(WIDE, 8, np.random.default_rng(seed + 30), .030, tall, per=10, loose=.8, ts=((tall - P[::-1, :, 2].mean(1)) / (tall - .004)).clip(0, 1)); shut[..., 0] += WIDE / 2 - .172
    if len(shut) != len(P): raise ValueError("both poses need the same rows")
    K = np.array([1, 1, 1]) if side > 0 else np.array([-1, 1, 1]); (f0, b0), (f1, b1) = pocket(P[-1]), pocket(shut[-1]); rz = np.concatenate([want, zs - ROD + .034 + want[-1]]); su, sv = material_spec(CLOTH)["size_m"]; C = Two()
    turn = lambda q: q if side > 0 else q[:, ::-1]; uv = np.dstack(np.meshgrid(u * flat + .13 * seed, rz + .21 * seed)) / (su, sv); C.cloth(turn(np.concatenate([P, f0]) * K), turn(np.concatenate([shut, f1]) * K), turn(uv), .0008)
    C.cloth(turn(b0 * K), turn(b1 * K), turn(np.dstack(np.meshgrid(u * flat, zs[:7])) / (su, sv)), .0007); C.done("cloth", CLOTH)
    # ---- the cord: twice around the bundle, a knot at the outer edge, two loose ends. Closed, it hangs from its hook at the wall
    row = fine[np.abs(fine[..., 2] - TIE) < .006]; x0, x1 = row[:, 0].min(), row[:, 0].max(); y0, y1 = row[:, 1].min(), row[:, 1].max(); cx, cy, a, b = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + .0012, (y1 - y0) / 2 + .0012; t = np.linspace(0, 1, 65) * 4 * np.pi + np.pi
    ring = np.stack([cx + a * np.cos(t), cy + b * np.sin(t), TIE + .0035 * np.sin(t + .6) + .0030 * (t - 3 * np.pi) / (2 * np.pi)], 1); k = np.array((cx - a - .0015, cy - .006, TIE)); hook = np.array((-.186, .030, TIE)); s = t - np.pi
    loose = hook + np.stack([.016 * np.sin(s) - .004 * (s > 2 * np.pi) * (1 - np.cos(s)), .002 * np.sin(s * 2), -(.062 + .012 * (s > 2 * np.pi)) * (1 - np.cos(s))], 1); T = Two(); T.tube(ring * K, loose * K, .0017)
    knot = np.array(((2, 5, 3), (-3, 3, 5), (-5, -2, 1), (-1, -5, -3), (3, -2, -4), (0, 3, -2), (-4, 2, 2), (-3, -4, 3), (2, -3, 1))) * .001; T.tube(curve(k + knot, 5) * K, curve(hook + knot, 5) * K, .0019)
    for pts in (((0, 0, 0), (-9, -5, -2), (-13, -7, -16), (-9, -6, -60), (-12, -4, -120), (-8, -6, -172)), ((0, 1, 0), (-6, 5, 4), (-13, 6, -6), (-15, 4, -40), (-11, 5, -130), (-16, 3, -230), (-13, 5, -305))): pts = np.array(pts) * .001; T.tube(curve(k + pts) * K, curve(hook + pts) * K, .0016)
    T.done("tie", "cloth-canvas-natural", meters=True)
