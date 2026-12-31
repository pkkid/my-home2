#!/usr/bin/env python3
"""Reads house/house.json, house/lights.json, and house/layout/*.json, checks that they fit together, and draws the plan.
    uv run --with shapely pipeline/house.py check
    uv run --with shapely pipeline/house.py draw <out dir>        one SVG per level
Lengths are meters. Rooms are polygons of inner wall faces, so whatever is left between them is wall."""
import json, math, pathlib, re, sys
from shapely.geometry import LineString, Point, Polygon, box
from shapely.affinity import rotate, translate
from shapely.ops import unary_union

ROOT = pathlib.Path(__file__).resolve().parents[1]
H = json.loads((ROOT / "house/house.json").read_text())
LIGHTS = json.loads((ROOT / "house/lights.json").read_text())
LAYOUT = {p.stem: json.loads(p.read_text()) for p in sorted((ROOT / "house/layout").glob("*.json"))}
ROOMS, OPENINGS = H["rooms"], H["openings"]
shape = lambda r: Polygon(ROOMS[r]["floor"])
feet = lambda s: sum(float(p[:-1]) * (0.3048 if p[-1] == "'" else 0.0254) for p in s.replace("'", "' ").split())
NEXT = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}


def cut(o, reach=0.0):
    """The hole an opening makes, as a rectangle on the plan. Angled walls give their direction in degrees."""
    x, y = o["center"]; w, t = o["width"] / 2, o.get("depth", 0.2) / 2 + reach
    turn = o.get("angle", 90 if o["wall"] in ("left", "right") else 0)
    return rotate(box(x - w, y - t, x + w, y + t), turn, origin=(x, y))


def swept(o):
    """Floor a swinging door passes over."""
    if not o.get("swing"): return []
    out = []
    for s in o["swing"]:
        hx, hy = s["hinge"]; r = s["width"]; a, b = s["from"], s["to"]
        out.append(Polygon([(hx, hy)] + [(hx + r * math.cos(math.radians(a + (b - a) * k / 12)), hy + r * math.sin(math.radians(a + (b - a) * k / 12))) for k in range(13)]))
    return out


def piece(f):
    x, y = f["position"][:2]; w, d = f["size"][:2]
    return rotate(box(x - w / 2, y - d / 2, x + w / 2, y + d / 2), f.get("rotation", 0), origin=(x, y))


YARD = json.loads((ROOT / "house/yard.json").read_text())


def paved():
    """Everything outdoors that nothing may grow on: name and shape on the plan."""
    P = lambda o: Polygon(o["outline"] if isinstance(o, dict) else o).buffer(0); d = YARD["deck"]
    return {"the house": unary_union([Polygon(p).buffer(0) for p in H["levels"]["main"]["outline"]]), "the porch": unary_union([P(H["porch"][k]) for k in ("slab", "step")]), "the driveway": P(YARD["driveway"]), "the front walk": P(YARD["walkway"]), "the patio": P(YARD["patio"]),
            "the pool deck": P(YARD["pool_deck"]), "the pool": P(YARD["pool"]), "the road": P(YARD["road"]), "the deck stairs": box(d["stairs"]["x"][0], d["stairs"]["y"][0], d["stairs"]["x"][1], d["stairs"]["y"][1])}


def check_plants():
    """No plant or light on a stake may stand on something hard."""
    bad, hard = [], paved(); f = ROOT / "house/plants.json"; grown = json.loads(f.read_text()) if f.exists() else {}
    on = lambda s: [n for n, p in hard.items() if p.distance(s) < 0.04]
    for p in grown.get("garden", []) + grown.get("street", []):
        g = ROOT / "plants" / f"{p['plant']}.json"; bed = json.loads(g.read_text()).get("bed") if g.exists() else None; hit = [] if bed else on(Point(p["position"][:2]))
        if hit: bad.append(f"plant {p['id']} grows on {' and '.join(hit)}")
    for l in LIGHTS["lights"]:
        if re.match("path-light|driveway-light", l["id"]) and (hit := on(Point((l.get("mount") or l["position"])[:2]))): bad.append(f"light {l['id']} stands on {' and '.join(hit)}")
    return bad


