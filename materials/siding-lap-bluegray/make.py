#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Lap siding for houses in the distance, where the laps are part of the picture and not real: siding-lap-bluegray, -butter, -barn-red, -white, -cream.

    materials/siding-lap-bluegray/make.py [id ...]"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
W, H, ROWS, PITCH = 2048, 512, 8, 0.11; K = H / (ROWS * PITCH); s = (H, W)


def siding(mid, color, seed, word):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5; up = H - y; f = (up / K / PITCH) % 1; row = (up / K / PITCH).astype(int); rng = np.random.default_rng(seed); joint = rng.uniform(0, W, ROWS); two = (row // 1)
    d = ((x - joint[two] + W / 2) % W) - W / 2; board = np.where(d > 0, 0, 1) * ROWS + row; tone = rng.normal(0, 0.016, ROWS * 2)[board]                     # each board a little different, one joint in every course
    grain = np.tanh(cloud(s, K, seed + 1, 0.05, 0.0018, 0.6, 24) / 1.6); big = cloud(s, K, seed + 2, 1.0, 0.08, 1.2)
    below = (1 - f) * PITCH; deep = 0.012; shade = 1 - 0.5 * (1 - below / np.sqrt(below ** 2 + deep ** 2)); shade = shade / shade.mean()                     # the sky that the lap above hides, as `laps` does it in the browser
    cut = 1 - 0.35 * np.exp(-(d / 1.1) ** 2) * (f > 0.03); lip = np.where(f < 0.03, 0.62, 1.0)
    c = srgb(np.clip(lin(np.broadcast_to(rgb(color), (*s, 3))) * (np.exp(tone + 0.012 * big + 0.010 * grain) * shade * cut * lip)[..., None], 0, 1)).astype(np.float32)
    h = deep * (1 - f) + 0.00006 * grain; n = np.dstack([np.zeros(s, np.float32), np.zeros(s, np.float32), np.ones(s, np.float32)]); lean = deep / PITCH; n[..., 1] = lean; n[f < 0.03] = (0, -0.75, 0.66)      # leans out toward its lower edge, whose underside looks down
    n += relief(0.00006 * grain, K, 0.8) - (0, 0, 1); n /= np.linalg.norm(n, axis=2, keepdims=True)
    save(mid, c, ndimage.gaussian_filter(n.astype(np.float32), (0.5, 0.5, 0), mode="wrap"), 0.55 + 0.05 * grain, (W / K, ROWS * PITCH), f"{word} lap siding for houses in the distance, eight courses of 0.11 m, the lower edge of a course at v = 0. The laps are only in the picture", texels=round(K))


ALL = {"siding-lap-bluegray": ("#66727b", 11, "Blue gray"), "siding-lap-butter": ("#c9b98a", 21, "Butter yellow"), "siding-lap-barn-red": ("#5f352f", 31, "Soft barn red"), "siding-lap-white": ("#e3e4e2", 41, "White"), "siding-lap-cream": ("#b5ab94", 51, "Pale cream gray")}
for k in sys.argv[1:] or ALL: siding(k, *ALL[k])
