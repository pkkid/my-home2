"""Puts everybody's arms together for the browser, in build/pack/people/arms/<id>.bin: a small head as JSON, then plain numbers. web/src/engine/limb.ts reads them.

    pipeline/capped.sh 10 uv run -q --with numpy --with scipy python assets/people/arm/pack.py [person-a ...]

How it moves there: every point follows its bones the plain way, which pinches joints. What that gets wrong is known for every grip and for a bent elbow, so the right shape is kept as an offset from the
unposed one, for the points of the hand alone (part). It is the shape that was softened and pressed against the thing (grips.py).
"""
import json, struct, sys
from concurrent.futures import ProcessPoolExecutor
from grips import *
PACK = ROOT / "build/pack/people/arms"; STEP = 5e-5; BENT = 100      # STEP: what one count is, in meters. BENT: the elbow's angle that its offset is for
BONES = ["arm", "armtwist", "fore0", "fore1", "fore2", "fore3", "hand"] + [f"{n}{j}" for n in DIGITS for j in (1, 2, 3)]; TONES = {p: json.loads((ROOT / f"assets/people/{p}.json").read_text())["skin"]["tone"] for p in ("person-a", "person-b", "person-c", "person-d")}
C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def stands(who):
    """How far the packed person stands above the skeleton of the arms: as much as the soles of the shoes are thick."""
    b = (ROOT / f"build/pack/people/{who}.glb").read_bytes(); n = struct.unpack("<I", b[12:16])[0]; N = json.loads(b[20:20 + n])["nodes"]; up = {c: i for i, o in enumerate(N) for c in o.get("children", [])}; i = next(i for i, o in enumerate(N) if o.get("name") == "hand_r"); v = np.zeros(3)
    while i is not None: o = N[i]; x, y, z, w = o.get("rotation", [0, 0, 0, 1]); v = rot3(x, y, z, w) @ (v * o.get("scale", [1, 1, 1])) + o.get("translation", [0, 0, 0]); i = up.get(i)
    return C.T @ v      # the wrist, in the axes of Blender
def rot3(x, y, z, w): return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def shares(A, D):
    """The weights of the bones in the browser. The lower arm has four that share the turn of the hand, so it twists like a real one instead of a candy wrapper."""
    w = D["w"].astype(float); n = A.B; out = np.zeros((len(w), len(BONES))); E, H = A.J[n["forearm"]]; t = np.clip((D["p"] - E) @ (H - E) / ((H - E) @ (H - E)), 0, 1); at = 3 * np.clip((t - 0.08) / 0.84, 0, 1)
    out[:, 0] = w[:, n["shoulder"]] + w[:, n["arm"]]; out[:, 1] = w[:, n["armtwist"]]
    for k in range(4): out[:, 2 + k] = w[:, n["forearm"]] * np.clip(1 - np.abs(at - k), 0, 1)
    out[:, 6] = w[:, [n["hand"], *(n[f"palm{i}"] for i in (2, 3, 4, 5))]].sum(1)
    for i in range(5):
        for j in range(3): out[:, 7 + i * 3 + j] = w[:, n[f"f{i + 1}{'abc'[j]}"]]
    return out


def turns(A, M):
    """The turn of every finger bone against the one before, the way the skeleton of the people has it, and the matrices that it makes of them."""
    rest = A.rig[[0, 1, 2, 2, 2, 2, 4, *range(5, 20)]]; local = np.linalg.inv(rest); now = [np.eye(4)] * 7; q = np.zeros((15, 4)); world = [None] * 7
    for i in range(5):
        for j in range(3):
            k = 7 + i * 3 + j; up = rest[6] if j == 0 else rest[k - 1]; stay = np.linalg.inv(up) @ rest[k]; up_now = M[A.B["hand"]] @ rest[6] if j == 0 else world[k - 1]; want = (M[A.B[f"f{i + 1}{'abc'[j]}"]] @ rest[k])[:3, :3]; T = stay.copy(); T[:3, :3] = up_now[:3, :3].T @ want; world.append(up_now @ T); now.append(world[k] @ local[k]); r = quat(T[:3, :3]); q[i * 3 + j] = [r[1], r[2], r[3], r[0]]
    return q, np.stack(now)


def plain(now, w, p): return np.einsum("nb,bij,nj->ni", w, now[:, :3, :3], p) + w @ now[:, :3, 3], np.einsum("nb,bij->nij", w, now[:, :3, :3])


