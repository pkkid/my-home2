"""Slanted knife block in reddish wood, with black riveted handles in three rows and a pair of scissors."""
from appliance import *
D = Vector((0, -0.42, 0.9075)); N = Vector((0, 0.9075, 0.42)); A = Vector((0, -0.0696, 0.118))         # along the knives, from belly to back, front edge of the top face


def build():
    M = Matrix((Vector((1, 0, 0)), N, D)).transposed().to_4x4(); M.translation = A; I = M.inverted(); K, S = "plastic-black-satin", "metal-aluminum-satin"
    side = [(0.098, 0.0), (-0.015, 0.0), (-0.0696, 0.118), (0.0234, 0.161)]; e = 0.0032
    def ring_(x, d):                                            # the outline from the side, corners rounded
        P = rounded([Vector((0, a, b)) for a, b in side], 0.006, 4, closed=True); c = sum(P, Vector()) / len(P); return [Vector((x, *(p + (c - p).normalized() * d).yz)) for p in P]
    w = 0.057; b = skin("block", [ring_(-w, e), ring_(-w + e * 0.35, e * 0.35), ring_(-w + e, 0), ring_(w - e, 0), ring_(w - e * 0.35, e * 0.35), ring_(w, e)], "wood-cherry-red", uv=False)
    uv = b.data.uv_layers.new(name="UVMap")                     # the grain runs with the knives
    for p in b.data.polygons:
        n = I.to_3x3() @ p.normal
        for l in p.loop_indices: q = I @ b.data.vertices[b.data.loops[l].vertex_index].co; uv.data[l].uv = ((q.z / 0.36, (q.y + 0.4 * q.x * (abs(n.x) < 0.5)) / 0.36) if abs(n.z) < 0.7 else (q.x * 0.35 / 0.36, q.y / 0.36))
    parts = [b]
    def knife(x, u, l, w, t, lean=0.0):                         # handle: slim at the collar, fuller at the end, bent a little toward the belly
        prof = [(0.0, 0.80), (0.12, 0.86), (0.35, 0.96), (0.6, 0.92), (0.8, 0.98), (0.93, 1.06), (0.985, 0.98), (1.0, 0.80)]; bend = lambda s: -0.0035 * math.sin(s * 2.6)
        out = [solid("slot", x - t * 0.32, x + t * 0.32, u - w * 0.95, u + w * 0.95, 0.0002, 0.0006, "rubber-black", r=0.0008, e=0.0001, plane="xy", k=2), solid("blade", x - 0.0011, x + 0.0011, u - w * 0.72, u + w * 0.72, -0.004, 0.010, S, r=0.0004, e=0.0002, plane="xy", k=1), solid("collar", x - t * 0.46, x + t * 0.46, u - w * 0.80, u + w * 0.80, 0.0085, 0.0185, S, r=t * 0.3, e=0.0008, plane="xy", k=2)]
        out.append(loft("handle", [(x - t / 2 * k, x + t / 2 * k, u - w * k + bend(s), u + w * k + bend(s), t * 0.42 * k, 0.018 + l * s) for s, k in prof], K, plane="xy", k=2, hard=False, angle=60))
        for s in (0.2, 0.5, 0.8):
            for q in (-1, 1): out.append(turn("rivet", [(0.0024, 0.0), (0.0022, 0.0005), (0.0, 0.0006)], S, (x + q * (t / 2 * 0.955 - 0.0001), u + bend(s), 0.018 + l * s), "x" if q > 0 else "-x", 8))
        return out
    R = []
    for i in range(4): R += knife(-0.039 + i * 0.026, 0.0150, 0.066, 0.0062, 0.0115)
    for i, (l, w_) in enumerate(((0.076, 0.0072), (0.076, 0.0072), (0.080, 0.0078))): R += knife(-0.036 + i * 0.025, 0.0425, l, w_, 0.0128)
    for i, (l, w_) in enumerate(((0.078, 0.0100), (0.079, 0.0096), (0.078, 0.0092))): R += knife(-0.036 + i * 0.027, 0.0780, l, w_, 0.0145)
    for s in (-1, 1):                                           # scissors: two loops
        c = Vector((0.0415, 0.0585 + s * 0.0145, 0.052)); line = [c + Vector((0, 0.0125 * math.cos(t), 0.0215 * math.sin(t))) for t in (i * math.tau / 20 for i in range(20))]; R.append(sweep("loop", line, rr(-0.0032, 0.0032, -0.0045, 0.0045, 0.0028, 3), K, up=(1, 0, 0), closed=True, hard=False, angle=60)); R.append(sweep("shank", path([(0.0415, 0.0585 + s * 0.003, -0.002), (0.0415, 0.0585 + s * 0.005, 0.016), (0.0415, 0.0585 + s * 0.010, 0.032)], 4), rr(-0.0028, 0.0028, -0.0042, 0.0042, 0.0022, 3), K, up=(1, 0, 0), hard=False, angle=60))
    R.append(solid("slot", 0.0385, 0.0445, 0.0445, 0.0725, 0.0002, 0.0006, "rubber-black", r=0.002, e=0.0001, plane="xy", k=2))
    for o in R: world_uv(o); o.data.transform(M)
    parts += R + [solid("foot", x - 0.008, x + 0.008, y - 0.008, y + 0.008, -0.0001, 0.0012, "rubber-black", r=0.005, e=0.0004, plane="xy") for x in (-0.044, 0.044) for y in (0.0, 0.082)]; together("knife-block", parts)
