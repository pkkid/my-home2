"""Finds things that hang over the edge of what they stand on, or float above it. Part of every room build, and by itself, without building anything:

    pipeline/run.sh standing <chunk> ...

Looks straight down from every point an item touches its shelf, table, or floor with. What hangs on a wall or a ceiling is left out, and so are
large pieces, soft things, and what stands in a fridge or a closet. Bottles in a rack touch it in a few places only, so they show up here although they are fine.
"""
import bpy, re
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SINK, GAP, NEAR, SLOT = 0.015, 0.006, 0.12, 0.032                        # soft things may sink in this far, a gap this small is no gap, and what has nothing this near below it hangs on a wall

SOFT = "pillow|throw|duvet|sham|curtain|towel|window|split|valve|(wall|corner)-shelf|bracket"      # lies on uneven things, or hangs


def standing(items):
    """items: the placed pieces, before anything is joined. Returns lines to print."""
    bpy.context.view_layer.update(); bad = []; owner = {o.name: p.id for p in items for o in p.objects.values()}; all_ = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.get("role") == "blocker" or not o.data.polygons: continue
        box = [o.matrix_world @ Vector(c) for c in o.bound_box]; all_.append([o, owner.get(o.name), [min(c[k] for c in box) for k in range(3)], [max(c[k] for c in box) for k in range(3)], None])
    def drop(q, me, reach):
        """How far below q the next thing is that is not part of the same item."""
        best = None
        for e in all_:
            o, whose, lo, hi, tree = e
            if whose == me or not (lo[0] <= q.x <= hi[0] and lo[1] <= q.y <= hi[1] and lo[2] <= q.z + SINK and hi[2] >= q.z - reach - 0.001): continue
            if tree is None: tree = e[4] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
            hit = tree.ray_cast(q + Vector((0, 0, SINK)), Vector((0, 0, -1)), SINK + reach)
            if hit[0] and (best is None or hit[3] - SINK < best): best = hit[3] - SINK
        return best
    def under(q, me):
        """The same, but a foot over a slot is held when there is something on both sides of the slot. Over an edge there is something on one side only."""
        best = drop(q, me, NEAR)
        for way in (Vector((SLOT, 0, 0)), Vector((0, SLOT, 0))):
            if best is not None and best < GAP: break
            a, b = drop(q + way, me, NEAR), drop(q - way, me, NEAR)
            if a is not None and b is not None and max(a, b) < GAP: best = max(a, b)
        return best
    for p in items:
        if p.spec.get("origin") in ("wall", "ceiling") or "mount" in p.item and p.spec.get("origin") != "floor": continue
        if "size" not in p.item or max(p.item["size"][:2]) > 0.75 or re.search(SOFT, p.item["asset"]): continue
        P = [o.matrix_world @ v.co for o in p.objects.values() if o.type == "MESH" and o.get("role") not in ("blocker", "plant") for v in o.data.vertices]
        if not P: continue
        low = min(q.z for q in P); feet = {}
        for q in P:
            if q.z < low + 0.003: feet.setdefault((round(q.x / 0.008), round(q.y / 0.008)), q)
        feet = [Vector((q.x, q.y, low)) for q in feet.values()]; feet = feet[::max(1, len(feet) // 250)]; d = [under(q, p.id) for q in feet]; held = sum(v is not None and v < GAP for v in d); found = [v for v in d if v is not None]
        if not found: continue
        if not held: bad.append(f"  FLOATS: {p.id}, {min(found) * 100:.1f} cm above what is below it")
        elif held < 0.88 * len(d): bad.append(f"  OVER THE EDGE: {p.id}, {1 - held / len(d):.0%} of its underside")
    return bad
