"""The front door: brown six-panel leaf with arched top panels, a white storm door in front of it, and the white posts, boards, and trim that also hold the two side panels and the low window above.
The leaf opens into the foyer and hinges on the right as seen from there. The storm door hinges on the same side and swings out over the porch. Side panels and window are assets of their own."""
from winkit import *

T, SIDE, TOP = 0.044, 0.8075, 2.37                      # half the width of the whole group, and its top




def six_arched(name, x0, x1, z0, z1):
    """Both faces of the leaf, pressed like a steel door. The two panels at the top follow one arch."""
    parent = None; c = (x0 + x1) / 2; p = six(x0, x1, h=2.024, stile=0.135, mid=0.105); half = (x1 - x0) / 2; top = lambda x: 1.905 - 0.075 * (abs(x - c) / (half - 0.135)) ** 2
    def shape(q):
        a, b, d, e = q
        if b < 1.6: return rect(*q)
        n = 10; return lambda i: [(a + i, b + i), (d - i, b + i)] + [(x, top(x) - i) for x in (d - i - (d - a - 2 * i) * k / n for k in range(n + 1))]
    prof = [(0, 0), (0.007, -0.006), (0.012, -0.0065), (0.036, 0.0005), (0.042, 0.0005)]
    for part, y, out in ((name, 0.0, -1), (f"{name}-back", T, 1)):
        bm = bmesh.new(); at = lambda p, d: bm.verts.new((p[0], y + out * d, p[1]))
        def tri(vs):
            f = bm.faces.new(vs); f.normal_update()
            if f.normal.y * out < 0: f.normal_flip()
        def relief(sh, pr):
            loops = [[at(q, d) for q in sh(i)] for i, d in pr]
            for a, b in zip(loops, loops[1:]):
                for k in range(len(a)): tri((a[k], a[k - 1], b[k - 1], b[k]))
            return loops[0], loops[-1]
        def fill(*loops):
            flat = [v for l in loops for v in l]
            for a, b, d in tessellate_polygon([[v.co for v in l] for l in loops]): tri((flat[a], flat[b], flat[d]))
        _, rim = relief(rect(x0, z0, x1, z1), [(0, -0.002), (0.0006, -0.0006), (0.002, 0)]); cuts = []
        for q in p: a, b = relief(shape(q), prof); fill(b); cuts.append(a)
        fill(rim, *cuts); o = _mesh_(part, bm, parent); parent = parent or o
    bm = bmesh.new(); a, b = ([bm.verts.new((x, y, z)) for x, z in rect(x0, z0, x1, z1)(0)] for y in (0.002, T - 0.002))
    for k in range(4): bm.faces.new((a[k], a[k - 1], b[k - 1], b[k]))
    _mesh_(f"{name}-edge", bm, parent); return parent


def _mesh_(name, bm, parent):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, BROWN, role="dynamic", parent=parent); harden(o, 40); return o


def build():
    def make(x0, x1, z0, z1): d = six_arched("door", x0, x1, z0, z1); hardware(d, x0 + 0.066, T, NICKEL, levers=True); return d
    h, d = outside_door("front-door", True, make, out=Hole("front-door").half - 0.034, sill=False); H = h.half
    # posts and boards: 45 mm wide posts between the leaf and the side panels, one board under the window
    side = Hole("front-sidelight-left"); a, b = h.w / 2, SIDE - side.w; low, high = 2.04, Hole("front-transom").z0; q = []
    for s in (-1, 1):
        x = sorted((s * a, s * b)); q.append(box("p", (x[0], -H - 0.004, 0.0), (x[1], -H + 0.002, low), TRIM, bevel=0.002))
    q.append(box("p", (-SIDE, -H - 0.004, low), (SIDE, -H + 0.002, high), TRIM, bevel=0.002)); join("posts-in", q); casing("casing-frame", legs(-SIDE, 0, SIDE, TOP), wall=H, profile=CASE, width=0.092); q = []
    for s in (-1, 1): q.append(box("base", (min(s * b, s * SIDE), -H - 0.003, 0.0), (max(s * b, s * SIDE), -H + 0.010, side.z0), BROWN, bevel=0.0015))
    join("base-in", q); q = []
    for s in (-1, 1):
        x = sorted((s * a, s * b)); q.append(box("p", (x[0], H - 0.010, 0.0), (x[1], H + 0.018, low), VINYL, bevel=0.002)); x = sorted((s * b, s * SIDE)); q.append(box("p", (x[0], H - 0.010, 0.0), (x[1], H + 0.010, side.z0), VINYL, bevel=0.002))
        x = sorted((s * (a - 0.012), s * a)); q.append(box("p", (x[0], H - 0.034, 0.0), (x[1], H + 0.012, low), VINYL, bevel=0.0015))
    q.append(box("p", (-SIDE - 0.018, H - 0.010, low), (SIDE + 0.018, H + 0.018, high), VINYL, bevel=0.002)); q.append(box("p", (-a, H - 0.034, low - 0.012), (a, H + 0.012, low), VINYL, bevel=0.0015)); join("posts-out", q)
    threshold(h, "metal-bronze-dark", out=0.045, high=0.014)
    # the storm door: a white frame with two panes, closed against the outer edge of the jamb. Its closer is left out
    w = h.w - 0.030; t = 0.028; X = a - 0.015; z0, z1 = 0.022, low - 0.016; y = -t; mid = 0.93; bead = [(-0.010, 0), (0, -0.0005), (0.003, -0.006), (0.012, -0.009)]
    s = leaf("storm", -w, 0, z0, z1, t, windows=[(-w + 0.088, 0.165, -0.088, mid - 0.022), (-w + 0.088, mid + 0.022, -0.088, z1 - 0.090)], mat=VINYL, bead=bead)
    x = -w + 0.040; parts = []                              # handle: a long plate outside with a curved lever, a small one inside
    parts += [box("h", (x - 0.014, t - 0.0005, 0.92), (x + 0.014, t + 0.007, 1.10), NICKEL, bevel=0.003, role="dynamic"), tube("h", [Vector((x + u, t + v, 1.045 + k)) for u, v, k in ((0, 0.004, 0), (0, 0.030, 0.001), (0.012, 0.038, 0.001), (0.050, 0.040, -0.002), (0.090, 0.036, -0.006))], [0.0075, 0.0072, 0.0070, 0.0062, 0.0050], NICKEL, segments=12, role="dynamic")]
    parts += [box("h", (x - 0.012, -0.006, 0.95), (x + 0.012, 0.0005, 1.08), NICKEL, bevel=0.0025, role="dynamic"), tube("h", [Vector((x + u, -v, 1.030 + k)) for u, v, k in ((0, 0.004, 0), (0, 0.018, 0.001), (0.012, 0.023, 0.001), (0.050, 0.023, -0.001), (0.074, 0.021, -0.004))], [0.0065, 0.0062, 0.0060, 0.0052, 0.0042], NICKEL, segments=12, role="dynamic")]
    join("storm-handle", parts).parent = s
    for o in (s, *s.children):                              # the pin of its hinges is on the outside
        if o is s or o.location.length < 1e-9: o.data.transform(Matrix.Translation((0, y - 0.004, 0))); o.data.update()
    s.location = (X, H + 0.012 + 0.004, 0); q = []
    for z in (0.22, 1.02, 1.82): c = lathe("k", [(0, z - 0.035), (0.0052, z - 0.035), (0.0052, z + 0.035), (0, z + 0.035)], VINYL, segments=12, role="dynamic"); c.location = (X + 0.001, H + 0.018, 0); q.append(c)
    join("storm-hinges", q); finish()
