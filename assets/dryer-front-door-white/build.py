"""White dryer: sloped silver console, bowed front, and a large dark glass door in a silver frame with a chrome grip along its edge. The door swings to the left, and behind it is a steel drum. Back at y=0.39."""
from bl.common import *
from bathkit import *

from machine import *


def ring(pts, out, cz): return [(x, front(x) - out, cz + z) for x, z in pts]


def build():
    marks = [(-0.150 + dx, q, 0.026 - 0.004 * (i % 3)) for dx in (0.0, 0.110) for i, q in enumerate((0.036, 0.024, 0.012, 0.0, -0.012, -0.024, -0.036))] + [(-0.235, 0.0, 0.014), (-0.262, 0.0, 0.010), (0.118, 0.0, 0.014)]; cz = 0.590; w, h = 0.560, 0.560; R = 0.205
    parts = body(); hole(parts[0], ([(0.215 * math.cos(a), -0.42, cz + 0.215 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 65)[:-1]], (0, 1, 0)), 0.12); fuse("body", parts + console(-0.095, (0.155, 0.275), marks))
    o = lambda i, r: rrect(w - 2 * i, h - 2 * i, r, 9); s = [(0, -0.004, 0.060), (0, 0.0090, 0.060), (0.0015, 0.0130, 0.060), (0.0050, 0.0155, 0.058), (0.0120, 0.0165, 0.054), (0.0420, 0.0175, 0.044), (0.0450, 0.0170, 0.043), (0.0465, 0.0150, 0.042)]; fr = loft("doorframe", [ring(o(i, r), out, cz) for i, out, r in s], "metal-silver-satin", role="dynamic", angle=40)
    if sum(p.normal.y * p.area for p in fr.data.polygons) > 0: fr.data.flip_normals()
    smooth(fr, 40); world_uv(fr); g = [(0.0460, 0.0150, 0.042), (0.0480, 0.0165, 0.041), (0.0800, 0.0205, 0.036), (0.1400, 0.0232, 0.030), (0.2100, 0.0240, 0.020)]; gl = loft("glass", [ring(o(i, r), out, cz) for i, out, r in g], "screen-black-gloss", last=True, role="dynamic", angle=80)
    if sum(p.normal.y * p.area for p in gl.data.polygons) > 0: gl.data.flip_normals()
    smooth(gl, 80); many = lambda q: [tuple(np.array(q[i]) + (np.array(q[(i + 1) % len(q)]) - np.array(q[i])) * j / m) for i in range(len(q)) for m in [26 if i % 10 == 9 else 1] for j in range(m)]; rim = many(o(-0.0035, 0.063)); ov = many(o(0.004, 0.058));      # enough points to follow the bowed front
    c = like(ov, R + 0.010); gap = loft("gap", [ring(rim, -0.001, cz), ring(rim, 0.0004, cz), ring(ov, 0.0004, cz)], "rubber-black", role="dynamic", angle=30); before(gap)
    # Behind the door: a plate of its own, because the light map is black under a closed door, the mouth, the drum with three vanes, and its back wall
    plate = loft("plate", [ring(ov, 0.0004, cz)] + [ring(blend(ov, c, k / 8), 0.0022, cz) for k in range(9)] + [ring(like(ov, R + 0.003), 0.0004, cz), ring(like(ov, R), -0.0050, cz), [(x, FRONT + 0.050, cz + z) for x, z in like(ov, R)]], E, role="dynamic", angle=50); before(plate)
    seal = turned("seal", [(R + 0.002, 0.0), (R - 0.012, 0.004), (R - 0.014, 0.014), (R + 0.010, 0.020)], "rubber-black", segments=56, at=(0, FRONT + 0.046, cz), toward=(0, 1, 0)); B = 0.262; drum = turned("drum", [(R, 0.0), (R + 0.006, 0.010), (B, 0.024), (B, 0.50), (B - 0.02, 0.522)], "steel-brushed", segments=64, at=(0, FRONT + 0.062, cz), toward=(0, 1, 0)); wall = turned("wall", [(B - 0.02, 0.0), (0.10, 0.004), (0.095, -0.006), (0.0, -0.008)], "steel-perforated-gray", segments=64, at=(0, FRONT + 0.584, cz), toward=(0, 1, 0))
    for q in (drum, seal): inside(q, cz)
    before(wall); vanes = []
    for k in range(3): v = box("vane", (-0.022, FRONT + 0.10, -B - 0.004), (0.022, FRONT + 0.55, -B + 0.048), "plastic-silver-gray", bevel=0.016); v.data.transform(Matrix.Translation((0, 0, cz)) @ Matrix.Rotation(math.radians(120 * k + 25), 4, "Y")); v["role"] = "dynamic"; vanes.append(v)
    fuse("tub", [gap, plate, seal, drum, wall, *vanes], "dynamic")
    # The inside of the door: a white pan with a bulge of dark glass that reaches into the mouth
    n = o(0.002, 0.058); pan = loft("pan", [ring(o(0.0, 0.060), 0.0050, cz), ring(n, 0.0038, cz), ring(o(0.030, 0.050), 0.0038, cz), ring(blend(o(0.030, 0.050), like(n, 0.196), 0.5), 0.0038, cz), ring(like(n, 0.196), 0.0038, cz), ring(like(n, 0.188), -0.0060, cz), ring(like(n, 0.178), -0.0350, cz)], E, role="dynamic", angle=45); behind(pan); bowl = loft("bowl", [ring(like(n, r), -y, cz) for r, y in ((0.178, 0.034), (0.172, 0.043), (0.150, 0.052), (0.100, 0.058), (0.040, 0.060))], "glass-lid-smoke", last=True, role="dynamic", angle=70); behind(bowl)
    q = spline(rrect(w - 0.022, h - 0.022, 0.052, 9), 240); right = sorted((math.atan2(z, x), x, z) for x, z in q if -2.25 < math.atan2(z, x) < 0.72); right = [(x, front(x) - 0.0165, cz + z) for _, x, z in right]
    line = spline(right, 40, closed=False); r = np.interp(np.linspace(0, 1, 40), [0, 0.06, 0.5, 0.94, 1], [0.0015, 0.0050, 0.0062, 0.0050, 0.0015]); grip = sweep("grip", line, [oval(a * 1.15, a * 0.85, 12) for a in r], "metal-chrome-polished", side=(0, 1, 0), angle=70)
    hinge = [box("hinge", (-w / 2 - 0.004, front(-w / 2) - 0.010, cz + z - 0.030), (-w / 2 + 0.006, front(-w / 2) + 0.004, cz + z + 0.030), "metal-silver-satin", bevel=0.002) for z in (-0.17, 0.17)]; pivot(fuse("door", [fr, gl, pan, bowl, grip] + hinge, "dynamic"), (-w / 2 + 0.002, front(-w / 2) - 0.010, cz))


def before(o): facing(o, -1)
def behind(o): facing(o, 1)
def facing(o, way):
    if sum(p.normal.y * p.area for p in o.data.polygons) * way < 0: o.data.flip_normals()


def inside(o, cz):
    if sum(p.normal.dot(Vector((-p.center.x, 0, cz - p.center.z))) * p.area for p in o.data.polygons) < 0: o.data.flip_normals()
