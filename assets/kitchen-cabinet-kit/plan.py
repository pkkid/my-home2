"""Where the fronts of a cabinet run lie, without Blender: build.py makes them from this and describe() writes the moving parts, openings, and shelves of asset.json.
x runs from the left end, y = 0 is the face of the frame, the wall lies behind it. A unit is (x0, x1, kind, opens). Kinds of base units, drawers over doors:
"DD/dd", "D/dd", "D/dl" and "D/dr" (one door, hinged left or right), "F/dd" (a fixed panel over the doors, for a sink). Kinds of wall units: "dd", "dl", "dr"."""
KICK, TOP, T = 0.100, 0.884, 0.019
EDGE, GAP = 0.013, 0.018                                   # how much of the frame shows at the side of a unit, and between two fronts


def fronts(units, z0, z1, base):
    """[(type, name, x0, x1, z0, z1, hinge side, unit number, opens)]"""
    out = []; n = {"door": 0, "drawer": 0, "panel": 0}
    def put(t, *a): n[t] += 1; out.append((t, f"{t}-{n[t]}", *a))
    for k, (a, b, kind, opens) in enumerate(units):
        a, b = a + EDGE, b - EDGE; m = (a + b) / 2; g = GAP / 2; low = kind; h0, h1 = z0 + 0.016, z1 - 0.016
        if base:
            up, low = kind.split("/"); d0, d1 = z1 - 0.022 - 0.146, z1 - 0.022; h1 = d0 - 0.026
            if up == "DD": put("drawer", a, m - g, d0, d1, None, k, opens); put("drawer", m + g, b, d0, d1, None, k, opens)
            else: put("panel" if up == "F" else "drawer", a, b, d0, d1, None, k, opens and up != "F")
        if low == "dd": put("door", a, m - g, h0, h1, -1, k, opens); put("door", m + g, b, h0, h1, 1, k, opens)
        else: put("door", a, b, h0, h1, -1 if low == "dl" else 1, k, opens)
    return out


def describe(units, z0, z1, base, deep, shift, say="cupboard", shelf=None, drawer="drawer"):
    """The parts of asset.json. deep: from the frame to the wall. shift: (x, y) from here to the origin of the asset. shelf: heights of the loose shelves."""
    moving, opens, shelves = [], [], []; X = lambda v: round(v - shift[0], 4); Y = lambda v: round(v - shift[1], 4); F = fronts(units, z0, z1, base)
    for t, name, a, b, c, d, side, k, o in F:
        if not o or t == "panel": continue
        if t == "door": moving.append(dict(object=name, type="hinge", axis=[0, 0, 1], travel=95 * side, default=0))
        else:
            moving.append(dict(object=name, type="slide", axis=[0, -1, 0], travel=0.36, default=0)); opens.append(dict(say=drawer, parts=[name], free=True))
            shelves.append(dict(name=name, z=round(c + 0.030, 4), min=[X(a + 0.045), Y(0.035)], max=[X(b - 0.045), Y(0.46)], clear=0.085, on=name, behind=drawer if sum(q[0] == "drawer" and q[8] for q in F) == 1 else name))
    for k, u in enumerate(units):
        d = [q for q in F if q[0] == "door" and q[7] == k and q[8]]
        if not d: continue
        word = say if sum(bool(v[3]) for v in units) == 1 else f"{say} {k + 1}"; opens.append(dict(say=say, parts=[q[1] for q in d], free=True, unlit=True))
        hold = [] if u[2][0] == "F" else shelf or []
        for j, z in enumerate([z0 + T, *hold]):
            top = 0.60 if u[2][0] == "F" else hold[j] - 0.018 if j < len(hold) else (z1 - 0.20 if base else z1 - T); back = 0.10 if j and base else 0.03
            shelves.append(dict(name=f"unit-{k + 1}-{j + 1}", z=round(z, 4), min=[X(u[0] + 0.03), Y(back)], max=[X(u[1] - 0.03), Y(deep - 0.02)], clear=round(top - z, 3), behind=say))
    for s in shelves:
        if s["behind"].startswith("drawer-"): s["behind"] = drawer
    return dict(moving=moving, opens=opens, shelves=shelves)
