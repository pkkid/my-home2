"""Wall-hung air conditioner: one glossy curved front, end caps behind a fine seam, and an open air outlet with a flap and vanes under the front edge. No name and no display."""
from bl.common import *
from tablekit import *


W, G = "enamel-appliance-white", "plastic-white"
FRONT = [(-0.020, 0.2800), (-0.045, 0.2775), (-0.066, 0.2690), (-0.081, 0.2540), (-0.0915, 0.2300), (-0.0990, 0.2000), (-0.1035, 0.1650), (-0.1050, 0.1300), (-0.1040, 0.1000), (-0.1010, 0.0780), (-0.0955, 0.0600)]
LOW = [(-0.0870, 0.0440), (-0.0760, 0.0310), (-0.0620, 0.0200), (-0.0450, 0.0110), (-0.0250, 0.0045), (0.0, 0.0010), (0.040, 0.0), (0.075, 0.0)]


def pull(name, prof, x0, x1, mat, r0=0.0, r1=0.0, caps=True, angle=32):
    """A closed side view (y, z) pulled along x; r0, r1: how much its ends are rounded."""
    P = [Vector(p) for p in prof]; n = len(P); N = []; area = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n)); s = 1 if area > 0 else -1
    for i in range(n): a, b = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized(); m = Vector((a.y + b.y, -a.x - b.x)); N.append(m.normalized() * s if m.length > 1e-6 else Vector((a.y, -a.x)) * s)
    ring = lambda x, d: [(x, p.x - q.x * d, p.y - q.y * d) for p, q in zip(P, N)]; R = []
    for i in range(5) if r0 else (0,): a = math.radians(90 * i / 4); R.append(ring(x0 + r0 * (1 - math.cos(a)), r0 * (1 - math.sin(a))))
    for i in range(4, -1, -1) if r1 else (0,): a = math.radians(90 * i / 4); R.append(ring(x1 - r1 * (1 - math.cos(a)), r1 * (1 - math.sin(a))))
    return loft(name, R, mat, caps=caps, angle=angle)


def build():
    B = 0.105; front = smooth_line(FRONT, 22); low = smooth_line(LOW, 12); full = [(B, 0.2800)] + front + low + [(B, 0.0)]; L = 0.485; c = 0.446; s = 0.404; parts = []
    for k in (-1, 1): a, b = sorted((k * L, k * c)); parts.append(pull("cap", full, a, b, W, 0.007 if k < 0 else 0.0008, 0.0008 if k < 0 else 0.007))
    inner = [(y * 0.985 if y < 0 else y - 0.004, 0.003 + z * 0.978) for y, z in full]
    for k in (-1, 1): a, b = sorted((k * (c + 0.004), k * (c - 0.006))); parts.append(pull("seam", inner, a, b, "plastic-black-matte"))
    for k in (-1, 1): a, b = sorted((k * (c - 0.0022), k * s)); parts.append(pull("side", full, a, b, W, 0.0008 if k < 0 else 0, 0 if k < 0 else 0.0008))
    # the middle: the front ends in a round lip, then the outlet opens under it
    mid = [(B, 0.2800)] + front + [(-0.0925, 0.0560), (-0.0885, 0.0550), (-0.0800, 0.0640), (-0.0300, 0.0700), (0.0100, 0.0600), (0.0100, 0.0130), (-0.0220, 0.0125), (-0.0250, 0.0085), (-0.0235, 0.0046), (0.0, 0.0010), (0.040, 0.0), (B, 0.0)]
    parts.append(pull("middle", mid, -s, s, W, caps=False)); fuse("cover", parts)
    d = []; liner = [(-0.0830, 0.0655), (-0.0300, 0.0692), (0.0090, 0.0592), (0.0090, 0.0140), (-0.0200, 0.0134), (-0.0200, 0.0420), (-0.0780, 0.0560)]; d.append(pull("dark", liner, -s + 0.0005, s - 0.0005, "plastic-black-matte"))
    n = 11
    for i in range(n): x = -s + 0.045 + (2 * s - 0.09) * i / (n - 1); o = box("vane", (-0.0009, -0.066, 0.017), (0.0009, -0.020, 0.052), G, bevel=0.0006); o.data.transform(Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(0.22, 4, "Z")); d.append(o)
    flap = [(-0.0905, 0.0475), (-0.0880, 0.0462), (-0.0720, 0.0315), (-0.0500, 0.0170), (-0.0285, 0.0095), (-0.0280, 0.0068), (-0.0310, 0.0062), (-0.0530, 0.0130), (-0.0750, 0.0270), (-0.0915, 0.0440), (-0.0920, 0.0465)]; T = Matrix.Translation((0, -0.028, 0.008)) @ Matrix.Rotation(math.radians(13), 4, "X") @ Matrix.Translation((0, 0.028, -0.008)); o = pull("flap", flap, -s + 0.004, s - 0.004, G, 0.001, 0.001); o.data.transform(T); d.append(o)
    for x in (-0.27, 0.0, 0.27): d.append(rod("arm", [(x, -0.050, 0.013), (x, -0.036, 0.036)], 0.0028, G, 8))
    fuse("outlet", d); g = []
    for i in range(34): x = -0.42 + 0.84 * i / 33; g.append(box("rib", (x - 0.004, 0.012, 0.2796), (x + 0.004, 0.092, 0.2806), "plastic-black-matte", bevel=0))
    fuse("intake", g)
