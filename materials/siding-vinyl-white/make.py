#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Everything the outside of the house is covered with: siding, vented soffit, roof shingles, concrete, asphalt, deck boards, pavers.

    materials/siding-vinyl-white/make.py [id ...]       all of them, or only some

Shapes that are bigger than about 3 mm (laps, courses, gaps between boards and pavers) are real geometry in rooms/outside/."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
SRC = dict(source="made for this project", license="Original work")


def tint(shape, hexcode): return np.broadcast_to(rgb(hexcode), (*shape, 3)).astype(np.float32).copy()
def light(c, f): return srgb(np.clip(lin(c) * f[..., None], 0, 1))                       # makes a color lighter or darker the way light does


def siding():
    k = 1000; s = (1024, 2048); grain = cloud(s, k, 3, 0.05, 0.0009, 0.6, 26) + 0.5 * cloud(s, k, 4, 0.12, 0.002, 1.0, 14); grain = np.tanh(grain / 1.6)
    c = light(tint(s, "#e6e8e8"), 1 + 0.010 * cloud(s, k, 5, 0.7, 0.05, 1) + 0.006 * grain)
    save("siding-vinyl-white", c, relief(grain * 0.00005, k, 0.7), 0.47 + 0.05 * grain + 0.02 * cloud(s, k, 6, 0.5, 0.03, 1), (2.048, 1.024), "White vinyl siding with a faint pressed cedar grain along u. The laps are real, `laps` adds the soft line of shade under each",
         texels=k, laps=dict(pitch=0.102, bottom=-0.216, depth=0.014), **SRC)


def soffit():
    n = 512; size = 0.3048; k = n / size; y, x = np.mgrid[0:n, 0:n].astype(np.float32) + 0.5; u = (x / k) % 0.1016; d = np.minimum(u, 0.1016 - u)      # three ribs to a panel, grooves along v
    h = -0.005 * (1 - step(0.001, 0.007, d)); gx, gy = u - 0.0508, (y / k) % 0.0127 - 0.00635; ix = np.round(gx / 0.0127); hole = np.hypot(gx - ix * 0.0127, gy) - 0.0012; open_ = (1 - step(-0.0003, 0.0004, hole)) * (np.abs(ix) < 3.2)
    c = light(tint((n, n), "#e8e9e8"), 1 - 0.18 * (1 - step(0.0, 0.004, d))); c = mix(c, rgb("#4a4a4a"), open_)
    save("soffit-vinyl-vented", c, relief(h - 0.001 * open_, k, 0.8), 0.45 + 0.4 * open_, (size, size), "Vented white vinyl soffit: ribs of 0.10 m along v with rows of small holes", texels=round(k), **SRC)


