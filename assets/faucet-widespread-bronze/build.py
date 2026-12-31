"""Widespread faucet, oil-rubbed bronze with copper where hands rub it: a broad arched spout and two long levers curved like a swan's neck.
Origin: middle of the spout's foot on the counter."""
from bl.common import *
from bathkit import *

C, RUB = "metal-bronze-dark", "metal-bronze-worn"; X = 0.052


def collar(x, r, y=0.0): return turned("collar", [(r + 0.0060, 0.0), (r + 0.0062, 0.0016), (r + 0.0050, 0.0034), (r + 0.0030, 0.0042), (r + 0.0024, 0.0062), (r + 0.0008, 0.0085), (r - 0.0004, 0.0100), (r - 0.003, 0.0102)], C, segments=36, at=(x, y, 0))


def lever(name, k):
    base = turned("base", [(0.0158, 0.0092), (0.0152, 0.0120), (0.0138, 0.0200), (0.0128, 0.0290), (0.0126, 0.0360)], C, segments=32, at=(k * X, 0, 0))
    path = [(k * X, 0, 0.0330), (k * X, 0, 0.0460), (k * (X + 0.0030), -0.0005, 0.0570), (k * (X + 0.0125), -0.0015, 0.0655), (k * (X + 0.0270), -0.0020, 0.0675), (k * (X + 0.0420), 0.0, 0.0655), (k * (X + 0.0560), 0.0035, 0.0640), (k * (X + 0.0700), 0.0070, 0.0660), (k * (X + 0.0780), 0.0090, 0.0690)]
    P = spline(path, 26, closed=False); T = np.linspace(0, 1, 26); end = np.sqrt(np.clip(1 - np.clip((T - 0.90) / 0.101, 0, 1) ** 2, 0.02, 1)); fit = lambda v: np.interp(T, np.linspace(0, 1, len(v)), v) * end
    arm = sweep("arm", P, [oval(a, b, 22, p=2.1) for a, b in zip(fit([0.0126, 0.0122, 0.0116, 0.0108, 0.0098, 0.0094, 0.0100, 0.0108, 0.0106, 0.0098]), fit([0.0126, 0.0122, 0.0112, 0.0098, 0.0082, 0.0068, 0.0056, 0.0046, 0.0038, 0.0030]))], RUB, side=(0, k, 0), angle=65); return pivot(fuse(name, [base, arm], "dynamic"), (k * X, 0, 0.0095))


def build():
    line = [(0.0, 0.006), (0.0005, 0.035), (0.0010, 0.066), (-0.0020, 0.097), (-0.0110, 0.1225), (-0.0280, 0.1385), (-0.0490, 0.1420), (-0.0690, 0.1345), (-0.0840, 0.1215), (-0.0940, 0.1075), (-0.0985, 0.0985)]; P = spline(line, 34, closed=False); T = np.linspace(0, 1, 34)
    hw = np.interp(T, [0, 0.12, 0.35, 0.6, 0.85, 1], [0.0195, 0.0178, 0.0160, 0.0150, 0.0148, 0.0152]); ht = np.interp(T, [0, 0.12, 0.35, 0.6, 0.85, 1], [0.0180, 0.0160, 0.0128, 0.0100, 0.0088, 0.0094]); spout = sweep("spout", [(0, y, z) for y, z in P], [oval(a, b, 28, p=2.3) for a, b in zip(hw, ht)], RUB, caps=(False, False), angle=65)
    mouth = Vector((0, *P[-1])); t = (mouth - Vector((0, *P[-2]))).normalized(); lip = turned("lip", [(0.0062, -0.004), (0.0062, 0.0002), (0.0074, 0.0009), (0.0088, 0.0006), (0.0094, -0.0018)], C, segments=26, at=mouth, toward=t); lip.data.transform(Matrix.Translation(mouth) @ Matrix.Diagonal((1.58, 1, 1, 1)) @ Matrix.Translation(-mouth)); mesh = turned("mesh", [(0, -0.002), (0.0092, -0.002)], "rubber-black", segments=16, at=mouth, toward=t)
    lift = [turned("lift", [(0.0026, 0.0), (0.0026, 0.030), (0.0040, 0.0315), (0.0058, 0.0350), (0.0060, 0.0385), (0.0042, 0.0420), (0, 0.0430)], C, segments=16, at=(0, 0.0235, 0.0))]
    fuse("body", [collar(0, 0.0195), spout, lip, mesh] + [collar(k * X, 0.0160) for k in (-1, 1)] + lift, "dynamic"); lever("lever-left", -1); lever("lever-right", 1)
