#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""The two brick walls of the house, both running bond, bricks 0.194 x 0.057 with 10 mm joints. Makes brick-fireplace (smooth red-brown, a few burnt
dark) and brick-red-mixed (front of the house: sandy red bricks, many with white slurry, some dark)."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

def wall(mid, nx, ny, kinds, slurry, mortar, sandy, note, texels):
    N = 2048; Pu, Pv = 0.204, 0.067; Su, Sv = nx * Pu, ny * Pv; K = N / Su; H = round(Sv * K / 4) * 4; Kv = H / Sv; mm = K / 1000; shape = (H, N); rng = np.random.default_rng(31); m = nx * ny; t = each(m, 3, 8); y, x = np.mgrid[0:H, 0:N].astype(np.float32)
    sx, sy = cloud(shape, K, 40, 0.10, 0.02, 1.2) * 0.45 * mm, cloud(shape, K, 41, 0.10, 0.02, 1.2) * 0.35 * mm                              # joints are not dead straight
    yy, xx = (y + 0.5 + sy) % H, (x + 0.5 + sx) % N; py, px = H / ny, N / nx; row = np.minimum((yy / py).astype(int), ny - 1); xs = (xx + (row % 2) * px / 2) % N; col = np.minimum((xs / px).astype(int), nx - 1); u, v = xs - col * px, yy - row * py; i = row * nx + col
    big, mid_, fine, grit, pit, drag = pieces([cloud(shape, K, 1, 0.12, 0.008, 1.2), cloud(shape, K, 2, 0.03, 0.002, 0.8), cloud(shape, K, 3, 0.008, 0.0009, 0.3), cloud(shape, K, 4, 0.003, 0.0007, 0.0), cloud(shape, K, 5, 0.012, 0.0016, 0.4), cloud(shape, K, 6, 0.05, 0.0015, 0.7, 7)], col, row, nx, ny, 9, (0, 180))
    w, h = 0.194 * K + t[i, 0] * 1.3 * mm, 0.057 * Kv + t[i, 1] * 0.7 * mm; rag = 0.55 * mm * mid_ + 0.35 * mm * fine + 0.5 * mm * np.minimum(big, 0)
    d = rounded(u - (px - w) / 2 - t[i, 2] * 0.7 * mm, v - (py - h) / 2 - t[i, 3] * 0.5 * mm, w, h, 3 * mm) + rag * (0.62 if sandy else 0.4); face = step(-0.35 * mm, 0.45 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (3.2 * mm), 0, 1)) ** 2, 0, 1))
    k = rng.choice(len(kinds), m, p=[q for _, q in kinds]); base = np.array([rgb(q) for q, _ in kinds])[k] * (1 + 0.05 * t[:, 4:5]); burnt = step(0.2, 2.2, big + 0.6 * t[i, 5]); c = base[i] * (1 + 0.075 * mid_ + 0.05 * fine + 0.045 * drag + 0.03 * grit)[..., None]; c = mix(c, c * np.array([0.80, 0.80, 0.84], np.float32), 0.7 * burnt)
    holes = step(1.75, 2.5, pit); c *= (1 - 0.55 * holes)[..., None]; rough = 0.80 + 0.02 * mid_ + 0.05 * grit; white = np.zeros(shape, np.float32)
    if slurry:                                                    # white sand and lime on the face: thick at one end of a brick or all over it, always as fine speckles
        amount = np.where(rng.random(m) < slurry, rng.uniform(0.25, 0.95, m), rng.uniform(-0.7, 0.12, m)).astype(np.float32); side = rng.choice((-1, 1), m) * rng.uniform(0, 0.9, m); cover = amount[i] + side[i] * (u / px - 0.5) * 1.5 + 0.30 * big + 0.12 * mid_ - 0.35 * holes
        white = step(-0.3, 0.5, cover - 0.62 + 0.62 * (0.95 * grit + 0.45 * fine)); c = mix(c, rgb("#d8c7bd") * (1 + 0.04 * fine[..., None]), 0.70 * white)
    sand = cloud(shape, K, 9, 0.004, 0.0009, 0.1); lump = cloud(shape, K, 10, 0.04, 0.003, 0.8); g = rgb(mortar) * (1 + 0.075 * sand + 0.055 * lump)[..., None]; g *= (1 - 0.22 * step(0, 1, 1 - np.clip(-d / (1.4 * mm), 0, 1)))[..., None]
    height = face * (0.0050 + 0.0011 * t[i, 6] * 0.6 + 0.00022 * mid_ + 0.00010 * fine * (1.6 if sandy else 1) + 0.00006 * grit * (1.5 if sandy else 0.7) - 0.0010 * holes + 0.00012 * white) + 0.0016 * round_ + (1 - face) * (0.00022 * sand + 0.00035 * lump)
    no = relief(height, K, 0.75); save(mid, mix(g, c, face), no, face * rough + (1 - face) * 0.94, (Su, Sv), note + ". A bed joint is centered on v = 0", texels=texels)


wall("brick-fireplace", 10, 30, [("#704034", 0.42), ("#7a4639", 0.30), ("#653b2f", 0.18), ("#4c3a35", 0.045), ("#5d3c32", 0.055)], 0, "#968c82", False, "Smooth red-brown brick with light gray joints, running bond, a few burnt dark. Fireplace of the family room", 850)
wall("brick-red-mixed", 12, 36, [("#94523f", 0.38), ("#a0604b", 0.28), ("#874838", 0.17), ("#564841", 0.09), ("#7c4c3e", 0.08)], 0.40, "#8f8981", True, "Sandy red brick with white slurry on many and a few dark ones, gray mortar, running bond. Front of the house", 720)
