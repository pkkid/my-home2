"""Parts that several pieces of the primary bedroom and bath share: the honey oak set with lapped drawer fronts, upholstery with buttons, bedding, simple curtains."""
from bl.common import *
import numpy as np
from mathutils import noise
import bathkit as bath, cushionkit as soft, drape, shapes
from shapes import fuse, extrude, bar, rod, board, grain, rounded, screw

OAK, TOP = "wood-oak-honey", "wood-oak-tan-top"


# ---------------------------------------------------------------- the oak set

def front(x0, x1, z0, z1, y, seed, pulls=1, slats=3):
    """A drawer front of lapped slats: each stands out at its lower edge like a clapboard. A bowed wooden pull sits in the middle. y: face of the case."""
    h = (z1 - z0) / slats; P = [(y + .003, z0)]
    for k in range(slats):
        a = z0 + k * h; P += [(y - .0215, a + .0015), (y - .0235, a + .004), (y - .0232, a + .010), (y - .0120, a + h - .0035), (y - .0100, a + h - .0010)]
    P.append((y + .003, z1)); o = extrude("front", P[::-1], x1 - x0, OAK, axis="x", at=x0, bevel=0, angle=25); grain(o, "x", seed); out = [o]
    for i in range(pulls):
        c = x0 + (x1 - x0) * (i + .5) / pulls; m = (z0 + z1) / 2 + .004; w = .052; yy = y - .016; path = [(c + w * t, yy - .021 * (1 - abs(t) ** 2.4) - .002, m + .006 * (1 - t * t)) for t in np.linspace(-1, 1, 13)]
        p = bar("pull", path, [.010 + .012 * (1 - abs(t) ** 3) for t in np.linspace(-1, 1, 13)], .011, OAK, across=(0, 0, 1), r=.004, corner=2, ease=.002); out.append(p)
    return out


def case(W, D, H, columns, rows, foot=.085, top=.030):
    """A case with a brown top edged in oak, plain sides, and a bracket base with a flat arch. columns, rows: how many drawers. The front is at -D/2."""
    X, F, B = W / 2, -D / 2 + .040, D / 2; P = [board("top", (-X, F - .024, H - top), (X, B, H), TOP, "x", .004, 1)]; P.append(board("lip", (-X + .004, F - .020, H - top - .010), (X - .004, B - .002, H - top + .001), OAK, "x", .002, 2)); x = X - .014
    for s in (-1, 1): P.append(board("side", (s * x, F + .002, foot * .02), (s * (x - .019), B, H - top - .009), OAK, "z", .002, 5 + s))
    P.append(board("back", (-x + .01, B - .008, foot), (x - .01, B - .002, H - top), "wood-pine-walnut", "x", 0, 9)); z0, z1 = foot, H - top - .012; P.append(board("inner", (-x + .015, F + .008, z0), (x - .015, F + .014, z1), "wood-brown-black", "x", 0, 8))
    P.append(board("floor", (-x + .015, F + .004, z0 - .012), (x - .015, B - .006, z0), OAK, "x", 0, 8)); a = .105; arch = [(-x, 0), (-x + a, 0), (-x + a + .012, .010), (-x + a + .030, .030), (-x + a + .062, .042)]; arch = arch + [(-p, q) for p, q in arch[::-1]] + [(x, foot + .012), (-x, foot + .012)]
    b = extrude("base", arch, .020, OAK, axis="y", at=F - .004, bevel=.0015); P.append(grain(b, "x", 12)); cw = (2 * x - .004) / columns; rh = (z1 - z0 - .012) / rows; n = 20
    for c in range(columns):
        if c: q = -x + .002 + c * cw; P.append(board("post", (q - .004, F + .0055, z0), (q + .004, F + .013, z1), OAK, "z", 0, 30 + c))
        for r in range(rows): n += 1; P += front(-x + .004 + c * cw + .0015, -x + c * cw + cw - .0015, z0 + .013 + r * rh, z0 + .010 + (r + 1) * rh - .002, F + .004, n)
    fuse("case", P)


# ---------------------------------------------------------------- upholstery

