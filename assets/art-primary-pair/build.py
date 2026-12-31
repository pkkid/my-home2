"""Two landscapes side by side in a white mat with black cut edges, a wide stepped black frame. In the place of family photos."""
import importlib.util, pathlib
s = importlib.util.spec_from_file_location("artkit", pathlib.Path(__file__).resolve().parents[1] / "art-kit" / "kit.py"); kit = importlib.util.module_from_spec(s); s.loader.exec_module(kit)


def build():
    W, H, w, y = .62, .47, .060, .020; P = [(0, 0), (0, .026, .002), (.006, .031, .002), (.018, .035, .003), (.030, .031, .002), (.034, .026, .001), (.048, .025, .002), (.055, .022, .001), (.060, .022, .001), (.060, y)]
    parts = [kit.ring("frame", (-W / 2, -H / 2, W / 2, H / 2), P, "paint-black-wood"), kit.slab("mat", W - 2 * w + .002, H - 2 * w + .002, y - .003, y, "paint-efeee9"), kit.slab("backing", W - .05, H - .05, .0012, .0035, "cardboard-gray")]
    for k, x in ((1, -.095), (2, .095)):
        parts.append(kit.slab("line", .163, .211, y - .001, y + .0004, "paint-black-wood", center=(x, 0))); parts.append(kit.picture("picture", .155, .203, y + .0006, f"art-primary-pair-{k}", box_=((x - .0775, -.1015, x + .0775, .1015), (0, 0, 1, 1))))
    kit.finish(parts, "art", "shell"); kit.slab("glass", W - 2 * w + .001, H - 2 * w + .001, y + .0012, y + .0026, "glass-clear", role="glass")
