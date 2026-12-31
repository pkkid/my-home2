"""Plain shapes for furniture, made of a few boxes at the real size, for the blockout.
A form is a list of (x, y, z, width, depth, height, tone): x and y are the middle of the box, z its underside,
in the item's own space, where the front faces -y. Also says where people sit and which parts open."""
import re


def legs(w, d, h, t=0.05): return [(sx * (w - t) / 2, sy * (d - t) / 2, 0, t, t, h, "wood") for sx in (-1, 1) for sy in (-1, 1)]
def table(w, d, h, top=0.045): return [(0, 0, h - top, w, d, top, "wood")] + legs(w * 0.94, d * 0.92, h - top, 0.06)
def shell(w, d, h, t=0.03, tone="wood", z=0.0): return [(-(w - t) / 2, 0, z, t, d, h, tone), ((w - t) / 2, 0, z, t, d, h, tone), (0, 0, z, w, d, t, tone), (0, 0, z + h - t, w, d, t, tone), (0, (d - 0.02) / 2, z, w, 0.02, h, tone)]


def chair(w, d, h, seat=0.46): return [(0, 0, seat - 0.05, w, d, 0.05, "seat"), (0, d / 2 - 0.02, seat, w, 0.04, h - seat, "wood")] + legs(w, d, seat - 0.05, 0.04)
def desk_chair(w, d, h, seat=0.48): return [(0, 0, seat - 0.09, w * 0.8, d * 0.8, 0.09, "seat"), (0, d * 0.36, seat + 0.05, w * 0.72, 0.08, h - seat - 0.05, "seat"), (0, 0, 0.08, 0.07, 0.07, seat - 0.16, "dark"), (0, 0, 0.02, w * 0.9, 0.07, 0.05, "dark"), (0, 0, 0.02, 0.07, d * 0.9, 0.05, "dark"), (-w * 0.42, 0, seat + 0.17, 0.06, d * 0.45, 0.04, "dark"), (w * 0.42, 0, seat + 0.17, 0.06, d * 0.45, 0.04, "dark")]


def sofa(w, d, h, seat=0.45, arm=0.18, back=0.24, tone="soft"):
    return [(0, 0, 0.06, w, d, seat - 0.2, tone), (0, -back / 2, seat - 0.14, w - 2 * arm, d - back, 0.14, "seat"), (0, d / 2 - back / 2, seat - 0.14, w - 2 * arm, back, h - seat + 0.14, tone)] + \
           [(s * (w - arm) / 2, 0, seat - 0.14, arm, d, 0.31, tone) for s in (-1, 1)]


def cubes(w, d, h, cols, rows, t=0.03):
    return shell(w, d, h, t, "dark") + [(-w / 2 + w * i / cols, 0, t, t * 0.7, d, h - 2 * t, "dark") for i in range(1, cols)] + [(0, 0, h * j / rows, w - 2 * t, d, t * 0.7, "dark") for j in range(1, rows)]


def cube_shelf(a, w, d, h):
    """An open cube unit. "4door" closes the top two rows, "4drawer" puts two drawers in each cube of the third."""
    c, r = map(int, re.search(r"(\d)x(\d)", a).groups()); out = cubes(w, d, h, c, r); cw, ch = w / c, h / r; y = -d / 2 + 0.012
    fronts = [(i, h - ch * (j + 1), ch) for j in range(2) for i in range(c)] if "door" in a else []
    if "drawer" in a: fronts += [(i, h - ch * 3 + ch * k / 2, ch / 2) for k in range(2) for i in range(c)]
    for i, z, q in fronts: x = -w / 2 + cw * (i + 0.5); out += [(x, y, z + 0.014, cw - 0.034, 0.018, q - 0.02, "dark"), (x + (0 if q < ch else (cw / 2 - 0.05) * (1 if i % 2 == 0 else -1)), y - 0.018, z + q / 2, 0.018, 0.018, 0.018, "steel")]
    return out


