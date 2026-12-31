#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""What the outside of the house is covered with: tan siding, painted block, field stones, brown composite boards.

    materials/outside-siding-tan/make.py [id ...]       all of them, or only some

Laps, stones, and gaps between boards are real geometry in rooms/outside/."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
SRC = dict(source="made for this project", license="Original work")
def tint(shape, hexcode): return np.broadcast_to(rgb(hexcode), (*shape, 3)).astype(np.float32).copy()
def light(c, f): return srgb(np.clip(lin(c) * f[..., None], 0, 1))


def siding():
    k = 1000; s = (1024, 2048); grain = cloud(s, k, 3, 0.05, 0.0009, 0.6, 26) + 0.5 * cloud(s, k, 4, 0.12, 0.002, 1.0, 14); grain = np.tanh(grain / 1.6)
    c = light(tint(s, "#ac9f8f"), 1 + 0.014 * cloud(s, k, 5, 0.7, 0.05, 1) + 0.010 * grain)
    save("outside-siding-tan", c, relief(grain * 0.00005, k, 0.7), 0.50 + 0.05 * grain + 0.02 * cloud(s, k, 6, 0.5, 0.03, 1), (2.048, 1.024), "Tan vinyl siding with a faint pressed cedar grain along u. The laps are real, `laps` adds the soft line of shade under each",
         texels=k, laps=dict(pitch=0.102, bottom=-0.3, depth=0.014), **SRC)


def block():
    """Painted concrete block, 0.406 by 0.203, four courses of four blocks. The paint fills the joints until they are shallow grooves."""
    W, H = 2048, 1024; k = W / 1.624; s = (H, W); col, row, u, v, px, py = grid(s, 4, 4, 0.5); d = np.minimum(np.minimum(u, px - u), np.minimum(v, py - v)) / k; d = d + 0.0012 * cloud(s, k, 10, 0.05, 0.006, 1)
    joint = 1 - step(0.002, 0.007, d); pores = np.clip(cloud(s, k, 11, 0.010, 0.0022, 0.4) - 1.5, 0, 1); sand = cloud(s, k, 12, 0.006, 0.0012, 0.4); big = cloud(s, k, 13, 0.8, 0.06, 1.2); one = each(16, 5)[(row * 4 + col)]
    c = light(tint(s, "#cdc6b4"), np.exp(0.018 * big + 0.012 * one + 0.010 * sand - 0.10 * joint - 0.10 * pores)); h = -0.0035 * joint - 0.0009 * pores + 0.00010 * sand + 0.0004 * one
    save("outside-block-cream", c, relief(h, k, 0.7), 0.66 + 0.03 * sand, (1.624, 0.812), "Concrete block painted cream, a course every 0.203 m, a bed joint on v = 0", texels=round(k), **SRC)


STONES = ["#7d6752", "#8a7460", "#9a8469", "#5d5651", "#6f665f", "#a08d72", "#75563f", "#87807a", "#544840", "#93795a", "#6a5a4b", "#7f7468", "#8d6a4c", "#4f4c4a", "#a3957f", "#776250"]
def stones():
    """Sixteen stones side by side, half a meter each. Every stone of the wall is cut from one of them."""
    n = 2048; k = n / 2.0; s = (n, n); y, x = np.mgrid[0:n, 0:n] // (n // 4); i = y * 4 + x; vein = cloud(s, k, 21, 0.14, 0.004, 1.2, 5, 25); mott = cloud(s, k, 22, 0.12, 0.004, 1.0); fine = cloud(s, k, 23, 0.008, 0.0010, 0.4); chip = cloud(s, k, 24, 0.07, 0.006, 1.6)
    c = np.array([rgb(q) for q in STONES], np.float32)[i]; other = np.array([rgb(q) for q in STONES[5:] + STONES[:5]], np.float32)[i]; c = mix(c, other, np.clip(0.14 + 0.10 * chip + 0.08 * vein, 0, 0.45)); c = light(c, np.exp(0.05 * mott + 0.05 * vein + 0.07 * fine + 0.05 * chip))
    save("outside-fieldstone", c, relief(0.0026 * chip + 0.0009 * mott + 0.00022 * fine, k, 0.8), 0.84 + 0.04 * fine, (2, 2), "Sixteen kinds of brown, tan, and gray field stone, half a meter each. The stones are real geometry", texels=round(k), **SRC)


def mortar():
    n = 512; k = 1024; s = (n, n); f = cloud(s, k, 30, 0.006, 0.001, 0.3); b = cloud(s, k, 31, 0.1, 0.01, 1)
    save("outside-mortar-brown", light(tint(s, "#6b6158"), np.exp(0.09 * f + 0.05 * b)), relief(0.0003 * f + 0.0008 * b, k, 0.8), 0.92 + 0.02 * f, (0.5, 0.5), "Sandy gray brown mortar between the field stones", texels=k, **SRC)


def decking():
    W, H = 2048, 480; k = H / 0.56; s = (H, W); row = np.arange(H)[:, None] // 120; out = [np.zeros(s, np.float32) for _ in range(3)]
    for r in range(4):
        warp = cloud(s, k, 50 + r, 0.9, 0.05, 1.4, 6) * 9; y, x = np.mgrid[0:H, 0:W].astype(np.float32); fine = cloud(s, k, 60 + r, 0.03, 0.0010, 0.5, 40); g = at(cloud(s, k, 70 + r, 0.05, 0.0016, 0.8, 30), y + warp, x); streak = cloud(s, k, 80 + r, 0.16, 0.008, 1.0, 18)
        for o, v in zip(out, (np.tanh(0.6 * fine + 0.7 * g), streak, np.full(s, (0.0, 0.25, -0.30, 0.1)[r], np.float32))): o[row[:, 0] == r] = v[row[:, 0] == r]
    grain, streak, shade = out; c = ramp(0.55 * grain + 0.45 * streak + 1.1 * shade, [(-2.2, "#665a51"), (-0.7, "#75685d"), (0.7, "#83756a"), (2.2, "#918277")], True)
    save("outside-decking-brown", c, relief(grain * 0.00016, k, 0.6), 0.64 + 0.05 * grain, (W / k, H / k), "Warm gray brown composite deck boards, pressed wood grain along u, four different boards of 0.14 m along v", texels=round(k), **SRC)


ALL = {"outside-siding-tan": siding, "outside-block-cream": block, "outside-fieldstone": stones, "outside-mortar-brown": mortar, "outside-decking-brown": decking}
if __name__ == "__main__":
    for mid in sys.argv[1:] or ALL: ALL[mid]()
