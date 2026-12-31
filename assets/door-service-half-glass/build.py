"""The back door of the garage. It hangs above the ground outside, so it stays shut."""
from winkit import *


def build():
    T = 0.044
    def make(x0, x1, z0, z1):
        c = (x0 + x1) / 2; d = leaf("door", x0, x1, z0, z1, T, panels=[(c - 0.255, 0.230, c - 0.045, 0.800), (c + 0.045, 0.230, c + 0.255, 0.800)], window=(c - 0.270, 0.985, c + 0.270, 1.880), bars=(3, 3)); hardware(d, x0 + 0.066, T, "metal-black", lock=False); return d
    h, d = outside_door("garage-service-door", True, make); casing("casing-frame", legs(h.x0, 0, h.x1, h.z1), wall=h.half, profile=CASE, width=0.065); finish()
