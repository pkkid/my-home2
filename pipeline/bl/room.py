"""Builds one part of the house (a "chunk": a room, or a few that belong together) and everything in it.

    pipeline/run.sh room <chunk>        writes build/house/<chunk>/: room.blend, room.glb, room.json

Everything comes from the measured house: house/house.json, lights.json, layout/. What a room has beyond that goes into rooms/<chunk>/room.py:
  shell(C)       builds walls, floors, and trim by itself. Return the ids of the rooms that are done
  extras(C)      adds things, such as a chair rail or a tiled wall
  SKIP           ids of openings, heaters, items, or lights that extras() builds itself
"""
import hashlib, importlib.util, json, math, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.house import *
import bl.house
from bl.doors import CASE, boards_around, stops
from bl.contacts import contacts
from bl.live import key, moves, placed
from bl.sectional import ways
from bl.standing import standing

WHOLE = json.loads((ROOT / "rooms/house/scene.json").read_text()); CHUNKS = WHOLE["chunks"]
HOME = {r: c for c, v in CHUNKS.items() for r in (*v["rooms"], *v.get("inside", []))}      # which chunk a room belongs to
SAY = {"primary-mattress": "bed", "massage-chair": "massage chair", "piano-bench": "piano bench", "bean-bag": "bean bag"}
WORDS = ("chaise", "sofa", "bench", "stool", "bed", "swing", "chair")      # what a seat is called, the first that is in the name of the asset
LIVE = {"spin", "fan", "rocker", "hand-hour", "hand-minute", "hand-second"}      # parts that always move
LAYER = {l["id"]: l.get("layer", l["id"]) for l in LIGHTS["lights"]}      # lights that always switch together are baked as one
OPPOSITE = {"front": "back", "back": "front", "left": "right", "right": "left"}


