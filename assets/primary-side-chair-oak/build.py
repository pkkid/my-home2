"""Chair between the bath door and the dresser."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


def build():
    P = []; lean = lambda z: .200 + max(0, z - .43) * .13
    for s in (-1, 1):
        P.append(bar("post", [(s * .195, lean(z) + (.035 if z < .1 else .010 if z < .3 else 0), z) for z in (0, .10, .25, .43, .60, .75, .86)], .034, .026, OAK, across=(1, 0, 0), r=.006)); P.append(board("leg", (s * .213, -.235, 0), (s * .176, -.198, .425), OAK, "z", .004, 3 + s)); P.append(board("rail", (s * .204, -.20, .365), (s * .186, .20, .425), OAK, "y", .002, 6 + s)); P.append(board("stretcher", (s * .202, -.20, .165), (s * .186, .205, .195), OAK, "y", .002, 9 + s))
    P += [board("apron", (-.178, -.228, .365), (.178, -.208, .425), OAK, "x", .002, 12), board("apron", (-.18, .190, .365), (.18, .208, .425), OAK, "x", .002, 13), board("cross", (-.187, -.03, .168), (.187, -.012, .192), OAK, "x", .002, 14)]
    n = 24; up = [(-.215 + .43 * i / n, .872 + .018 * math.sin(math.pi * i / n)) for i in range(n + 1)]; o = extrude("top", [(-.215, .775), (.215, .775)] + up[::-1], .024, OAK, at=-.012, bevel=.004); c = extrude("hole", [(.070 * math.cos(a), .838 + .016 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], .08, OAK, at=-.04)
    m = o.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = c; apply(o); bpy.data.objects.remove(c); o.data.transform(Matrix.Translation((0, lean(.83), 0))); harden(o, 35); P.append(grain(o, "x", 16)); P.append(board("low", (-.185, lean(.53) - .009, .505), (.185, lean(.53) + .009, .545), OAK, "x", .003, 17))
    for i in range(4): x = -.120 + .08 * i; P.append(bar("slat", [(x, lean(z), z) for z in (.54, .66, .78)], .052, .010, OAK, across=(1, 0, 0), r=.003))
    s = soft.block("seat", (-.220, -.250, .418), (.220, .195, .470), .020, "fabric-seat-taupe", step=.06, warp=lambda p: Vector((p.x, p.y, p.z + .010 * (1 - (p.x / .22) ** 2) * (1 - ((p.y + .03) / .23) ** 2) * (p.z > .45)))); world_uv(s); P.append(s); fuse("chair", P)
