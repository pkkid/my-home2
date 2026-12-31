"""Pull-down kitchen faucet in polished chrome: a slim body, a high arc, a flared spray head with a black button, and one small lever on the right."""
from appliance import *
WAY = Vector((-0.215, -0.153, 0)).normalized(); HUB = Vector((0.80, -0.60, 0)).normalized()


def round_sweep(name, pts, radii, mat, n=28):
    """A round tube whose thickness follows its length."""
    L = [Vector(p) for p in pts]; R = []; side = WAY.cross(Vector((0, 0, 1))).normalized()
    for i, p in enumerate(L): d = (L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]).normalized(); u = side.cross(d); R.append([p + (side * math.cos(a) + u * math.sin(a)) * radii[i] for a in (k * math.tau / n for k in range(n))])
    return skin(name, R, mat, angle=50, hard=False)


def build():
    C = CHROME; body = [lathe("body", [(0.0285, 0), (0.0290, 0.0015), (0.0290, 0.0035), (0.0278, 0.0055), (0.0262, 0.0075), (0.0256, 0.012), (0.0225, 0.055), (0.0198, 0.105), (0.0180, 0.150), (0.0168, 0.1875), (0.0164, 0.1885), (0.0150, 0.1887)], C, segments=40), lathe("gasket", [(0.0296, 0), (0.0296, 0.0008), (0.028, 0.0012)], "rubber-black", segments=40)]
    arc = [(0, 0.186), (0, 0.222), (0.0, 0.262), (0.006, 0.302), (0.026, 0.342), (0.060, 0.369), (0.100, 0.3775), (0.142, 0.367), (0.176, 0.340), (0.200, 0.305), (0.2125, 0.283)]; P = path([WAY * h + Vector((0, 0, z)) for h, z in arc], 6); body.append(round_sweep("arc", P, [0.0126] * len(P), C))
    head = [(0.2125, 0.283), (0.2145, 0.2795), (0.2150, 0.2790), (0.2200, 0.2695), (0.2285, 0.2525), (0.2400, 0.2290), (0.2480, 0.2125), (0.2495, 0.2095), (0.2500, 0.2085)]; rad = [0.0127, 0.0129, 0.0136, 0.0142, 0.0155, 0.0180, 0.0198, 0.0196, 0.0186]; body.append(round_sweep("head", [WAY * h + Vector((0, 0, z)) for h, z in head], rad, C))
    d = (WAY * 0.0085 + Vector((0, 0, -0.0170))).normalized(); tip = WAY * 0.2500 + Vector((0, 0, 0.2085)); rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4(); face = lathe("face", [(0.0186, -0.0002), (0.0175, 0.0012), (0.0165, 0.0002), (0.0, 0.0004)], "plastic-black-satin", segments=28); face.data.transform(Matrix.Translation(tip) @ rot); body.append(face)
    for r, n in ((0.0055, 6), (0.0095, 10), (0.0133, 16)):
        for i in range(n): a = i * math.tau / n; o = lathe("jet", [(0.0, 0.0014), (0.0008, 0.0013), (0.0011, 0.0002)], "plastic-silver-gray", segments=6); o.data.transform(Matrix.Translation(tip) @ rot @ Matrix.Translation((r * math.cos(a), r * math.sin(a), 0))); body.append(o)
    up = WAY.cross(Vector((0, 0, 1))).normalized().cross(d); up = up if up.dot(WAY) > 0 else -up; c = WAY * 0.2290 + Vector((0, 0, 0.2515)) + up * 0.0150; b = solid("button", -0.0062, 0.0062, -0.014, 0.014, -0.004, 0.0022, "plastic-black-satin", r=0.0058, e=0.0014, plane="xy"); side = up.cross(d); m = Matrix((side, d, up)).transposed().to_4x4(); b.data.transform(Matrix.Translation(c) @ m); body.append(b)
    # Valve on the right, with its little lever
    zc = 0.072; hub = HUB.to_track_quat("Z", "Y").to_matrix().to_4x4(); v = lathe("valve", [(0.0165, 0.010), (0.0165, 0.0345), (0.0160, 0.0355), (0.0150, 0.0357)], C, segments=32); v.data.transform(Matrix.Translation((0, 0, zc)) @ hub); body.append(v); together("faucet", body, "dynamic")
    k = lathe("cap", [(0.0150, 0.0359), (0.0160, 0.0361), (0.0166, 0.0372), (0.0166, 0.0490), (0.0158, 0.0525), (0.0130, 0.0545), (0.0, 0.0552)], C, segments=32); k.data.transform(Matrix.Translation((0, 0, zc)) @ hub); s = Vector((0, 0, zc)) + HUB * 0.044
    r = tube("arm", [s + Vector((0, 0, 0.010)), s + Vector((0, 0, 0.026)) + HUB * 0.006, s + Vector((0, 0, 0.046)) + HUB * 0.016, s + Vector((0, 0, 0.066)) + HUB * 0.028], [0.0058, 0.0050, 0.0048, 0.0056], C, segments=16); pivot(together("lever", [k, r]), (0, 0, zc) + HUB * 0.044 if False else tuple(s))
