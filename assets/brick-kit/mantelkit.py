"""Parts for the brick-built models on the mantel: armor plates, tapered limbs, curved shields of tiles, little people, and a walking machine
with many looks. All lengths in millimeters. The front faces -Y."""
import contextlib, math, sys
import bpy
from bl.common import ROOT
from famkit import Bricks, center, Matrix, Vector

MM = 0.001


def inset(pts, d):
    """A closed outline made smaller by d on every side (counterclockwise)."""
    n = len(pts); out = []
    for i in range(n):
        p, a, b = Vector(pts[i]), Vector(pts[i - 1]), Vector(pts[(i + 1) % n]); u, v = (p - a).normalized(), (b - p).normalized(); m = Vector((-u.y - v.y, u.x + v.x)); k = max(0.4, 1 + u.dot(v)); out.append(tuple(p + m / k * d))
    return out


def ccw(pts): return pts if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) > 0 else pts[::-1]


class Kit(Bricks):
    @contextlib.contextmanager
    def at(self, x=0, y=0, z=0, rx=0, ry=0, rz=0, flip=False):
        """Moves and turns everything built inside, in degrees."""
        keep = self.M; self.M = keep @ Matrix.Translation(Vector((x, y, z)) * MM) @ Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X"); yield; self.M = keep

    @contextlib.contextmanager
    def along(self, a, b, front=(0, -1, 0)):
        """z runs from a to b, and -y looks to the front. Gives the length."""
        keep = self.M; a, b = Vector(a), Vector(b); z = (b - a).normalized(); f = Vector(front); y = -(f - z * f.dot(z)).normalized(); x = y.cross(z); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = a * MM; self.M = keep @ m; yield (b - a).length; self.M = keep

    def hull(self, rings, color, caps=True):
        """Skins closed rings of points (counterclockwise seen from the end they run to)."""
        R = [[Vector(p) * MM for p in r] for r in rings]; n = len(R[0])
        for a, b in zip(R, R[1:]):
            for i in range(n):
                j = (i + 1) % n; q = [a[i], a[j], b[j], b[i]]; q = [p for k, p in enumerate(q) if (p - q[k - 1]).length > 1e-7]
                if len(q) > 2: self.face(q, color)
        if caps: self.face(R[0][::-1], color); self.face(R[-1], color)

    def plate(self, outline, y0, y1, color, e=0.5):
        """An outline of (x, z) points seen from the front, y0 (front) to y1 (back), with eased edges in front."""
        o = ccw(outline); i = inset(o, e); r = lambda p, y: [(a, y, b) for a, b in p]; self.hull([r(o, y1)[::1], r(o, y0 + e), r(i, y0)], color)

    def slab(self, outline, z0, z1, color, e=0.5):
        """The same lying down: (x, y) points, z0 to z1."""
        o = ccw(outline); i = inset(o, e); r = lambda p, z: [(a, b, z) for a, b in p]; self.hull([r(o, z0), r(o, z1 - e), r(i, z1)], color)

    def taper(self, z0, z1, a, b, color, c=0.0, e=0.5, off=(0, 0)):
        """A block from z0 to z1 whose size (w, d) changes from a to b. c: how much of its upright corners is cut off. off: how far the top is moved."""
        e = min(e, *(v * 0.3 for v in (*a, *b))); c = min(c, *(v * 0.24 for v in (*a, *b)))
        def ring(w, d, x=0, y=0):
            w, d = w / 2, d / 2; k = min(c, w * 0.8, d * 0.8)
            q = [(-w, -d), (w, -d), (w, d), (-w, d)] if not k else [(-w + k, -d), (w - k, -d), (w, -d + k), (w, d - k), (w - k, d), (-w + k, d), (-w, d - k), (-w, -d + k)]; return [(p + x, q_ + y) for p, q_ in q]
        t = lambda r, z: [(x, y, z) for x, y in r]; self.hull([t(ring(a[0] - 2 * e, a[1] - 2 * e), z0), t(ring(*a), z0 + e), t(ring(*b, *off), z1 - e), t(ring(b[0] - 2 * e, b[1] - 2 * e, *off), z1)], color)

    def box(self, x0, x1, y0, y1, z0, z1, color, e=0.4):
        with self.at((x0 + x1) / 2, (y0 + y1) / 2, 0): self.taper(z0, z1, (x1 - x0, y1 - y0), (x1 - x0, y1 - y0), color, e=e)

    def rod(self, a, b, r, color, seg=12): self.round(Vector(a) * MM, Vector(b) * MM, r * MM, color, seg)

    def turn(self, profile, color, seg=20, part=360, start=0):
        """Turned around z: (r, z) points from the bottom up. part under 360 leaves it open."""
        full = part == 360; k = seg if full else seg + 1; c = [(math.cos(math.radians(start + part * i / seg)), math.sin(math.radians(start + part * i / seg))) for i in range(k)]
        for (r, z), (q, w) in zip(profile, profile[1:]):
            for i in range(seg):
                a, b = c[i], c[(i + 1) % k]; f = [(a[0] * r, a[1] * r, z), (b[0] * r, b[1] * r, z), (b[0] * q, b[1] * q, w), (a[0] * q, a[1] * q, w)]; f = [Vector(p) * MM for p in f]; f = [p for i_, p in enumerate(f) if (p - f[i_ - 1]).length > 1e-7]
                if len(f) > 2: self.face(f, color)

    def dome(self, r, color, h=None, seg=20, rows=5, thick=0): 
        h = h or r; up = [(r * math.cos(math.pi / 2 * k / rows), h * math.sin(math.pi / 2 * k / rows)) for k in range(rows + 1)]; self.turn(up, color, seg)
        if thick: q = [((r - thick) * math.cos(math.pi / 2 * k / rows), (h - thick) * math.sin(math.pi / 2 * k / rows)) for k in range(rows + 1)]; self.turn(q[::-1], color, seg); self.turn([(r - thick, 0), (r, 0)], color, seg)

    def knob(self, x, z, y, color, seg=8):
        """A stud that looks to the front."""
        with self.at(x, y, z, rx=90): self.stud(0, 0, 0, color, seg)

    def tiles(self, fn, nu, nv, color, gap=0.16, thick=1.0, skip=None):
        """Covers a curved surface with separate tiles. fn(u, v), both 0 to 1, gives a point; u to the right and v up, seen from outside. color: a name or a function of (u, v)."""
        us = [i / nu for i in range(nu + 1)] if isinstance(nu, int) else nu; vs = [i / nv for i in range(nv + 1)] if isinstance(nv, int) else nv
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                if skip and skip(i, j): continue
                q = [Vector(fn(u, v)) for u, v in ((us[i], vs[j]), (us[i + 1], vs[j]), (us[i + 1], vs[j + 1]), (us[i], vs[j + 1]))]; n = (q[1] - q[0]).cross(q[3] - q[0]); n = (n if n.length > 1e-6 else (q[2] - q[1]).cross(q[3] - q[2])).normalized(); m = sum(q, Vector()) / 4
                c = color if isinstance(color, str) else color((us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2); r = lambda k, d: [p + (m - p).normalized() * k + n * d for p in q]
                if c: self.hull([r(gap, -thick), r(gap, -0.35), r(gap + 0.35, 0)], c)

    # ---------------------------------------------------------------- bigger things

    def limb(self, a, b, sizes, color, c=2, front=(0, -1, 0), e=0.5):
        """A limb in pieces. sizes: (share where it ends, width, depth[, color]) one after another; each piece has the size it ends with at its end and the one before at its start."""
        with self.along(a, b, front) as L:
            t0, w0, d0 = sizes[0][:3]
            for s in sizes[1:]: self.taper(t0 * L + 0.1, s[0] * L - 0.1, (w0, d0), s[1:3], s[3] if len(s) > 3 else color, c, e); t0, w0, d0 = s[:3]

    def joint(self, p, r, w, color="dark-gray", seg=14, cap=None):
        x, y, z = p; self.rod((x - w / 2, y, z), (x + w / 2, y, z), r, color, seg)
        if cap: self.rod((x - w / 2 - 0.8, y, z), (x + w / 2 + 0.8, y, z), r * 0.6, cap, seg)

    def person(self, x, y, z, turn=0, shirt="red", legs="blue", hat=None, hair="black", sit=False, skin="skin", band=None):
        """A little toy person, 40 mm tall."""
        with self.at(x, y, z, rz=turn):
            up = 0 if not sit else -8
            for s in (-1, 1):
                if sit: self.box(s * 4 - 3.7, s * 4 + 3.7, -13, 4, 0, 6.5, legs)
                else: self.box(s * 4 - 3.7, s * 4 + 3.7, -4, 4, 0, 13, legs)
            with self.at(0, 0, up):
                if not sit: self.box(-7.8, 7.8, -4, 4, 13.1, 16, legs)
                self.taper(16, 28.6, (15.6, 8), (11, 8), shirt, e=0.4)
                for s in (-1, 1): self.rod((s * 6.6, 0, 26.5), (s * 9.6, -2.5, 19), 2.2, shirt, 8); self.rod((s * 9.6, -2.5, 19.4), (s * 10, -5, 17), 2.0, skin, 8)
                self.rod((0, 0, 28.6), (0, 0, 37.6), 5.0, skin, 14)
                for s in (-1, 1): self.rod((s * 1.7, -4.7, 34), (s * 1.7, -5.15, 34), 0.6, "black", 6)
                if hat:
                    with self.at(0, 0, 36.4): self.turn([(0, -0.6), (10, -0.6), (10.4, 0), (10, 0.7), (5.9, 0.8)], hat, 18)
                    with self.at(0, 0, 37): self.turn([(5.9, 0), (5.9, 2.4)], band or hat, 18)
                    with self.at(0, 0, 39.4): self.dome(5.9, hat, 4.4, 18, 3)
                elif hair:
                    with self.at(0, 0.5, 34.4): self.dome(6.0, hair, 7.5, 14, 4)

    def words(self, text, x, z, y, size, color):
        """Flat letters that look to the front, centered on x."""
        c = bpy.data.curves.new("t", "FONT"); c.body = text; c.size = size; c.align_x = "CENTER"; c.resolution_u = 2; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        for p in me.polygons:
            q = [Vector((me.vertices[i].co.x + x, y, me.vertices[i].co.y + z)) * MM for i in p.vertices]
            if (q[1] - q[0]).cross(q[2] - q[0]).y > 0: q = q[::-1]
            self.face(q, color)
        o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(c)

    def sign(self, x, y, z, w, h, turn=0, lines=3, name=""):
        """The little black stand with the name of a model, and gray lines for the facts below it."""
        with self.at(x, y, z, rz=turn):
            with self.at(0, 0, 0, rx=-24):
                self.box(-w / 2, w / 2, 0, 3, 0, h, "ink"); self.words(name, 0, h * 0.66, -0.12, w * 1.28 / max(6, len(name)), "white")
                for k in range(lines): self.box(-w * 0.38, w * (0.05 if k % 2 else 0.36), -0.2, 0.1, h * (0.52 - k * 0.11), h * (0.52 - k * 0.11) + 0.9, "gray", 0.05)
            self.box(-w / 2, w / 2, 0, h * 0.5, 0, 3, "ink")

    def belt(self, wheels, x0, x1, color, step=5.5, thick=3.2, rib=1.2):
        """A rubber or link track around wheels, given as (y, z, r), counterclockwise seen from +x."""
        pts = []; n = len(wheels)
        for i in range(n):                                     # outer tangents, and the arc around each wheel between them
            def tangent(a, b): d = Vector((b[0] - a[0], b[1] - a[1])); l = d.length; g = math.atan2(d.y, d.x) - math.pi / 2 + math.asin((b[2] - a[2]) / l) * -1; return g
            g0, g1 = tangent(wheels[i - 1], wheels[i]), tangent(wheels[i], wheels[(i + 1) % n]); y, z, r = wheels[i]
            while g1 < g0: g1 += 2 * math.pi
            m = max(2, int((g1 - g0) * r / 2)); pts += [(y + r * math.cos(g0 + (g1 - g0) * t / m), z + r * math.sin(g0 + (g1 - g0) * t / m)) for t in range(m + 1)]
        P = [Vector(p) for p in pts]; L = [0]
        for a, b in zip(P, P[1:] + P[:1]): L.append(L[-1] + (b - a).length)
        count = round(L[-1] / step); j = 0
        for i in range(count):
            q = (i + 0.5) / count * L[-1]
            while L[j + 1] < q: j += 1
            a, b = P[j], P[(j + 1) % len(P)]; d = (b - a).normalized(); p = a + d * (q - L[j])
            with self.at(0, p.x, p.y, rx=math.degrees(math.atan2(d.y, d.x))): self.box(x0, x1, -step / 2 - 0.1, step / 2 + 0.1, -thick, 0, color, 0.2); self.box(x0, x1, -step * 0.24, step * 0.24, -thick - rib, -thick + 0.1, color, 0.2)


def mech(k, h, body, plate, accent, joint="dark-gray", stance=26, bulk=1.0, arms=((-52, 0, 88), (52, 0, 88)), face="gold", feet=1.0, chest=None, hands=None):
    """A walking machine or armored suit, drawn 200 tall and scaled to h. arms: where the hands are, seen from the middle."""
    keep = k.M; k.M = keep @ Matrix.Scale(h / 200, 4); b = bulk
    for s in (-1, 1):
        hip, knee, ankle = (s * 13, 0, 100), (s * (stance - 5), -7, 58), (s * stance, 2, 18)
        with k.at(s * stance, 0, 0, rz=s * 12):
            k.taper(0, 9, (24 * feet, 38 * feet), (22 * feet, 34 * feet), body, 3); k.taper(9, 19, (20 * feet, 28 * feet), (15 * feet, 17 * feet), plate, 3, off=(0, 4))
            for q in (-1, 1): k.box(q * 6.5 * feet - 4.4, q * 6.5 * feet + 4.4, -24 * feet, -15 * feet, 0, 7, plate)
        k.limb(ankle, knee, [(0, 15 * b, 16 * b), (0.5, 21 * b, 22 * b), (0.8, 19 * b, 19 * b), (0.96, 12, 12, joint)], plate, 4); k.limb((ankle[0], ankle[1] - 9 * b, ankle[2] + 5), (knee[0], knee[1] - 8 * b, knee[2] - 8), [(0, 8, 5), (0.5, 10, 6), (1, 7, 5)], accent, 1)
        k.joint(knee, 7.5, 15 * b, joint, cap=accent); k.limb(knee, hip, [(0, 12, 13), (0.3, 14, 15, joint), (0.62, 21 * b, 20 * b), (0.95, 17 * b, 17 * b)], plate, 4); k.box(s * 17 - 3.5, s * 17 + 3.5, -14 * b, -9, 74, 88, accent)
        k.joint(hip, 7, 12, joint)
    k.taper(92, 108, (24, 18), (34, 22), body, 4); k.taper(88, 106, (11, 21), (17, 26), accent, 2); k.taper(108, 122, (24, 18), (30, 20), joint, 4)
    k.taper(121, 146, (36 * b, 26 * b), (54 * b, 34 * b), plate, 6); k.taper(146, 163, (54 * b, 34 * b), (44 * b, 26 * b), body, 6)
    for s in (-1, 1):
        k.plate([(s * 3, 126), (s * 14 * b, 127), (s * 24 * b, 145), (s * 18 * b, 156), (s * 3, 152)], -19.5 * b, -9 * b, plate, 1); k.box(s * 14 * b - 4, s * 14 * b + 4, -20.4 * b, -16 * b, 149, 153, accent)
        k.rod((s * 12, 13 * b, 136), (s * 12, 13 * b, 158), 5, joint, 10)
    k.rod((0, -18 * b, 141), (0, -20.6 * b, 141), 5, chest or accent, 14)
    k.taper(162, 168, (12, 12), (12, 12), joint, 2); k.taper(167, 188, (17, 18), (20, 21), body, 4); k.taper(188, 197, (20, 21), (12, 13), plate, 4); k.box(-7, 7, -11.8, -8, 170, 186, face, 0.6)
    for s in (-1, 1): k.box(s * 3.6 - 2.4, s * 3.6 + 2.4, -12.3, -11, 178.5, 180.7, "light-blue", 0.2)
    for s, hand in zip((-1, 1), arms):
        sh = (s * 34 * b, 0, 150); el = Vector(((sh[0] + hand[0]) / 2 + s * 9, (sh[1] + hand[1]) / 2 + 9, (sh[2] + hand[2]) / 2)); k.rod((sh[0] - s * 10, 0, 150), (sh[0] + s * 6, 0, 150), 7, joint, 12)
        with k.at(sh[0] + s * 5, 0, 153, ry=s * 16): k.taper(-10, 8, (21 * b, 25 * b), (22 * b, 27 * b), plate, 4); k.taper(8, 14, (20 * b, 25 * b), (13 * b, 17 * b), body, 4); k.box(-6, 6, -14.6 * b, -11 * b, -5, 1, accent)
        k.limb(sh, el, [(0, 10, 10), (0.6, 12, 12, joint), (1, 11, 11, joint)], joint, 2); k.joint(tuple(el), 6.5, 13, joint)
        k.limb(el, hand, [(0.1, 13 * b, 13 * b), (0.5, 18 * b, 18 * b), (0.86, 16 * b, 16 * b, body), (0.92, 13 * b, 13 * b, accent)], plate, 4)
        with k.along(el, hand) as L:
            k.taper(L * 0.92, L + 7, (12, 12), (13, 11), hands or body, 2)
            for q in (-1, 0, 1): k.box(q * 4.3 - 1.8, q * 4.3 + 1.8, -5, -1, L + 7, L + 13, hands or body, 0.3)
    k.M = keep


def dragon(k, body, back, belly, wing, bone, spread=95, lift=70, tail=1):
    """A dragon on two legs with its wings out. The head looks to the front and a little to the right."""
    line = [(0, 62, 26, 9), (0, 40, 38, 15), (0, 14, 52, 24), (0, -10, 66, 27), (0, -26, 86, 19), (3, -34, 104, 15), (7, -44, 116, 13)]
    for i, (a, b) in enumerate(zip(line, line[1:])):
        k.limb(a[:3], b[:3], [(0, a[3], a[3] * 1.05), (0.55, max(a[3], b[3]) + 1.5, (a[3] + b[3]) / 2 * 1.1), (1.02, b[3], b[3])], body, 3, front=(0, -0.3, 1))
        m = [(p + q) / 2 for p, q in zip(a[:3], b[:3])]; r = (a[3] + b[3]) / 2; up = Vector((0, 0.55 if i > 2 else 0.1, 1 if i <= 2 else 0.6)).normalized()
        k.limb(Vector(m) + up * r * 0.42, Vector(m) + up * (r * 0.42 + 11), [(0, 5, 11), (1, 1.6, 3)], back, 0.5, front=(0, 1, -0.3)); k.limb(Vector(a[:3]) - up * r * 0.42, Vector(b[:3]) - up * r * 0.42, [(0.08, r * 0.6, 4), (0.92, r * 0.6, 4)], belly, 0.6, front=(0, -1, -0.4))
    pts = [(0, 60, 26), (14 * tail, 78, 16), (34 * tail, 84, 9), (56 * tail, 76, 6)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])): k.limb(a, b, [(0, 9 - i * 2, 9 - i * 2), (1, 7.4 - i * 2, 7.4 - i * 2)], (body, back, body)[i], 1.5, front=(0, 0, 1))
    k.limb(pts[-1], (70 * tail, 68, 6), [(0, 4, 9), (0.4, 4, 14), (1, 1.6, 2)], wing, 0, front=(0, 0, 1))
    with k.at(8, -48, 118, rz=14, rx=12):                      # the head
        k.taper(-7, 8, (17, 20), (13, 15), body, 3); k.taper(8, 11, (12, 14), (8, 9), back, 2)
        with k.at(0, -8, 1, rx=90): k.taper(0, 24, (15, 8), (9, 5), body, 2, off=(0, 0)); k.box(-3.2, 3.2, 3, 5.2, 8, 20, back)
        with k.at(0, -5, -7, rx=72): k.taper(0, 22, (13, 4.4), (7, 3), belly, 1)
        for s in (-1, 1):
            for q in (0, 1, 2): k.limb((s * (6 - q * 0.9), -14 - q * 7, -2.6), (s * (6 - q * 0.9), -14 - q * 7, -6.4), [(0, 1.8, 1.8), (1, 0.6, 0.6)], bone, 0)
            k.limb((s * 5, 2, 8), (s * 11, 20, 17), [(0, 4.4, 4.4), (0.6, 3.4, 3.4), (1, 1, 1)], bone, 0.6); k.rod((s * 7.0, -8, 3), (s * 8.4, -8, 3), 2.0, "yellow" if bone != "yellow" else "lime", 10); k.limb((s * 7, 3, -3), (s * 14, 14, -4), [(0, 3, 7), (1, 1, 2)], back, 0.5)
    for s in (-1, 1):
        hip, knee, ankle = (s * 15, 14, 48), (s * 25, 0, 30), (s * 23, 12, 12); k.joint(hip, 8, 10, "dark-gray"); k.limb(hip, knee, [(0, 15, 19), (0.5, 15, 17), (1, 10, 11)], body, 3); k.joint(knee, 5, 9, "dark-gray"); k.limb(knee, ankle, [(0, 9, 10), (0.5, 9, 9), (1, 6, 6)], back, 2); k.box(s * 23 - 7, s * 23 + 7, 2, 16, 0, 9, body)
        for q in (-1, 0, 1): k.limb((s * 23 + q * 5, 4, 5), (s * 23 + q * 7, -12, 0.9), [(0, 4, 5), (0.7, 3.4, 3), (1, 1, 1)], bone, 0.4, front=(0, 0, 1))
        a, e, h = (s * 13, -22, 82), (s * 25, -34, 72), (s * 22, -48, 78); k.limb(a, e, [(0, 7, 7), (1, 6, 6)], body, 1); k.limb(e, h, [(0, 6, 6), (1, 5, 5)], back, 1)
        for q in (-1, 0, 1): k.limb(h, (h[0] + q * 3.4, h[1] - 7, h[2] - 4), [(0, 2, 2), (1, 0.6, 0.6)], bone, 0)
        root, wrist = Vector((s * 11, 6, 84)), Vector((s * spread * 0.45, 22, 84 + lift * 0.62)); k.limb(root, wrist, [(0, 8, 8), (0.5, 7, 7), (1, 5, 5)], back, 1); tips = [Vector((s * spread, 34, 84 + lift * 0.70)), Vector((s * spread * 0.92, 40, 84 - lift * 0.05)), Vector((s * spread * 0.62, 38, 84 - lift * 0.42)), Vector((s * 16, 26, 62))]
        for t in tips[:3]: k.limb(wrist, t, [(0, 3.6, 3.6), (0.8, 2.6, 2.6), (1, 0.8, 0.8)], back, 0.4)
        for t, u in zip(tips, tips[1:]):                       # the skins between the fingers, thin and hollowed at the outer edge
            m = (t + u) / 2 + (wrist - (t + u) / 2) * 0.24; o = [wrist, wrist + (t - wrist) * 0.94, m, wrist + (u - wrist) * 0.94] if u is not tips[3] else [wrist, wrist + (t - wrist) * 0.94, m, u, root]
            n = (o[1] - o[0]).cross(o[2] - o[0]).normalized() * 0.7; f = [p + n for p in o]; g = [p - n for p in o]; k.hull([g, f], wing)
