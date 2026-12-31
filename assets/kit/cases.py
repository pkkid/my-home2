"""Dressers, nightstand, and dresser mirrors of the two kids' rooms. Drawers stay closed, so behind the fronts there is only a dark box."""
from kidkit import *

LIGHT, DARK, GAP = "wood-acacia-weathered", "wood-acacia-espresso", "wood-brown-black"


def bar_pull(x, z, y, length=0.150):
    """A square black bar on two flared feet."""
    M = "metal-black-powder"; h, d = 0.0050, 0.0050; out = 0.028; p = [box("pull", (x - length / 2, y - out - d, z - h), (x + length / 2, y - out + d, z + h), M, 0.0012, role="dynamic")]
    for s in (-1, 1):
        a = x + s * (length / 2 - 0.0075); p.append(box("post", (a - 0.0052, y - out + d * 0.6, z - 0.0052), (a + 0.0052, y + 0.0004, z + 0.0052), M, 0.0008, role="dynamic")); p.append(box("foot", (a - 0.0095, y - 0.0040, z - 0.0095), (a + 0.0095, y + 0.0003, z + 0.0095), M, 0.0012, role="dynamic")); p.append(box("tip", (a - 0.0080, y - out - d - 0.0016, z - 0.0066), (a + 0.0080, y - out + d + 0.0012, z + 0.0066), M, 0.0014, role="dynamic"))
    return p


def notch_front(lo, hi, row, seed, pull):
    """A dark drawer front with a finger notch in its upper edge and a thin silver bar along the lip of the notch."""
    o = plank("front", lo, hi, DARK, "x", "-y", row, seed=seed, edge=0.0024, every=0.10); x, y, z = (lo[0] + hi[0]) / 2, lo[1], hi[2]; w = pull / 2; cut(o, (x - w, y - 0.01, z - 0.020), (x + w, hi[1] + 0.01, z + 0.01)); harden(o, 40)
    return [o, box("lip", (x - w + 0.0006, y - 0.0052, z - 0.0202), (x + w - 0.0006, y + 0.0015, z - 0.0148), "metal-aluminum-satin", 0.0008, role="dynamic")]


def dark_case(W, D, H, rows, seed=1, leg=0.074, top=0.034, floor=0.085, gap=0.0055):
    """Block corner posts that run up through the case, a top with crosswise end boards, recessed fronts. rows: from the top, (height share, [width shares], pull length)."""
    F, B = -D / 2, D / 2; X = W / 2; p = []; T = H - top; IN = X - leg - 0.0008
    for s in (-1, 1):
        for y0, y1, k in ((F, F + leg, 0), (B - leg * 0.8, B, 1)): p.append(plank("post", (s * X, y0, 0), (s * (X - leg), y1, T - 0.0006), DARK, "z", "-y" if not k else ("x" if s > 0 else "-x"), 2 + s + 4 * k, seed=seed + 9 + s + 3 * k, edge=0.0034, every=0.12))
        for i in range(3): h = (T - floor + 0.01) / 3; p.append(plank("side", (s * (X - 0.008), F + leg + 0.0006, floor - 0.01 + i * h + 0.0008), (s * (X - 0.028), B - leg * 0.8 - 0.0006, floor - 0.01 + (i + 1) * h - 0.0008), DARK, "y", "x" if s > 0 else "-x", 5 * i + 2 + s, seed=seed + 20 + i * 2 + s, edge=0.0016, every=0.14))
        p.append(plank("end", (s * X, F, T), (s * (X - leg - 0.002), B, H), DARK, "y", "z", 7 + s, seed=seed + 30 + s, edge=0.0034, every=0.09))
    n = max(2, round(D / 0.125)); w = D / n
    for i in range(n): p.append(plank("top", (-X + leg + 0.0024, F + i * w + 0.0002, T + 0.0004 * (i % 2)), (X - leg - 0.0024, F + (i + 1) * w - 0.0002, H - 0.0003 * (i % 2)), DARK, "x", "z", (3, 8, 12, 1, 6)[i % 5], seed=seed + 40 + i, edge=0.0034 if i == 0 else 0.0012, every=0.09))
    p.append(plank("plinth", (-IN, F + 0.012, floor - 0.030), (IN, F + 0.036, floor - 0.001), DARK, "x", "-y", 4, seed=seed + 50)); p.append(box("case", (-X + 0.03, F + 0.0345, floor - 0.028), (X - 0.03, B - 0.012, T - 0.001), GAP, 0)); fy = F + 0.0095
    z = T - gap; room = T - floor - gap * (len(rows)) - 0.002
    for k, (share, cols, pull) in enumerate(rows):
        h = room * share; x = -IN + gap * 0.6; wide = 2 * IN - gap * (len(cols) - 1) - gap * 1.2
        for j, c in enumerate(cols): p += notch_front((x, fy, z - h), (x + wide * c, fy + 0.022, z), (1, 5, 9, 11, 3, 7, 0)[(k * 3 + j) % 7], seed + 60 + 7 * k + j, pull); x += wide * c + gap
        z -= h + gap
    fuse("case", p)