def extra(chunk):
    f = ROOT / "rooms" / chunk / "room.py"
    if not f.exists(): return None
    s = importlib.util.spec_from_file_location(f"room_{chunk.replace('-', '_')}", f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def own(mod, name): f = getattr(mod, name, None); return f is not None and f.__module__ == mod.__name__      # not one it only imported


def wall_at(room, p):
    """The way into the room from the wall nearest to a point on it, for things whose wall has no plain name."""
    plan = ROOMS[room]["floor"]; best = None
    for a, b in zip(plan, plan[1:] + plan[:1]):
        a, b, q = Vector(a), Vector(b), Vector(p[:2]); d = b - a; t = min(max((q - a).dot(d) / d.length_squared, 0), 1); near = a + d * t; far = (q - near).length
        n = Vector((-d.y, d.x)).normalized(); n = n if inside(plan, (a + b) / 2 + n * 0.03) else -n
        if best is None or far < best[0]: best = (far, n)
    return best[1]


def called(room, lamps):
    """What the lights of one lever are called, seen from the room the switch is in."""
    rooms = {next(l["room"] for l in LIGHTS["lights"] if LAYER[l["id"]] == n) for n in lamps}
    if rooms <= {room}: return "lights" if len(lamps) > 1 else "light"
    if not rooms & set(ROOMS): return "outside lights"
    return {"stairs": "stair light", "hall-bath": "bathroom lights", "primary-bath": "bathroom lights", "basement-bath": "bathroom lights", "half-bath": "bathroom light", "basement-hall": "basement lights"}.get(next(iter(rooms)), f"{next(iter(rooms)).replace('-', ' ')} lights")


bl.house.COLONIAL = CASE                                  # the trim of this house
PINE = {"rec-room": "wood-pine-knotty-amber"}                # rooms whose doors have flat boards of wood around them
FRAMED = set(WHOLE.get("framed", []))      # these bring their own trim


def handles(w): return w.get("levers") or ([w["lever"]] if w.get("lever") else [])


def turn_of(n): return round(math.degrees(math.atan2(n.x, -n.y)) % 360, 2)      # assets face -Y


class Chunk:
    def __init__(self, id):
        self.id, self.cfg = id, CHUNKS[id]; self.rooms, self.closets = self.cfg["rooms"], self.cfg.get("inside", []); self.mod = extra(id); self.skip = set(getattr(self.mod, "SKIP", ()))
        self.zones = {}; self.zone_of = {}
        for z, rs in (self.cfg.get("zones") or {r: [r] for r in self.rooms}).items():
            for r in rs: self.zone_of[r] = z
        for r in self.closets: self.zone_of[r] = r
        self.items, self.lamps, self.switches, self.seats, self.opens, self.water, self.live, self.fans, self.tvs, self.carry, self.beds, self.darts, self.does, self.tools, self.tend, self.soaps, self.baths = [], {}, [], [], [], [], {}, {}, [], [], [], [], [], [], [], [], []

        self.borrowed = {}                                         # handles that turn on the water of another piece
        for r in (*self.rooms, *self.closets):
            for i in LAYOUT.get(r, {}).get("items", []):
                for w in (spec_of(i["asset"]) or {}).get("water", []):
                    for n in handles(w):
                        if ":" in n: self.borrowed.setdefault(n.split(":")[0], set()).add(n.split(":")[1])

    def atlas(self, room): return self.cfg.get("atlas_of", {}).get(room) or (f"{self.id}-in" if room in self.closets else self.zone_of.get(room, self.id))      # one light map per room, so that light can fade as a door closes

    # ------------------------------------------------ walls, openings, trim

    def build_shell(self):
        done = set(self.mod.shell(self) or ()) if own(self.mod, "shell") else set()
        for r in (*self.rooms, *self.closets):
            if r in done or r not in ROOMS: continue
            for o in shell(r, self.atlas(r)): o["zone"] = self.zone_of[r]
            h = LAYOUT.get(r, {}).get("trim", {}).get("baseboard"); h = 0.09 if h is None else h
            if h and ROOMS[r]["level"] != "garage": self.zoned(r, lambda: baseboards(r, self.atlas(r), h, skip=self.cfg.get("bare", {}).get(r, ())))
        for o in OPENINGS.values():
            inner = [r for r in o["rooms"] if r in ROOMS]; mine = [r for r in inner if HOME.get(r) == self.id]
            if o["id"] in self.skip or not mine: continue
            for r in mine:
                if ("door" in o["kind"] and o["kind"] != "overhead-door" or o["id"].startswith("closet-")) and r not in self.closets and WHOLE["openings"].get(o["id"]) not in FRAMED: self.zoned(r, lambda: self.trim(o, r))
            if HOME.get(inner[0]) != self.id: continue
            r = inner[0]; paint_ = TRIM if "opening" not in o["kind"] and "pass" not in o["kind"] else finish(r)["walls"][o["wall"] if o["wall"] in FACING else "front"]
            self.zoned(r, lambda: reveal(o["id"], paint_, self.atlas(r))); self.fill(o, r)
        for s in HOUSE["skylights"]:
            if HOME.get(s["room"]) == self.id and s["id"] not in self.skip: self.zoned(s["room"], lambda: [mesh_of(f"{s['id']}-{q}", faces(q, s["id"]), TRIM, atlas=self.atlas(s["room"])) for q in ("wall", "floor", "ceiling")])
        for k, h in enumerate(HOUSE["heaters"]):
            if h["room"] in self.rooms and f"heater-{k}" not in self.skip: self.zoned(h["room"], lambda: heater(h, self.atlas(h["room"])))

    def trim(self, o, r):
        """The trim around a doorway on the side of one room."""
        name = f"{o['id']}-casing-{r}"
        if r not in PINE or "angle" in o: return casing(name, o, r, self.atlas(r))
        k = 1 if o["wall"] in ("front", "back") else 0; c = list(o["center"]); c[k] += o["depth"] / 2 + 0.05; return boards_around(name, o, 1 if inside(ROOMS[r]["floor"], c) else -1, Z[o["level"]], PINE[r], atlas=self.atlas(r))

    def zoned(self, room, make):
        """Everything made here belongs to this room's light."""
        old = set(bpy.data.objects); made = make()
        for o in bpy.data.objects:
            if o not in old and not o.get("zone"): o["zone"] = self.zone_of[room]
        return made

    def fill(self, o, r):
        """The door or window in an opening."""
        z = Z[o["level"]]; asset = WHOLE["openings"].get(o["id"]); outdoors = "outside" in o["rooms"]
        if asset and spec_of(asset) and (ROOT / "build/assets" / asset / "asset.blend").exists():
            side = OPPOSITE.get(o["wall"]); turn = TURN[o["wall"]] + o.get("angle", 0) if side else o["angle"]
            p = self.put(dict(id=o["id"], asset=asset, position=[*o["center"], z], rotation=turn), r)
            other = self.zone_of.get(o["rooms"][1], o["rooms"][1]) if len(o["rooms"]) > 1 else ""; start = {m["id"]: m for m in PLAIN["movers"]}; begin = (start.get(o["id"]) or start.get(o["id"] + "-0") or {}).get("start", 0)
            for e in self.opens:                               # doors that come as an asset hang in this doorway
                if e["id"].startswith(o["id"] + "/"): e.update(door=o["id"], start=begin, **({"outdoors": True} if outdoors else {}), **({"unlit": True} if begin else {}))
            for n, q in p.objects.items():
                if n.startswith("threshold") and q.get("role") == "shell": q["role"] = "dynamic"; q.pop("atlas", None)      # metal takes its light from probes, and this one lies in two places: every pixel picks its side
                if outdoors: q["both"] = True
                elif q.get("role") != "shell": q["between"] = other
            return
        if asset: MISSING.append(asset)
        if o["kind"] == "window":
            if "shape" in o or o["wall"] not in ("front", "back", "left", "right"): return
            old = set(bpy.data.objects); turned = o["wall"] in ("left", "right"); c = Vector((*o["center"], 0))
            flat = {**o, "wall": "back", "center": [0, 0]} if turned else o
            sliding_window(flat, self.atlas(r), grid=(2, 2) if o["width"] < 1 else (3, 2)); window_trim(f"{o['id']}-trim", [flat], r, self.atlas(r))
            if turned:
                m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(TURN[o["wall"]]), 4, "Z")
                for q in set(bpy.data.objects) - old: q.matrix_world = m @ q.matrix_basis
            for q in set(bpy.data.objects) - old:
                q["zone"] = self.zone_of[r]
                if "-pane-" in q.name: q["both"] = True
            return
        start = {m["id"]: m for m in PLAIN["movers"]}; leaves = []
        for k, s in enumerate(o.get("swing") or []):
            w = s["width"] - 0.006; way = 1 if s["to"] > s["from"] else -1; name = o["id"] if len(o["swing"]) == 1 else f"{o['id']}-{k}"
            leaf = panel_door(name, w, o["top"] - 0.012, columns=1 if w < 0.55 else 2, pins=-1 if way < 0 else 1); m = start.get(name, {})
            leaf.matrix_world = Matrix.Translation((*s["hinge"], z + 0.006)) @ Matrix.Rotation(math.radians(s["from"]), 4, "Z") @ Matrix.Translation((0.003, -0.035 if way > 0 else 0, 0))
            leaf["moves"] = True; leaf["use"] = True; leaves.append(leaf); q = stops(f"{name}-stop", o, s, z, 0.035, TRIM, atlas=self.atlas(r)); q["zone"] = self.zone_of[r]
            for q in (leaf, *leaf.children_recursive): q["zone"] = self.zone_of[r]; q["role"] = q.get("role", "dynamic") if q.get("role") != "shell" else "dynamic"; q.pop("atlas", None); q["between"] = self.zone_of.get(o["rooms"][1]) or o["rooms"][1] if len(o["rooms"]) > 1 else ""
            self.opens.append(dict(id=name, door=o["id"], say=m.get("label", "door"), room=r, start=m.get("start", 0), parts=[dict(object=leaf.name, type="hinge", axis=[0, 0, 1], travel=s["to"] - s["from"])], **(dict(unlit=True) if m.get("start") else {})))      # light is baked without doors that stand open, or the wall behind would stay black. The page adds their shadow, see doorshade.ts
        if not leaves: print("  nothing fills", o["id"], o["kind"])

    # ------------------------------------------------ what stands in it

    def put(self, item, room, **more):
        spec = spec_of(item["asset"]) or {}; used = {n for q in spec.get("opens", []) for n in q["parts"]} | {n for w in spec.get("water", []) for n in (*handles(w), w.get("knob"))} | {spec.get("soap", {}).get("pump")} | self.borrowed.get(item["asset"], set()) | set(more.get("keep", ()))
        toilet = any(w.get("kind") == "flush" for w in spec.get("water", []))
        if more.get("plain"): spec = {}
        p = Placed(item, room, self.atlas(room), self.zone_of[room], True if more.get("plain") else lambda m: not (m["object"] in used or m["object"] in LIVE or toilet or m["object"].startswith(("fish", "swing-", "mower-"))))
        p.item, p.level = item, Z[ROOMS[room]["level"]] if room in ROOMS else item["position"][2]; self.items.append(p)
        if item.get("apart"):      # moved by the page, so it is not joined with the rest of the room
            for o in p.objects.values(): o["use"] = True
        if item["asset"] in MISSING: return p
        for n, o in p.objects.items():
            if n.startswith("swing-") and n in {m["object"] for m in p.spec["moving"]}: o["live"] = True      # what hangs from the swing set, see web/src/engine/swings.ts
        glow = [o for o in p.objects.values() if o.get("lamp") == "inside"]      # the light in a fridge or an oven, which comes on with its door
        if glow: self.lamps[f"{p.id}-inside"] = dict(room=room, lumens=item.get("lumens", 250), color="#fff4e2", on_at=[], inside=p.id)
        for o in glow: o["lamp"] = f"{p.id}-inside"
        if item.get("tend"):      # a houseplant that visitors water: its green stays by itself, because it droops. See web/src/housework/plants.ts
            green = [o for n, o in p.objects.items() if n in ("leaves", "stalks", "stems") and o["role"] == "dynamic"]
            if len(green) < sum(n in ("leaves", "stalks", "stems") for n in p.objects): sys.exit(f"{p.id}: part of its green is in the light map, so it cannot droop. Choose a smaller plant")
            for o in green: o["use"] = o["tend"] = True
            self.tend.append(dict(item=p.id, n=item["tend"] - 1, room=room, at=p.point([0, 0, 0]), size=spec_of(item["asset"])["size"], parts=[o.name for o in green]))
        if more.get("plain"): return p
        if more.get("carry"):
            held = [p.objects[n] for n in p.spec["works"]] if "works" in p.spec else list(p.objects.values())      # works: only these go along, and the hook stays on the wall
            for o in held: o["use"] = True
            more_ = {k: p.spec[k] for k in ("grip", "slots") if k in p.spec}      # where the hand holds it, and places for other things on it
            show = {n: {**q, "state": [v for v in q["state"] if v]} if item.get("fresh") and n == "leftovers" else q for n, q in p.spec.get("show", {}).items()}      # fresh: it starts out clean
            if show: more_["show"] = {p.objects[n].name: q for n, q in show.items() if n in p.objects}      # which parts are there in which state
            for n, q in show.items():
                if n in p.objects and 0 not in q.get("state", [0]): p.objects[n]["later"] = True
            more_.update({k: more[k] for k in ("on", "behind") if more.get(k)})
            by = p.spec["moving"]; self.carry.append(dict(item=p.id, kind=more["carry"], say=item.get("say", "can of soda"), room=room, at=p.point([0, 0, 0]), turn=item.get("rotation", 0), height=p.spec["size"][2], parts=[o.name for o in held], opens=[dict(object=p.objects[m["object"]].name, axis=m["axis"], travel=m["travel"]) for m in by], **more_)); return p
        if "tool" in p.spec:      # a visitor takes it and cleans with it, see web/src/engine/tools.ts. What moves has no baked light and leaves no baked shadow
            t = dict(p.spec["tool"]); parts = {k: v for k, v in t.items() if isinstance(v[0], str) and k != "kind"}
            for n in {n for v in parts.values() for n in v}: o = p.objects[n]; o["use"] = o["unbaked"] = True; o["role"] = "dynamic"; o.pop("atlas", None)
            self.tools.append(dict(kind=t["kind"], item=p.id, room=room, at=p.point([0, 0, 0]), turn=item.get("rotation", 0), parts={k: [p.objects[n].name for n in v] for k, v in parts.items()}, points={k: v for k, v in t.items() if k not in parts and k != "kind"})); p.spec = {**p.spec, "moving": []}
        for q in p.spec.get("opens", []):
            by = {m["object"]: m for m in p.spec["moving"]}; parts = [self.part(p, by[n]) for n in q["parts"] if n in p.objects and n in by]
            if not parts: print("PROBLEM", p.id, "cannot open", q); continue
            same = sum(e["id"].startswith(f"{p.id}/{q['say']}") for e in self.opens); self.opens.append(dict(id=f"{p.id}/{q['say']}" + (f" {same + 1}" if same else ""), say=q["say"], room=room, start=0, parts=parts, **{k: True for k in ("unlit", "free") if q.get(k)}))      # unlit: light is baked as if it were not there, so that what it covers is not black once it is open
            for n in q["parts"]: p.objects[n]["use"] = True
        c = p.spec.get("covers")
        if c and all(n in p.objects for n in c["parts"]):            # a shade or a curtain: its cloth goes from one shape to another, see bl/covers.py
            for o in p.objects.values(): o["use"] = True
            for n in c["parts"]: o = p.objects[n]; o["moves"] = o["both"] = True; o["role"] = "glass" if o.get("role") == "glass" else "dynamic"; o.pop("atlas", None)
            window = c.get("window", True)      # a shower curtain hangs in front of no window, so no daylight depends on it
            self.opens.append(dict(id=f"{p.id}/{c['say']}", say=c["say"], room=room, start=0, parts=[], cover=dict(kind=c["kind"], **(dict(fixed=True) if c.get("fixed") else {}), parts=[p.objects[n].name for n in c["parts"]], way=p.way([0, 1, 0]), **(dict(group=f"shades-{self.zone_of[room]}", area=round(c["area"][0] * c["area"][1], 3), clear=self.clear([p.objects[n] for n in c["parts"]])) if window else {}))))
        for w in p.spec.get("water", []):
            self.water.append(dict(id=f"{p.id}/{w['say']}", say=w["say"], room=room, kind=w["kind"], at=p.point(w["from"]) if "from" in w else p.point([0, 0, 0.4]), way=p.way(w.get("way", [0, 0, -1])), radius=w.get("radius", 0.006), levers=handles(w), lid=w.get("lid"), surface=w.get("surface"), knob=w.get("knob"), item=p.id))
        if "wash" in p.spec:      # where the feet stand under a shower or in a tub
            a, b = (p.point([*c, 0]) for c in p.spec["wash"]); self.baths.append(dict(item=p.id, room=room, low=[min(a[0], b[0]), min(a[1], b[1]), a[2]], high=[max(a[0], b[0]), max(a[1], b[1]), a[2] + 2.3]))
        if "soap" in p.spec:      # to wash with, see web/src/housework/washing.ts
            for o in p.objects.values(): o["use"] = True
            pump = next((m for m in p.spec["moving"] if m["object"] == p.spec["soap"].get("pump")), None); self.soaps.append(dict(item=p.id, room=room, at=p.point([0, 0, p.spec["size"][2]]), parts=[o.name for o in p.objects.values()], pump=pump and dict(object=p.objects[pump["object"]].name, type=pump["type"], axis=pump["axis"], travel=pump["travel"])))
        if item.get("does"):      # visitors make things here, such as drinks or a burger, see bar.ts and cooking.ts
            works = [p.objects[n] for n in p.spec["works"]] if "works" in p.spec else list(p.objects.values())      # works: only these parts are for the code. They have no baked light, and the rest is furniture like any other
            for o in works:
                o["use"] = True
                if "works" in p.spec: o["unbaked"] = True; o["role"] = "dynamic"; o.pop("atlas", None)
            self.does.append(dict(what=item["does"], item=p.id, room=room, at=p.point([0, 0, 0]), turn=item.get("rotation", 0), size=item["size"], parts=[o.name for o in works], points={k: p.point(v) for k, v in p.spec.get("points", {}).items()}))
        return p

    def clear(self, cloth):
        """How much light gets through a shade or curtain: that of the cloth it has most of."""
        most = {}
        for o in cloth:
            for f in o.data.polygons: m = o.data.materials[f.material_index].name.split(".")[0]; most[m] = most.get(m, 0) + f.area
        return material_spec(max(most, key=most.get)).get("translucency", 0)

    def part(self, p, m):
        """A moving part of a piece, for the list of what opens. What follows a track brings its whole way along."""
        return dict(object=p.objects[m["object"]].name, type=m["type"], axis=m["axis"], travel=m["travel"], **({"frames": m.get("frames") or ways()[m["object"]]} if m["type"] == "track" else {}))

    def mounted(self, item, room):
        """Layouts give the middle of an item and the height of its underside. What hangs on a wall or a ceiling has its origin where it touches."""
        if "mount" in item: return {**item, "position": item["mount"]}
        if room not in ROOMS: return {**item, "position": [*item["position"][:2], next((i["at"][2] for i in PLAIN["items"] if i["id"] == item["id"]), item["position"][2])]}      # outdoors a height counts from the deck or the ground
        origin = (spec_of(item["asset"]) or {}).get("origin"); x, y, z = item["position"]; w, d, h = item["size"]
        if origin == "wall":
            a = math.radians(item.get("rotation", 0)); n = Vector((math.sin(a), -math.cos(a))); c = Vector((x, y)) - n * d / 2; wall = self.touch(room, c, n)
            return {**item, "position": [*(wall if (wall - c).length < 0.06 else c), z + h / 2]}
        if origin == "ceiling":
            r = ROOMS[room]; return {**item, "position": [x, y, Z[r["level"]] + r["ceiling"] if isinstance(r["ceiling"], (int, float)) else z + h]}
        return item

    def furnish(self):
        for r in (*self.rooms, *self.closets):
            L = LAYOUT.get(r, {})
            for item in L.get("items", []):
                if item["id"] not in self.skip: self.put(self.mounted(item, r), r, **({"carry": item["take"]} if item.get("take") else {}))
            for a in L.get("art", []) or []:
                if a["id"] in self.skip or f"art-{a['id']}" in self.skip: continue
                f = f"art-{a['id']}"
                if spec_of(f) is None: MISSING.append(f); continue
                n = Vector(FACING[a["wall"]]) if a["wall"] in FACING else wall_at(r, a["center"]); d = a["size"]; c = Vector(a["center"]); wall = self.touch(r, c, n)
                self.put(dict(id=a["id"], asset=f, position=[*wall, c.z], rotation=turn_of(n)), r)

    def stock(self):
        """What stands inside something that opens, on one of its shelves. Food in a door goes along with the door."""
        by = {p.id: p for p in self.items}
        for r in (*self.rooms, *self.closets):
            for e in LAYOUT.get(r, {}).get("inside", []):
                if spec_of(e["asset"]) is None: MISSING.append(e["asset"]); continue
                box = by[e["in"]]; kind, _, n = e["shelf"].partition("-"); q = {"cell": "cells", "hang": "hang"}.get(kind)
                if q: a = box.spec[q][int(n)]; shelf = dict(z=a[-1] - (spec_of(e["asset"])["size"][2] - 0.002 if kind == "hang" else 0)); at = [a[0] + e["at"][0], (a[1] if len(a) > 2 else 0) + e["at"][1]]      # the holes of a wine rack, and the rails for glasses
                else: shelf = next(s for s in box.spec["shelves"] if s["name"] == e["shelf"]); at = e["at"]
                on = box.objects.get(shelf.get("on"))
                p = self.put(dict(id=e["id"], asset=e["asset"], position=box.point([*at, shelf["z"] + e.get("up", 0)]), rotation=box.item.get("rotation", 0) + e.get("rotation", 0), tilt=e.get("tilt", 0), roll=e.get("roll", 0), solid=False, **{k: e[k] for k in ("say", "tend", "fresh", "apart") if k in e}), r, **({"carry": "drink" if e["take"] is True else e["take"], "on": on.name if on else None, "behind": f"{box.id}/{shelf['behind']}" if "behind" in shelf else None} if e.get("take") else {"plain": True}))
                for o in p.objects.values():
                    o["soft"] = True
                    if box.spec.get("opens"): o["within"] = box.id
                    if not e.get("take"): m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
                if on and not e.get("take"):      # what can be taken hangs on the door too, but the page does that: see add() in carry.ts
                    bpy.context.view_layer.update(); j = join(p.id, list(p.objects.values())); m = j.matrix_world.copy(); j.parent = on; j.matrix_parent_inverse = on.matrix_world.inverted(); j.matrix_basis = m; j["moves"] = True; p.objects = {"all": j}

    def pocket(self):
        """Remotes can be carried around as well as used where they lie."""
        for p in self.items:
            if "remote" in p.asset and p.spec.get("size"): self.carry.append(dict(item=p.id, kind="remote", say="TV remote" if "tv" in p.asset + p.id else "bed remote", room=p.room, at=p.point([0, 0, 0]), turn=p.item.get("rotation", 0), height=p.item["size"][2], parts=[o.name for o in p.objects.values()]))

    def bend(self):
        """An adjustable bed, and everything that lies on it and bends along."""
        for p in self.items:
            b = p.spec.get("bends")
            if not isinstance(b, dict): continue
            stem = p.id.split("-")[0] + "-"; along = [q for q in self.items if q.room == p.room and q.id.startswith(stem) and re.search("mattress|duvet|pillow|sham|throw|sheet|blanket", q.asset)]
            parts = [p.objects[b["object"]], *(o for q in along for o in q.objects.values())]; remote = [o for q in self.items if q.room == p.room and re.search("bed-remote", q.id + q.asset) for o in q.objects.values()]
            for o in (*parts, *remote, *p.objects.values()): o["use"] = True
            self.beds.append(dict(item=p.id, room=p.room, at=p.point([0, 0, 0]), turn=p.item.get("rotation", 0), hinge=b["hinge_height"], blend=b["blend"], grow=b["blend_grows_with_height"], back=dict(y=b["back"]["y"], most=48), knees=dict(y=b["knees"]["y"], most=18), parts=[o.name for o in parts], remote=[o.name for o in remote]))

    def small(self):
        """Small things that any visitor can take in the hand ("hold" in asset.json). They stay joined with the rest until somebody does, see web/src/engine/small.ts."""
        taken = {t["item"] for t in self.carry} | {n.split("/")[0] for b in self.beds for n in b["parts"]}; out = []
        for p in self.items:
            h = p.spec.get("hold")
            if not h or not p.loose or p.id in taken or p.item.get("take") or not p.objects or any(o.parent and o.parent not in p.objects.values() for o in p.objects.values()): continue
            (w, d, high), q = p.spec["size"], p.matrix.to_quaternion(); low = p.matrix.translation.z; back = p.matrix.inverted()
            load = [e.id for e in self.items if e is not p and (e.item.get("on") == p.id or (v := e.matrix.translation) and 0.002 < v.z - low < high + 0.02 and abs((back @ v).x) < w / 2 and abs((back @ v).y) < d / 2 and e.spec.get("origin") not in ("wall", "ceiling"))]
            if load: print(f"  {p.id} carries {', '.join(load[:3])}, so nobody can take it"); continue
            out.append(dict(item=p.id, kind=h["kind"], say=h["say"], room=p.room, at=p.point([0, 0, 0]), turn=p.item.get("rotation", 0), height=high, **({"lean": [round(v, 5) for v in q]} if p.item.get("tilt") or p.item.get("roll") else {})))
        return out

    def play(self):
        """The dart board: three darts in the rack inside its door, and what they stick in."""
        for p in list(self.items):
            d = p.spec.get("darts")
            if not d: continue
            door = p.objects[d["rack"]["on"]]; names = []
            for k, tip in enumerate(d["rack"]["tips"]):
                q = self.put(dict(id=f"{p.id}-dart-{k + 1}", asset="dart-steel-tip", position=[0, 0, 0], rotation=0), p.room, plain=True); bpy.context.view_layer.update()
                for o in q.objects.values(): o["soft"] = True; m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
                j = join(q.id, list(q.objects.values())) if len(q.objects) > 1 else list(q.objects.values())[0]; j.name = f"{q.id}/dart"; j.data.transform(j.matrix_world); j.parent = door; j.matrix_parent_inverse = door.matrix_world.inverted()
                j.matrix_basis = p.matrix @ Matrix.Translation(tip) @ Vector((0, 1, 0)).rotation_difference(Vector(d["rack"]["way"])).to_matrix().to_4x4(); j["moves"] = j["use"] = True; j["role"] = "dynamic"; j.pop("atlas", None); names.append(j.name); q.objects = {"all": j}
            sheet = [o for q in self.items if q.room == p.room and "dart-backing" in q.asset for o in q.objects.values()]
            for o in (*sheet, *p.objects.values()): o["use"] = True
            self.darts.append(dict(item=p.id, room=p.room, face=p.point(d["face"]), way=p.way([0, -1, 0]), floor=p.level, darts=names, sheet=[o.name for o in sheet], parts=[o.name for o in p.objects.values()]))

    def plumb(self):
        """Joins every spout to its handles, which can belong to another piece, such as a valve on the wall."""
        by = {p.id: p for p in self.items}
        for w in self.water:
            p = by[w["item"]]; out, more = [], []
            for n in w["levers"]:
                asset, _, part = n.rpartition(":"); q = next((q for q in self.items if q.asset == asset and q.room == p.room), None) if asset else p; m = next((m for m in q.spec["moving"] if m["object"] == part), None) if q else None
                if not m or part not in q.objects: print("PROBLEM", w["id"], "has no", n); continue
                out.append(dict(object=q.objects[part].name, **{k: m[k] for k in ("type", "axis", "travel")})); more += [q] if q is not p else []
            lid = next((e for e in p.spec.get("opens", []) if w["lid"] in e["parts"]), None) if w["lid"] else None; still = {n for e in p.spec.get("opens", []) for n in e["parts"]}
            knob = next((m for m in p.spec["moving"] if m["object"] == w["knob"]), None)      # pulled up, it sends the water of a tub to the shower
            w.update(knob=knob and dict(object=p.objects[knob["object"]].name, **{k: knob[k] for k in ("type", "axis", "travel")}), levers=out, lid=f"{p.id}/{lid['say']}" if lid else None, surface=p.objects[w["surface"]].name if w["surface"] in p.objects else None, parts=[o.name for n, o in p.objects.items() if n not in still], valve=[o.name for q in more for o in q.objects.values()])
            for q in (p, *more):
                for o in q.objects.values(): o["use"] = True

    def touch(self, room, c, n):
        """Where a picture meets its wall: straight back from its middle."""
        if room not in ROOMS: return Vector(c[:2])
        plan = ROOMS[room]["floor"]; best = None; p = Vector(c[:2]) + n * 0.12
        for a, b in zip(plan, plan[1:] + plan[:1]):
            a, b = Vector(a), Vector(b); d = b - a; k = n.x * d.y - n.y * d.x
            if abs(k) < 1e-6: continue
            t = ((p - a).x * d.y - (p - a).y * d.x) / k; s = ((p - a).y * n.x - (p - a).x * n.y) / k
            if t > 0 and -0.01 <= s <= 1.01 and (best is None or t < best): best = t
        return p - n * best if best is not None and abs(best - 0.12) < 0.04 else Vector(c[:2])      # farther away it hangs on something else, such as the bricks above a fireplace

    def light(self):
        for l in LIGHTS["lights"]:
            if HOME.get(l["room"]) != self.id and not (self.id == "outside" and l["room"] not in ROOMS): continue
            n = LAYER[l["id"]]; lamp = self.lamps.setdefault(n, dict(room=l["room"], lumens=0, color=l["color"], on_at=l["on_at"])); lamp["lumens"] += l["lumens"]
            if "halo" in l: lamp["halo"] = l["halo"]           # a soft shimmer around clear bulbs, see halo.ts
            if "with" in l: lamp["with"] = l["with"]           # comes on by itself when that door moves
            if l["id"] in self.skip: continue
            if l.get("bare"): self.bulb(l)["unseen"] = True; continue      # light without a lamp anybody could see
            if not (l.get("asset") or l.get("in")): MISSING.append(f"light {l['id']}"); self.bulb(l); continue
            room = l["room"] if l["room"] in self.zone_of else self.rooms[0]; host = next((q for q in self.items if q.id == l.get("in")), None); p = host or self.put(dict(id=l["id"], asset=l["asset"], position=l.get("mount", l["position"]), rotation=l.get("rotation", 0), tilt=l.get("tilt", 0)), room)
            bulbs = [o for o in p.objects.values() if o.get("role") == "light"] or [self.bulb(l, 0.08)]
            for b in bulbs: b["lamp"] = n
            if "spin" in p.objects: self.fans[l["room"]] = p.objects["spin"].name
            f = p.spec.get("fire")
            if f:      # flames are drawn by fire.ts. What stands in for them is only there for the light bakes
                lamp["fire"] = dict(say=f["say"], at=p.point(f["at"]), turn=p.item.get("rotation", 0), size=f["size"], rows=f["rows"], tall=f["tall"])
                for n_, o in p.objects.items():
                    if n_.startswith("flame"): o["unseen"] = True
            if l["at_lamp"]:
                touch = [o for n_, o in p.objects.items() if not f or n_ in f["touch"]]; lamp["touch"] = [o.name for o in touch]
                for o in touch: o["use"] = True
        for s in LIGHTS["switches"]:
            if HOME.get(s["room"]) != self.id: continue
            if not s.get("asset"): MISSING.append(f"switch {s['id']}")
            n = Vector(FACING[s["wall"]]) if s["wall"] in FACING else wall_at(s["room"], s["position"])
            p = self.put(dict(id=s["id"], asset=s.get("asset") or "switch-plate-rocker-single", position=s["position"], rotation=turn_of(n)), s["room"]); name = lambda k: p.objects[k].name if k in p.objects else None
            for o in p.objects.values(): o["use"] = True
            levers = []; rockers = [n for n in ("rocker", "rocker-2", "rocker-3") if n in p.objects]; m = {q["object"]: q for q in p.spec.get("moving", [])}
            for v in s["levers"]:
                fan = v["runs"] == "fan"; part = "fan-control" if fan and "fan-control" in p.objects else rockers.pop(0) if rockers else None
                if fan and s["room"] not in self.fans: MISSING.append(f"fan of {s['room']}"); continue
                runs = [] if fan else list(dict.fromkeys(LAYER[x] for x in v["runs"])); levers.append(dict(part=name(part) if part else None, press=m.get(part, {}).get("travel", 0), lamps=runs, fan=self.fans[s["room"]] if fan else None, say=called(s["room"], runs)))
            self.switches.append(dict(id=s["id"], room=s["room"], parts=[o.name for o in p.objects.values()], levers=levers))

    def bulb(self, l, up=0.0):
        """A bare bulb, for a light whose fixture is not finished."""
        b = lathe(f"{l['id']}-bulb", [(0.03 * math.sin(a), -0.03 * math.cos(a)) for a in (k * math.pi / 8 for k in range(9))], "bulb-warm", segments=16, role="light"); b.location = Vector(l["position"]) + Vector((0, 0, up)); b["lamp"] = LAYER[l["id"]]
        b["zone"] = self.zone_of.get(l["room"], self.id); return b

    def sit(self):
        """Seats, and what belongs to them: pointing at a pillow means its sofa."""
        plain = {i["id"]: i for i in PLAIN["items"]}
        for p in list(self.items):
            b = plain.get(p.id, {}).get("seats") or []; own = p.spec.get("seats", [])
            for q in own:                                           # a swing carries whoever sits on it
                if q.get("on"):
                    o = p.objects[q["on"]]; a = math.radians(q["facing"]); e = p.point([*q["position"][:2], q["eye"]]); mine = [o, *o.children_recursive]
                    self.seats.append(dict(item=f"{p.id}/{q['on']}", room=p.room, name="swing", swing=o.name, eye=e, way=p.way([math.sin(a), -math.cos(a), 0])[:2], stand=p.point([*q["stand"], 0]), lying=False, parts=[k.name for k in mine]))
                    for k in mine: k["use"] = True
            if not b: continue
            stem = p.id.split("-pillow")[0] + "-"; parts = [*p.objects.values(), *(o for q in self.items if q is not p and re.search("pillow|throw|duvet|sham", q.id) and (q.id.startswith(stem) or q.item.get("on") == p.id) for o in q.objects.values())]
            for k, s in enumerate(b):
                a = own[k] if k < len(own) else {}; at = p.point(a["position"]) if a else None; eye = [at[0], at[1], round(p.level + a["eye"], 3)] if a and "eye" in a else s["eye"]
                if p.pull and a: eye = [round(e + w, 4) for e, w in zip(eye, [*p.pull, 0])]
                self.seats.append(dict(item=p.id, room=p.room, name=SAY.get(p.id) or next((w for w in WORDS if w in p.asset), "seat"), slide=p.slide, pull=p.pull, eye=eye, way=s["way"], stand=s["stand"], lying=a.get("kind") == "lie" or s["lying"], parts=[o.name for o in parts]))
            for o in parts: o["use"] = True

    def watch(self):
        for p in self.items:
            s = p.objects.get("screen")
            if not (re.search(r"(^|-)tv(-|$)", p.asset) and s and "remote" not in p.asset): continue
            w, h = p.spec["size"][0], p.spec["size"][2]; self.lamps[p.id] = dict(room=p.room, lumens=1650 * w * h / 1.754, color="#ffffff", tv=True, touch=[o.name for o in p.objects.values()]); s["lamp"] = p.id
            remotes = [o for q in self.items if q.room == p.room and re.search("remote.*tv|tv.*remote", q.asset + q.id) for o in q.objects.values()]
            self.tvs.append(dict(room=p.room, screen=s.name, lamp=p.id, center=p.point([0, 0, h / 2]), way=p.way([0, -1, 0]), remote=[o.name for o in remotes]))
            for o in (*p.objects.values(), *remotes): o["use"] = True

    # ------------------------------------------------ light probes

    def measure(self):
        """A grid of light probes for each room, and the place its reflections are photographed from."""
        out = {}
        for z in dict.fromkeys(self.zone_of.values()):
            rs = [r for r in self.zone_of if self.zone_of[r] == z and r in ROOMS]; own = self.cfg.get("probes", {}).get(z, {})
            if not rs: continue
            t = np.concatenate([faces(k, r) for r in rs for k in ("floor", "ceiling", "wall")]).reshape(-1, 3); lo, hi = t.min(0), t.max(0); closet = z in self.closets
            gap = own.get("gap", 0.3 if closet else 0.45); a, b = lo + np.minimum((0.13, 0.13, 0.12), (hi - lo) / 4), hi - np.minimum((0.13, 0.13, 0.12), (hi - lo) / 4); n = [max(2, int(math.ceil(d / gap)) + 1) for d in b - a]
            eye = own.get("eye") or [round((lo[0] + hi[0]) / 2, 3), round((lo[1] + hi[1]) / 2, 3), round(lo[2] + min(1.5, (hi[2] - lo[2]) * 0.55), 3)]
            out[z] = dict(indoor=True, floors=[dict(plan=f["plan"], low=round(max(float(q.min()), f["low"]), 3), high=round(float(q.max()), 3)) for r in rs for f in ROOMS[r].get("heights", dict(parts=[dict(plan=ROOMS[r]["floor"], low=-9)]))["parts"] if len(q := np.concatenate([faces(k, r) for k in ("floor", "ceiling", "wall")])[..., 2])], eye=eye, bounds=[[round(float(v) - 0.01, 3) for v in lo], [round(float(v) + 0.01, 3) for v in hi]], probes=own.get("probes") or dict(min=[round(float(v), 3) for v in a], max=[round(float(v), 3) for v in b], count=n), chunk=self.id)
            if closet: out[z]["closet"] = True; out[z]["mirror"] = self.zone_of[self.rooms[0]]      # closets show the reflections of their room
            s = ROOMS[rs[0]].get("slope")
            if s: out[z]["slope"] = dict(y=s["low"]["y"], z=round(Z[ROOMS[rs[0]]["level"]] + s["low"]["z"], 3), rise=s["rise"])
        return out


