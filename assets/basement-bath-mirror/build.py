"""Mirror in a red mahogany frame with an arched top."""
from lowerkit import *
import bathkit as B


WOOD = "wood-mahogany-satin"


def outline(w, h, n=20):
    """Straight sides, small shoulders, and an arch. Counterclockwise as seen from the front, middle at 0."""
    x, z, s = w / 2, h / 2, h / 2 - 0.115; arc = [(x - 0.035 - (2 * x - 0.07) * i / n, s + 0.010 + 0.105 * math.sin(math.pi * i / n) ** 0.9) for i in range(n + 1)]
    return [(-x, -z), (x, -z), (x, s), (x - 0.012, s + 0.008)] + arc + [(-x + 0.012, s + 0.008), (-x, s)]


def build():
    o = outline(0.50, 0.755); at = lambda p, y: [(x, -y, z + 0.005) for x, z in p]; prof = [(0, 0), (0, 0.014), (0.004, 0.022), (0.012, 0.026), (0.030, 0.027), (0.036, 0.022), (0.044, 0.020), (0.050, 0.012), (0.052, 0.006)]
    f = B.loft("frame", [at(B.inset(o, i), y) for i, y in prof], WOOD, angle=35); s = sum(p.normal.y * p.area for p in f.data.polygons)
    if s > 0: f.data.flip_normals()
    q = [f, board("back", (-0.24, -0.006, -0.37), (0.24, -0.0005, 0.25), "wood-brown-black", "x", 0)]
    arch = [p for p in o if p[1] > 0.262]; hood = [(x * 1.075, z + 0.020 + 0.006) for x, z in arch]; low = [(x * 1.02, z - 0.012) for x, z in arch]
    for d, k in ((0.040, 1.0), (0.050, 0.45)):
        rim = hood + [(a[0] * k + b[0] * (1 - k), a[1] * k + b[1] * (1 - k)) for a, b in zip(low, hood)][::-1]; q.append(extrude("hood", rim, d - 0.002, WOOD, at=-d, bevel=0.003))
    q += [board("ledge", (-0.28, -0.056, -0.400), (0.28, -0.001, -0.378), WOOD, "x", 0.006, 3), board("cove", (-0.265, -0.040, -0.378), (0.265, -0.001, -0.362), WOOD, "x", 0.006, 4)]; fuse("frame", q)
    g = at(B.inset(o, 0.051), 0.0072); m = pane("glass", g, "mirror-silver", "mirror")
    if m.data.polygons[0].normal.y > 0: m.data.flip_normals()
