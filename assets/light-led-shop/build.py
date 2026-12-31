"""White shop light with two bright strips, on two short chains."""
from cellarkit import *


def build():
    W = "paint-trim-white"; parts = [box("pan", (-0.56, -0.055, -0.112), (0.56, 0.055, -0.092), W, 0.004), box("rib", (-0.545, -0.018, -0.094), (0.545, 0.018, -0.080), W, 0.004)]
    for s in (-1, 1): parts.append(box("cap", (s * 0.548, -0.055, -0.130), (s * 0.56, 0.055, -0.092), "plastic-black-matte", 0.003))
    join("body", parts); links = []
    for i, y in enumerate((-0.028, 0.028)): t = box(f"tube-{i + 1}", (-0.546, y - 0.013, -0.134), (0.546, y + 0.013, -0.1125), "bulb-warm", 0.006, role="light")
    for x in (-0.40, 0.40): links += [tube("c", [Vector((x + 0.0, 0, 0)), Vector((x + 0.002, 0, -0.040)), Vector((x, 0, -0.081))], [0.0018] * 3, "steel-galvanized", segments=6, role="dynamic")]
    join("chains", links)
