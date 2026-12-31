"""Bean bag in dark brown twill: eight long panels sewn to a round base, gathered at the top around a small cap, slumped under its own weight."""
import math
import numpy as np
from bl.common import *
from mathutils import Vector
import cushionkit as soft

CLOTH, PANELS, PER = "fabric-twill-brown", 8, 20


def build():
    n, rows = PANELS * PER, 52; cap = .050; su, sv = material_spec(CLOTH)["size_m"]
    outline = [(.262, .004), (.312, .024), (.352, .078), (.374, .152), (.377, .222), (.362, .292), (.328, .356), (.264, .406), (.190, .434), (.115, .440), (cap, .418)]      # the filling, slumped: from the base up to the cap
    lengths = np.concatenate([[0], np.cumsum([math.dist(p, q) for p, q in zip(outline, outline[1:])])])
    def ring(t):                                           # radius and height, t from the base (0) to the cap (1)
        d = t * lengths[-1]; k = min(len(outline) - 2, max(0, int(np.searchsorted(lengths, d)) - 1)); f = (d - lengths[k]) / (lengths[k + 1] - lengths[k]); g = lambda i: np.array(outline[min(max(i, 0), len(outline) - 1)])
        a, b, c, e = g(k - 1), g(k), g(k + 1), g(k + 2); return tuple(.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - e) * f * f + (3 * b - a - 3 * c + e) * f ** 3))
    verts, faces, uvs, seam = [], [], [], []
    for k in range(rows + 1):
        r, z = ring(k / rows)
        for i in range(n):
            a = 2 * math.pi * i / n; near = abs((i % PER) / PER * 2 - 1) if i % PER else 1; tuck = 1 - .012 * near ** 8; lump = soft.noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, k * .045 + 3)))
            h = k / rows; verts.append((r * math.cos(a) * tuck * (1 + .035 * lump), r * math.sin(a) * tuck * (1 + .035 * lump), z + (.030 * lump + .012 * math.sin(a + .6)) * h * h)); seam.append(i % PER == 0 or k in (0, rows))
    run = [0]
    for k in range(rows): a, b = ring(k / rows), ring((k + 1) / rows); run.append(run[-1] + math.dist(a, b))
    for k in range(rows):
        for i in range(n):
            j = (i + 1) % n; faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i)); p = i // PER; w = lambda q, kk: ((q - PER * (p + .5)) / PER * 2 * math.pi * max(.12, ring(kk / rows)[0]) / PANELS + p * .37, run[kk])
            uvs += [w(i, k), w(i + 1, k), w(i + 1, k + 1), w(i, k + 1)]
    for k, sign in ((0, -1), (rows, 1)):                   # the base and the cap, closed with shrinking rings
        last = [k * n + i for i in range(n)]; r0, z0 = ring(k / rows); steps = 6 if sign < 0 else 5
        for s in range(1, steps + 1):
            f = 1 - s / steps; new = [len(verts)] * n if s == steps else [len(verts) + i for i in range(n)]
            verts += [(0, 0, z0 + sign * .004)] if s == steps else [(verts[k * n + i][0] * f, verts[k * n + i][1] * f, z0 + (sign * .004 * (1 - f) if sign > 0 else -.004)) for i in range(n)]; seam += [sign > 0] * (len(verts) - len(seam))
            for i in range(n):
                j = (i + 1) % n; q = [last[i], last[j], new[j], new[i]] if sign > 0 else [last[j], last[i], new[i], new[j]]; q = list(dict.fromkeys(q)); faces.append(tuple(q)); uvs += [verts[v][:2] for v in q]
            last = new
    me = bpy.data.meshes.new("bean-bag"); me.from_pydata(verts, [], faces); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([(u / su, v / sv) for u, v in uvs]).ravel())
    o = add("bean-bag", me, CLOTH); soft.shade(o)
    co = soft.points(o); high = np.clip((co[:, 2] - .27) / .13, 0, 1); radius = np.linalg.norm(co[:, :2], axis=1); seam = np.array(seam)
    slack = np.where(seam, .10 * high, .10 + .90 * high); hold = .175 - .055 * high; hold[seam] += .02; hold[(co[:, 2] < .012)] = 1; hold[(radius < cap * 1.1) & (co[:, 2] > .3)] = .28
    soft.settle(o, 48, hold=hold, hold_strength=6, slack=slack, slack_amount=.085, pressure=.5, gravity=1.1, tension=28, bend=.16, mass=.45, quality=5, damping=1.5)
    soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o); line = np.zeros(len(co)); idx = np.arange(n * (rows + 1)) % n % PER
    line[:n * (rows + 1)] = np.select([idx == 0, (idx == 1) | (idx == PER - 1)], [1, .15], 0); co -= nr * (line * .0045)[:, None]      # the stitched seams lie a little deeper
    o.data.vertices.foreach_set("co", co.ravel()); o.data.update()
    soft.reduce(o, 7800, hide=lambda c, nn: c.z < .003 and nn.z < -.9); co = soft.points(o); lo, hi = co.min(0), co.max(0)
    o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