def tufted(name, lo, hi, r, mat, buttons, seams, step=.016, deep=.022, tris=12000, seed=1):
    """An upright padded board, its face at lo.y, pulled in at buttons (x, z) and along seams ((x, z), (x, z))."""
    B = np.array(buttons); S0, S1 = np.array([s[0] for s in seams]), np.array([s[1] for s in seams]); V = S1 - S0
    def pull(x, z):
        p = np.array((x, z)); d = np.linalg.norm(B - p, axis=1); i = d.argmin(); t = np.clip(((p - S0) * V).sum(1) / (V * V).sum(1), 0, 1); e = np.linalg.norm(p - S0 - V * t[:, None], axis=1).min(); a = math.atan2(p[1] - B[i][1], p[0] - B[i][0])
        return deep * math.exp(-d[i] / .034) + .0065 * math.exp(-(e / .011) ** 1.3) + .0022 * math.sin(7 * a + i) * math.exp(-((d[i] - .045) / .032) ** 2)
    def warp(p):
        k = min(1, max(0, (hi[1] - p.y) / (hi[1] - lo[1]))) ** 2; q = p.copy(); edge = min(p.x - lo[0], hi[0] - p.x, hi[2] - p.z); q.y += k * (pull(p.x, p.z) - .008 * (1 - math.exp(-max(edge, 0) / .10))) + k * .0018 * noise.noise(Vector((p.x * 6, p.z * 6, seed))); return q
    o = soft.block(name, lo, hi, r, mat, step=step, warp=warp, skip=("+y", "-z")); world_uv(o); soft.reduce(o, tris); parts = [o]
    for x, z in buttons: b = lathe("button", [(0, .0062), (.0060, .0054), (.0105, .0026), (.0120, -.001), (.0110, -.004)], mat, segments=16); b.data.transform(Matrix.Translation((x, lo[1] + deep * .82, z)) @ Matrix.Rotation(math.radians(90), 4, "X")); smooth(b, 60); parts.append(b)
    return parts


# ---------------------------------------------------------------- bedding

def field(uu, vv, size, seed, k=5):
    a, b = uu[::k, ::k], vv[::k, ::k]; q = np.array([[1.7 * noise.noise(Vector((x / size, y / size, seed * 3.17))) for x, y in zip(r, t)] for r, t in zip(a, b)]); return drape.resample(q, *uu.shape)


def spread(name, P, U, V, mat, flip=False):
    """P[v][u], cloth coordinates in meters."""
    m, n = P.shape[:2]; idx = np.arange(m * n).reshape(m, n); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); F = F[:, ::-1] if flip else F; su, sv = material_spec(mat)["size_m"]
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist()); uu, vv = np.meshgrid(U, V); t = np.stack([uu / su, vv / sv], -1).reshape(-1, 2); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", t[F.ravel()].ravel()); o = add(name, me, mat, role="shell"); soft.shade(o); return o


def duvet(mat, half, foot, back, top, width, length, head, tris, solids=(), seed=1, fill=.020, slack=.034):
    """A duvet that falls over a mattress of the given half width, from y=foot to y=back, and over the bed frame (solids). First the large folds, then a finer, filled sheet."""
    def grid(s): u, v = np.linspace(-width / 2, width / 2, round(width / s) + 1), np.linspace(-length, 0, round(length / s) + 1); return u, v, *np.meshgrid(u, v)
    hits = [drape.rounded_block((-half - .005, foot, .05), (half + .005, back + .05, top + .010), .055, .6)] + [drape.rounded_block(tuple(np.array(a) - .008), tuple(np.array(b) + .008), .014, .6) for a, b in solids]; Q = None
    def hit(P, before):
        for h in hits: P = h(P, before)
        P[..., 2] = np.maximum(P[..., 2], .03); return P
    for s, steps in ((.068, 150), (.034, 130), (.023, 60)):
        u, v, uu, vv = grid(s); flat = np.stack([uu + .008 * vv, head + vv + .006 * uu + .006 * np.sin(uu * 4 + 1), np.full_like(uu, top + .010)], -1)
        Q = flat + np.array([0, 0, .035]) + (.004 * np.sin(uu * 5.1 + seed) * np.sin(vv * 4.3 + seed))[..., None] * np.array([0, 0, 1]) if Q is None else drape.resample(Q, len(v), len(u))
        still = (abs(uu) < half - .15) & (head + vv > foot + .20); Q = drape.settle(Q, width / (len(u) - 1), steps, iters=24, bend=.30, shear=.30, hit=hit, goal=flat, hold=np.where(still, .10, 0.), gravity=5)
    Q = drape.blur(Q, 3); a, b, uu, vv = grid(.0105); S = drape.resample(Q, len(b), len(a)); N = drape.blur(drape.normals(S), 14); N /= np.linalg.norm(N, axis=2, keepdims=True)
    hem = np.minimum(np.minimum(width / 2 - abs(uu), -vv), length + vv); closed = 1 - np.exp(-hem / .018); lumps, small, broad = field(uu, vv, .30, seed), field(uu, vv, .12, seed + 5), field(uu, vv, .70, seed + 9)
    goal = S + N * ((.005 + fill * (1 + .42 * lumps + .12 * small + .36 * broad)) * closed + .0022 * small * closed)[..., None]; loose = 1 + slack * np.clip(.75 + .65 * lumps + .28 * small + .6 * broad, 0., 2.2) * closed - .03 * np.exp(-hem / .012)
    P = drape.settle(goal, width / (len(a) - 1), 60, iters=16, scale=loose, goal=goal, hold=.012 + .05 * np.exp(-hem / .02), gravity=.6, bend=.05, shear=.25, drag=.12); o = spread("duvet", P, a, b, mat); parts = [o]
    runs = [0, .004, .010, .020, .035, .055, .080, .11]; dv, du = b[1] - b[0], a[1] - a[0]; m, n = uu.shape
    for line, inner, W, d, flip in ((P[0], lambda i: (S[i], N[i]), a, dv, True), (P[-1], lambda i: (S[m - 1 - i], N[m - 1 - i]), a, dv, False), (P[:, 0], lambda i: (S[:, i], N[:, i]), b, du, False), (P[:, -1], lambda i: (S[:, n - 1 - i], N[:, n - 1 - i]), b, du, True)):
        rows = [line]
        for r in runs[1:]: p, q = inner(round(r / d)); rows.append(p - q * .009 * (1 - math.exp(-r / .012)))
        keep = list(range(0, len(W), 3)) + ([len(W) - 1] if (len(W) - 1) % 3 else []); parts.append(spread("under", np.array(rows)[:, keep], W[keep], np.array(runs), mat, flip=flip))
    soft.reduce(o, tris); return join("duvet", parts)