def check():
    bad, notes = check_plants(), []
    for r, l in LAYOUT.items():      # pictures hang on their wall. on: the thing they hang on instead
        for a in l.get("art") or []:
            k = {"front": 1, "back": 1, "left": 0, "right": 0}.get(a.get("wall")); c = a.get("center")
            if r not in ROOMS or k is None or "on" in a: continue
            F = ROOMS[r]["floor"]; off = [abs(p[k] - c[k]) for p, q in zip(F, F[1:] + F[:1]) if abs(p[k] - q[k]) < 0.01 and min(p[1 - k], q[1 - k]) - 0.05 <= c[1 - k] <= max(p[1 - k], q[1 - k]) + 0.05]
            if not off or min(off) > 0.035: bad.append(f"{r}: {a['id']} hangs {min(off, default=9) * 100:.0f} cm from its wall")
    for r, s in ROOMS.items():
        p = shape(r)
        if not p.is_valid: bad.append(f"{r}: outline crosses itself"); continue
        if s.get("printed"):
            x0, y0, x1, y1 = s.get("printed_box", p.bounds); want = [feet(v) for v in s["printed"]]
            for name, got, w in (("depth", y1 - y0, want[0]), ("width", x1 - x0, want[1])):
                (bad if abs(got - w) > 0.16 and not s.get("why") else notes).append(f"{r}: {name} is {got:.2f}, the plan prints {w:.2f} ({(got - w) * 100:+.0f} cm)") if abs(got - w) > 0.03 else None
    names = list(ROOMS)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if ROOMS[a]["level"] != ROOMS[b]["level"]: continue
            pa, pb = shape(a), shape(b); over = pa.intersection(pb).area
            if over > 1e-4: bad.append(f"{a} and {b} overlap by {over:.2f} square meters")
            elif 1e-6 < pa.distance(pb) < 0.085: bad.append(f"only {pa.distance(pb) * 100:.0f} cm of wall between {a} and {b}")
    for o in OPENINGS:
        c = cut(o, 0.12); inside = [r for r in ROOMS if ROOMS[r]["level"] == o["level"] and c.intersection(shape(r)).area > 0.01]
        for r in o["rooms"]:
            if r in ROOMS and r not in inside and ROOMS[r]["level"] == o["level"]: bad.append(f"opening {o['id']} does not reach {r}")
        if set(inside) - set(o["rooms"]): bad.append(f"opening {o['id']} also cuts into {sorted(set(inside) - set(o['rooms']))}")
        if o["top"] <= o["bottom"]: bad.append(f"opening {o['id']} has no height")
        for q in OPENINGS:
            if q["id"] > o["id"] and q["level"] == o["level"] and cut(o).intersection(cut(q)).area > 1e-3 and min(o["top"], q["top"]) - max(o["bottom"], q["bottom"]) > 0.01: bad.append(f"openings {o['id']} and {q['id']} overlap")
    for s in H["stairs"]:
        rise = H["levels"][s["to"]]["z"] - H["levels"][s["from"]]["z"]
        if abs(rise - s["risers"] * s["rise"]) > 0.005: bad.append(f"stairs {s['id']}: {s['risers']} risers of {s['rise']} do not make {rise:.3f}")
    switched = {l for s in LIGHTS["switches"] for l in s["lights"]}; known = {l["id"] for l in LIGHTS["lights"]}
    bad += [f"switch names a light that does not exist: {l}" for l in switched - known]
    bad += [f"light {l['id']} has no switch and cannot be turned on at the lamp" for l in LIGHTS["lights"] if l["id"] not in switched and not l.get("at_lamp") and l["id"] not in LIGHTS["automatic"]]
    fans, fan_levers = {l["room"] for l in LIGHTS["lights"] if l["kind"] == "fan-light"}, {s["room"] for s in LIGHTS["switches"] for v in s["levers"] if v["runs"] == "fan"}
    bad += [f"{r}: the ceiling fan has no switch" for r in sorted(fans - fan_levers)] + [f"{r}: a switch runs a fan that does not exist" for r in sorted(fan_levers - fans)]
    for s in LIGHTS["switches"]:
        if s["room"] in ROOMS and shape(s["room"]).exterior.distance(Point(s["position"][:2])) > 0.003: bad.append(f"switch {s['id']} is {shape(s['room']).exterior.distance(Point(s['position'][:2])) * 100:.1f} cm away from its wall")
    bad += [f"{k} {l['id']} is in a room that does not exist: {l['room']}" for k in ("lights", "switches") for l in LIGHTS[k] if l["room"] not in ROOMS and l["room"] not in H["outside"]]
    for r, l in LAYOUT.items():
        if r not in ROOMS: continue
        room = shape(r); solid = [f for f in l["items"] if f.get("solid", True)]
        for f in solid:
            where = [f["in"]] if isinstance(f.get("in"), str) else f.get("in", [r])      # a few pieces stand in, or reach into, the space next door
            space = unary_union([shape(w) if w in ROOMS else cut(next(o for o in OPENINGS if o["id"] == w), 0.01) for w in where])
            out = piece(f).difference(space.buffer(0.03)).area
            if out > 0.01: bad.append(f"{r}: {f['id']} goes {out:.2f} square meters into a wall")
        ids = {f["id"]: f for f in l["items"]}
        for f in l["items"]:                       # what stands on or in another piece stays with it
            if "on" not in f: continue
            under = ids.get(f["on"])
            if not under: bad.append(f"{r}: {f['id']} stands on {f['on']}, which does not exist"); continue
            if not piece(under).buffer(0.005).contains(piece(f)) or low(f) < low(under) - 0.005: bad.append(f"{r}: {f['id']} sticks out of {f['on']}")
        for i, f in enumerate(solid):
            for g in solid[i + 1:]:
                if min(top(f), top(g)) - max(low(f), low(g)) > 0.02 and piece(f).buffer(-0.02).intersection(piece(g).buffer(-0.02)).area > 0.005 and g["id"] not in f.get("touches", []) and f["id"] not in g.get("touches", []): bad.append(f"{r}: {f['id']} and {g['id']} overlap")
            for o in OPENINGS:
                if r not in o["rooms"] or o.get("opens") == "no": continue
                for s in swept(o):
                    if low(f) - H["levels"][ROOMS[r]["level"]]["z"] < 2 and s.buffer(-0.03).intersection(piece(f)).area > 0.01: bad.append(f"{r}: {o['id']} swings into {f['id']}")
    return bad, notes


