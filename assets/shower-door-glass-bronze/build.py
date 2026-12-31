"""Sliding shower door for an opening of 1.071 x 1.748: a wide bronze header, jambs, a bottom track, two framed panels of almost clear glass, a towel bar across the outer one.
The outer panel stands on the left. The inner one starts on the right and slides behind it. z=0 is the top of the curb, the room is at -y."""
from bl.common import *
from bathkit import *

M = "metal-bronze-dark"; G = "glass-shower-haze"; W, HH = 1.071, 1.748; JAMB, HEAD, SILL = 0.028, 0.064, 0.030; PW = 0.5285


def bar(profile, a, b, axis, at=(0, 0, 0)):
    """Extruded aluminum: profile (p, q) runs from a to b along x or z."""
    pts = [[(t, p, q) if axis == "x" else (p, q, t) for p, q in profile] for t in (a, b)]; o = loft("bar", pts, M, first=True, last=True, flat=True, angle=30, role="shell"); world_uv(o); return o


def panel_(name, cx, y, inner):
    """Glass in a mitred frame with a small step toward the glass."""
    z0, z1 = SILL - 0.012, HH - HEAD + 0.022; w, h = PW, z1 - z0; f = 0.030; prof = [(f, 0.003), (f, 0.0065), (f - 0.004, 0.0085), (0.0060, 0.0110), (0.0015, 0.0105), (0.0, 0.0085), (0.0, -0.0085), (0.0015, -0.0105), (0.0060, -0.0110), (f - 0.004, -0.0085), (f, -0.0065), (f, -0.003)]
    rings = [[(cx + sx * (w / 2 - i), y - o, (z0 + z1) / 2 + sz * (h / 2 - i)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, o in prof]; fr = loft("frame", rings, M, flat=True, angle=30, role="dynamic")
    if sum(p.normal.y * p.area for p in fr.data.polygons if p.center.y < y - 0.005) > 0: fr.data.flip_normals()
    harden(fr, 30); world_uv(fr); gl = box("glass", (cx - w / 2 + f - 0.004, y - 0.0025, z0 + f - 0.004), (cx + w / 2 - f + 0.004, y + 0.0025, z1 - f + 0.004), G, bevel=0, role="dynamic"); parts = [fr, gl]
    for s in (-1, 1): parts.append(turned("screw", [(0.0042, 0.0), (0.0040, 0.0012), (0.0024, 0.0022), (0, 0.0025)], "metal-nickel", segments=12, at=(cx + s * (w / 2 - f / 2), y - 0.0105 if not inner else y + 0.0105, z1 - 0.10), toward=(0, -1 if not inner else 1, 0)))
    return parts


def build():
    x = W / 2; fixed = []
    for s in (-1, 1): fixed.append(bar([(s * x, -0.034), (s * x, 0.034), (s * (x - 0.010), 0.034), (s * (x - 0.012), 0.032), (s * (x - 0.012), 0.004), (s * (x - JAMB), 0.004), (s * (x - JAMB), -0.004), (s * (x - 0.012), -0.004), (s * (x - 0.012), -0.032), (s * (x - 0.010), -0.034)][:: s], 0, HH - HEAD + 0.002, "z"))
    z = HH - HEAD; fixed.append(bar([(-0.0395, z), (-0.0395, z + 0.004), (-0.0420, z + 0.008), (-0.0425, z + 0.030), (-0.0405, z + 0.046), (-0.0350, z + 0.058), (-0.0290, HH - 0.001), (-0.0270, HH), (0.036, HH), (0.040, HH - 0.004), (0.040, z), (0.036, z), (0.036, HH - 0.012), (-0.0350, HH - 0.012), (-0.0350, z)][::-1], -x, x, "x"))
    fixed.append(bar([(-0.036, 0), (0.036, 0), (0.036, SILL), (0.0335, SILL), (0.0335, 0.008), (0.0015, 0.008), (0.0015, 0.020), (-0.0015, 0.020), (-0.0015, 0.008), (-0.0290, 0.008), (-0.0300, SILL - 0.008), (-0.0335, SILL - 0.006), (-0.036, 0.012)], -x, x, "x")); bumpers = [box("bumper", (s * (x - 0.012), y - 0.006, zz - 0.010), (s * (x - 0.0165), y + 0.006, zz + 0.010), "rubber-black", bevel=0.002) for s, y in ((-1, -0.0165), (1, 0.0165)) for zz in (0.30, 1.35)]
    fuse("frame", fixed + bumpers); cx = x - 0.013 - PW / 2; outer = panel_("outer", -cx, -0.0165, False); inner = panel_("inner", cx, 0.0165, True)
    zz, yy = 0.80, -0.0165 - 0.011; r = 0.0070; a, b = -cx - PW / 2 + 0.016, -cx + PW / 2 - 0.016; outer.append(box("rail", (a - 0.012, yy - 0.0400, zz - r), (b + 0.012, yy - 0.0300, zz + r), M, bevel=0.0018, role="dynamic"))
    for q in (a, b): outer += [box("bracket", (q - 0.0045, yy - 0.0440, zz - 0.0170), (q + 0.0045, yy + 0.0005, zz - 0.0074), "plastic-bracket-clear", bevel=0.0015, role="dynamic"), box("bracket", (q - 0.0045, yy - 0.0440, zz + 0.0074), (q + 0.0045, yy + 0.0005, zz + 0.0170), "plastic-bracket-clear", bevel=0.0015, role="dynamic"), box("bracket", (q - 0.0045, yy - 0.0290, zz - 0.0100), (q + 0.0045, yy + 0.0005, zz + 0.0100), "plastic-bracket-clear", bevel=0, role="dynamic")]
    pull = box("pull", (cx - PW / 2 + 0.008, 0.0165 - 0.0200, 0.74), (cx - PW / 2 + 0.0110, 0.0165 - 0.0100, 0.90), M, bevel=0.001, role="dynamic"); fuse("panel-left", outer, "dynamic"); pivot(fuse("panel-right", inner + [pull], "dynamic"), (cx, 0.0165, SILL))
