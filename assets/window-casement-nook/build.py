"""The three casements of the breakfast nook. The outer two have cranks. A flat board with a small cap joins them to the arched window above."""
from openkit import *

W, Z0, Z1, TOP = 1.75, 0.66, 2.106, 2.225              # TOP: where the arched window begins


def crank(x, y, z):
    """Folded crank of a casement: cover on the frame, and the handle folded over it."""
    m = "metal-bronze-dark"
    o = [ledge("c", x - 0.040, x + 0.040, y, [(0.018, z), (0.020, z + 0.002), (0.017, z + 0.012), (0.009, z + 0.020), (0, z + 0.022)], m, caps=False, role="dynamic")]
    o.append(tube("c", [Vector((x + a, y - b, z + c)) for a, b, c in ((-0.030, 0.021, 0.013), (-0.012, 0.024, 0.017), (0.018, 0.024, 0.016), (0.040, 0.022, 0.012))], [0.0065, 0.0052, 0.0046, 0.0040], m, segments=10, role="dynamic"))
    o.append(tube("c", [Vector((x + a, y - b, z + c)) for a, b, c in ((0.040, 0.022, 0.012), (0.041, 0.030, 0.013), (0.042, 0.042, 0.014))], [0.0045, 0.0062, 0.0058], m, segments=10, role="dynamic"))
    return o


def build():
    P = Parts(-0.030); x0 = -W / 2; w = W / 3
    for k in range(3):
        a, b = x0 + w * k, x0 + w * (k + 1); frame(P, rect(a, Z0, b, Z1), 0.030); sash(P, rect(a + 0.030, Z0 + 0.030, b - 0.030, Z1 - 0.030), 0.044, 0.002)
        if k != 1:
            c = (a + b) / 2; P.put("crank", *crank(c, P.y - 0.012, Z0 + 0.0115)); s = b - 0.018 if k else a + 0.018      # lock lever on the outer side
            P.put("lock", box("l", (s - 0.010, P.y - 0.0165, 1.00), (s + 0.010, P.y - 0.0085, 1.075), VINYL, bevel=0.0025, role="dynamic")); P.put("lock", tube("l", [Vector((s, P.y - 0.018, 1.04)), Vector((s, P.y - 0.028, 1.052)), Vector((s, P.y - 0.027, 1.095))], [0.0065, 0.0058, 0.0045], VINYL, segments=10, role="dynamic"))
    side = 0.080; casing("casing-legs", lambda i, q=legs(x0, Z0 + 0.010, -x0, Z1): q(i), width=side)
    head = Z1 + side; cover = [(0, Z1), (0.016, Z1), (0.018, Z1 + 0.002), (0.018, TOP - 0.022), (0.020, TOP - 0.020), (0.021, TOP - 0.012), (0.021, TOP - 0.002), (0.019, TOP), (0, TOP)]
    bpy.data.objects.remove(bpy.data.objects["casing-legs"])      # legs only: the flat board takes the place of the top piece
    for k, s in enumerate((-1, 1)):
        run = [(-a * side / 0.068, -WALL - out) for out, a in reversed(BAND)]; e = s * W / 2
        q = (lambda i: [(e - i, Z0 + 0.010), (e - i, Z1)]) if s > 0 else (lambda i: [(e + i, Z1), (e + i, Z0 + 0.010)])
        ring(f"casing-leg-{k + 1}", q, run, TRIM, closed=False, molding=True)
    ledge("casing-head", x0 - side + 0.0215, -x0 + side - 0.0215, -WALL, [(d + 0.007, z) for d, z in cover[1:-1]] + [(0, TOP)], TRIM, caps=False)
    stool(x0, -x0, Z0, side, back=-0.043); P.done(); finish()
