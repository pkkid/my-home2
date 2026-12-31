"""Green rosette with thick leaves in a white ceramic cube with a panda on it: painted face, two round black ears on the front corners, and a notch below between the feet. After the owner's photo."""
import math, random
from bl.common import *
from leafkit import Leaves, soil

A, H, WALL = 0.088, 0.080, 0.005


def build():
    outer = pillow_box("cube", (A, A), H, "ceramic-white", crown=0, edge=0.004, corner=0.007, cells=0.05, role="dynamic"); inner = pillow_box("hole", (A - 2 * WALL, A - 2 * WALL), H, None, crown=0, edge=0.004, corner=0.005, cells=0.05); inner.location.z = 0.012; bpy.context.view_layer.update()
    m = outer.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = inner; apply(outer); bpy.data.objects.remove(inner)
    for turn in (0, 90): n = pillow_box("notch", (A * 0.52, A * 1.2), 0.012, None, crown=0, edge=0.002, corner=0.002, cells=0.05); n.location.z = -0.0085; n.rotation_euler.z = math.radians(turn); bpy.context.view_layer.update(); m = outer.modifiers.new("cut", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = n; apply(outer); bpy.data.objects.remove(n)
    for i in reversed([i for i, x in enumerate(outer.data.materials) if x is None]): outer.data.materials.pop(index=i)
    smooth(outer, 40); f = -A / 2; face = []
    def dab(x, z, a, b, mat, up=0.0006, tilt=0.0, seg=18):       # one dab of glaze, slightly raised
        o = lathe("dab", [(1.0, -0.2), (0.96, 0.45), (0.80, 0.85), (0.45, 1.0), (0, 1.0)], mat, segments=seg, role="dynamic"); o.data.transform(Matrix.Translation((x, f, z)) @ Matrix.Rotation(math.radians(tilt), 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Diagonal((a, b, up, 1))); smooth(o, 80); face.append(o)
    for s in (-1, 1):
        dab(s * 0.0165, 0.0480, 0.0062, 0.0078, "enamel-black", 0.0005, s * 24); dab(s * 0.0155, 0.0478, 0.0037, 0.0037, "ceramic-white", 0.0009); dab(s * 0.0152, 0.0476, 0.0019, 0.0021, "enamel-black", 0.0012, seg=12)
        e = lathe("ear", [(0, -0.0075), (0.0060, -0.0060), (0.0086, -0.0015), (0.0088, 0.0020), (0.0070, 0.0058), (0.0035, 0.0078), (0, 0.0082)], "enamel-black", segments=18, role="dynamic"); e.data.transform(Matrix.Translation((s * (A / 2 - 0.0125), f + 0.0060, H + 0.0005)) @ Matrix.Diagonal((1, 0.72, 0.90, 1))); smooth(e, 80); face.append(e)
    dab(0, 0.0400, 0.0042, 0.0032, "enamel-black", 0.0012)
    for s in (-1, 1): face.append(tube("mouth", [Vector((s * 0.0036 + 0.0036 * math.cos(t), f - 0.0002, 0.0350 - 0.0030 * math.sin(t))) for t in (math.radians(d) for d in (0, 45, 90, 135, 180))], [0.0004, 0.0005, 0.0005, 0.0005, 0.0004], "enamel-black", segments=4, role="dynamic"))
    join("pot", [outer, *face]); hw = A / 2 - WALL + 0.0008
    soil("soil", lambda a: hw / max(abs(math.cos(a)), abs(math.sin(a))) * (0.985 if abs(abs(math.tan(a)) - 1) < 0.2 else 1), 0.071, dome=0.004, segments=16, rings=5)
    rnd = random.Random(2); L = Leaves(); n = 34; golden = math.radians(137.508); shape = lambda t: (0.55 + 1.15 * t if t < 0.35 else 0.9525 + 0.0475 * math.sin((t - 0.35) * 6)) * (1 - max(0, (t - 0.55) / 0.45) ** 2.2) if t < 1 else 0
    for i in range(n):
        q = i / (n - 1); a = i * golden; ln = 0.027 + 0.036 * q ** 0.8 * rnd.uniform(0.92, 1.06); rise = 1.42 - 1.13 * q ** 0.85 + rnd.uniform(-0.05, 0.05); e = Vector((math.cos(a), math.sin(a), 0)); fwd = e * math.cos(rise) + Vector((0, 0, math.sin(rise))); up = -e * math.sin(rise) + Vector((0, 0, math.cos(rise)))
        L.fat(e * (0.0015 + 0.004 * q) + Vector((0, 0, 0.1005 - 0.0225 * q)), fwd, up, ln, 0.0105 + 0.0095 * q ** 0.7, 0.0045 + 0.0022 * q, shape, rnd.randrange(4), bend=0.42 + 0.35 * q, ny=6, rim=8)
    L.done("rosette", "leaf-succulent")
