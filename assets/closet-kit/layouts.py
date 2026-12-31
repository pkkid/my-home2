"""Writes the layout bodies to build/closets/<room>.json and checks them.  uv run -q --with shapely build/closets/layouts.py"""
import json, math, pathlib, sys
sys.path.insert(0, "pipeline"); import house
H = house.H; SHELF, ROD, FROM = 1.745, 1.645, 0.285
A = {i: json.load(open(f"assets/{i}/asset.json")) for i in open("build/closets/ids").read().split()}
BACK = dict(zip(("closet-foyer-left", "closet-foyer-right", "pantry", "closet-loft", "closet-bedroom-a", "closet-bedroom-b", "closet-office", "closet-primary-front", "closet-primary-back"), (90, 270, 90, 90, 180, 0, 270, 90, 90)))
bad = []; made = {}


def room(r, items):
    p = H["rooms"][r]["floor"]; z0 = H["levels"][H["rooms"][r]["level"]]["z"]; xs, ys = zip(*p); x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); T = BACK[r]; c, s = round(math.cos(math.radians(T))), round(math.sin(math.radians(T)))
    bx, by = {90: (x0, (y0 + y1) / 2), 270: (x1, (y0 + y1) / 2), 180: ((x0 + x1) / 2, y0), 0: ((x0 + x1) / 2, y1)}[T]; half = (y1 - y0 if T in (90, 270) else x1 - x0) / 2; deep = x1 - x0 if T in (90, 270) else y1 - y0; out = []
    for id, asset, u, v, h, turn, more in items:
        a = A[asset]; w, d, tall = a["size"]; R = (T + turn) % 360; at = lambda q, k: (bx + c * q + s * k, by + s * q - c * k)
        x, y = at(u, v); i = dict(id=f"{r}-{id}", asset=asset)
        if a["origin"] == "custom":
            lo, hi = a["bounds"]["min"], a["bounds"]["max"]; mx, my = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; cc, ss = math.cos(math.radians(R)), math.sin(math.radians(R)); i["position"] = [round(x + mx * cc - my * ss, 3), round(y + mx * ss + my * cc, 3), round(z0 + h + lo[2], 3)]; i["mount"] = [round(x, 3), round(y, 3), round(z0 + h, 3)]
        else: i["position"] = [round(x, 3), round(y, 3), round(z0 + h, 3)]
        i |= dict(rotation=R, size=a["size"], look=a["name"], seen="never seen open", basis="staging, chosen to fit")
        if "on" in more: i["on"] = f"{r}-{more['on']}"
        if "touches" in more: i["touches"] = [f"{r}-{t}" for t in more["touches"]]
        k = house.piece(i); q = k.bounds; lim = (x0, y0, x1, y1); poke = max(lim[0] - q[0], lim[1] - q[1], q[2] - lim[2], q[3] - lim[3]) if turn % 90 == 0 else max(lim[0] - q[0] - .01, lim[1] - q[1] - .01, q[2] - lim[2] - .01, q[3] - lim[3] - .01)
        if poke > 0.001: bad.append(f"{i['id']} sticks {poke * 1000:.0f} mm out of the closet")
        if i["position"][2] + tall > z0 + H["rooms"][r]["ceiling"]: bad.append(f"{i['id']} is higher than the ceiling")
        out.append(i)
    made[r] = dict(room=r, items=out)


