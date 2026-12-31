"""Pull-down kitchen faucet in brushed nickel: a tapered body, a high round arc toward the room, a long flared spray head, and one lever on the right."""
from appliance import *
M = "metal-nickel-brushed"; WAY = Vector((0, -1, 0))


def pipe(name, pts, radii, n=24):
    L = [Vector(p) for p in pts]; R = []; side = Vector((1, 0, 0))
    for i, p in enumerate(L): d = (L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]).normalized(); u = side.cross(d); R.append([p + (side * math.cos(a) + u * math.sin(a)) * radii[i] for a in (k * math.tau / n for k in range(n))])
    return skin(name, R, M, angle=50, hard=False)


def build():
    P = [lathe("body", [(0, 0), (0.0285, 0), (0.0290, 0.002), (0.0285, 0.006), (0.0262, 0.010), (0.0245, 0.050), (0.0205, 0.110), (0.0178, 0.165), (0.0162, 0.205), (0.0150, 0.207), (0, 0.207)], M, segments=40)]
    z, r = 0.300, 0.105; arc = [(0, 0.200), (0, 0.250), (0, z)] + [(r - r * math.cos(a), z + r * math.sin(a)) for a in (math.radians(d) for d in range(12, 181, 12))] + [(2 * r + 0.003, z - 0.030)]
    P.append(pipe("arc", [WAY * h + Vector((0, 0, q)) for h, q in arc], [0.0128] * len(arc)))
    h = 2 * r; head = [(h + 0.003, z - 0.030), (h + 0.0035, z - 0.034), (h + 0.005, z - 0.060), (h + 0.009, z - 0.105), (h + 0.0105, z - 0.122), (h + 0.0106, z - 0.1235)]; P.append(pipe("head", [WAY * a + Vector((0, 0, b)) for a, b in head], [0.0130, 0.0150, 0.0156, 0.0195, 0.0205, 0.0195]))
    f = lathe("face", [(0.0190, -0.0005), (0.0180, 0.0012), (0, 0.0012)], "plastic-black-satin", segments=24); f.data.transform(Matrix.Translation(WAY * (h + 0.0106) + Vector((0, 0, z - 0.1235))) @ Matrix.Rotation(math.pi, 4, "X")); P.append(f)
    P.append(solid("button", -0.0055, 0.0055, z - 0.095, z - 0.066, -h - 0.025, -h - 0.018, "plastic-black-satin", r=0.005, e=0.0015))
    P.append(turn("valve", [(0, 0.012), (0.0150, 0.012), (0.0150, 0.034), (0.0140, 0.0355), (0, 0.0355)], M, (0, 0, 0.092), "x", 28)); together("faucet", P, "dynamic")
    k = turn("cap", [(0, 0.0358), (0.0142, 0.0358), (0.0150, 0.0372), (0.0150, 0.0480), (0.0135, 0.0505), (0, 0.0510)], M, (0, 0, 0.092), "x", 28); arm = tube("arm", [Vector((0.043, 0, 0.100)), Vector((0.050, 0, 0.125)), Vector((0.062, 0, 0.155)), Vector((0.078, 0, 0.185))], [0.0062, 0.0055, 0.0050, 0.0056], M, segments=14); pivot(together("lever", [k, arm]), (0.043, 0, 0.092))
