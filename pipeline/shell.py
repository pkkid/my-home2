"""The house as a solid with every room and opening cut out of it, from house/house.json.
Walls, floors, ceilings, stairs, and roofs all come out of the same cut, so nothing can leave a gap.
Lengths are meters, z up. Used by blockout.py; needs shapely and manifold3d."""
import math
import manifold3d as mf
import numpy as np
from shapely.ops import unary_union
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from house import H, OPENINGS, ROOMS, YARD

Z = {k: v["z"] for k, v in H["levels"].items()}
BELOW = -3.2                                  # how far the solid house runs into the ground: past the basement floor
SIDING = -0.3                                 # painted block below, siding above
kinds = {}                                    # which cutter or solid a surface came from: id -> (kind, room)
ALL, NONE = mf.OpType.Add, None


def named(solid, kind, room=""):
    s = solid.as_original(); kinds[s.original_id()] = (kind, room); return s


def prism(shape, z0, z1):
    """A plan shape (shapely polygon or list of points) pulled up from z0 to z1."""
    p = orient(Polygon(shape) if not hasattr(shape, "exterior") else shape)
    cs = mf.CrossSection([np.array(p.exterior.coords[:-1])] + [np.array(i.coords[:-1]) for i in p.interiors])
    return mf.Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))


def block(x0, x1, y0, y1, z0, z1): return mf.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def add(l): return mf.Manifold.batch_boolean(l, ALL)


class Plane:
    """A slope along y (or x), given by two points (position, height)."""
    def __init__(self, a, b, axis="y"): self.s = (b[1] - a[1]) / (b[0] - a[0]); self.z = a[1] - self.s * a[0]; self.axis = axis
    def at(self, v): return self.z + self.s * v
    def under(self, solid, lift=0.0): n = (0, self.s, -1) if self.axis == "y" else (self.s, 0, -1); k = math.hypot(self.s, 1); return solid.trim_by_plane(tuple(v / k for v in n), -(self.z + lift) / k)
    def over(self, solid, lift=0.0): n = (0, -self.s, 1) if self.axis == "y" else (-self.s, 0, 1); k = math.hypot(self.s, 1); return solid.trim_by_plane(tuple(v / k for v in n), (self.z + lift) / k)
    def slab(self, x0, x1, y0, y1): return self.under(self.over(block(x0, x1, y0, y1, -1, 12), -0.1), 0.05)


def plane_of(r): a = r["axis"]; return Plane((r["ridge"][a], r["ridge"]["z"]), (r["eave"][a], r["eave"]["z"]), a)
R = {r["id"]: r for r in H["roofs"]}
PLANES = {k: plane_of(r) for k, r in R.items()}
yz = lambda p: (p["y"], p["z"])


def bounds(points): p = Polygon(points).bounds; return p
MAIN, UPPER = Polygon(H["levels"]["main"]["outline"][0]).buffer(0), Polygon(H["levels"]["upper"]["outline"][0]).buffer(0)
mx0, my0, mx1, my1 = MAIN.bounds; ux0, uy0, ux1, uy1 = UPPER.bounds      # x0 is the garage side
RAKE, EAVE = 0.22, 0.32                       # how far the roof reaches past the wall
GABLE = {"garage": (mx0, my0, 12.0), "study": (1.85, bounds(H["rooms"]["study"]["floor"])[1] - 0.14, 12.0), "bedroom": (0, 0, 0), "dormer": (0, 0, 0)}
def x_of(room): b = bounds(ROOMS[room]["floor"]); return b[0], b[2]