low = lambda f: f["position"][2]
top = lambda f: low(f) + f["size"][2]


def name_of(f):
    """A readable name for an item: its label, or its asset name turned around ("sofa-gray" is a gray sofa)."""
    return f.get("label") or re.sub(r"(\d)(in|gal|drawer|cushion|seat|tier|cup|way|door|pocket)\b", r"\1-\2", f["asset"].replace("-", " ")).capitalize().replace("Tv ", "TV ")


def fitted(text, b, avoid, scale):
    """Text broken into lines and put where it fits a box on the plan without crossing what is in the way, or None."""
    x0, y0, x1, y1 = b; w, h = (x1 - x0) * scale, (y1 - y0) * scale
    for size in (11, 10, 9, 8):
        for turned in ((False, True) if w >= h * 0.7 else (True, False)):
            bw, bh = (h, w) if turned else (w, h); lines = [""]
            for word in text.split():
                if lines[-1] and (len(lines[-1]) + 1 + len(word)) * size * 0.54 > bw - 4: lines.append(word)
                else: lines[-1] = (lines[-1] + " " + word).strip()
            tw, th = max(map(len, lines)) * size * 0.54, len(lines) * size * 1.1
            if tw > bw - 4 or th > bh - 2: continue
            if turned: tw, th = th, tw
            for i, j in sorted(((i, j) for i in range(-4, 5) for j in range(-4, 5)), key=lambda q: abs(q[0]) + abs(q[1])):
                x = (x0 + x1) / 2 + i / 8 * (w - tw - 4) / scale; y = (y0 + y1) / 2 + j / 8 * (h - th - 2) / scale
                spot = box(x - tw / 2 / scale, y - th / 2 / scale, x + tw / 2 / scale, y + th / 2 / scale)
                if spot.intersection(avoid).area < 1e-6: return size, turned, lines, x, y, spot
    return None


