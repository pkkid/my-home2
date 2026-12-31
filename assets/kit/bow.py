"""The bow front of the primary bath vanity as a line, and carving that lies on it. The counter uses the same line.
s runs along the front, 0 in the middle, to the viewer's right. Outward is away from the cabinet."""
from bathkit import *

W, D, FRONT, PHI, FACET = 0.300, 0.260, -0.230, math.radians(50), 0.036          # half width of the body, back, front, end of the bow, slanted corner post
R = (W - FACET * math.cos(math.radians(70))) / math.sin(PHI); ARC = R * PHI; POST = ARC + FACET


def _half():
    P = [(R * math.sin(a), FRONT + R * (1 - math.cos(a))) for a in np.linspace(0, PHI, 400)]; x, y = P[-1]; t = np.linspace(0, FACET, 40)[1:]; P += [(x + d * math.cos(math.radians(70)), y + d * math.sin(math.radians(70))) for d in t]; x, y = P[-1]
    return np.array(P + [(W, y + d) for d in np.linspace(0, D - y, 300)[1:]])


H = _half(); LINE = np.concatenate([H[:0:-1] * (-1, 1), H]); ARCS = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(LINE, axis=0), axis=1))]); LEN = ARCS[-1] / 2; ARCS -= LEN


def on(s, out=0.0, soft=0.0):
    """Point on the line at s, moved outward. soft rounds the corners over that length."""
    s = np.asarray(s, float); g = [-1, -0.5, 0, 0.5, 1] if soft else [0]; f = lambda t: np.stack([np.interp(t, ARCS, LINE[:, c]) for c in (0, 1)], -1)
    def side(t):                                                     # straight on past the wall, so that soft corners do not bend the ends
        p = f(np.clip(t, -LEN, LEN)); p[..., 1] += np.abs(t) - np.clip(np.abs(t), 0, LEN); return p
    w = np.array([1, 3, 4, 3, 1])[: len(g)] / 12 if soft else [1]; P = lambda t: sum(k * side(t + d * soft) for d, k in zip(g, w)); e = 0.0008; T = P(s + e) - P(s - e); T /= np.linalg.norm(T, axis=-1, keepdims=True); return P(s) + np.stack([T[..., 1], -T[..., 0]], -1) * (np.asarray(out)[..., None] if np.ndim(out) else out)


def stations(extra=(), step=0.024, soft=False):
    """Where to cut the line: the corners exactly, the bow evenly."""
    n = int(2 * ARC / step) + 1; a = list(np.linspace(-ARC, ARC, n))
    if soft: a += [s * (ARC + d) for s in (-1, 1) for d in np.linspace(-0.030, FACET + 0.030, 12)]
    else: a += [s * (ARC + d) for s in (-1, 1) for d in (-0.0012, 0.0012, FACET - 0.0012, FACET + 0.0012)]
    a += [-LEN, LEN] + list(extra); a = np.unique(np.round(np.clip(a, -LEN, LEN), 5)); return a[np.concatenate([[True], np.diff(a) > 0.0004])]


def band(name, profile, mat, soft=0.0, s=None, detail=None):
    """A molding around the front and both sides. profile: (out, z) from bottom to top. detail(s) adds to out."""
    s = stations(soft=bool(soft)) if s is None else s; add_ = np.array([detail(t) for t in s]) if detail else 0.0; o = loft(name, [[(x, y, z) for x, y in on(s, out + add_, soft)] for out, z in profile], mat, wrap=False, angle=38); return turned_out(o)


def turned_out(o):
    """Faces look away from the cabinet's inside."""
    c = Vector((0, 0.12, 0)); t = sum(((p.center - c).x * p.normal.x + (p.center - c).y * p.normal.y) * p.area for p in o.data.polygons)
    if t < 0: o.data.flip_normals()
    return o


def field(name, s, z, height, mat):
    """A curved board: height(s, z) above the line on a grid of cuts."""
    return turned_out(loft(name, [[(*on(a, height(a, b)), b) for a in s] for b in z], mat, wrap=False, angle=38))


# ---------------------------------------------------------------- carving

ROUND = ((-1, -0.3), (-0.86, 0.50), (-0.45, 0.94), (0, 1.0), (0.45, 0.94), (0.86, 0.50), (1, -0.3))                       # plain, half round
GROOVED = ((-1, -0.3), (-0.88, 0.62), (-0.52, 1.0), (-0.12, 0.62), (0.30, 0.66), (0.72, 0.96), (0.93, 0.55), (1, -0.3))   # scroll with a hollow along its middle
VEINED = ((-1, -0.3), (-0.80, 0.42), (-0.42, 0.66), (-0.10, 0.50), (0, 1.0), (0.10, 0.50), (0.42, 0.66), (0.80, 0.42), (1, -0.3))  # leaf with a rib