def outside():
    """The closed house, seen from outside."""
    P = PLANES; under = lambda s, *names: s if not names else under(P[names[0]].under(s), *names[1:])
    study, bed, dormer = bounds(ROOMS["study"]["floor"]), bounds(ROOMS["bedroom-3"]["floor"]), bounds(H["dormer"]["plan"]); t = 0.14
    low = MAIN.difference(unary_union([Polygon(H["nook"]["plan"]), Polygon(H["dining_bay"]["plan"]), Polygon(H["chase"]["plan"])]).buffer(-0.002, join_style=2)).buffer(-0.001, join_style=2).buffer(0.001, join_style=2)
    garage = low.intersection(box(mx0 - 1, my0 - 1, x_of("dining")[0] - 0.05, bounds(ROOMS["garage"]["floor"])[3] + 0.06)); wing = low.intersection(box(ux1, my0, mx1 + 1, my1 + 1)); core = low.intersection(box(ux0 - 0.01, bounds(ROOMS["foyer"]["floor"])[1] - 0.15, ux1 + 0.01, my1 + 1))
    front_gable = lambda b, e: box(b[0] - t, b[1] - t, b[2] + t, e)
    sr = R["side-front"]; SX = sr["x"]; mx_garage = bounds(ROOMS["garage"]["floor"])[2] + 0.14; uy_side = 0.7
    walls = [prism(core, SIDING, 3), under(prism(UPPER.difference(box(-20, -20, 20, 0.0)).difference(box(-20, -20, SX, 20)).buffer(0), 2.3, 9), "main-front", "main-back"),
             under(prism(UPPER.intersection(box(-20, -20, SX + 0.01, 20)).union(box(ux0, sr["eave"]["y"], mx_garage, uy_side + 0.01)), 2.5, 9), "side-front", "main-back"), under(prism(wing, SIDING, 9), "great-front", "great-back"),
             under(prism(garage, SIDING, 9), "garage-left", "garage-right"), under(prism(front_gable(study, 2.0), SIDING, 6), "study-left", "study-right"),
             under(prism(front_gable(bed, 3.6), 2.42, 9), "bedroom-left", "bedroom-right"), under(prism(front_gable((bounds(R_outline_dormer)[0] + t, dormer[1], bounds(R_outline_dormer)[2] - t, 0), 3.0), Z["upper"] + 0.35, 9), "dormer-left", "dormer-right"),
             prism(H["chase"]["plan"], SIDING, H["chase"]["top"]), prism(H["nook"]["plan"], H["nook"]["bottom"], H["nook"]["top"])]
    stones = prism(Polygon(H["levels"]["basement"]["outline"][0]).buffer(0.03, join_style=2), BELOW, SIDING + 0.001); footing = prism(garage.buffer(-0.02), BELOW, SIDING + 0.001); under = wing.buffer(0.03, join_style=2).difference(Polygon(H["levels"]["basement"]["outline"][0]).buffer(0.02, join_style=2)).intersection(box(-20, -20, 20, -0.921)).buffer(-0.01, join_style=2).buffer(0.01, join_style=2); hearth = add([prism(g, BELOW, SIDING + 0.001) for g in getattr(under, "geoms", [under]) if g.area > 0.05 and g.geom_type == "Polygon"])      # under the front of the study, which reaches past the basement. The chimney hangs over the wall
    ridge, gr = R["main-front"]["ridge"]["y"], R["great-front"]["ridge"]["y"]; e0, e1 = R["main-front"]["eave"]["y"], R["main-back"]["eave"]["y"]; g0, g1 = R["great-front"]["eave"]["y"], R["great-back"]["eave"]["y"]
    roofs = [P["main-front"].slab(SX - RAKE, ux1 + RAKE, e0 - EAVE, ridge), P["main-back"].slab(SX - RAKE, ux1 + RAKE, ridge, e1 + EAVE), P["main-back"].slab(ux0 - RAKE, SX, sr["ridge"]["y"], e1 + EAVE), P["garage-right"].over(P["side-front"].slab(ux0 - RAKE, mx_garage + 0.03, sr["eave"]["y"] - 0.2, sr["ridge"]["y"]), -0.05), P["great-front"].slab(ux1 - 0.05, mx1_wing + RAKE, g0 - EAVE, gr), P["great-back"].slab(ux1 - 0.05, mx1_wing + RAKE, gr, g1 + EAVE)]
    foyer = bounds(ROOMS["foyer"]["floor"]); roofs.append(P["great-front"].slab(foyer[0] - 0.05, ux1 + 0.05, g0 - EAVE, foyer[1] - 0.1))      # the porch goes on with the same slope
    def gable(name, y0, back, *over):
        out = []
        for s in ("left", "right"):
            r = R[f"{name}-{s}"]; e = r["eave"]["x"] + (EAVE if s == "right" else -EAVE); q = P[f"{name}-{s}"].slab(min(r["ridge"]["x"], e), max(r["ridge"]["x"], e), y0 - RAKE, back)
            for o in over: q = P[o].over(q, -0.05)
            out.append(q)
        return out
    roofs += gable("garage", my0, bounds(ROOMS["garage"]["floor"])[3] + 0.3) + gable("study", study[1] - t, 3.2, "great-front") + gable("bedroom", bed[1] - t, 3.6, "main-front") + gable("dormer", dormer[1] - t, 3.0, "main-front")
    n = H["nook"]; pts = Polygon(n["plan"]).buffer(0.2, join_style=2); c = pts.centroid; ring = [(x, y, z) for x, y in pts.exterior.coords[:-1] for z in (n["top"], n["top"] + 0.08)]; roofs.append(mf.Manifold.hull_points(np.array(ring + [(c.x - 0.6, my1 - 0.02, n["peak"]), (c.x + 0.6, my1 - 0.02, n["peak"])])))
    ch = Polygon(H["chase"]["plan"]).bounds; roofs.append(mf.Manifold.hull_points(np.array([(x, y, z) for x in (ch[0], ch[2] + 0.1) for y in (ch[1] - 0.1, ch[3] + 0.1) for z in ((H["chase"]["top"], H["chase"]["top"] + 0.05) if x > ch[0] else (H["chase"]["top"], H["chase"]["top"] + 0.4))])))
    slab, step = H["porch"]["slab"], H["porch"]["step"]; extra = [named(add([stones, footing, hearth]), "block"), named(add([prism(slab["outline"], BELOW, slab["top_z"]), prism(step["outline"], BELOW, step["top_z"])]), "stone")]
    trim = [block(q["xy"][0] - q["size"] / 2, q["xy"][0] + q["size"] / 2, q["xy"][1] - q["size"] / 2, q["xy"][1] + q["size"] / 2, *q["z"]) for q in H["porch"]["columns"]]; cy = H["porch"]["columns"][0]["xy"][1]; trim.append(block(foyer[0] + 0.05, ux1 - 0.05, cy - 0.12, cy + 0.12, 2.36, 2.58)); trim.append(prism(H["dining_bay"]["plan"], H["dining_bay"]["bottom"], H["dining_bay"]["top"]))
    return add([named(add(walls), "outside"), named(add(roofs), "roof"), named(add(trim), "trim"), *extra])


