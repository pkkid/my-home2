"""Moss, eucalyptus, berries, and a piece of bark in a deep black frame. A relief: the owner's photo is its skin, and its height follows what the photo shows."""
import importlib.util
import numpy as np
from bl.common import *

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)


def soften(a, s):
    """A blur, done by hand because Blender has no scipy."""
    k = np.exp(-0.5 * (np.arange(-int(3 * s), int(3 * s) + 1) / s) ** 2); k /= k.sum(); r = len(k) // 2
    for ax in (0, 1): p = np.pad(a, [(r, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge"); a = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), ax, p)
    return a


def build():
    W, w, n = 0.305, 0.285, 100; kit.ring("frame", (-W / 2, -W / 2, W / 2, W / 2), [(0, 0), (0, 0.032, 0.0012), (0.010, 0.032, 0.0012), (0.010, 0.006)], "paint-black-wood", seed="moss").name = "art"; kit.slab("backing", W - 0.004, W - 0.004, 0.0012, 0.004, "cardboard-gray")
    im = bpy.data.images.load(str(ROOT / "materials/art-office-small-dark/color.jpg")); a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[..., :3]; q = a.shape[0] // 4; c = a[:q * 4, :q * 4].reshape(q, 4, q, 4, 3).mean((1, 3)); bpy.data.images.remove(im)      # from the bottom up, 0 to 1
    y = c @ [0.3, 0.5, 0.2]; r, g, b = c[..., 0], c[..., 1], c[..., 2]; berry = np.clip((r - 1.6 * g - 0.10) * 6, 0, 1); leaf = np.clip((g - 0.30) * 6, 0, 1) * np.clip((b / np.maximum(g, 0.01) - 0.62) * 6, 0, 1); V, U = np.mgrid[0:q, 0:q] / (q - 1)
    d = np.clip(1 - ((U - 0.76) / 0.30) ** 2 - ((V - 0.26) / 0.30) ** 2, 0, 1) ** 0.5; bark = np.clip(1 - np.hypot(U - 0.585, V - 0.16) / 0.10, 0, 1) ** 0.4; fine = y - soften(y, 7); fine /= fine.std()
    rng = np.random.default_rng(4); lump = soften(rng.normal(size=(q, q)), 9); lump /= lump.std(); h = 0.017 + 0.0035 * lump * (1 - d) + 0.011 * d + 0.010 * bark + 0.0065 * soften(berry, 1.2) + 0.0075 * soften(leaf, 1.2) + 0.0016 * np.clip(soften(fine, 1.0), -2, 2.5)
    edge = np.minimum(np.minimum(U, 1 - U), np.minimum(V, 1 - V)); h = np.clip(h * (0.35 + 0.65 * np.clip(edge / 0.03, 0, 1)), 0.005, 0.044); t = np.round(np.linspace(0, q - 1, n + 1)).astype(int); P = h[np.ix_(t, t)]; s = np.linspace(0, 1, n + 1)
    X, Z = np.meshgrid((s - 0.5) * w, (s - 0.5) * w); co = np.stack([X, -P, Z], -1).reshape(-1, 3); i = np.arange((n + 1) ** 2).reshape(n + 1, n + 1); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("moss"); me.from_pydata(co.tolist(), [], F.tolist()); u = me.uv_layers.new(name="UVMap"); uv = np.stack([X / w + 0.5, Z / w + 0.5], -1).reshape(-1, 2); u.data.foreach_set("uv", uv[F.ravel()].ravel()); o = add("moss", me, "art-office-small-dark", role="dynamic"); smooth(o, 80)