def stroke(points, width, height, base, mat, origin=(0, 0), flip=1, n=14, section=ROUND, turn=0.0, tilt=0.0):
    """One cut of the carver: runs along points (u, v), as wide and high as the curves say. tilt lifts one edge over its neighbor."""
    L = spline(points, n, closed=False); c, s_ = math.cos(turn), math.sin(turn); L = np.array([(u * c - v * s_, u * s_ + v * c) for u, v in L]); T = np.gradient(L, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); X = np.linspace(0, 1, n); xs = np.linspace(0, 1, len(width)); w = np.interp(X, xs, width) / 2; h = np.interp(X, np.linspace(0, 1, len(height)), height); rings = []
    for (u, v), (a, b), hw, hh in zip(L, T, w, h):
        q = [(u - b * k * hw, v + a * k * hw, base + hh * (m + (tilt * k if m > 0 else 0)) if m > 0 else base - 0.0012) for k, m in section]; pts = on(np.array([origin[0] + flip * p[0] for p in q]), np.array([p[2] for p in q])); rings.append([(x, y, origin[1] + p[1]) for (x, y), p in zip(pts, q)])
    return turned_out(loft("cut", rings, mat, wrap=False, angle=70))


def fan(at, petals, spread, length, width, height, base, mat, aim=0.0, origin=(0, 0), flip=1, curl=0.0, n=7, start=0.12, section=ROUND):
    """Petals around a point, aim 0 is up. length: function of -1..1 across the fan."""
    out = []
    for i in range(petals):
        k = -1 + 2 * i / (petals - 1) if petals > 1 else 0; a = aim + spread * k; l = length(k) if callable(length) else length; bend = curl * k * l; P = [(at[0] + math.sin(a) * l * t + math.cos(a) * bend * t * t, at[1] + math.cos(a) * l * t - math.sin(a) * bend * t * t) for t in (start, 0.4, 0.7, 0.92, 1.0)]
        out.append(stroke(P, [width * 0.35, width * 0.62, width * 0.92, width, width * 0.80, width * 0.25], [height * 0.55, height * 0.75, height, height * 1.05, height * 0.85, height * 0.2], base, mat, origin, flip, n, section))
    return out


def boss(at, r, height, base, mat, origin=(0, 0), flip=1, n=10):
    P = [(1.0, -0.3), (0.95, 0.35), (0.72, 0.78), (0.38, 0.97), (0.01, 1.0)]; rings = []
    for k, m in P: q = [(at[0] + r * k * math.cos(2 * math.pi * i / n), at[1] + r * k * math.sin(2 * math.pi * i / n)) for i in range(n)]; pts = on(np.array([origin[0] + flip * u for u, _ in q]), base + height * m); rings.append([(x, y, origin[1] + v) for (x, y), (_, v) in zip(pts, q)])
    return turned_out(loft("boss", rings, mat, angle=80))


def shell(at, ribs, spread, length, height, base, mat, aim=0.0, origin=(0, 0), flip=1, notch=0.10, inner=0.10, curl=0.0, wave=0.0):
    """One solid fan with ribs, like a scallop shell. length: function of -1..1 across the fan. notch: how deep the edge is cut between the ribs."""
    per = 4; m = ribs * per; rows = [(1.0, -0.12), (0.995, 0.30), (0.94, 0.66), (0.82, 0.90), (0.62, 1.0), (0.40, 0.86), (0.22, 0.70), (inner, 0.62)]; rings = []
    for f, hh in rows:
        q = []
        for i in range(m + 1):
            k = -1 + 2 * i / m; rib = abs(math.sin(math.pi * i / per)); a = aim + spread * k; l = length(k) * (1 - notch * (1 - rib) ** 1.6) * f; b = curl * k * l * f; u, v = at[0] + math.sin(a) * l + math.cos(a) * b, at[1] + math.cos(a) * l - math.sin(a) * b
            edge = min(1.0, (1 - abs(k)) * ribs * 1.1 + 0.15); h = height * hh * (0.42 + 0.58 * rib ** 0.8 if hh > 0 else 1) * (edge if hh > 0 else 1) + (wave * height * math.sin(k * 5) * f if hh > 0 else 0); q.append((u, v, base + h))
        p = on(np.array([origin[0] + flip * c[0] for c in q]), np.array([c[2] for c in q])); rings.append([(x, y, origin[1] + c[1]) for (x, y), c in zip(p, q)])
    return turned_out(loft("shell", rings, mat, wrap=False, angle=60))
