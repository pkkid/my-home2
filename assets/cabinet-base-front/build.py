"""The front lower cabinet between the fridge and the range, with its counter, tile, and the steel sheet behind the range."""
from cabinetry import *
CX, CY = 3.115, 3.742; X = lambda x: CX - x; FACE = -0.304; FRAME = FACE + T; WALL = CY - 3.42; TOP, UNDER = 0.914, 0.874


def build():
    a, b = X(3.44), X(2.79); m = X(3.15); P, H = [], []
    P.append(board((a, FRAME, 0.082), (b, FRAME + T, UNDER - 0.0005), seed=1)); P.append(board((a, FRAME + 0.065, 0), (b, FRAME + 0.077, 0.0835), KICK, bevel=0))
    for x in (a, b - T): P.append(board((x, FRAME + 0.0185, 0.082), (x + T, WALL, UNDER - 0.0005), bevel=0, seed=2)); P.append(board((x, FRAME + 0.066, 0), (x + T, WALL, 0.0825), bevel=0, seed=3))
    for k, (p, q, s) in enumerate(((a + 0.014, m - 0.012, -1), (m + 0.012, b - 0.014, 1))):
        P.append(drawer(p, q, 0.690, 0.832, FACE, 5 + k)); H.append(pull((p + q) / 2, 0.761, FACE)); P.append(door(p + (0.004 if s < 0 else 0), q - (0.004 if s > 0 else 0), 0.100, 0.660, FACE, 8 + k))
        H.append(pull(q - 0.029 if s < 0 else p + 0.029, 0.555, FACE, True)); H.extend(hinges(p + 0.004 if s < 0 else q - 0.004, 0.1, 0.66, FRAME, s))
    finish("cabinets", P); finish("hardware", H)
    finish("counter", [slab("counter", a + 0.0015, b, -0.32, WALL, TOP, radius=(0.03, 0.03), offset=(0.31, 0.47)), board((a + 0.0015, WALL - 0.02, TOP - 0.0004), (b, WALL, TOP + 0.1), GRANITE, bevel=0.0025, seed=6)])
    t = tiles(X(3.4445), b + 0.002, TOP + 0.0985, 1.365, WALL - 0.008, TOP + 0.1); t.name = "backsplash"
    s = box("splash-steel", (X(4.205), WALL - 0.003, 0.90), (X(3.445), WALL, 1.31), "steel-brushed", bevel=0.001); world_uv(s)
