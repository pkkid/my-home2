"""The white shelves at the left end of the mantel: an open tray for the panda, and two narrow shelves with a raised front edge on boards that lean on the brick.
Left edge at x = -0.1985, back at y = 0.1675."""
from bl.common import *

M = "paint-trim-white"; L, R, BACK = -0.1985, 0.1985, 0.1675


def build():
    b = lambda n, lo, hi: box(n, lo, hi, M, bevel=0.0012); parts = []
    right = L + 0.290; front = BACK - 0.335; t = 0.012
    parts += [b("floor", (L + t, front + t, 0), (right - t, BACK - 0.02, 0.010)), b("tray-front", (L, front, 0), (right, front + t, 0.062)), b("tray-left", (L, front + t, 0), (L + t, BACK - 0.02, 0.062)), b("tray-right", (right - t, front + t, 0), (right, BACK - 0.02, 0.062))]
    parts += [b("back-low", (L + 0.085, BACK - 0.018, 0.0), (R, BACK, 0.278)), b("back-high", (L + 0.100, BACK - 0.018, 0.281), (R - 0.008, BACK, 0.505))]
    for x0, x1, z in ((L + 0.002, R - 0.020, 0.420), (L + 0.135, R, 0.285)):      # shelf, front edge, and the closed right end
        parts += [b("shelf", (x0, BACK - 0.115, z - 0.012), (x1, BACK - 0.018, z)), b("lip", (x0, BACK - 0.127, z - 0.012), (x1, BACK - 0.115, z + 0.016))]
    join("step-shelf", parts); world_uv(bpy.data.objects["step-shelf"])
