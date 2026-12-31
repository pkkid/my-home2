"""Puts the parts of the house together: one Blender scene, and one config for baking and for the browser.

    pipeline/run.sh whole            writes build/house/scene.json from every build/house/<chunk>/room.json
"""
import json, math, pathlib, random, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import ROOT, material, reset
from bl.covers import shut

OUT = ROOT / "build/house"


def rooms(): return [c for c in json.loads((ROOT / "rooms/house/scene.json").read_text())["chunks"] if (OUT / c / "room.json").exists()]


def gather(which=None):
    """Loads the rooms into the open scene. Materials are shared again, so that a floor is in memory once."""
    for c in which or [c for c in rooms() if c != "hands"]:      # the visitor's hands are in no room and get no baked light
        with bpy.data.libraries.load(str(OUT / c / "room.blend"), link=False) as (src, dst): dst.objects = list(src.objects)
        old = set()
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o); o["chunk"] = c
            for s in o.material_slots if o.type == "MESH" else ():
                if s.material and s.material.name.split(".")[0] != s.material.name: old.add(s.material); s.material = bpy.data.materials.get(s.material.name.rsplit(".", 1)[0]) or s.material
        for m in old:
            if m.users == 0: bpy.data.materials.remove(m)
    for i in list(bpy.data.images):
        if i.users == 0: bpy.data.images.remove(i)
    lid(); bpy.context.view_layer.update()


def lid():
    """The solid house is hollow, has no bottom, and its foundation ends at the lawn. Without this black tray around the basement, light from under the lawn comes up inside the walls and glows along
    the edges of the rooms. It stands 2 cm inside the foundation, and 8 cm under the study, whose wall is drawn farther in."""
    from bl.house import HOUSE, faces
    P = [p for v in HOUSE["levels"].values() for ring in v["outline"] for p in ring]; (x0, y0), (x1, y1) = [[f(p[i] for p in P) + d for i in (0, 1)] for f, d in ((min, -0.15), (max, 0.15))]
    t = faces("block", "").astype(float); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); side = np.abs(n[:, 2]) < 0.3; t = t[side] - n[side][:, None] * np.where((t[side][:, :, 1].mean(1) < -1) & (t[side][:, :, 0].min(1) > 2), 0.08, 0.02)[:, None, None]; t[..., 0] = np.clip(t[..., 0], -12.05, 6.57)
    v = [(x0, y0, -3.19), (x1, y0, -3.19), (x1, y1, -3.19), (x0, y1, -3.19), *map(tuple, t.reshape(-1, 3))]; f = [(0, 1, 2, 3), *[(k, k + 1, k + 2) for k in range(4, len(v), 3)]]
    me = bpy.data.meshes.new("lid"); me.from_pydata(v, [], f); m = bpy.data.materials.new("lid"); b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Specular IOR Level"].default_value = 0; me.materials.append(m); bpy.context.scene.collection.objects.link(bpy.data.objects.new("lid", me))


def follow(frames, k):
    """Where a part on a track is after a share k of its way, see bl/sectional.py. The browser does the same in openings.ts."""
    f = k * (len(frames) - 1); i = min(len(frames) - 2, int(f)); v = [a + (b - a) * (f - i) for a, b in zip(frames[i], frames[i + 1])]
    return Matrix.Translation((0, v[0], v[1])) @ Matrix.Rotation(math.radians(v[2]), 4, "X") @ Matrix.Diagonal((1, 1, v[3] if len(v) > 3 else 1, 1))


REST, CLOTH = {}, {}
def pose(cfg, amount):
    """Opens and closes things. amount(entry) says how far, from 0 to 1. None takes them away."""
    for e in cfg.get("opens", []):
        k = amount(e)
        for n in e.get("cover", {}).get("parts", ()):
            if n in bpy.data.objects: shut(bpy.data.objects[n], (k or 0) > 0.5, CLOTH)
        for p in e["parts"]:
            o = bpy.data.objects.get(p["object"])
            if o is None: continue
            rest = REST.setdefault(o.name, o.matrix_basis.copy()); a = Vector(p["axis"])
            if k is None: o.matrix_basis = Matrix.Translation((0, 0, -60)) @ rest; continue
            if "frames" in p: o.matrix_basis = rest @ follow(p["frames"], k); continue
            o.matrix_basis = rest @ (Matrix.Rotation(math.radians(p["travel"]) * k, 4, a) if p["type"] == "hinge" else Matrix.Translation(a * p["travel"] * k))
    bpy.context.view_layer.update()