R_outline_dormer = [p for p in H["levels"]["upper"]["outline"][0] if -1.0 <= p[0] <= 1.0]; R_outline_dormer = [(min(p[0] for p in R_outline_dormer), 0), (max(p[0] for p in R_outline_dormer), 0), (0, 1)] if len(R_outline_dormer) > 1 else [(-0.83, 0), (0.83, 0), (0, 1)]
mx1_wing = max(x for x, y in H["levels"]["main"]["outline"][0] if y < 3)      # the side wall without the fireplace chase


def ceiling(r, solid):
    """Cuts a room volume to the shape of its ceiling."""
    s = ROOMS[r]
    if "under" in s: solid = Plane(s["under"]["a"], s["under"]["b"]).under(solid)
    if s["ceiling"] == "vault":
        v = s["vault"]
        for e in v["eaves"]: solid = Plane(yz(v["ridge"]), yz(e)).under(solid)
    return solid


def hole(o, reach=0.05, grow=0.0):
    """The space an opening takes, a little deeper than its wall."""
    w, h = o["width"], o["top"] - o["bottom"]; z = Z[o["level"]] + o["bottom"]; a, b = [t - o["bottom"] for t in o.get("tops", [o["top"]] * 2)]; pts = [(-w / 2, 0), (w / 2, 0), (w / 2, b), (-w / 2, a)]      # tops: at the low and at the high end
    d = o["depth"] / 2 + reach; s = mf.Manifold.extrude(mf.CrossSection([np.array(pts)]), 2 * d).translate((0, 0, -d)).rotate((90, 0, 0))
    turn = o.get("angle", 90 if o["wall"] in ("left", "right") else 0)
    return s.rotate((0, 0, turn)).translate((*o["center"], z))


