"""What makes clothes interesting to look at: creases, washed denim, checks, prints, color blocks, quilting, cables, stripes and pockets on trousers.

Everything is painted in 3D on the finished clothes (see cloth.draw). A field works on all texels of the picture at once. Heights are in millimeters.
"""
import numpy as np
from scipy import ndimage
from art import picture
from rig import IX
from skin import noise, rgb, smooth

band = lambda x, at, wide: np.exp(-((x - at) / wide) ** 2)


class Look:
    """p, n: place and direction of every texel. flat: its place on the cloth laid out flat, in mm. top, legs, sleeve: which texels belong to them. edge: mm to the next seam."""
    def __init__(self, p, n, flat, mm, tops, legs, sleeve, edge, J, k): self.p, self.n, self.flat, self.mm, self.tops, self.legs, self.sleeve, self.edge, self.J, self.k = p, n, flat, mm, tops, legs, sleeve, edge, J, k; least = lambda s, plain: p[s][:, 2].min() if s.any() else plain; self.low = least(legs, J("shin_l")[2]); self.hem = least(tops & ~sleeve, J("hips")[2])      # swimwear has no such pieces

    def leg(self):
        """Place on a trouser leg: how far around from its outer side, in mm (forward is negative), and height."""
        p, J = self.p, self.J; z = p[:, 2]; zs = [J("foot_l")[2], J("shin_l")[2], J("thigh_l")[2]]; cx, cy = (np.interp(z, zs, [J(b)[i] for b in ("foot_l", "shin_l", "thigh_l")]) for i in (0, 1)); x, y = np.abs(p[:, 0]) - cx, p[:, 1] - cy; return np.arctan2(y, x) * np.hypot(x, y) / self.k * 1000, z

    def creases(self, top, bottom):
        """Folds where cloth bends or has too much length. Returns their height."""
        p, k, J = self.p, self.k, self.J; h = np.zeros(len(p)); z = p[:, 2]
        def fold(s, size, seed, tilt=0.0, flat=0.30, sharp=0.5): q = p[s] * [flat, flat, 1]; q[:, 2] += tilt * (p[s][:, 1] + 0.4 * np.abs(p[s][:, 0])); return np.exp(-(noise(q, size * k, seed, 1) / sharp) ** 2)
        def rays(s, at, size, seed): d = np.column_stack([np.abs(p[s][:, 0]) - at[0], z[s] - at[1]]); r = np.hypot(*d.T); a = np.arctan2(d[:, 1], d[:, 0]); q = np.column_stack([a * 0.30, r * 0.5, 0.2 * np.sign(p[s][:, 0]) + 0.5 * np.sign(p[s][:, 1])]); return np.exp(-(noise(q, 0.075, seed, 2) / 0.4) ** 2) * np.exp(-(r / (size * k)) ** 2) * smooth(0.01, 0.05, r)
        s = self.legs; a = bottom.get("crumple", 1.0); zz = z[s] - self.low; kn = J("shin_l")[2]; th = J("thigh_l")[2]; stack = bottom.get("stack", 1.0)
        h[s] = a * (5.0 * stack * fold(s, 0.058, 91, 0.5) * np.exp(-(zz / (0.13 * k)) ** 2) + 3.2 * fold(s, 0.060, 92, -0.4) * band(z[s], kn, 0.075 * k) + (1.3 if bottom.get("jean") else 0.8) * rays(s, (0.0, th - 0.05 * k), 0.15, 93) + 1.6 * fold(s, 0.11, 94, 0.9))
        if bottom.get("drape"): q = p[s] * [1, 1, 0.12]; h[s] += bottom["drape"] * 2.0 * np.exp(-(noise(q, 0.055 * k, 95, 1) / 0.5) ** 2) * smooth(th, kn, z[s])
        a = top.get("crumple", 1.0); s = self.tops & self.sleeve
        if s.any(): lo = z[s].min(); el = J("fore_l")[2]; h[s] = a * (4.6 * fold(s, 0.048, 96, 0.4) * np.exp(-((z[s] - lo) / (0.075 * k)) ** 2) * (top["cut"] == "long") + 3.4 * fold(s, 0.052, 97, -0.5) * band(z[s], el, 0.06 * k) + 1.3 * fold(s, 0.09, 98, 0.6))
        s = self.tops & ~self.sleeve; pit = J("upchest")[2]; h[s] = a * (3.8 * fold(s, 0.058, 99, 0.3) * np.exp(-((z[s] - self.hem) / (0.075 * k)) ** 2) + 1.3 * rays(s, (0.155 * k, pit), 0.12, 100) + 1.2 * fold(s, 0.12, 101, 1.0, 0.5))
        return h * smooth(0, 14, self.edge)

    # Patterns. base: the color below; s: which texels.
    def checks(self, s, base, w):
        """Woven checks: wide bands both ways, darkest where they cross, and a thin line between them. They follow the cloth."""
        for x in self.flat[s].T:
            f = np.abs((x / w["every_mm"]) % 1 - 0.5) * w["every_mm"]; g = smooth(w["wide_mm"] / 2 + self.mm, w["wide_mm"] / 2 - self.mm, f)[:, None] * w.get("deep", 0.52); base = base * (1 - g) + rgb(w["color"]) * g
            if w.get("line"): f = w["every_mm"] / 2 - f; g = smooth(1.2 + self.mm, 1.2, f)[:, None] * 0.7; base = base * (1 - g) + rgb(w["line"]) * g
            if w.get("fine"): f = np.abs((x / w["every_mm"] + 0.5) % 1 - 0.5) * w["every_mm"]; f = np.abs(f - w["wide_mm"] * 0.33); g = smooth(1.0 + self.mm, 1.0, f)[:, None] * 0.6; base = base * (1 - g) + rgb(w["fine"]) * g
        return base

    def dots(self, s, base, w):
        x, z = self.flat[s].T; e = w["every_mm"]; r = np.floor(z / e); u = (x / e + 0.5 * (r % 2)) % 1 - 0.5; f = smooth(w["wide_mm"] / 2 + 0.6, w["wide_mm"] / 2 - 0.6, np.hypot(u, z / e - r - 0.5) * e)[:, None]; return base * (1 - f) + rgb(w["color"]) * f

    def blocks(self, s, base, rows):
        """Wide areas of another color between two heights: 0 at the hips, 1 at the neck. They go on over the sleeves, which hang."""
        x = (self.p[s][:, 2] - self.J("hips")[2]) / (self.J("neck")[2] - self.J("hips")[2]); self.seams = np.zeros(len(x))
        for w in rows: f = smooth(-0.003, 0.003, np.minimum(x - w["at"][0], w["at"][1] - x)) * (~self.sleeve[s] if w.get("body") else 1); base = base * (1 - f[:, None]) + rgb(w["color"]) * f[:, None]
        return base

    def dye(self, s, base, w):
        """Cloth that was tied before it was dyed, or washed unevenly."""
        q = self.p[s]
        if w["kind"] == "spiral": c = np.array([0.02, (self.J("chest")[2] + self.J("upchest")[2]) / 2]); d = q[:, [0, 2]] - c; r = np.hypot(*d.T) / self.k; a = np.arctan2(d[:, 1], d[:, 0]) + 0.6 * (q[:, 1] > 0); f = 0.5 + 0.5 * np.sin(3 * a + r * 34 + 1.3 * noise(q, 0.05, 81, 3)); f = smooth(0.25, 0.75, f + 0.18 * noise(q, 0.012, 82, 2))
        else: f = smooth(-0.5, 0.9, noise(q, w.get("size_mm", 60) / 1000, 83, 4) + 0.35 * noise(q, 0.012, 84, 2))
        f = f * w.get("deep", 1.0); colors = [rgb(c) for c in w["colors"]]; out = base * (1 - f[:, None]) + colors[0] * f[:, None]
        if len(colors) > 1: g = smooth(0.1, 0.7, noise(q, 0.09, 85, 2) + 0.2 * noise(q, 0.02, 86, 1))[:, None] * f[:, None]; out = out * (1 - g) + colors[1] * g
        return out

    def printed(self, s, base, w, ragged=1.0):
        """A picture on the chest or the back. Ink sits a little higher than the cloth and lets some of it through."""
        pic, a = picture(w["art"], w.get("colors")); q = self.p[s]; back = w.get("back", False); wide = w.get("wide_mm", 220) / 1000 * self.k; z = self.J("upchest")[2] + w.get("up_mm", -45) / 1000 * self.k; x = (q[:, 0] - w.get("side_mm", 0) / 1000 * self.k) / wide * (-1 if back else 1) + 0.5; y = 0.5 - (q[:, 2] - z) / wide; n = len(a); m = (self.n[s][:, 1] * (1 if back else -1) > 0.05) & ~self.sleeve[s] & (x > 0) & (x < 1) & (y > 0) & (y < 1)
        at = np.stack([y, x]) * n - 0.5; f = ndimage.map_coordinates(a, at, order=1) * m * 0.96; c = np.stack([ndimage.map_coordinates(pic[..., i], at, order=1, mode="nearest") for i in range(3)], -1); return base * (1 - f[:, None]) + c * f[:, None]

    def quilt(self, s, w):
        """Puffs between sewn lines: how high the filling stands, 0 to 1."""
        x = ((self.p[s][:, 2] - self.J("hips")[2]) / self.k * 1000 / w["every_mm"]) % 1; return np.sin(np.pi * x) ** 0.55

    def cables(self, s, w):
        """Two plaits of thick yarn beside each other, over and over, with a rib between them."""
        x, z = self.flat[s].T; e = w.get("every_mm", 62); u = (x % e) / e - 0.5; t = z / w.get("long_mm", 52) * 2 * np.pi; h = np.zeros(len(x))
        for f in (0, np.pi): c = 0.17 * np.sin(t + f); over = 0.75 + 0.25 * np.cos(t + f); h = np.maximum(h, np.sqrt(np.clip(1 - ((u - c) / 0.13) ** 2, 0, 1)) * over)
        return np.maximum(h, 0.45 * np.sqrt(np.clip(1 - ((np.abs(u) - 0.43) / 0.045) ** 2, 0, 1)))

    def jeans(self, s, c):
        """Washed denim: pale thighs and knees, whiskers beside the hips, streaks along the leg. Returns how much blue is gone, and how pale the threads are."""
        q, k, J = self.p[s], self.k, self.J; kn, th = J("shin_l"), J("thigh_l"); ny = self.n[s][:, 1]; front, back = smooth(0.05, 0.75, -ny), smooth(0.2, 0.9, ny); lx = np.abs(q[:, 0]) - np.interp(q[:, 2], [kn[2], th[2]], [kn[0], th[0]]); z = q[:, 2]
        w = 0.85 * front * band(lx, 0.01, 0.055 * k) * band(z, th[2] * 0.6 + kn[2] * 0.4, 0.20 * k) + 0.55 * front * band(lx, 0, 0.05 * k) * band(z, kn[2] - 0.02, 0.10 * k) + 0.6 * back * band(z, th[2] - 0.03 * k, 0.09 * k) * band(np.abs(q[:, 0]), 0.085 * k, 0.055 * k) + 0.25 * front * band(z, J("foot_l")[2] + 0.12 * k, 0.12 * k)
        d = np.abs(q[:, 0]) * 0.55 - (z - th[2]) + 0.012 * noise(q, 0.05, 66, 1); whisk = np.clip(np.cos(d / (0.021 * k) * 2 * np.pi), 0, 1) ** 3 * front * band(z, th[2] - 0.045 * k, 0.05 * k) * smooth(0.02, 0.05, np.abs(q[:, 0])); w = (w + 0.40 * whisk) * (1 + 0.22 * noise(q, 0.035, 63, 2)); return np.clip(w * c.get("faded", 1), 0, 1), noise(q * [1, 1, 0.045], 0.0030, 62, 2)

    def side_stripes(self, s, base, w):
        a, _ = self.leg(); a = a[s]
        for at in w.get("at_mm", [-9, 9]): f = smooth(w["wide_mm"] / 2 + 0.6, w["wide_mm"] / 2 - 0.6, np.abs(a - at))[:, None]; base = base * (1 - f) + rgb(w["color"]) * f
        return base

    def cargo(self, s, wide=78, tall=150):
        """Pockets on the outer side of the thighs. Returns the height, how dark the edges are, and the sewn lines."""
        a, z = self.leg(); a, z = a[s] + 6, (z[s] - (self.J("shin_l")[2] + 0.13 * self.k)) / self.k * 1000; d = np.minimum(wide - np.abs(a), np.minimum(z, tall - z)); flap = np.minimum(wide + 3 - np.abs(a), np.minimum(z - (tall - 46 + 6 * np.abs(a) / wide * -1), tall + 6 - z)); h = 2.2 * smooth(-1.5, 2.5, d) + 1.8 * smooth(-1.5, 1.5, flap); dark = 0.42 * band(d, -1.5, 3.2) + 0.5 * band(flap, -1.5, 3.0); w = 0.55 * self.mm; return h, np.clip(dark, 0, 0.6), np.maximum(band(d, 4.5, max(0.6, w)), band(flap, 4.5, max(0.6, w)))