def spills(cfg):
    """Lamps that shine out through an overhead door once it is up, as names of light layers. Other doors are too small to matter. The light on a motor counts for its own door only."""
    doors = {e["door"]: e["room"] for e in cfg["opens"] if e.get("outdoors") and "frames" in e["parts"][0]}
    return [f"lamp-{n}+{d}" for d, room in doors.items() for n, l in cfg["lamps"].items() if l["room"] == room and not l.get("inside") and not l.get("tv") and l.get("with", {}).get("door", d) == d]


def sight(zone_of, zones):
    """Which parts of the house can be seen from which, with every door open. Rays against the bare walls, so furniture never hides anything."""
    plain = json.loads((ROOT / "build/blockout/blockout.json").read_text()); pts = np.fromfile(ROOT / "build/blockout/shell.bin", "<f4").reshape(-1, 3); tri, own = [], []
    for m in plain["meshes"]:
        if m["kind"] in ("glass", "iron", "none"): continue
        n = m["count"] // 3; tri += [[m["first"] + 3 * i + k for k in range(3)] for i in range(n)]; own += [zone_of.get(m["room"], "outside" if m["room"] in ("outside", "") else "")] * n      # "" is the inside of a doorway
    used = sorted({i for t in tri for i in t}); at = {i: k for k, i in enumerate(used)}; tree = BVHTree.FromPolygons([pts[i].tolist() for i in used], [[at[i] for i in t] for t in tri]); rnd = random.Random(3)
    ways = []
    for k in range(2600):
        z = 1 - 2 * (k + 0.5) / 2600; r = math.sqrt(1 - z * z); a = k * 2.399963; ways.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    def look(p, seen, tally):
        for d in ways:
            q = tree.ray_cast(p, d)
            if q[0] is None: tally["outside"] = tally.get("outside", 0) + 1
            elif own[q[2]]: tally[own[q[2]]] = tally.get(own[q[2]], 0) + 1
    see = {}
    from bl.house import HOUSE, OPENINGS, ROOMS, Z, inside
    for z in zones:
        rs = [r for r in zone_of if zone_of[r] == z and r in ROOMS]; tally = {}; spots = []
        for r in rs:
            plan = ROOMS[r]["floor"]; xs, ys = zip(*plan); base = Z[ROOMS[r]["level"]]; step = 0.55
            for i in range(int((max(xs) - min(xs)) / step) + 1):
                for j in range(int((max(ys) - min(ys)) / step) + 1):
                    p = (min(xs) + 0.08 + step * i, min(ys) + 0.08 + step * j)
                    if inside(plan, p): spots.append((*p, base + (1.65 if (i + j) % 3 else 1.05 if (i + j) % 2 else 2.0)))
        for o in OPENINGS.values():                            # standing in the doorway shows the most
            if any(zone_of.get(r) == z for r in o["rooms"]) and o["bottom"] < 0.3: spots += [(*o["center"], Z[o["level"]] + 1.65), (*o["center"], Z[o["level"]] + 0.8)]
        if z == "outside": spots = [(x, y, h) for x in np.arange(-15, 13, 2.5) for y in np.arange(-14, 32, 2.5) for h in ((1.2, 1.7) if y < 8 else (-1.4, 0.6)) if not (-12.2 < x < 6.7 and -3.2 < y < 8.6)]      # the back yard lies one floor lower
        for p in spots: look(Vector(p), see, tally)
        see[z] = {k: round(v / max(len(spots), 1) / len(ways), 6) for k, v in sorted(tally.items(), key=lambda q: -q[1]) if v > 2}; see[z].setdefault(z, 1)
    for a in zones:                                            # if one can see the other, light goes both ways
        for b in zones:
            if a in see[b] and b not in see[a]: see[a][b] = see[b][a] * 0.1
    return see


def near(item, x, y, z, room=0.3):
    """Whether a spot is inside a piece of furniture or right in front of it."""
    (px, py, pz), (w, d, h), t = item["position"], item["size"], math.radians(item.get("rotation", 0)); dx, dy = x - px, y - py
    u, v = dx * math.cos(t) + dy * math.sin(t), dy * math.cos(t) - dx * math.sin(t); return abs(u) < w / 2 + room and abs(v) < d / 2 + room and pz - 0.15 < z < pz + h + 0.15


