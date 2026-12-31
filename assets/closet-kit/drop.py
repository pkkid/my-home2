#!/usr/bin/env -S uv run -q --python 3.12 --with numba --with numpy
"""Lets a sewn garment fall onto its hanger and come to rest:  drop.py in.npz out.npy
Small steps of position based dynamics on one core. Blender's own cloth simulation needs minutes for this and lost the garments."""
import json, math, sys
import numpy as np
from numba import njit


@njit(cache=True)
def grid(p, cell, size, head, link):
    head[:] = -1
    for i in range(len(p)):
        h = cellhash(p[i, 0], p[i, 1], p[i, 2], cell, size); link[i] = head[h]; head[h] = i


@njit(cache=True)
def cellhash(x, y, z, cell, size): return abs((int(math.floor(x / cell)) * 92837111) ^ (int(math.floor(y / cell)) * 689287499) ^ (int(math.floor(z / cell)) * 283923481)) % size


@njit(cache=True)
def pairs(p, start, cell, thick, head, link, out):
    size = len(head); grid(p, cell, size, head, link); n = 0
    for i in range(len(p)):
        cx, cy, cz = math.floor(p[i, 0] / cell), math.floor(p[i, 1] / cell), math.floor(p[i, 2] / cell); seen = [-1] * 27; m = 0
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    h = abs((int(cx + a) * 92837111) ^ (int(cy + b) * 689287499) ^ (int(cz + c) * 283923481)) % size; old = False
                    for q in range(m):
                        if seen[q] == h: old = True; break
                    if old: continue
                    seen[m] = h; m += 1; j = head[h]
                    while j >= 0:
                        if j > i:
                            d = (p[i, 0] - p[j, 0]) ** 2 + (p[i, 1] - p[j, 1]) ** 2 + (p[i, 2] - p[j, 2]) ** 2
                            if d < cell * cell and n < len(out): out[n, 0] = i; out[n, 1] = j; n += 1
                        j = link[j]
    return n


@njit(cache=True)
def run(p, start, tris, E, L, CE, inv, wind, half, drop, neck, thick_h, squeeze, room, frames, sub, thick, mu, press, damp, stick):
    n = len(p); v = np.zeros_like(p); old = p.copy(); dt = 1 / 60 / sub; head = np.empty(20011, np.int64); link = np.empty(n, np.int64); near = np.empty((400000, 2), np.int64); gap = np.empty(400000); N = np.zeros_like(p); big = np.abs(p[:, 0]).max() + 0.02; deep = max(0.12, np.abs(p[:, 1]).max() + 0.01)
    for f in range(frames):
        m = pairs(p, start, thick * 1.7, thick, head, link, near)
        for k in range(m):
            i, j = near[k]; d = math.sqrt((start[i, 0] - start[j, 0]) ** 2 + (start[i, 1] - start[j, 1]) ** 2 + (start[i, 2] - start[j, 2]) ** 2); gap[k] = min(thick, d * 0.75)
        t = f / frames; sx = big + (room - big) * min(1.0, max(0.0, (t - 0.05) / 0.45)); sy = deep + (squeeze - deep) * min(1.0, max(0.0, (t - 0.10) / 0.50)); calm = damp * (1 if t < 0.75 else 4)
        if press != 0:
            N[:] = 0
            for q in range(len(tris)):
                a, b, c = tris[q]; ux, uy, uz = p[b, 0] - p[a, 0], p[b, 1] - p[a, 1], p[b, 2] - p[a, 2]; wx, wy, wz = p[c, 0] - p[a, 0], p[c, 1] - p[a, 1], p[c, 2] - p[a, 2]; x, y, z = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                for r in (a, b, c): N[r, 0] += x; N[r, 1] += y; N[r, 2] += z
        for s in range(sub):
            for i in range(n):
                if inv[i] == 0: continue
                for c in range(3): old[i, c] = p[i, c]
                v[i, 2] -= 9.81 * dt
                if press != 0:
                    for c in range(3): v[i, c] += N[i, c] * press * dt * inv[i]
                v[i, 0] += wind[i, 0] * dt; v[i, 1] += wind[i, 1] * dt
                k = math.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2 + v[i, 2] ** 2); lim = 0.25 * thick / dt; g = min(1.0, lim / max(k, 1e-9)) * max(0.0, 1 - calm * dt)
                for c in range(3): v[i, c] *= g; p[i, c] += v[i, c] * dt
            for k in range(len(E)):
                i, j = E[k]; w = inv[i] + inv[j]; x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]; d = math.sqrt(x * x + y * y + z * z)
                if d < 1e-9 or w == 0: continue
                q = -(d - L[k]) / (d * (w + CE[k] / (dt * dt))); p[i, 0] += x * q * inv[i]; p[i, 1] += y * q * inv[i]; p[i, 2] += z * q * inv[i]; p[j, 0] -= x * q * inv[j]; p[j, 1] -= y * q * inv[j]; p[j, 2] -= z * q * inv[j]
            for k in range(m):
                i, j = near[k]; x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]; d2 = x * x + y * y + z * z; g = gap[k]
                if d2 >= g * g or d2 < 1e-14: continue
                d = math.sqrt(d2); q = (g - d) / d * 0.5; q *= 2 / (inv[i] + inv[j]) if inv[i] + inv[j] > 0 else 0.0; p[i, 0] += x * q * inv[i]; p[i, 1] += y * q * inv[i]; p[i, 2] += z * q * inv[i]; p[j, 0] -= x * q * inv[j]; p[j, 1] -= y * q * inv[j]; p[j, 2] -= z * q * inv[j]
                for c in range(3): a = (p[i, c] - old[i, c]); b = (p[j, c] - old[j, c]); r = (a + b) / 2; p[i, c] += (r - a) * 0.10 * inv[i]; p[j, c] += (r - b) * 0.10 * inv[j]
            for i in range(n):
                if inv[i] == 0: continue
                x, y, z = p[i]; hit = False
                if abs(y) > sy: p[i, 1] = math.copysign(sy, y)
                if abs(x) > sx: p[i, 0] = math.copysign(sx, x)
                x, y = p[i, 0], p[i, 1]; k = min(1.0, abs(x) / half); top = neck - drop * (0.10 * k + 0.90 * k ** 1.25); h = 0.034 - 0.012 * k; zc = top - h / 2; ex = max(0.0, abs(x) - half); r = min(thick_h, h) / 2 - 0.0005; a = max(abs(y) - (thick_h / 2 - r), 0.0); b = max(abs(z - zc) - (h / 2 - r), 0.0); dist = math.sqrt(a * a + b * b + ex * ex) - r; want = 0.0035
                if dist < want:
                    if a == 0 and b == 0 and ex == 0:                  # deep inside: out over the top, or out of the side when low
                        if z < zc: nx, ny, nz = 0.0, math.copysign(1.0, y), 0.0; g = thick_h / 2 + want - abs(y)
                        else: nx, ny, nz = 0.0, 0.0, 1.0; g = top + want - z
                    else: g = want - dist; q = dist + r; nx, ny, nz = math.copysign(ex, x) / q, math.copysign(a, y) / q, math.copysign(b, z - zc) / q
                    p[i, 0] += nx * g; p[i, 1] += ny * g; p[i, 2] += nz * g
                    dx, dy, dz = p[i, 0] - old[i, 0], p[i, 1] - old[i, 1], p[i, 2] - old[i, 2]; q = dx * nx + dy * ny + dz * nz; tx, ty, tz = dx - q * nx, dy - q * ny, dz - q * nz; q = math.sqrt(tx * tx + ty * ty + tz * tz); q = 1.0 if q <= mu * g else mu * g / q; p[i, 0] -= tx * q; p[i, 1] -= ty * q; p[i, 2] -= tz * q
                rr = math.hypot(x, y)                              # the hook's stem
                if rr < 0.006 and z > neck: p[i, 0] = x / max(rr, 1e-6) * 0.006; p[i, 1] = y / max(rr, 1e-6) * 0.006
            for i in range(n):
                for c in range(3): v[i, c] = (p[i, c] - old[i, c]) / dt
    return p


