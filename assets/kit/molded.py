"""Upholstery as one soft body: a shape is a function of space (negative inside), blended with round joints, and turned into a mesh.
Used by the furniture of the dining room."""
import math
import numpy as np
import openvdb as vdb
from bl.common import *
import cushionkit as soft


def ease(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def least(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)      # joined, with a round inner corner of about k
def most(a, b, k): return -least(-a, -b, k)                                                                            # what two shapes share, with a round edge


def block(X, Y, Z, lo, hi, r):
    """A box with round edges."""
    c = [(a + b) / 2 for a, b in zip(lo, hi)]; h = [(b - a) / 2 - r for a, b in zip(lo, hi)]; q = [np.abs(p - m) - n for p, m, n in zip((X, Y, Z), c, h)]
    return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum.reduce(q), 0) - r


def waves(X, Y, Z, size, amount, seed=0):
    """Slow unevenness."""
    r = np.random.default_rng(seed); out = 0
    for _ in range(7): d = r.normal(size=3); d *= 2 * math.pi / (size * np.linalg.norm(d)) * r.uniform(0.7, 1.5); out = out + np.sin(X * d[0] + Y * d[1] + Z * d[2] + r.uniform(0, 6.28))
    return out * amount / 3


def solid(name, shape, lo, hi, mat, triangles, step=0.008, hide=None):
    """The surface where shape(X, Y, Z) is zero."""
    pad = 3 * step; ax = [np.arange(a - pad, b + pad, step) for a, b in zip(lo, hi)]; V = shape(*np.meshgrid(*ax, indexing="ij")).astype(np.float32); g = vdb.FloatGrid(background=float(3 * step)); g.copyFromArray(np.clip(V, -3 * step, 3 * step)); pts, tris, quads = g.convertToPolygons(isovalue=0.0, adaptivity=0.0)
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(pts, float) * step + [a[0] for a in ax]).tolist(), [], np.asarray(quads).tolist() + np.asarray(tris).tolist()); me.update(); o = add(name, me, mat)
    bm = bmesh.new(); bm.from_mesh(me); vol = bm.calc_volume(signed=True)
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); soft.relax(o, 3); world_uv(o); soft.shade(o); soft.reduce(o, triangles, hide=hide); return o