def gaps(zone_of):
    """Every hole in a wall or roof through which one zone can be seen from another: its corners, the way from the first zone to the second, and the doorway whose doors close it."""
    from bl.house import HOUSE, OPENINGS, ROOMS, Z
    out = []
    for o in OPENINGS.values():
        rs = o["rooms"]; a, b = zone_of.get(rs[0]), zone_of.get(rs[1])
        if not a or not b or a == b: continue
        (cx, cy), w, z = o["center"], o["width"] / 2, Z[o["level"]]
        if o["wall"] == "angled": t = math.radians(o["swing"][0]["from"]); along = (math.cos(t), math.sin(t)); plan = ROOMS[rs[0]]["floor"]; mid = [sum(q[i] for q in plan) / len(plan) for i in (0, 1)]; way = (-along[1], along[0]); way = way if way[0] * (cx - mid[0]) + way[1] * (cy - mid[1]) > 0 else (along[1], -along[0])
        else: way = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}[o["wall"]]; along = (abs(way[1]), abs(way[0]))
        lifts = o["kind"] == "overhead-door"; solid = lifts or o["kind"] in ("door", "double-door", "sliding-doors") and b != "outside"      # other outside doors have glass in them
        for name, low, door in ((o["id"], o["bottom"], solid), *([(f"{o['id']}-panes", 1.2, False)] if lifts else [])):      # of a closed garage door, only the top row has windows
            c = [[round(cx + along[0] * s * w, 3), round(cy + along[1] * s * w, 3), round(z + h, 3)] for s, h in ((-1, low), (1, low), (1, o["top"]), (-1, o["top"]))]
            out.append(dict(id=name, a=a, b=b, corners=c, way=[*way, 0], deep=o["depth"], **(dict(door=o["id"]) if door else {})))
    low = [[q[i] for q in HOUSE["stairs"][1]["treads"][0]] for i in (0, 1)]; (x0, x1), y0 = (min(low[0]), max(low[0])), min(low[1])      # the foot of the basement stairs is open to the basement hall, without a doorway
    for r in ("stairs", "basement-hall"):
        if r not in zone_of: break
    else:
        z = Z["basement"]; h = z + ROOMS["basement-hall"]["ceiling"]
        out.append(dict(id="basement-stairs", a=zone_of["stairs"], b=zone_of["basement-hall"], corners=[[x0, y0, z], [x1, y0, z], [x1, y0, round(h, 3)], [x0, y0, round(h, 3)]], way=[0, -1, 0], deep=0.012))
    for s in HOUSE["skylights"]:
        r = next(r for r in HOUSE["roofs"] if r["id"] == s["roof"]); (x0, x1), (y0, y1) = s["x"], s["y"]; on = lambda y: r["ridge"]["z"] + (r["eave"]["z"] - r["ridge"]["z"]) * (y - r["ridge"]["y"]) / (r["eave"]["y"] - r["ridge"]["y"]) + 0.06      # up in the roof, not at the ceiling, because visitors can walk around it
        zs = (max(r["skylight"]["z"]), min(r["skylight"]["z"])) if r.get("skylight") else (on(y0), on(y1)); far = math.hypot(y1 - y0, zs[1] - zs[0]); out.append(dict(id=s["id"], a=zone_of[s["room"]], b="outside", corners=[[x0, y0, round(zs[0], 3)], [x1, y0, round(zs[0], 3)], [x1, y1, round(zs[1], 3)], [x0, y1, round(zs[1], 3)]], way=[0, round((zs[0] - zs[1]) / far, 4), round((y1 - y0) / far, 4)], deep=0.3))
    return out


def corners():
    """A camera in every corner of every room, for reviews: <room>-1 to -4, from the front left corner counterclockwise as seen from above."""
    from bl.house import ROOMS, Z
    out = {}
    for r, v in ROOMS.items():
        xs, ys = [p[0] for p in v["floor"]], [p[1] for p in v["floor"]]; lo, hi = (min(xs), min(ys)), (max(xs), max(ys)); z = Z[v["level"]]; gap = min(0.4, (hi[0] - lo[0]) / 4, (hi[1] - lo[1]) / 4)
        if "closet" in r or r == "pantry": continue
        f = ROOT / f"house/layout/{r}.json"; blocks = [i for i in json.loads(f.read_text())["items"] if i.get("size") and max(i["size"]) > 0.25] if f.exists() else []
        for k, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            x, y = (hi[0] - gap if a else lo[0] + gap), (hi[1] - gap if b else lo[1] + gap); tx, ty = (lo[0] + gap if a else hi[0] - gap), (lo[1] + gap if b else hi[1] - gap)
            for _ in range(12):                                # walk toward the middle until nothing is in the face
                if not any(near(b, x, y, z + 1.6) for b in blocks): break
                x += (tx - x) * 0.1; y += (ty - y) * 0.1
            out[f"{r}-{k + 1}"] = dict(eye=[round(x, 3), round(y, 3), round(z + 1.6, 3)], target=[round(tx, 3), round(ty, 3), round(z + 0.85, 3)], fov=65)
    return out


