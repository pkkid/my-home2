"""The same five pieces, folded and stacked: jeans, a towel, a sweater, a shirt, and a white T-shirt."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "closet-kit"))
from things import pile


def build():
    pile([(0.268, 0.215, 0.0085, "cloth-denim-blue", True), (0.264, 0.210, 0.0095, "towel-terry-white", True), (0.258, 0.205, 0.0120, "knit-wool-teal", False), (0.254, 0.205, 0.0065, "cloth-oxford-blue", True), (0.248, 0.200, 0.0060, "jersey-white", True)], "folded", 11, 0.035)
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH": o["role"] = "dynamic"; print("size", [round(v, 3) for v in o.dimensions])
