"""Mattress, comforter, and pillows of the two kids' beds. Everything is settled as cloth, with fixed seeds, and then cut to its budget.

Built in the coordinates of the bed (headboard at +Y, floor at z=0), then moved to where the layout puts the bedding.
The comforter takes two steps: a plain sheet falls over the mattress and the rails, then a much finer sheet takes that shape, is filled, is given a little
too much cloth, and settles again, which makes the small folds."""
import os
from kidkit import *
import drape
import kidsoft as soft
from kidsoft import points

FAST = float(os.environ.get("FAST", 1)); TOP = 0.550


def sheet_of(name, P, U, V, mat, size, role="shell", flip=False):
    """P[v][u] are points. The print of `size` meters lies over the whole sheet."""
    m, n = P.shape[:2]; idx = np.arange(m * n).reshape(m, n); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); F = F[:, ::-1] if flip else F
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist()); uu, vv = np.meshgrid(U, V); t = np.stack([uu / size[0], vv / size[1]], -1).reshape(-1, 2); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", t[F.ravel()].ravel()); o = add(name, me, mat, role=role); soft.shade(o); return o


def mattress(y0, y1, mat, head):
    """A mattress in a fitted sheet, a little creased at the corners. Under the comforter (below head) it is pressed in a little."""
    def warp(p):
        q = p.copy(); e = min(0.76 - abs(p.x), min(p.y - y0, y1 - p.y)); side = max(0, 1 - max(e, 0) / 0.02); q.z += 0.0035 * noise.noise(Vector((p.x * 5, p.y * 5, 1))) * (1 - side); k = 0.004 * side * noise.noise(Vector((p.x * 9 + p.y * 9, p.z * 14, 3))); q.x += math.copysign(k, p.x) if abs(p.x) > 0.7 else 0; q.y += k if abs(p.y) > 0.9 else 0; k = 0.014 * min(1, max(0, (head - 0.05 - p.y) / 0.08)); q.z -= k if p.z > 0.45 else 0; q.x -= math.copysign(k, p.x) if abs(p.x) > 0.70 else 0; q.y += k if p.y < y0 + 0.06 else 0; return q
    o = soft.block("mattress", (-0.76, y0, 0.250), (0.76, y1, TOP), 0.045, mat, step=0.085, warp=warp, skip=("-z",)); world_uv(o); return o


def field(uu, vv, size, seed, k=5):
    """A slow, soft change from place to place, between about -1 and 1."""
    a, b = uu[::k, ::k], vv[::k, ::k]; q = np.array([[1.7 * noise.noise(Vector((x / size, y / size, seed * 3.17))) for x, y in zip(r, t)] for r, t in zip(a, b)]); return drape.resample(q, *uu.shape)


