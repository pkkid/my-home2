"""Turns one of the owner's photos into a flat picture: finds the four edges of the picture near the marked corners, straightens it, and says
how wide it is compared to its height. The photos are private, so this runs only on the owner's computer.
"""
import pathlib
import cv2, numpy as np
from PIL import Image, ImageOps
import video as v

ROOT = pathlib.Path(__file__).resolve().parents[2]; FOCAL = 0.70                  # the phone's lens, focal length in widths of the long side


def load(name):
    a = ImageOps.exif_transpose(Image.open(ROOT / f"reference/{name}.jpg")).convert("RGB"); return np.asarray(a)


def lines(a, corners, reach, pick):
    """The real edge beside each marked side: the strongest step in brightness, as a straight line through many places."""
    g = cv2.GaussianBlur(a, (0, 0), 2).astype(np.float32); P = np.array(corners, np.float32); L = []
    for i in range(4):
        p, q = P[i], P[(i + 1) % 4]; d = q - p; n = np.array([-d[1], d[0]]) / np.hypot(*d); t = np.linspace(.06, .94, 160); s = np.arange(-reach, reach + 1); X = p[0] + d[0] * t[:, None] + n[0] * s; Y = p[1] + d[1] * t[:, None] + n[1] * s     # n points inward
        r = cv2.remap(g, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); step = np.abs(r[:, 4:] - r[:, :-4]).sum(2); s = s[2:-2]; best = None; w = pick[i]
        for a0 in np.linspace(-reach * .8, reach * .8, 70):                       # one line for the whole side: best sum over all places
            for a1 in np.linspace(-reach * .8, reach * .8, 70):
                k = np.clip(np.round(a0 + (a1 - a0) * (t - .06) / .88 + reach - 2).astype(int), 0, step.shape[1] - 1); c = np.minimum(step[np.arange(160), k], 90).mean() * (1 - w * (a0 + a1) / 2 / reach)
                if best is None or c > best[0]: best = (c, a0, a1)
        _, a0, a1 = best; L.append((p + d * .06 + n * a0, p + d * .94 + n * a1))
    return L


def meet(l, m):
    (a, b), (c, d) = l, m; A = np.array([b - a, c - d]).T; t = np.linalg.solve(A, c - a)[0]; return a + (b - a) * t


def shape(P, wh):
    """Width over height of the flat rectangle seen in the photo."""
    f = FOCAL * max(wh); K = np.array([[f, 0, wh[0] / 2], [0, f, wh[1] / 2], [0, 0, 1]]); H = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(P)); B = np.linalg.inv(K) @ H; return float(np.linalg.norm(B[:, 0]) / np.linalg.norm(B[:, 1]))


def flat(name, corners, size, ppm, reach=40, pick=0.0, edge=0.0, margin=0.0, say=True):
    """corners: top left, top right, bottom right, bottom left, in thousandths of the photo's width and height. pick above 0 prefers edges farther out,
    below 0 farther in, one number or one for each side (top, right, bottom, left). reach 0 takes the corners as they are. edge: cut this much away all around, in meters."""
    a = load(name); h, w = a.shape[:2]; P = np.array(corners, np.float32) * [w / 1000, h / 1000]
    if reach: L = lines(a, P, reach, pick if isinstance(pick, (tuple, list)) else (pick,) * 4); P = np.array([meet(L[3], L[0]), meet(L[0], L[1]), meet(L[1], L[2]), meet(L[2], L[3])], np.float32)
    if say: print(f"{name}: shape {shape(P, (w, h)):.3f}, wanted {size[0] / size[1]:.3f}, corners {[(round(float(x) / w * 1000, 1), round(float(y) / h * 1000, 1)) for x, y in P]}, photo has {np.hypot(*(P[1] - P[0])) / size[0]:.0f} dots per meter", flush=True)
    m, e = margin, edge; W, H = round((size[0] + 2 * m) * ppm), round((size[1] + 2 * m) * ppm); D = np.float32([[m - e, m - e], [m + size[0] + e, m - e], [m + size[0] + e, m + size[1] + e], [m - e, m + size[1] + e]]) * ppm
    k = max(1, int(np.ceil(np.hypot(*(P[1] - P[0])) / (size[0] * ppm)))); M = cv2.getPerspectiveTransform(np.float32(P), np.float32(D * k)); b = cv2.warpPerspective(a, M, (W * k, H * k), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return cv2.resize(b, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
