"""Light gray electric panel on one wide pine board, with a metal outlet box beside it. The door opens. Inside, the main breaker and two columns of nine small ones, each with its number, and the list of rooms on the back of the door, line by line beside them.
The handles turn about an upright line: 0 is on, toward the middle. web/src/engine/breakers.ts moves them and knows which room each one is for."""
from cellarkit import *
C, FACE = -0.040, -0.118                                        # middle of the case, and how far its front stands out from the wall
G, DARK, BLACK = "enamel-panel-gray", "metal-paint-gray", "plastic-black-matte"; TOP, STEP = 0.165, 0.0345; LOW = TOP + STEP / 2 + 0.04025 - 0.3585      # the lines of the list are level with the breakers


def paper(name, x0, x1, z0, z1, y, u0, v0, back=False, scale=1):
    """A piece of the sheet label-basement, whose upper left corner is at u0, v0 in meters. back: seen from behind (+y). scale: how large it is on the sheet."""
    P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]; w, h = (x1 - x0) * scale, (z1 - z0) * scale; T = [(u0, v0 + h), (u0 + w, v0 + h), (u0 + w, v0), (u0, v0)]
    if back: T = [T[1], T[0], T[3], T[2]]
    me = bpy.data.meshes.new(name); me.from_pydata(P, [], [(3, 2, 1, 0) if back else (0, 1, 2, 3)]); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: a, b = T[l.vertex_index]; uv.data[l.index].uv = (a / 0.42, 1 - b / 0.32)
    return add(name, me, "label-basement", role="dynamic")


def handle(name, at, w, h, out, mat=BLACK):
    """A lever that leans toward the middle of the panel. Its origin is the line it turns about."""
    s = 1 if at[0] < C else -1; o = box(name, (-w / 2, -out, -h / 2), (w / 2, 0.004, h / 2), mat, 0.0014, role="dynamic")
    for v in o.data.vertices: v.co.z *= 1 - 0.18 * max(-v.co.y / out, 0)
    harden(o, 40); o.data.transform(Matrix.Rotation(math.radians(24 * s), 4, "Z")); o.location = at; return o