def shingles(mid, palette, warm, seed, word):
    W, H, rows = 2048, 1024, 8; k = H / (rows * 0.143); s = (H, W); rng = np.random.default_rng(seed); p = H // rows; tone = np.zeros(s, np.float32); hue = np.zeros(s, np.float32); h = np.zeros(s, np.float32); yy = np.arange(p, dtype=np.float32)[:, None] + 0.5; x = np.arange(W, dtype=np.float32)[None] + 0.5
    for r in range(rows):
        t = np.zeros((p, W), np.float32); q = np.zeros((p, W), np.float32); z = np.zeros((p, W), np.float32); at = rng.uniform(0, 60)
        for a in np.cumsum(rng.uniform(0.16, 0.42, 14)):                                      # the lower layer changes shade in patches
            m = step(-3, 3, ((x - a * k + W / 2) % W) - W / 2) ; t += m * rng.normal(0, 0.10); q += m * rng.normal(0, 0.15)
        t -= t.mean(); q -= q.mean(); end = at + W - 30
        while at < end:                                                                       # the upper layer: teeth of random width, a little narrower at the top
            w = rng.uniform(0.09, 0.27) * k; w = min(w, end - at)
            if w > 40:
                lean = 0.05 * (p - yy); d = np.minimum(((x - at) % W) - lean, at + w - lean - (at + ((x - at) % W))); inside = step(-0.8, 0.8, d); v = rng.normal(0.10, 0.17); g = rng.normal(0, 0.3)
                t = t * (1 - inside) + v * inside; q = q * (1 - inside) + g * inside; z = np.maximum(z, inside * 0.0028); t -= 0.10 * step(-9, -0.5, d) * (1 - inside)
            at += w + rng.uniform(0.05, 0.19) * k
        t -= 0.24 * (1 - step(0, 26, yy)) * (1 - 0.35 * (z > 0.001)); t -= 0.55 * step(p - 3.5, p - 1.0, yy)      # the dark band that is printed below the edge above, and the cut edge
        tone[r * p:(r + 1) * p] = t; hue[r * p:(r + 1) * p] = q; h[r * p:(r + 1) * p] = z
    grain = cloud(s, k, seed + 1, 0.004, 0.0011, 0.2); big = cloud(s, k, seed + 2, 0.5, 0.05, 1.0); c = ramp(tone + 0.05 * big, palette, True); c = mix(c, c * rgb(warm) / rgb(warm).mean(), np.clip(0.25 + 0.55 * hue, 0, 1)); fleck = rng.random(s) < 0.035
    c = light(c, np.exp(0.20 * grain) * np.where(ndimage.gaussian_filter(fleck.astype(np.float32), 0.6) > 0.25, 1.7, 1)); h += 0.00035 * grain
    save(mid, c, relief(h, k, 0.7), 0.9 + 0.04 * grain, (W / k, H / k), f"Architectural asphalt shingles, {word}, clean and new. Eight courses of 0.143 m, the lower edge of a course is at v = 0", texels=round(k), **SRC)


def concrete():
    n = 2048; s = (n, n); k = 1024; sand = cloud(s, k, 21, 0.006, 0.0008, 0.3); trowel = cloud(s, k, 22, 0.30, 0.02, 1.4, 3, 20); big = cloud(s, k, 23, 1.2, 0.08, 1.2); pores = np.clip(cloud(s, k, 24, 0.008, 0.0014, 0) - 3.0, 0, 1)
    c = mix(tint(s, "#a19f98"), rgb("#b1aea6"), np.clip(0.5 + 0.28 * big, 0, 1)); c = light(c, np.exp(0.035 * sand + 0.03 * trowel) * (1 - 0.45 * pores))
    save("concrete-slab-gray", c, relief(0.00012 * sand + 0.0002 * trowel - 0.0012 * pores, k, 0.7), 0.82 + 0.03 * trowel + 0.03 * sand, (2, 2), "Smooth troweled concrete, light gray, clean. Porch slab and foundation", texels=k, **SRC)


