#!/usr/bin/env -S uv run --quiet --python 3.12 --with shapely --with numpy python
"""Keeps garden plants out of the house. A shrub is grown in the open, so one that stands close to a wall would reach through it into a room.
Twigs and wood that ended up inside are bent back to just in front of the wall, a little unevenly, as a real shrub grows there.
Runs after `pipeline/run.sh whole` and writes build/plants/<id>/pressed.bin, which bakes, reference pictures, and pack.py use in place of plant.bin."""
import json, pathlib
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

TYPES = {"int16": np.int16, "int8": np.int8, "uint16": np.uint16, "uint32": np.uint32, "float32": np.float32, "uint8": np.uint8}


def press(folder, places, walls, gap=0.2, tall=6.0, eaves=2.6, upper=(), seats=()):
    """Writes pressed.bin beside plant.bin, or removes it if nothing reaches in. places: where this plant stands. walls: outline of the house. upper: (from, to, outline) of what rises
    above the eaves of the main floor, for trees. seats: the same for furniture close to a shrub. Returns how many twigs and corners of wood moved."""
    (folder / "pressed.bin").unlink(missing_ok=True)
    info = json.loads((folder / "plant.json").read_text()); reach = (info["radius"] + 0.4) * max(p.get("scale", 1) for p in places)
    solid = unary_union([walls, *(plan for _, _, plan in seats)]); near = [p for p in places if solid.distance(Point(p["position"][:2])) < reach]
    if not near: return 0
    limit = eaves if info["height"] > tall else 99          # a tree may reach over the roof
    p = near[0]; blob = bytearray((folder / "plant.bin").read_bytes()); t = np.radians(p.get("rotation", 0)); R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]); size = p.get("scale", 1); at = np.array(p["position"][:2]); moved = 0; rng = np.random.default_rng(5)
    for name, a in info["arrays"].items():
        twig = name.endswith(".offset"); wood = name.startswith("wood") and name.endswith(".position")
        if not twig and not wood: continue
        v = np.frombuffer(blob, TYPES[a["type"]], a["size"] * a["count"], a["at"]).reshape(-1, a["size"]); s = a.get("scale") or 1; xy = (v[:, :2] * s * size) @ R.T + at; keep = gap if twig else 0.03
        new = v.copy(); z = v[:, 2] * s * size + p["position"][2]; hit = np.zeros(len(v), bool); edges = {}
        for low, high, plan in [(-99, limit, walls), *(upper if limit < 99 else ()), *seats]:
            around = plan.buffer(keep, join_style=2)
            for i in np.flatnonzero((z >= low) & (z < high) & ~hit):
                part = next((g for g in getattr(around, "geoms", [around]) if g.contains(Point(xy[i]))), None)
                if part is not None: hit[i] = True; edges[i] = part.exterior
        for i in np.flatnonzero(hit):
            q = Point(xy[i]); edge = edges[i]; e = edge.interpolate(edge.project(q)); out = np.array([e.x, e.y]); way = out - xy[i]; way = way / max(np.linalg.norm(way), 1e-6)
            new[i, :2] = np.round(((out + way * (rng.random() * 0.12 if twig else 0.005) - at) @ R) / size / s) if a["type"] != "float32" else ((out + way * (rng.random() * 0.12 if twig else 0.005) - at) @ R) / size / s
        if len(places) > 1:                                    # shared by all of them, so it cannot be fitted to one wall
            if twig and any(walls.contains(Point(q)) for q in xy): print(f"  {info['id']} reaches into the house at {p['position'][:2]}: move it"); return 0
            continue
        moved += int(hit.sum()); raw = new.astype(v.dtype).tobytes(); blob[a["at"]:a["at"] + len(raw)] = raw
    if moved: (folder / "pressed.bin").write_bytes(blob)
    return moved


if __name__ == "__main__":
    ROOT = pathlib.Path(__file__).resolve().parent.parent; walls = Polygon(json.loads((ROOT / "house/house.json").read_text())["levels"]["main"]["outline"][0]); scene = json.loads((ROOT / "build/house/scene.json").read_text()); plants = scene.get("plants", [])
    floors = [f for z in scene["zones"].values() if z.get("indoor") and not z.get("airy") for f in z.get("floors", ())]; plan = lambda z: unary_union([Polygon(f["plan"]).buffer(0.17, join_style=2) for f in floors if f["low"] < z < f["high"]]); upper = [(2.6, 3.4, plan(3.0)), (3.4, 4.3, plan(3.9)), (4.3, 5.2, plan(4.6))]      # the gable of the nook and the rooms upstairs
    bench = next(i for i in json.loads((ROOT / "house/layout/deck.json").read_text())["items"] if i["id"] == "deck-settee"); (x, y), (w, d) = bench["position"][:2], bench["size"][:2]; seats = [(-0.1, 1.1, box(x - w / 2, y - d / 2, x + w / 2, y + d / 2))]      # it stands along the railing, with the viburnums behind it
    for pid in sorted({p["plant"] for p in plants}):
        if n := press(ROOT / "build/plants" / pid, [p for p in plants if p["plant"] == pid], walls, upper=upper, seats=seats): print(f"  {pid}: {n} points kept out of the house and the bench")
