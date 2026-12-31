"""Hall organizer of brown stained wood: crown, chalkboard, two posts with cut-out feet, two black wire baskets, small hooks at the sides. Wall at y=0, origin in the middle of the back."""
from bl.common import *
from hallkit import *

WOOD, WIRE, IN, OUT = "wood-oak-brown", "metal-black-powder", 0.129, 0.1915      # posts reach from IN to OUT
FACE = -0.0200                                             # front of the posts


def post(s):
    """One long board; its foot curves in toward the wall side of the opening."""
    foot = [(IN, 0.115), (IN, 0.060)] + [(IN + 0.030 * (1 - math.cos(a)) * 0.55, 0.060 - 0.050 * math.sin(a)) for a in (math.radians(d) for d in (20, 40, 60, 80))] + [(IN + 0.024, 0.0), (OUT - 0.004, 0.0), (OUT, 0.004)]
    P = [(s * x, z) for x, z in [(OUT, 0.972), (IN, 0.972)] + foot]; o = extrude("post", P, 0.0200, WOOD, "y", FACE, 0.0014, angle=40); return grain(o, "z", 4 + s)


def apron():
    """The lowest rail with its scalloped edge."""
    n = 28; low = [(-IN - 0.001 + 2 * (IN + 0.001) * i / n, 0) for i in range(n + 1)]; wave = lambda x: 0.086 + 0.007 * math.cos(x / IN * math.pi * 3) * (1 - 0.35 * abs(x) / IN) - 0.016 * max(0, abs(x) / IN - 0.70) / 0.3
    P = [(x, wave(x)) for x, _ in low] + [(IN + 0.001, 0.140), (-IN - 0.001, 0.140)]; o = extrude("apron", P, 0.0165, WOOD, "y", FACE + 0.002, 0.0012, angle=40); return grain(o, "x", 11)


def basket(z0, z1, front_top, front_low):
    """Open wire basket that leans forward: flat back against the posts, wider at the top."""
    w0, w1 = 0.150, 0.172; back = FACE - 0.0032; p = []; R, r = 0.0021, 0.00135; at = lambda t: (w0 + (w1 - w0) * t, front_low + (front_top - front_low) * t, z0 + (z1 - z0) * t)
    for t, rad in ((1, R), (0.66, r), (0.33, r), (0, R)):
        w, f, z = at(t); p.append(rod("ring", corner_path([(-w, back, z), (-w, f, z), (w, f, z), (w, back, z)], 0.012, 4), rad, WIRE, 6))
        if t in (0, 1): p.append(rod("back", [(-w, back, z), (w, back, z)], rad, WIRE, 6))
    n = 15
    for i in range(n + 1):
        k = -1 + 2 * i / n; a, b = at(1), at(0); k2 = max(-0.93, min(0.93, k)); p.append(rod("wire", corner_path([(k2 * a[0], a[1] - 0.0012, a[2] + 0.001), (k2 * b[0], b[1] - 0.0012, b[2] - 0.0015), (k2 * b[0], back, b[2] - 0.0015)], 0.004, 2), r, WIRE, 5))
        if i % 3 == 0: p.append(rod("wire", [(k2 * a[0], back + 0.0005, a[2]), (k2 * b[0], back + 0.0005, b[2])], r, WIRE, 5))
    for s in (-1, 1):
        for j in (1, 2): a, b = at(1), at(0); q = j / 3; p.append(rod("wire", [(s * (a[0] + 0.0012), back + (a[1] - back) * q, a[2]), (s * (b[0] + 0.0012), back + (b[1] - back) * q, b[2])], r, WIRE, 5))
        x, _, z = at(1); p.append(rod("loop", [(s * (IN + 0.031), back, z + 0.002), (s * (IN + 0.031), back - 0.001, z - 0.012)], 0.0019, WIRE, 6)); p += screw((s * (IN + 0.031), FACE, z + 0.004), (0, -1, 0), 0.0042, "metal-black-powder", cross=True, turn=0.4 + s, high=0.0020)
    return p


