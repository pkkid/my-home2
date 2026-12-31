"""Parts shared by the basement rooms and the garage: plain chests of drawers with round knobs, black gym steel, and the hanging ceiling."""
from kidkit import *

MAPLE = "wood-maple-honey"


def wood_knob(at, r=0.0165, mat=MAPLE, toward=(0, -1, 0)):
    o = turned("knob", [(0.007, -0.0005), (0.0075, 0.008), (r * 0.82, 0.013), (r, 0.019), (r * 0.93, 0.0245), (r * 0.6, 0.0280), (0, 0.0290)], mat, segments=20, role="dynamic"); return place(o, at, toward)


def chest(x0, x1, D, H, rows, mat=MAPLE, seed=1, foot=0.085, top=0.026, over=0.014, doors=False, knobs=2):
    """A case with drawers between x0 and x1, its back at y=D/2. rows: from the top, (height share, [width shares]). doors: a frame and panel door instead."""
    F, B = -D / 2 + over, D / 2; p = []; s = seed * 10; T = H - top; e = 0.020
    p.append(board("top", (x0 - over, -D / 2, T), (x1 + over, B, H), mat, "x", 0.007, s))
    for k, x in enumerate((x0, x1 - e)): p.append(board("side", (x, F + 0.001, 0.0), (x + e, B - 0.004, T), mat, "z", 0.0020, s + 1 + k))
    w = x1 - x0; n = 16; arch = [(x0 + e, 0.0), (x0 + e, foot), (x1 - e, foot), (x1 - e, 0.0)] + [(x1 - e - 0.055 - (w - 2 * e - 0.11) * i / n, 0.0 + 0.048 * min(1, 4 * math.sin(math.pi * i / n) ** 0.8)) for i in range(n + 1)]
    p.append(grain(extrude("apron", arch, 0.018, mat, at=F + 0.002, bevel=0.0012), "x", s + 4)); p.append(box("dark", (x0 + e, F + 0.020, foot - 0.02), (x1 - e, B - 0.02, T - 0.0005), "wood-brown-black", 0)); p.append(box("back", (x0 + e, B - 0.014, 0.04), (x1 - e, B - 0.006, T), "wood-maple", 0))
    gap = 0.0035; z = T - gap; room = T - foot - gap * (len(rows) + 1); share = sum(r[0] for r in rows)
    for i, (h, cols) in enumerate(rows):
        h = room * h / share; x = x0 + e + gap; wide = w - 2 * e - gap * (len(cols) + 1)
        for j, c in enumerate(cols):
            a, b = x, x + wide * c / sum(cols); p.append(board("front", (a, F, z - h), (b, F + 0.019, z), mat, "z" if doors else "x", 0.0035, s + 11 + 5 * i + j))
            if doors:
                m = 0.055; q = [(a + m, z - m), (b - m, z - m), (b - m, z - h + m), (a + m, z - h + m)]
                p.append(mitred("bead", [(0, 0.0002), (0, 0.004), (0.004, 0.006), (0.012, 0.003), (0.015, 0.0002)], (b - a) / 2 - m, h / 2 - m, mat, seed=s)); place(p[-1], ((a + b) / 2, F, z - h / 2)); p.append(wood_knob(((a + b) / 2, F, z - 0.10), mat=mat))
            else:
                k = 1 if b - a < 0.42 else knobs; p += [wood_knob((a + (b - a) * t, F, z - h / 2), mat=mat) for t in ((0.5,) if k == 1 else (0.17, 0.83))]
            x = b + gap
        z -= h + gap
    return p


def steel(points, w=0.05, t=0.05, mat="metal-black-powder", across=(1, 0, 0), r=0.005): return bar("steel", points, w, t, mat, across=across, r=r, ease=0.0015)


def tube_of(points, r, mat="metal-black-powder", seg=12, bendr=0.04): return rod("tube", round_corners(points, bendr, 5), r, mat, segments=seg, role="shell")


