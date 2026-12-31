"""Recessed eyeball light: a white trim ring and a ball with a frosted lamp, turned a little. Ceiling at z=0; the coordinator tilts it to the slope."""
from bl.common import *
from hallkit import *



def build():
    W = "paint-trim-white"; ring = turned("ring", [(0.0960, 0.0), (0.0960, -0.0016), (0.0945, -0.0032), (0.0900, -0.0044), (0.0780, -0.0062), (0.0690, -0.0078), (0.0665, -0.0082), (0.0640, -0.0072), (0.0628, -0.0040), (0.0625, -0.0004)], W, segments=64); shut = box("shut", (-0.0626, -0.0626, -0.0007), (0.0626, 0.0626, -0.0003), "plastic-black-matte", 0)
    a = math.radians(16); aim = Vector((0, -math.sin(a), -math.cos(a))); R = 0.0600; c = Vector((0, 0, 0.0225)); prof = [(R * math.sin(t), R * math.cos(t)) for t in (math.radians(8 + 74 * i / 14) for i in range(15))]
    e = [p for p in prof if p[0] > 0.0440][::-1]; ball = turned("ball", e + [(0.0430, 0.0440), (0.0418, 0.0444), (0.0408, 0.0434), (0.0404, 0.0330)], W, segments=56); place(ball, c, aim); bm = bmesh.new(); bm.from_mesh(ball.data)      # the part above the ceiling is not needed
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, -0.0008), plane_no=(0, 0, 1), clear_outer=True); bm.to_mesh(ball.data); bm.free(); fuse("eyeball", [ring, shut, ball])
    g = lathe("bulb", [(0.0402, 0.0370), (0.0360, 0.0392), (0.0260, 0.0418), (0.0130, 0.0434), (0.0, 0.0438)], "bulb-warm", segments=40, role="light"); smooth(g, 50); place(g, c, aim)
