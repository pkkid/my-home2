"""Guest room: hanging ceiling whose front strip lies 11 cm lower, with a slanted piece between the two heights."""
from bl.house import *
from bl.house import shell as plain_shell
from lowerkit import ceiling_grid

R = "guest-room"; F = Z["basement"]; TOP = F + ROOMS[R]["ceiling"]; LOW = F + 2.175; X0, X1, Y0, YA, YB = -7.301, -3.576, 4.282, 4.92, 5.36; TILE = "ceiling-tile-fissured"


def shell(C):
    a = C.atlas(R); plain_shell(R, a, parts=("floor", "wall")); mesh_of("guest-room-tiles", faces("ceiling", R), TILE, atlas=a)
    e = 0.02; quad = lambda y0, z0, y1, z1: [[(X0 - e, y0, z0), (X0 - e, y1, z1), (X1 + e, y1, z1)], [(X0 - e, y0, z0), (X1 + e, y1, z1), (X1 + e, y0, z0)]]
    mesh_of("guest-room-soffit", np.array(quad(Y0 - e, LOW, YA, LOW) + quad(YA, LOW, YB, TOP), np.float32), TILE, atlas=a)
    ceiling_grid("guest-room-grid", [(X1, 7.544), (-7.63, 7.544), (-7.63, 5.471), (X0, 5.471), (X0, YB), (X1, YB)], a, None, TOP); ceiling_grid("guest-room-soffit-grid", [(X1, YA), (X0, YA), (X0, Y0), (X1, Y0)], a, None, LOW)
    bars = []; k = math.ceil(X0 / 0.6096)
    while k * 0.6096 < X1 - 0.03:
        x = k * 0.6096; o = box("t", (x - 0.0119, YA, LOW - 0.004), (x + 0.0119, YB, LOW), "paint-e6e3dd", bevel=0.0008, role="dynamic"); bars.append(o); k += 1
        for v in o.data.vertices: v.co.z += (v.co.y - YA) / (YB - YA) * (TOP - LOW)
    join("guest-room-slope-grid", bars); baseboards(R, a, 0.09); return [R]
