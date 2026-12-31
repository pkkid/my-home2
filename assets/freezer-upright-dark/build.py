"""A narrow upright freezer: black sides and top, dark brushed steel door with a glossy black pull along its top. The door opens."""
import appliance as A
from garagekit import *
from coldkit import L, inner, liner, wires


def build():
    w, h = 0.50, 1.42; X = w / 2; y1 = 0.275; yb = -0.205; yf = -0.263; M = "enamel-black-pebble"; body = [box("body", (-X, yb, 0.028), (X, y1, h - 0.024), M, bevel=0.004), plate(rrect(-X, yb - 0.004, X, y1, 0.012, 4), 0.026, "plastic-black-satin", 0.005, "xy", h - 0.026, segments=3)]
    ix, lo, hi, back = 0.202, 0.105, 1.350, 0.205; cut(body[0], (-ix - 0.001, yb - 0.05, lo - 0.001), (ix + 0.001, back + 0.002, hi + 0.001)); body.append(liner(ix, lo, hi, yb - 0.0004, back)); up = (0.385, 0.620, 0.860, 1.110)
    for s in (-1, 1): body += [A.solid("ledge", s * 0.1975, s * 0.186, z - 0.016, z - 0.007, -0.10, 0.17, L, r=0.002, e=0.001, k=1) for z in up]
    body.append(A.solid("housing", -0.05, 0.05, 1.332, 1.3475, -0.15, -0.06, L, r=0.01, e=0.004)); l = A.solid("light", -0.036, 0.036, -0.14, -0.07, 1.3305, 1.3275, "bulb-warm", r=0.008, e=0.0012, plane="xy", role="light"); l["lamp"] = "inside"
    fuse("body", body, "shell"); fuse("shelves", [w for z in up for w in wires(0.187, -0.105, 0.172, z, 9)], "dynamic")
    z0, z1 = 0.062, h - 0.030; t = z1 - 0.040
    door = [bowed(-X + 0.0015, X - 0.0015, yb - 0.0085, yf, z0 + 0.010, t, "steel-brushed-dark", bow=0.012, r=0.010, bevel=0.0012, n=16), *inner(X - 0.005, z0 + 0.004, z1 - 0.004, yb - 0.009, ((0.150, 0.06), (0.420, 0.055), (0.690, 0.055), (0.960, 0.055)), 0.075), bowed(-X + 0.001, X - 0.001, yb - 0.008, yf - 0.0006, z0, z0 + 0.0102, "plastic-black-satin", bow=0.012, r=0.010, bevel=0.002)]; p = []
    cap = bowed(-X + 0.001, X - 0.001, yb - 0.008, yf - 0.0006, t - 0.0004, z1, "plastic-black-gloss", bow=0.012, r=0.010, bevel=0.004, n=16); lip = 0.034           # the pull: a scoop behind a rounded lip
    cut(cap, (-X + 0.030, yb - 0.032, t + 0.012), (X - 0.030, yb - 0.012, z1 + 0.01)); harden(cap, 35); A.pivot(fuse("door", [*door, cap]), (X - 0.012, yf + 0.020, 0.7))
    p += [box("hinge", (X - 0.075, yf + 0.006, z1 + 0.0005), (X - 0.010, yb + 0.020, h - 0.0225), "plastic-black-satin", bevel=0.002)]
    for sx in (-1, 1):
        for yy in (yb + 0.045, y1 - 0.045): p.append(turned([(0, 0), (0.017, 0), (0.018, 0.002), (0.018, 0.010), (0.009, 0.012), (0.009, 0.030)], (sx * (X - 0.05), yy, 0), (0, 0, 1), "plastic-black-satin", 16))
    p.append(plate(rrect(-X + 0.02, 0.032, X - 0.02, 0.058, 0.003, 3), 0.010, "plastic-black-satin", 0.002, "xz", yb - 0.006)); fuse("trim", p, "shell")
