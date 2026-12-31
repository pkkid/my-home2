"""The two doors between the guest room and the rec room. They run on a track in the head and slide into the wall on both sides. Brass finger pulls sit in the edges where they meet."""
from winkit import *

T, BRASS = 0.035, "metal-brass-antique"


def build():
    h = Hole("guest-doors"); w = h.w / 2 + 0.012; top = h.z1
    for k, s in ((1, -1), (2, 1)):                          # s: the side it stands on, and slides to
        x0, x1 = sorted((s * 0.0012, s * w)); d = leaf(f"leaf-{k}", x0, x1, 0.012, top - 0.030, T, panels=[(a, b, c, e) for a, b, c, e in six(x0, x1)]); q = []
        for y, out in ((0.0, -1), (T, 1)):
            q.append(box("p", (s * 0.004 if s > 0 else -0.044, y + out * 0.0012, 0.905), (0.044 if s > 0 else -0.004, y - out * 0.001, 0.965), BRASS, bevel=0.0006, role="dynamic")); q.append(box("p", (s * 0.024 - 0.011, y + out * 0.0016, 0.916), (s * 0.024 + 0.011, y + out * 0.0008, 0.954), "metal-black", bevel=0.0003, role="dynamic"))
        q.append(box("p", (min(s * 0.0002, s * 0.0016), 0.006, 0.900), (max(s * 0.0002, s * 0.0016), T - 0.006, 0.970), BRASS, bevel=0.0004, role="dynamic")); join(f"pull-{k}", q).parent = d; d.location = (0, -T / 2, 0)
    # the lining: two narrow boards on each side of the slot that the doors run in
    q = []
    for y0, y1 in ((-h.half, -T / 2 - 0.006), (T / 2 + 0.006, h.half)):
        for s in (-1, 1): x = sorted((s * h.w / 2, s * (h.w / 2 - 0.012))); q.append(box("j", (x[0], y0, 0), (x[1], y1, top), TRIM, bevel=0.0015))
        q.append(box("j", (h.x0 + 0.012, y0, top - 0.044), (h.x1 - 0.012, y1, top), TRIM, bevel=0.0015))
    join("jamb", q); q = [box("d", (min(s * (h.w / 2 - 0.0005), s * (h.w / 2 - 0.002)), -T / 2 - 0.006, 0), (max(s * (h.w / 2 - 0.0005), s * (h.w / 2 - 0.002)), T / 2 + 0.006, top), "metal-black", bevel=0) for s in (-1, 1)]
    q.append(box("d", (h.x0 + 0.012, -T / 2 - 0.006, top - 0.004), (h.x1 - 0.012, T / 2 + 0.006, top - 0.001), "metal-aluminum-satin", bevel=0)); join("slot", q); finish()
