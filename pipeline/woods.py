"""Plants the woods behind the house from the outline `woods_edge` in house/yard.json, sets out the measured trees of the yard, and hides the horizon behind flat trees.

    uv run --with numpy --with scipy --with shapely pipeline/woods.py      writes plants/woods-<n>.json, build/plants/woods.json, and a plan

Three belts, from the lawn inward:
  edge     ferns, shrubs, and young trees a visitor can stand next to. Single plants, with real leaves
  groves   the next 10 m: tall trees, understory, and ferns. Real branches, but every twig is a picture. All plants of a stretch
           of about 12 m are one plant (form "grove" in grow_trees.py), so they cost a handful of draw calls
  cards    everything behind: photographs of the same trees and thickets, up to 45 m deep, so no end shows between the trunks

build/plants/woods.json:
  trees    [{id, plant, position, rotation, scale}]   the single trees of house/yard.json
  plants   [{plant, position, rotation, scale}]   for `plants` in a scene: edge and groves
  cards    [{set, trees: [[x, y, z, size, card, tone], ...]}]   nearest first
Same seed, same woods.
"""
import json, math, pathlib, sys
import numpy as np
from scipy.spatial import cKDTree

ROOT = pathlib.Path(__file__).resolve().parent.parent; YARD = json.loads((ROOT / "house/yard.json").read_text())
DEEP = 10.5                                                                            # meters from the edge to where the cards begin
TALL = ["woods-maple-a", "woods-maple-b", "woods-oak-a", "woods-maple-a", "woods-maple-b", "woods-pine-a"]; PINES = ["woods-pine-a", "woods-pine-b"]; YOUNG = ["woods-young-a", "woods-young-b"]; SHRUBS = ["woods-shrub-a", "woods-shrub-b", "woods-shrub-c"]; FERNS = ["fern-a", "fern-b"]


# The kinds of house/yard.json -> grown plants, taken in turn. Every tree is sized to its measured crown.
KINDS = {"tall maple or oak, bare trunk to 5 m": ["maple-lawn-a", "oak-twin", "maple-slim", "maple-lawn-ivy", "woods-oak-a", "maple-twin", "woods-maple-a", "maple-street"], "tall spruce": ["spruce-norway-a"], "blue spruce": ["spruce-blue"],
         "yellow green maple": ["maple-gold"], "pine, open below": ["pine-yard"], "neighbor's round tree": ["maple-street", "maple-lawn-a"]}
SIZES = {"tall maple or oak, bare trunk to 5 m": (.82, 1.10), "tall spruce": (.6, .8), "blue spruce": (.55, 1.3), "yellow green maple": (.75, 1.05), "pine, open below": (.62, 1.05), "neighbor's round tree": (.36, .60)}


def yard_trees():
    """The big trees of house/yard.json as placements, on the ground the blockout measured."""
    z = ground(); out = []; count = {}
    for t in YARD["trees"]:
        k = t["kind"]; i = count[k] = count.get(k, -1) + 1; plant = KINDS[k][i % len(KINDS[k])]; f = ROOT / f"build/plants/{plant}/plant.json"; wide = json.loads(f.read_text())["radius"]; x, y = t["at"]
        out.append(dict(id=f"tree-{len(out) + 1}", plant=plant, position=[x, y, round(z(x, y) - .03, 3)], rotation=(i * 137 + 40) % 360, scale=round(min(max(t["r"] / wide, SIZES[k][0]), SIZES[k][1]), 2)))
    return out


def edge_line():
    """The edge of the woods as it is drawn on the ground (pipeline/blockout.py softens it), or as measured."""
    drawn = ROOT / "build/blockout/yard.json"
    if drawn.exists(): ring = np.array(json.loads(drawn.read_text())["woods"][0][0]); back = ring[:, 1].max(); line = ring[ring[:, 1] < back - .01]; return line[np.argsort(line[:, 0])]
    return np.array(YARD["woods_edge"], float)


