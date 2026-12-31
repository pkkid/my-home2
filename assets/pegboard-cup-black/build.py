"""A small open cup of black plastic that hangs on a pegboard, wider at its rim, front leaning out."""
from garagekit import *

D = dict(role="dynamic")

def build():
    M = "plastic-black-satin"; h = 0.0370
    def ring(z, w, y0, y1, r=0.006): return [V((x, y, z)) for x, y in rrect(-w, -y1, w, -y0, [r, r, 0.002, 0.002], 4)]
    t = 0.0022; out = [ring(-h + 0.002, 0.0270, 0.0012, 0.0420, 0.005), ring(-h, 0.0290, 0.0, 0.0440), ring(-h + 0.002, 0.0300, 0.0, 0.0455), ring(h - 0.003, 0.0418, 0.0, 0.0735), ring(h, 0.0412, 0.0004, 0.0730), ring(h - 0.0006, 0.0402, 0.0016, 0.0718), ring(-h + 0.0035, 0.0288, 0.0022, 0.0440), ring(-h + 0.0030, 0.0270, 0.0035, 0.0425)]; cup = loft(out[1:], M, 32)
    p = [cup]
    for s in (-1, 1): p.append(pipe([(s * 0.0127, 0.0, h - 0.012), (s * 0.0127, -0.0032, h - 0.012), (s * 0.0127, -0.0032, h - 0.020)], 0.0026, M, bend=0.0015, segments=8, **D))
    fuse("cup", p, "shell")