def heater(h, atlas):
    a, b = Vector(h["from"]), Vector(h["to"]); L = (b - a).length; z = Z[h["level"]]; m = Matrix.Translation((*((a + b) / 2), z)) @ Matrix.Rotation(math.radians(TURN[h["wall"]]), 4, "Z"); f = ROOT / "assets/heater-baseboard-white/build.py"
    s = importlib.util.spec_from_file_location("heater", f); mod = importlib.util.module_from_spec(s); s.loader.exec_module(mod); before = set(bpy.data.objects); mod.section(L); obs = [o for o in bpy.data.objects if o not in before]
    for o in obs: o.location.x -= L / 2; o.location.y += 0.035      # it is built from its left end and its back, the plan has its middle
    bpy.context.view_layer.update()
    for o in obs:
        o.matrix_world = m @ o.matrix_basis; o.name = f"heater-{h['room']}-{h['wall']}"; o["atlas"] = atlas
        if o.get("role") == "dynamic": o["role"] = "shell"
    return obs


FAR = 0.035
def corners(atlas):
    """The objects of a light map: their points in the house, the places of their triangles in the light map, and the points of those triangles."""
    out = {}
    for o in bpy.data.objects:
        if o.type != "MESH" or o.get("atlas") != atlas or "Lightmap" not in o.data.uv_layers: continue
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); m = np.array(o.matrix_world, np.float32); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["Lightmap"].data.foreach_get("uv", u); t = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", t)
        out[o.name] = (v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3], u, t)
    return out