def ground():
    """Height of the ground at x, y, as pipeline/blockout.py drew it. Past the edge of the site it goes on level."""
    g = json.loads((ROOT / "build/blockout/yard.json").read_text())["grid"]; Z = np.load(ROOT / "build/blockout/yard.npz")["ground"][:, 2].reshape(g["ny"], g["nx"])
    def z(x, y): i, j = np.clip((x - g["x0"]) / g["cell"], 0, g["nx"] - 1.001), np.clip((y - g["y0"]) / g["cell"], 0, g["ny"] - 1.001); a, b = int(i), int(j); u, v = i - a, j - b; return float((Z[b, a] * (1 - u) + Z[b, a + 1] * u) * (1 - v) + (Z[b + 1, a] * (1 - u) + Z[b + 1, a + 1] * u) * v)
    return z


def layout(seed=7):
    """Every plant of the woods: {plant, x, y, z, turn, size, belt, depth}."""
    rng = np.random.default_rng(seed); E = edge_line(); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; fine = np.arange(0, d[-1], .15); E = np.stack([np.interp(fine, d, E[:, k]) for k in (0, 1)], 1); tree = cKDTree(E); z = ground(); out = []
    def depth(p):                                                                      # how far inside the woods, negative on the lawn
        r, i = tree.query(p); return r if p[1] > np.interp(p[0], E[:, 0], E[:, 1]) else -r
    taken = [(t["at"], 1.3) for t in YARD["trees"]] + [(YARD["shed"]["at"], 2.6)]
    def scatter(kinds, near, far, gap, belt, size, keep=lambda p, r: True, x=(-33, 33), tries=26000):
        spots = [];
        for p in np.column_stack([rng.uniform(*x, tries), rng.uniform(27, 60, tries)]):
            r = depth(p)
            if not near < r < far or not keep(p, r) or any(np.hypot(*(p - q)) < gap * (.75 + .5 * abs(math.sin(q[0] * 3.1))) for q in spots) or any(np.hypot(*(p - np.array(q))) < w + min(gap, 1.6) * .3 for q, w in taken): continue
            spots.append(p); k = kinds(p, r) if callable(kinds) else kinds[rng.integers(len(kinds))]; out.append(dict(plant=k, x=round(float(p[0]), 2), y=round(float(p[1]), 2), z=round(z(p[0], p[1]) - .03, 3), turn=round(float(rng.uniform(0, 360))), size=round(float(rng.uniform(*size)), 2), belt=belt, depth=round(float(r), 1)))
        return spots
    # The brush opens here and there, so one can look into the woods.
    thick = lambda p: math.sin(p[0] * .55 + 1.1) + .7 * math.sin(p[0] * 1.27 + p[1] * .9)
    tall = scatter(lambda p, r: PINES[rng.integers(2)] if rng.random() < (.10 if r < 4 else .30) else TALL[rng.integers(5)], .9, DEEP, 4.3, "grove", (.86, 1.12)); taken += [(p, .25) for p in tall]
    front = scatter(SHRUBS, .7, 1.9, 2.9, "edge", (.75, 1.1), lambda p, r: thick(p) > -.75, x=(-23, 21)); young = scatter(YOUNG, .9, 2.4, 6.5, "edge", (.8, 1.1), x=(-23, 21)); taken += [(p, .7) for p in front + young]
    scatter(SHRUBS, 1.9, DEEP, 1.75, "grove", (.75, 1.2), lambda p, r: thick(p) > -1.1 or r > 5); scatter(YOUNG, 2.4, DEEP, 3.6, "grove", (.75, 1.25)); scatter(FERNS, .25, 6, .95, "grove", (.75, 1.2), lambda p, r: r < 1.4 or thick(p) < .6)
    return out


