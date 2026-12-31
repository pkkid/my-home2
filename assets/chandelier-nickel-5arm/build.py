"""Nook light: five flat curved arms rise from a small bottom hub to tall frosted white shades. Five thin straps sweep down from the top of the column to the arms. It hangs on a long chain, the spare end of which dangles beside it. The beam is at height 0."""
from bl.common import *
from tablekit import *


N = "metal-nickel"; R = 0.262; CUP = -1.700


def link(at, along, side, L=0.0330, W=0.0190, r=0.0016, seed=1):
    """One oval chain link."""
    d = Vector(along).normalized(); s = Vector(side); s = (s - d * s.dot(d)).normalized(); a, b = L / 2 - r, W / 2 - r; h = a - b; P = []
    for k in range(4): q = math.pi * k / 3; P.append((b * math.cos(q), h + b * math.sin(q)))
    P += [(-x, -y) for x, y in P]; return rod("link", [Vector(at) + s * x + d * y for x, y in P], r, N, 4, closed=True, seed=seed)


def chain(points, pitch=0.0268):
    P = [Vector(p) for p in smooth_line(points, 60)]; S = [0.0]
    for a, b in zip(P, P[1:]): S.append(S[-1] + (b - a).length)
    n = round(S[-1] / pitch); out = []; k = 0
    for i in range(n + 1):
        s = S[-1] * i / n
        while k < len(P) - 2 and S[k + 1] < s: k += 1
        d = (P[k + 1] - P[k]).normalized(); p = P[k].lerp(P[k + 1], (s - S[k]) / max(S[k + 1] - S[k], 1e-9)); out.append(link(p, d, (1, 0.25, 0) if i % 2 else (-0.25, 1, 0.02), seed=i))
    return out


def build():
    m = [turned("hub", [(0, -1.960), (0.0040, -1.9592), (0.0062, -1.9555), (0.0040, -1.9515), (0.0034, -1.9480), (0.0085, -1.9450), (0.0100, -1.9425), (0.0125, -1.9400), (0.0285, -1.9370), (0.0310, -1.9345), (0.0316, -1.9080), (0.0332, -1.9062), (0.0332, -1.9010), (0.0310, -1.8990), (0.0150, -1.8960), (0.0100, -1.8930), (0, -1.8925)], N, segments=32)]
    m.append(rod("column", [(0, 0, -1.8935), (0, 0, -1.262)], 0.0048, N, 14)); m.append(turned("knuckle", [(0, -1.755), (0.0050, -1.755), (0.0082, -1.750), (0.0088, -1.738), (0.0070, -1.724), (0.0050, -1.718), (0, -1.718)], N, segments=20)); m.append(turned("crown", [(0, -1.302), (0.0105, -1.302), (0.0128, -1.299), (0.0128, -1.276), (0.0105, -1.270), (0.0060, -1.262), (0.0048, -1.252), (0, -1.250)], N, segments=24))
    m.append(rod("ring", [(0.0140 * math.cos(q), 0, -1.2365 + 0.0140 * math.sin(q)) for q in (2 * math.pi * k / 16 for k in range(16))], 0.0021, N, 7, closed=True)); glass = []; bulbs = []
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.35; o = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-o.y, o.x, 0)); at = lambda r, z: o * r + Vector((0, 0, z))
        low = smooth_line([(0.024, -1.918), (0.075, -1.905), (0.135, -1.878), (0.195, -1.832), (0.238, -1.780), (0.257, -1.735), (R, CUP - 0.004)], 22); m.append(bar("arm", [at(*p) for p in low], 0.0150, 0.0066, N, across=t, r=0.0018, corner=1, ease=0))
        up = smooth_line([(0.0125, -1.284), (0.028, -1.330), (0.050, -1.430), (0.076, -1.540), (0.110, -1.640), (0.150, -1.715), (0.190, -1.752), (0.222, -1.760), (0.2475, -1.758)], 24); m.append(bar("strap", [at(*p) for p in up], 0.0105, 0.0032, N, across=t, r=0.0010, corner=1, ease=0))
        m.append(place(turned("cup", [(0, CUP - 0.010), (0.0060, CUP - 0.010), (0.0085, CUP - 0.004), (0.0170, CUP), (0.0195, CUP + 0.0025), (0.0262, CUP + 0.0300), (0.0268, CUP + 0.0312), (0.0256, CUP + 0.0316), (0.0180, CUP + 0.0060), (0, CUP + 0.0055)], N, segments=28), at(R, 0)))
        s0 = CUP + 0.0250; H = 0.196; out = smooth_line([(0.0240, 0), (0.0325, 0.036), (0.0398, 0.082), (0.0425, 0.120), (0.0415, 0.160), (0.0378, H)], 11); prof = [(0.0100, s0 - 0.001), (0.0215, s0 - 0.001)] + [(r, s0 + h) for r, h in out] + [(0.0365, s0 + H + 0.0009), (0.0351, s0 + H)] + [(r - 0.0027, s0 + h) for r, h in out[-3::-2]] + [(0.0195, s0 + 0.002), (0.0100, s0 + 0.002)]
        q = place(turned("shade", prof, "glass-frosted-white", segments=34, angle=60), at(R, 0)); glass.append(q); b = CUP + 0.006; m.append(place(lathe("socket", [(0.0125, b), (0.0125, b + 0.045), (0.0110, b + 0.047), (0, b + 0.047)], "plastic-white", segments=16), at(R, 0)))
        bulbs.append(place(lathe("bulb", [(0.0100, b + 0.0465)] + smooth_line([(0.0105, b + 0.050), (0.0140, b + 0.066), (0.0190, b + 0.086), (0.0198, b + 0.100), (0.0150, b + 0.117), (0.0070, b + 0.124)], 8) + [(0, b + 0.1255)], "bulb-warm", segments=18, role="light"), at(R, 0)))
    top = -0.040; m += chain([(0, 0, -1.213), (0, 0, -0.8), (0, 0, -0.4), (0, 0, top - 0.012)]); m += chain([(0.004, 0.010, -1.170), (0.018, 0.028, -1.230), (0.028, 0.034, -1.340), (0.030, 0.036, -1.455), (0.040, 0.034, -1.490), (0.050, 0.032, -1.455), (0.049, 0.030, -1.360), (0.046, 0.030, -1.320)])
    m.append(rod("cord", [(0.0022 * math.cos(z * 24), 0.0022 * math.sin(z * 24), z) for z in (-1.262 + (1.262 - 0.030) * i / 44 for i in range(45))], 0.0014, "plastic-silver-gray", 5)); m.append(turned("canopy", [(0, -0.0480), (0.0050, -0.0475), (0.0062, -0.0420), (0.0090, -0.0385), (0.0240, -0.0340), (0.0450, -0.0225), (0.0585, -0.0085), (0.0620, -0.0030), (0.0625, 0.0)], N, segments=44))
    fuse("frame", m); fuse("shades", glass); o = fuse("bulbs", bulbs); o["role"] = "light"
