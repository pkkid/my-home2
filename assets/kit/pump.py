"""Bottles of liquid hand soap with a pump."""
from bathkit import *


def pump(z, mat, x=0.0, y=0.0, turn=0.0, reach=0.034, size=1.0, collar=None):
    """z: top of the bottle's neck. The spout points to -y, then it is turned. Its head, the part "pump", goes down."""
    s = size; T = lambda n, p, m=mat, seg=28: turned(n, [(r * s, z + h * s) for r, h in p], m, segments=seg); parts = [T("collar", [(0.0140, -0.012), (0.0146, -0.0110), (0.0146, 0.0015), (0.0138, 0.0030), (0.0095, 0.0040), (0.0088, 0.0060), (0.0085, 0.0100), (0.0050, 0.0108), (0.0042, 0.0110), (0.0042, 0.0225)], collar or mat)]
    fuse("collar", parts, "dynamic"); parts = []
    parts.append(T("head", [(0.0045, 0.0215), (0.0092, 0.0218), (0.0100, 0.0232), (0.0102, 0.0310), (0.0094, 0.0332), (0.0070, 0.0342), (0, 0.0346)])); line = spline([(0, -0.004 * s, z + 0.0280 * s), (0, -reach * 0.55, z + 0.0288 * s), (0, -reach * 0.88, z + 0.0270 * s), (0, -reach, z + 0.0215 * s), (0, -reach - 0.0005, z + 0.0190 * s)], 10, closed=False)
    parts.append(sweep("nozzle", line, [oval(a * s, b * s, 14, p=2.5) for a, b in zip(np.linspace(0.0068, 0.0042, 10), np.linspace(0.0048, 0.0036, 10))], mat, caps=(True, True), angle=60)); o = fuse("pump", parts, "dynamic")
    for o in (o, bpy.data.objects["collar"]): o.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))


def tag(name, y, z0, z1, half, curve_r, mat, off=0.0003):
    """Label on the front: flat, or bent around a round bottle of radius curve_r."""
    n = 10 if curve_r else 1; me = bpy.data.meshes.new(name); v, t = [], []
    for k in range(n + 1):
        u = -1 + 2 * k / n; a = u * half / curve_r if curve_r else 0
        for z, w in ((z0, 0), (z1, 1)): v.append((math.sin(a) * (curve_r + off), -math.cos(a) * (curve_r + off) + y, z) if curve_r else (u * half, y - off, z)); t.append((k / n, w))
    f = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1) for k in range(n)]; me.from_pydata(v, [], f); lay_ = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li in p.loop_indices: lay_.data[li].uv = t[me.loops[li].vertex_index]
    o = add(name, me, mat, role="dynamic"); smooth(o, 60); return o
