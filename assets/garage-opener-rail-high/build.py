"""The black rail between the garage door and its opener: chain, trolley, arm to the door, hanger, and red release cord.
Same origin as door-garage-overhead: middle of the opening, garage floor, middle of the wall. The opener itself is another asset; its front goes to y = -2.73.
The trolley with its cord and the arm move with the door, see bl/sectional.py."""
from openkit import *
from bl.sectional import HOLD, RAIL, REST

X, Z, BLACK, ZINC = -0.060, 2.647, "metal-black-powder", "steel-galvanized"


def build():
    y0, y1 = -WALL - 0.050, -2.735; w = 0.0175; t = 0.003; T_ = [(-w, 0), (w, 0), (w, t), (t, t), (t, 0.036), (w * 0.7, 0.036), (w * 0.7, 0.036 + t), (-w * 0.7, 0.036 + t), (-w * 0.7, 0.036), (-t, 0.036), (-t, t), (-w, t)]
    run("rail", T_, [(X, y0, Z), (X, y1, Z)], BLACK); o = bpy.data.objects["rail"]; o["role"] = "dynamic"; parts = []
    for k, dx in enumerate((-0.010, 0.010)): c = coil("c", 0, -y1 + y0 - 0.02, 0, 0, 0.0042, 0.0014, 0.0190, ZINC, 4); c.rotation_euler = (math.radians(90), math.radians(90), 0); c.rotation_euler = Matrix.Rotation(math.radians(90), 3, "X").to_euler(); c.location = (X + dx, y0 - 0.01, Z + 0.045); c.name = f"chain-{k + 1}"
    sprocket = lathe("p", [(0, 0), (0.016, 0), (0.018, 0.002), (0.018, 0.006), (0.016, 0.008), (0, 0.008)], ZINC, segments=20, role="dynamic"); sprocket.location = (X, y0 - 0.012, Z + 0.041); parts.append(sprocket)
    parts += [box("p", (X - 0.022, -WALL - 0.052, Z - 0.012), (X - 0.019, -WALL - 0.001, Z + 0.050), BLACK, bevel=0.0008, role="dynamic"), box("p", (X + 0.019, -WALL - 0.052, Z - 0.012), (X + 0.022, -WALL - 0.001, Z + 0.050), BLACK, bevel=0.0008, role="dynamic"), box("p", (X - 0.022, -WALL - 0.004, Z - 0.030), (X + 0.022, -WALL, Z + 0.060), BLACK, bevel=0.0008, role="dynamic")]
    ty = -0.36; slide = [box("p", (X - 0.028, ty - 0.070, Z - 0.018), (X + 0.028, ty + 0.070, Z + 0.004), "plastic-black-satin", bevel=0.004, role="dynamic")]                   # trolley
    face = -WALL - 0.055; end = Vector((X * 0.5, *HOLD)); top = Vector((X, REST, RAIL)); mid = top.lerp(end, 0.62)
    def bar(a, b, half, thick):                          # a flat steel bar with rounded ends
        d = (b - a).normalized(); side = Vector((1, 0, 0)); n = d.cross(side).normalized(); L = (b - a).length; o = box("p", (-thick / 2, -half, -0.008), (thick / 2, half, L + 0.008), BLACK, bevel=0.001, role="dynamic"); m = Matrix((side, n, d)).transposed().to_4x4(); m.translation = a
        if m.to_3x3().determinant() < 0: m = m @ Matrix.Diagonal((-1, 1, 1, 1))
        o.data.transform(m); o.data.update(); return o
    arm = [bar(top, mid + (mid - top).normalized() * 0.05, 0.016, 0.003), bar(mid - (mid - top).normalized() * 0.05 + Vector((0.0035, 0, 0)), end + Vector((0.0035, 0, 0)), 0.016, 0.003), box("p", (end.x - 0.012, end.y - 0.010, 2.247), (end.x + 0.018, face - 0.030, 2.292), BLACK, bevel=0.001, role="dynamic")]
    for p in (top, mid, end): c = lathe("p", [(0, -0.012), (0.0055, -0.012), (0.0055, 0.014), (0, 0.014)], ZINC, segments=10, role="dynamic"); c.rotation_euler = (0, math.radians(90), 0); c.location = p; arm.append(c)
    join("rail-parts", parts); c = Vector((X - 0.012, ty - 0.045, Z - 0.018)); red = "plastic-red-gloss"
    cord = tube("c", [c, c + Vector((0.002, 0.003, -0.10)), c + Vector((-0.001, -0.002, -0.22)), c + Vector((0, 0, -0.33))], [0.0021] * 4, red, segments=8, role="dynamic"); k = tube("c", [c + Vector((-0.032, 0, -0.335)), c + Vector((0, 0, -0.338)), c + Vector((0.032, 0, -0.335))], [0.0062, 0.0074, 0.0062], red, segments=12, role="dynamic"); join("cord", [cord, k])
    for name, all_, at in (("trolley", [*slide, bpy.data.objects["cord"]], (0, REST, 0)), ("arm", arm, (0, REST, RAIL))): pivot(name, all_, at)
    finish()


def pivot(name, parts, at):
    for q in parts: q.data.transform(q.matrix_basis); q.matrix_basis = Matrix()
    o = join(name, parts); o["role"] = "dynamic"; o.data.transform(Matrix.Translation(-Vector(at))); o.location = at
