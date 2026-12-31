"""Basement hall with its hanging ceiling, and the storage room: concrete walls, open joists under an OSB deck, a trunk duct, wires to the panel, and an OSB board behind it."""
import random
from bl.house import *
from bl.house import shell as plain_shell
from lowerkit import tile_ceiling, stick
from cellarkit import pipe

S = "storage"; F = Z["basement"]; DECK = F + ROOMS[S]["ceiling"]; UNDER = DECK - 0.235; X0, X1, Y0, Y1 = 1.971, 6.315, -0.594, 3.155


def shell(C):
    h = "basement-hall"; a = C.atlas(h); plain_shell(h, a, parts=("floor", "wall")); tile_ceiling(h, h, a); baseboards(h, a, 0.09)
    b = C.atlas(S); mesh_of("storage-floor", faces("floor", S), "concrete-floor-basement", atlas=b); mesh_of("storage-deck", faces("ceiling", S), "osb-board", atlas=b)
    painted(S, b, [], lambda c, n: "drywall-taped" if n[0] > 0.5 or n[1] < -0.5 else "concrete-foundation", shift={"drywall-taped": (0, F)}); storage(b); return [h, S]


def storage(a):
    k = 0; js = []; x = X0 + 0.20
    while x < X1 - 0.05:
        k += 1; js.append(stick((x, Y0, UNDER), (x + 0.038, Y1, DECK + 0.002), "lumber-spruce", k, atlas=a))
        if x + 0.406 < X1: js.append(stick((x + 0.038, 1.24 + 0.04 * (k % 2), UNDER + 0.01), (x + 0.406, 1.278 + 0.04 * (k % 2), DECK), "lumber-spruce", k + 30, atlas=a))
        x += 0.406
    for lo, hi in (((X0, Y0 + 0.0005, UNDER), (X1, Y0 + 0.038, DECK)), ((X0, Y1 - 0.038, UNDER), (X1, Y1 - 0.0005, DECK))): js.append(stick(lo, hi, "lumber-spruce", 60, atlas=a))
    join("storage-joists", js)
    box("storage-panel-board", (X1 - 0.013, 0.12, F + 0.72), (X1 + 0.001, 1.10, UNDER - 0.01), "osb-board", bevel=0.001, atlas=a)
    # ---- trunk duct from the furnace along the joists, with seams, hangers, and two round branches
    G = "steel-galvanized"; z = UNDER - 0.002; d = [box("d", (2.60, 2.04, z - 0.215), (6.10, 2.46, z), G, bevel=0.003, atlas=a), box("d", (2.62, 2.44, z - 0.215), (3.00, 2.62, z), G, bevel=0.003, atlas=a)]
    for x in (3.55, 4.75, 5.95): d.append(box("s", (x, 2.036, z - 0.219), (x + 0.028, 2.464, z), G, bevel=0.002, atlas=a))
    join("storage-duct", d); r = [pipe([(4.2, 2.05, z - 0.09), (4.2, 1.55, z - 0.09), (4.2, 1.55, DECK - 0.03)], 0.064, G, 22, 0.12), pipe([(5.4, 2.05, z - 0.09), (5.4, 0.9, z - 0.09), (5.4, 0.9, DECK - 0.03)], 0.064, G, 22, 0.12)]
    r += [box("h", (x, y, z - 0.2165), (x + 0.02, y + 0.0015, z + 0.03), G, bevel=0, role="dynamic") for x in (3.15, 4.35, 5.55) for y in (2.0375, 2.461)]; join("storage-branches", r)
    # ---- cables: from the panel up the board, then along and through the joists
    w = []; q = random.Random(4)
    for i in range(7):
        y = 0.42 + 0.055 * i; m = ("plastic-white", "cable-yellow", "plastic-white")[i % 3]; m = m if (ROOT / "materials" / m).exists() else "plastic-white"; x = X1 - 0.022; far = q.uniform(2.6, 5.2); w.append(pipe([(x, y, F + 2.02), (x, y + q.uniform(-0.03, 0.03), F + 2.2), (x - 0.03, y, UNDER - 0.012), (far, y + q.uniform(-0.05, 0.05), UNDER - 0.008 - 0.004 * (i % 2)), (far, y, DECK - 0.05)], 0.0042, m, 6, 0.06))
    join("storage-cables", w)
    c = [pipe([(2.17, 2.98, F + 2.355), (2.17, 2.98, UNDER - 0.03), (2.17, 0.0, UNDER - 0.03)], 0.0115), pipe([(2.39, 2.98, F + 2.355), (2.39, 2.98, UNDER - 0.055), (2.39, -0.3, UNDER - 0.055)], 0.0115)]; join("storage-copper", c)
