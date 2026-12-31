"""The garden shed for the blockout: a hollow shell with real openings, and its bare 2x4 frame inside.
Everything comes from house/layout/shed.json. Lengths are meters, z up. Used by blockout.py."""
import manifold3d as mf
import numpy as np
from shell import block

SKIN, STUD, THIN, EVERY = 0.015, 0.089, 0.038, 0.406      # siding or sheathing, a 2x4 on edge, its thickness, 16 inches
FRAME = 2 * SKIN + STUD                                    # from the outside of the wall to the face of the studs


def faces(m): q = m.to_mesh(); return np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)]


def shed_parts(shed):
    """(meshes, boxes) in the form blockout.py keeps them: shell, studs, plates, rafters, and what bodies bump into."""
    xs, ys = zip(*shed["outline"]); x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); mid = (x0 + x1) / 2; H = shed["heights"]; floor, plate = H["floor"], H["wall_top"]
    fall = (H["ridge"] - H["eave"]) / (x1 - mid + 0.2); under = lambda x: H["ridge"] - 0.1 - fall * abs(x - mid)      # the underside of the roof
    def body(t, z0):
        """The shed as a solid, t smaller all around, from z0 up."""
        a, b = x0 + t, x1 - t; drop = 0.003 + t * 1.3; p = np.array([(a, z0), (b, z0), (b, under(b) - drop), (mid, under(mid) - drop), (a, under(a) - drop)])
        return mf.Manifold.extrude(mf.CrossSection([p]), y1 - y0 - 2 * t).rotate((90, 0, 0)).translate((0, y1 - t, 0))
    holes, gaps = [], {"right": [], "back": [], "front": []}      # gaps: what the studs leave free on each wall, along the wall and up
    for o in shed["openings"]:
        wall = o["wall"].split(" ")[0]; door = "door" in o["kind"]; c = 0 if door else o["casing"]; mid_ = o["center"][1 if wall == "right" else 0]; a, b, z, t = mid_ - o["width"] / 2 + c, mid_ + o["width"] / 2 - c, floor if door else o["bottom"] + c, o["top"] - c
        holes.append(block(x1 - 0.1, x1 + 0.1, a, b, z, t) if wall == "right" else block(a, b, *((y1 - 0.1, y1 + 0.1) if wall == "back" else (y0 - 0.1, y0 + 0.1)), z, t)); gaps[wall].append((a, b, z, t, door))
    cut = mf.Manifold.batch_boolean(holes, mf.OpType.Add); inner = body(SKIN, floor - SKIN)
    meshes = [("shed", "outside", faces(body(0, H["ground_front"] - 0.3) - inner - cut)), ("tan", "shed", faces(inner - body(2 * SKIN, floor) - cut))]
    boxes = []; low, high = floor + THIN, plate - 2 * THIN
    def wall(put, a, b, gaps, gable=False):
        """One framed wall from a to b. put(from, to, bottom, top) places a piece of wood in it."""
        doors = [g for g in gaps if g[4]]; ends = [a, *[v for g in doors for v in g[:2]], b]
        for p, q in zip(ends[::2], ends[1::2]): put(p, q, floor, low)
        put(a, b, high, plate); studs = [a + THIN / 2 + i * EVERY for i in range(int((b - a - THIN) / EVERY) + 1)] + [b - THIN / 2]
        kings = [v for g in gaps for v in (g[0] - THIN / 2, g[1] + THIN / 2)]
        for s in kings + [s for s in studs if all(abs(s - k) > THIN for k in kings)]:
            g = next((g for g in gaps if g[0] < s < g[1]), None)
            for z, t in ([(low, g[2] - THIN), (g[3] + STUD, high)] if g else [(low, high)]):
                if t - z > 0.06 and not (g and g[4] and z == low): put(s - THIN / 2, s + THIN / 2, z, t)
        for g in gaps:
            if not g[4]: put(g[0], g[1], g[2] - THIN, g[2])
            if high - g[3] > 0.02: put(g[0], g[1], g[3], min(high, g[3] + STUD))
        if gable:
            for s in studs:
                t = min(under(s - THIN / 2), under(s + THIN / 2)) - 0.05
                if t - plate > 0.06: put(s - THIN / 2, s + THIN / 2, plate, t)
    side = lambda x: lambda p, q, z, t: boxes.append(("wood", x, (p + q) / 2, z, STUD, q - p, t - z, 0, False))
    end = lambda y: lambda p, q, z, t: boxes.append(("wood", (p + q) / 2, y, z, q - p, STUD, t - z, 0, False))
    s = 2 * SKIN; m = s + STUD / 2; wall(side(x1 - m), y0 + s, y1 - s, gaps["right"]); wall(side(x0 + m), y0 + s, y1 - s, [])
    wall(end(y0 + m), x0 + FRAME, x1 - FRAME, gaps["front"], True); wall(end(y1 - m), x0 + FRAME, x1 - FRAME, gaps["back"], True)
    n = round((y1 - y0 - 2 * s - THIN) / 0.61); top = 0.045
    for i in range(n + 1):                     # rafters, 24 inches apart, on a ridge board
        y = y0 + s + THIN / 2 + (y1 - y0 - 2 * s - THIN) * i / n
        for e in (-1, 1):
            a, b = mid + e * THIN / 2, mid + e * (x1 - mid - s); p = np.array([(a, under(a) - top), (a, under(a) - top - 0.14), (b, under(b) - top - 0.14), (b, under(b) - top)])
            meshes.append(("wood", "shed", faces(mf.Manifold.extrude(mf.CrossSection([p[:: e]]), THIN).rotate((90, 0, 0)).translate((0, y + THIN / 2, 0)))))
    boxes.append(("wood", mid, (y0 + y1) / 2, under(mid) - 0.25, THIN, y1 - y0 - 2 * s, 0.19, 0, False))
    # Bodies meet flat walls at the face of the studs, so nobody catches on the bays or leans out of a window.
    d = gaps["right"][[g[4] for g in gaps["right"]].index(True)]; tall = plate - floor
    for x, a, b in ((x0 + FRAME / 2, y0, y1), (x1 - FRAME / 2, y0, d[0]), (x1 - FRAME / 2, d[1], y1)): boxes.append(("none", x, (a + b) / 2, floor, FRAME, b - a, tall, 0, True))
    for y in (y0 + FRAME / 2, y1 - FRAME / 2): boxes.append(("none", mid, y, floor, x1 - x0, FRAME, tall, 0, True))
    return meshes, boxes