def hung(shelf, row, along, turn=90): return [("shelf", shelf, 0, 0, 0, 0, {}), ("clothes", row, along, FROM, ROD, turn, dict(touches=["shelf"]))]
S = dict(on="shelf")
room("closet-foyer-left", hung("closet-rod-shelf-124", "clothes-row-foyer-left", 0.02) + [("hat", "hat-straw", 0.24, 0.172, SHELF, 0, {}), ("basket", "basket-woven", -0.22, 0.155, SHELF, 0, S), ("boots", "boots-pair", -0.17, 0.30, 0, 4, {}), ("sneakers", "sneakers-pair", 0.16, 0.31, 0, -5, {})])
room("closet-foyer-right", hung("closet-rod-shelf-124", "clothes-row-foyer-right", -0.05) + [("umbrella", "umbrella-black-folded", 0.28, FROM, ROD, 90, dict(touches=["shelf"])), ("tote", "tote-canvas", -0.622, 0.29, 1.36, 90, {}), ("box", "storage-box-lid-gray", -0.12, 0.15, SHELF, 1, S)])
P = dict(on="shelves", touches=["shelves"])
room("pantry", [("shelves", "pantry-shelves-white", 0, 0, 0, 0, {}), ("basket-wire", "basket-wire", -0.17, 0.215, 1.75, 2, P), ("cereal", "cereal-boxes", -0.122, 0.290, 1.41, 0, P), ("bottles", "bottles-oil-vinegar", 0.332, 0.33, 1.41, 0, P), ("jars", "jars-glass", -0.185, 0.300, 1.07, 0, P), ("spices", "spice-jars", 0.255, 0.33, 1.07, 2, P), ("pasta", "pasta-bags", 0.215, 0.310, 0.72, 0, P), ("cans", "cans-food", -0.225, 0.290, 0.72, 0, P), ("roots", "basket-woven-roots", -0.215, 0.235, 0.36, 0, P), ("basket", "basket-woven", 0.215, 0.235, 0.36, 0, P)])
room("closet-loft", [("shelves", "closet-shelves-white-46", 0, 0, 0, 0, {}), ("linens", "linens-folded-stack", 0.0, 0.235, 1.56, 0, P), ("towels-white", "towels-folded-stack-white", 0.004, 0.235, 1.18, 0, P), ("towels-beige", "towels-folded-stack-beige", -0.006, 0.235, 0.80, 0, P), ("towels-slate", "towels-folded-stack-slate", -0.105, 0.235, 0.42, 0, P), ("towels-slate-2", "towels-folded-stack-slate", 0.108, 0.232, 0.42, 0, P)])
room("closet-office", [("shelves", "closet-shelves-white-121", 0, 0, 0, 0, {})] + [(f"box-{k + 1}", *b, P) for k, b in enumerate([("storage-box-lid-gray", -0.36, 0.165, 1.60, 0), ("storage-box-lid-gray", 0.10, 0.17, 1.60, -1), ("storage-box-lid-tan", 0.30, 0.185, 1.20, 1), ("shoe-boxes-stack", -0.29, 0.15, 1.20, -2),
    ("box-carton-taped-small", -0.40, 0.17, 0.80, 2), ("storage-box-lid-gray", 0.0, 0.165, 0.80, 1), ("storage-box-lid-gray", 0.40, 0.165, 0.80, 0), ("storage-box-lid-tan", -0.34, 0.185, 0.40, 0), ("box-carton-taped-small", 0.26, 0.17, 0.40, -2)])] + [("carton-1", "box-carton-taped", -0.34, 0.20, 0, 1, {}), ("carton-2", "box-carton-taped", 0.12, 0.19, 0, -2, {})])
room("closet-primary-back", hung("closet-rod-shelf-94", "clothes-row-primary-back", 0.02) + [("sweaters", "sweaters-folded-stack", -0.12, 0.16, SHELF, 0, S), ("flats", "flats-pair", 0.03, 0.32, 0, 4, {})])
room("closet-primary-front", hung("closet-rod-shelf-123", "clothes-row-primary-front", 0.0) + [("box", "storage-box-lid-gray", 0.14, 0.152, SHELF, 0, S), ("loafers", "loafers-pair", -0.17, 0.32, 0, 3, {}), ("sneakers", "sneakers-pair", 0.13, 0.32, 0, -4, {})])
room("closet-bedroom-a", hung("closet-rod-shelf-112", "clothes-row-bedroom-a", -0.03) + [("games", "board-games-stack", 0.24, 0.158, SHELF, 0, {}), ("sneakers", "sneakers-kids-pair", 0.20, 0.33, 0, 6, {})])
room("closet-bedroom-b", hung("closet-rod-shelf-114", "clothes-row-bedroom-b", 0.05) + [("bag", "bag-sports-blue", -0.17, 0.30, 0, 0, {}), ("sneakers", "sneakers-kids-pair", 0.28, 0.33, 0, -5, {}), ("box", "storage-box-lid-gray", 0.25, 0.152, SHELF, 0, S)])
for r, l in made.items(): pathlib.Path(f"build/closets/{r}.json").write_text(json.dumps(l, indent=1) + "\n")
old = {r for r in house.LAYOUT}; assert not old & set(made), old & set(made)
before = set(house.check()[0]); house.LAYOUT.update(made); print("\n".join(bad + sorted(set(house.check()[0]) - before)) or "all nine layouts fit")
