"""The sheet metal body shared by the fire table and the box for its gas bottle: corner posts, rails, and panels set back between them."""
import sys
from bl.common import *
from porchkit import *

BRONZE = "powder-bronze-outdoor"


def body(hw, hd, z0, z1, post=0.042, rail=0.045, back=0.007, mat=BRONZE):
    """Four posts and eight rails around four panels, with a dark floor. Its feet reach z=0."""
    p = [prism("post", [(z0, post / 2 - 0.001, post / 2 - 0.001, 0.004), (z0 + 0.001, post / 2, post / 2, 0.005), (z1, post / 2, post / 2, 0.005)], mat, center=(s * (hw - post / 2), t * (hd - post / 2))) for s in (-1, 1) for t in (-1, 1)]
    for z in (z0 + 0.006, z1 - rail):
        for t in (-1, 1): p.append(box("rail", (-hw + post - 0.004, min(t * (hd - 0.0015), t * (hd - 0.022)), z), (hw - post + 0.004, max(t * (hd - 0.0015), t * (hd - 0.022)), z + rail), mat, bevel=0.002))
        for s in (-1, 1): p.append(box("rail", (min(s * (hw - 0.0015), s * (hw - 0.022)), -hd + post - 0.004, z), (max(s * (hw - 0.0015), s * (hw - 0.022)), hd - post + 0.004, z + rail), mat, bevel=0.002))
    for t in (-1, 1): p.append(box("panel", (-hw + 0.02, min(t * (hd - back), t * (hd - back - 0.004)), z0 + 0.012), (hw - 0.02, max(t * (hd - back), t * (hd - back - 0.004)), z1 - 0.004), mat, bevel=0))
    for s in (-1, 1): p.append(box("panel", (min(s * (hw - back), s * (hw - back - 0.004)), -hd + 0.02, z0 + 0.012), (max(s * (hw - back), s * (hw - back - 0.004)), hd - 0.02, z1 - 0.004), mat, bevel=0))
    for s in (-1, 1):
        for t in (-1, 1): p.append(turned("foot", [(0, 0), (0.0145, 0), (0.0155, 0.001), (0.0155, 0.007), (0.006, 0.008), (0.006, z0 + 0.002)], "plastic-black-matte", 16)); p[-1] = place(p[-1], (s * (hw - post / 2), t * (hd - post / 2), 0))
    p.append(box("floor", (-hw + 0.02, -hd + 0.02, z0 + 0.014), (hw - 0.02, hd - 0.02, z0 + 0.018), mat, bevel=0)); return p


def loft(name, rings, mat, role="shell", angle=30, closed=False):
    """A surface through closed rings of points, all with the same number of points."""
    bm = bmesh.new(); L = [[bm.verts.new(p) for p in r] for r in rings]; n = len(L[0])
    for a, b in zip(L, L[1:] + (L[:1] if closed else [])):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    o = finish(name, bm, mat, role, angle); world_uv(o); return o