def stands(f, r):
    """True for things that stand on the floor, not flat ones, wall cabinets, or what hangs from the ceiling."""
    return f.get("solid", True) and f["position"][2] - H["levels"][ROOMS[r]["level"]]["z"] < 1.25


lamps = lambda r: [Point(l["position"][:2]).buffer(0.09) for l in LIGHTS["lights"] if l["room"] == r]


def quiet_spot(r, wide, high):
    """Where the room name covers the least furniture, close to the middle."""
    room = shape(r); busy = unary_union([piece(f) for f in LAYOUT.get(r, {}).get("items", []) if stands(f, r)] + [q for o in OPENINGS if r in o["rooms"] for q in swept(o)] + lamps(r));  x0, y0, x1, y1 = room.bounds; best = None
    for i in range(33):
        for j in range(33):
            x, y = x0 + (x1 - x0) * i / 32, y0 + (y1 - y0) * j / 32; b = box(x - wide / 2, y - high / 2, x + wide / 2, y + high / 2)
            cost = b.difference(room).area * 6 + b.intersection(busy).area * 3 + Point(x, y).distance(room.centroid) * 0.03
            if best is None or cost < best[0]: best = cost, x, y
    return best[1:]


def draw(level, scale=90):
    """The plan of one level, street at the bottom."""
    rooms = [r for r in ROOMS if ROOMS[r]["level"] in level]; shell = unary_union([Polygon(p) for l in level for p in H["levels"][l]["outline"]]); voids = [v for v in H["voids"] if v["level"] in level]
    x0, y0, x1, y1 = shell.buffer(0.35).bounds; X, Y = (lambda x: (x - x0) * scale), (lambda y: (y1 - y) * scale)
    def path(g):
        gs = getattr(g, "geoms", [g]); return " ".join("M" + "L".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in ring.coords) + "Z" for p in gs if p.geom_type == "Polygon" for ring in [p.exterior, *p.interiors])
    here = [o for o in OPENINGS if o["level"] in level]
    walls = shell.difference(unary_union([shape(r) for r in rooms] + [Polygon(v["floor"]) for v in voids] + [cut(o, 0.02) for o in here]))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {(x1 - x0) * scale:.0f} {(y1 - y0) * scale:.0f}" font-family="system-ui,sans-serif">',
         "<style>.r{fill:#fbfaf7}.v{fill:#e4e6e8}.w{fill:#33322f}.g{fill:#bcd9ea;stroke:#4b7f9f;stroke-width:1.5}.d{fill:none;stroke:#8a6a42;stroke-width:2}.x{fill:#fbfaf7;stroke:#8a6a42;stroke-width:2}.f{fill:#e9e2d4;stroke:#a79a80;stroke-width:1}.u{fill:none;stroke:#d5ccb8;stroke-dasharray:4 3}.l{fill:#ffcf5a;stroke:#b07d00}.s{fill:#c0392b}.h{fill:#d9d9d9;stroke:#888}.t{fill:#fff;stroke:#777}.k{fill:none;stroke:#222;stroke-width:3}text{fill:#222;text-anchor:middle}.n{font-size:19px;font-weight:650;paint-order:stroke;stroke:#fbfaf7;stroke-width:5px}.m{font-size:14px;paint-order:stroke;stroke:#fbfaf7;stroke-width:4px}.i{fill:#5e543f}</style>"]
    s += [f'<path class="r" data-room="{r}" d="{path(shape(r))}"/>' for r in rooms] + [f'<path class="v" d="{path(Polygon(v["floor"]))}"/>' for v in voids]
    for t in H["stairs"]:
        if t["to"] in level or t["from"] in level: s += [f'<path class="t" d="{path(Polygon(q))}"/>' for q in t["treads"]]
    for r in rooms:
        items = LAYOUT.get(r, {}).get("items", []); drawn = sorted((f for f in items if stands(f, r)), key=lambda f: -f["size"][0] * f["size"][1]); taken = lamps(r); words = []
        s += [f'<path class="f" d="{path(piece(f))}"><title>{name_of(f)}</title></path>' for f in drawn] + [f'<path class="u" d="{path(piece(f))}"><title>{name_of(f)}</title></path>' for f in items if not stands(f, r) and "on" not in f]
        for k, f in reversed(list(enumerate(drawn))):
            if f["size"][0] * f["size"][1] < 0.12: continue
            tilted = f.get("rotation", 0) % 90 > 12; b = piece(f).buffer(-0.28 * min(f["size"][:2])).bounds if tilted else piece(f).bounds
            text = fitted(name_of(f), b, unary_union([piece(q) for q in drawn[k + 1:]] + taken), scale)
            if not text: continue
            size, turned, lines, x, y, spot = text; taken.append(spot); cx, cy = X(x), Y(y)
            words.append(f'<text class="i" font-size="{size}"' + (f' transform="rotate(-90 {cx:.0f} {cy:.0f})"' if turned else "") + ">" + "".join(f'<tspan x="{cx:.0f}" y="{cy + size * (0.35 + 1.1 * (n - (len(lines) - 1) / 2)):.1f}">{l}</tspan>' for n, l in enumerate(lines)) + "</text>")
        s += words
    s += [f'<path class="w" fill-rule="evenodd" d="{path(walls)}"/>']
    for h in H["heaters"]:
        if h["level"] in level: s.append(f'<path class="h" d="{path(LineString([h["from"], h["to"]]).buffer(0.035, cap_style=2))}"/>')
    for q in H["railings"]:
        if "path" in q and q.get("level", "main") in level: s.append('<polyline class="k" points="' + " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in q["path"]) + '"/>')
    for o in here:
        if o["kind"] == "window": s.append(f'<path class="g" d="{path(cut(o, -0.06))}"/>')
        s += [f'<path class="d" d="{path(q)}"/>' for q in swept(o)]
        if "sliding" in o["kind"]: s.append(f'<path class="g" d="{path(cut(o, -0.07))}"/>')
        if "door" in o["kind"] and "sliding" not in o["kind"] and not o.get("swing"): s.append(f'<path class="x" d="{path(cut(o, -0.05))}"/>')
    for l in LIGHTS["lights"]:
        if l["room"] in rooms: s.append(f'<circle class="l" cx="{X(l["position"][0]):.0f}" cy="{Y(l["position"][1]):.0f}" r="7"><title>{l["id"]}</title></circle>')
    for l in LIGHTS["switches"]:
        if l["room"] in rooms: s.append(f'<circle class="s" cx="{X(l["position"][0]):.0f}" cy="{Y(l["position"][1]):.0f}" r="5"><title>{l["id"]}</title></circle>')
    for r in rooms:
        q = ROOMS[r].get("printed"); name = ROOMS[r].get("name", r)
        if not name: continue
        small = shape(r).area < 1.6; wide = (len(name) * (7 if small else 10.5)) / scale; x, y = quiet_spot(r, max(wide, 0 if small or not q else 0.95), 0.2 if small else 0.45)
        if small: s.append(f'<text class="i" font-size="11" x="{X(x):.0f}" y="{Y(y) + 4:.0f}">{name}</text>'); continue
        s.append(f'<text class="n" x="{X(x):.0f}" y="{Y(y) - (3 if q else -6):.0f}">{name}</text>' + (f'<text class="m" x="{X(x):.0f}" y="{Y(y) + 15:.0f}">{q[0]} x {q[1]}</text>' if q else ""))
    s += [f'<text class="i" font-size="13" x="{X(v["label"][0]):.0f}" y="{Y(v["label"][1]):.0f}">{v["name"]}</text>' for v in voids]
    return "\n".join(s + ["</svg>"]).replace("'", "&#39;")


def draw_yard(scale=14):
    """House, deck, pool, beds, and plants from above, street at the bottom."""
    x0, x1, y0, y1 = YARD["site"]; X, Y = (lambda x: (x - x0) * scale), (lambda y: (y1 - y) * scale)
    def shape_of(points, look, title=""): return f'<path d="M' + "L".join(f"{X(x):.0f},{Y(y):.0f}" for x, y in points) + f'Z" {look}>' + (f"<title>{title}</title>" if title else "") + "</path>"
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {(x1 - x0) * scale:.0f} {(y1 - y0) * scale:.0f}"><rect width="100%" height="100%" fill="#d3e2bd"/>', shape_of([(x0, y1), *YARD["woods_edge"], (x1, y1)], 'fill="#9db184"')]
    s += [shape_of(b["outline"], 'fill="#a98d70"', b["id"]) for b in YARD["beds"]] + [shape_of(YARD[k]["outline"], f'fill="{c}"', k) for k, c in (("road", "#b9b2ae"), ("driveway", "#8d9095"), ("walkway", "#c79a8c"), ("pool_deck", "#cfcac2"), ("patio", "#c8ab93"), ("pool", "#8fd0de"))]
    s += [shape_of(YARD["deck"][k], 'fill="#a3a9af" fill-opacity=".7" stroke="#70757a"') for k in ("main", "landing")] + [shape_of(p, 'fill="#fbfaf7" stroke="#33322f" stroke-width="2"') for p in H["levels"]["main"]["outline"]] + [shape_of(p, 'fill="none" stroke="#33322f" stroke-dasharray="6 4"') for p in H["levels"]["upper"]["outline"]]
    s += ['<polyline fill="none" stroke="#111" stroke-width="2" points="' + " ".join(f"{X(x):.0f},{Y(y):.0f}" for x, y in r) + '"/>' for r in YARD["fence"]["runs"]]
    s += [shape_of(list(piece(f).exterior.coords)[:-1], 'fill="#e9e2d4" stroke="#6b6049"', name_of(f)) for r in H["outside"] for f in LAYOUT.get(r, {}).get("items", [])]
    f = ROOT / "house/plants.json"; s += [f'<circle cx="{X(p["position"][0]):.0f}" cy="{Y(p["position"][1]):.0f}" r="5" fill="#47693a"><title>{p["id"]}</title></circle>' for p in (json.loads(f.read_text()) if f.exists() else {}).get("garden", [])]
    return "\n".join(s + ["</svg>"])


if __name__ == "__main__":
    if sys.argv[1] == "check":
        bad, notes = check()
        print("\n".join(["note  " + n for n in notes] + ["WRONG " + b for b in bad] + [f"{len(ROOMS)} rooms, {len(OPENINGS)} openings, {len(LIGHTS['lights'])} lights, {len(LIGHTS['switches'])} switches, {sum(len(l['items']) for l in LAYOUT.values())} placed items, {len(bad)} problems"]))
        sys.exit(bool(bad))
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    for name, level in H["plans"].items(): (out / f"{name}.svg").write_text(draw(level))
    (out / "yard.svg").write_text(draw_yard())
