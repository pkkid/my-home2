"""A small hut with a tree on a green base, of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks(); b.block((-0.064, -0.048, 0), (0.064, 0.048, F), "green"); X, Y = -0.016, 0.004
    for i in range(16):
        for j in range(12):
            x, y = -0.064 + (i + 0.5) * P, -0.048 + (j + 0.5) * P
            if not (abs(x - X) < 0.036 and abs(y - Y) < 0.028) and not (abs(x - X) < 0.009 and y < Y): b.stud(x, y, F, "green", 8)
    def walls(x, y, z):
        if abs(x) > 0.032 or abs(y) > 0.024: return None
        if y < -0.016 and abs(x) < 0.008 and z < 0.029: return None
        if y < -0.016 and 0.012 < abs(x) < 0.022 and 0.0096 < z < 0.029: return None
        if abs(x) > 0.024 and abs(y) < 0.008 and 0.0096 < z < 0.029: return None
        if abs(x) < 0.024 and abs(y) < 0.016: return None
        return "gray" if z < 0.0096 else "brown" if abs(x) > 0.024 and abs(y) > 0.016 else "tan"
    b.sculpt((8, 6, 4), walls, origin=(X, Y, F), studs=False)
    b.block((X - 0.0078, Y - 0.0215, F), (X + 0.0078, Y - 0.0185, F + 0.0288), "dark-red"); b.round((X + 0.0048, Y - 0.0213, F + 0.013), (X + 0.0048, Y - 0.0236, F + 0.013), 0.0012, "gold", 8)
    for s in (-1, 1):
        x = X + s * 0.016; b.block((x - 0.0040, Y - 0.0205, F + 0.0096), (x + 0.0040, Y - 0.0190, F + 0.0288), "light-blue"); b.block((x - 0.0040, Y - 0.0225, F + 0.0184), (x + 0.0040, Y - 0.0200, F + 0.0200), "white"); b.block((x - 0.0052, Y - 0.0270, F + 0.0075), (x + 0.0052, Y - 0.0238, F + 0.0110), "white")
        b.block((X + s * 0.0285 - 0.001, Y - 0.0078, F + 0.0096), (X + s * 0.0285 + 0.001, Y + 0.0078, F + 0.0288), "light-blue")
    z0 = F + 4 * B
    for k in range(4):
        w = 0.032 - k * 0.008; z = z0 + k * B
        for i in range(5):
            x0 = X - 0.040 + i * 0.016; c = ("rust", "coral", "rust")[(i + k) % 3] if (i * 7 + k * 5) % 4 == 0 else "rust"
            b.wedge((x0, Y - w, z), (x0 + 0.016, Y - w + 0.008, z + B), c, "-y"); b.wedge((x0, Y + w - 0.008, z), (x0 + 0.016, Y + w, z + B), c, "+y")
        if w > 0.009:
            for s in (-1, 1): b.block((X + s * 0.032 - (0.008 if s > 0 else 0), Y - w + 0.008, z), (X + s * 0.032 + (0 if s > 0 else 0.008), Y + w - 0.008, z + B), "tan")
    b.block((X - 0.040, Y - 0.004, z0 + 4 * B - 0.0005), (X + 0.040, Y + 0.004, z0 + 4 * B + 0.0030), "brown")
    b.block((X + 0.012, Y + 0.008, z0 + 0.010), (X + 0.024, Y + 0.020, z0 + 4 * B + 0.010), "dark-gray"); b.block((X + 0.0105, Y + 0.0065, z0 + 4 * B + 0.010), (X + 0.0255, Y + 0.0215, z0 + 4 * B + 0.0132), "gray")
    tx, ty = 0.046, 0.016; b.round((tx, ty, F), (tx, ty, 0.030), 0.0045, "brown", 10); b.sculpt((5, 5, 7), lambda x, y, z: "dark-green" if math.hypot(x, y) < 0.0215 * (1 - z / 0.074) + 0.002 else None, origin=(tx, ty, 0.026), seg=8, longest=2)
    for x, y, c in ((0.036, -0.036, "yellow"), (0.052, -0.028, "white"), (0.044, -0.020, "pink"), (-0.056, -0.036, "yellow"), (-0.044, -0.040, "white")): b.round((x, y, F), (x, y, F + 0.007), 0.0011, "green", 6); b.round((x, y, F + 0.007), (x, y, F + 0.0098), 0.0034, c, 8)
    center([b.done()])