def art_kit():
    import importlib.util
    s = importlib.util.spec_from_file_location("artkit", ROOT / "assets/art-kit/kit.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def ceiling_grid(name, room, atlas, faces, z, pitch=0.6096, start=(0, 0), wide=0.0238, drop=0.004):
    """White T bars of a hanging ceiling under the tiles, cut to the plan of the room (a list of x, y). start: where one crossing lies. Also an L strip along the walls."""
    parts = []
    def spans(v, axis):
        hit = []
        for a, b in zip(room, room[1:] + room[:1]):
            if (a[axis] > v) != (b[axis] > v): hit.append(a[1 - axis] + (v - a[axis]) * (b[1 - axis] - a[1 - axis]) / (b[axis] - a[axis]))
        hit.sort(); return list(zip(hit[::2], hit[1::2]))
    for axis in (0, 1):
        lo, hi = min(p[axis] for p in room), max(p[axis] for p in room); k = math.ceil((lo - start[axis] + 0.03) / pitch)
        while start[axis] + k * pitch < hi - 0.03:
            v = start[axis] + k * pitch; d = drop - 0.0004 * axis
            for a, b in spans(v, axis):
                lo_, hi_ = ((v - wide / 2, a, z - d), (v + wide / 2, b, z)) if axis == 0 else ((a, v - wide / 2, z - d), (b, v + wide / 2, z)); parts.append(box("t", lo_, hi_, "paint-e6e3dd", bevel=0.0008, role="dynamic"))
            k += 1
    for a, b in zip(room, room[1:] + room[:1]):
        (ax, ay), (bx, by) = a, b; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy); nx, ny = -dy / L * wide, dx / L * wide; area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(room, room[1:] + room[:1]))
        if area < 0: nx, ny = -nx, -ny
        parts.append(box("l", (min(ax, bx, ax + nx, bx + nx), min(ay, by, ay + ny, by + ny), z - drop - 0.0006), (max(ax, bx, ax + nx, bx + nx), max(ay, by, ay + ny, by + ny), z), "paint-e6e3dd", bevel=0.0008, role="dynamic"))
    return join(name, parts)


def tile_ceiling(name, room, atlas, start=(0, 0)):
    """A hanging ceiling for a whole room: fissured tiles instead of paint, and the white bars under them. For room.py."""
    from bl.house import mesh_of, faces, ROOMS, Z
    r = ROOMS[room]; mesh_of(f"{name}-tiles", faces("ceiling", room), "ceiling-tile-fissured", atlas=atlas); ceiling_grid(f"{name}-grid", [tuple(p) for p in r["floor"]], atlas, None, Z[r["level"]] + r["ceiling"], start=start)


def stick(lo, hi, mat="lumber-spruce", seed=1, bevel=0.0025, atlas=None, **kw):
    """A rough board with the grain along its longest side."""
    d = [b - a for a, b in zip(lo, hi)]; o = board("stick", lo, hi, mat, "xyz"[d.index(max(d))], bevel, seed, **kw)
    if atlas: o["atlas"] = atlas
    return o


def lumber_shelf(W, D, levels, H, posts=3, deck="plywood-fir"):
    """Home made storage shelves: 2x4 posts, 2x4 rails on edge, plywood on top of them. Back at y=D/2."""
    p = []; t, w = 0.038, 0.089; X, Y = W / 2, D / 2; n = 0
    for i in range(posts):
        x = -X + (W - t) * i / (posts - 1)
        for y in (-Y, Y - w): n += 1; p.append(stick((x, y, 0), (x + t, y + w, H), seed=n))
        for z in levels: n += 1; p.append(stick((x + (t if i < posts - 1 else -t), -Y + t, z - w), (x + (2 * t if i < posts - 1 else 0), Y - t, z - 0.0005), seed=n))
    for z in levels:
        for y in (-Y - t + 0.0005, Y - w - t): n += 1; p.append(stick((-X, y, z - w), (X, y + t - 0.0005, z + (0.012 if y < 0 else -0.0005)), seed=n))
        k = max(1, round(W / 1.22)); p += [board("deck", (-X + W * j / k + 0.001, -Y, z), (-X + W * (j + 1) / k - 0.001, Y - w, z + 0.012), deck, "x", 0.001, n + j) for j in range(k)]
    return fuse("shelves", p)
