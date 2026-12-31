"""Garage: bare studs in front of OSB on the left wall and beside the overhead door, taped drywall elsewhere, the concrete footing along the walls, and what makes the overhead door run."""
from bl.house import *
from lowerkit import stick

R = "garage"; F = Z["garage"]; H = ROOMS[R]["ceiling"]; X0, X1, Y0, Y1 = -11.983, -5.490, -3.018, 3.575; BARE = -1.95; D = 0.089; CURB = 0.16; FIR = "lumber-fir-old"; DOOR = OPENINGS["garage-overhead"]


def shell(C):
    a = C.atlas(R); mesh_of("garage-floor", faces("floor", R), "floor-garage-tan", atlas=a); mesh_of("garage-ceiling", faces("ceiling", R), "drywall-taped", atlas=a)
    osb = lambda c, n: n[0] > 0.5 and c[0] < X0 + 0.1 or n[1] > 0.5 and c[1] < Y0 + 0.1 or n[0] < -0.5 and c[1] < BARE and c[0] > X1 - 0.1
    painted(R, a, [(1, BARE)], lambda c, n: "osb-board" if osb(c, n) else "drywall-taped", shift={"osb-board": (0, F + CURB), "drywall-taped": (0, F)}); studs(a)
    moulding("garage-curb", R, a, [(0, 0), (0.030, 0), (0.030, CURB - 0.01), (0.024, CURB - 0.002), (0, CURB)], mat="concrete-foundation", side=0.0, skip=()); return [R]


def studs(a):
    """2x4 studs every 16 inches between a sill plate and a double top plate, a row of blocks on the left wall, and doubled studs beside the overhead door."""
    w = []; k = 0; z0, z1 = F + CURB, F + H; t = 0.038
    def put(lo, hi, mat=FIR):
        nonlocal k; k += 1; w.append(stick(lo, hi, mat, k * 3, atlas=a))
    # left wall
    put((X0, Y0, z0), (X0 + D, Y1, z0 + t), "lumber-treated-tan"); put((X0, Y0, z1 - 2 * t), (X0 + D, Y1, z1 - t)); put((X0, Y0, z1 - t), (X0 + D, Y1, z1)); y = Y0 + D + 0.001; ys = []
    while y < Y1 - t: ys.append(y); y += 0.406
    ys.append(Y1 - t)
    for y in ys: put((X0, y, z0 + t), (X0 + D - 0.001, y + t, z1 - 2 * t))
    for i, (p, q) in enumerate(zip(ys, ys[1:])): put((X0, p + t, F + 1.42 + (0.045 if i % 2 else 0)), (X0 + D - 0.002, q, F + 1.42 + t + (0.045 if i % 2 else 0)))
    # beside the door, and the header over it
    e0, e1 = DOOR["center"][0] - DOOR["width"] / 2 - 0.02, DOOR["center"][0] + DOOR["width"] / 2 + 0.02; top = F + DOOR["top"] + 0.02
    for p, q in ((X0 + D, e0), (e1, X1 - D)):
        put((p, Y0, z0), (q, Y0 + D - 0.001, z0 + t), "lumber-treated-tan"); x = p
        while x < q - 2 * t: put((x, Y0, z0 + t), (x + t, Y0 + D - 0.002, z1 - 2 * t)); x += 0.406
    for x in (e0 - t, e0 - 2 * t, e1, e1 + t): put((x, Y0, z0 + t), (x + t - 0.0005, Y0 + D - 0.0015, top))
    put((X0 + D, Y0, z1 - 2 * t), (X1 - D, Y0 + D - 0.001, z1 - t)); put((X0 + D, Y0, z1 - t), (X1 - D, Y0 + D, z1))
    # the front end of the right wall
    put((X1 - D, Y0, z0), (X1, BARE, z0 + t), "lumber-treated-tan"); put((X1 - D, Y0, z1 - 2 * t), (X1, BARE, z1 - t)); put((X1 - D, Y0, z1 - t), (X1, BARE, z1))
    for y in (Y0 + 0.001, Y0 + D + 0.02, Y0 + 0.50, Y0 + 0.90, BARE - t): put((X1 - D + 0.001, y, z0 + t), (X1, y + t, z1 - 2 * t))
    for p, q in ((Y0 + D + 0.05, -0.55), (-0.549, 2.10)): put((X0 + D, p, F + 1.70), (X0 + D + 0.018, q, F + 1.89))      # the boards that carry the hooks of the tools
    join("garage-studs", w)
    head = [stick((X0 + D, Y0, top), (X1 - D, Y0 + D - 0.003, top + 0.286), FIR, 7, atlas=a)] if top + 0.29 < z1 - 0.08 else []
    if head: join("garage-header", head)


def extras(C):
    x, y = DOOR["center"]; a = C.atlas(R)
    # ---- a board under the ceiling carries the opener, on two steel straps
    p = [stick((x - 0.36, y + 2.93, F + H - 0.040), (x + 0.48, y + 3.07, F + H - 0.0005), FIR, 91)]; p += [box("s", (x + 0.06 + s * 0.15 - 0.012, y + 2.99, F + 2.74), (x + 0.06 + s * 0.15 + 0.012, y + 2.993, F + H - 0.039), "steel-galvanized", bevel=0.0005, role="dynamic") for s in (-1, 1)]
    for o in p: o["role"] = "dynamic"
    join("garage-opener-board", p)
    door = next((e for e in C.opens if e.get("door") == "garage-overhead"), None)
    if not door: print("  the overhead door does not open yet"); return
    rail = C.put(dict(id="garage-opener-rail", asset="garage-opener-rail-high", position=[x, y, F], rotation=180), R, keep=("trolley", "arm")); door["parts"] += [C.part(rail, m) for m in rail.spec["moving"]]
    boxes = next((p for p in C.items if p.id == "garage-opener-buttons"), None); more = {}
    if boxes:
        o = next((o for n, o in boxes.objects.items() if n.startswith("button")), None)
        if o: o["use"] = True; more = dict(by=[o.name])
    door.update(say="garage door", seconds=7, returns=True, **more)
    for q in door["parts"]: o = bpy.data.objects[q["object"]]; o["moves"] = True; o.pop("use", None)      # nobody lifts it by hand