def comforter(mat, width, length, head, tris, y0, y1, solids, seed=1, turn=0.010, fill=0.026, slack=0.045, wall=None, shift=0.0):
    """solids: boxes (lo, hi) the cloth may rest on, besides the mattress. head: where the upper hem lies."""
    def grid(s): u, v = np.linspace(-width / 2, width / 2, round(width / s) + 1), np.linspace(-length, 0, round(length / s) + 1); return u, v, *np.meshgrid(u, v)
    hits = [drape.rounded_block((-0.765, y0, 0.05), (0.765, y1 + 0.05, TOP + 0.010), 0.055, 0.6)] + [drape.rounded_block(tuple(np.array(lo) - 0.008), tuple(np.array(hi) + 0.008), 0.014, 0.6) for lo, hi in solids]; Q = None
    def hit(P, before):
        for h in hits: P = h(P, before)
        P[..., 2] = np.maximum(P[..., 2], 0.03)
        if wall: P[..., 0] = np.minimum(P[..., 0], wall - 0.030)
        return P
    for s, steps in ((0.064, 150), (0.032, 130), (0.021, 60)):
        u, v, uu, vv = grid(s); flat = np.stack([uu + shift + turn * vv, head + vv + turn * uu, np.full_like(uu, TOP + 0.010)], -1)
        Q = flat + np.array([0, 0, 0.035]) + (0.004 * np.sin(uu * 5.1 + seed) * np.sin(vv * 4.3 + seed))[..., None] * np.array([0, 0, 1]) if Q is None else drape.resample(Q, len(v), len(u))
        still = (abs(uu + shift) < 0.62) & (head + vv > y0 + 0.20); Q = drape.settle(Q, width / (len(u) - 1), steps, iters=24, bend=0.30, shear=0.30, hit=hit, goal=flat, hold=np.where(still, 0.10, 0.0), gravity=5)
    Q = drape.blur(Q, 3); a, b, uu, vv = grid(0.0085 * FAST); S = drape.resample(Q, len(b), len(a)); N = drape.blur(drape.normals(S), 14); N /= np.linalg.norm(N, axis=2, keepdims=True)
    hem = np.minimum(np.minimum(width / 2 - abs(uu), -vv), length + vv); closed = 1 - np.exp(-hem / 0.018); lumps, small, broad = field(uu, vv, 0.24, seed), field(uu, vv, 0.10, seed + 5), field(uu, vv, 0.60, seed + 9)
    goal = S + N * ((0.006 + fill * (1 + 0.42 * lumps + 0.12 * small + 0.36 * broad)) * closed + 0.0022 * small * closed)[..., None]; loose = 1 + slack * np.clip(0.75 + 0.65 * lumps + 0.28 * small + 0.6 * broad, 0.0, 2.2) * closed - 0.03 * np.exp(-hem / 0.012)
    def outside(P, before):
        if wall: P[..., 0] = np.minimum(P[..., 0], wall - 0.004)
        return P
    P = drape.settle(goal, width / (len(a) - 1), 70, iters=16, scale=loose, goal=goal, hold=0.012 + 0.05 * np.exp(-hem / 0.02), gravity=0.6, bend=0.05, shear=0.25, drag=0.12, hit=outside if wall else None)
    o = sheet_of("comforter", P, a, b, mat, (width, length)); parts = [o]; runs = [0, 0.004, 0.010, 0.020, 0.035, 0.055, 0.080, 0.11]; dv, du = b[1] - b[0], a[1] - a[0]; m, n = uu.shape
    for name, line, inner, W, d, flip in (("foot", P[0], lambda i: (S[i], N[i]), a, dv, True), ("head", P[-1], lambda i: (S[m - 1 - i], N[m - 1 - i]), a, dv, False), ("left", P[:, 0], lambda i: (S[:, i], N[:, i]), b, du, False), ("right", P[:, -1], lambda i: (S[:, n - 1 - i], N[:, n - 1 - i]), b, du, True)):
        rows = [line]
        for r in runs[1:]: p, q = inner(round(r / d)); rows.append(p - q * 0.009 * (1 - math.exp(-r / 0.012)))
        keep = list(range(0, len(W), 3)) + ([len(W) - 1] if (len(W) - 1) % 3 else []); parts.append(sheet_of("under", np.array(rows)[:, keep], W[keep], np.array(runs), mat, (width, length), flip=flip))
    soft.reduce(o, tris)
    for v in o.data.uv_layers[0].data: v.uv = (v.uv[0] + 0.5, v.uv[1] + 1.0)
    for q in parts[1:]:                                      # the hem that turns under shows the edge of the print
        for v in q.data.uv_layers[0].data: v.uv = (min(0.99, max(0.01, v.uv[0] + 0.5)), 0.01)
    co = points(o); print("comforter from", co.min(0).round(3), "to", co.max(0).round(3)); return join("comforter", parts)