def books(w, d, h, thick, tones=("cloth", "wood", "red", "soft", "white", "green", "seat", "soft", "white", "wood")):
    """A row of books: spines of uneven height in mixed tones. The mix is always the same for the same size."""
    n = max(3, round(w / thick)); t = w / n
    return [(-w / 2 + t * (i + 0.5), 0.012 * (i * 5 % 3) / 2, 0, t * 0.94, d - 0.012, h * (1 - 0.2 * (i * 7 % 5) / 4), tones[i * 3 % len(tones)]) for i in range(n)]


def shelf_things(a, w, d, h):
    """What stands on shelves, or None."""
    if a.startswith("books-upright"): return books(w, d, h, 0.021 if "series" in a else 0.014 if "thin" in a else 0.022, ("white", "soft", "white", "red") if "series" in a else ("cloth", "wood", "red", "soft", "white", "green", "seat", "soft", "white", "wood"))
    if a.startswith("books-flat"): return [(0.008 * (i % 2), 0, h * i / 4, w - 0.03 * (i % 3), d, h / 4 * 0.94, ("wood", "red", "soft", "white")[i]) for i in range(4)]
    if a.startswith("fabric-box"): return [(0, 0.006, 0, w, d - 0.012, h, "white"), (0, -d / 2 + 0.006, h - 0.06, w, 0.012, 0.06, "white")]
    if a.startswith("fabric-folded"): return [(0, 0, h * i / 3, w - 0.02 * i, d, h / 3 * 0.92, ("soft", "white", "green")[i]) for i in range(3)]
    if a.startswith("picture-frame-tabletop"): e = 0.045 if "white" in a else 0.015; return [(0, 0.004, 0, w, d - 0.008, h, "white" if "white" in a else "dark"), (0, -d / 2 + 0.004, e, w - 2 * e, 0.008, h - 2 * e, "art")]
    if a.startswith("box-drawers-bamboo"): return [(0, 0.008, 0, w, d - 0.016, h, "white")] + [(0, -d / 2 + 0.008, h * i / 4 + 0.008, w - 0.02, 0.016, h / 4 - 0.016, "wood") for i in range(4)]
    if a.startswith("box-drawers-gray"): return [(0, 0.005, 0, w, d - 0.01, h, "dark")] + [(0, -d / 2 + 0.005, h * i / 3 + 0.008, w - 0.02, 0.01, h / 3 - 0.016, "steel") for i in range(3)]
    if a.startswith("tray"): return [(0, 0, 0, w, d, 0.01, "white")] + [(s * (w - 0.008) / 2, 0, 0, 0.008, d, h, "white") for s in (-1, 1)] + [(0, s * (d - 0.008) / 2, 0, w, 0.008, h, "white") for s in (-1, 1)]
    if a.startswith("figurine"): return [(0, 0, 0, w, d, h * 0.6, "green"), (0, 0, h * 0.6, w * 0.55, d * 0.6, h * 0.4, "seat")]
    if a.startswith("brick-built"): t = "red" if "red" in a else "seat"; return [(0, 0, 0, w, d, h * 0.45, t), (0, 0, h * 0.45, w * 0.7, d * 0.8, h * 0.3, t)] + [(s * w * 0.24, 0, h * 0.75, w * 0.16, d * 0.3, h * 0.25, t) for s in (-1, 1)]
    if a.startswith("desk-holder"): return [(0, 0, 0, w, d, h * 0.25, "green"), (0, d * 0.3, 0, w, d * 0.4, h, "green")]
    if re.match("pencil-jar|ball-white", a): return [(0, 0, 0, w, d, h * (0.55 if "jar" in a else 1), "white")] + ([(w * x, d * y, h * 0.5, 0.008, 0.008, h * q, t) for x, y, q, t in ((-0.25, 0.1, 0.5, "red"), (0.05, -0.2, 0.42, "green"), (0.25, 0.15, 0.47, "seat"))] if "jar" in a else [])


