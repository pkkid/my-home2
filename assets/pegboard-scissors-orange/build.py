"""Scissors with orange grips and a black inlay, closed, points down, on a wire hook. The hook leaves the pegboard at y = 0."""
from garagekit import *

D = dict(role="dynamic")

ORA, BLK, STL, C = "plastic-orange", "plastic-black-satin", "steel-brushed", "metal-chrome-brushed"


def peg(x=0.0, reach=0.036, r=0.0021): return pipe([(x, 0.0045, 0.0254 - r), (x, -0.0040, 0.0254 - r), (x, -0.0040, -r), (x, -reach, -r), (x, -reach - 0.004, 0.013)], r, C, bend=0.006, segments=8, steps=3, **D)


def build():
    p = []; y = -0.0170; cx = -0.0235                      # the bigger grip hangs on the hook, the blades point down
    for s in (-1, 1):
        yy = y + s * 0.0013; T = [(0.0030, -0.090), (0.0105, -0.098), (0.0098, -0.122), (0.0060, -0.180), (0.0002, -0.2140), (-0.0030, -0.185), (-0.0052, -0.122), (-0.0050, -0.098)]; o = plate(soften([(cx + s * a, b) for a, b in T][::s], 0.0015, 2), 0.0021, STL, 0.0005, "xz", yy - 0.00105, **D); p.append(o)
        big = s > 0; w, h = (0.0190, 0.0330) if big else (0.0165, 0.0255); c = V((cx + s * (0.0235 if big else 0.0215), yy, (-0.0315 if big else -0.0370))); ring = []
        for k in range(28): t = 2 * math.pi * k / 28; ring.append(c + V((w * math.cos(t) + s * 0.10 * h * math.sin(t), 0, h * math.sin(t))))
        p.append(pipe(ring, 0.0052, ORA, bend=0, segments=10, closed=True, squash=(1.05, 1.0), **D)); p.append(pipe([c + (q - c) * (1 - 0.0041 / max((q - c).length, 1e-6)) for q in ring], 0.0030, BLK, bend=0, segments=8, closed=True, squash=(1.5, 0.9), **D))
        sh = [(s * 0.0205, -0.060), (s * 0.0090, -0.064), (-s * 0.0010, -0.082), (-s * 0.0062, -0.098), (-s * 0.0050, -0.108), (s * 0.0060, -0.108), (s * 0.0100, -0.094), (s * 0.0230, -0.072)]; p.append(plate(soften([(cx + a, b) for a, b in sh][::-s], 0.004, 3), 0.0084 if s < 0 else 0.0076, ORA, 0.0022, "xz", yy - 0.0040, segments=3, **D))
    p.append(turned([(0, -0.0044), (0.0040, -0.0044), (0.0046, -0.0036), (0.0046, 0.0030), (0, 0.0030)], (cx, y, -0.1185), (0, 1, 0), C, 18, **D)); p.insert(0, peg()); up = -0.0315 + 0.0330 - 0.0052; o = p[1:]
    for q in o: bake(q); q.data.transform(Matrix.Translation((0, 0, 0.0052 - 0.0315 + 0.0315 - 0.0016))); q.data.update()
    fuse("scissors", p, "dynamic")
