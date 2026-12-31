"""An older black refrigerator with the freezer on top. Hinges on the left, long black handles on the right. Both doors open."""
import appliance as A
from garagekit import *
from coldkit import L, inner, liner, wires


def build():
    M, G = "enamel-appliance-white", "plastic-black-satin"; w, h = 0.74, 1.70; X = w / 2; y1 = 0.375; yb = -0.262; yf = -0.325; split = 1.145; p = [box("body", (-X, yb, 0.030), (X, y1, h - 0.012), M, bevel=0.004)]
    ix, low, high, back = 0.322, (0.135, 1.092), (1.192, 1.648), 0.300
    for a, b in (low, high): cut(p[0], (-ix - 0.001, yb - 0.05, a - 0.001), (ix + 0.001, back + 0.002, b + 0.001))
    p += [liner(ix, *low, yb - 0.0004, back), liner(ix, *high, yb - 0.0004, back)]
    for s in (-1, 1): p += [A.solid("ledge", s * 0.3175, s * 0.306, z - 0.016, z - 0.007, -0.235, 0.265, L, r=0.002, e=0.001, k=1) for z in (0.450, 0.670, 0.890)]
    p += [A.solid("housing", -0.09, 0.09, 1.068, 1.0885, -0.20, -0.03, L, r=0.01, e=0.004), A.solid("housing", -0.06, 0.06, 1.630, 1.6455, -0.19, -0.09, L, r=0.01, e=0.004)]
    p += [A.solid("vent", -0.14 + k * 0.032, -0.118 + k * 0.032, 1.30, 1.36, 0.2985, 0.2965, "plastic-charcoal-shell", r=0.002, e=0.0003, k=1) for k in range(9)]
    fuse("body", p, "shell"); shelves = [w for z in (0.450, 0.670, 0.890) for w in wires(0.305, -0.145, 0.262, z)]
    fuse("shelves", shelves, "dynamic"); fuse("drawer", [A.loft("tub", [(-0.292 + d, 0.292 - d, -0.145 + d, 0.250 - d, 0.016, z) for d, z in ((0.010, 0.140), (0.004, 0.146), (0, 0.322), (0.004, 0.322), (0.008, 0.147), (0.014, 0.144))], "plastic-clear-gray", plane="xy", k=3)], "dynamic")
    for n, x0, z0, y0, y9 in (("light", 0.07, 1.0665, -0.18, -0.05), ("light-freezer", 0.045, 1.6285, -0.175, -0.105)): l = A.solid(n, -x0, x0, y0, y9, z0, z0 - 0.003, "bulb-warm", r=0.008, e=0.0012, plane="xy", role="light"); l["lamp"] = "inside"
    # What hangs on each door goes along with it
    doors = [[bowed(-X, X, yb - 0.008, yf, 0.105, split - 0.0045, M), *inner(X - 0.004, 0.109, split - 0.009, yb - 0.0085, ((0.300, 0.075), (0.560, 0.065), (0.820, 0.060)))], [bowed(-X, X, yb - 0.008, yf, split + 0.0045, h - 0.002, M), *inner(X - 0.004, split + 0.009, h - 0.007, yb - 0.0085, ((1.240, 0.060), (1.440, 0.055)), 0.085)]]; q = []
    x = X - 0.050; y = yf - 0.0006
    def handle(za, zb, flip):                              # a long bar that stands off the door at one end and runs into it at the other
        s = 1 if flip else -1; pts = [(x, y + 0.004, za), (x, y - 0.026, za + 0.030 * (1 if zb > za else -1)), (x, y - 0.030, za + 0.075 * (1 if zb > za else -1)), (x, y - 0.024, zb - 0.040 * (1 if zb > za else -1)), (x, y + 0.004, zb)]
        return pipe(pts, 0.0145, G, bend=0.030, segments=16, steps=6, squash=(1.0, 0.72))
    doors[1].append(handle(split + 0.018, split + 0.335, 0)); doors[0].append(handle(split - 0.018, split - 0.470, 1))
    for z in (split + 0.018, split + 0.335, split - 0.018, split - 0.470): doors[z > split].append(plate(rrect(x - 0.021, z - 0.022, x + 0.021, z + 0.022, 0.012, 5), 0.010, G, 0.003, "xz", y - 0.0065))
    doors[0].append(plate(rrect(x - 0.012, 0.130, x + 0.012, split - 0.480, 0.004, 3), 0.004, G, 0.0014, "xz", y - 0.0034))      # trim strip that goes on below the handle
    q += [box("hinge", (-X + 0.006, yf + 0.004, h - 0.0135), (-X + 0.085, yb + 0.045, h), G, bevel=0.004), box("hinge", (-X + 0.004, yf + 0.006, split - 0.0035), (-X + 0.060, yb - 0.004, split + 0.0035), "metal-black", bevel=0.001)]
    q.append(box("kick", (-X + 0.012, yb - 0.020, 0.022), (X - 0.012, yb + 0.002, 0.098), G, bevel=0.003))
    for k in range(7): q.append(box("slot", (-X + 0.05, yb - 0.0225, 0.034 + k * 0.0082), (X - 0.05, yb - 0.0195, 0.0375 + k * 0.0082), G, bevel=0.0008))
    for sx in (-1, 1):
        for yy in (yb + 0.05, y1 - 0.05): q.append(turned([(0, 0), (0.016, 0), (0.017, 0.002), (0.017, 0.010), (0.009, 0.012), (0.009, 0.032)], (sx * (X - 0.06), yy, 0), (0, 0, 1), G, 16))
    fuse("trim", q, "shell")
    for n, d in zip(("door", "freezer-door"), doors): A.pivot(fuse(n, d), (-X + 0.012, yf + 0.022, 0.62 if n == "door" else 1.42))
