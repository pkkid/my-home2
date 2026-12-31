"""The wall cabinet across the corner. y = 0 is the face of its frame, its sides run at 45 degrees along the walls."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

H, SIDE, BACK = 0.2157, 0.2157, 0.647


def slab5(z0, z1, inset=0.0, seed=0):
    k = inset; p = [(-H + k * 0.4, T), (H - k * 0.4, T), (0.4313 - k * 1.42, SIDE), (0, BACK - k * 1.42), (-0.4313 + k * 1.42, SIDE)]; o = mesh("deck", [(x, y, z) for z in (z0, z1) for x, y in p], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)], WHITE); world_uv(o); shift(o, seed); return o


def wall(a, b, seed):
    """An upright board between two points of the plan, 12 mm thick, inward."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); n = Vector((-d.y, d.x)) * 0.012; q = [a, b, b + n, a + n]; o = mesh("side", [(p.x, p.y, z) for z in (0, 0.762) for p in q], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], WHITE); world_uv(o); shift(o, seed); return o


def build():
    a, b, z0, z1 = -H + 0.014, H - 0.014, 0.016, 0.746; o = 0.012
    P = frame(-H, H, 0, 0.762, [(a + o, b - o, z0 + o, z1 - o)]) + [slab5(0, T, 0, 1), slab5(0.743, 0.762, 0, 2), slab5(0.252, 0.270, 0.0125, 3), slab5(0.500, 0.518, 0.0125, 4)]
    P += [wall((H, 0), (0.4313, SIDE), 5), wall((0.4313, SIDE), (0, BACK), 6), wall((0, BACK), (-0.4313, SIDE), 7), wall((-0.4313, SIDE), (-H, 0), 8)]
    P.append(crown([(-H, 0), (H, 0)], 0.748, (0.7071, 0.7071), (0.7071, -0.7071))); finish("cabinets", P)
    s = 0.050; D = [door(a, b, z0, z1, True, 3, stile=s, pane=True), pull(b - 0.026, z0 + 0.115, True)]; x0, x1, lo, hi = a + s, b - s, z0 + s, z1 - s
    D.append(board((-0.009, -0.0165, lo), (0.009, -0.0045, hi - 0.004), bevel=0.0018, seed=9)); D += [board((x0, -0.0160, z - 0.009), (x1, -0.0050, z + 0.009), bevel=0.0018, seed=10) for z in (0.261, 0.509)]
    at = (a, -0.003, 0.381); pivoted("door-1", D, at); pts = outline(a, b, z0, z1, s + 0.004, 0.052 if b - a > 0.25 else 0.036, 16)
    me = bpy.data.meshes.new("glass"); me.from_pydata([(x, -0.004, z) for x, z in pts], [], [tuple(range(len(pts)))]); g = add("glass", me, "glass-clear", role="glass"); pivoted("door-1-glass", [g], at, "glass"); H_ = cup_hinges(a + o, -1, z0, z1); finish("hardware", H_)