def chunks(members, wide=12.0):
    """Groves: stretches along the edge. Each gets its origin on the ground in its middle."""
    g = {}
    for m in members:
        if m["belt"] == "grove": g.setdefault(int((m["x"] + 33) // wide), []).append(m)
    return [v for _, v in sorted(g.items())]


def far_cards(seed=11):
    """Flat trees and thickets, nearest first so that the graphics card can skip what they hide: behind the groves, and in a belt around the
    whole site, behind the neighbors' houses, where they hide the horizon and the ends of the road. Thickets get taller with the distance, like
    young trees, and close the gap below the crowns."""
    rng = np.random.default_rng(seed); E = edge_line(); tree = cKDTree(E); z = ground(); sets = []; homes = [(n[0], n[1], max(n[2:4]) / 2 + 2.5) for n in YARD["neighbors"]]
    for name, gap, far, size, taller in (("cards-forest", 4.0, 30, (.84, 1.14), 0), ("cards-brush", 3.0, 26, (.85, 1.25), .030)):
        info = json.loads((ROOT / f"plants/{name}.json").read_text()); n = len(info["trees"]) * len(info["turns"]); rows = []; spots = np.zeros((0, 2))
        for p in np.column_stack([rng.uniform(-80, 80, 60000), rng.uniform(-112, 72, 60000)]):
            r = tree.query(p)[0]; x, y = p
            if y > 27: behind = y > np.interp(x, E[:, 0], E[:, 1]) and (DEEP - .5 < r < far if abs(x) < 33 else .5 < r < far); wide = gap * (1 + .012 * r + taller * .5 * max(0, r - DEEP)); more = max(0, r - DEEP)
            else: q = max(abs(x) - 59, -96 - y); behind = 0 < q < 14; wide = gap * 1.0; more = 4 + q                       # the belt on both sides and across the road
            if not behind or any(math.hypot(x - a, y - b) < c for a, b, c in homes) or len(spots) and np.hypot(*(spots - p).T).min() < wide: continue
            spots = np.vstack([spots, p]); rows.append([round(float(x), 2), round(float(y), 2), round(z(x, y) - .05, 2), round(float(rng.uniform(*size)) * (1 + taller * more) * (.72 if y < 27 and not taller else 1), 2), int(rng.integers(n)), round(float(rng.random()), 2)])
        rows.sort(key=lambda t: math.hypot(t[0], t[1] - 12)); sets.append(dict(set=name, trees=rows))
    return sets


def grove(pid, cfg, out, arrays):
    """Joins the plants of one stretch into one. Called by grow.py for form "grove"."""
    from grow import crown_light, quat
    from grow_trees import FORMS, TWIG, cells, extras, keep_wood, lay, report
    C = cells(); O = np.array(cfg["origin"], float); rows, woods = {}, [[], [], []]; rng = np.random.default_rng(cfg.get("seed", 1)); cache = {}
    def read(p):
        if p not in cache:
            f = ROOT / "build/plants" / p; info = json.loads((f / "plant.json").read_text()); blob = (f / "plant.bin").read_bytes()
            def get(k): a = info["arrays"][k]; v = np.frombuffer(blob, a["type"], a["count"] * a["size"], a["at"]); v = v * a["scale"] if "scale" in a else v; return v.reshape(a["count"], a["size"]) if a["size"] > 1 else v
            cache[p] = info, get
        return cache[p]
    def times(a, b):                                                                   # quaternions x y z w
        ax, ay, az, aw = a; bx, by, bz, bw = b.T; return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], 1)
    barks = {read(m["plant"])[0]["wood"]["material"] for m in cfg["members"] if "wood" in read(m["plant"])[0]}
    if len(barks) != 1: raise SystemExit(f"{pid}: the plants of a grove must share one bark, not {barks}")
    for m in cfg["members"]:
        info, get = read(m["plant"]); t, s = math.radians(m["turn"]), m["size"]; R = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]); at = np.array([m["x"], m["y"], m["z"]]) - O; q = (0, 0, math.sin(t / 2), math.cos(t / 2)); own = rng.random(2)
        def shifted(f): f = f.copy(); f[:, 1] = (f[:, 1] + own[0]) % 1; f[:, 3] = (f[:, 3] + own[1]) % 1; return f        # neighbors of one kind do not sway alike
        for b in info["batches"]:
            # One picture for each kind saves draw calls. The next stretch has the other one.
            kind, k = b["sprig"].rsplit("-", 1); kind = kind.rstrip("!~"); one = (len(kind) + cfg.get("seed", 0)) % 2; key = f"{kind}~-{one}" if kind in TWIG else f"{kind}-{one}"; n = b["name"]; look = get(f"{n}.look"); rows.setdefault(key, []).append(np.column_stack([get(f"{n}.offset") * s @ R.T + at, times(q, get(f"{n}.turn")), look[:, 0] * s, shifted(get(f"{n}.flex")), look[:, 3] * s, look[:, 1], np.full(len(look), m["depth"])]))
        if "wood" in info:
            for level, use in enumerate((1, 2, 2)): n = f"wood.lod{use}"; woods[level].append(dict(position=get(f"{n}.position") * s @ R.T + at, normal=get(f"{n}.normal") @ R.T, uv=get(f"{n}.uv"), flex=shifted(get(f"{n}.flex")), index=get(f"{n}.index").astype(np.int64)))
    every = np.concatenate([np.concatenate(v) for v in rows.values()]); o = 0
    for key, v in rows.items():
        v = np.concatenate(v); v = v[rng.permutation(len(v))]; h = v[:, 2] - v[:, 2].min(); inside = np.clip((v[:, 14] - .5) / 7, 0, 1); roof = np.clip((h - 9) / 7, 0, 1); shade = 1 - .62 * inside * (1 - roof)      # it gets darker toward the inside, under the crowns
        lay(out, arrays, C, key, v[:, :12], np.clip(v[:, 13], .12, 1) * shade, rng.random(len(v)), v[:, 12])
    lods = []
    for level, parts in enumerate(woods):
        c, base, idx = np.concatenate, 0, []
        for p in parts: idx.append(p["index"] + base); base += len(p["position"])
        w = {k: c([p[k] for p in parts]) for k in ("position", "normal", "uv", "flex")}; w["index"] = c(idx).astype(np.uint32); lods.append(len(w["index"]) // 3); keep_wood(arrays, "wood" if not level else f"wood.lod{level}", w)
    out["wood"] = dict(material=barks.pop(), tris=lods[0], lods=lods); out["height"] = float(every[:, 2].max()); out["radius"] = float(np.linalg.norm(every[:, :2], axis=1).max()); extras(cfg, out); report(pid, out, f"{len(cfg['members'])} plants, {len(every)} twigs")


def main():
    members = layout(); at = ground(); groups = chunks(members); plants = []; scenes = []
    for f in ROOT.glob("plants/woods-grove-*.json"): f.unlink()
    for i, g in enumerate(groups):
        x, y = np.mean([[m["x"], m["y"]] for m in g], 0).round(1).tolist(); O = [x, y, round(at(x, y), 3)]; pid = f"woods-grove-{i + 1}"
        cfg = dict(note="A stretch of the woods, written by pipeline/woods.py. Do not edit", form="grove", seed=100 + i, origin=O, steps=dict(lod=[7, 26], thin=[2, 50, .3]), under=[1.25, 1.2, 1.6], gloss=.6, sway=dict(trunk=.010, limb=.03, side=.034, leaf=.7, speed=.36), members=[{k: m[k] for k in ("plant", "x", "y", "z", "turn", "size", "depth")} for m in g])
        head = json.dumps({k: v for k, v in cfg.items() if k != "members"}, indent=1)[:-2]; (ROOT / f"plants/{pid}.json").write_text(head + ',\n "members": [\n  ' + ",\n  ".join(json.dumps(m) for m in cfg["members"]) + "\n ]\n}\n"); plants.append(dict(plant=pid, position=O, rotation=0))
    edge = [dict(plant=m["plant"], position=[m["x"], m["y"], m["z"]], rotation=m["turn"], scale=m["size"]) for m in members if m["belt"] == "edge"]; sets = far_cards()
    (ROOT / "build/plants/woods.json").write_text(json.dumps(dict(trees=yard_trees(), plants=edge + plants, cards=sets))); count = {}
    for m in members: count[(m["belt"], m["plant"])] = count.get((m["belt"], m["plant"]), 0) + 1
    print(f"{len(edge)} plants at the edge, {len(groups)} groves with {len(members) - len(edge)} plants, " + ", ".join(f"{len(s['trees'])} {s['set']}" for s in sets)); print(count)


if __name__ == "__main__": main()
