"""What the washer and the dryer have in common: a white steel body with a slightly bowed front, a soft top, and a sloped silver console at the back."""
from bathkit import *

W, D, TOP, HIGH = 0.690, 0.780, 1.000, 1.100; E = "enamel-appliance-white"; FRONT = -0.366; BOW = 0.020; BACK = D / 2


def front(x, bow=BOW): return FRONT + bow * (abs(x) / (W / 2)) ** 2.2


def outline(i=0.0, r=0.022, bow=BOW, m=14):
    """Counterclockwise from the front left corner: bowed front, round front corners, square back."""
    w = W / 2 - i; r = max(r - i * 0.4, 0.004); f = lambda x: front(x, bow) + i; P = [(x, f(x)) for x in np.linspace(-w + r, w - r, m)]; y = f(w - r); a = [(w - r + r * math.sin(t), y + r * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 7)[1:]]
    return P + a + [(w, BACK - i), (-w, BACK - i)] + [(-x, q) for x, q in a[::-1]]


def body(seam=0.905):
    s = [(outline(0.030), 0.0), (outline(0.030), 0.030), (outline(0.004), 0.0305), (outline(0.0006), 0.033), (outline(0), 0.038), (outline(0), seam - 0.004), (outline(0.0012), seam - 0.0012), (outline(0.0035), seam), (outline(0.0012), seam + 0.0012), (outline(0), seam + 0.004), (outline(0), TOP - 0.040), (outline(0.0012), TOP - 0.030), (outline(0.0050), TOP - 0.0185), (outline(0.0115), TOP - 0.0090), (outline(0.0200), TOP - 0.0030), (outline(0.0310), TOP - 0.0004), (outline(0.0400), TOP)]
    o = stack("body", s, E, angle=40); harden(o, 40); world_uv(o); feet = [turned("foot", [(0, 0), (0.018, 0), (0.018, 0.012), (0.008, 0.014), (0.008, 0.031)], "plastic-charcoal-shell", segments=14, at=(sx * 0.29, y, 0)) for sx in (-1, 1) for y in (-0.29, 0.33)]
    for f in feet: f["role"] = "shell"
    line = []                                              # pressed line on both sides, as on the real sheet metal
    for sx in (-1, 1): P = spline([(sx * (W / 2 + 0.0002), -0.29, 0.06), (sx * (W / 2 + 0.0002), -0.30, 0.55), (sx * (W / 2 + 0.0002), -0.285, 0.80), (sx * (W / 2 + 0.0002), -0.22, 0.855), (sx * (W / 2 + 0.0002), 0.10, 0.862), (sx * (W / 2 + 0.0002), 0.37, 0.862)], 30, closed=False); line.append(rod("press", P, 0.0016, E, 6, role="shell"))
    return [o] + feet + line


A, B = Vector((0, 0.2000, TOP + 0.0090)), Vector((0, 0.326, 1.0905)); UP = (B - A).normalized(); OUT = Vector((0, UP.z, -UP.y)) * -1; OUT = OUT if OUT.z > 0 else -OUT; SLOPE = (B - A).length
SPOT = lambda x, v, n=0.0: Vector((x, 0, 0)) + A + UP * v + OUT * n


def tilt(o, x, v, n=0.0):
    """Moves something made flat (x right, y up the slope, z out) onto the console."""
    o.data.transform(Matrix(((1, 0, 0, x), (0, UP.y, OUT.y, 0), (0, UP.z, OUT.z, 0), (0, 0, 0, 1)))); o.data.transform(Matrix.Translation(A + UP * v + OUT * n)); return o


def console(knob_x, screen, marks):
    """screen: (x0, x1). marks: rows of print, (x, v, width)."""
    prof = [(0.150, TOP - 0.0012), (0.176, TOP - 0.0002), (0.190, TOP + 0.0030), (0.2000, TOP + 0.0090), (0.326, 1.0905), (0.334, 1.0955), (0.344, 1.0990), (0.355, HIGH), (0.374, 1.0985), (0.384, 1.0930), (BACK, 1.0830), (BACK, 0.990)]; mid = (0.300, 1.020); rows = []
    for x, k in ((-W / 2 + 0.004, 0.55), (-W / 2 + 0.006, 0.78), (-W / 2 + 0.012, 0.92), (-W / 2 + 0.022, 0.985), (-W / 2 + 0.038, 1), (0, 1), (W / 2 - 0.038, 1), (W / 2 - 0.022, 0.985), (W / 2 - 0.012, 0.92), (W / 2 - 0.006, 0.78), (W / 2 - 0.004, 0.55)): rows.append([(x, mid[0] + (y - mid[0]) * (k * 0.5 + 0.5), max(mid[1] + (z - mid[1]) * k, TOP - 0.012)) for y, z in prof])
    o = loft("console", rows, E, angle=50, wrap=False, first=True, last=True)
    if sum(p.normal.z * p.area for p in o.data.polygons if p.center.z > 1.03) < 0: o.data.flip_normals()
    world_uv(o); w, h = W - 0.070, SLOPE - 0.026; face = tilt(stack("face", [(rrect(w, h, 0.018, 6), -0.002), (rrect(w, h, 0.018, 6), 0.0006), (rrect(w - 0.0012, h - 0.0012, 0.0175, 6), 0.0012)], "metal-silver-satin", role="shell"), 0, SLOPE / 2 + 0.002); parts = [o, face]; world_uv(face)
    x0, x1 = screen; v = SLOPE / 2 + 0.002; scr = tilt(stack("screen", [(rrect(x1 - x0, h * 0.62, 0.005, 4), 0.0), (rrect(x1 - x0, h * 0.62, 0.005, 4), 0.0016), (rrect(x1 - x0 - 0.0012, h * 0.62 - 0.0012, 0.005, 4), 0.0020)], "screen-black-gloss", role="dynamic"), (x0 + x1) / 2, v)
    n = OUT; at = SPOT(knob_x, v, 0.0010); K = turned("knob", [(0.0330, 0.0), (0.0335, 0.0010), (0.0325, 0.0022), (0.0285, 0.0024), (0.0282, 0.0040), (0.0278, 0.0200), (0.0268, 0.0225), (0.0245, 0.0236), (0.0, 0.0240)], "metal-chrome-brushed", segments=48, at=at, toward=n)
    ink = []
    for x, q, l in marks: ink.append(tilt(box("ink", (-l / 2, -0.0011, 0.0010), (l / 2, 0.0011, 0.00145), "print-appliance-gray", bevel=0), x, v + q))
    fuse("controls", [scr, K] + ink, "dynamic"); return parts


def hole(o, points, lift=0.12):
    """Cuts an opening of this outline into the steel. points: one side of the cutter, above the surface; it goes `lift` meters down along the way of the last point's normal. Only the skin is cut, because the tub behind is a part of its own."""
    A, way = points; c = loft("cutter", [A, [tuple(np.array(p) + np.array(way) * lift) for p in A]], "rubber-black", first=True, last=True); m = o.modifiers.new("hole", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.use_hole_tolerant = True; m.object = c; m.material_mode = "TRANSFER"
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bad = {i for i, k in enumerate(me.materials) if k and k.name.startswith("rubber-black")}
    bm = bmesh.new(); bm.from_mesh(me); before = len(bm.faces); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context="FACES"); print("hole:", before, "faces, now", len(bm.faces)); bm.to_mesh(me); bm.free(); bpy.data.objects.remove(c)
    if len(me.materials) > 1: me.materials.pop(index=len(me.materials) - 1)
    harden(o, 40); world_uv(o); return o
