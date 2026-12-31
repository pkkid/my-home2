"""Compact files for light maps, skies, and light probes. The browser side is web/src/engine/lightcodec.ts.

A light map holds brightness on a logarithmic scale that ends in the dark: log2(1 + light / dark). dark is far below what can be told from black beside
the light of the same room, so no bytes are spent on differences nobody can see. Color is stored at half size as red and blue relative to brightness.
Each of the three pictures is split into six levels of detail (a 5/3 wavelet). Fine detail is rounded more than soft slopes, so walls stay smooth.
The rounded numbers are packed by how likely they are next to their neighbors (rANS, one state of 31 bits). Empty blocks of 8 x 8 cost nearly nothing.
What an open outside door changes is stored as the difference from the light with the door closed, which must be decoded first.

File: magic 7102, width, height, log2 of dark, steps per doubling, steps per doubling of color (6 floats), id, id of the map this one
is a difference from or 0 (2 uint32), then three pictures. Picture: levels, bytes of the numbers, bytes of the rare large ones (3 uint32), steps (level x 3 bytes, padded),
tables, numbers, large ones. All start at a multiple of 4 bytes.
"""
import struct, zlib
import numpy as np
from numba import njit

STEPS, CHROMA, MAGIC = 115.0, 24.0, 7102.0
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)
DARK = 24                               # a wall in ordinary light is so many times brighter than what counts as dark
STEP, DOOR, SKY = 0.1, 0.14, 0.03       # the finest detail is rounded to so many doublings: 0.1 is 7 percent for a single dot, and the average error is a quarter of that. Twice as coarse, faint blocks showed on walls that several lights add up on
FADE = (1, 0.72, 0.5, 0.36, 0.27, 0.2)  # softer slopes are kept better
CONTEXTS, PLAIN = 11, 20
WHERE = np.searchsorted([1, 2, 3, 4, 6, 8, 11, 15, 21, 30], np.arange(91), side="right").astype(np.int32)      # which table: by how large the four neighbors are


@njit(cache=True)
def _split(a, w, h):
    """One level: smooth part top left, detail in the other three quarters. First columns, then rows."""
    t = np.empty((h, w), np.int32); m, n = h // 2, w // 2
    for y in range(m):
        for x in range(w): t[m + y, x] = a[2 * y + 1, x] - ((a[2 * y, x] + a[min(2 * y + 2, h - 2), x]) >> 1)
    for y in range(m):
        for x in range(w): t[y, x] = a[2 * y, x] + ((t[m + max(y - 1, 0), x] + t[m + y, x] + 2) >> 2)
    for y in range(h):
        for x in range(n): a[y, n + x] = t[y, 2 * x + 1] - ((t[y, 2 * x] + t[y, min(2 * x + 2, w - 2)]) >> 1)
        for x in range(n): a[y, x] = t[y, 2 * x] + ((a[y, n + max(x - 1, 0)] + a[y, n + x] + 2) >> 2)


@njit(cache=True)
def _join(a, w, h):
    t = np.empty((h, w), np.int32); m, n = h // 2, w // 2
    for y in range(h):
        for x in range(n): t[y, 2 * x] = a[y, x] - ((a[y, n + max(x - 1, 0)] + a[y, n + x] + 2) >> 2)
        for x in range(n): t[y, 2 * x + 1] = a[y, n + x] + ((t[y, 2 * x] + t[y, min(2 * x + 2, w - 2)]) >> 1)
    for y in range(m):
        for x in range(w): a[2 * y, x] = t[y, x] - ((t[m + max(y - 1, 0), x] + t[m + y, x] + 2) >> 2)
    for y in range(m):
        for x in range(w): a[2 * y + 1, x] = t[m + y, x] + ((a[2 * y, x] + a[min(2 * y + 2, h - 2), x]) >> 1)


@njit(cache=True)
def _round(a, y0, x0, h, w, s, zone):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w): v = a[y, x]; k = (abs(v) + int(s * zone)) // s; a[y, x] = k if v >= 0 else -k


