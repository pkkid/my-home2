"""Duvet in gray sateen with pinch pleats in a diamond grid, hanging over both sides and the foot of the bed.

Three steps (drape.py in assets/kit is the cloth solver): a plain sheet falls over a block with the shape of the mattress, which gives the big folds and the
two corners at the foot. Then a much finer sheet takes that shape, is puffed up between the tucks, gathered at every tuck, and settles
as cloth, so the folds around each tuck come out by themselves. Last it is reduced, keeping the shading of the fine one.
Built in bed coordinates (see assets/bed-base-adjustable-king-black/bend.py), then moved to the middle of its own underside."""
import math, os
import numpy as np
from bl.common import *
import clothkit as cloth, drape
from clothkit import points, wobble

CLOTH = "fabric-sateen-gray"
FINE = float(os.environ.get("FINE", .0070))                 # distance between points of the fine sheet
TOP, HALF, FOOT = 0.600, 0.965, -1.015                      # top of the mattress, half its width, its foot end
WIDTH, LENGTH, HEAD = 2.66, 1.99, 0.570                     # size of the duvet and where its upper hem lies
PINCH, LOOSE, HOLD, BEND = (float(x) for x in os.environ.get("TRY", ".80,.060,.006,.010").split(","))      # how the cloth is gathered at a tuck, how full it is between them, how firmly the filling keeps it, how stiff it is
PITCH = 0.130                                               # half the diagonal of a diamond


def grid(step): nu, nv = round(WIDTH / step), round(LENGTH / step); u, v = np.linspace(-WIDTH / 2, WIDTH / 2, nu + 1), np.linspace(-LENGTH, 0, nv + 1); return u, v, *np.meshgrid(u, v)


def edge(u): return .012 * u + .011 * np.sin(u * 3.1 + 1.2) + .006 * np.sin(u * 7.3)              # the upper hem is never a straight line


def open_corner(P, gap=.0):
    """The big fold at each corner of the foot holds filling: a cone inside it, wider toward the hem, keeps its two walls apart."""
    for s in (-1, 1):
        a, b = np.array([s * (HALF - .03), FOOT + .03, .56]), np.array([s * (HALF + .115), FOOT - .125, .10]); d = b - a; near = (np.abs(P - (a + b) / 2) < .42).all(-1); q = P[near]
        t = np.clip(((q - a) @ d) / (d @ d), 0, 1.15)[:, None]; c = q - (a + d * t); n = np.linalg.norm(c, axis=1, keepdims=True); r = .012 + .062 * t + gap; q = np.where(n < r, a + d * t + c / np.maximum(n, 1e-6) * r, q); P[near] = q
    return P


def big_shape():
    """The plain sheet over the bed. Coarse first, then finer."""
    hit = drape.rounded_block((-HALF - .034, FOOT - .038, .05), (HALF + .034, 1.10, TOP + .018), .125, .6); Q = None
    for s, steps in ((.066, 150), (.033, 130), (.022, 60)):
        u, v, uu, vv = grid(s)
        if Q is None: Q = np.stack([uu + .014 * (-vv / LENGTH), HEAD + vv + edge(uu) * (1 + vv / LENGTH) ** 3, np.full_like(uu, TOP + .05) + .004 * np.sin(uu * 5.1 + 1) * np.sin(vv * 4.3)], -1)      # nobody lays a duvet down exactly straight
        else: Q = drape.resample(Q, len(v), len(u))
        flat = (abs(uu) < .80) & (vv > -1.36); goal = np.stack([uu + .014 * (-vv / LENGTH), HEAD + vv + edge(uu) * (1 + vv / LENGTH) ** 3, np.full_like(uu, TOP + .018)], -1)
        def floor(P, before, hit=hit): P = open_corner(hit(P, before)); P[..., 2] = np.maximum(P[..., 2], .06); return P
        Q = drape.settle(Q, WIDTH / (len(u) - 1), steps, iters=26, bend=.30, shear=.30, hit=floor, goal=goal, hold=np.where(flat, .12, 0.), gravity=5)
    return drape.blur(Q, 3)


def tucks(uu, vv):
    """Distance to the nearest tuck, and which way that tuck was pinched. The person at the sewing machine was not perfectly exact."""
    rng = np.random.default_rng(5); best = np.full(uu.shape, 9.); turn = np.zeros(uu.shape); spots = []
    for i in range(-12, 13):
        for j in range(0, 20):
            if (i + j) % 2: continue
            a, b = i * PITCH + rng.normal(0, .004), -j * PITCH - .10 + rng.normal(0, .004); t = rng.uniform(0, math.pi)
            if abs(a) > WIDTH / 2 - .06 or b < -LENGTH + .06: continue
            d = np.hypot(uu - a, vv - b); hit = d < best; best[hit] = d[hit]; turn[hit] = t + np.arctan2(vv - b, uu - a)[hit]; spots.append((a, b))
    return best, turn, spots


