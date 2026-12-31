"""Orange-brown wooden step chair for a child, seat and foot board."""
from cellarkit import *


def build():
    O = "wood-chair-orange"; w = []; lean = math.radians(-19)
    for s in (-1, 1):
        o = box("side", (s * 0.205 - 0.017, -0.040, 0.0), (s * 0.205 + 0.017, 0.040, 0.815), O, 0.006); world_uv(o, "x"); o.data.transform(Matrix.Translation((0, -0.085, 0.018)) @ Matrix.Rotation(lean, 4, "X")); w.append(o); o = box("foot", (s * 0.205 - 0.017, -0.245, 0.0), (s * 0.205 + 0.017, 0.245, 0.036), O, 0.006); world_uv(o); w.append(o)
    bar = lambda z: 0.0 - 0.085 + math.tan(-lean) * z
    for z, t in ((0.56, 0.0), (0.70, 0.0)):
        y = bar(z) + 0.005; rows = [[(x, y + 0.020 + d + 0.035 * (1 - (x / 0.19) ** 2), z + v) for x in np.linspace(-0.19, 0.19, 13)] for d, v in ((0, 0), (-0.003, 0.003), (-0.003, 0.062), (0, 0.065), (0.010, 0.065), (0.013, 0.062), (0.013, 0.003), (0.010, 0), (0, 0))]; w.append(sheet_of("back", rows, O))
    for z, y0, y1 in ((0.455, -0.17, 0.19), (0.205, -0.215, 0.115)): o = box("board", (-0.188, y0, z), (0.188, y1, z + 0.020), O, 0.006); shift(o, z, 0.3); w.append(o)
    for z, y in ((0.10, bar(0.10)), (0.33, bar(0.33))): c = tube("rod", [Vector((-0.19, y, z)), Vector((0, y, z)), Vector((0.19, y, z))], [0.007] * 3, "metal-nickel-brushed", segments=10, role="dynamic")
    join("chair", w); drop()
