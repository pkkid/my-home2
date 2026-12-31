"""A small astronaut in a red suit, of toy bricks and plates. Our own design."""
from famkit import *


def build():
    b = Bricks()
    def fn(*p):
        x, y, z = p; ax = abs(x)
        if z < 0.012: return "white" if 0.003 < ax < 0.020 and -0.021 < y < 0.012 else None
        if z < 0.042: return ("dark-red" if 0.024 < z < 0.030 and y < 0 else "red") if 0.003 < ax < 0.017 and abs(y) < 0.012 else None
        if z < 0.048: return "dark-gray" if ax < 0.017 and abs(y) < 0.013 else None
        if z < 0.086:
            if ax < 0.017 and abs(y) < 0.013: return "white" if y < -0.007 and ax < 0.009 and 0.060 < z < 0.077 else "red"
            if ax < 0.017 and 0.012 < y < 0.022 and z > 0.052: return "warm-gray"
            if ax < 0.029 and abs(y) < 0.009: return "white" if z < 0.055 else "red"
            return None
        if egg((x, y, z), (0, 0, 0.108), (0.0235, 0.0225, 0.0235)): return "white"
    b.sculpt((8, 7, 41), fn, h=F, longest=3, studs=True, seg=8)
    b.sculpt((4, 1, 4), lambda x, y, z: "gold", h=F, origin=(0, -0.0245, 0.101), studs=False)
    b.round((0.020, 0.002, 0.126), (0.020, 0.002, 0.139), 0.0014, "gray", 8); b.round((0.020, 0.002, 0.138), (0.020, 0.002, 0.1415), 0.0024, "azure", 10)
    for x, c in ((-0.005, "blue"), (0.0, "yellow"), (0.005, "green")): b.round((x, -0.0118, 0.0685), (x, -0.0136, 0.0685), 0.0018, c, 8)
    center([b.done()])
