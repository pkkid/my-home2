"""Bath light: a square bronze bar on a pyramid-shaped wall plate, three square cups, and three square frosted shades that flare upward. Wall at y=0, z=0 is the middle of the shades."""
from bl.common import *
from bathkit import *

from bulbs import bulb
C, G = "metal-bronze-dark", "glass-frosted-white"; Y = -0.140; STEP = 0.225
sq = lambda a, r, x=0.0, n=4: rrect(2 * a, 2 * a, r, n, x, Y)


def facet(name, w, h, rings, y0, zc):
    """Plate on the wall, built toward the room: (inset, distance from the wall)."""
    return panel(name, w, h, [(i, d, 0.0015) for i, d in rings], C, at=(0, y0, zc), corner=1, role="dynamic", angle=25)


def build():
    zb = -0.104; parts = [facet("plate", 0.220, 0.112, [(0, 0), (0, 0.0060), (0.0010, 0.0072), (0.0060, 0.0085), (0.0400, 0.0205), (0.0450, 0.0212)], 0, zb), box("bar", (-STEP - 0.018, Y - 0.0065, zb - 0.0065), (STEP + 0.018, Y + 0.0065, zb + 0.0065), C, bevel=0.0012, role="dynamic"), box("arm", (-0.0130, Y + 0.004, zb - 0.0050), (0.0130, -0.018, zb + 0.0050), C, bevel=0.0015, role="dynamic")]
    parts += [turned("nut", [(0.0062, 0), (0.0066, 0.0010), (0.0060, 0.0040), (0.0035, 0.0062), (0, 0.0066)], C, segments=16, at=(s * 0.040, -0.0205, zb), toward=(0, -1, 0)) for s in (-1, 1)]; bulbs = []
    for k in (-1, 0, 1):
        x = k * STEP; cup = [(0.0125, zb + 0.0060, 0.002), (0.0180, zb + 0.0068, 0.003), (0.0215, zb + 0.0100, 0.004), (0.0238, zb + 0.0180, 0.004), (0.0262, zb + 0.0300, 0.004), (0.0290, zb + 0.0345, 0.003), (0.0350, zb + 0.0362, 0.002), (0.0355, zb + 0.0375, 0.002), (0.0355, zb + 0.0420, 0.002), (0.0345, zb + 0.0432, 0.002), (0.0290, zb + 0.0432, 0.002), (0.0270, zb + 0.0350, 0.002)]; parts.append(stack("cup", [(sq(a, r, x), z) for a, z, r in cup], C, role="dynamic", angle=30))
        z0 = zb + 0.0425; out = [(0.0250, z0, 0.008), (0.0325, z0 + 0.0012, 0.010), (0.0365, z0 + 0.0050, 0.010), (0.0395, z0 + 0.0160, 0.009), (0.0450, z0 + 0.0520, 0.008), (0.0508, z0 + 0.0900, 0.007), (0.0565, z0 + 0.1250, 0.006), (0.0588, z0 + 0.1330, 0.006), (0.0625, z0 + 0.1370, 0.006), (0.0632, z0 + 0.1395, 0.006), (0.0632, z0 + 0.1440, 0.006), (0.0622, z0 + 0.1450, 0.006)]; ins = [(a - 0.0036, z + (0.0030 if i < 3 else 0.0006), max(r - 0.002, 0.003)) for i, (a, z, r) in enumerate(out[:9])][::-1]
        g = loft("glass", [lay(sq(a, r, x, 5), z) for a, z, r in out + [(0.0600, z0 + 0.1450, 0.005)] + ins], G, last=True, role="shell", angle=45)
        if sum((Vector((p.center.x - x, p.center.y - Y, 0))).dot(p.normal) * p.area for p in g.data.polygons if max(abs(p.center.x - x), abs(p.center.y - Y)) > 0.0630) < 0: g.data.flip_normals()
        smooth(g, 45); parts.append(turned("socket", [(0.0185, z0 + 0.0040), (0.0185, z0 + 0.0240), (0.0150, z0 + 0.0250)], "plastic-white", segments=20, at=(x, Y, 0))); bulbs.append((x, Y, z0 + 0.034))
    fuse("frame", parts, "dynamic"); g = [o for o in bpy.context.scene.objects if o.name.startswith("glass")]; fuse("shades", g, "shell"); pairs = [bulb("bulb", b, size=0.85, segments=16) for b in bulbs]; fuse("bulb", [a for a, _ in pairs], "light"); fuse("bulb-base", [b for _, b in pairs], "dynamic")
