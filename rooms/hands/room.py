"""The visitor's right hand, one for every kind of thing it holds. It is never baked and belongs to no room."""
from bl.house import *


def extras(C):
    for kind in ("drink", "remote", "dart", "burger", "edge", "open", "rung"):
        p = Placed(dict(id=f"hand-{kind}", asset=f"hand-{kind}", position=[0, 0, 0], rotation=0), "hands", None, "hands")
        for o in p.objects.values(): o["role"] = "dynamic"; o["use"] = True; o.pop("atlas", None)