def form(asset, size):
    """(boxes, seats, parts that open). A seat is (x, y, eye height, lying down)."""
    w, d, h = size; a = asset; box = lambda tone: [(0, 0, 0, w, d, h, tone)]; sit = lambda seat, x=0.0, y=0.0: (x, y, seat + 0.74, False)
    if shelf_things(a, w, d, h): return shelf_things(a, w, d, h), [], []
    if a.startswith("mower-ride-on"):      # hood, seat on the fender deck, steering wheel, cutting deck, small wheels in front and big ones behind
        r, f = 0.5, 0.38; return [(0, -d * 0.27, 0.3, 0.5, d * 0.42, 0.42, "red"), (0, d * 0.28, 0.42, w * 0.82, d * 0.36, 0.14, "red"), (0, d * 0.02, 0.28, 0.6, d * 0.24, 0.06, "dark"), (0, d * 0.27, 0.56, 0.46, 0.44, 0.1, "dark"), (0, d * 0.4, 0.62, 0.46, 0.08, h - 0.62, "dark"), (0, -d * 0.04, 0.6, 0.05, 0.05, 0.3, "dark"), (0, -d * 0.03, 0.9, 0.36, 0.34, 0.03, "dark"), (0, 0, 0.1, w, d * 0.34, 0.16, "red")] + \
               [(s * (w * 0.41 - 0.1), d / 2 - r / 2, 0, 0.22, r, r, "dark") for s in (-1, 1)] + [(s * (w * 0.36 - 0.05), -d / 2 + f / 2, 0, 0.15, f, f, "dark") for s in (-1, 1)], [], []
    if a.startswith("tool-wall"):          # a rail with long tools on it, and a low shelf with pots and a watering can
        tools = [(-0.42, "rake"), (-0.2, "shovel"), (0.02, "broom")]; return [(0, d / 2 - 0.015, h - 0.2, w, 0.03, 0.09, "wood"), (0, 0, 0.42, w, d, 0.03, "wood")] + [(s * (w / 2 - 0.02), 0, 0, 0.04, d, 0.42, "wood") for s in (-1, 1)] + \
               [(x, d / 2 - 0.05, 0.47, 0.03, 0.03, h - 0.47, "tan") for x, _ in tools] + [(x, d / 2 - 0.05, h - 0.02 - (0.24 if k == "shovel" else 0.06), 0.2 if k == "shovel" else 0.3, 0.035, 0.24 if k == "shovel" else 0.06, "steel") for x, k in tools] + \
               [(x, -0.05, 0.45, 0.17, 0.17, 0.15, "pot") for x in (0.22, 0.42)] + [(-0.3, -0.07, 0.45, 0.24, 0.17, 0.2, "green"), (0.1, 0, 0, 0.3, 0.26, 0.24, "pot")], [], []
    if re.search("piano-bench", a): return [(0, 0, h - 0.08, w, d, 0.08, "seat")] + legs(w, d, h - 0.08), [(0, 0, h + 0.74, "back")], []
    if re.search("chaise", a): return [(0, -d * 0.13, 0.17, w, d * 0.74, 0.24, "soft"), (0, d / 2 - 0.3, 0.3, w, 0.22, 0.3, "soft"), (0, d / 2 - 0.13, 0.56, w, 0.24, h - 0.56, "soft")], [(0, d / 2 - 0.5, 1.08, False)], []
    if re.search("massage-chair", a): return [(0, -0.1, 0.05, w, d - 0.2, 0.4, "dark"), (0, d / 2 - 0.25, 0.45, w * 0.8, 0.4, h - 0.45, "dark"), (-w / 2 + 0.08, 0.1, 0.45, 0.16, 0.8, 0.22, "dark"), (w / 2 - 0.08, 0.1, 0.45, 0.16, 0.8, 0.22, "dark")], [(0, 0.12, 1.14, False)], []
    if re.search("lounge-chair", a): return [(0, 0, 0.3, w, d * 0.8, 0.06, "seat"), (0, d / 2 - 0.05, 0.36, w, 0.06, h - 0.36, "seat")] + legs(w, d, 0.3, 0.04), [sit(0.34)], []
    if re.search("bean-bag", a): return [(0, 0, 0, w, d, 0.34, "soft"), (0, d / 2 - 0.15, 0.34, w * 0.9, 0.3, h - 0.34, "soft")], [sit(0.28, 0, -0.08)], []
    if re.search("office-chair|gaming-chair", a): return desk_chair(w, d, h), [sit(0.48)], []
    if re.search("bar-stool", a): return [(0, 0, h - 0.05, w, d, 0.05, "seat")] + legs(w, d, h - 0.05, 0.04), [sit(h - 0.02)], []
    if re.search("stool", a): return [(0, 0, h - 0.04, w, d, 0.04, "seat")] + legs(w, d, h - 0.04, 0.04), [sit(h - 0.02)], []
    if re.search("bench", a) and "work" not in a: return [(0, 0, h - 0.12, w, d, 0.12, "seat")] + legs(w, d, h - 0.12), [sit(h, x) for x in (-w / 4, w / 4)], []
    if re.search("sofa|settee|armchair", a):
        n = 3 if "3seat" in a else 2 if re.search("2cushion|settee", a) else 1; thin = re.search("settee|armchair", a); arm = 0.07 if thin else 0.18
        return sofa(w, d, h, 0.43, arm, 0.12 if thin else 0.24, "wood" if thin else "soft"), [sit(0.42, (w - 2 * arm) * ((i + 0.5) / n - 0.5), -0.05) for i in range(n)], []
    if re.search("chair", a): return chair(w, d, h), [sit(0.46)], []
    if re.search("mattress", a): return box("soft"), [(x, d / 2 - 0.42, h + 0.42, True) for x in (-w / 4, w / 4)], []
    if re.search("^bed-queen", a): return [(0, 0, 0.1, w, d, 0.22, "wood"), (0, -0.05, 0.32, w * 0.96, d - 0.14, 0.26, "soft"), (0, d / 2 - 0.04, 0, w, 0.08, h, "wood")] + legs(w, d, 0.1, 0.08), [(x, d / 2 - 0.52, 0.82, True) for x in (-w / 4, w / 4)], []
    if re.search("saw|work-table|desk|table", a) and "mat" not in a and "pit" not in a: return (table(w, d, h) if h > 0.3 else box("wood")) + ([(0, 0, 0.12, w * 0.9, d * 0.85, 0.03, "wood")] if "coffee" in a or "2tier" in a else []), [], []
    if a.startswith("piano-upright"): return [(0, 0.13, 0, w, d - 0.26, h, "dark"), (0, -d / 2 + 0.17, 0.6, w, 0.34, 0.13, "dark"), (-w / 2 + 0.05, -d / 2 + 0.17, 0, 0.08, 0.1, 0.6, "dark"), (w / 2 - 0.05, -d / 2 + 0.17, 0, 0.08, 0.1, 0.6, "dark")], [], []
    if a.startswith("cube-shelf"): return cube_shelf(a, w, d, h), [], []
    if re.search("ladder-shelf|shelf-pine|plant-shelf", a): n = 5 if h > 1.2 else 3; return [(0, 0, h * (i + 0.4) / n, w, d, 0.025, "wood") for i in range(n)] + legs(w, d, h, 0.03), [], []
    if a.startswith("toilet"): return [(0, -0.1, 0, w * 0.55, d * 0.6, 0.3, "white"), (0, -0.1, 0.3, w * 0.86, d * 0.68, 0.13, "white"), (0, d / 2 - 0.1, 0.36, w, 0.2, h - 0.36, "white")], [], []
    if a.startswith("tub-alcove"): t = 0.08; return [(0, 0, 0, w, d, 0.1, "white"), (0, -d / 2 + t / 2, 0, w, t, h, "white"), (0, d / 2 - t / 2, 0, w, t, h, "white"), (-w / 2 + t / 2, 0, 0, t, d, h, "white"), (w / 2 - t / 2, 0, 0, t, d, h, "white")], [], []
    if a.startswith("hand-shower"):      # wall flange and arm, handle, head, and the two sides of the hanging hose. On the bronze one the head hangs below the arm
        t = "iron" if "bronze" in a else "steel"; low = t == "iron"; f = h - (0.06 if low else 0.145); q = h - (0.17 if low else 0.08); y = -d / 2 + 0.05
        return [(0, d / 2 - 0.01, f - 0.03, 0.06, 0.02, 0.06, t), (0, 0.04, f - 0.05, 0.025, d / 2 - 0.04, 0.025, t), (0, 0.03, f - 0.13, 0.035, 0.04, 0.1, t), (0, y, q, w, 0.1, 0.045, t)] + [(0, 0.03 + (y - 0.03) * (i + 0.5) / 5, f - 0.04 + (q - f + 0.03) * (i + 0.5) / 5 - 0.012, 0.028, abs(y - 0.03) / 5 + 0.008, 0.045, t) for i in range(5)] + [(s * 0.022, 0.04, 0.012, 0.013, 0.013, f - 0.12, t) for s in (-1, 1)] + [(0, 0.04, 0, 0.057, 0.013, 0.013, t)], [], []
    if a.startswith("shower-valve"): t = "iron" if "bronze" in a else "steel"; return [(0, d / 2 - 0.006, 0, w, 0.012, h, t), (0, 0, h / 2 - 0.025, 0.05, d - 0.012, 0.05, t), (0, -d / 2 + 0.01, h / 2 - 0.075, 0.018, 0.018, 0.075, t)], [], []
    if a.startswith("tub-spout"): return [(0, 0, 0.02, w, d, h - 0.02, "steel"), (0, -d / 2 + 0.025, 0, w * 0.8, 0.05, 0.02, "steel")], [], []
    if a.startswith("shower-pan"): return [(0, 0, 0, w, d, 0.05, "white"), (0, -d / 2 + 0.05, 0, w, 0.1, h, "white")], [], []
    if a.startswith("fridge-stainless"):
        t = 0.05; split = 0.62; door = [(-(w / 2), -0.025, 0, w, 0.05, h - split - 0.02, "steel"), (-w + 0.05, -0.07, 0.12, 0.03, 0.03, h - split - 0.3, "dark")]
        drawer = [(0, 0, 0, w, 0.05, split - 0.08, "steel"), (0, -0.045, split - 0.17, w * 0.8, 0.03, 0.03, "dark")] + [(0, 0.28, 0.05, w - 0.16, 0.5, 0.02, "white"), (-(w - 0.16) / 2, 0.28, 0.05, 0.02, 0.5, 0.25, "white"), ((w - 0.16) / 2, 0.28, 0.05, 0.02, 0.5, 0.25, "white")]
        body = [(x, y + 0.03, z, q, e - 0.06 if e == d else e, k, tone) for x, y, z, q, e, k, tone in shell(w, d, h, t, "steel")] + [(0, 0.03, split - 0.02, w, d - 0.06, 0.04, "steel")] + [(0, 0.06, z, w - 0.1, d - 0.16, 0.012, "glass") for z in (0.9, 1.15, 1.4)]
        return body, [], [dict(name="fridge", hinge=(w / 2, -d / 2 + 0.055, split + 0.01), axis="z", turn=100, boxes=door), dict(name="freezer", at=(0, -d / 2 + 0.03, 0.06), slide=(0, -0.45, 0), boxes=drawer)]
    if a.startswith("dart-cabinet"):      # the game draws the round board itself, 0.027 in front of the middle of the cabinet
        t = 0.018; doors = [dict(name="dart board", part=side, hinge=(s * w / 2, -d / 2, 0.006), axis="z", turn=s * 172, boxes=[(-s * w / 4, t / 2, 0, w / 2 - 0.002, t, h - t - 0.012, "dark")]) for side, s in (("left", -1), ("right", 1))]
        return [(x, y + t / 2, z, q, e - t if e == d else e, k, tone) for x, y, z, q, e, k, tone in shell(w, d, h, t, "dark")] + [(0, 0, h - t, w, d, t, "dark"), (0, 0.005, (h - 0.3) / 2, 0.3, 0.036, 0.3, "dark")], [], doors
    if a.startswith("beverage-fridge"):
        door = [(-w / 2, -0.02, 0, w, 0.04, h - 0.1, "glass"), (-w + 0.03, -0.05, 0.15, 0.02, 0.03, h - 0.4, "steel")]
        return [(x, y + 0.02, z, q, e - 0.04 if e == d else e, k, tone) for x, y, z, q, e, k, tone in shell(w, d, h, 0.03, "dark")] + [(0, 0.02, z, w - 0.06, d - 0.12, 0.012, "steel") for z in (0.32, 0.59)] + [(x, y, 0.602, 0.115, 0.064, 0.064, "can") for x in (-0.07, 0.07) for y in (-0.12, -0.04, 0.04)], [], [dict(name="beverage fridge", hinge=(w / 2, -d / 2 + 0.035, 0.08), axis="z", turn=110, boxes=door)]
    if a.startswith("range"):
        top = 0.91; door = [(0, -0.02, 0, w - 0.02, 0.04, 0.6, "steel"), (0, -0.065, 0.54, w * 0.86, 0.03, 0.03, "dark")]
        return [(x, y + 0.02, z, q, e - 0.04 if e == d else e, k, tone) for x, y, z, q, e, k, tone in shell(w, d, 0.62, 0.05, "steel", 0.26)] + [(0, 0.02, 0, w, d - 0.04, 0.26, "steel"), (0, 0, 0.88, w, d, top - 0.88, "dark"), (0, d / 2 - 0.05, top, w, 0.1, h - top, "steel"), (0, 0.03, 0.5, w - 0.1, d - 0.14, 0.01, "dark"), (0, 0.03, 0.66, w - 0.1, d - 0.14, 0.01, "dark")], [], [dict(name="oven", hinge=(0, -d / 2 + 0.035, 0.27), axis="x", turn=88, boxes=door)]
    if a.startswith("aquarium-planted-75"): return [(0, 0, 0, w, d, 0.7, "dark"), (0, 0, 0.7, w, d, 0.5, "water"), (0, 0, 1.2, w, d, h - 1.2, "dark")], [], []
    if a.startswith("aquarium"): return box("water"), [], []
    if a.startswith("elliptical"): return [(0, 0, 0, w, d, 0.12, "steel"), (0, -d * 0.36, 0.12, 0.12, 0.12, h - 0.35, "steel"), (0, -d * 0.36, h - 0.25, w * 0.9, 0.05, 0.25, "dark"), (0, d * 0.32, 0.12, 0.3, 0.45, 0.35, "dark"), (-0.14, 0, 0.3, 0.12, 0.7, 0.05, "dark"), (0.14, 0, 0.3, 0.12, 0.7, 0.05, "dark")], [], []
    if a.startswith("fireplace-mantel"): return [(0, 0, h - 0.09, w, d, 0.09, "white"), (-w / 2 + 0.2, 0.05, 0, 0.3, d - 0.1, h - 0.09, "white"), (w / 2 - 0.2, 0.05, 0, 0.3, d - 0.1, h - 0.09, "white"), (0, 0.05, 0.92, w - 0.1, d - 0.1, h - 1.01, "white")], [], []
    if a.startswith("bike"): return [(-0.52, 0, 0, 0.68, 0.05, 0.68, "ring"), (0.52, 0, 0, 0.68, 0.05, 0.68, "ring"), (0, 0, 0.34, 1.0, 0.04, 0.04, "dark"), (0, 0, 0.7, 0.8, 0.04, 0.04, "dark"), (-0.42, 0, 0.9, 0.04, d, 0.04, "dark"), (0.25, 0, 0.7, 0.04, 0.04, 0.25, "dark")], [], []
    if a.startswith("telescope"): return [(0, 0, 0.95, 0.1, 0.7, 0.1, "dark")] + legs(w, w, 1.0, 0.03), [], []
    if a.startswith("monitor"): return [(0, 0, 0.1, w, 0.04, h - 0.1, "dark"), (0, 0, 0, 0.24, d, 0.015, "dark"), (0, 0.02, 0, 0.05, 0.03, 0.2, "dark")], [], []
    if a.startswith("patio-umbrella"): return [(0, 0, 0, 0.45, 0.45, 0.08, "dark"), (0, 0, 0, 0.05, 0.05, h, "wood"), (0, 0, 0.9, 0.24, 0.24, h - 1.0, "red")], [], []
    if a.startswith("swing-set"):
        b = [(0, 0, h - 0.12, w, 0.12, 0.12, "wood")]
        return b + [(s * (w / 2 - 0.06), k * (d / 2 - (i + 0.5) * d / 12), h * i / 6, 0.1, d / 12 + 0.08, h / 6, "wood") for s in (-1, 1) for k in (-1, 1) for i in range(6)] + [(x, 0, 0.45, 0.45, 0.2, 0.04, "dark") for x in (-1.5, -0.3, 1.1)] + [(x + s * 0.2, 0, 0.45, 0.015, 0.015, h - 0.55, "dark") for x in (-1.5, -0.3, 1.1) for s in (-1, 1)], [], []
    if re.search("raised-bed", a): return [(0, 0, 0, w, d, h, "green"), (0, 0, h, w - 0.1, d - 0.1, 0.2, "leaf")], [], []
    if re.search("^plant-(floor|small|green|grass)|succulent|^planter|plant-snake", a): p = min(0.45 * h, 0.3); return [(0, 0, 0, w * 0.7, d * 0.7, p, "pot"), (0, 0, p, w, d, h - p, "leaf")], [], []
    if a.startswith("mailbox"): return [(0, 0, 0, 0.1, 0.1, h - 0.2, "white"), (0, 0, h - 0.35, 0.2, 0.45, 0.22, "white")], [], []
    if a.startswith("water-dispenser"): return [(0, 0, 0, w, d, h, "dark")], [], []
    if a.startswith("garage-door-opener"): return box("dark"), [], []
    if a == "cabinet-run-upper-back": return [(-(w / 2 + 0.42) / 2, 0, 0, w / 2 - 0.42, d, h, "white"), (-0.05, 0, 0.3, 0.74, d, h - 0.3, "white"), ((w / 2 + 0.32) / 2, 0, 0, w / 2 - 0.32, d, h, "white")], [], []      # shorter above the sink
    tone = "mirror" if "mirror" in a else "iron" if "curtain-rod" in a else "dark" if re.search("^tv-(?!console)|laser|computer|fireplace-insert|microwave|soundbar|subwoofer|gas|grill|clock|printer", a) else "steel" if re.search("dishwasher|washer|dryer|propane|mini-split|toaster|coffee-maker|air-fryer|mixer|heater|freezer", a) else \
        "brick" if "brick" in a else "white" if re.search("cabinet-(run|base|end|cubby)|medicine|shade|blind|vanity-white|register|hatch|outlet", a) else "tan" if a.startswith("dart-backing") else "cloth" if re.search("curtain|rug|mat|throw|pillow|duvet|bedding", a) else "wood"
    return box(tone), [], []