def build(who):
    A, D, low = Arm(who), dense(who), np.load(OUT / "low.npz"); p, f = D["p"].astype(float), D["f"]; w = shares(A, D); four = np.argsort(-w, 1)[:, :4]; I, K = low["i"], low["k"]; pick = lambda v: np.einsum("nk,nkj->nj", K, v[I]); rest = pick(p); lw = pick(w); order = np.argsort(-lw, 1)[:, :4]; ls = np.take_along_axis(lw, order, 1); ls /= ls.sum(1, keepdims=True); full = np.zeros_like(lw); np.put_along_axis(full, order, ls, 1)
    R = A.d["root"].copy(); lift = stands(who) - R[:3, 3]; print(who, "stands on soles of", np.round(lift * 1000, 1), "mm"); R[:3, 3] += lift; out3 = lambda v: (v @ R[:3, :3].T + R[:3, 3]) @ C.T; way3 = lambda v: v @ R[:3, :3].T @ C.T; soft = pick(D["soft"].astype(float)); soft /= np.linalg.norm(soft, axis=1, keepdims=True); blocks, head = [], {"id": who, "tone": TONES[who], "step": STEP, "bent": BENT, "bones": BONES, "points": len(rest), "grips": {}}; at = 0
    def put(name, a, kind, to=head):
        nonlocal at
        a = np.asarray(a); a = np.round(a / STEP).clip(-32767, 32767).astype("<i2") if kind == "m" else np.round(a * 127).clip(-127, 127).astype("i1") if kind == "n" else a.astype(kind); b = a.tobytes(); b += b"\0" * (-len(b) % 4); to[name] = [at, a.size, a.dtype.str]; blocks.append(b); at += len(b)
    n = A.B; E, H = A.J[n["forearm"]]; S = A.J[n["arm"]][0]; u, v = np.clip((rest - S) @ (E - S) / ((E - S) @ (E - S)), -1, 1), np.clip((rest - E) @ (H - E) / ((H - E) @ (H - E)), 0, 2); along = np.where(np.linalg.norm(rest - E - v[:, None] * (H - E), axis=1) < np.linalg.norm(rest - S - u[:, None] * (E - S), axis=1), 1 + v, u)
    t = low["t"]; t = t[np.argsort(-along[t].min(1), kind="stable")]; put("index", t.ravel(), "<u2"); put("position", out3(rest), "m"); put("normal", way3(soft), "n"); down = lambda u: np.round(np.stack([u[:, 0], 1 - u[:, 1]], 1).clip(0, 1) * 65535); put("uv", down(low["uv"]), "<u2"); put("bone", order, "u1"); share = np.round(ls * 255); share[:, 0] += 255 - share.sum(1); put("share", share, "u1"); put("along", np.round(along * 1000), "<i2")      # the triangles go from the fingertips up, so that a sleeve can cut them off by their number
    nv = np.concatenate(D["nails"]).astype(float); m = len(D["nails"][0]); nf = np.concatenate([D["nail_f"] + k * m for k in range(5)]); nn = normals(nv, nf); put("nail_index", np.concatenate([nf[:, :3], nf[:, [0, 2, 3]]]).ravel(), "<u2"); put("nail_position", out3(nv), "m"); put("nail_normal", way3(nn), "n"); put("nail_uv", down(np.concatenate([D["nail_uv"]] * 5)), "<u2"); put("nail_bone", np.repeat([7 + 3 * k + 2 for k in range(5)], m), "u1")
    drawn, new = A.d["drawn"], A.V; keep = A.W[:, n["shoulder"]] < 0.8; put("drawn", out3(drawn[keep]), "m"); put("grown", way3((new - drawn)[keep]), "m")
    def offset(M, q, qn, now, mask):
        """What the plain way gets wrong, in the unposed shape."""
        _, L = plain(now, full, rest); at_ = np.einsum("nb,bi->ni", full, now[:, :3, 3]); back = np.linalg.inv(L); goal, gn = pick(q), pick(qn); d = (np.einsum("nij,nj->ni", back, goal - at_) - rest) * mask[:, None]; m_ = np.einsum("nij,nj->ni", back, gn); m_ /= np.linalg.norm(m_, axis=1, keepdims=True); m_ = soft + (m_ - soft) * mask[:, None]; return d, m_ / np.linalg.norm(m_, axis=1, keepdims=True)
    near = smooth(1.90, 2.06, along); part = np.where(near > 0)[0]; put("part", part, "<u2"); grips = json.loads((HERE / "grips.json").read_text())[who]
    for name, pose in grips.items():
        bent = A.bones(pose); to_elbow = np.linalg.inv(bent[n["hand"]][:3, :3]) @ ((bent[n["forearm"]] @ np.r_[E, 1]) - (bent[n["forearm"]] @ np.r_[H, 1]))[:3]; to_elbow /= np.linalg.norm(to_elbow); pose = {**pose, "wrist": [0, 0, 0]}; q, qn, nails, M, deep = posed(A, D, pose, THINGS[name]); r, now = turns(A, M); now[:7] = M[n["hand"]]; d, dn = offset(M, q, qn, now, near); G = M[n["hand"]]; one = head["grips"][name] = {"hand": np.round(np.concatenate([C @ G[:3, :3], (C @ G[:3, 3])[:, None]], 1), 6).ravel().tolist(), "fingers": np.round(r, 5).ravel().tolist(), "elbow": np.round(to_elbow, 4).tolist()}; put("move", way3(d)[part], "m", one); put("normal", way3(dn)[part], "n", one); print(who, name, "corrected by up to", round(float(np.linalg.norm(d, axis=1).max() * 1000), 1), "mm")
    M = A.bones({"elbow": BENT}); w0 = D["w"].astype(float); q = mush(p, A.skin(M, p, w0), f, 110); s = spread(normals(q, f), f, 14); s /= np.linalg.norm(s, axis=1, keepdims=True); now = np.stack([M[n["arm"]]] * 2 + [np.eye(4)] * (len(BONES) - 2)); d, dn = offset(M, q, s, now, smooth(0.35, 0.6, along) * (1 - smooth(1.5, 1.75, along))); one = head["elbow"] = {}; put("move", way3(d), "m", one); put("normal", way3(dn), "n", one); print(who, "elbow corrected by up to", round(float(np.linalg.norm(d, axis=1).max() * 1000), 1), "mm")
    text = json.dumps(head, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4); PACK.mkdir(parents=True, exist_ok=True); (PACK / f"{who}.bin").write_bytes(struct.pack("<I", len(text)) + text + b"".join(blocks)); print(who, round((PACK / f"{who}.bin").stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool: list(pool.map(build, sys.argv[1:] or sorted(json.loads((HERE / "grips.json").read_text()))))
