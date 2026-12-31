"""Tall storage cabinet of molded brown resin: two grooved doors that open, one shelf inside, and a lid that slopes a little to the front."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "plastic-cabinet-mauve"


def build():
    W, D, H, t = 1.40, 0.78, 1.72, 0.035; P = [box("floor", (-W / 2 + 0.01, -D / 2 + 0.05, 0), (W / 2 - 0.01, D / 2, 0.07), M, 0.006), box("back", (-W / 2 + 0.02, D / 2 - t, 0.06), (W / 2 - 0.02, D / 2, H - 0.06), M, 0.004)]
    for s in (-1, 1):
        o = grooved("side", D - 0.06, H - 0.12, t, M, 0.12); o.data.transform(Matrix.Translation((s * (W / 2 - t), 0.02, 0.06)) @ Matrix.Rotation(s * math.pi / 2, 4, "Z")); P.append(o)
        P.append(box("post", (min(s * W / 2, s * (W / 2 - 0.05)), -D / 2 + 0.050, 0), (max(s * W / 2, s * (W / 2 - 0.05)), -D / 2 + 0.115, H - 0.05), M, 0.006))
    P.append(extrude("lid", [(-D / 2 - 0.005, H - 0.085), (-D / 2 - 0.005, H - 0.035), (-D / 2 + 0.03, H - 0.022), (D / 2 - 0.02, H), (D / 2 + 0.005, H - 0.012), (D / 2 + 0.005, H - 0.085)], W + 0.03, M, axis="x", at=-W / 2 - 0.015, bevel=0.006)); P.append(box("shelf", (-W / 2 + t, -D / 2 + 0.14, 0.86), (W / 2 - t, D / 2 - t, 0.89), M, 0.004))
    body = fuse("body", P); body["role"] = "dynamic"; w = W / 2 - 0.012; h = H - 0.165
    for s, name in ((-1, "door-left"), (1, "door-right")):
        o = grooved("panel", w, h, 0.034, M, 0.115); o.data.transform(Matrix.Translation((s * (w / 2 + 0.004), 0, 0))); q = [o]
        q += [box("rail", (min(s * 0.004, s * (w + 0.004)), -0.041, z), (max(s * 0.004, s * (w + 0.004)), -0.030, z + 0.075), M, 0.003) for z in (0.0, h - 0.075)]
        q.append(prism("pull", [(0.028, 0.017, 0.075, 0.016), (0.052, 0.017, 0.075, 0.016), (0.058, 0.012, 0.070, 0.011)], "plastic-black-matte", center=(s * 0.055, 0.86), wall=True))
        o = fuse(name, q); edge = V((s * (w + 0.004), 0, 0)); o.data.transform(Matrix.Translation(-edge)); o.location = (edge.x, -D / 2 + 0.045, 0.078); o["role"] = "dynamic"
