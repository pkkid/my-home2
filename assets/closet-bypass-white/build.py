"""The closet of bedroom 3: two white six-panel doors that pass each other under a track, with dark oblong finger pulls. The closet is at y < 0, the bedroom at y > 0."""
from winkit import *

T = 0.035


def build():
    h = Hole("closet-bedroom-3-doors"); top = h.z1; w = h.w / 2 + 0.018; z1 = top - 0.032; q = []
    for k, (x0, y) in enumerate(((h.x0 + 0.003, 0.008), (h.x1 - 0.003 - w, -0.036))):      # the left one, seen from the closet, is on the side of the bedroom
        d = leaf(f"panel-{k + 1}", x0, x0 + w, 0.012, z1, T, panels=six(x0, x0 + w)); x = x0 + 0.050 if not k else x0 + w - 0.050; m = "metal-black"
        parts = [box("p", (x - 0.012, yy + out * 0.0014, 0.885), (x + 0.012, yy - out * 0.001, 0.975), m, bevel=0.0007, role="dynamic") for yy, out in ((0.0, -1), (T, 1))]; join(f"pull-{k + 1}", parts).parent = d; d.location = (0, y, 0)
    box("track", (h.x0 + 0.001, -0.042, top - 0.014), (h.x1 - 0.001, 0.046, top - 0.002), "metal-aluminum-satin", bevel=0.001)
    for y0, y1 in ((0.046, 0.056), (-0.056, -0.046)): box("header", (h.x0 + 0.001, y0, top - 0.046), (h.x1 - 0.001, y1, top - 0.001), "paint-trim-white", bevel=0.002)      # hides the track and the gap over the doors
    join("guide", [box("g", (-0.022, -0.040, 0), (0.022, 0.047, 0.004), "plastic-white", bevel=0.001, role="dynamic"), box("g", (-0.020, 0.0000, 0.003), (0.020, 0.0070, 0.030), "plastic-white", bevel=0.001, role="dynamic")]); finish()