def flight(treads, tops, axis, wide, under, floor=None):
    """Steps in one direction as a solid: a sloped board under them, or closed down to a floor. axis: 0 along x, 1 along y. wide: from and to across. under: how thick."""
    along = [sorted({round(p[axis], 4) for p in t}) for t in treads]; up = along[-1][0] > along[0][0]; pts = []
    for (a, b), z in zip(along, tops): a, b = (a, b) if up else (b, a); pts += [(a, z), (b, z)]
    first, last = pts[0], pts[-1]; rise = tops[1] - tops[0]
    if floor is not None: pts = [(first[0], floor), *pts, (last[0], floor)]
    else: pts = [(first[0], first[1] - rise), *pts, (last[0], last[1] - under), (first[0] + (0.12 if up else -0.12), first[1] - rise)]
    q = [(a, z) for a, z in pts]; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])); q = q if area > 0 else q[::-1]
    s = mf.Manifold.extrude(mf.CrossSection([np.array(q)]), wide[1] - wide[0])
    if axis == 0: return s.rotate((90, 0, 0)).translate((0, wide[1], 0))
    return s.rotate((90, 0, 90)).translate((wide[0], 0, 0))


S = Polygon(ROOMS["stairs"]["floor"]).buffer(0); sx0, sy0, sx1, sy1 = S.bounds
STAIR = {s["id"]: s for s in H["stairs"]}


def stairs():
    """Both stairs with their landings, and the walls that close the sides of the first flight."""
    up, dn = STAIR["stairs-up"], STAIR["stairs-down"]; k = up["landing"]; r, q, zb = up["rise"], dn["rise"], Z["basement"]; T, D = up["treads"], dn["treads"]; land = Polygon(T[k - 1]).bounds; low = Polygon(D[k - 1]).bounds; top = r * k
    out = [flight(T[:k - 1], [r * (i + 1) for i in range(k - 1)], 1, (land[0], land[2]), 0.28), block(land[0], land[2], land[1] - 0.002, land[3], top - 0.24, top),
           flight(T[k:], [r * (i + 1) for i in range(k, len(T))], 0, (Polygon(T[k]).bounds[1], Polygon(T[k]).bounds[3]), 0.28)]
    last = Polygon(T[-1]).bounds; out.append(block(last[0] - 0.012, last[0] + 0.01, last[1], last[3], Z["upper"] - 0.26, Z["upper"] - r + 0.001))
    down = [flight(D[:k - 1], [zb + q * (i + 1) for i in range(k - 1)], 1, (low[0], low[2]), 0, zb - 0.05), block(low[0], low[2], low[1] - 0.002, low[3], zb - 0.05, zb + q * k), flight(D[k:], [zb + q * (i + 1) for i in range(k, len(D))], 0, (Polygon(D[k]).bounds[1], Polygon(D[k]).bounds[3]), 0, zb - 0.05)]
    first = [Polygon(t).bounds for t in T[:k - 1]]; y0, y1 = first[0][1], first[-1][3]; skirt = 0.05
    side = [(y0, -0.05), (y0, r + 0.03), (y1, top + 0.03), (y1, -0.05)]; tri = mf.Manifold.extrude(mf.CrossSection([np.array(side[::-1])]), skirt).rotate((90, 0, 90))
    walls = [tri.translate((sx1 - skirt, 0, 0)), tri.translate((land[0] - 0.012, 0, 0)), block(sx1 - skirt, sx1, y1 - 0.01, sy1, -0.05, top + 0.03)]
    # The basement stairs are a little wider than the flight above them. This closes the slot beside that flight in the main floor, no lower than the ceiling, or a loose piece of wall stands on the steps
    inner = [block(low[0] - 0.01, land[0] + skirt - 0.012, y0, y1 + 0.01, zb + ROOMS["basement-hall"]["ceiling"], 0.0)]
    return [named(add(out), "stairs", "stairs"), named(add(down), "stairs", "basement-stairs"), named(add(walls), "wall", "stairs"), named(add(inner), "wall", "stairs")]