def light_dresser(W, D, H):
    F, B, X = -D / 2, D / 2, W / 2; T = H - 0.036; st = 0.062; p = []; fy = F + 0.011; z0 = 0.095
    for s in (-1, 1):
        p.append(plank("stile", (s * X, F + 0.002, 0), (s * (X - st), F + 0.060, T - 0.0005), LIGHT, "z", "-y", 4 + 4 * (s > 0), seed=3 + s, edge=0.003, every=0.09)); p.append(plank("rear", (s * X, B - 0.05, 0), (s * (X - 0.05), B, T - 0.0005), LIGHT, "z", "x" if s > 0 else "-x", 2 + s, seed=6 + s, every=0.14))
        for i in range(6): h = (T - 0.08) / 6; p.append(plank("side", (s * (X - 0.005 - 0.0008 * (i % 2)), F + 0.0606, 0.08 + i * h + 0.0012), (s * (X - 0.026), B - 0.0506, 0.08 + (i + 1) * h - 0.0012), LIGHT, "y", "x" if s > 0 else "-x", (i * 5 + 3 * (s > 0)) % 14, seed=20 + i * 2 + s, edge=0.002, every=0.12))
    w = D / 3
    for i in range(3): p.append(plank("top", (-X, F + i * w + 0.0003, T), (X, F + (i + 1) * w - 0.0003, H - 0.0004 * (i % 2)), LIGHT, "x", "z", (6, 1, 11)[i], seed=30 + i, edge=0.0034 if i == 0 else 0.0014, every=0.07))
    p.append(box("case", (-X + 0.03, F + 0.034, z0 - 0.02), (X - 0.03, B - 0.012, T - 0.001), GAP, 0)); p.append(plank("plinth", (-X + st, F + 0.020, z0 - 0.035), (X - st, F + 0.038, z0 - 0.002), LIGHT, "x", "-y", 9, seed=35))
    IN = X - st - 0.003; r = random.Random(8); nb = 3; gap = 0.0055; h = (T - 0.006 - z0 - 2 * gap) / 3; cuts = {}; last = 0.004
    for row in range(3):                                    # every drawer front is three planks; where the two columns meet, their ends run in a crooked line
        top = T - 0.006 - row * (h + gap); bounds = [top - h * q for q in (0, 0.24 if row == 0 else 0.42, 0.62 if row == 0 else 0.70, 1)]; xs = [last]
        for _ in range(nb): last = max(-0.013, min(0.013, last + r.choice((-1, 1)) * r.uniform(0.004, 0.012))); xs.append(last)
        for i in range(nb):
            hi, lo = bounds[i], bounds[i + 1]; mid, lean = (xs[i] + xs[i + 1]) / 2, (xs[i] - xs[i + 1]); y = fy + (0, 0.0022, 0.0008, 0.0016)[(i + row * 2) % 4]; g = 0.0007
            p.append(plank("front", (-IN, y, lo + g), (mid - 0.0030, fy + 0.022, hi - g), LIGHT, "x", "-y", (row * 5 + i * 3 + 1) % 14, seed=50 + row * 9 + i, edge=0.0024, ends=(0, lean), every=0.07)); p.append(plank("front", (mid + 0.0030, y + 0.0006, lo + g), (IN, fy + 0.022, hi - g), LIGHT, "x", "-y", (row * 3 + i * 5 + 6) % 14, seed=70 + row * 9 + i, edge=0.0024, ends=(lean, 0), flip=i == 1, every=0.07))
        for s in (-1, 1): p += bar_pull(s * IN * 0.50, top - h * (0.50 if row == 0 else 0.30), fy + 0.002)
    fuse("case", p)


def mirror(W, D, H, mat, sides, top, glass0, seed=1, lip=0.012, boards=1):
    """A frame that stands on the dresser and leans on the wall. The glass lies behind a small inner lip."""
    X, F, B = W / 2, -D / 2, D / 2; p = []; f1 = F + 0.026; low = glass0 / 2 if boards == 2 else 0
    for s in (-1, 1): p.append(plank("stile", (s * X, F, 0), (s * (X - sides), f1, H - top - 0.0004), mat, "z", "-y", 3 + 4 * (s > 0), seed=seed + s, edge=0.003)); p.append(plank("lip", (s * (X - sides + 0.0004), F + 0.0065, glass0 + 0.0004), (s * (X - sides - lip), f1, H - top - 0.0006), mat, "z", "-y", 9 + s, seed=seed + 5 + s, edge=0.0024, every=0.12))
    p.append(plank("rail", (-X, F, H - top), (X, f1, H), mat, "x", "-y", 1, seed=seed + 10, edge=0.003)); p.append(plank("lip", (-X + sides + lip, F + 0.0068, H - top + 0.0002), (X - sides - lip, f1, H - top - lip), mat, "x", "-y", 5, seed=seed + 11, edge=0.0024, every=0.12)); p.append(plank("lip", (-X + sides + lip, F + 0.0068, glass0 - 0.0002), (X - sides - lip, f1, glass0 + lip), mat, "x", "-y", 6, seed=seed + 12, edge=0.0024, every=0.12))
    p.append(plank("rail", (-X + sides + 0.0004, F + 0.0010, low + 0.0008), (X - sides - 0.0004, f1, glass0), mat, "x", "-y", 11, seed=seed + 13, edge=0.003))
    if boards == 2: p.append(plank("rail", (-X + sides + 0.0004, F + 0.0020, 0.0005), (X - sides - 0.0004, f1, low), mat, "x", "-y", 8, seed=seed + 14, edge=0.003))
    p.append(box("back", (-X + 0.012, f1 - 0.004, 0.012), (X - 0.012, B, H - 0.012), "wood-brown-black", 0.001)); fuse("frame", p); y = F + 0.0135; a, z0, z1 = X - sides - 0.004, glass0 + 0.004, H - top - 0.004
    me = bpy.data.meshes.new("mirror"); me.from_pydata([(-a, y, z0), (a, y, z0), (a, y, z1), (-a, y, z1)], [], [(0, 1, 2, 3)]); world_uv(add("mirror", me, "mirror-silver", role="mirror"))
