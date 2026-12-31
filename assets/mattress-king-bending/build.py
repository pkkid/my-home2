"""King mattress in a white fitted sheet. The cloth is stretched over the edges, puckers at the four corners where the elastic pulls, and wrinkles a little on
top. An even ring of points every 3.5 cm along the bed lets it bend with the adjustable base."""
import math
from bl.common import *
from mathutils import Vector
import clothkit as cloth
from clothkit import wobble

X, Y, H, R = .965, 1.015, .270, .042


def warp(p):
    """Rounds the corners seen from above, sags a little between them, and lays soft creases."""
    c = .075; q = p.copy(); ax, ay = max(0, abs(p.x) - (X - c)), max(0, abs(p.y) - (Y - c)); d = math.hypot(ax, ay)
    if d > c: q.x, q.y = math.copysign(X - c + ax / d * c, p.x), math.copysign(Y - c + ay / d * c, p.y)
    top = min(1, max(0, (p.z - .20) / .06)); side = 1 - top; far = math.hypot(X - abs(p.x), Y - abs(p.y)); corner = math.exp(-(far / .24) ** 2)
    a = math.atan2(Y - abs(p.y) + .06, X - abs(p.x) + .06); ridge = lambda t: 1 - abs(math.sin(t)) ** .6
    ray = ridge(a * 9 + 1.3 * (p.x > 0) + 2.1 * (p.y > 0) + wobble((p.x, p.y, 7), .2, 1.2, 1)) - .35                              # tension folds that run out from each corner
    crease = max(0, wobble((p.x * 1.3 + p.y * .6, p.y * .35 - p.x * .2, 2), .055, 1, 8)) ** 1.5 * (.4 + .6 * max(0, wobble((p.x, p.y, 4), .3, 2, 6)))      # and a few where people sleep
    shown = min(1, max(0, (p.y - .45) / .15)); crease *= shown; q.z += top * (-.004 + .0035 * (1 - (p.x / X) ** 4) + wobble((p.x * .7, p.y * 1.4, 0), .16, .0045, 2) * shown + .0085 * ray * corner * min(1, far / .07) + .024 * crease)
    out = Vector((max(0, abs(p.x) - X + R) * math.copysign(1, p.x), max(0, abs(p.y) - Y + R) * math.copysign(1, p.y), 0))
    if out.length > 1e-4:                                    # sides: barrel shaped, with upright gathers near the corners, tucked in at the bottom
        out.normalize(); along = p.y if abs(out.x) > abs(out.y) else p.x; end = (Y if abs(out.x) > abs(out.y) else X) - abs(along); b = math.sin(math.pi * min(1, max(0, p.z) / H)) ** .7; near = math.exp(-(end / .26) ** 2)
        slant = along + (H - p.z) * .55 * math.copysign(1, along) * near
        q += out * side * (-.008 + .005 * b + wobble((along * .5, p.z * 1.6, 3), .10, .009, 5) * b + .0110 * near * (ridge(slant * 34 + .6 * math.sin(along * 19)) - .4) * b)
        if p.z < .03: q -= out * .012 * (1 - p.z / .03)
    return q


def build():
    o = cloth.block("mattress", (-X, -Y, -.0123), (X, Y, H), R, "fabric-percale-white", step=(.074, .035, .035), skip=("-z",)); o["role"] = "dynamic"
    bm = bmesh.new(); bm.from_mesh(o.data); fine = lambda f: f.calc_center_median().y > .52                                       # what shows above the duvet gets twice the points
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.link_faces and all(fine(f) for f in e.link_faces)], cuts=1, use_grid_fill=True)
    for v in bm.verts: v.co = warp(v.co)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free(); cloth.shade(o); cloth.lay(o)
