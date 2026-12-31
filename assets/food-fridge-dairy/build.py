"""Six cups of yogurt in two rows, one more on top, and two flat tubs stacked beside them."""
from groceries import *


def tub(label, r, h, at, z, lid):
    P = [tube_bottle("tub", [(0.0, 0.0014), (r * 0.84, 0.0014), (r * 0.88, 0.0), (r * 0.92, 0.0020), (r, h - 0.009)], "plastic-white"), tube_bottle("lid", [(r + 0.0010, h - 0.0120), (r + 0.0030, h - 0.0116), (r + 0.0032, h - 0.0020), (r + 0.0018, h), (r - 0.0040, h), (r - 0.0058, h - 0.0018), (0.0, h - 0.0018)], lid)]
    w = 0.046 * r / 0.054; k = 0.62 if label == "hummus" else 0.476; P.append(picture(label, [(-w, -w * k, h - 0.0014), (w, -w * k, h - 0.0014), (w, w * k, h - 0.0014), (-w, w * k, h - 0.0014)])); a, b = 0.012, h - 0.016; c = lambda q: r * (0.92 + 0.08 * (q - 0.002) / (h - 0.011)) + 0.0003; P.append(wrap(label, c(a), a, b, 46 * (b - a) / 0.028, r1=c(b)))
    [o.data.transform(Matrix.Translation((*at, z))) for o in P]; return P


def build():
    P = []
    for i in range(6): x, y = -0.1105 + 0.0775 * (i % 3) * 0.99, -0.040 + 0.079 * (i // 3); P += cup("strawberry" if i in (0, 1, 3) else "blueberry", at=(x, y))
    P += cup("strawberry", at=(-0.072, -0.034), z=0.0788); P += tub("hummus", 0.050, 0.052, (0.0985 + 0.010, -0.020), 0.0, "plastic-red-gloss") + tub("cream-cheese", 0.048, 0.044, (0.1065, -0.018), 0.0522, "plastic-blue-satin")
    together("dairy", P, "dynamic")
