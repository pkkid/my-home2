"""Turns a few seconds of video into one flat, clean picture of something that hangs on a wall.

Every frame in which the picture shows is laid over the best one, first by matching points, then by a gentle warp that takes care of
the lens and the rolling shutter. Sharp frames count more. Light that comes and goes, such as reflections in the glass, is left out.
Nothing is invented: the result holds only what the frames show.
"""
import subprocess, numpy as np, cv2

cv2.setNumThreads(6)

VIDEO = {"D": "reference/video-downstairs.mp4", "U": "reference/video-upstairs.mp4"}


def frames(which, start, end, step=1):
    """Frames as RGB arrays with their times. Nothing is written to disk."""
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(end - start), "-i", VIDEO[which], "-map", "0:v:0", "-map_metadata", "-1", "-fps_mode", "passthrough", "-vf", "scale=1920:1080:flags=accurate_rnd+full_chroma_int+bicubic,format=rgb24", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); out = []; k = 0
    while True:
        b = p.stdout.read(1920 * 1080 * 3)
        if len(b) < 1920 * 1080 * 3: break
        if k % step == 0: out.append((start + k / 24, np.frombuffer(b, np.uint8).reshape(1080, 1920, 3)))
        k += 1
    p.wait(); return out


def linear(a): a = a.astype(np.float32) / 255; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)
def encode(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
def to8(a): return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
def gray(a): return cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
def even(g): return cv2.createCLAHE(2.0, (8, 8)).apply(g)


def stack(which, windows, at, px, size, where=None, ppm=1024, margin=0.12, keep=16, power=2.0, glare=0.05, warp=True, min_inliers=10, log=True, floor=0.35, stiff=0.03, skip=(), base=35, veil=None, every=1, cover=0.3, spread=False):
    """px: points in the frame at time `at`, in pixels. where: the same points on the wall in meters, from the top left corner of the picture, x right and y down.
    Without `where` they are the corners: top left, top right, bottom right, bottom left. size: (w, h) in meters. windows: times to use, [(start, end), ...].
    veil: percentile. The slow light and shade then comes from the darkest frames, which removes reflections that stay put in most frames.
    Returns the flat picture (float, sRGB values 0 to 1), and a dict with what was used."""
    F = [f for a, b in windows for f in frames(which, a, b, every)]; times = np.array([t for t, _ in F]); r = int(np.argmin(abs(times - at)))
    if abs(times[r] - at) > 0.011: F.append(frames(which, at, at + 0.05)[0]); times = np.append(times, at); r = len(F) - 1
    W, H = round(size[0] * ppm), round(size[1] * ppm); M = round(max(W, H) * margin); full = (W + 2 * M, H + 2 * M)
    q0 = np.array(px, np.float32); target = np.array([(M, M), (M + W, M), (M + W, M + H), (M, M + H)], np.float32)
    H0 = cv2.getPerspectiveTransform(q0, target) if where is None else cv2.findHomography(q0, np.array(where, np.float32) * ppm + M, 0)[0]
    q = cv2.perspectiveTransform(target[None], np.linalg.inv(H0))[0]
    flat = lambda img, h: cv2.warpPerspective(img, h, full, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    sift = cv2.SIFT_create(4000, contrastThreshold=0.008, edgeThreshold=20)
    def points(img, h=None, near_h=None):
        g = even(gray(img)); mask = None
        if h is not None:                                    # only the picture and the wall right around it
            inv = np.linalg.inv(h); c = np.array([[(0, 0), (full[0], 0), full, (0, full[1])]], np.float32); mask = np.zeros(g.shape, np.uint8); cv2.fillConvexPoly(mask, cv2.perspectiveTransform(c, inv)[0].astype(np.int32), 255)
        elif near_h is not None:                             # look only around the place where the picture was in the frame before
            c = cv2.perspectiveTransform(np.array([[(0, 0), (full[0], 0), full, (0, full[1])]], np.float32), np.linalg.inv(near_h))[0]; e = 60 + 0.15 * (c.max(0) - c.min(0)); (x0, y0), (x1, y1) = np.clip(c.min(0) - e, 0, (1880, 1040)).astype(int), np.clip(c.max(0) + e, 40, (1920, 1080)).astype(int)
            kp, de = sift.detectAndCompute(g[y0:y1, x0:x1], None)
            for p in kp: p.pt = (p.pt[0] + x0, p.pt[1] + y0)
            return kp, de
        return sift.detectAndCompute(g, mask)
    ref = points(F[r][1], H0); homs = {r: H0}; known = [(ref, H0)]; bf = cv2.BFMatcher()
    def solve(k, bases):
        kp, de = points(F[k][1], None, bases[-1][1])
        if de is None or len(kp) < 8: return None
        best = None
        for (rk, rd), rh in bases:
            m = [a for a, b in bf.knnMatch(rd, de, k=2) if a.distance < 0.78 * b.distance] if rd is not None and len(rd) > 4 else []
            if len(m) < 8: continue
            src = np.float32([kp[a.trainIdx].pt for a in m]); dst = cv2.perspectiveTransform(np.float32([[rk[a.queryIdx].pt for a in m]]), rh)[0]
            h, inl = cv2.findHomography(src, dst, cv2.USAC_MAGSAC, 2.5 * W / np.linalg.norm(q[1] - q[0]))
            if h is None: continue
            n = int(inl.sum())
            if best is None or n > best[0]: best = (n, h)
        return best
    def sane(h):                                             # the picture must come out as a decent four-cornered shape
        c = cv2.perspectiveTransform(target[None], np.linalg.inv(h))[0]; a = cv2.contourArea(c.astype(np.float32)); a0 = cv2.contourArea(q)
        return cv2.isContourConvex(c.astype(np.float32)) and 0.05 < a / a0 < 20, a
    counts = {}
    for order in (range(r + 1, len(F)), range(r - 1, -1, -1)):
        near = [(ref, H0)]
        for k in order:
            got = solve(k, near)
            if got and got[0] >= min_inliers and sane(got[1])[0]:
                homs[k] = got[1]; counts[k] = got[0]
                near = [(ref, H0), (points(F[k][1], got[1]), got[1])]
    refflat = flat(F[r][1], H0); items = []
    for k, h in homs.items():
        img = flat(F[k][1], h); cov = cv2.warpPerspective(np.full((1080, 1920), 255, np.uint8), h, full) > 250
        if cov[M:M + H, M:M + W].mean() < cover or any(abs(times[k] - s) < 0.02 for s in skip): continue
        items.append(dict(k=k, img=img, cover=cov, area=sane(h)[1]))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(1)
    gx, gy = np.meshgrid(np.arange(full[0], dtype=np.float32), np.arange(full[1], dtype=np.float32))
    sl = (slice(M, M + H), slice(M, M + W)); srcpx = W / np.linalg.norm(q[1] - q[0])
    def sharp(i):
        g = gray(i["img"]).astype(np.float32); s = max(0.8, srcpx * 0.7); d = cv2.GaussianBlur(g, (0, 0), s) - cv2.GaussianBlur(g, (0, 0), 2.2 * s); c = i["cover"][sl]
        return float(np.percentile(abs(d[sl][c]), 90))
    def align(i, guide):
        a, b = even(gray(to8(guide))), even(gray(i["img"])); fl = dis.calc(a, b, None); w = i["cover"].astype(np.float32) * 0.999 + 0.001
        s = stiff * max(W, H); den = cv2.GaussianBlur(w, (0, 0), s); fl = np.dstack([cv2.GaussianBlur(np.clip(fl[..., c], -12 * srcpx, 12 * srcpx) * w, (0, 0), s) / den for c in (0, 1)]); i["move"] = float(np.sqrt((fl[sl] ** 2).sum(-1)).mean())
        i["img2"] = cv2.remap(i["img"], gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_CUBIC); i["cover2"] = cv2.remap(i["cover"].astype(np.float32), gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_LINEAR) > 0.99
    for i in items: i["sharp"] = sharp(i)
    if spread:                                               # the sharpest frame of every stretch of time, because reflections wander with the camera
        ks = sorted(items, key=lambda i: times[i["k"]]); parts = np.array_split(np.arange(len(ks)), min(len(ks), keep * 2)); items = [max((ks[j] for j in p), key=lambda i: i["sharp"]) for p in parts if len(p)]
    items.sort(key=lambda i: -i["sharp"]); items = items[:keep * 2]; guide = refflat.astype(np.float32) / 255; result = None
    for turn in range(2):
        for i in items:
            if warp: align(i, guide)
            else: i["img2"], i["cover2"], i["move"] = i["img"], i["cover"], 0
            x = i["img2"].astype(np.float32) / 255; ok = i["cover2"] & (np.max(guide, 2) < 0.97) & (np.max(x, 2) < 0.97)      # same brightness and color as the guide
            ok = ok[::4, ::4]; X, G = cv2.GaussianBlur(x, (0, 0), 2 * srcpx)[::4, ::4], cv2.GaussianBlur(guide, (0, 0), 2 * srcpx)[::4, ::4]; y = np.empty_like(x)
            for c in range(3):
                a, b = X[..., c][ok], G[..., c][ok]; g, o = 1.0, 0.0
                if len(a) > 50:
                    w = np.ones(len(a), np.float32)
                    for _ in range(6):                     # robust line fit
                        sw = w.sum(); ma, mb = (w * a).sum() / sw, (w * b).sum() / sw; g = np.clip((w * (a - ma) * (b - mb)).sum() / ((w * (a - ma) ** 2).sum() + 1e-6), 0.5, 2.0); o = mb - g * ma; w = 1 / (1 + ((g * a + o - b) / 0.03) ** 2)
                y[..., c] = x[..., c] * g + o
            i["x"] = y
        best = sorted(items, key=lambda i: -i["sharp"]); top = best[0]["sharp"]; use = [i for i in best if i["sharp"] > floor * top][:keep]
        X = np.stack([i["x"] for i in use]); C = np.stack([i["cover2"] for i in use]); w = np.array([(i["sharp"] / top) ** power for i in use], np.float32)
        lows = np.stack([cv2.GaussianBlur(x, (0, 0), 1.5 * srcpx).max(2) for x in X]); lows[~C] = np.nan
        with np.errstate(all="ignore"):
            import warnings; warnings.simplefilter("ignore"); low = np.nanpercentile(lows, base if len(use) > 2 else 50, axis=0)
        over = np.clip(np.nan_to_num(lows - low), 0, 1); over = np.stack([cv2.dilate(o.astype(np.float32), np.ones((3, 3)), iterations=max(1, round((3 if spread else 0.5) * srcpx))) for o in over]); under = np.clip(np.nan_to_num(low - lows), 0, 1)
        soft = np.stack([np.clip(cv2.distanceTransform(np.pad(c, 1).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1] / 40, 0.001, 1) for c in C]); P = w[:, None, None] * C * soft * np.exp(-(over / glare) ** 2) * np.exp(-(under / (3 * glare)) ** 2) + 1e-6 * C + 1e-9
        for j in range(len(P)): P[j] = cv2.GaussianBlur(P[j].astype(np.float32), (0, 0), srcpx)
        result = (X * P[..., None]).sum(0) / P.sum(0)[..., None]; guide = np.clip(result, 0, 1).astype(np.float32)
    if veil is not None:                                     # the slow part from the darkest frames, the fine part from the sharpest
        s = 5 * srcpx; slow = np.stack([cv2.GaussianBlur(np.where(i["cover2"][..., None], i["x"], result), (0, 0), s) for i in items]).astype(np.float32); m = slow.max(3); order = np.argsort(m, 0); n = len(items); a, b = int(n * veil / 200), max(int(n * veil / 200) + 1, int(np.ceil(n * veil / 60)))
        pick = np.take_along_axis(slow, order[a:b, :, :, None], 0).mean(0); result = result - cv2.GaussianBlur(result.astype(np.float32), (0, 0), s) + cv2.GaussianBlur(pick, (0, 0), s / 2)
    if log: print(f"  {len(homs)} of {len(F)} frames found, {len(use)} used:", ", ".join(f"{times[i['k']]:.2f}({i['sharp']:.1f},{i['move']:.1f},{np.sqrt(i['area']/(W*H)):.2f})" for i in use), f"| one source pixel is {srcpx:.2f} pixels")
    return result, dict(slice=sl, M=M, srcpx=srcpx, use=use, ref=refflat)


def sharpen(a, sigma, rounds=8, noise=0.004):
    """Richardson-Lucy: takes back the blur of the lens and of the averaging. Damped, so noise and edges do not grow halos."""
    k = lambda x: cv2.GaussianBlur(x, (0, 0), sigma); a = np.clip(a, 0.002, 1).astype(np.float32); x = a.copy()
    lo = cv2.erode(a, np.ones((3, 3)), iterations=max(1, round(sigma))); hi = cv2.dilate(a, np.ones((3, 3)), iterations=max(1, round(sigma)))
    for _ in range(rounds):
        r = a / np.maximum(k(x), 1e-3); d = abs(r - 1); r = 1 + (r - 1) * d / (d + noise); x = x * k(r)
    pad = 0.04; return np.clip(x, np.maximum(lo - pad, 0), np.minimum(hi + pad, 1))


def straighten(a, M, reach=0.02, inset=2.0, show=False, sides="tblr", bend=2):
    """Finds the four edges of the picture near the marked rectangle, which lies M pixels inside, follows their bend, and cuts the picture out exactly.
    inset: pixels to stay inside the edge. sides: which edges to trace; the others are taken as marked."""
    h, w = a.shape[:2]; W, H = w - 2 * M, h - 2 * M; n = max(4, round(reach * max(W, H))); g = cv2.GaussianBlur(a, (0, 0), 1.0).astype(np.float32); curves = {}; report = {}
    for side in "tblr":
        L = W if side in "tb" else H; pos = np.linspace(0.02, 0.98, 60); mid = np.zeros(60); wt = np.zeros(60)
        if side in sides:
            for j, p in enumerate(pos):
                c = int(M + p * L); d = max(2, L // 120)
                line = {"t": lambda: g[M - n:M + n + 1, c - d:c + d + 1].mean(1), "b": lambda: g[M + H - n:M + H + n + 1, c - d:c + d + 1].mean(1), "l": lambda: g[c - d:c + d + 1, M - n:M + n + 1].mean(0), "r": lambda: g[c - d:c + d + 1, M + W - n:M + W + n + 1].mean(0)}[side]()
                e = abs(np.gradient(line, axis=0)).sum(1) * np.exp(-(np.arange(-n, n + 1) / (0.8 * n)) ** 2); k = int(np.argmax(e)); mid[j] = k - n; wt[j] = e[k]
        wt = wt / (wt.max() + 1e-9); ww = wt.copy(); f = np.zeros(bend + 1)
        for _ in range(12):
            f = np.polyfit(pos, mid, bend, w=np.sqrt(ww + 1e-6)); r = np.polyval(f, pos) - mid; ww = wt / (1 + (r / 0.8) ** 2)
        curves[side] = f; report[side] = tuple(np.round(np.polyval(f, [0, 0.5, 1]), 1))
    if show: print("  edges off by", {k: tuple(float(x) for x in v) for k, v in report.items()})
    u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H); T, B, Lf, R = (np.polyval(curves[s], x) for s, x in (("t", u), ("b", u), ("l", v), ("r", v)))
    x0, x1 = Lf + inset, W + R - inset; y0, y1 = T + inset, H + B - inset
    return cv2.remap(a, (M + x0 + (x1 - x0) * u - 0.5).astype(np.float32), (M + y0 + (y1 - y0) * v - 0.5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
