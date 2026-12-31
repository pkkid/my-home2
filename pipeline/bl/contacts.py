"""The soft dark patch where a loose thing touches what it stands on.

Things that a visitor can pick up or push ("loose" in asset.json, and chairs that slide out) and small flat things on walls, such as outlets, leave no shadow in the light maps, or it would stay behind.
Instead each brings a small picture of how much light it keeps from the surface below it, traced here from its own shape. The browser lays it under the
thing and moves it along, see web/src/engine/contacts.ts.
"""
import base64, math
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SIZE, RAYS, BOUNCE, LIFT = 48, 64, 0.85, 0.001      # BOUNCE: a thing also throws some light back, so what it covers is not quite black
FLOOR, WALL = [Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], [Vector(v) for v in ((1, 0, 0), (0, 0, 1), (0, -1, 0))]      # two ways along the surface, and the way out of it


def picture(tree, lo, hi, base, m, axes):
    """How much of the sky every spot around the thing loses to it, 0 to 255."""
    U, V, N = axes; r = np.random.default_rng(1); out = np.zeros((SIZE, SIZE)); step = (hi - lo + 2 * m) / SIZE
    a, b = np.meshgrid((np.arange(8) + 0.5) / 8, (np.arange(8) + 0.5) / 8); rad, phi = np.sqrt(a.ravel()), b.ravel() * 2 * math.pi
    for j in range(1, SIZE - 1):
        for i in range(1, SIZE - 1):
            u, v = lo[0] - m + (i + 0.5) * step[0], lo[1] - m + (j + 0.5) * step[1]; o = U * u + V * v + N * (base + 0.0005); t = phi + r.random() * 6.283; x, y, z = rad * np.cos(t), rad * np.sin(t), np.sqrt(1 - rad ** 2)
            hits = sum(tree.ray_cast(o, U * x[k] + V * y[k] + N * z[k], 2)[0] is not None for k in range(RAYS)); off = math.hypot(max(lo[0] - u, u - hi[0], 0), max(lo[1] - v, v - hi[1], 0)) / m; e = min(max((1 - off) / 0.6, 0), 1); out[j, i] = hits / RAYS * BOUNCE * e * e * (3 - 2 * e)
    p = np.pad(out, 1, mode="edge"); soft = sum(w * p[1 + y:SIZE + 1 + y, 1 + x:SIZE + 1 + x] for y in (-1, 0, 1) for x in (-1, 0, 1) for w in [(2 - abs(x)) * (2 - abs(y)) / 16]); soft[[0, -1]] = 0; soft[:, [0, -1]] = 0
    return np.round(soft * 255).astype(np.uint8)


def contacts(items):
    """Returns the patches of a room and the pictures they use, one for each kind of thing."""
    bpy.context.view_layer.update(); scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get(); out, pictures, shapes = [], {}, {}
    for p in items:
        if not (p.slide or p.loose or p.flat): continue
        mine = [o for o in p.objects.values() if o.type == "MESH" and o.data.polygons and not o.get("later")]      # later: not there at first, such as milk in a bowl
        if not mine or any(o.parent and o.parent not in mine and o.parent.get("item") != p.id for o in mine): continue      # food in a door hangs on the door, which has no light map
        yaw = math.radians(p.item.get("rotation", 0)); F = Matrix.Translation(p.matrix.translation) @ Matrix.Rotation(yaw, 4, "Z"); axes = WALL if p.flat or p.asset.startswith("pegboard-") else FLOOR; U, V, N = axes
        key = f"{p.asset}|{p.item.get('tilt', 0)}|{p.item.get('roll', 0)}"
        if key not in shapes:
            verts, tris = [], []; back = F.inverted()
            for o in mine: n = len(verts); m = back @ o.matrix_world; verts += [m @ v.co for v in o.data.vertices]; tris += [[n + i for i in q.vertices] for q in o.data.polygons]
            a = np.array([[v.dot(U), v.dot(V), v.dot(N)] for v in verts]); lo, hi = a.min(0), a.max(0); high = hi[2] - lo[2]; m = min(max(high * 0.8, 0.02), 0.35); shapes[key] = (BVHTree.FromPolygons(verts, tris), lo[:2], hi[:2], float(lo[2]), m)
        tree, lo, hi, base, m = shapes[key]; R = F.to_3x3(); names = {o.name for o in p.objects.values()}; down = -(R @ N)
        def ground(u, v, up=0.015, deep=0.045):
            """The surface under a spot, counted from the underside of the thing. None if there is none, or only glass."""
            at = F @ (U * u + V * v + N * (base + up)); left = deep
            for _ in range(24):
                hit, q, _, _, o, _ = scene.ray_cast(graph, at, down, distance=left)
                if not hit: return None
                if o.name in names or o.get("item") == p.id: left -= (q - at).length + 1e-4; at = q + down * 1e-4; continue
                return None if o.get("role") in ("glass", "blocker", "light") else (q - F @ (U * u + V * v + N * base)).dot(-down)
            return None
        mid, half = (lo + hi) / 2, (hi - lo) / 2; found = [g for a in (-0.8, -0.4, 0, 0.4, 0.8) for b in (-0.8, -0.4, 0, 0.4, 0.8) if (g := ground(mid[0] + half[0] * a, mid[1] + half[1] * b)) is not None]
        if len(found) < 5: print(f"  {p.id} stands on nothing that could show a shadow"); continue
        level = float(np.quantile(found, 0.9)); reach = [float(v) for v in (*(lo - m), *(hi + m))]
        if not p.slide:                                      # it ends where the table does
            on = lambda u, v: (g := ground(u, v)) is not None and abs(g - level) < 0.006
            for k in range(4):
                axis, side = k % 2, 1 if k > 1 else -1; edge = float((hi if side > 0 else lo)[axis]); far = edge
                for s in range(1, 9):
                    at = edge + side * m * s / 8; spots = [mid[1 - axis] + half[1 - axis] * q for q in (-0.7, 0, 0.7)]
                    if sum(on(*((at, q) if axis == 0 else (q, at))) for q in spots) < 2: break
                    far = at
                reach[k] = far
        if key not in pictures: pictures[key] = base64.b64encode(picture(tree, lo, hi, base, m, axes).tobytes()).decode()
        within = next((o["within"] for o in mine if o.get("within")), None); r3 = lambda v: [round(float(q), 5) for q in v]
        out.append(dict(item=p.id, zone=mine[0]["zone"], at=r3(F @ (N * (base + level + LIFT))), turn=round(p.item.get("rotation", 0), 2), u=r3(R @ U), v=r3(R @ V), box=r3((*(lo - m), *(hi + m))), reach=r3(reach), picture=key, **({"within": within} if within else {})))
    return out, pictures
