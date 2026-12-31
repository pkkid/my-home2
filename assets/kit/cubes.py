"""Black-brown cube shelving: thick outer boards, thin inner ones, open at the back. All units share the same compartments, 0.33 x 0.33 clear."""
from famkit import *

W, IN, OPEN = "wood-black-brown-foil", 0.016, 0.330


def unit(cols, rows, size):
    """Returns the boards and a function that gives the middle of a compartment and the top of its floor: at(column from the left, row from the top)."""
    w, d, h = size; tx, tz = (w - cols * OPEN - (cols - 1) * IN) / 2, (h - rows * OPEN - (rows - 1) * IN) / 2; y0, y1 = -d / 2, d / 2; parts = []; n = [0]
    def b(lo, hi, along, e=0.0011): n[0] += 1; parts.append(board("b", lo, hi, W, along, n[0] * 7 + cols, bevel=e))
    b((-w / 2, y0, h - tz), (w / 2, y1, h), "x"); b((-w / 2, y0, 0), (w / 2, y1, tz), "x")
    for s in (-1, 1): a, c = sorted((s * w / 2, s * (w / 2 - tx))); b((a, y0, tz + 0.0002), (c, y1, h - tz - 0.0002), "z")
    X = [-w / 2 + tx + i * (OPEN + IN) for i in range(cols)]; Z = [tz + i * (OPEN + IN) for i in range(rows)]
    for z in Z[1:]: b((-w / 2 + tx, y0 + 0.0015, z - IN), (w / 2 - tx, y1 - 0.0015, z), "x", 0.0008)
    for x in X[1:]:
        for z in Z: b((x - IN, y0 + 0.0015, z), (x, y1 - 0.0015, z + OPEN), "z", 0.0008)
    return parts, lambda c, r: (X[c] + OPEN / 2, Z[rows - 1 - r])


KNOB = [(0.0, 0.0), (0.0042, 0.0), (0.0042, 0.0090), (0.0050, 0.0105), (0.0072, 0.0118), (0.0080, 0.0135), (0.0080, 0.0178), (0.0072, 0.0192), (0.0050, 0.0199), (0.0, 0.0201)]


def knob(x, y, z): return place(lathe("knob", KNOB, "metal-nickel-brushed", segments=20, role="dynamic"), (x, y, z), (0, -1, 0))


def insert(x, z, d, seed, knobs, split=1):
    """A cabinet insert in one compartment: a thin frame that shows as a fine line, and one door or two drawers. knobs: x offsets from the middle."""
    y = -d / 2 + 0.0040; g = 0.0022; parts, metal = [], []; h = (OPEN - g * (split + 1)) / split; w = OPEN / 2 - g
    parts.append(board("back", (x - OPEN / 2, y + 0.017, z), (x + OPEN / 2, y + 0.0185, z + OPEN), W, "x", seed + 40, bevel=0))      # what one sees through the gaps
    for i in range(split):
        a = z + g + i * (h + g); parts.append(board("front", (x - w, y, a), (x + w, y + 0.0165, a + h), W, "x" if split > 1 else "z", seed + i * 3, bevel=0.0009)); metal.append(knob(x + knobs, y, a + h / 2))
    return parts, metal


def shelves(cols, rows, size, skip=()):
    """The compartments as asset.json wants them, named cube-<row><column>, plus the top."""
    w, d, h = size; tx, tz = (w - cols * OPEN - (cols - 1) * IN) / 2, (h - rows * OPEN - (rows - 1) * IN) / 2; out = [{"name": "top", "z": h, "min": [round(-w / 2, 4), -d / 2], "max": [round(w / 2, 4), d / 2], "clear": 0.5}]
    for r in range(rows):
        for c in range(cols):
            if (r, c) in skip: continue
            x = -w / 2 + tx + c * (OPEN + IN); out.append({"name": f"cube-{r + 1}{c + 1}", "z": round(tz + (rows - 1 - r) * (OPEN + IN), 4), "min": [round(x, 4), -d / 2], "max": [round(x + OPEN, 4), d / 2], "clear": OPEN})
    return out