def pillow(name, w, h, mat, tris, pose, hits=(), puff=1.0, picture=None, seed=1, slack=0.030, bend=0.35, hold=0.14, thick=0.21, floor=TOP + 0.002, step=0.0125, frames=44, corner=0.02, hem=0.0, turn_uv=False):
    """A bed pillow: two panels sewn together, stuffed, then dropped in its place. pose: matrix from the flat pillow (x wide, y high, z front) to the bed. hits: things it leans on."""
    step *= FAST; r = corner; X, Y = w / 2, h / 2; bow = lambda p: Vector((p.x * (1 + 0.03 * (1 - min(1, abs(p.y) / Y) ** 2)), p.y * (1 + 0.045 * (1 - min(1, abs(p.x) / X) ** 2)))); ring = soft.outline([(-X, -Y, r), (X, -Y, r), (X, Y, r), (-X, Y, r)], step, bow); pts, tr, dist = soft.fill(ring, step); n, m = len(ring), len(pts); su, sv = material_spec(mat).get("size_m", [1, 1])
    def at(i, s): p = pts[i]; d = dist[i]; return Vector((p.x, p.y, s * thick / 2 * (1 - math.exp(-d / 0.075)) / (1 - math.exp(-Y / 0.075)) * (1 + 0.22 * noise.noise(Vector((p.x * 5, p.y * 5, seed * 5.3 + s))))))
    back = {i: (i if i < n else m + i - n) for i in range(m)}; verts = [pose @ at(i, 1) for i in range(m)] + [pose @ at(i, -1) for i in range(n, m)]; faces = list(tr) + [tuple(back[i] for i in reversed(t)) for t in tr]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); uv = me.uv_layers.new(name="UVMap")
    tu = (lambda p, s: (min(1, max(0, 0.5 + s * p.x / picture[0])), min(1, max(0, 0.5 + p.y / picture[1])))) if picture else (lambda p, s: ((s * p.x + 0.3 * s + seed * 0.37) / su, (p.y + seed * 0.23) / sv))
    for k, poly in enumerate(me.polygons):
        t = tr[k] if k < len(tr) else tuple(reversed(tr[k - len(tr)]))
        for li, i in zip(poly.loop_indices, t): uv.data[li].uv = tu(pts[i], 1 if k < len(tr) else -1)
    o = add(name, me, mat); soft.shade(o); both = pts + pts[n:]; near = np.array(dist + dist[n:]); W = np.clip(near / 0.03, 0, 1); 
    for q in hits:
        if not any(x.type == "COLLISION" for x in q.modifiers): soft.collider(q, 0.004, 25)
    soft.settle(o, 26, slack=W, slack_amount=0.01, pressure=2.0 * puff, gravity=0.0, tension=30, bend=1.2, mass=0.25, quality=6, damping=4.0, hold=np.full(len(W), 0.05), hold_strength=4)
    soft.settle(o, frames, slack=W, slack_amount=slack, pressure=1.3 * puff, gravity=0.6, tension=30, bend=bend, mass=0.3, colliders=True, quality=7, self_hit=0.004, damping=2.0, hold=np.where(near == 0, 2.2 * hold, hold), hold_strength=8); soft.relax(o, 2); co = points(o); co[:, 2] += floor - co[:, 2].min() if floor else 0; o.data.vertices.foreach_set("co", co.ravel()); o.data.update()
    for q in hits: q.modifiers.clear()
    co = points(o); print(name, "from", co.min(0).round(3), "to", co.max(0).round(3)); soft.reduce(o, tris); return o


def lean(x, y, z, angle, turn=0.0, roll=0.0):
    """A pillow whose middle is at x, y, z, leaning back: angle 0 lies flat, 90 stands upright with its front to the foot of the bed."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(angle), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Z")


def headboard(y): o = box("board", (-0.9, y, 0.2), (0.9, y + 0.1, 1.4), "fabric-cotton-white", 0); return o


def move_all(dx, dy):
    for o in bpy.data.objects:
        if o.type == "MESH": o.data.transform(Matrix.Translation((dx, dy, 0)))