def build():
    b = box("board", (-0.17, -0.019, -0.55), (0.290, 0.0, 0.75), "lumber-spruce", 0.002); world_uv(b, "x"); shift(b, 0.3, 0.01)
    # the case: a cover with a hole for the door, its rim bent back, and the dark room behind it
    x0, x1, z0, z1 = C - 0.195, C + 0.195, -0.45, 0.50; hx0, hx1, hz0, hz1 = C - 0.118, C + 0.118, -0.328, 0.368
    cover = box("cover", (x0, FACE, z0), (x1, FACE + 0.012, z1), G, 0.005); cut(cover, (hx0, FACE - 0.01, hz0), (hx1, FACE + 0.02, hz1)); harden(cover, 40)
    case = [cover, box("side", (x0 + 0.008, FACE + 0.011, z0 + 0.008), (x0 + 0.010, -0.0185, z1 - 0.008), G, 0), box("side", (x1 - 0.010, FACE + 0.011, z0 + 0.008), (x1 - 0.008, -0.0185, z1 - 0.008), G, 0), box("side", (x0 + 0.008, FACE + 0.011, z1 - 0.010), (x1 - 0.008, -0.0185, z1 - 0.008), G, 0), box("side", (x0 + 0.008, FACE + 0.011, z0 + 0.008), (x1 - 0.008, -0.0185, z0 + 0.010), G, 0)]; join("panel", case)
    D = FACE + 0.024; dead = [box("dead", (hx0 - 0.02, D, hz0 - 0.02), (hx1 + 0.02, D + 0.0015, hz1 + 0.02), DARK, 0)]; body = []
    body.append(box("main-body", (C - 0.052, D - 0.012, 0.222), (C + 0.052, D, 0.330), BLACK, 0.002)); body.append(box("main-well", (C - 0.026, D - 0.0128, 0.244), (C + 0.026, D - 0.0118, 0.308), "backing-black", 0))
    for k in range(18):
        s = -1 if k % 2 == 0 else 1; z = TOP - STEP * (k // 2); x = C + s * 0.0405
        if k == 17: body.append(box("plate", (x - 0.035, D - 0.0018, z - 0.0158), (x + 0.035, D, z + 0.0158), DARK, 0.0006)); continue
        body += [box("breaker", (x - 0.035, D - 0.0085, z - 0.0158), (x + 0.035, D, z + 0.0158), BLACK, 0.0012), box("well", (x - 0.013, D - 0.0091, z - 0.0085), (x + 0.013, D - 0.0083, z + 0.0085), "backing-black", 0), paper("number", x + s * 0.0243 - 0.0085, x + s * 0.0243 + 0.0085, z - 0.007, z + 0.007, D - 0.0088, 0.185 + 0.0262 * (k % 3), 0.190 + 0.0214 * (k // 3), scale=1.5)]
        handle(f"breaker-{k + 1}", (x, D - 0.0078, z), 0.0085, 0.0145, 0.0125)
    m = handle("breaker-main", (C + 0.0001, D - 0.0110, 0.276), 0.018, 0.052, 0.0115)      # short enough for the closed door
    for z in (-0.185, -0.235, -0.285): body.append(box("blank", (C - 0.0755, D - 0.0018, z - 0.022), (C + 0.0755, D, z + 0.022), DARK, 0.0006))
    join("inside", dead); [(o.__setitem__("role", "dynamic"), o.data.uv_layers or world_uv(o)) for o in body]; join("bodies", body)
    # the door, hung on the left
    ox = C - 0.1205; d = [box("d", (ox + 0.002, FACE - 0.0035, -0.333), (ox + 0.239, FACE - 0.0010, 0.373), G, 0.0010), box("d", (ox + 0.004, FACE - 0.0012, 0.364), (ox + 0.237, FACE + 0.006, 0.3655), G, 0), box("d", (ox + 0.004, FACE - 0.0012, -0.3255), (ox + 0.237, FACE + 0.006, -0.324), G, 0), box("d", (ox + 0.2355, FACE - 0.0012, -0.324), (ox + 0.237, FACE + 0.006, 0.364), G, 0), box("d", (ox + 0.162, FACE - 0.0042, -0.330), (ox + 0.1635, FACE - 0.0030, 0.370), G, 0.0004)]
    d += [box("latch", (ox + 0.176, FACE - 0.0062, -0.030), (ox + 0.216, FACE - 0.0034, 0.002), "plastic-charcoal-shell", 0.0014), box("latch", (ox + 0.182, FACE - 0.0066, -0.024), (ox + 0.196, FACE - 0.0060, -0.005), "backing-black", 0.0004)]
    for z in (0.27, 0.02, -0.24): d.append(drum([(0.0032, -0.016), (0.0032, 0.016)], (ox, FACE - 0.0030, z), (0, 0, 1), "steel-galvanized", 10))
    d.append(paper("list", ox + 0.045, ox + 0.195, LOW, LOW + 0.3585, FACE - 0.0006, 0.268, 0, True, 0.85)); [(o.__setitem__("role", "dynamic"), o.data.uv_layers or world_uv(o)) for o in d]; d = join("door", d); d.data.transform(Matrix.Translation((-ox, -(FACE - 0.0030), 0))); d.location = (ox, FACE - 0.0030, 0)
    bits = [drum([(0.0062, 0), (0.0055, 0.002), (0, 0.003)], (x, FACE + 0.0002, z), (0, -1, 0), "steel-galvanized", 10, "dynamic") for z in (-0.41, 0.03, 0.46) for x in (C - 0.178, C + 0.178)]; join("bits", bits)
    o = [box("o", (0.182, -0.066, -0.230), (0.286, -0.019, -0.126), "steel-galvanized", 0.004, role="dynamic"), box("f", (0.180, -0.0690, -0.232), (0.288, -0.0650, -0.124), "steel-galvanized", 0.0015, role="dynamic")]; join("outlet-box", o)
    w = [box("p", (0.216, -0.0712, z - 0.017), (0.252, -0.0686, z + 0.017), "plastic-white", 0.002, role="dynamic") for z in (-0.204, -0.152)]
    w += [box("h", (0.234 + x - 0.0012, -0.0718, z - 0.004), (0.234 + x + 0.0012, -0.0708, z + 0.006), "backing-black", 0, role="dynamic") for z in (-0.204, -0.152) for x in (-0.006, 0.006)]; join("outlet", w)
    pipe([(-0.16, -0.06, 0.49), (-0.16, -0.06, 0.62), (-0.16, -0.012, 0.74)], 0.012, "steel-galvanized").name = "feed"