D = np.load(sys.argv[1]); P = json.loads(str(D["P"])); p = D["start"].astype(np.float64); rest = D["rest"].astype(np.float64); T = D["tris"].astype(np.int64); seam = set(D["seam"].tolist()); shrink = D["shrink"].astype(float); stiff = D["stiff"].astype(float); n = len(p); rnd = np.random.default_rng(P["seed"])
ed, opp = {}, {}
for t in T:
    for k in range(3): e = (min(t[k], t[(k + 1) % 3]), max(t[k], t[(k + 1) % 3])); ed[e] = 1; opp.setdefault(e, []).append(int(t[(k + 2) % 3]))
E = np.array(list(ed), np.int64); L = np.linalg.norm(rest[E[:, 0]] - rest[E[:, 1]], axis=1); L *= 1 - (shrink[E[:, 0]] + shrink[E[:, 1]]) / 2; C = np.full(len(E), P["give"])
B, BL, BC = [], [], []
for e, o in opp.items():
    if len(o) == 2 and o[0] != o[1]:
        d = np.linalg.norm(rest[o[0]] - rest[o[1]]); s = e[0] in seam and e[1] in seam; B.append(o); BL.append(max(d, 0.004 if s else 0) * (1 - (shrink[o[0]] + shrink[o[1]]) / 2)); BC.append(P["limp"] * (6 if s else 1) / (1 + stiff[o[0]] + stiff[o[1]]))
E = np.vstack([E, np.array(B, np.int64)]); L = np.concatenate([L, BL]); C = np.concatenate([C, BC]); o = rnd.permutation(len(E)); inv = np.ones(n); inv[D["pin"]] = 0; wind = D["wind"].astype(float); p += rnd.uniform(-3e-4, 3e-4, p.shape) * inv[:, None]; s0 = p.copy()
r = run(p, s0, T, E[o], L[o], C[o], inv, wind, P["half"], P["drop"], P["neckz"], P["thick"], P["squeeze"], P["room"], P["frames"], P["sub"], P["layer"], P["grip"], P["press"], P["damp"], 0.0)
e = np.linalg.norm(r[E[:len(E)][:, 0]] - r[E[:, 1]], axis=1)[: len(ed)] / np.linalg.norm(rest[E[: len(ed), 0]] - rest[E[: len(ed), 1]], axis=1); print(f"stretched {np.median(e):.3f}, most {np.percentile(e, 99):.3f}"); np.save(sys.argv[2], r.astype(np.float32))
