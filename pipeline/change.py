"""What closed shades and open outside doors do to the light of a room, as a share of the light with everything as it starts.

Each of these lights is baked by itself, with small errors of its own. The page adds several of them and takes the first light away again, and then the errors add up to colored flecks along
every trim. So only the change is kept, softened along the surfaces, and all fine detail comes from one map. Closed shades never add light and open doors never take any, so nothing falls below zero.
"""
import numpy as np
from scipy.spatial import cKDTree

CELL, TURN = 0.05, 0.13                  # meters: how large the pieces are that count as one, and how much a surface that faces another way counts as being elsewhere
NARROW, WIDE = 0.06, 0.24                # how far the change is softened where it is strong, and where it is small or nearly everything is dark
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)
soft = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


class Change:
    def __init__(self, folder, size, used):
        """used: which texels lie on a surface and can be seen."""
        pos, nor = (np.fromfile(folder / f"{k}.guide", np.float32).reshape(-1, 3) for k in ("position", "normal")); self.at = np.flatnonzero(used.ravel()); P, N = pos[self.at], nor[self.at] * 2 - 1
        side = np.abs(N).argmax(1); side = side * 2 + (np.take_along_axis(N, side[:, None], 1)[:, 0] > 0); key = np.floor((P - P.min(0)) / CELL).astype(np.int64); key = ((key[:, 0] << 40) | (key[:, 1] << 20) | key[:, 2]) * 6 + side
        _, self.cell, n = np.unique(key, return_inverse=True, return_counts=True); self.n = n; mean = lambda v: np.stack([np.bincount(self.cell, v[:, c], len(n)) / n for c in range(3)], 1); K = np.hstack([mean(P), mean(N) * TURN]).astype(np.float32); tree = cKDTree(K); self.near = []
        for r, k in ((NARROW, 24), (WIDE, 96)): d, i = tree.query(K, k=min(k, len(K)), workers=-1); self.near.append((i.astype(np.int32), (np.exp(-(d / r) ** 2 * 1.5)).astype(np.float32)))
        d, i = tree.query(np.hstack([P, N * TURN]).astype(np.float32), k=min(6, len(K)), workers=-1); w = np.exp(-(d / (CELL * 0.8)) ** 2) + 1e-9; self.back = i.astype(np.int32), (w / w.sum(1, keepdims=True)).astype(np.float32)

    def share(self, new, old):
        """How much of the light is there, for every texel and color, softened a little and a lot."""
        a, b = (v.reshape(-1, 3)[self.at] for v in (new, old)); add = lambda v: np.stack([np.bincount(self.cell, v[:, c], len(self.n)) for c in range(3)], 1); A, B = add(a), add(b) + 1e-12; out = []
        level = (B @ LUM) / self.n                            # a window frame is a hundred times brighter than the wall beside it. It must not decide what happens to the wall
        for i, w in self.near: w = w * np.minimum(1, level[:, None] / np.maximum(level[i], 1e-12)); r = np.einsum("tk,tkc->tc", w, A[i]) / np.einsum("tk,tkc->tc", w, B[i]); j, q = self.back; out.append(np.einsum("tk,tkc->tc", q, np.log(np.maximum(r, 1e-5))[j]))
        return [np.exp(v) for v in out]

    def __call__(self, new, old, less):
        """The new light: the old one times its change. less: it can only get darker, otherwise only brighter. Returns it, and how much is left in the middle of the room."""
        narrow, wide = self.share(new, old); k = (wide @ LUM)[:, None]; out = old.copy(); flat = out.reshape(-1, 3); was = flat[self.at]
        if less: r = wide + (narrow - wide) * soft(k, 0.1, 0.25) * (1 - soft(k, 0.75, 0.92)); flat[self.at] = was * np.minimum(r, 1)
        else:                                                      # where a door lets in more than there was, the shadows are those of the new light
            real = new.reshape(-1, 3)[self.at]; flat[self.at] = was + (np.maximum(real, was) - was) * soft(k, 1.2, 1.8) + was * (np.maximum(wide, 1) - 1) * (1 - soft(k, 1.2, 1.8))
        return out, float(np.median(k))


def probes(new, old, count, less):
    """The same for light probes, nine colors each. Only where the change is small: elsewhere the light comes from other sides than before."""
    from scipy.ndimage import uniform_filter
    a, b = (v.reshape(*count[::-1], 9, 3) for v in (new, old)); r = np.maximum(a[..., 0, :], 0) / np.maximum(b[..., 0, :], 1e-12); r = np.minimum(r, 1) if less else np.maximum(r, 1)
    r = np.stack([uniform_filter(r[..., c], 3, mode="nearest") for c in range(3)], -1); k = r @ LUM; near = (soft(k, 0.75, 0.92) if less else 1 - soft(k, 1.08, 1.3))[..., None, None]
    return (a + (b * r[..., None, :] - a) * near).astype(np.float32).reshape(-1, 9, 3)