def main():
    top = json.loads((ROOT / "rooms/house/scene.json").read_text()); parts = {c: json.loads((OUT / c / "room.json").read_text()) for c in rooms()}
    cfg = {k: v for k, v in top.items() if k not in ("chunks", "openings", "note")}; cfg.update(chunks={}, atlases={}, stamps={}, texels={}, zones={}, probes={}, lamps={}, placed={}, pictures={})
    lists = ("switches", "seats", "opens", "water", "carry", "small", "beds", "darts", "does", "tools", "tend", "soaps", "baths", "tvs", "contacts", "movers"); cfg.update({k: [] for k in lists}); zone_of = {}
    for c, p in parts.items():
        cfg["chunks"][c] = dict(rooms=p["rooms"], closets=p["closets"], zones=list(p["zones"]), atlases=list(p["atlases"]), materials=p["materials"], missing=p["missing"])
        for k in ("atlases", "stamps", "texels", "lamps"): cfg[k].update(p[k])
        cfg["placed"].update(p.get("placed", {})); cfg["pictures"].update(p.get("pictures", {}))
        for z, v in p["zones"].items(): cfg["probes"][z] = v["probes"]; cfg["zones"][z] = {k: q for k, q in v.items() if k != "probes"}
        for k in lists: cfg[k] += [{**q, "chunk": c} for q in p.get(k, [])]
        for k in ("plants", "woods", "lawn", "stops", "mower", "ladder", "corn"):
            if k in p: cfg[k] = p[k]
        spread = top["chunks"][c].get("zones") or {r: [r] for r in p["rooms"]}
        for z, rs in spread.items(): zone_of.update({r: z for r in rs})
        zone_of.update({r: r for r in p["closets"]})
    from bl.room import LAYER, LIGHTS                              # which lights are on at first can change without building the rooms again
    for l in reversed(LIGHTS["lights"]):                             # of lights that switch together, the first one says when
        if LAYER[l["id"]] in cfg["lamps"]: cfg["lamps"][LAYER[l["id"]]]["on_at"] = l["on_at"]
    from bl.house import OPENINGS
    ways = {}                                                  # the doorways between two rooms. A door in one of them holds light back once it closes
    for o in OPENINGS.values():
        a, b = [*(zone_of.get(r) for r in o["rooms"]), "outside"][:2]; doors = [e["id"] for e in cfg["opens"] if e.get("door", e["id"]) == o["id"]]
        if not a or not b or a == b or o["kind"] == "window" or b == "outside": continue
        ways.setdefault(a, {}).setdefault(b, []).append(doors); ways.setdefault(b, {}).setdefault(a, []).append(doors)
        for e in cfg["opens"]:                                 # the closet behind a door, whichever side of the doorway it is on
            for r in (a, b):
                if e["id"] in doors and cfg["zones"].get(r, {}).get("closet"): e["into"] = r
    cfg["via"] = {}
    for a in ways:                                             # the shortest way from every room to every other, and the doors on it
        far, todo = {a: []}, [a]
        while todo:
            q = todo.pop(0)
            for b, doors in ways[q].items():
                if b not in far: far[b] = far[q] + ([] if any(not d for d in doors) else doors[0]); todo.append(b)
        cfg["via"][a] = {b: d for b, d in far.items() if d}
    cfg["cameras"] = {**corners(), **top["cameras"]}
    zone_of["outside"] = "outside"; cfg["zone_of"] = zone_of; cfg["see"] = sight(zone_of, list(cfg["zones"])); cfg["gaps"] = gaps(zone_of); cfg["spills"] = spills(cfg)
    (OUT / "scene.json").write_text(json.dumps(cfg, indent=1)); print("house:", len(parts), "chunks,", len(cfg["zones"]), "zones,", len(cfg["lamps"]), "lamps")
    for z, v in cfg["see"].items(): print(f"  {z:22} sees", ", ".join(k for k in v if k != z))


if __name__ == "__main__": main()