BUILT, HOME_OF = {}, {}
def last_time(out):
    """The light maps of the last build, before it is replaced: size, texels, fingerprint, and objects of each."""
    if not (out / "room.blend").exists() or not (out / "room.json").exists(): return {}
    cfg = json.loads((out / "room.json").read_text()); BUILT.update(cfg.get("placed", {})); HOME_OF.update({a: cfg["id"] for a in cfg["atlases"]}); bpy.ops.wm.open_mainfile(filepath=str(out / "room.blend"))
    return {a: (n, cfg["texels"][a], digest(a), corners(a)) for a, n in cfg["atlases"].items()}


def keep(a, size, old):
    """Packing starts over when anything moves by a hair, and then hours of baked light are lost. A picture that hangs a centimeter closer to its wall does not change the light.
    So if the same pieces are in it, a light map keeps its old layout. If none moved farther than FAR, its light counts for the new build too. If one did, the light that live.py made for
    this very arrangement is taken over, and everything else is marked to be baked again: `bake --resume` does it. Returns the texels per meter, or None."""
    if a not in old: return None
    if a in os.environ.get("FRESH", "").split(","): print(f"  {a}: BAKE AGAIN, as asked"); return None
    n, texels, stamp, was = old[a]; now = corners(a); why = ""
    if n != size or was.keys() != now.keys(): why = f"it holds other things: {', '.join(sorted(was.keys() ^ now.keys())[:3])}"
    elif odd := [k for k in now if now[k][0].shape != was[k][0].shape or now[k][1].shape != was[k][1].shape]: why = f"{odd[0]} has a new shape"
    elif odd := [k for k in now if (now[k][2] != was[k][2]).any()]: why = f"the triangles of {odd[0]} are in a new order"      # each would get the light of another one
    else:
        far, who = max((float(np.linalg.norm(now[k][0] - was[k][0], axis=1).max(initial=0)), k) for k in now)
    if why: print(f"  {a}: BAKE AGAIN, {why}"); return None
    for k in now: bpy.data.objects[k].data.uv_layers["Lightmap"].data.foreach_set("uv", was[k][1]); bpy.data.objects[k].data.update()
    new = digest(a)
    if new != stamp and far > FAR:
        lights = ROOT / "build/house/lightmaps" / a; live = ROOT / "build/house/live" / a; f = ROOT / "build/house/baked.json"; baked = json.loads(f.read_text()) if f.exists() else {}; took = 0; k = key(moves(BUILT, [*CHUNKS[HOME_OF[a]]["rooms"], *CHUNKS[HOME_OF[a]].get("inside", [])])) if BUILT else ""
        for s in lights.glob("*.stamp"):
            if s.read_text() != stamp: continue
            if s.stem == "guides": s.unlink(); continue            # where every texel lies has changed
            layer = s.stem; q = live / f"{layer}.key"; fresh = q.exists() and q.read_text() == f"{stamp} {k}"
            if fresh: shutil.copyfile(live / f"{layer}.rgb16f", s.with_suffix(".rgb16f")); took += 1
            s.write_text(new); baked.setdefault(layer, {})[a] = [new, 64 if fresh else 1]
        for l in baked.values():
            if isinstance(l.get(a), list) and l[a][0] == stamp: l[a] = [new, 1]
        f.write_text(json.dumps(baked)); print(f"  {a}: {who} moved {far:.2f} m. {took} lights are quick ones, the rest is old. BAKE AGAIN with --resume")
    elif new != stamp:
        for s in (ROOT / "build/house/lightmaps" / a).glob("*.stamp"):
            if s.read_text() == stamp: s.write_text(new)
        f = ROOT / "build/house/baked.json"; baked = json.loads(f.read_text()) if f.exists() else {}
        for l in baked.values():
            if isinstance(l.get(a), list) and l[a][0] == stamp: l[a][0] = new
        f.write_text(json.dumps(baked)); print(f"  {a}: keeps its light, {who} moved {far:.3f} m")
    return texels


