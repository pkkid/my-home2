"""Every person's arm in every grip with all its points: skinned, softened at the joints, and pressed flat where it touches. Reads grips.json. pack.py takes its results, look.py takes pictures of them.

    uv run -q --with numpy --with scipy python assets/people/arm/grips.py person-a:rung ...
"""
import json, sys
from hand import *
HERE = pathlib.Path(__file__).resolve().parent


def press(p, faces, thing, gap=0.00012):
    """Pushes the skin out of the thing the shortest way. The pad goes flat there, and the skin around it gives way a little."""
    def out(q):
        q = q.copy()
        for _ in range(40):
            d = thing(q); hit = d < gap
            if not hit.any(): break
            g = np.stack([thing(q[hit] + np.eye(3)[k] * 1e-5) - thing(q[hit] - np.eye(3)[k] * 1e-5) for k in range(3)], 1); q[hit] += g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9) * (gap + 1e-6 - d[hit])[:, None]
        return q
    q = out(p); move = q - p; return out(p + spread(move, faces, 30, keep=(np.linalg.norm(move, axis=1) > 1e-6).astype(float)[:, None])), float(np.linalg.norm(move, axis=1).max() * 1000)


def dense(who): return dict(np.load(OUT / f"{who}-dense.npz"))


def posed(A, D, pose, thing=None):
    """Points, soft normals, and nails in the axes of the thing."""
    M = A.bones(pose); p, f, w = D["p"].astype(float), D["f"], D["w"].astype(float); q = mush(p, A.skin(M, p, w), f, 60); deep = 0
    if thing: q, deep = press(q, f, thing)
    nails = [];
    for i in range(1, 6): m = M[A.B[f"f{i}c"]]; nails.append(D["nails"][i - 1] @ m[:3, :3].T + m[:3, 3])
    soft = spread(normals(q, f), f, 14); return q, soft / np.linalg.norm(soft, axis=1, keepdims=True), np.array(nails), M, deep


def tube(r, half, n=48): a = np.arange(n) * 2 * np.pi / n; q = np.concatenate([np.stack([0 * a + x, np.cos(a) * r, np.sin(a) * r], 1) for x in (-half, half)]); return q, np.array([(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)])
def block(x, y, z0, z1): q = np.array([(a, b, c) for c in (z0, z1) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]); return q, np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
def slabs(x0, x1, y, z0, z1): q, f = block((x1 - x0) / 2, y, z0, z1); return q + [(x0 + x1) / 2, 0, 0], f
def can_(r, h): q, f = tube(r, h / 2); return np.stack([q[:, 1], q[:, 2], q[:, 0] + h / 2], 1), f
def needle(): q, f = tube(0.0035, 0.075); return np.stack([q[:, 1], q[:, 0] - 0.075, q[:, 2]], 1), f
SHAPE = {"rung": lambda: tube(0.0163, 0.19), "foam": lambda: tube(0.0190, 0.19), "stick": lambda: tube(0.0115, 0.19), "remote": lambda: block(0.0225, 0.085, 0, 0.0195), "drink": lambda: can_(0.0331, 0.122), "burger": lambda: can_(0.050, 0.06), "edge": lambda: slabs(-0.2, 0, 0.12, -0.012, 0.012), "dart": needle, "side": lambda: slabs(-0.12, 0, 0.043, -0.1, 0.15),
         "card": lambda: slabs(-0.15, 0, 0.010, -0.05, 0.15), "lift": lambda: slabs(-0.18, 0, 0.09, 0, 0.18), "snack": lambda: slabs(-0.066, 0, 0.033, -0.012, 0.012), "open": lambda: tube(0.0001, 0.001)}

if __name__ == "__main__":
    all_ = json.loads((HERE / "grips.json").read_text())
    for job in sys.argv[1:]:
        who, name = job.split(":"); A, D = Arm(who), dense(who); q, n, nails, M, deep = posed(A, D, all_[who][name], THINGS[name]); (OUT / "grips").mkdir(exist_ok=True); t, g = SHAPE[name](); np.savez(OUT / f"grips/{who}-{name}.npz", p=q, f=D["f"], uv=D["uv"], n=n, soft=n, nails=nails, nail_f=D["nail_f"], q=t, g=g); print(job, "pressed by", round(deep, 2), "mm")