def build():
    """Returns {(kind, room): triangles as an n x 3 x 3 array}."""
    cut = []; upper = Z["upper"]; top = upper + ROOMS["hall"]["ceiling"]
    for r, s in ROOMS.items():
        if r == "stairs": continue
        z = Z[s["level"]]; h = s["ceiling"] if isinstance(s["ceiling"], (int, float)) else 7; p = Polygon(s["floor"]).buffer(0)
        if "bay" in s: b = Polygon(s["bay"]["plan"]).buffer(0); cut.append(named(prism(b, z, z + s["bay"]["ceiling"]), "room", r)); p = p.difference(b.buffer(0.001)).buffer(0.002, join_style=2).intersection(p)
        v = [ceiling(r, prism(p, z, z + h))]
        if "shelf" in s: v.append(ceiling(r, prism(s["shelf"]["plan"], s["shelf"]["z"], 7)))
        cut.append(named(add(v), "room", r))
    void = Polygon(H["voids"][0]["floor"]).buffer(0); d = H["dormer"]; foyer = Polygon(ROOMS["foyer"]["floor"])
    cut.append(named(add([prism(void.difference(S).buffer(0.002, join_style=2).intersection(void), 2.0, top), prism(d["plan"], *d["z"])]), "room", "foyer"))
    up, dn = STAIR["stairs-up"], STAIR["stairs-down"]; well = unary_union([Polygon(t) for t in dn["treads"]]).buffer(0.002, join_style=2).buffer(-0.002, join_style=2); high = S.intersection(void)
    hall = Polygon(ROOMS["basement-hall"]["floor"]); low_end = Polygon(dn["treads"][0]).bounds
    cut += [named(add([prism(high.buffer(0.003, join_style=2).intersection(unary_union([void, S, foyer])), 0, top), prism(S, -0.001, 2.0), prism(well, Z["basement"], 0.01), block(low_end[0], low_end[2], low_end[1] - 0.012, low_end[1] + 0.01, Z["basement"], Z["basement"] + ROOMS["basement-hall"]["ceiling"])]), "room", "stairs")]
    cut += [named(hole(o), "opening", o["id"]) for o in OPENINGS]
    g = H["garage_step"]; step = named(prism(g["plan"], g["z"][0] - 0.02, g["z"][1]), "stairs", "garage")
    house = add([outside() - add(cut), *stairs(), step]); assert house.status() == mf.Error.NoError, house.status()
    m = house.to_mesh(); v = np.asarray(m.vert_properties)[:, :3]; t = np.asarray(m.tri_verts); runs = list(m.run_index); out = {}
    for k, i in enumerate(m.run_original_id):
        a = v[t[runs[k] // 3:runs[k + 1] // 3]]
        if not len(a): continue
        kind, room = kinds[i]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); length = np.linalg.norm(n, axis=1); a, n = a[length > 1e-9], (n / np.maximum(length, 1e-12)[:, None])[length > 1e-9]
        if kind == "block" : a = a[a[:, :, 2].max(1) > BELOW + 0.01]; n = None
        if not len(a): continue
        if kind in ("room", "opening", "stairs"):
            up_ = n[:, 2] > 0.6; down = n[:, 2] < -0.3
            for name, pick in (("floor", up_), ("ceiling", down), ("wall", ~up_ & ~down)):
                if pick.any(): out.setdefault((name, room), []).append(a[pick])
        else: out.setdefault((kind, room), []).append(a)
    return {k: np.concatenate(p) for k, p in out.items()}, house


if __name__ == "__main__":
    faces, house = build(); print(f"{house.num_tri()} triangles, {len(house.decompose())} pieces, {house.volume():.1f} cubic meters")
    for (kind, room), a in sorted(faces.items()):
        if kind == "floor": print(room, "floor", sorted({round(float(z), 3) for z in a[:, :, 2].ravel()}))
