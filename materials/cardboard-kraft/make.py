"""Brown corrugated board: fine paper fibers, and faint ribs where the waves inside show through. Also the paper tape on it.
Run: uv run -q --with pillow --with numpy --with scipy materials/cardboard-kraft/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = pathlib.Path(__file__).resolve().parent; N = 1024; SIZE = 0.3


def soft(rng, s): a = gaussian_filter(rng.normal(size=(N, N)), s, mode="wrap"); return a / a.std()


def make(id, base, ribs, seed, about):
    rng = np.random.default_rng(seed); x = np.arange(N) / N; fibers = sum(soft(rng, s) * k for s, k in (((0.5, 5), 0.5), ((4, 0.6), 0.35), (14, 0.25), (60, 0.35)))
    v = 1 + 0.030 * fibers + ribs * np.sin(2 * np.pi * x * 44)[None, :]; specks = soft(rng, (0.7, 1.6)); v -= 0.10 * np.clip(specks - 2.6, 0, 1)
    c = np.array(base)[None, None] * v[..., None] * (1 + 0.012 * soft(rng, 30)[..., None] * np.array([1, 0, -1])); out = HERE.parent / id; out.mkdir(exist_ok=True)
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(out / "color.jpg", quality=88); r = np.clip(0.86 + 0.05 * fibers * 0.6, 0, 1); Image.fromarray((r * 255).astype(np.uint8)).save(out / "roughness.jpg", quality=85)
    (out / "material.json").write_text(json.dumps(dict(id=id, source="made for this project (materials/cardboard-kraft/make.py)", license="Original work", about=about, size_m=[SIZE, SIZE], files=dict(color="color.jpg", roughness="roughness.jpg")), indent=2) + "\n")


make("cardboard-kraft", (176, 138, 98), 0.012, 3, "Brown corrugated board"); make("paper-tape-tan", (190, 156, 116), 0, 5, "Brown paper tape, a little lighter than the board")
