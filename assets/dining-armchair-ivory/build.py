"""Ivory linen armchair: a wide tub whose arms fall in one line from the back to the front, a deep seat of one piece, and a loose back cushion."""
from molded import *

MAT = "fabric-linen-ivory"


def body(X, Y, Z):
    s = 1 - 0.17 * (1 - ease(0.03, 0.34, Z)); x, y = X / s, (Y + 0.02) / s - 0.02                     # drawn in toward the floor
    tub = block(x, y, Z, (-0.475, -0.44, 0.035), (0.475, 0.44, 0.90), 0.12); top = 0.565 + 0.155 * ease(-0.40, 0.22, Y); tub = most(tub, Z - top, 0.085)
    hollow = block(X, Y, Z, (-0.312, -0.90, 0.30), (0.312, 0.285, 1.4), 0.075); tub = most(tub, -hollow, 0.055)
    crown = 0.022 * np.clip(1 - (X / 0.32) ** 2, 0, 1) * np.clip(1 - ((Y + 0.08) / 0.40) ** 2, 0, 1)
    seat = block(X, Y, Z, (-0.311, -0.435, 0.17), (0.311, 0.275, 0.415), 0.052) - crown; return np.minimum(tub, seat) + waves(X, Y, Z, 0.32, 0.0022, 2)


def cushion(X, Y, Z):
    a = math.radians(14); y0, z0 = 0.150, 0.405; u = (Y - y0) * math.cos(a) - (Z - z0) * math.sin(a); v = (Y - y0) * math.sin(a) + (Z - z0) * math.cos(a) - 0.205
    p = np.clip(1 - np.abs(X / 0.305) ** 3.2, 0, 1) * np.clip(1 - np.abs(v / 0.205) ** 3.0, 0, 1); half = 0.012 + 0.094 * p ** 0.42 * (1 - 0.12 * v / 0.2)
    edge = np.maximum(np.abs(X) - 0.300 - 0.006 * np.abs(v / 0.2) ** 4, np.abs(v) - 0.200 - 0.010 * np.abs(X / 0.3) ** 4); ang = np.arctan2(v, X); pull = 0.0045 * np.sin(ang * 23 + 2 * np.sin(ang * 5)) * np.exp(-((edge + 0.045) / 0.035) ** 2)
    return np.maximum((np.abs(u) - half) * 0.75, edge) * 0.8 + waves(X, Y, Z, 0.20, 0.0040, 5) + pull


def build():
    o = solid("chair", body, (-0.48, -0.45, 0), (0.48, 0.45, 0.75), MAT, 6500, 0.0085, hide=lambda c, n: n.z < -0.9 and c.z < 0.06)
    c = solid("cushion", cushion, (-0.32, -0.12, 0.38), (0.32, 0.32, 0.86), MAT, 3600, 0.0075)
    foot = lathe("foot", [(0, 0), (0.25, 0), (0.255, 0.004), (0.255, 0.045), (0, 0.045)], "plastic-black-matte", segments=32); world_uv(foot); foot.data.transform(Matrix.Translation((0, -0.02, 0)))
    join("chair", [o, foot]); fit = 0.4 / 0.4