def digest(atlas):
    """A fingerprint of every surface in one light map. Light that was baked for another one lands in the wrong place."""
    h = hashlib.sha1()
    for o in sorted((o for o in bpy.data.objects if o.type == "MESH" and o.get("atlas") == atlas), key=lambda o: o.name):
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); m = np.array(o.matrix_world, np.float32); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["Lightmap"].data.foreach_get("uv", u)
        h.update(np.round(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3], 4).tobytes()); h.update(np.round(u, 5).tobytes())
    return h.hexdigest()


def main(id, check=False):
    """check: only looks at how everything stands, and writes nothing."""
    out = ROOT / "build/house" / id; out.mkdir(parents=True, exist_ok=True); before = last_time(out); reset(); C = Chunk(id)
    C.build_shell(); C.furnish(); C.stock(); C.plumb(); C.light()
    if own(C.mod, "extras"): C.mod.extras(C)
    C.sit(); C.watch(); C.pocket(); C.bend(); C.play(); small = C.small(); zones = C.measure(); zones.update(getattr(C.mod, "ZONES", {})); under, pictures = contacts(C.items)
    first = next(iter(zones), id)
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        if not o.get("zone"): o["zone"] = first
        if "/" not in o.name and not o.name.startswith(id + ":"): old = o.name; o.name = f"{id}:{old}"; rename(C, old, o.name)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.get("role") not in ("plant", "blocker", "glass") and o.data.polygons and (n := outward(o)): print(f"  turned {n} shapes of {o.name} that were built inside out")
    seal([o for o in bpy.data.objects if o.get("flat")]); check_uv(); movers = [dict(object=p.objects[m["object"]].name, item=p.id, type=m["type"], axis=m["axis"], travel=m["travel"], start=m.get("default", 0)) for p in C.items for m in p.spec.get("moving", []) if m["object"] in p.objects]
    spin = {m["object"] for m in movers if m["type"] == "spin" and m["object"].endswith("/spin")}
    for o in bpy.data.objects:
        if o.name in spin: o["unbaked"] = True                  # spinning blades must not leave a baked shadow
    for line in standing(C.items): print(line)
    if check: return
    tidy(); atlases = {}; texels = {}; stamps = {}
    for a in sorted({o["atlas"] for o in bpy.data.objects if o.get("atlas")}):
        size = C.cfg.get("sizes", {}).get(a) or (C.cfg.get("size_inside", 1024) if a.endswith("-in") else C.cfg.get("size", 1024))
        if any(o.get("atlas") == a for o in bpy.data.objects): texels[a] = pack_atlas(a, size); texels[a] = keep(a, size, before) or texels[a]; atlases[a] = size; stamps[a] = digest(a)
    solid = [o for o in bpy.data.objects]; more = C.mod.finish(C) if own(C.mod, "finish") else {}
    clocks = {k: v for k, v in C.live.items()}
    lit = {n: sum(p.area for o in bpy.data.objects if o.get("lamp") == n for p in o.data.polygons) for n in C.lamps}
    for n, l in C.lamps.items(): l["radiance"] = l["lumens"] / 13500 / (math.pi * lit[n]) if lit[n] else 0
    cfg = dict(id=id, rooms=C.rooms, closets=C.closets, zones=zones, atlases=atlases, texels=texels, stamps=stamps, lamps=C.lamps, switches=C.switches, seats=C.seats, opens=C.opens, water=C.water, tvs=C.tvs, carry=C.carry, small=small, beds=C.beds, darts=C.darts, does=C.does, tools=C.tools, tend=C.tend, soaps=C.soaps, baths=C.baths, contacts=under, pictures=pictures, movers=movers, placed=placed([*C.rooms, *C.closets]), materials=sorted({m.name for o in solid if o.type == "MESH" for m in o.data.materials if m}), missing=sorted(set(MISSING)), **clocks, **more)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "room.blend"), compress=True); export_glb(out / "room.glb", [o for o in solid if not o.get("unseen")]); (out / "room.json").write_text(json.dumps(cfg, indent=1, default=float))
    tris = sum(len(p.vertices) - 2 for o in solid if o.type == "MESH" for p in o.data.polygons)
    print(f"{id}: {len(solid)} objects, {tris} triangles, {len(C.lamps)} lamps, {len(C.switches)} switches, {len(C.seats)} seats, {len(C.opens)} things to open; not built yet: {', '.join(cfg['missing']) or 'nothing'}")


def rename(C, old, new):
    for q in C.opens:
        for p in q["parts"]:
            if p["object"] == old: p["object"] = new


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; main(args[0], "--standing" in args)
