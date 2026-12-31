"""A red frog of bolts and nuts on a gear, arms wide, with a ball on a cable. From the owner's photos."""
import importlib.util, math
from bl.common import *

spec = importlib.util.spec_from_file_location("frogkit", ROOT / "assets/figure-frog-red/frogkit.py"); k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)


def build():
    k.begin("paint-figure-red"); ring = [(0.0155 * math.cos(math.radians(60 * i + 30)), 0.0155 * math.sin(math.radians(60 * i + 30)), 0.0048) for i in range(6)]
    k.gear(0.0305, 0.0180, 40, 0.0022, [(0, 0, 0.0055), *ring], flat=-0.0265)
    # a square tube behind the legs
    for x0, y0, x1, y1 in ((-0.0100, 0.0130, 0.0040, 0.0146), (-0.0100, 0.0254, 0.0040, 0.0270), (-0.0100, 0.0130, -0.0084, 0.0270), (0.0024, 0.0130, 0.0040, 0.0270)): k.keep(box("p", (x0, y0, 0.0170), (x1, y1, 0.0560), k.PAINT[0], bevel=0.0005, role="dynamic"), 30)
    for s in (-1, 1):
        foot, knee, hip = (s * 0.0235, -0.012, 0.0185), (s * 0.0170, -0.016, 0.0520), (s * 0.0062, -0.004, 0.0860)
        k.bolt(foot, knee, 0.0029); k.bolt(knee, hip, 0.0029); k.nut(knee, Vector(hip) - Vector(foot), 0.0050, 0.0062); k.blob(foot, 0.0042, (1.1, 1.1, 0.7)); k.nut((s * 0.0062, -0.004, 0.0870), (0, 0, 1), 0.0042, 0.0050); k.rod([(s * 0.0062, -0.004, 0.0860), (s * 0.0058, -0.002, 0.1000)], 0.0024)
        k.nut((s * 0.0115, -0.002, 0.0998), (1, 0, -s * 0.15), 0.0052, 0.0075)
    k.bolt((-0.0062, -0.004, 0.0880), (0.0062, -0.004, 0.0880), 0.0030); k.rod([(-0.012, -0.002, 0.0998), (0.012, -0.002, 0.0998)], 0.0032)
    # the arm with the ball
    a, b, c = (-0.0130, -0.002, 0.0990), (-0.0400, -0.014, 0.0950), (-0.0500, -0.026, 0.0935); k.bolt(a, b, 0.0029); k.nut(b, Vector(c) - Vector(a), 0.0056, 0.0050); k.rod([b, c, (-0.0525, -0.029, 0.0590)], 0.0021, 0.003); k.blob(c, 0.0036)
    # the arm with the handle
    a, b, c = (0.0130, -0.002, 0.0985), (0.0420, -0.012, 0.0870), (0.0640, -0.024, 0.0770); k.bolt(a, b, 0.0029); k.nut(b, Vector(c) - Vector(a), 0.0054, 0.0060); k.bolt(b, c, 0.0029); k.bolt((0.0640, -0.026, 0.0830), (0.0725, -0.030, 0.0540), 0.0033); k.head((0.0636, -0.026, 0.0845), (-0.25, 0.1, 1), 0.0058, 0.0040)
    k.wire([(-0.0490, -0.027, 0.0930), (-0.0330, -0.027, 0.0760), (-0.0130, -0.028, 0.0520), (0.0080, -0.029, 0.0350), (0.0250, -0.030, 0.0335), (0.0390, -0.030, 0.0480), (0.0460, -0.029, 0.0690), (0.0520, -0.028, 0.0830), (0.0600, -0.027, 0.0860)], 0.0015)
    # the head: two caps with an open mouth
    tilt = (0, -0.26, 1); k.lathe_to([(0, 0), (0.0126, 0), (0.0132, 0.0007), (0.0128, 0.0014), (0, 0.0008)], (0, -0.004, 0.1040), (0, -0.05, 1), 22); k.dome((0, -0.002, 0.1080), tilt, 0.0136, 0.0145); k.blob((0, 0.003, 0.1060), 0.0065, (1.1, 0.8, 0.9))
    for s in (-1, 1): k.blob((s * 0.0098, -0.0050, 0.1240), 0.0036); k.head((s * 0.0106, -0.0078, 0.1262), (s * 0.25, -0.8, 0.5), 0.0036, 0.0030, 12)
    k.lathe_to([(0, 0), (0.0040, 0), (0.0022, 0.0030), (0, 0.0030)], (-0.0525, -0.029, 0.0545), (0, 0, 1), 12)
    ball = k.famkit.ball((-0.0525, -0.029, 0.0400), 0.0166, None, "paint-figure-ball", seg=28, rings=18); uv = ball.data.uv_layers.get("UVMap") or ball.data.uv_layers.new(name="UVMap")
    for p in ball.data.polygons:
        base = None
        for l in p.loop_indices:
            q = (ball.data.vertices[ball.data.loops[l].vertex_index].co - Vector((-0.0525, -0.029, 0.0400))) / 0.0166; u = math.atan2(q.x, -q.y) / (2 * math.pi) + 0.5; base = u if base is None else base; u += round(base - u); uv.data[l].uv = (u, math.acos(max(-1, min(1, -q.z))) / math.pi)
    k.PARTS.append(ball); k.finish("figure")
