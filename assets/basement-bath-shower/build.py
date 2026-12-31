"""Corner shower: white pan, chrome frame, frosted glass, and a door on the slanted side."""
from lowerkit import *
import bathkit as B


CH, G = "metal-chrome-brushed", "glass-shower-haze"
Q = [(-0.464, 0.295), (-0.464, 0.045), (-0.124, -0.295), (0.464, -0.295), (0.464, 0.295)]; LOW, TOP = 0.105, 1.955


def bar_(a, b, w=0.028, t=0.026, mat=CH): return bar("bar", [a, b], w, t, mat, across=(0, 0, 1) if abs(a[2] - b[2]) < 0.01 else (1, 0, 0), r=0.004, role="dynamic")


def glass(name, a, b, z0, z1, m=0.012):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); a, b = a + d * m, b - d * m; n = Vector((-d.y, d.x)) * 0.0025; o = bpy.data.meshes.new(name); V = [(*(p + n * s), z) for s in (-1, 1) for z in (z0, z1) for p in (a, b)]
    o.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); return add(name, o, G, role="glass")


def build():
    ins = lambda d: B.inset(P, d); P = B.poly([(-0.464, 0.295), (-0.464, 0.030), (-0.139, -0.295), (0.464, -0.295), (0.464, 0.295)], [0.004, 0.03, 0.03, 0.004, 0.004], 5)
    B.stack("pan", [(ins(0.004), 0), (ins(0), 0.004), (ins(0), 0.090), (ins(0.004), 0.098), (ins(0.010), 0.100), (ins(0.046), 0.100), (ins(0.054), 0.097), (ins(0.064), 0.080), (ins(0.085), 0.048), (ins(0.10), 0.043), (ins(0.22), 0.040)], "acrylic-white", angle=50)
    B.turned("drain", [(0, 0.001), (0.038, 0.001), (0.042, 0), (0.042, -0.004)], CH, 28, at=(0.03, 0.02, 0.0415))
    e = 0.018; q = [(-0.464 + e, 0.294), (-0.464 + e, 0.045 + e * 0.41), (-0.124 + e * 0.41, -0.295 + e), (0.463, -0.295 + e)]; f = []
    for x, y in q: f.append(bar_((x, y, LOW - 0.004), (x, y, TOP + 0.02), 0.026, 0.026))
    for i, (a, b) in enumerate(zip(q, q[1:])):
        for z in (LOW + 0.008, TOP + 0.004): f.append(bar_((*a, z), (*b, z), 0.030, 0.024))
        if i != 1: glass(f"glass-{i}", a, b, LOW + 0.02, TOP - 0.008)
    fuse("frame", f)
    h, t = Vector(q[2]), Vector(q[1]); u = (t - h).normalized(); a, b = h + u * 0.024, t - u * 0.022; z0, z1 = LOW + 0.030, TOP - 0.018; d = [bar_((*a, z0), (*a, z1), 0.022, 0.018), bar_((*b, z0), (*b, z1), 0.022, 0.018), bar_((*a, z0 + 0.009), (*b, z0 + 0.009), 0.022, 0.018), bar_((*a, z1 - 0.009), (*b, z1 - 0.009), 0.022, 0.018)]
    n = Vector((-1, -1)).normalized(); c = b - u * 0.045
    for s in (1, -1): w = [(*(c + n * s * r), z) for r, z in ((0.004, 0.92), (0.040, 0.92), (0.040, 1.10), (0.004, 1.10))]; d.append(rod("pull", bend(w, 4), 0.0055, CH, segments=8))
    door = fuse("door", d); g = glass("door-glass", a, b, z0 + 0.018, z1 - 0.018, 0.008); at = Vector((*h, 0))
    for o in (door, g): B.pivot(o, at)
