"""A snake plant: eight stiff leaves with yellow edges that start narrow and folded, open wide, and end in a point. White ribbed pot on a saucer.
Seen from the desk side (-Y): one leaf leans far out to the right, the tallest stands straight."""
from bl.common import *
from potted import *

LONG = curve_of([(0, 0.30), (0.12, 0.22), (0.32, 0.34), (0.55, 0.78), (0.70, 1.0), (0.84, 0.86), (0.95, 0.34), (1, 0)])
WIDE = curve_of([(0, 0.34), (0.12, 0.42), (0.35, 0.86), (0.55, 1.0), (0.76, 0.80), (0.92, 0.34), (1, 0)])


def build():
    pot("ceramic-white", 0.047, 0.060, 0.108, belly=0.0085, ripple=2, wall=0.006, z=0.007, segments=56, inside=0.05); saucer("ceramic-white", 0.066, 0.014); soil(0.100, 0.053, 5); B = Green(); z = 0.097
    for v in bpy.data.objects["pot"].data.vertices:         # two soft rings
        r, t = math.hypot(v.co.x, v.co.y), (v.co.z - 0.007) / 0.108
        if 0.05 < t < 0.95 and r > 0.0475 + 0.013 * t: k = 1 + 0.0022 * math.cos(4 * math.pi * t) / r; v.co.x *= k; v.co.y *= k
    # azimuth (0 = right, 90 = back), lean from upright, length, width, outline, how far it bends outward, twist, turned to the viewer
    for i, (az, lean, L, W, shape, droop, tw, front) in enumerate(((70, 1, 0.447, 0.047, LONG, 0.04, 0.30, 0.9), (28, 24, 0.395, 0.045, LONG, 0.02, -0.25, 0.75), (-40, 14, 0.262, 0.062, WIDE, 0.12, 0.10, 0.8), (165, 10, 0.275, 0.034, WIDE, 0.38, 0.4, 0.3), (2, 24, 0.285, 0.052, LONG, 1.25, 0.15, 0.25), (-18, 52, 0.165, 0.032, WIDE, 0.30, 0.1, 0.1), (205, 18, 0.180, 0.040, WIDE, 0.85, -0.2, 0.5), (238, 42, 0.135, 0.032, WIDE, 0.55, 0.3, 0.2), (95, 24, 0.250, 0.040, WIDE, 0.45, -0.2, 0))):
        a, q = math.radians(az), math.radians(lean); out = Vector((math.cos(a), math.sin(a), 0)); f = out * math.sin(q) + UP * math.cos(q); face = (-out * math.cos(q) + UP * math.sin(q)).lerp(Vector((0.1, -1, 0.15)), front); r = 0.010 + 0.006 * (i % 3)
        B.leaf(out * r + UP * z, f, face, L, W, shape, i * 5 + 2, nx=3, ny=14, fold=0.34, droop=droop, wave=0.03, ripples=2, thick=0.0019, follow=True, twist=tw)
    B.done("leaves", "leaf-snake-gold", angle=60)
    lo = min(v.co.x for v in bpy.data.objects["leaves"].data.vertices); hi = max(v.co.x for v in bpy.data.objects["leaves"].data.vertices); lo = min(lo, -0.066); y = [v.co.y for v in bpy.data.objects["leaves"].data.vertices] + [-0.066, 0.066]
    for o in bpy.data.objects: o.data.transform(Matrix.Translation((-(lo + hi) / 2, -(min(y) + max(y)) / 2, 0)))
    print("path pot at", -(lo + hi) / 2, -(min(y) + max(y)) / 2)
