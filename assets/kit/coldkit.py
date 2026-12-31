"""Insides of the garage fridge and freezer: white liners, door shelves, wire shelves."""
import pathlib, sys
import appliance as A

L = "plastic-liner-white"


def liner(x, z0, z1, mouth, back):
    """The white inside of a cavity, open in front."""
    r = lambda y, d=0, k=0.018: (-x + d, x - d, z0 + d, z1 - d, k, y)
    return A.loft("liner", [r(mouth, -0.006, 0.004), r(mouth, 0.0008), r(mouth + 0.004, 0.003), r(back - 0.03, 0.006), r(back, 0.022, 0.03)], L, caps=(False, True))


def inner(x, z0, z1, y, bins=(), deep=0.10):
    """The white inside of a door, with its seal and shelves with a low rail. y: the back of the door."""
    r = lambda d, v, k=0.012: (-x + d, x - d, z0 + d, z1 - d, k, v)
    out = [A.loft("inner", [r(0.004, y - 0.001), r(0.004, y + 0.0016), r(0.030, y + 0.0016), r(0.036, y + 0.012), r(0.042, y + 0.015)], L, caps=(False, True)),
           A.loft("seal", [r(0.006, y + 0.0014), r(0.007, y + 0.0072), r(0.020, y + 0.0072), r(0.021, y + 0.0014)], "rubber-black", caps=(False, False), hard=False, angle=80)]
    w = x - 0.052; f = y + 0.014
    for z, h in bins:
        out += [A.solid("tray", -w, w, f, f + deep, z, z + 0.004, L, r=0.012, e=0.0015, plane="xy"), A.solid("lip", -w, w, z, z + h, f + deep - 0.004, f + deep, L, r=0.012, e=0.0015)]
        out += [A.solid("cheek", s * w, s * (w - 0.004), f, f + deep, z, z + h, L, r=0.001, e=0.0012, plane="xy") for s in (-1, 1)]
    return out


def wires(x, y0, y1, z, n=15):
    """A shelf of white wire."""
    out = [A.wire("rim", A.rounded([(-x, y0, z - 0.0045), (x, y0, z - 0.0045), (x, y1, z - 0.0045), (-x, y1, z - 0.0045)], 0.014, 3, closed=True), 0.0032, "vinyl-white", closed=True)]
    return out + [A.wire("w", [(-x + (i + 1) * 2 * x / (n + 1), y0, z - 0.0015), (-x + (i + 1) * 2 * x / (n + 1), y1, z - 0.0015)], 0.0015, "vinyl-white") for i in range(n)]