def asphalt():
    n = 2048; k = 1024; s = (n, n); rng = np.random.default_rng(31); height = np.zeros(s, np.float32); tone = np.zeros(s, np.float32); big = cloud(s, k, 33, 1.0, 0.08, 1.2)
    for r0, r1, count in ((0.0030, 0.0055, 52000), (0.0014, 0.0030, 160000)):             # stones in tar, the big ones first
        x, y = rng.uniform(0, n, count), rng.uniform(0, n, count); seedmap = np.full((n + 128, n + 128), 255, np.uint8)
        for ox in (0, n):
            for oy in (0, n): px, py = (x + ox).astype(int) - 0, (y + oy).astype(int) - 0; m = (px < n + 128) & (py < n + 128); seedmap[py[m], px[m]] = 0
        d, lab = cv2.distanceTransformWithLabels(seedmap, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); d, lab = d[64:64 + n, 64:64 + n], lab[64:64 + n, 64:64 + n]; m = lab.max() + 1
        R = rng.uniform(r0, r1, m)[lab] * k; wob = 1 + 0.16 * cloud((n, n), k, 35, 0.006, 0.0012, 0.4); dome = np.sqrt(np.clip(1 - (d * wob / R) ** 2, 0, 1)); hh = dome * R / k * 0.42 + rng.normal(0, 0.0003, m)[lab]; over = (hh > height) & (dome > 0.05); height = np.where(over, hh, height); tone = np.where(over, rng.normal(0, 1, m)[lab], tone)
    height = np.roll(height, 64, (0, 1)); tone = np.roll(tone, 64, (0, 1)); height = height.astype(np.float32); top = height / np.percentile(height, 98); fine = cloud(s, k, 34, 0.004, 0.001, 0.2)
    c = mix(tint(s, "#303032"), rgb("#5c5c5d"), np.clip(top * 0.9, 0, 1)); c = light(c, np.exp(0.17 * tone * (top > 0.2) + 0.08 * fine + 0.05 * big))
    save("asphalt-driveway", c, relief(height * 0.8, k, 0.9), np.clip(0.88 - 0.10 * top + 0.03 * fine, 0, 1), (2, 2), "Dark gray asphalt with small stones, clean, no stains", texels=k, normal_strength=0.8, **SRC)


def decking():
    W, H = 2048, 480; k = H / 0.56; s = (H, W); row = np.arange(H)[:, None] // 120; out = [np.zeros(s, np.float32) for _ in range(3)]
    for r in range(4):                                                                    # four boards, each with its own grain and shade
        warp = cloud(s, k, 50 + r, 0.9, 0.05, 1.4, 6) * 9; y, x = np.mgrid[0:H, 0:W].astype(np.float32); fine = cloud(s, k, 60 + r, 0.03, 0.0010, 0.5, 40); g = at(cloud(s, k, 70 + r, 0.05, 0.0016, 0.8, 30), y + warp, x); streak = cloud(s, k, 80 + r, 0.16, 0.008, 1.0, 18)
        for o, v in zip(out, (np.tanh(0.6 * fine + 0.7 * g), streak, np.full(s, (0.0, 0.32, -0.36, 0.1)[r], np.float32))): o[row[:, 0] == r] = v[row[:, 0] == r]
    grain, streak, shade = out; t = 0.55 * grain + 0.45 * streak + 1.2 * shade; c = ramp(t, [(-2.2, "#75767a"), (-0.7, "#838589"), (0.7, "#909296"), (2.2, "#9d9fa2")], True)
    save("decking-composite-gray", c, relief(grain * 0.00016, k, 0.6), 0.62 + 0.05 * grain, (W / k, H / k), "Gray composite deck boards with a pressed wood grain along u, four different boards of 0.14 m along v", texels=round(k), **SRC)


def pavers():
    n = 1024; s = (n, 2 * n); k = 1024; sand = cloud(s, k, 91, 0.005, 0.0009, 0.2); mott = cloud(s, k, 92, 0.09, 0.008, 0.9); big = cloud(s, k, 93, 0.5, 0.10, 0.8); half = np.arange(2 * n)[None] >= n; pits = np.clip(cloud(s, k, 94, 0.006, 0.0013, 0) - 2.3, 0, 1)
    red = ramp(0.3 * mott + 0.75 * big, [(-2.4, "#8a6c63"), (-0.4, "#95786e"), (0.6, "#9d8177"), (2.4, "#9f8c84")], True); gray = ramp(0.3 * mott + 0.75 * big, [(-2.4, "#807f7c"), (0, "#8f8d8a"), (2.4, "#9d9a96")], True)
    c = np.where(half[..., None], gray, red).astype(np.float32); c = light(c, np.exp(0.10 * sand) * (1 - 0.4 * pits))
    save("paver-concrete-mixed", c, relief(0.00025 * sand - 0.001 * pits, k, 0.7), 0.86 + 0.03 * sand, (2, 1), "Concrete pavers: muted red in the left meter, gray in the right one. Every paver takes its own spot", texels=k, **SRC)


