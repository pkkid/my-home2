"""The outside of the house: its walls, roofs, porch, driveway, walk, and deck. The yard and the woods are still plain, until the plants are made.

outkit.py     sheets of siding, bricks, and shingles that keep to the measured walls and roofs
outwalls.py   siding, brick, boards, casings, shutters, foundation, chimney
outroof.py    shingles, edges, soffits, gutters, flashing, porch
outground.py  driveway, walk, slab, stones, gravel
outdeck.py    deck, railing, gazebo
outyard.py    beds, the cut edge of the lawn"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import outdeck, outground, outroof, outwalls, outyard
from bl.house import *
from bl.plants import cards, lawn_map, place

GROWN = json.loads((ROOT / "house/plants.json").read_text()); PLANTS = [{k: v for k, v in p.items() if k != "id"} for k, l in GROWN.items() if k != "note" for p in l]      # what grows where
YARD = json.loads((ROOT / "house/layout/backyard.json").read_text())["plan"]
# The shed's light ends in the middle of its closed doors, so that they are lit from both sides.
HUT = [[-12.95, 13.03], [-10.0, 13.03], [-10.0, 16.59], [-12.95, 16.59]]                      # inside the shed
ZONES = {"outside": dict(eye=[-2.6, 15.5, 1.8], eyes=[[-2.6, 15.5, 1.8], [-0.5, -8.0, 1.5], [12.5, 4.5, 1.4], [-11.5, 4.0, 1.2]], probes=dict(min=[-38, -35, 0.1], max=[46, 34, 9], count=[43, 35, 5]), chunk="outside"),
         "shed": dict(indoor=True, airy=0.35, floors=[dict(plan=HUT, low=-0.36, high=2.9)], eye=[-11.0, 15.0, 1.1], bounds=[[-12.98, 13.0, -0.36], [-9.934, 16.62, 3.1]], probes=dict(min=[-12.8, 13.2, -0.2], max=[-10.3, 16.4, 1.75], count=[7, 8, 5]), chunk="outside")}
FINE = ("shed-roof", "shed-vents", "shed-base-gravel", "shed-base-stones", "tool-rail")         # thousands of small pieces, too many for a light map
INDOORS = ("shed-shelf", "shed-mower", "shed-pots", "shed-watering-can", "shed-ladder", "shed-ladder-hooks", "shed-pressure-washer", "shed-log-shelf", "shed-log-book")                       # of what the shed has, all else is seen from the yard
BACKING = {"outside": outwalls.TRIM, "roof": outwalls.TRIM}                       # the measured house itself, just behind everything, so no light gets in
LAWN = [-49, -36, 56, 34]                                            # where real blades grow: as far as visitors come, and the 12 m after that where blades still show
GROUND = {"lawn": "ground-lawn", "woods": "soil-mulch"}      # wood chips come with the border of the play area


def coarse(o, k=0.6):
    """Gives a large plain surface fewer texels in the light map, so that the house and the deck get more."""
    if o: unroll(o.data, [tuple(v.co * k) for v in o.data.vertices])


def extras(C):
    both = lambda k: np.concatenate([faces(k, "outside"), faces(k, "")])      # "" is the house itself
    for k, m in BACKING.items(): mesh_of(f"back-{k}", faces(k, ""), m, role="dynamic")
    outwalls.build(); outroof.build(); outground.build(); outdeck.build(); outyard.build(coarse)
    for k, m in GROUND.items():
        t = both(k); c = t.mean(1); near = (c[:, 1] > -16.4) & (c[:, 1] < 34) & (np.abs(c[:, 0]) < 19)
        o = mesh_of(f"ground-{k}", t[near], m, atlas="outside"); coarse(o); street = (c[:, 1] < -23.6) | (np.abs(c[:, 0]) > 30); mesh_of(f"far-{k}", t[~near & ~street], m, role="dynamic")      # past that, the lawns of assets/street-lawns
    for p in C.items:
        if p.room == "shed" and p.id not in INDOORS and not p.id.startswith("shed-corn"):
            for n, o in p.objects.items():
                o["zone"] = "outside"; o.pop("soft", None)      # the layout lets things overlap here, but visitors and the mower stand on it
                if n in FINE or p.id.startswith("shed-shutter"): o["role"] = "dynamic"; o.pop("atlas", None)
                if o.get("role") == "dynamic": o["both"] = True
        if p.room == "street":                                     # everything across the road takes its light from the probes
            for n, o in p.objects.items():
                if n.startswith("night-window"): o["lamp"] = "street-windows"; C.lamps["street-windows"] = dict(room="street", lumens=270, color="#ffa648", on_at=["night"], unbaked=True)
                else: o["role"] = "dynamic"
                o.pop("atlas", None)
    C.mower = mower(next(p for p in C.items if p.id == "shed-mower"))
    C.ladder = ladder(next(p for p in C.items if p.id == "shed-ladder"))
    C.corn = corn([p for p in C.items if p.id.startswith("shed-corn")])
    for p in C.items:
        if p.id in ("passing-car", "garbage-truck", "doorbell"): apart(p)
    for e in C.opens:
        if e["id"].startswith("shed-door"): e.update(door="shed-doors", outdoors=True)


def mower(p):
    """The mower drives (web/src/engine/mower.ts), so it has no baked light and leaves no baked shadow. What never moves by itself becomes one object."""
    o = p.objects; free = {n for n in o if re.search("wheel|knuckle|deck|lever", n)}; still = [q for n, q in o.items() if n not in free and q.get("role") != "glass"]
    for q in o.values(): q["use"] = q["unbaked"] = True; q["role"] = "glass" if q.get("role") == "glass" else "dynamic"; q.pop("atlas", None)
    body = join("mower-all", still); name = f"{p.id}/body"; body.name = name; body["item"] = p.id; body["part"] = "body"; body["use"] = body["unbaked"] = True; body["role"] = "dynamic"; body["zone"] = "shed"
    p.objects = {"body": body, **{n: q for n, q in o.items() if q not in still}}; p.spec = {**p.spec, "moving": [], "seats": []}; raw = json.loads((ROOT / "assets" / p.asset / "asset.json").read_text())
    return dict(item=p.id, chunk="outside", at=[round(v, 4) for v in p.matrix.translation], turn=p.item["rotation"], seat=[*raw["seats"][0]["position"][:2], raw["seats"][0]["eye"]], cup=raw["cup_holder"]["position"],
                parts={n: q.name for n, q in p.objects.items()}, moving={m["object"]: dict(axis=m["axis"], travel=m["travel"]) for m in raw["moving"] if m["object"] in p.objects})


def apart(p):
    """What the web app moves by itself (web/src/engine/car.ts and doorbell.ts), so it has no baked light and leaves no baked shadow."""
    for q in p.objects.values(): q["use"] = q["unbaked"] = True; q["role"] = "glass" if q.get("role") == "glass" else "dynamic"; q["zone"] = "outside"; q.pop("atlas", None)
    p.spec = {**p.spec, "moving": []}


def ladder(p):
    """The ladder is carried around (web/src/engine/ladder.ts), so it has no baked light and leaves no baked shadow. Also where it can lean, and how the roofs slope."""
    for q in p.objects.values(): q["use"] = q["unbaked"] = True; q["role"] = "dynamic"; q.pop("atlas", None)
    raw = json.loads((ROOT / "assets" / p.asset / "asset.json").read_text()); p.spec = {**p.spec, "moving": []}; roofs, eaves = slopes()
    sides = lambda i: i["size"][1::-1] if i["rotation"] % 180 else i["size"][:2]; beds = [[round(i["position"][k % 2] + (-1 if k < 2 else 1) * sides(i)[k % 2] / 2, 3) for k in range(4)] for i in LAYOUT["backyard"]["items"] if i["asset"].startswith("raised-bed")]
    return dict(item=p.id, chunk="outside", at=[round(v, 4) for v in p.matrix.translation], turn=p.item["rotation"], roll=p.item["roll"], parts=dict(base=p.objects["ladder-base"].name, fly=p.objects["ladder-fly"].name),
                long=2.70, travel=raw["moving"][0]["travel"], rungs={k: v for k, v in raw["rungs"].items() if k != "note"}, eaves=eaves, roofs=roofs, beds=beds)


def corn(all):
    """Cornhole (web/src/engine/corn.ts): the boards and bags are carried out to the lawn, so they have no baked light either. Where it is played: COURT in web/server/bags.ts."""
    for p in all:
        for q in p.objects.values(): q["use"] = q["unbaked"] = True; q["role"] = "dynamic"; q.pop("atlas", None)
        p.spec = {**p.spec, "moving": []}
    at = lambda p: dict(item=p.id, at=[round(v, 4) for v in p.matrix.translation], turn=p.item["rotation"], roll=p.item.get("roll", 0), parts=[q.name for q in p.objects.values()]); pick = lambda w: [at(p) for p in all if w in p.id]
    legs = json.loads((ROOT / "assets/cornhole-board/asset.json").read_text())["moving"][0]
    return dict(chunk="outside", boards=pick("board"), bags=pick("bag-red") + pick("bag-navy"), crate=pick("crate")[0], legs=dict(object="legs", travel=legs["travel"]))


def slopes():
    """The slopes of all roofs, and the eaves that are low enough for the ladder. Everything from the measured house."""
    H = json.loads((ROOT / "house/house.json").read_text()); R = {r["id"]: r for r in H["roofs"]}; roofs, eaves = [], []
    def slope(name, x, y, a, b):
        """a, b: (place along the slope, height) of its upper and lower edge. The one of x and y that is None runs down the slope."""
        k = (a[1] - b[1]) / (a[0] - b[0]); lo, hi = sorted((a[0], b[0])); roofs.append(dict(id=name, plan=[x[0], lo, x[1], hi] if y is None else [lo, y[0], hi, y[1]], at=[0, a[0], a[1] + 0.04] if y is None else [a[0], 0, a[1] + 0.04], fall=[0, round(k, 4)] if y is None else [round(k, 4), 0]))
    def eave(name, a, b, z, out): eaves.append({"id": name, "from": a, "to": b, "z": z, "out": out})
    yz = lambda e: (e["y"], e["z"]); m, l, r, s, g, n, p = (R[k] for k in ("main-front", "main-rear-long", "main-rear-right", "rear-shed", "garage", "nook", "porch")); top = yz(m["ridge"])
    slope("main-front", m["ridge"]["x"], None, top, yz(m["eave"])); slope("main-rear-long", [-5.75, 0.4], None, top, yz(l["eave"])); slope("main-rear-right", [0.4, 6.95], None, top, yz(r["eave"])); slope("shower", [5.2, 6.95], None, yz(r["eave"]), (7.75, 4.80)); slope("rear-shed", [0.4, 6.95], None, yz(s["top"]), yz(s["eave"]))
    for k, w in enumerate(("front", "back")): slope(f"garage-{w}", g["ridge"]["x"], None, yz(g["ridge"]), yz(g["eaves"][k])); slope(f"nook-{w}", n["ridge"]["x"], None, yz(n["ridge"]), yz(n["eaves"][k])); eave(f"garage-{w}", [-8.3, g["eaves"][k]["y"]], [-5.75, g["eaves"][k]["y"]], g["eaves"][k]["z"], [0, 2 * k - 1]); eave(f"nook-{w}", [7.0, n["eaves"][k]["y"]], [9.55, n["eaves"][k]["y"]], n["eaves"][k]["z"], [0, 2 * k - 1])
    eave("living", [-5.75, l["eave"]["y"]], [0.3, l["eave"]["y"]], l["eave"]["z"], [0, 1]); eave("back", [0.9, s["eave"]["y"]], [6.95, s["eave"]["y"]], s["eave"]["z"], [0, 1])
    y = sorted(p["ridge"]["y"])
    for k, w in enumerate(("left", "right")): slope(f"porch-{w}", None, y, (p["ridge"]["x"], p["ridge"]["z"]), (p["eaves"][k]["x"], p["eaves"][k]["z"])); eave(f"porch-{w}", [p["eaves"][k]["x"], y[0]], [p["eaves"][k]["x"], y[1]], p["eaves"][k]["z"], [2 * k - 1, 0])
    S = LAYOUT["shed"]; h = S["heights"]; xs, ys = zip(*S["outline"]); mid = (min(xs) + max(xs)) / 2; door = max(q[1] for q in S["ramp"]["outline"]) + 0.1
    for k, x in enumerate((min(xs) - 0.2, max(xs) + 0.2)): w = ("left", "right")[k]; slope(f"shed-{w}", None, [min(ys) - 0.2, max(ys) + 0.2], (mid, h["ridge"]), (x, h["eave"])); eave(f"shed-{w}", [x, door if k else min(ys) - 0.2], [x, max(ys) + 0.2], h["eave"], [2 * k - 1, 0])      # not in front of the doors
    return roofs, eaves


def stops():
    """What stops visitors although it cannot be seen: how far the yard goes, tree trunks, and the steps up to the deck, all from the plain house."""
    limit = [p[:2] for p in PLAIN["edge"][:-1]]; near = [t for t in PLAIN["trees"] if min(math.dist(t["at"][:2], p) for p in limit) < 30]
    trunks = [[*t["at"], round(t["trunk"] / 2 if t["height"] > 4 else t["crown"] * 0.3, 3)] for t in near]
    return dict(own=YARD["own"], out=YARD["shed_front"], edge=limit, trunks=trunks, beds=[[p[:2] for p in b] for b in PLAIN["beds"]], steps=[round(float(v), 3) for v in faces("none", "outside").reshape(-1)])


def finish(C):
    """Plants come last: they are not part of the exported shapes."""
    # Like the doors of the house, the shed doors belong to their room, so that their backs take its light. Only here, because the walls around them are cut by it.
    for o in bpy.data.objects:
        if o.name.startswith("shed-door"): o["zone"] = "shed"
    lawn_map(ROOT / "build/house", LAWN); W = json.loads((ROOT / "build/plants/woods.json").read_text())       # from pipeline/woods.py
    plants = PLANTS + [{k: v for k, v in p.items() if k != "id"} for p in W["trees"] + W["plants"]]; place(plants)
    for w in W["cards"]: cards(w, (-2.6, 9))
    return dict(woods=W["cards"], plants=plants, stops=stops(), mower=C.mower, ladder=C.ladder, corn=C.corn)
