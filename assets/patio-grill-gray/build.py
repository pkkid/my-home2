"""Gas grill with a gray lid and gray cabinet, the same build as grill-gas-black in other colors."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("grill", pathlib.Path(__file__).resolve().parents[1] / "grill-gas-black/build.py"); grill = importlib.util.module_from_spec(s); s.loader.exec_module(grill)
grill.LID, grill.PAINT, grill.CAST = "enamel-putty-outdoor", "metal-paint-gray", "metal-paint-gray"


def build(): grill.build()
