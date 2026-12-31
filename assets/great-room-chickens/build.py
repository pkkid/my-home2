"""A small rooster and a hen in white glaze with red combs."""
from shapes import *


def fowl(x, y, yaw, tall, cock, seed):
    #        x, z, half width, half height along the body from the tail to the head
    P = smooth_line([(.078, .098, .002, .006), (.062, .086, .008, .018), (.040, .062, .024, .026), (.008, .050, .033, .032), (-.022, .058, .029, .031), (-.038, .078, .019, .021), (-.043, .098, .0125, .0140), (-.047, .114, .0115, .0115), (-.056, .118, .0065, .0070), (-.060, .118, .001, .001)] if cock else [(.066, .080, .002, .005), (.052, .070, .010, .015), (.032, .054, .024, .023), (.004, .044, .032, .029), (-.022, .050, .027, .027), (-.035, .066, .017, .018), (-.040, .080, .0120, .0125), (-.045, .092, .0108, .0105), (-.053, .095, .006, .006), (-.057, .095, .001, .001)], 28); rings = []
    for i, (px, pz, w, h) in enumerate(P):
        a, b = Vector(P[max(i - 1, 0)][:2]), Vector(P[min(i + 1, len(P) - 1)][:2]); d = (b - a).normalized(); n = Vector((-d.y, d.x)); rings.append([(px + n.x * h * math.cos(t), w * math.sin(t), pz + n.y * h * math.cos(t)) for t in (2 * math.pi * j / 18 for j in range(18))])
    G = "ceramic-white"; o = [loft("body", rings, G, seed=seed, angle=75, hard=False)]; top = P[-8]; tx, tz = -.044 if cock else -.041, .124 if cock else .101
    o.append(extrude("comb", [(tx - .012, tz - .004), (tx + .010, tz - .010), (tx + .015, tz + .002), (tx + .008, tz + .001), (tx + .006, tz + .010), (tx, tz + .003), (tx - .004, tz + .011), (tx - .008, tz + .002)], .0050, "paint-figure-red", "y", -.0025, .0008)); o.append(rod("beak", [(-.057, 0, tz - .007), (-.064, 0, tz - .009), (-.069, 0, tz - .013)], [.0038, .0026, .0004], "paint-furniture-cream", 7)); o.append(turned("foot", [(0, 0), (.024, 0), (.025, .003), (.016, .008), (.012, .016), (.014, .026), (0, .026)], G, 20))
    o.append(rod("wattle", [(-.053, 0, tz - .012), (-.054, 0, tz - .020), (-.053, 0, tz - .025)], [.002, .0036, .001], "paint-figure-red", 6))
    if cock:
        for k, (a, l) in enumerate(((1.35, .040), (1.05, .046), (.72, .044), (.40, .036))): s = Vector((.060, 0, .080)); e = s + Vector((math.cos(a), 0, math.sin(a))) * l; o.append(rod("tail", [s, s.lerp(e, .55) + Vector((-.004, 0, .004)), e + Vector((.008, 0, -.003))], [.008, .0065, .0015], G, 8))
    for q in o: q.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Diagonal((tall, tall, tall, 1)))
    return o


def build(): fuse("fowl", fowl(-.085, .01, 8, 1.15, True, 1) + fowl(.085, -.01, 172, 1.08, False, 2))