def hook(s, z):
    """Small screw hook at the side of a post, open at the top."""
    x = s * OUT; line = [Vector((x, -0.011, z)), Vector((x + s * 0.005, -0.011, z))] + [Vector((x + s * (0.0125 + 0.0075 * math.cos(a)), -0.011, z + 0.0005 + 0.0085 * math.sin(a))) for a in (math.radians(d) for d in (180, 215, 250, 285, 320, 355, 25))]
    c = lathe("rose", [(0.0050, 0), (0.0046, 0.0012), (0.0022, 0.0020), (0, 0.0021)], "metal-bronze-olive", segments=12, role="dynamic"); return [rod("hook", line, 0.0013, "metal-bronze-olive", 6), place(c, (x, -0.011, z), (s, 0, 0))]


LEDGE = 0.7525                                             # what the chalk lies on


def chalk():
    """A narrow ledge under the board with a lip, and on it two sticks of chalk and a small felt eraser, so that everybody sees what the board is for."""
    fuse("ledge", [board("shelf", (-IN + 0.001, -0.0440, LEDGE - 0.0060), (IN - 0.001, -0.0105, LEDGE), WOOD, "x", 0.0012, 21), board("lip", (-IN + 0.001, -0.0470, LEDGE - 0.0060), (IN - 0.001, -0.0435, LEDGE + 0.0045), WOOD, "x", 0.0012, 22)])
    for x, y, turn, long, mat in ((-0.052, -0.0310, 0.10, 0.030, "ceramic-white"), (0.018, -0.0265, -0.06, 0.019, "ceramic-white")):
        o = lathe("chalk", [(0.0, 0.0), (0.0040, 0.0), (0.0048, 0.0008), (0.0048, 2 * long - 0.0008), (0.0040, 2 * long), (0.0, 2 * long)], mat, segments=14, role="dynamic"); o.data.transform(Matrix.Translation((x, y, LEDGE + 0.0048)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((0, 0, -long)))
    board("eraser-back", (0.0560, -0.0410, LEDGE + 0.0110), (0.1120, -0.0170, LEDGE + 0.0190), WOOD, "x", 0.0020, 23); box("eraser-felt", (0.0570, -0.0400, LEDGE), (0.1110, -0.0180, LEDGE + 0.0112), "mat-plush-charcoal", 0.0010, role="dynamic")


def build():
    p = [post(-1), post(1), apron(), board("rail", (-IN, FACE + 0.002, 0.898), (IN, -0.002, 0.972), WOOD, "x", 0.0012, 1), board("rail", (-IN, FACE + 0.002, 0.690), (IN, -0.002, 0.748), WOOD, "x", 0.0012, 2), board("rail", (-IN, FACE + 0.002, 0.362), (IN, -0.002, 0.428), WOOD, "x", 0.0012, 3)]
    p += [board("cap", (-0.2100, -0.0450, 0.9850), (0.2100, 0.0, 1.0000), WOOD, "x", 0.0030, 14), board("cove", (-0.2030, -0.0375, 0.9785), (0.2030, 0.0, 0.9852), WOOD, "x", 0.0022, 15), board("bed", (-0.1970, -0.0300, 0.9660), (0.1970, 0.0, 0.9788), WOOD, "x", 0.0035, 16)]
    fuse("frame", p); b = box("chalkboard", (-IN - 0.002, -0.0110, 0.740), (IN + 0.002, -0.0060, 0.904), "chalkboard-black", 0); chalk(); w = basket(0.452, 0.612, -0.1230, -0.0800) + basket(0.160, 0.320, -0.1230, -0.0800); fuse("baskets", w); h = []
    for s in (-1, 1):
        for z in (0.585, 0.345): h += hook(s, z)
    fuse("hooks", h)
    for o in list(bpy.context.scene.objects): o.data.transform(Matrix.Translation((0, 0, -0.5)))