def middle(z=True):
    """Moves everything so that the origin is under the middle. Prints how far."""
    M = [o for o in bpy.data.objects if o.type == "MESH"]; A = np.concatenate([soft.points(o) for o in M]); lo, hi = A.min(0), A.max(0); c = (lo + hi) / 2; print("MIDDLE", c.round(4), "low", lo[2].round(4), "SIZE", (hi - lo).round(4))
    for o in M: o.data.transform(Matrix.Translation((-c[0], -c[1], -lo[2] if z else 0)))


# ---------------------------------------------------------------- curtains

def tied(side, mat, seed=1, top=2.245, low=.30, tie=.98, wide=.46, flat=1.25, waves=7):
    """A cotton panel on a rod pocket, gathered at the outer side of the window and tied there. side 1: the outer edge is on the left, seen from the room. x=0 is the outer edge, y=0 the rod's axis."""
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 6); zs = np.concatenate([np.linspace(low, tie - .09, 14), np.linspace(tie - .06, tie + .06, 7), np.linspace(tie + .09, top - .08, 19), [top - .055, top - .040, top - .025, top - .012, top]]); u = np.linspace(0, 1, 98); rows = []
    for z in zs:
        if z >= tie: t = min(1, (z - tie) / (top - .05 - tie)); inner = .115 + (wide - .115) * (t ** .72); outer = .030 * (1 - t) ** 2
        else: t = (tie - z) / (tie - low); inner = .115 + .150 * (1 - math.exp(-t * 2.4)); outer = .030 - .045 * (1 - math.exp(-t * 3))
        w = inner - outer; pinch = math.exp(-((z - tie) / .085) ** 2); amp = np.clip(.42 * math.sqrt(max(flat ** 2 - w ** 2, 0)) / (2 * waves), .010, .034) * (1 - .30 * pinch); rod_ = math.exp(-((z - (top - .032)) / .016) ** 2); amp *= 1 - .5 * min(1, max(0, (z - top + .10) / .06))
        k = u + .018 * np.sin(2 * np.pi * u * 2 + ph[0] + z) + .010 * np.sin(2 * np.pi * u * 3 + ph[1] - z * 2); y = amp * np.sin(2 * np.pi * waves * k + ph[2] + .5 * math.sin(z * 2)) + .35 * amp * np.sin(2 * np.pi * waves * 2 * k + ph[3]) - .010 - .012 * rod_ - .030 * pinch * np.sin(np.pi * u); x = outer + w * (u + .012 * np.sin(2 * np.pi * waves * k + ph[2] + 1.4))
        t = (z - tie) / (top - .1 - tie); sag = -.055 * u * math.sin(math.pi * min(1, max(0, t))) if z > tie else .012 * np.sin(2 * np.pi * u + ph[4]) * (tie - z) / (tie - low); rows.append([(side * a, b, z + c) for a, b, c in zip(x, y, np.broadcast_to(sag, u.shape))])
    rows = rows if side > 0 else [r[::-1] for r in rows]
    U, V = np.meshgrid(u * flat + seed * .17, zs); U = U if side > 0 else U[:, ::-1]; o = bath.sheet("cloth", rows, mat, thick=.0011, uv=np.dstack([U, V])); a = math.radians
    ring = [(side * (.072 + .056 * math.cos(t)), -.012 + .046 * math.sin(t), tie + .010 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 41)[:-1]]; T = [rod("tie", ring, .0042, "metal-pewter-dark", 8, closed=True, caps=False)]
    T.append(rod("hook", [(side * -.030, .075, tie + .012), (side * -.030, .040, tie + .010), (side * -.020, .012, tie + .010), (side * .010, -.004, tie + .012)], .0036, "metal-pewter-dark", 8)); fuse("tieback", T); return o