def field(uu, vv, size, seed, k=6):
    """A slow, soft change from place to place, between about -1 and 1."""
    a, b = uu[::k, ::k], vv[::k, ::k]; q = np.array([[wobble((x, y, 0), size, 1.6, seed) for x, y in zip(r, t)] for r, t in zip(a, b)]); return drape.resample(q, *uu.shape)


def sheet(name, P, U, V, flip=False):
    """P[v][u] points, UV in meters along the cloth."""
    su, sv = material_spec(CLOTH)["size_m"]; m, n = P.shape[:2]; idx = np.arange(m * n).reshape(m, n); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); F = F[:, ::-1] if flip else F
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist()); uu, vv = np.meshgrid(U, V); t = np.stack([uu / su, vv / sv], -1).reshape(-1, 2); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", t[F.ravel()].ravel())
    o = add(name, me, CLOTH, role="dynamic"); cloth.shade(o); return o


def fine_shape():
    Q = big_shape(); U, V, uu, vv = grid(FINE); S = drape.resample(Q, len(V), len(U)); N = drape.blur(drape.normals(S), 12); N /= np.linalg.norm(N, axis=2, keepdims=True)
    d, turn, spots = tucks(uu, vv); hem = np.minimum(np.minimum(WIDTH / 2 - abs(uu), -vv), LENGTH + vv); closed = 1 - np.exp(-hem / .020)
    # filling: thin at a tuck, thickest in the middle of a diamond, closed along the hem, and never quite even
    fat = (.012 + .016 * (1 - np.exp(-(d / .060) ** 1.2)) * (1 + .45 * field(uu, vv, .15, 3)) + .015 * field(uu, vv, .33, 9) + .010 * field(uu, vv, .62, 14)) * closed
    star = np.cos(turn * 3 + .4) * .5 + np.cos(turn * 5 + 1.1) * .5 + np.cos(turn * 8 + 2.3) * .35             # where the first creases around a tuck start
    goal = S + N * (fat + .005 * star * np.exp(-((d - .035) / .024) ** 2) * closed)[..., None]
    gather = 1 - PINCH * np.exp(-(d / .019) ** 4); loose = 1 + LOOSE * (1 - np.exp(-(d / .03) ** 2)) * (1 + .5 * field(uu, vv, .25, 21)); scale = gather * (1 + (loose - 1) * closed) * (1 - .035 * np.exp(-hem / .012))
    hold = HOLD + .22 * np.exp(-(d / .008) ** 2) + .04 * np.exp(-hem / .02); solid = drape.rounded_block((-HALF - .008, FOOT - .008, .05), (HALF + .008, 1.10, TOP + .008), .045, .3)
    P = drape.settle(goal, WIDTH / (len(U) - 1), int(os.environ.get("STEPS", 70)), iters=16, scale=scale, goal=goal, hold=hold, gravity=.8, bend=BEND, shear=.2, drag=.10, hit=lambda P, before: open_corner(solid(P, before), -.004)); return U, V, S, N, P


def under(P, S, N, U, V):
    """The other side of the bag: a strip along the hem that turns under the duvet."""
    dv, du, m, n = V[1] - V[0], U[1] - U[0], *P.shape[:2]; runs = [0, .006, .018, .045, .11]; out = []
    for name, w, pick, flip in (("foot", U, lambda i: (S[i], N[i]), True), ("head", U, lambda i: (S[m - 1 - i], N[m - 1 - i]), False), ("left", V, lambda i: (S[:, i], N[:, i]), False), ("right", V, lambda i: (S[:, n - 1 - i], N[:, n - 1 - i]), True)):
        edge = {"foot": P[0], "head": P[-1], "left": P[:, 0], "right": P[:, -1]}[name]; rows = [edge]; d = dv if name in ("foot", "head") else du
        for r in runs[1:]: a, b = pick(round(r / d)); rows.append(a - b * .012 * (1 - math.exp(-r / .010)))
        keep = list(range(0, len(w), 6)); keep += [len(w) - 1] if keep[-1] != len(w) - 1 else []; out.append(sheet("under-" + name, np.array(rows)[:, keep], w[keep], np.array(runs), flip=flip))
    return out


def build():
    U, V, S, N, P = fine_shape(); np.savez_compressed(ROOT / "assets/duvet-gray-pintuck/surface.npz", u=U[::3].astype(np.float32), v=V[::3].astype(np.float32), P=P[::3, ::3].astype(np.float32))      # what the throw lies on
    o = sheet("duvet", P, U, V); parts = under(P, S, N, U, V)
    cloth.reduce(o, 21000); o = join("duvet", [o] + parts); co = points(o); lo, hi = co.min(0), co.max(0); mid = (lo + hi) / 2; o.data.transform(Matrix.Translation((-mid[0], -mid[1], -lo[2])))
    print("in the bed", [round(float(v), 4) for v in (mid[0], mid[1], lo[2])], "size", (hi - lo).round(3))