def gravel():
    n = 1024; k = 1024; s = (n, n); rng = np.random.default_rng(61); height = np.zeros(s, np.float32); tone = np.zeros(s, np.float32); hue = np.zeros(s, np.float32); y, x = np.mgrid[0:n, 0:n].astype(np.float32); wx, wy = 5 * cloud(s, k, 62, 0.03, 0.004, 1), 5 * cloud(s, k, 63, 0.03, 0.004, 1)
    for lo, hi, count in ((0.005, 0.009, 9000), (0.009, 0.017, 5200)):                    # crushed stone: pieces with flat broken sides, the big ones on top
        for cx, cy, r, t, h, base, tx, ty in zip(rng.uniform(0, n, count), rng.uniform(0, n, count), rng.uniform(lo, hi, count) * k, rng.normal(0, 1, count), rng.normal(0, 1, count), rng.uniform(0, 0.012, count), rng.normal(0, 0.3, count), rng.normal(0, 0.3, count)):
            m = int(r * 1.3) + 2; iy, ix = (np.arange(int(cy) - m, int(cy) + m) % n)[:, None], (np.arange(int(cx) - m, int(cx) + m) % n)[None]; dy, dx = np.mgrid[-m:m, -m:m].astype(np.float32); d = np.full(dx.shape, -9e9, np.float32); a = rng.uniform(0, 6.28)
            for i in range(rng.integers(5, 8)): q = a + i * 6.28 / 6 + rng.normal(0, 0.22); d = np.maximum(d, (dx + wx[iy, ix] * 0.3) * np.cos(q) + (dy + wy[iy, ix] * 0.3) * np.sin(q) - r * rng.uniform(0.62, 1.0))
            z = base + np.minimum(-d / k * 1.6, r / k * 0.7 + (dx * tx + dy * ty) / k); over = (d < 0) & (z > height[iy, ix]); height[iy, ix] = np.where(over, z, height[iy, ix]); tone[iy, ix] = np.where(over, t, tone[iy, ix]); hue[iy, ix] = np.where(over, h, hue[iy, ix])
    fine = cloud(s, k, 64, 0.004, 0.001, 0.4); top = np.clip(height / 0.016, 0, 1); c = ramp(tone + 0.25 * fine, [(-2, "#5d5e5f"), (-0.5, "#7e7e7c"), (0.6, "#96958f"), (2, "#b1afa8")], True); c = mix(c, c * rgb("#8d857a") / rgb("#8d857a").mean(), np.clip(0.3 + 0.4 * hue, 0, 1)); c = light(c, 0.45 + 0.55 * step(0.0, 0.5, top))
    save("gravel-crushed-gray", c, relief(height, k, 0.8), 0.86 + 0.03 * fine, (1, 1), "Gray crushed stone of 1 to 3 cm", texels=k, normal_strength=0.9, **SRC)


ALL = {"gravel-crushed-gray": gravel, "siding-vinyl-white": siding, "soffit-vinyl-vented": soffit, "concrete-slab-gray": concrete, "asphalt-driveway": asphalt, "decking-composite-gray": decking, "paver-concrete-mixed": pavers,
       "shingle-architectural-charcoal": lambda: shingles("shingle-architectural-charcoal", [(-0.55, "#212224"), (-0.2, "#333436"), (0.05, "#444547"), (0.35, "#595a5c")], "#565350", 41, "charcoal"),
       "shingle-architectural-brown": lambda: shingles("shingle-architectural-brown", [(-0.55, "#3c352f"), (-0.2, "#5f554c"), (0.05, "#776c63"), (0.35, "#978a7d")], "#7a6e64", 47, "weathered brown")}
if __name__ == "__main__":
    for mid in sys.argv[1:] or ALL: ALL[mid]()