@njit(cache=True)
def _scan(a, y0, x0, h, w, table, where, syms, tabs, n, large, nl):
    """Lists the numbers of one part and the table each belongs to. Returns how many there are."""
    bh, bw = (h + 7) // 8, (w + 7) // 8; some = np.zeros((bh + 1, bw + 1), np.uint8)
    for y in range(h):
        for x in range(w):
            if a[y0 + y, x0 + x]: some[1 + y // 8, 1 + x // 8] = 1
    for y in range(bh):
        for x in range(bw): syms[n] = some[1 + y, 1 + x]; tabs[n] = some[y, 1 + x] + some[1 + y, x]; n += 1
    up, now = np.zeros(w + 2, np.int32), np.zeros(w + 2, np.int32)
    for y in range(h):
        for x in range(w):
            if not some[1 + y // 8, 1 + x // 8]: now[x + 1] = 0; continue
            v = a[y0 + y, x0 + x]; z = 2 * v if v >= 0 else -2 * v - 1; tabs[n] = table + where[2 * up[x + 1] + 2 * now[x] + up[x] + up[x + 2]]
            if z < 20: syms[n] = z
            else:
                t = z - 19; b = 0
                while t >> (b + 1): b += 1
                syms[n] = 20 + b; large[nl, 0] = t - (1 << b); large[nl, 1] = b; nl += 1
            n += 1; now[x + 1] = min(abs(v), 15)
        up, now = now, up
    return n, nl


@njit(cache=True)
def _press(syms, tabs, n, freq, start):
    out = np.empty(n + 8, np.uint16); k = len(out); x = 1 << 15
    for i in range(n - 1, -1, -1):
        f = freq[tabs[i], syms[i]]
        if x >= f << 19: k -= 1; out[k] = x & 65535; x >>= 16
        x = ((x // f) << 12) + x % f + start[tabs[i], syms[i]]
    k -= 2; out[k] = x & 65535; out[k + 1] = x >> 16; return out[k:]


@njit(cache=True)
def _unpress(a, h, w, L, steps, freq, start, code, large, where):
    """Reads one picture, as the browser does."""
    x = int(code[0]) | int(code[1]) << 16; at = 2; bit = 0; sym = np.zeros((len(freq), 4096), np.int64)
    for t in range(len(freq)):
        for s in range(32): sym[t, start[t, s]:start[t, s] + freq[t, s]] = s
    for l in range(L, -1, -1):
        for band in range(1, 4) if l < L else range(1):
            bh, bw = (h >> l + 1, w >> l + 1) if l < L else (h >> L, w >> L); y0, x0 = (bh if band & 2 else 0), (bw if band & 1 else 0); q = steps[l, band - 1] if l < L else 1; ny, nx = (bh + 7) // 8, (bw + 7) // 8; some = np.zeros((ny + 1, nx + 1), np.uint8)
            for i in range(ny * nx):
                y, xx = i // nx, i % nx; t = some[y, 1 + xx] + some[1 + y, xx]; m = x & 4095; s = sym[t, m]; x = freq[t, s] * (x >> 12) + m - start[t, s]
                if x < 1 << 15: x = x << 16 | int(code[at]); at += 1
                some[1 + y, 1 + xx] = s
            up, now = np.zeros(bw + 2, np.int32), np.zeros(bw + 2, np.int32)
            for y in range(bh):
                for i in range(bw):
                    if not some[1 + y // 8, 1 + i // 8]: now[i + 1] = 0; a[y0 + y, x0 + i] = 0; continue
                    t = 3 + l * CONTEXTS + where[2 * up[i + 1] + 2 * now[i] + up[i] + up[i + 2]]; m = x & 4095; s = int(sym[t, m]); x = freq[t, s] * (x >> 12) + m - start[t, s]
                    if x < 1 << 15: x = x << 16 | int(code[at]); at += 1
                    z = s
                    if s >= 20:
                        b = s - 20; v = 0
                        for k in range(b): v |= (large[bit >> 3] >> (bit & 7) & 1) << k; bit += 1
                        z = 19 + (1 << b) + v
                    v = -((z + 1) >> 1) if z & 1 else z >> 1; now[i + 1] = min(abs(v), 15); a[y0 + y, x0 + i] = v * q
                up, now = now, up
        if l == L: a[: h >> L, : w >> L] = _sum(a[: h >> L, : w >> L])


@njit(cache=True)
def _sum(a):
    """The coarsest picture is stored as differences from the left, and its first column from above."""
    for y in range(a.shape[0]):
        for x in range(a.shape[1]): a[y, x] += a[y, x - 1] if x else a[y - 1, 0] if y else 0
    return a


def _tables(count):
    """How often each number comes up, as shares of 4096, none of them 0."""
    freq = np.zeros((len(count), 32), np.int64)
    for t, c in enumerate(count):
        if not c.any(): freq[t, 0] = 4096; continue
        f = np.where(c > 0, np.maximum(np.round(c * 4096 / c.sum()), 1), 0).astype(np.int64)
        while (d := 4096 - f.sum()): i = int(np.argmax(f)); f[i] += d if d > 0 else max(d, 1 - f[i])
        freq[t] = f
    return freq, np.cumsum(freq, 1) - freq


class TooFar(Exception):
    """Two neighbors differ by more than the code for large numbers can say."""


def _pad(b): return b + b"\0" * (-len(b) % 4)


def _plane(v, step, unit, zone=0.42):
    """Packs one picture of whole numbers. """
    h, w = v.shape; L = 0
    while L < 6 and h >> L + 1 << L + 1 == h and w >> L + 1 << L + 1 == w and min(h, w) >> L + 1 >= 4: L += 1
    a = v.astype(np.int32).copy(); steps = np.array([[max(1, round(step * unit * FADE[l] * d)) for d in (1, 1, 1.5)] for l in range(L)], np.int64).reshape(L, 3)
    for l in range(L): _split_in(a, h >> l, w >> l)
    low = a[: h >> L, : w >> L]; first = low.copy(); low[:, 1:] = first[:, 1:] - first[:, :-1]; low[1:, 0] = first[1:, 0] - first[:-1, 0]
    n = nl = 0; room = h * w + (h * w >> 5) + 4096; syms, tabs, large = np.empty(room, np.uint8), np.empty(room, np.int32), np.empty((h * w, 2), np.int32)
    for l in range(L, -1, -1):
        for band in range(1, 4) if l < L else (0,):
            bh, bw = (h >> l + 1, w >> l + 1) if l < L else (h >> L, w >> L); y0, x0 = (bh if band & 2 else 0), (bw if band & 1 else 0)
            if l < L: _round(a, y0, x0, bh, bw, int(steps[l, band - 1]), zone)
            n, nl = _scan(a, y0, x0, bh, bw, 3 + l * CONTEXTS, WHERE, syms, tabs, n, large, nl)
    if int(syms[:n].max(initial=0)) > 31: raise TooFar
    T = 3 + (L + 1) * CONTEXTS; freq, start = _tables(np.bincount(tabs[:n] * 32 + syms[:n], minlength=T * 32).reshape(T, 32)); code = _press(syms, tabs, n, freq, start)
    many = large[:nl]; ends = np.cumsum(many[:, 1]); bits = np.zeros(int(ends[-1]) if nl else 0, np.uint8)
    for k in range(int(many[:, 1].max()) if nl else 0): has = many[:, 1] > k; bits[(ends - many[:, 1])[has] + k] = many[has, 0] >> k & 1
    extra = np.packbits(bits, bitorder="little").tobytes(); lists = b"".join(struct.pack("<I", int(sum(1 << s for s in range(32) if f[s]))) + (f[f > 0] - 1).astype("<u2").tobytes() for f in freq)
    data = struct.pack("<3I", L, len(code) * 2, len(extra)) + _pad(steps.astype(np.uint8).tobytes()) + _pad(lists) + _pad(code.astype("<u2").tobytes()) + _pad(extra)
    return data


def _split_in(a, h, w): _split(a[:h, :w], w, h)


def _unplane(data, at, h, w):
    L, size, more = struct.unpack_from("<3I", data, at); at += 12; steps = np.frombuffer(data, np.uint8, L * 3, at).reshape(L, 3).astype(np.int64); at += L * 3 + (-L * 3 % 4); T = 3 + (L + 1) * CONTEXTS; freq = np.zeros((T, 32), np.int64); first = at
    for t in range(T):
        mask, = struct.unpack_from("<I", data, at); on = [s for s in range(32) if mask >> s & 1]; freq[t, on] = np.frombuffer(data, "<u2", len(on), at + 4).astype(np.int64) + 1; at += 4 + 2 * len(on)
    at += -(at - first) % 4; code = np.frombuffer(data, "<u2", size // 2, at); at += size + (-size % 4); large = np.append(np.frombuffer(data, np.uint8, more, at), np.uint8(0)); at += more + (-more % 4)
    a = np.zeros((h, w), np.int32); _unpress(a, h, w, L, steps, freq, np.cumsum(freq, 1) - freq, np.append(code, np.uint16(0)).astype(np.int64), large.astype(np.int64), WHERE)
    for l in range(L - 1, -1, -1): _join(a[: h >> l, : w >> l], w >> l, h >> l)
    return a, at


def _fill(v, m):
    """Texels nobody sees get what makes the smallest file: a soft blend of the ones around them."""
    if m.all(): return v
    if min(v.shape) < 2 or v.shape[0] % 2 or v.shape[1] % 2: return np.where(m, v, v[m].mean() if m.any() else 0)
    h, w = v.shape; four = lambda a: a.reshape(h // 2, 2, w // 2, 2).sum((1, 3)); n = four(m.astype(np.float32)); c = _fill(np.where(n > 0, four(np.where(m, v, 0)) / np.maximum(n, 1), 0).astype(np.float32), n > 0)
    p = np.pad(np.repeat(np.repeat(c, 2, 0), 2, 1), 1, mode="edge"); p = (p[:-2] + p[1:-1] + p[2:]) / 3; p = (p[:, :-2] + p[:, 1:-1] + p[:, 2:]) / 3; return np.where(m, v, p).astype(np.float32)


half = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean((1, 3))


def dark(rgb, used=None, day=False):
    """log2 of the light that counts as black in this map. By day a map can have a sunny and a dim half, such as the shed from outside and inside, and the dim one counts too."""
    lum = (rgb @ LUM)[used] if used is not None else (rgb @ LUM).ravel(); top = float(lum.max(initial=0)); lit = lum[lum > top * 1e-6]
    if not len(lit): return -30.0
    dim, plain = np.log2(np.percentile(lit, (25, 75))); usual = plain - np.log2(DARK); return float(max(min(usual, dim - 1), usual - 3) if day else usual)


def encode(rgb, used=None, step=STEP, floor=None, base=None, day=False):
    """used: which texels lie on a surface, with a margin of two. day: see dark(). floor: log2 of what counts as dark. base: the file of the light this one is a small change of."""
    h, w, _ = rgb.shape; used = np.ones((h, w), bool) if used is None else used; before = decode(base) if base else None
    floor = before["floor"] if before else dark(rgb, used, day) if floor is None else floor; e = 2.0 ** floor; lum = np.maximum(rgb @ LUM, 0); few = e / 8; y = np.clip(np.log2(1 + lum / e) * STEPS, 0, 4000).astype(np.float32)
    seen = used.reshape(h // 2, 2, w // 2, 2).any((1, 3)); pictures = [(y, used, step, STEPS)]; bright = lum * used; total = max(float(bright.sum()), 1e-30); m = half(lum)
    for c in (0, 2):                                               # far below what counts as dark, colors turn into the average one of the map
        tint = float((rgb[..., c] * used).sum()) / total; pictures.append((np.clip(np.log2(np.maximum(half(rgb[..., c]) + few * tint, 1e-6 * e) / (m + few)) * CHROMA + 128, 0, 255).astype(np.float32), seen, max(step * 0.9, 0.05), CHROMA))
    body = b""
    for i, (v, on, s, unit) in enumerate(pictures):
        if before: v = v - before["planes"][i]
        for most in (4000, 2000, 1400, 1000):                       # a few dots of glaring light next to black do not fit: then the brightest are held a little lower
            try: body += _plane(np.round(_fill(np.clip(v, -most, most), on)), s, unit); break
            except TooFar: print(f"  light map {w} x {h}: {int((np.abs(v[on]) > most / 2).sum())} of {int(on.sum())} texels stand out by more than {most / 2 / STEPS:.0f} doublings")
        else: raise ValueError("this light does not fit into its file")
    return struct.pack("<6f2I", MAGIC, w, h, floor, STEPS, CHROMA, zlib.crc32(body) | 1, before["id"] if before else 0) + body


def decode(data, base=None):
    """What the browser gets out of a file: brightness in steps, and red and blue at half size."""
    magic, w, h, floor, steps, chroma, me, other = struct.unpack_from("<6f2I", data); w, h, at = int(w), int(h), 32; planes = []
    if magic != MAGIC: raise ValueError("not a light file of this version")
    before = decode(base) if base else None
    if other != (before["id"] if before else 0): raise ValueError("this light belongs to another map")
    for i, (ph, pw) in enumerate(((h, w), (h // 2, w // 2), (h // 2, w // 2))): p, at = _unplane(data, at, ph, pw); planes.append(p + before["planes"][i] if before else p)
    return {"id": me, "floor": floor, "planes": planes}


def light(d):
    """Decoded planes as light."""
    y, r, b = (np.clip(p, 0, 255 if i else 32767) for i, p in enumerate(d["planes"])); e = 2.0 ** d["floor"]; l = (np.exp2(y / STEPS) - 1) * e; up = lambda c: np.repeat(np.repeat(np.exp2((c - 128.0) / CHROMA), 2, 0), 2, 1) * l; r, b = up(r), up(b)
    return np.dstack([r, np.maximum((l - r * LUM[0] - b * LUM[2]) / LUM[1], 0), b]).astype(np.float32)


def probes(raw):
    """Light probes: nine colors each, as floats. The first is kept on a logarithmic scale in steps of 0.3 percent, the others as shares of it in steps of 1.7 percent."""
    v = np.frombuffer(raw, np.float32).reshape(-1, 9, 3); first = v[:, 0]; top = max(float(first.max(initial=0)), 1e-20); lo = np.log2(top) - 100; big = np.clip(np.round((np.log2(np.maximum(first, 1e-30)) - lo) * 256), 0, 65535).astype(np.uint16)
    back = np.where(big > 0, np.exp2(big / 256 + lo), 0); share = np.clip(np.round(np.divide(v[:, 1:], back[:, None], out=np.zeros_like(v[:, 1:]), where=back[:, None] > 0) * 60), -127, 127).astype(np.int8)
    z = zlib.compressobj(9, zlib.DEFLATED, -15); near = lambda a: np.diff(a, axis=0, prepend=a[:1] * 0); big = near(big.astype(np.int32)).astype(np.uint16); body = (big & 255).astype(np.uint8).T.tobytes() + (big >> 8).astype(np.uint8).T.tobytes() + near(share.astype(np.int32)).astype(np.int8).transpose(1, 2, 0).tobytes()
    return struct.pack("<4f", 7103.0, len(v), lo, 60) + z.compress(body) + z.flush()
