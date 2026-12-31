"""The outside of the house and the yard around it.

outkit.py     sheets of siding, stones, and shingles that keep to the measured walls and roofs
outwalls.py   siding, stone, boards, casings, shutters, foundation, dining bay, porch
outroof.py    shingles, edges, soffits, gutters, flashing
outdeck.py    deck, railing, stairs, joists, string of lights
outground.py  build(C): lawn, driveway, walk, terrace, pool
outyard.py    build(C): beds, fence, and so on. finish(C), if it exists: plants, woods, and the lawn map, returned as a dict for the web app (plants, woods, lawn, stops)

The two halves are made by different hands. While one of them is missing or broken, the measured ground stands in, and the build says so."""
import importlib, inspect, json, math, pathlib, sys, traceback
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bl.house import *

ZONES = {"outside": dict(eye=[0, 13, -1.0], eyes=[[0, 13, -1.0], [0, -9, 1.1], [-15, 3, 0.6], [11, 3, 0.3]], probes=dict(min=[-24, -60, -2.6], max=[18, 32, 6], count=[31, 47, 6]), chunk="outside")}
STAND_IN = {"asphalt": "asphalt-driveway", "concrete": "concrete-slab-gray", "pavers": "paver-concrete-mixed", "gravel": "gravel-crushed-gray", "mulch": "soil-mulch", "lawn": "ground-lawn", "woods": "soil-mulch", "beside": "ground-lawn", "water": "glass-clear", "stone": "concrete-slab-gray", "iron": "metal-black-powder"}


def half(name, what, C, needed=True):
    """Runs one function of a part of the outside. Returns (did it work, its result)."""
    before = set(bpy.data.objects)
    try:
        f = getattr(importlib.import_module(name), what, None)
        if f is None or [*inspect.signature(f).parameters][:1] != ["C"]: print(f"  {name}.{what}(C) is not there yet") if needed else None; return False, None
        return True, f(C)
    except Exception:
        for o in set(bpy.data.objects) - before: bpy.data.objects.remove(o)
        print(f"  PROBLEM in {name}.{what}:", traceback.format_exc()); return False, None


def ground():
    for k, m in STAND_IN.items(): mesh_of(f"plain-{k}", faces(k, "outside"), m, role="dynamic")


def extras(C):
    if not half("outwalls", "build", C)[0]:
        for k, m in (("outside", "vinyl-trim-white"), ("trim", "vinyl-trim-white"), ("block", "concrete-slab-gray"), ("stone", "brick-red-mixed")): mesh_of(f"plain-{k}", faces(k, ""), m, role="dynamic")
    if not half("outroof", "build", C)[0]: mesh_of("plain-roof", faces("roof", ""), "roof-shingle-dark", role="dynamic")
    if not half("outdeck", "build", C)[0]: mesh_of("plain-deck", faces("deck", "outside"), "decking-composite-gray", role="dynamic"); mesh_of("plain-deck-trim", faces("trim", "outside"), "vinyl-trim-white", role="dynamic")
    if not half("outground", "build", C)[0]: ground()
    half("outyard", "build", C)


def stops():
    """What stops visitors although it cannot be seen: how far the yard goes, tree trunks, and steps, all from the plain house."""
    limit = [p[:2] for p in PLAIN["edge"][:-1]]; near = [t for t in PLAIN["trees"] if min(math.dist(t["at"][:2], p) for p in limit) < 30]
    return dict(edge=limit, trunks=[[*t["at"], round(t["trunk"] / 2 if t["height"] > 4 else t["crown"] * 0.3, 3)] for t in near], beds=[[p[:2] for p in b] for b in PLAIN["beds"]], steps=[round(float(v), 3) for v in faces("none", "outside").reshape(-1)])


def finish(C):
    """Plants come last: they are not part of the exported shapes."""
    ok, more = half("outyard", "finish", C, needed=False); return dict(dict(stops=stops()), **(more or {}))
