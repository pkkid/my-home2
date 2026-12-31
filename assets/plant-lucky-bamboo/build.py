"""Dracaena sanderiana: bare ringed canes with a head of leaves, in a glazed pot with faint rings."""
from bl.common import *
from potted import *


def build():
    pot("glaze-slate", 0.046, 0.058, 0.115, ripple=7, segments=48); soil(0.102, 0.053, 5); B, S, C = Green(), Green(), Green(); r = random.Random(4); n = 8
    for k in range(n):
        a = k * GOLD; t = math.sqrt((k + 0.4) / n); out = Vector((math.cos(a), math.sin(a), 0)); H = r.uniform(0.29, 0.41) * (1.1 - 0.2 * t); foot = out * 0.030 * t + UP * 0.098; top = foot + UP * H + out * 0.050 * t + Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * 0.008
        L = smooth_line([foot, foot.lerp(top, 0.35) + out * -0.004, foot.lerp(top, 0.7) + out * 0.003, top], 14); C.stalk(L, 0.0048, 0.0042, 8, line=True); d = (Vector(L[-1]) - Vector(L[-3])).normalized(); e, d2 = S.stalk([top - d * 0.012, top + (d + out * 0.35) * 0.018, top + (d * 1.2 + out * 0.4) * 0.036], 0.0030, 0.0022, 6, 4); tuft(B, e, d2 + UP * 0.4, 9, 0.130, 0.018, 30 + k, droop=(0.5, 1.5), up=0.35)
        if k % 2: j = 5 + k % 3; p = Vector(L[j]); s = Vector((math.cos(a + 1.3), math.sin(a + 1.3), 0)); e, d2 = S.stalk([p, p + s * 0.012 + UP * 0.006, p + s * 0.018 + UP * 0.026], 0.0024, 0.0018, 5, 3); tuft(B, e, d2, 5, 0.075, 0.014, 60 + k, droop=(0.3, 0.9), up=0.5)
    B.done("leaves", "leaf-dracaena"); S.done("shoots", "stem-green"); C.done("canes", "cane-bamboo")
