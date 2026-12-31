"""Wall-hung air conditioner: a softly curved white cover, a closed air flap with a dark gap, and a grille on top. No name, no lights."""
from bl.common import *
from lampkit import *

WHITE, DARK = "plastic-white", "plastic-black-matte"
L, B, T = 0.535, 0.115, 0.340                              # half length, back, top


def along(name, profile, x0, x1, mat, round_=0.0, steps=3, role="shell", angle=30):
    """Pulls a closed side view (y, z) from x0 to x1, with rounded ends."""
    c = Vector((sum(p[0] for p in profile) / len(profile), sum(p[1] for p in profile) / len(profile))); ends = [(round_ * (1 - math.sin(math.pi / 2 * i / steps)), round_ * (1 - math.cos(math.pi / 2 * i / steps))) for i in range(steps + 1)] if round_ else [(0, 0)]
    P = [Vector(p) for p in profile]; n = len(P); area = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n)); N = []
    for i in range(n): a, b = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized(); m = Vector((a.y + b.y, -a.x - b.x)).normalized() * (1 if area > 0 else -1); N.append(m)
    def ring(x, d): return [bm.verts.new((x, p.x - m.x * d, p.y - m.y * d)) for p, m in zip(P, N)]
    bm = bmesh.new(); L_ = [ring(x0 + inn, d) for d, inn in [(e[1] if False else round_ - round_ * math.sin(math.pi / 2 * i / steps), round_ - round_ * math.cos(math.pi / 2 * i / steps)) for i, e in enumerate(ends)]] if round_ else [ring(x0, 0)]
    L_ += [ring(x1 - inn, d) for d, inn in [(round_ - round_ * math.sin(math.pi / 2 * i / steps), round_ - round_ * math.cos(math.pi / 2 * i / steps)) for i in range(steps, -1, -1)]] if round_ else [ring(x1, 0)]
    for a, b in zip(L_, L_[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(L_[0][::-1]); bm.faces.new(L_[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, angle); world_uv(o); return o


def build():
    front = curve([(0.330, -0.0300), (0.3230, -0.0560), (0.3000, -0.0800), (0.2600, -0.0980), (0.2000, -0.1100), (0.1400, -0.1145), (0.1060, -0.1140)], 13)      # (z, y)
    # inner body, a little behind the cover, down to the receding underside
    body = [(B, 0.002), (B, 0.110), (-0.1060, 0.110), (-0.1060, 0.0900), (-0.1000, 0.0820), (-0.0880, 0.0780), (-0.0600, 0.0500), (-0.0300, 0.0260), (0.0200, 0.0080), (0.0700, 0.0010), (0.1000, 0.0)]
    parts = [along("body", body, -L + 0.0025, L - 0.0025, WHITE, 0.006)]
    # cover: one smooth curve from the top to the seam above the flap, wrapped around the ends
    cover = [(B, 0.1045), (B, 0.3360), (0.0600, 0.3362), (0.0500, 0.3385), (0.020, T), (-0.0120, T - 0.0005)] + [(y - 0.0005, z) for z, y in front] + [(-0.1125, 0.1045)]
    parts.append(along("cover", cover, -L, L, WHITE, 0.009, steps=4)); parts.append(along("seam", [(-0.1085, 0.1005), (-0.1085, 0.1060), (-0.0900, 0.1060), (-0.0900, 0.1005)], -L + 0.007, L - 0.007, DARK))
    parts.append(along("side-frame", [(0.112, 0.0045), (0.112, 0.1015), (-0.1125, 0.1015), (-0.1125, 0.0930), (-0.1040, 0.0790), (-0.0880, 0.0720), (-0.0560, 0.0440), (-0.0240, 0.0200), (0.0240, 0.0050)], -L + 0.0008, -L + 0.047, WHITE, 0.004)); parts.append(along("side-frame", [(0.112, 0.0045), (0.112, 0.1015), (-0.1125, 0.1015), (-0.1125, 0.0930), (-0.1040, 0.0790), (-0.0880, 0.0720), (-0.0560, 0.0440), (-0.0240, 0.0200), (0.0240, 0.0050)], L - 0.047, L - 0.0008, WHITE, 0.004))
    x = L - 0.050; parts.append(along("outlet", [(-0.1075, 0.0985), (-0.1075, 0.0800), (-0.0880, 0.0705), (-0.0560, 0.0425), (-0.0360, 0.0290), (-0.0300, 0.0400), (-0.0600, 0.0985)], -x - 0.004, x + 0.004, DARK))
    flap = [(-0.1130, 0.0965), (-0.1138, 0.0900), (-0.1120, 0.0820), (-0.1060, 0.0735), (-0.0960, 0.0655), (-0.0790, 0.0520), (-0.0760, 0.0535), (-0.0930, 0.0690), (-0.1040, 0.0800), (-0.1085, 0.0890), (-0.1090, 0.0965)]
    parts.append(along("flap", flap, -x + 0.001, x - 0.001, WHITE, 0.0012, steps=1)); parts.append(along("lip", [(-0.1128, 0.1015), (-0.1128, 0.0990), (-0.1060, 0.0988), (-0.1060, 0.1015)], -x - 0.006, x + 0.006, WHITE))
    parts.append(along("under", [(-0.0665, 0.0440), (-0.0560, 0.0330), (-0.0300, 0.0140), (0.0200, 0.0020), (0.0200, 0.0100), (-0.0280, 0.0240), (-0.0540, 0.0440)], -x - 0.006, x + 0.006, WHITE, 0.0012, steps=1))
    # intake on top, visible from the loft
    parts.append(along("intake", [(0.0640, 0.3355), (0.1020, 0.3355), (0.1020, 0.3368), (0.0640, 0.3368)], -L + 0.030, L - 0.030, DARK)); n = 44
    for i in range(n + 1): cx = -L + 0.030 + (2 * L - 0.060) * i / n; parts.append(along("rib", [(0.0630, 0.3360), (0.1030, 0.3360), (0.1030, 0.3392), (0.0630, 0.3392)], cx - 0.0016, cx + 0.0016, WHITE))
    for y in (0.0605, 0.1035): parts.append(along("rail", [(y, 0.3350), (y + 0.0035, 0.3350), (y + 0.0035, 0.3394), (y, 0.3394)], -L + 0.026, L - 0.026, WHITE))
    fuse("mini-split", parts)
