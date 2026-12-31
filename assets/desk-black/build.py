"""A plain black-brown desk. The front (-Y) is the side where somebody sits. Same foil as the shelves."""
from famkit import *
from drawer import things, tray


def build():
    M = "wood-black-brown-foil"; X, Y, H, T = 1.65, 0.75, 0.75, 0.034; parts = [board("top", (-X / 2, -Y / 2, H - T), (X / 2, Y / 2, H), M, "x", 3, bevel=0.0025)]
    for k, s in enumerate((-1, 1)):
        x = s * (X / 2 - 0.012); parts.append(board("end", (min(x, x - s * 0.034), -Y / 2 + 0.020, 0.030), (max(x, x - s * 0.034), Y / 2 - 0.012, H - T), M, "z", 5 + k, bevel=0.002))
        for y in (-Y / 2 + 0.055, Y / 2 - 0.047): parts.append(board("foot", (x - s * 0.017 - 0.0165, y - 0.024, 0), (x - s * 0.017 + 0.0165, y + 0.024, 0.0305), M, "z", 9 + k, bevel=0.0015))
    a = X / 2 - 0.046
    parts += [board("back", (-a, Y / 2 - 0.050, 0.300), (a, Y / 2 - 0.032, H - T), M, "x", 11, bevel=0.0015)]; y, x0, x1, z = -Y / 2 + 0.040, 0.02, 0.62, H - T      # the drawer sits beside the pushed-in chair, and the rail stops on both sides of it
    parts += [board("rail", (p, y, z - 0.050), (q, y + 0.018, z), M, "x", 12, bevel=0.0015) for p, q in ((-a, x0 - 0.003), (x1 + 0.003, a))] + [board("runner", (p, y + 0.004, z - 0.088), (q, y + 0.47, z), M, "y", 13, bevel=0.001) for p, q in ((x0 - 0.020, x0 - 0.003), (x1 + 0.003, x1 + 0.020))]
    c = (x0 + x1) / 2; D = tray(0.578, 0.44, 0.066, y + 0.017, z - 0.080, M) + things((-0.10, y + 0.17, z - 0.071)); [o.data.transform(Matrix.Translation((c, 0, 0))) for o in D]
    D += [board("front", (x0, y - 0.001, z - 0.090), (x1, y + 0.017, z - 0.003), M, "x", 14, bevel=0.0015), rod("pull", [(c - 0.06, y - 0.0005, z - 0.047), (c - 0.06, y - 0.020, z - 0.047), (c + 0.06, y - 0.020, z - 0.047), (c + 0.06, y - 0.0005, z - 0.047)], 0.0035, "metal-black-powder", segments=10, role="dynamic")]
    fuse("drawer", D)["role"] = "dynamic"
    fuse("desk", parts)
