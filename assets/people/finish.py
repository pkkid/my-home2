"""Puts a person together: skin, eyes, hair, and clothes become four meshes on one skeleton, with their pictures and weights.

Runs in two steps around Blender's cloth simulation:
    finish.py cut <id> <folder>        shapes the body and cuts the clothes
    finish.py sew <id> <folder> [size] ties everything together and writes <id>.npz with the pictures beside it
"""
import json, os, pathlib, sys
import cv2, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
import face, hair, locks, shape, swim as swimwear
from body import Body, LASH, WEIGHTS, weight
from human import PACKS, ROOT, Human, base
from rig import BONES, IX, arms, four, lids, relax, skeleton, weights
from shape import SUITS, ids, normals, unit
from toon import STYLE
from skin import fill, noise, paint, raster, rgb, smooth

EYES = (0.004, 0.311, 0.180)                   # where the picture of the eye lies in the skin picture: corner and size
LAYERS = {"knit": 0, "rib": 1, "fleece": 2, "jersey": 3, "denim": 4, "sherpa": 5, "waffle": 6}; TILE = {"knit": 0.042, "rib": 0.024, "fleece": 0.05, "jersey": 0.016, "denim": 0.014, "sherpa": 0.095, "waffle": 0.030}      # how large one repeat of each cloth is, in meters
SWAP = [IX[b[:-1] + {"l": "r", "r": "l"}[b[-1]]] if b[-2:] in ("_l", "_r") else i for i, b in enumerate(BONES)]


class Mesh:
    """Pieces that are drawn together. Points: place, normal, texture place, second texture place, four values, bones."""
    def __init__(self): self.rows = {k: [] for k in ("P", "N", "UV", "UV2", "C", "W")}; self.F = []; self.n = 0
    def add(self, P, N, UV, C, W, F, UV2=None):
        n = len(P); C = np.broadcast_to(np.asarray(C, float), (n, 4)); self.F += [[i + self.n for i in ids(f)] for f in F]
        for k, v in zip(self.rows, (P, N, UV, UV if UV2 is None else UV2, C, W)): self.rows[k].append(np.asarray(v, float))
        self.n += n; return slice(self.n - n, self.n)
    def done(self): R = {k: np.concatenate(v) for k, v in self.rows.items()}; R["T"] = np.array([[f[0], f[k], f[k + 1]] for f in self.F for k in range(1, len(f) - 1)]); return R


def split(P, F, UV):
    """One point for each different corner, so that every point has one texture place. UV: per corner, like F."""
    keys, out = {}, []
    for f, u in zip(F, UV): out.append([keys.setdefault((int(i), round(float(q[0]), 5), round(float(q[1]), 5)), len(keys)) for i, q in zip(ids(f), u)])
    K = list(keys); return np.array([k[0] for k in K]), np.array([k[1:] for k in K]), out


def nearest(P, Q, W, k=4):
    d, i = cKDTree(Q).query(P, k=k); w = 1 / (d + 1e-5) ** 2; return (W[i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)


def nearest_id(P, Q): return cKDTree(Q).query(P)[1]


def start(who):
    spec = json.loads((pathlib.Path(__file__).parent / f"{who}.json").read_text()); wear = os.environ.get("WEAR"); spec["clothes"] = spec["outfits"][int(wear)] if wear else spec["clothes"]; top = spec["clothes"]["top"]; b = Body(spec, 0.86 - 0.0019 * top.get("sleeve_mm", 50) if top["cut"] == "long" else 0.22); M, tail = skeleton(b.h); return spec, b, M


def left_hand(b):
    """The hand and arm as one piece, with its texture places."""
    use = [k for k, (_, _, part) in enumerate(b.faces) if part in (1, 2)]; verts = np.unique([i for k in use for i in b.faces[k][0]]); new = {i: k for k, i in enumerate(verts)}; F = [[new[i] for i in b.faces[k][0]] for k in use]; UV = [b.uv[b.quads[k]] for k in use]; return verts, F, UV


def shoe(h):
    """The left shoe without its underside, and the sock. A smooth shape; sole, seams, and laces are made here."""
    P, F, VT, FT, idx, w = h.wear(SUITS / "shoes05"); c = shape.parts(len(P), F); out = {}
    for n, want in (("shoe", 640), ("sock", 126)):
        u = next(u for u in np.unique(c) if (c == u).sum() == want and P[[i for j in np.flatnonzero(c == u) for i in F[j]], 0].mean() > 0); keep = [j for j in np.flatnonzero(c == u)]; ground = [j for j in keep if n == "shoe" and VT[FT[j]].mean(0)[1] > 0.72 and VT[FT[j]].mean(0)[0] > 0.24]
        q = [j for j in keep if j not in set(ground)]; used = np.unique([i for j in keep for i in F[j]]); new = {i: k for k, i in enumerate(used)}; out[n] = (P[used], [[new[i] for i in F[j]] for j in q], [VT[FT[j]] for j in q], idx[used], w[used]); 
        if n == "shoe": out["ground"] = [[new[i] for i in F[j]] for j in ground]
    return out


def cut(who, folder):
    spec, b, M = start(who); h = b.h; o = shape.cut(h, M, spec); o["thin"] = []
    def thin(name, P, F, UV, ratio, free): o["thin"].append(name); o.update({name + ".P": P, name + ".F": np.array([list(f) + [-1] * (4 - len(f)) for f in F]), name + ".UV": np.concatenate(UV), name + ".ratio": ratio, name + ".free": free})
    v, F, UV = left_hand(b); edge = {i for l in shape.loops([list(f) + [-1] * (4 - len(f)) for f in F]) for i in l}; P = h.V[v]; tips = np.zeros(len(v))
    for f in range(1, 6): tips = np.maximum(tips, np.exp(-(np.linalg.norm(P - h.joint(f"l-finger-{f}-4"), axis=1) / 0.012) ** 2))
    thin("hand", P, F, UV, 0.50, np.where(np.isin(np.arange(len(v)), list(edge)), 0, 1 - 0.75 * tips)); s = shoe(h)
    use = [j for j, (_, _, part) in enumerate(b.faces) if part in (0, 3, 4)]; verts = np.unique([i for j in use for i in b.faces[j][0]]); new = {i: j for j, i in enumerate(verts)}; R = b.ref.V[verts]; F = [[new[i] for i in b.faces[j][0]] for j in use]; rim_ = {i for l in shape.loops([list(f) + [-1] * (4 - len(f)) for f in F]) for i in l}
    thin("face", h.V[verts], F, [b.uv[b.quads[j]] for j in use], 0.74, np.where(np.isin(np.arange(len(verts)), list(rim_)), 0, 0.15 * smooth(-0.115, -0.085, R[:, 1]) + 0.85 * smooth(-0.075, -0.045, R[:, 1])) * (0.4 + 0.6 * (np.abs(R[:, 0]) < 0.074)))
    for n, r in (("shoe", 0.42), ("sock", 0.45)): thin(n, s[n][0], s[n][1], s[n][2], r, np.ones(len(s[n][0])))
    np.savez(f"{folder}/{who}-cut.npz", **o)


def around_x(deg): c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def lid_normals(h, body, NB, LW, blink):
    """The upper lids are folded away while the eyes are open. Their normals come from the closed eye, turned back, so a closing lid is lit like smooth skin."""
    V, NB = h.V.copy(), NB.copy()
    for k, s in enumerate("lr"): pivot = h.V[list(face.EYE)].mean(0) * [1 if s == "l" else -1, 1, 1]; q = around_x( np.degrees(blink)); V = V + ((h.V - pivot) @ q.T + pivot - h.V) * LW[:, k:k + 1]
    shut = normals(V, [list(f) for f in body])
    for k in range(2): w = LW[:, k]; ids_ = np.flatnonzero(w > 0.02); back = np.array([around_x( -np.degrees(blink) * w[i]) @ shut[i] for i in ids_]); m = 0.85 * smooth(0.02, 0.45, w[ids_])[:, None]; NB[ids_] = unit(NB[ids_] * (1 - m) + back * m)
    return NB


def sew(who, folder, size=1024):
    spec, b, M = start(who); h = b.h; z = np.load(f"{folder}/{who}-cloth.npz"); c0 = np.load(f"{folder}/{who}-cut.npz"); W0, _ = weights(); W0 = W0[:len(h.V)]; LW, blink = lids(h); W0 = W0.copy()
    for k, s in enumerate("lr"): W0 *= 1 - LW[:, k:k + 1]; W0[:, IX["lid_" + s]] += LW[:, k]
    body = [f for f, g in zip(h.faces, h.groups) if g == "body"]; NB = normals(h.V, [list(f) for f in body]); NB = lid_normals(h, body, NB, LW, blink); meshes = {k: Mesh() for k in ("skin", "cornea", "hair", "cloth")}; k = h.scale / 0.1; mirror = np.array([-1.0, 1, 1])

    # Clothes come first, because they decide how much skin is left to see.
    cloth = meshes["cloth"]; strips = Strips(); bakes = []; collar = under = None
    q = shoe(h)["shoe"]; hn = normals(q[0], q[1]); up = q[0][:, 2] > 0.05 * k; heel = (np.concatenate([q[0][up], q[0][up] * mirror]), np.concatenate([hn[up], hn[up] * mirror]))
    for name in ("bottom", "top"):
        c = spec["clothes"][name]; F, UV = c0[name + ".F"], c0[name + ".UV"]; P = z[name + ".P"].astype(float); sleeve = (arms(c0[name + ".idx"]) * c0[name + ".w"]).sum(1); P = clear(P, F, h, body, 0.0035, 0.078 * k, heel if name == "bottom" else None, sleeve); rings = {q.split(".")[-1]: c0[q] for q in c0.files if q.startswith(name + ".ring.")}; P = calm(P, F, [l for n, l in rings.items() if n != "waist"]); P = clear(P, F, h, body, 0.0035, 0.078 * k, heel if name == "bottom" else (under[0], normals(under[0], c0["bottom.F"])), sleeve)
        if b.style:      # drawn cloth hangs in a few wide shapes, with a round outline
            P = soften(P, F, rings, c.get("soft", 9)); P = clear(P, F, h, body, 0.005, 0.078 * k, heel if name == "bottom" else (under[0], normals(under[0], under[3])), sleeve)
        N = normals(P, F); idx, w = c0[name + ".idx"], c0[name + ".w"]
        W = relax(np.einsum("ij,ijk->ik", w, W0[idx]), [ids(f) for f in F], 7 if name == "bottom" else 5)
        if c.get("short"):      # the pattern had these points at the shins
            near = h.body[arms(h.body) < 0.5]; W = nearest(P, h.V[near], W0[near])
            for s in "lr":
                for q in ("shin_", "foot_", "toe_"): W[:, IX["thigh_" + s]] += W[:, IX[q + s]]; W[:, IX[q + s]] = 0
            W = relax(W / np.maximum(W.sum(1, keepdims=True), 1e-6), [ids(f) for f in F], 7)
        if under is not None: d, j = cKDTree(under[0]).query(P, k=4); f = 1 / (d + 1e-4) ** 2; f /= f.sum(1, keepdims=True); W = W + (np.einsum("ij,ijk->ik", f, under[2][j]) - W) * (smooth(0.045, 0.012, d[:, 0]) * smooth(0.5, 0.2, sleeve))[:, None];       # what lies on the trousers moves like them, so they never show through
        W = np.maximum(W, 0); W /= W.sum(1, keepdims=True)
        if b.style: P, F, UV, W, rings = finer(P, F, UV, W, rings); P = build_up(P, normals(P, F), c, name, M, k, W); N = normals(P, F)
        if name == "bottom" and spec["clothes"]["top"].get("swim"):      # nothing covers the waist, so it lies on the body
            V, NV = h.V[h.body], NB[h.body]; d, i = cKDTree(V).query(P, k=6); w_ = 1 / (d + 1e-3) ** 2; w_ /= w_.sum(1, keepdims=True); nn = unit((NV[i] * w_[..., None]).sum(1)); deep = ((P[:, None] - V[i]) * NV[i] * w_[..., None]).sum((1, 2)); P = P - nn * ((deep - 0.0045 * k) * smooth(P[:, 2].max() - 0.13 * k, P[:, 2].max() - 0.03 * k, P[:, 2]))[:, None]; N = normals(P, F)
        T = shape.trims(h, M, spec, name, P, F, rings, under and under[0], under and (under[0], normals(under[0], under[3]))); under = (P, F, W, F); layer = LAYERS[c["cloth"]]; rubbed = c.get("strong", b.style.get("weave", 1.0))
        # The first row of a strip that is folded under shares its normal with the cloth, so the edge is round.
        i, u, G = split(P, F, UV); area = lambda q: np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); flat3 = np.column_stack([u, 0 * u[:, :1]]); tri = np.array([g[:3] for g in G]); meters = np.sqrt(area(P[i][tri]).sum() / area(flat3[tri]).sum()); u = atlas(u, name)
        sunk = P
        if name == "bottom":      # below the top the trousers are thinner, so that they cannot show through
            hem = z["top.P"][c0["top.ring.hem"]] - [0, 0, spec["clothes"]["top"].get("band_mm", 55) / 1000 * k - 0.012 if spec["clothes"]["top"].get("trim") == "rib" and b.style else 0]; turn = lambda p: np.arctan2(p[:, 0], -p[:, 1]); o = np.argsort(turn(hem)); high = np.interp(turn(P), turn(hem)[o], hem[o, 2], period=2 * np.pi); sunk = P - N * (0.013 * smooth(0.012, 0.045, P[:, 2] - high))[:, None]
        first = cloth.n; swim = c.get("swim"); real, cloth = cloth, Mesh() if swim else cloth      # swimwear of the body's own shape comes later, and this piece only says where neck, arms, and legs are
        if name == "bottom" and spec["clothes"]["top"].get("swim"): sunk = P; trunks = (P, N, W); cloth, waist = Mesh(), swimwear.trunks(real, P, N, W, F, UV, G, i, u, split(P, F, UV)[1] * meters / TILE[c["cloth"]], k, layer, rubbed) if not swim else 0
        cloth.add(sunk[i], N[i], u, (layer / 8, rubbed, 0, 1), W[i], G, UV2=split(P, F, UV)[1] * meters / TILE[c["cloth"]]); bakes.append((name, z[name + ".fine"], z[name + ".fineF"], atlas(z[name + ".fineUV"].reshape(-1, 2), name).reshape(-1, 4, 2)))
        for t in T:
            R = t["rows"]; n = R.shape[1]; around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([R[1], R[1][:1]]), axis=0), axis=1))]); up = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))]); inside = None
            if not t["rib"]:      # a turned hem stays inside the cloth and moves with the cloth beside it
                q = R[1:].reshape(-1, 3).copy(); near = cKDTree(P)
                for _ in range(4): d, a = near.query(q, k=4); v = 1 / (d + 1e-4) ** 2; v /= v.sum(1, keepdims=True); nn = unit((N[a] * v[..., None]).sum(1)); deep = ((q[:, None] - P[a]) * N[a] * v[..., None]).sum((1, 2)); q -= nn * np.maximum(deep + 0.0035, 0)[:, None]
                R = np.concatenate([R[:1], q.reshape(R[1:].shape)]); inside = nearest(q, P, W).reshape(len(R) - 1, n, -1)
            Q = np.concatenate([R, R[:, :1]], 1); m = n + 1; FS = [[a * m + j, a * m + j + 1, (a + 1) * m + j + 1, (a + 1) * m + j] for a in range(len(R) - 1) for j in range(n)]; flat = Q.reshape(-1, 3)
            mid = R[2].mean(0); s = 1 if np.sum([np.cross(flat[f[2]] - flat[f[0]], flat[f[3]] - flat[f[1]]) @ (flat[f[0]] - mid) for f in FS[n:3 * n]]) > 0 else -1      # bands face away from their middle
            if not t["rib"]: q = FS[0]; s = -1 if np.sum([np.cross(flat[f[2]] - flat[f[0]], flat[f[3]] - flat[f[1]]) @ N[t["ring"]][f[0] % m % n] for f in FS[2 * n:3 * n]]) > 0 else 1
            FS = [f if s > 0 else f[::-1] for f in FS]; NS = normals(flat, FS); NS = NS.reshape(len(R), m, 3); NS[:, 0] = NS[:, -1] = unit(NS[:, 0] + NS[:, -1]); 
            if not t["rib"]: NS[0] = np.concatenate([N[t["ring"]], N[t["ring"]][:1]])
            kind = "rib" if t["rib"] else c["cloth"]; ws = np.tile(np.concatenate([W[t["ring"]], W[t["ring"]][:1]]), (len(R), 1)); uv = strips.place(name, t, around, up); g = np.stack(np.meshgrid(around, up), -1).reshape(-1, 2) / TILE[kind]
            if t["name"].startswith("cuff") and t["rib"]: ws = cuff_weights(ws, t["name"][-1], len(R), m)
            if inside is not None: ws = np.concatenate([ws[:m], np.concatenate([inside, inside[:, :1]], 1).reshape(-1, ws.shape[1])])
            cloth.add(flat, NS.reshape(-1, 3), uv, (LAYERS[kind] / 8, rubbed, 0, 1), ws, FS, UV2=g)
            if t["name"] == "neck": collar = R[0]
            if t["name"] == "cuff_l": cuff = (R[3].mean(0), unit(R[1].mean(0) - R[3].mean(0)), t["rib"])
        cloth = real
    over = (z["top.fine"].astype(float), normals(z["top.fine"].astype(float), z["top.fineF"]))
    if spec["clothes"]["top"].get("open"): front(cloth, spec, k, first, collar)
    if spec["clothes"]["top"].get("necklace"): necklace(cloth, spec["clothes"]["top"], k, collar, first)
    if spec["clothes"].get("watch"): watch(cloth, h, M, k)
    if spec["clothes"]["top"].get("hood"): hood(cloth, spec, h, M, collar, over, relax(np.einsum("ij,ijk->ik", c0["top.w"], W0[c0["top.idx"]]), [ids(f) for f in c0["top.F"]], 5)[nearest_id(over[0], z["top.P"])], strips)
    if spec["clothes"]["top"].get("shirt"): shirt(cloth, spec, h, M, collar, over, relax(np.einsum("ij,ijk->ik", c0["top.w"], W0[c0["top.idx"]]), [ids(f) for f in c0["top.F"]], 5)[nearest_id(over[0], z["top.P"])], strips)
    barefoot = spec["clothes"].get("barefoot"); floor = shoes(Mesh() if barefoot else cloth, spec, h, z, W0, M, strips)      # without shoes, the feet stand where the soles were

    # Skin: head and neck, then the left hand twice.
    skin = meshes["skin"]; axis = np.array([0, collar[:, 1].mean(), 0]); ang = lambda p: np.arctan2(p[..., 0], -(p[..., 1] - axis[1])); ca = np.argsort(ang(collar)); low = lambda p: np.interp(ang(p), ang(collar)[ca], collar[ca, 2], period=2 * np.pi); P, F, UV = z["face.P"].astype(float), z["face.F"], z["face.UV"]; near_neck = P[:, 2] < M[IX["neck"], 2, 3] + 0.05 * k
    keep = [j for j, f in enumerate(F) if not near_neck[f].all() or (P[f, 2] > low(P[f]) - 0.022).any()]; i, u, G = split(P, F[keep], UV[keep]); body_ = h.body; skin.add(P[i], unit(nearest(P[i], h.V[body_], NB[body_])), u, (0, 0, 0, 1), nearest(P[i], h.V[body_], W0[body_]), G)
    vh, _, _ = left_hand(b); deep = (z["hand.P"] - cuff[0]) @ cuff[1]; bare = np.where(z["hand.F"] < 0, 9, deep[z["hand.F"]]).min(1) < (0.012 if cuff[2] else 99);      # no skin where nobody can see it
    i, u, G = split(z["hand.P"], z["hand.F"][bare], z["hand.UV"][bare]); P = z["hand.P"][i].astype(float); W = nearest(P, h.V[vh], W0[vh]); wrist = M[IX["hand_l"], :3, 3]; deep = (P - cuff[0]) @ cuff[1]; P = P - cuff[1] * (np.maximum(deep - 0.014, 0) * cuff[2])[:, None]; W = nearest(P, h.V[vh], W0[vh]); mid = wrist + ((P - wrist) @ cuff[1])[:, None] * cuff[1]; P = P - unit(P - mid) * (0.007 * smooth(0.004, 0.03, deep) * cuff[2])[:, None]; N = unit(nearest(P, h.V[vh], NB[vh]))
    skin.add(P, N, u, (0, 0, 0, 1), W, G); skin.add(P * mirror, N * mirror, u, (0, 0, 0, 1), W[:, SWAP], [g[::-1] for g in G])
    for s, side in ((1, "l"), (-1, "r")):
        ball, cor, center, R = face.eyeball(h, s, b.style.get("iris", face.IRIS)); one = lambda n: np.eye(len(BONES))[np.full(n, IX["eye_" + side])]; x, y, e = EYES; skin.add(ball[0], unit(ball[0] - center), ball[2] * e + [x, y], (1, 0, 0, 1), one(len(ball[0])), ball[1]); meshes["cornea"].add(cor[0], unit(cor[0] - center + [0, 0.35 * R * 0, 0]) if 0 else normals(cor[0], cor[1]), cor[2], (0, 0, 0, 1), one(len(cor[0])), cor[1])
    if spec["clothes"]["top"].get("swim"): torso(skin, cloth, spec, b, h, M, NB, W0, low, trunks, waist, k)
    if barefoot and not spec["clothes"]["bottom"].get("swim"): legs(skin, b, h, M, NB, W0, z["bottom.P"][np.concatenate([c0["bottom.ring.leg_l"], c0["bottom.ring.leg_r"]]), 2].min() + 0.05 * k, floor)
    if spec.get("glasses") and not barefoot: glasses(meshes, spec["glasses"], h, W0)

    # Hair, with the lashes. Long hair rests on the shoulders and only partly follows the head.
    H = meshes["hair"]; neck, top = M[IX["neck"], 2, 3], M[IX["head"], 2, 3]; eye = np.eye(len(BONES))
    def follow(P):
        a = smooth(top + 0.03, neck + 0.02, P[:, 2])[:, None]; b_ = smooth(neck + 0.05, neck - 0.06, P[:, 2])[:, None]; near = nearest(P, h.V[h.body], W0[h.body]); return eye[IX["head"]] * (1 - a) + a * ((1 - b_) * (0.5 * eye[IX["neck"]] + 0.5 * eye[IX["head"]]) + b_ * near)
    for P, F, U, N, C in ((locks if b.style else hair).grow(h, b.ref, spec["hair"], spec["skin"]["seed"], over), hair.cap(h, b.ref, b.line)): H.add(P, N, U, np.column_stack([C, np.ones(len(C))]), follow(P), F)
    P, F, t = (face.fringe if b.style else face.lashes)(h, spec["eyes"]); n = len(P); lid = {q: LASH[q] for q in LASH}; far = cKDTree(h.V[[*LASH["up"], *LASH["low"]]]).query(P[: n // 2])[1]; Wl = W0[[*LASH["up"], *LASH["low"]]][far]; root = np.zeros(n // 2, int)
    for q in range(0, n // 2, 7): Wl[q:q + 7] = Wl[q:q + 2].mean(0)
    N = unit(np.concatenate([P[: n // 2] - h.V[14598:14670].mean(0), P[n // 2:] - h.V[14598:14670].mean(0) * mirror])); H.add(P, N, np.stack([np.full(n, (hair.COLS - 0.5) / hair.COLS), np.full(n, 0.5)], -1), (1, 0, 0.5, 1), np.concatenate([Wl, Wl[:, SWAP]]), F)

    done = {q: m.done() for q, m in meshes.items()}; shade(done); q = done["skin"]; done["cloth"]["C"][:, 3] = 1 - (1 - done["cloth"]["C"][:, 3]) * b.style.get("shade", 1.0); lid = q["W"][:, [IX["lid_l"], IX["lid_r"]]].sum(1); q["C"][:, 3] = np.maximum(q["C"][:, 3], 0.92 * smooth(0.02, 0.35, lid)); out = {}      # lids are folded away while the shade is measured, and must not be dark when they close
    for q, m in done.items():
        J, w = four(m["W"]); out.update({f"{q}.P": m["P"] - [0, 0, floor], f"{q}.N": unit(m["N"]), f"{q}.UV": m["UV"], f"{q}.UV2": m["UV2"], f"{q}.C": m["C"], f"{q}.J": J, f"{q}.W": w, f"{q}.T": m["T"]}); print(q, len(m["P"]), "points", len(m["T"]), "triangles")
    M = M.copy(); M[:, 2, 3] -= floor; J = lambda n: M[IX[n], :3, 3]; print("all", sum(len(m["T"]) for m in done.values()), "triangles")
    facts = {"id": who, "height": round(float(h.V[h.body, 2].max() - floor), 4), "eye": round(float(J("eye_l")[2]), 4), "hip": round(float(J("thigh_l")[2]), 4), "ankle": round(float(J("foot_l")[2]), 4), "ankle_height": round(float(J("foot_l")[2]), 4), "leg": round(float(np.linalg.norm(J("thigh_l") - J("shin_l")) + np.linalg.norm(J("shin_l") - J("foot_l"))), 4), "blink": round(blink, 4), "sole": round(float(-floor), 4)}
    if b.style: lip = h.V[h.body]; lip = lip[np.argmin(np.linalg.norm(b.ref.V[h.body] - [0, -0.150, 1.5226], axis=1))]; e = (J("eye_l") + J("eye_r")) / 2; facts["lips"] = [round(float(e[2] - lip[2] + floor), 4), round(float(e[1] - lip[1]), 4)]      # how far the lips are below and in front of the eyes, for sipping
    np.savez(f"{folder}/{who}.npz", M=M, facts=json.dumps(facts), **out); print(facts)
    # Pictures.
    a = b.atlas(size); spec["skin"]["pores"] = b.style.get("pores", 1.0); col, nor, rough, hit = paint(spec["skin"], a, lambda p, uv: (face.brow_shape if b.style else face.brow_strokes)(p, uv, spec), size); put_eye(col, nor, rough, spec, size); cv2.imwrite(f"{folder}/{who}-skin-color.png", col[..., ::-1]); s = np.dstack([nor[..., 0], nor[..., 1], rough]); cv2.imwrite(f"{folder}/{who}-skin-surface.png", s[..., ::-1])
    col, sur = paint_cloth(done["cloth"], bakes, spec, h, M, floor, strips, size); cv2.imwrite(f"{folder}/{who}-cloth-color.png", col[..., ::-1]); cv2.imwrite(f"{folder}/{who}-cloth-surface.png", sur[..., ::-1])


def put_eye(col, nor, rough, spec, size):
    x, y, e = EYES; n = int(e * size); pic = cv2.resize(face.eye_drawn(spec["eyes"], STYLE["iris"]) if spec.get("toon") else face.eye_picture(spec["eyes"]), (n, n), interpolation=cv2.INTER_AREA); i, j = int(round((1 - y - e) * size)), int(round(x * size)); m = 3; pic = cv2.copyMakeBorder(pic, m, m, m, m, cv2.BORDER_REPLICATE); s = (slice(max(i - m, 0), i + n + m), slice(max(j - m, 0), j + n + m)); pic = pic[max(m - i, 0):, max(m - j, 0):]; col[s], nor[s], rough[s] = pic, (128, 128, 255), 40


def clear(P, F, h, body, gap, low=0.0, more=None, sleeve=None):
    """Lifts cloth that sank into the body, without changing its folds elsewhere. sleeve: how much each point belongs to an arm. Arms hang so close to the trunk that both are done apart."""
    ids_ = np.unique([i for f in body for i in f]); ids_ = ids_[h.V[ids_, 2] > low]
    if sleeve is not None: a = arms(ids_); P = lift(P, h, body, gap, ids_[a < 0.6], more, sleeve < 0.6); return lift(P, h, body, gap, ids_[a > 0.4], None, sleeve > 0.4)
    return lift(P, h, body, gap, ids_, more, np.ones(len(P), bool))


def lift(P, h, body, gap, ids_, more, which):
    if not len(ids_) or not which.any(): return P
    V = h.V[ids_]; N = normals(h.V, [list(f) for f in body])[ids_]
    if more: V, N = np.concatenate([V, more[0] + more[1] * 0.003]), np.concatenate([N, more[1]])
    t = cKDTree(V)
    for _ in range(3):
        d, i = t.query(P, k=4); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); n = unit((N[i] * w[..., None]).sum(1)); depth = ((P[:, None] - V[i]) * N[i] * w[..., None]).sum((1, 2)); near = (d[:, 0] < 0.03 + (0.01 if more else 0)) & which; P = P + n * (np.maximum(gap - depth, 0) * near)[:, None]
    return P


def calm(P, F, rings):
    """Smooths the rows beside a cuff or hem, where the simulation crumples the coarse cloth."""
    d = np.full(len(P), 99)
    for l in rings: d = np.minimum(d, shape.steps_from(F, l, len(P)))
    e = np.array([(a, b) for f in F for f in [ids(f)] for a, b in zip(f, f[1:] + f[:1])]); n = np.bincount(np.concatenate([e[:, 0], e[:, 1]]), minlength=len(P))[:, None]; k = np.where(d == 0, 0, np.clip(1 - (d - 1) / 4, 0, 1) * 0.7)[:, None]
    for _ in range(3): s = np.zeros_like(P); np.add.at(s, e[:, 0], P[e[:, 1]]); np.add.at(s, e[:, 1], P[e[:, 0]]); P = P * (1 - k) + s / np.maximum(n, 1) * k
    return P


def soften(P, F, rings, times):
    """Evens out the small crumples of the simulation. The open edges stay, and what the cloth loses in width it gets back."""
    e = np.array([(a, b) for f in F for f in [ids(f)] for a, b in zip(f, f[1:] + f[:1])]); n = np.maximum(np.bincount(np.concatenate([e[:, 0], e[:, 1]]), minlength=len(P)), 1)[:, None]; free = np.ones((len(P), 1)); free[np.concatenate([l for l in rings.values()])] = 0
    for i in range(times):
        for q in (0.62, -0.45): s = np.zeros_like(P); np.add.at(s, e[:, 0], P[e[:, 1]]); np.add.at(s, e[:, 1], P[e[:, 0]]); P = P + (s / n - P) * free * q
    return P


def finer(P, F, UV, W, rings):
    """Cuts every face into four, with new points on a round surface. Texture places, weights, and open edges follow."""
    P = np.asarray(P, float); n = len(P); E, faces, uvs = {}, [], []; fp = []; count = {}
    for f in F:
        for a, b in zip(ids(f), ids(f)[1:] + ids(f)[:1]): q = (min(a, b), max(a, b)); E.setdefault(q, len(E)); count.setdefault(q, []).append(len(fp))
        fp.append(P[ids(f)].mean(0))
    fp = np.array(fp); keys = np.array(list(E)); m = len(keys); mid = (P[keys[:, 0]] + P[keys[:, 1]]) / 2; edge = np.array([len(count[tuple(q)]) == 1 for q in keys.tolist()]); ep = np.array([mid[i] if edge[i] else (mid[i] + fp[count[tuple(q)]].mean(0)) / 2 for i, q in enumerate(keys.tolist())])
    val, sf, se, cf = np.zeros(n), np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n); np.add.at(val, keys.ravel(), 1); np.add.at(se, keys[:, 0], mid); np.add.at(se, keys[:, 1], mid)
    for j, f in enumerate(F): np.add.at(sf, ids(f), fp[j]); np.add.at(cf, ids(f), 1)
    v = np.maximum(val, 1)[:, None]; new = (sf / np.maximum(cf, 1)[:, None] + 2 * se / v + (v - 3) * P) / v; rim = np.unique(keys[edge]); s = np.zeros((n, 3)); np.add.at(s, keys[edge][:, 0], mid[edge]); np.add.at(s, keys[edge][:, 1], mid[edge]); new[rim] = P[rim] * 0.5 + s[rim] * 0.25
    for j, (f, u) in enumerate(zip(F, UV)):
        f = ids(f); u = np.asarray(u, float)[:len(f)]; c = u.mean(0); k = len(f)
        for i in range(k): p, q = f[i - 1], f[(i + 1) % k]; faces.append([f[i], n + E[(min(f[i], q), max(f[i], q))], n + m + j, n + E[(min(f[i], p), max(f[i], p))]]); uvs.append([u[i], (u[i] + u[(i + 1) % k]) / 2, c, (u[i] + u[i - 1]) / 2])
    WF = np.array([W[ids(f)].mean(0) for f in F]); out = {k: np.array([x for a, b in zip(l, [*l[1:], l[0]]) for x in ((a, n + E[(min(a, b), max(a, b))]) if (min(a, b), max(a, b)) in E else (a,))]) for k, l in ((k, [int(i) for i in l]) for k, l in rings.items())}
    return np.concatenate([new, ep, fp]), np.array(faces), np.array(uvs), np.concatenate([W, (W[keys[:, 0]] + W[keys[:, 1]]) / 2, WF]), out


def build_up(P, N, c, name, M, k, W):
    """Thickness that is seen from the side: filled puffs, a sleeve over another sleeve, pockets that stand off the leg."""
    J = lambda b: M[IX[b], :3, 3]; sleeve = W[:, [IX[b + s] for b in ("arm_", "armtwist_", "fore_", "foretwist_") if b + "l" in IX for s in "lr"]].sum(1); out = np.zeros(len(P)); z = P[:, 2]
    if c.get("quilt"): q = c["quilt"]; x = ((z - J("hips")[2]) / k * 1000 / q["every_mm"]) % 1; out += q.get("high_mm", 11) / 1000 * k * np.sin(np.pi * x) ** 0.6 * (smooth(0.75, 0.35, sleeve) if q.get("body") else 1)
    if c.get("layer"): out += 0.007 * k * smooth(-0.004, 0.008, z - J("fore_l")[2] - c["layer"].get("up_mm", 45) / 1000 * k) * smooth(0.3, 0.7, sleeve)
    if c.get("cargo"): x = np.abs(P[:, 0]) - J("thigh_l")[0]; z0 = J("shin_l")[2] + 0.13 * k; out += 0.007 * k * smooth(0.4, 0.8, N[:, 0] * np.sign(P[:, 0])) * smooth(z0 - 0.008, z0 + 0.004, z) * smooth(z0 + 0.160 * k, z0 + 0.145 * k, z)
    if name == "bottom": out += legs_shape(P, N, c, J, k)
    elif c["cut"] == "long": out += sleeve_folds(P, N, c, M, k, sleeve)
    return P + N * out[:, None]


def rolls(z, a, every, seed, slant=0.25):
    """Folds that lie around a leg or a sleeve, one above the other: round on top, narrow between them, and never closed all the way around."""
    x = z / every + slant * np.sin(a + seed) + 0.16 * np.sin(2 * a + 1.7 * seed) + 0.22 * np.sin(z / every * 1.9 + seed); return (np.sqrt(np.sin(np.pi * x) ** 2 + 0.05) - 0.66) * (0.62 + 0.38 * np.sin(a * 1.0 + 2.1 * seed + np.floor(x) * 2.4))


def legs_shape(P, N, c, J, k):
    """A leg inside the trousers: the knee pushes ahead, the calf back, cloth gathers behind the knee and rests on the shoe."""
    out = np.zeros(len(P)); full = c.get("crumple", 1.0)
    for s, seed in (("l", 0.4), ("r", 2.3)):
        hip, knee, foot = J("thigh_" + s), J("shin_" + s), J("foot_" + s); mine = P[:, 0] * (1 if s == "l" else -1) > 0; z = P[:, 2]; t = np.clip((hip[2] - z) / (hip[2] - foot[2]), 0, 1.2); mid = np.stack([np.interp(z, [foot[2], knee[2], hip[2]], [foot[i], knee[i], hip[i]]) for i in (0, 1)], -1); d = P[:, :2] - mid; a = np.arctan2(d[:, 0], -d[:, 1])
        front, back = np.clip(-N[:, 1], 0, 1), np.clip(N[:, 1], 0, 1); up = z - knee[2]; bump = lambda at, wide: np.exp(-((up - at * k) / (wide * k)) ** 2); add = 0.010 * front * bump(0.0, 0.060) - 0.005 * front * bump(-0.13, 0.06) + 0.010 * back * bump(-0.14, 0.075) - 0.010 * back * bump(0.01, 0.055) + 0.006 * front * bump(0.24, 0.10)
        if not c.get("short"):
            low = z[mine].min(); high = z - low; add += full * (0.0175 * c.get("stack", 1.0) * rolls(high, a, 0.050 * k, seed) * smooth(0.012, 0.035, high) * smooth(0.21 * k, 0.05 * k, high) + 0.0130 * rolls(up, a, 0.042 * k, seed + 1, 0.5) * bump(0.0, 0.075) * (0.35 + 0.65 * back))
        out[mine] += (add * k * smooth(0.02, 0.12, t))[mine]
    return out


def sleeve_folds(P, N, c, M, k, sleeve):
    """A sleeve is longer than the arm: it folds in the elbow and gathers above the cuff."""
    out = np.zeros(len(P)); full = c.get("crumple", 1.0)
    for s, seed in (("l", 1.1), ("r", 3.0)):
        A, E, H = (M[IX[b + s], :3, 3] for b in ("arm_", "fore_", "hand_")); mine = (P[:, 0] * (1 if s == "l" else -1) > 0) & (sleeve > 0.5); w = unit(H - E); u = (P - E) @ w; far = np.linalg.norm(H - E); q = P - E - u[:, None] * w; x = unit(np.cross(w, [0, 1.0, 0])); y = np.cross(w, x); a = np.arctan2(q @ x, q @ y); end = u[mine].max() if mine.any() else far
        out[mine] += (full * k * (0.0125 * rolls(u, a, 0.036 * k, seed, 0.5) * np.exp(-(u / (0.065 * k)) ** 2) + 0.0115 * rolls(end - u, a, 0.036 * k, seed + 1) * smooth(0.008, 0.03, end - u) * smooth(0.15 * k, 0.03 * k, end - u)) * smooth(0.5, 0.9, sleeve))[mine]
    return out


def cuff_weights(ws, side, rows, m):
    """A cuff turns with the lower arm, and its last rows a little with the hand."""
    W = ws.reshape(rows, m, -1).copy(); f = np.zeros(W.shape[-1]); f[IX["foretwist_" + side]] = 1; t = np.linspace(0, 1, rows)[:, None, None]; return (W * (1 - t) + f * t).reshape(rows * m, -1)


# Where the pattern pieces and strips lie in the picture of the clothes: 0 to 1, from below.
def atlas(uv, name): return np.asarray(uv, float) * 0.78 + [0.0, 0.0]


class Strips:
    """Room for the bands that are not part of the patterns. Rows across the top of the picture, one for each strip."""
    def __init__(self): self.y = 0.795; self.rows = {}
    def place(self, name, t, around, up):
        key = (name, t["name"][:-2] if t["name"][-2:] in ("_l", "_r") else t["name"])
        if key not in self.rows: self.rows[key] = (self.y, 0.020, t["rib"], name); self.y += 0.024
        y, tall = self.rows[key][:2]; return np.stack(np.meshgrid(0.004 + 0.74 * around / around[-1], y + tall * up / up[-1]), -1).reshape(-1, 2)


def tube(line, r, n=5):
    """A thin cord along a line."""
    line = np.asarray(line, float); t = unit(np.gradient(line, axis=0)); a = unit(np.cross(t, [0.3, 0.2, 1.0])); b = np.cross(t, a); r = np.broadcast_to(r, len(line)); P = np.concatenate([p + r[i] * (np.cos(q)[:, None] * a[i] + np.sin(q)[:, None] * b[i]) for i, p in enumerate(line) for q in [np.linspace(0, 2 * np.pi, n, endpoint=False)]]); N = unit(P - np.repeat(line, n, 0)); return P, N, [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(line) - 1) for j in range(n)]


def torso(skin, cloth, spec, b, h, M, NB, W0, low, trunks, waist, k):
    """Everything of somebody in swimwear between the neck and the shorts (swim.py)."""
    top, bottom = spec["clothes"]["top"], spec["clothes"]["bottom"]; body = swimwear.bare(h, M, NB, W0); P, N, W, T = body; cut = swimwear.Cut(h, M, top, bottom); worn_ = np.full(len(P), -1.0)
    if top["swim"] == "top": f = np.minimum(cut.upper(P), 0.03 * (0.45 - W[:, [i for b_, i in IX.items() if b_.split("_")[0] in ("arm", "armtwist", "fore", "foretwist", "hand")]].sum(1))); swimwear.sheet(cloth, body, f, 0.0042 * k, k, LAYERS["jersey"], top.get("stripes_")); worn_ = np.maximum(worn_, f)
    if bottom.get("swim"): f = cut.lower(P); swimwear.sheet(cloth, body, f, 0.0040 * k, k, LAYERS["jersey"], bottom.get("stripes_")); worn_ = np.maximum(worn_, f)
    else: worn_ = np.maximum(worn_, waist - P[:, 2]); swimwear.drawstring(cloth, *trunks, waist - 0.004 * k, k)
    free = np.minimum(0.010 * k - worn_, low(P) - 0.008 - P[:, 2]); T, (P, N, W), _ = swimwear.clip(T, free, P, N, W); inside = 0.0012 * smooth(0.02, 0.0, low(P) - P[:, 2]); P = P - N * inside[:, None]; skin.add(P, unit(N), swimwear.skin_uv(b, P, M), (0, 0, 0, 1), W, T)


def legs(skin, b, h, M, NB, W0, top, floor):
    """Shins and feet below swim shorts, up to a little above the hem and no further. Their skin repeats a plain patch of the arm's picture."""
    use = [f for f, g in zip(h.faces, h.groups) if g == "body" and h.V[f, 2].max() < top and not arms(np.array(f)).any()]; v = np.unique([i for f in use for i in f]); new = {i: j for j, i in enumerate(v)}; P = h.V[v].copy(); ankle, shin = M[IX["foot_l"], 2, 3], M[IX["shin_l"], 2, 3]
    P[:, 2] += (floor - P[:, 2].min()) * smooth(shin, ankle, P[:, 2]); pic = np.zeros((512, 512), np.uint8); [cv2.fillConvexPoly(pic, (b.uv[t] * 512).round().astype(np.int32), 1) for t in b.tris if b.keys[t[0], 2] == 2]; _, far, _, at = cv2.minMaxLoc(cv2.distanceTransform(pic, cv2.DIST_L2, 5)); mid = np.array(at) / 512; fold = lambda x: np.abs((x / 2) % 1 * 2 - 1); uv = mid + (np.column_stack([fold(np.arctan2(np.abs(P[:, 0]) - M[IX["shin_l"], 0, 3], -P[:, 1]) / np.pi * 2), fold(P[:, 2] / 0.10)]) - 0.5) * far / 512
    skin.add(P, NB[v], uv, (0, 0, 0, 1), W0[v], [[new[i] for i in f] for f in use])


def shoes(cloth, spec, h, z, W0, M, strips):
    """Plain canvas sneakers: a rubber sole all around, a toe cap, and laces. Returns how thick the sole is below the foot."""
    feet = spec["clothes"]["shoes"]; s = shoe(h); P0, _, _, idx, w = s["shoe"]; k = h.scale / 0.1; W = np.einsum("ij,ijk->ik", w, W0[idx]); W = np.maximum(W, 0); W /= W.sum(1, keepdims=True); mirror = np.array([-1.0, 1, 1]); parts = []
    ring = shape.loops([list(f) + [-1] * (4 - len(f)) for f in s["ground"]])[0]; mid = P0[ring].mean(0); P = z["shoe.P"].astype(float); i, u, G = split(P, z["shoe.F"], z["shoe.UV"]); NV = normals(P0, s["shoe"][1] + s["ground"]); N = unit(nearest(P, P0, NV)); WQ = nearest(P, P0, W); Ws = nearest
    fat = feet.get("chunky_mm", 0) / 1000 * k; ground = P0[:, 2].min() - 0.006 * k - fat * 0.7; canvas = (LAYERS[feet.get("cloth", "denim")] / 8, 0.8, 0, 1); rubber = (LAYERS["denim"] / 8, 0.0, 0, 1); parts.append((P[i], N[i], spot(u, "shoe"), canvas, WQ[i], G, u * 0.30 / TILE[feet.get("cloth", "denim")]))
    # The sole: the outline of the foot, a little wider, going straight up around the shoe.
    e = P0[ring]; o = unit((np.roll(e, -1, 0) - np.roll(e, 1, 0)) * [1, 1, 0]); o = np.stack([o[:, 1], -o[:, 0], 0 * o[:, 0]], -1); o = o if (o * (e - mid)).sum() > 0 else -o; line = np.maximum(e[:, 2], 0); n = len(ring); spring = np.maximum(e[:, 2] - P0[ring][:, 2].min() - 0.004, 0); toe = smooth(-0.13 * k, -0.20 * k, e[:, 1]); tall = 0.021 * k + 0.010 * k * toe + fat * 1.3
    at = lambda out, up: np.column_stack([e[:, :2] + o[:, :2] * out[:, None], up]); q = lambda x: np.full(n, float(x)) * k; base_ = ground + 0.55 * np.maximum(spring - 0.002, 0); rows = np.array([at(q(-0.012), base_), at(q(0.0025) + fat * 0.5, base_), at(q(0.0048) + fat * 0.7, base_ + 0.002 * k), at(q(0.0046) + fat * 0.45, base_ + tall * 0.55), at(q(0.0040), base_ + tall - 0.0015 * k), at(q(0.0026), base_ + tall), at(q(-0.004), base_ + tall + 0.0005)])
    rows = np.concatenate([rows, rows[:, :1]], 1); m = n + 1; R = rows.reshape(-1, 3); F = [[a * m + j, a * m + j + 1, (a + 1) * m + j + 1, (a + 1) * m + j] for a in range(len(rows) - 1) for j in range(n)]; f = F[2 * n]; c = np.cross(R[f[2]] - R[f[0]], R[f[3]] - R[f[1]]); F = F if c @ (R[f[0]] - mid) > 0 else [f[::-1] for f in F]; NS = normals(R, F).reshape(len(rows), m, 3); NS[:, 0] = NS[:, -1] = unit(NS[:, 0] + NS[:, -1]); around = np.linspace(0, 1, m); sole = {"name": "sole", "rib": False}; uv = strips.place("shoes", sole, around, np.linspace(0, 1, len(rows)))
    WR = np.tile(np.concatenate([W[ring], W[ring][:1]]), (len(rows), 1)); parts.append((R, NS.reshape(-1, 3), uv, rubber, WR, F, uv)); y = strips.rows[("shoes", "sole")][0] + 0.004
    # The underside, one flat piece.
    c = np.concatenate([rows[0][:n], [rows[0][:n].mean(0)]]); FU = [[j, (j + 1) % n, n] for j in range(n)]; f = FU[0]; FU = FU if np.cross(c[f[1]] - c[f[0]], c[f[2]] - c[f[0]])[2] < 0 else [f[::-1] for f in FU]; parts.append((c, np.tile([0, 0, -1.0], (n + 1, 1)), np.tile([0.3, y], (n + 1, 1)), rubber, np.concatenate([W[ring], W[ring].mean(0)[None]]), FU, np.zeros((n + 1, 2))))
    # Laces cross the front of the shoe, where it is highest.
    t = cKDTree(P0); a0, a1 = M[IX["foot_l"], :3, 3], M[IX["toe_l"], :3, 3]; way = unit((a1 - a0) * [1, 1, 0]); side = np.array([-way[1], way[0], 0]); tris = [f[:3] for f in s["shoe"][1]] + [[f[0], f[2], f[3]] for f in s["shoe"][1] if len(f) > 3]
    from trimesh import Trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    ray = RayMeshIntersector(Trimesh(P0, tris, process=False))
    def on(p):
        p = np.asarray(p, float); loc, i_, tr = ray.intersects_location(np.column_stack([p[:, :2], np.full(len(p), 0.4)]), np.tile([0, 0, -1.0], (len(p), 1)), multiple_hits=False); out = np.full((len(p), 3), np.nan); out[i_] = loc; return out
    s0, s1 = 0.036 * k, 0.088 * k; w_ = lambda f: (0.0150 + 0.004 * (1 - f)) * k; five = 5; x = np.linspace(-1, 1, 5); lace = (LAYERS["rib"] / 8, 0.5, 0, 1); place = np.array([0.97, 0.97])
    for j in range(five if feet.get("laces") else 0):
        f = j / (five - 1); c = a0 * [1, 1, 0] + way * (s0 + (s1 - s0) * f) + side * 0.001; pts = on(c + side * (x * w_(f))[:, None] + way * (0.0035 * k * (x if j % 2 else -x))[:, None])
        if np.isnan(pts).any(): continue
        pts[1:-1, 2] += 0.0016 * k; PT, NT, FT = tube(pts, 0.0021 * k, 5); parts.append((PT, NT, np.tile(place, (len(PT), 1)), lace, nearest(PT, P0, W), FT, np.zeros((len(PT), 2))))
    c = a0 * [1, 1, 0] + way * (s0 - 0.006 * k); knot = on(c[None])[0]
    if feet.get("laces") and not np.isnan(knot).any():
        for q_ in (1, -1):
            loop = [knot + side * q_ * a * k + way * b_ * k + UPZ * d * k for a, b_, d in ((0, 0, .003), (.009, -.003, .007), (.019, .003, .004), (.021, .010, .000), (.013, .010, .003), (.002, .002, .005))]; end = [knot + UPZ * 0.003 * k, knot + side * q_ * 0.008 * k + way * 0.010 * k + UPZ * 0.003 * k, knot + side * q_ * 0.017 * k + way * 0.022 * k - UPZ * 0.006 * k]
            for l, r in ((loop, 0.0017), (end, 0.0016)): PT, NT, FT = tube(l, r * k, 4); parts.append((PT, NT, np.tile(place, (len(PT), 1)), lace, np.tile(nearest(knot[None], P0, W), (len(PT), 1)), FT, np.zeros((len(PT), 2))))
    Ps = z["sock.P"].astype(float); BV = h.V[h.body]; NB_ = normals(h.V, [list(f) for f, g in zip(h.faces, h.groups) if g == "body"])[h.body]; near = cKDTree(BV).query(Ps, k=3)[1]; Ps = (BV[near] + NB_[near] * 0.0014).mean(1); i, u, G = split(Ps, z["sock.F"], z["sock.UV"]); q0 = s["sock"]; Wk = np.einsum("ij,ijk->ik", q0[4], W0[q0[3]]); parts.append((Ps[i], unit(nearest(Ps, q0[0], normals(q0[0], q0[1])))[i], np.tile([0.90, 0.97], (len(i), 1)), (LAYERS["rib"] / 8, 1, 0, 1), nearest(Ps, q0[0], Wk)[i], G, u * [0.6, 0.3] / TILE["rib"] * 1.6))
    for P, N, uv, C, W, F, uv2 in parts: cloth.add(P, N, uv, C, W, F, UV2=uv2); cloth.add(P * mirror, N * mirror, uv, C, W[:, SWAP], [f[::-1] for f in F], UV2=uv2)
    return float(ground)
UPZ = np.array([0, 0, 1.0])


def spot(uv, what):
    """The shoe has its own corner of the picture, on the right."""
    return np.asarray(uv, float) * [0.235, 0.33] + [0.762, 0.0]


def hood(cloth, spec, h, M, ring, over, W, strips):
    """A hood that is down: a thick roll around the neck that opens at the front and hangs in a pouch on the back, with two cords."""
    k = h.scale / 0.1; c = ring.mean(0); n = 34; th = np.linspace(-0.93, 0.93, n) * np.pi; back_ = np.linspace(0, 1, n) * 2 - 1; ang = np.arctan2(ring[:, 0] - c[0], -(ring[:, 1] - c[1])); o = np.argsort(ang); get = lambda i, a: np.interp(a, ang[o], ring[o, i], period=2 * np.pi); gap = spec["clothes"]["top"].get("collar_gap", 0.10); a = np.linspace(gap, 2 * np.pi - gap, n); a = (a + np.pi) % (2 * np.pi) - np.pi; B = np.column_stack([get(i, a) for i in range(3)]); e = unit(np.column_stack([B[:, :2] - c[:2], 0 * a])); f = np.abs(a) / np.pi         # 0 at the throat, 1 at the back
    P_at = lambda keys, x: np.array([np.interp(x, [q[0] for q in keys], [q[1][i] for q in keys]) for i in range(2)]).T
    # Rows from the inside of the neck over the rim to the outside. (outward, up) in millimeters, at the throat, the side, and the back.
    rows = [((3, -8), (2, -4), (0, 0)), ((3, 4), (-2, 14), (-4, 18)), ((5, 14), (-2, 32), (-2, 40)), ((10, 20), (6, 46), (12, 56)), ((17, 19), (20, 50), (34, 58)), ((23, 12), (34, 42), (54, 44)), ((25, 2), (44, 24), (64, 14)), ((23, -8), (47, 4), (66, -26)), ((18, -17), (44, -12), (60, -68)), ((11, -22), (36, -22), (46, -104)), ((5, -20), (26, -24), (30, -122)), ((2, -12), (16, -18), (14, -108))]
    m = lambda x: x * x * (3 - 2 * x); g = lambda r, i: np.interp(m(f), [0, 0.42, 1], [q[i] for q in r]); narrow = np.array([1 - 0.42 * m(np.clip((f - 0.55) / 0.45, 0, 1)) * (i / 11) ** 1.5 for i in range(12)]); Q = []
    for i, r in enumerate(rows): out_, up = g(r, 0) / 1000 * k, g(r, 1) / 1000 * k; p = B + e * out_[:, None] + UPZ * up[:, None]; p[:, 0] *= narrow[i]; Q.append(p)
    Q = np.array(Q); flat = Q.reshape(-1, 3); flat = flat + 0.0045 * k * noise(flat, 0.045, 71, 2)[:, None] * np.repeat(np.sin(np.pi * np.arange(12) / 11), n)[:, None] * np.repeat(e[None], 12, 0).reshape(-1, 3); V, NV = over; t = cKDTree(V)
    for _ in range(4): d, i = t.query(flat, k=4); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); nn = unit((NV[i] * w[..., None]).sum(1)); deep = ((flat[:, None] - V[i]) * NV[i] * w[..., None]).sum((1, 2)); flat = flat + nn * (np.maximum(0.004 - deep, 0) * (d[:, 0] < 0.05) * np.repeat(np.arange(12) > 2, n))[:, None]
    d, i = t.query(flat, k=4); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); nn = unit((NV[i] * w[..., None]).sum(1)); deep = ((flat[:, None] - V[i]) * NV[i] * w[..., None]).sum((1, 2)); row = np.repeat(np.arange(12), n); flat = flat + nn * (np.where(row == 11, -0.004 - deep, np.where(row == 10, np.minimum(0.006 - deep, 0), 0)) * (d[:, 0] < 0.05))[:, None]      # its lower edge ends inside the cloth of the top
    if spec.get("toon"):
        q = flat.reshape(12, n, 3)
        for _ in range(8): q[5:, 1:-1] = 0.5 * q[5:, 1:-1] + 0.25 * (q[5:, 2:] + q[5:, :-2])
        if spec["clothes"]["top"].get("open"):      # the roll is closed and round where it ends beside the shirt
            tip = q[5:8].mean(0) - UPZ * 0.004 * k
            for j, x in ((0, 0.92), (1, 0.42), (2, 0.10)):
                for i in (j, n - 1 - j): q[:, i] += (tip[i] - q[:, i]) * x
        flat = q.reshape(-1, 3)
    F = [[r * n + j, r * n + j + 1, (r + 1) * n + j + 1, (r + 1) * n + j] for r in range(11) for j in range(n - 1)]; q = F[6 * (n - 1) + n // 2]; F = F if np.cross(flat[q[2]] - flat[q[0]], flat[q[3]] - flat[q[1]]) @ e[n // 2] > 0 else [x[::-1] for x in F]; N = normals(flat, F); near = nearest(flat, over[0], W); eye = np.eye(len(BONES)); near = near * 0.75 + 0.25 * eye[IX["upchest"]]; y = strips.y; strips.rows[("top", "hood")] = (y, 0.020, False, "top"); strips.y += 0.024
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q[6], axis=0), axis=1))]); up = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=2).mean(1))]); uv = np.stack(np.meshgrid(0.004 + 0.74 * around / around[-1], y + 0.020 * up / up[-1]), -1).reshape(-1, 2); cloth.add(flat, N, uv, (LAYERS[spec["clothes"]["top"]["cloth"]] / 8, 1, 0, 1), near, F, UV2=np.stack(np.meshgrid(around, up), -1).reshape(-1, 2) / TILE["fleece"])
    for s in (1, -1):
        p0 = flat[8 * n + (0 if s * a[0] > 0 else n - 1)]; line = np.array([p0 + [s * 0.004, -0.004, 0.004], p0 + [s * 0.007, -0.006, -0.012], *[p0 + [s * (0.008 + 0.003 * np.sin(j)), -0.004, -0.012 - 0.021 * j] for j in range(1, 6)]]); d, i = t.query(line); line = line + NV[i] * np.maximum(0.0045 - ((line - V[i]) * NV[i]).sum(1), 0)[:, None]
        if spec.get("toon"): line[1:, 0] = np.linspace(line[1, 0], line[1, 0] + s * 0.004, len(line) - 1); line[1:, 1] = np.minimum(line[1:, 1], np.linspace(line[1, 1], line[-1, 1], len(line) - 1)) - 0.004 * k; line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[2:] + line[:-2])
        r = np.array([0.0017] * 5 + [0.0024, 0.0020]) * k; PT, NT, FT = tube(line, r, 5); cloth.add(PT, NT, np.tile([0.97, 0.97], (len(PT), 1)), (LAYERS["rib"] / 8, 0.4, 0, 1), nearest(PT, V, W), FT, UV2=np.zeros((len(PT), 2)))


DETAIL = {"band": (0.80, 0.86), "metal": (0.88, 0.86), "strap": (0.96, 0.86)}      # plain spots for small things in the picture of the clothes


def opening(spec, top, low, k):
    """Half of how wide a jacket stands open, for heights between its hem and its collar. The cloth in between is painted as the shirt below it."""
    w = spec["clothes"]["top"]["open"]["wide_mm"]; return lambda z: np.interp((np.asarray(z) - low) / (top - low), np.linspace(0, 1, len(w)), np.array(w[::-1]) / 1000 * k)


def worn(cloth, first):
    """What has been added since the point `first`: points, weights, and triangles."""
    P, W = np.concatenate(cloth.rows["P"])[first:], np.concatenate(cloth.rows["W"])[first:]; return P, W, np.array([[f[0], f[j], f[j + 1]] for f in cloth.F if f[0] >= first for j in range(1, len(f) - 1)]) - first


def front(cloth, spec, k, first, collar):
    """The two edges of an open jacket: soft bands from the collar to the hem, with buttons or a zipper."""
    from trimesh import Trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    P, W, T = worn(cloth, first); ray = RayMeshIntersector(Trimesh(P, T, process=False)); c = spec["clothes"]["top"]["open"]; top, low = collar[:, 2].min() + 0.004 * k, P[np.abs(P[:, 0]) < 0.05][:, 2].min(); wide = opening(spec, top, low, k); band = c.get("band_mm", 20) / 2000 * k; n = 30; z = np.linspace(top + 0.006 * k, low - 0.002, n); v = np.linspace(-1, 1, 7); fat = np.array([-1.5, 3.6, 4.6, 4.8, 4.6, 3.6, -1.5]) / 1000 * k * c.get("thick", 1.0)
    def on(x, z):
        x, z = x.ravel(), z.ravel(); loc, i, _ = ray.intersects_location(np.column_stack([x, np.full(len(x), -1.0), z]), np.tile([0, 1.0, 0], (len(x), 1)), multiple_hits=False); y = np.full(len(x), np.nan); y[i] = loc[:, 1]; bad = np.isnan(y); y[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), y[~bad]); return np.column_stack([x, y, z])
    for s in (1, -1):
        X = s * (wide(z)[:, None] + band * v); Q = on(X, np.repeat(z[:, None], 7, 1)).reshape(n, 7, 3)
        for _ in range(3): Q[1:-1, :, 1] = np.minimum(Q[1:-1, :, 1], 0.5 * Q[1:-1, :, 1] + 0.25 * (Q[2:, :, 1] + Q[:-2, :, 1]))
        N0 = unit(np.cross(np.gradient(Q, axis=0), np.gradient(Q, axis=1))); N0 *= np.sign(-N0[..., 1:2]); R = (Q + N0 * fat[:, None]).reshape(-1, 3); F = [[a * 7 + j, a * 7 + j + 1, (a + 1) * 7 + j + 1, (a + 1) * 7 + j] for a in range(n - 1) for j in range(6)]; f = F[60]; F = F if np.cross(R[f[2]] - R[f[0]], R[f[3]] - R[f[1]])[1] < 0 else [q[::-1] for q in F]
        near = nearest(R, P, W); layer = LAYERS[c.get("cloth", spec["clothes"]["top"]["cloth"])]; cloth.add(R, normals(R, F), np.tile(DETAIL["band"], (len(R), 1)), (layer / 8, 0.6, 0, 1), near, F, UV2=np.column_stack([np.tile(v * band, n), np.repeat(z, 7)]) / TILE[c.get("cloth", spec["clothes"]["top"]["cloth"])])
        if c.get("buttons") and s > 0:
            for a in np.linspace(0.10, 0.90, c["buttons"]):
                i = int(round(a * (n - 1))); m, o = Q[i, 3], N0[i, 3]; disc(cloth, m + o * 0.0044 * k, o, 0.0062 * k, 0.0022 * k, near[i * 7 + 3])
        if c.get("zip"): line = Q[:, 0] + N0[:, 3] * 0.0032 * k; A, B, C = tube(line, 0.0017 * k, 4); cloth.add(A, B, np.tile(DETAIL["metal"], (len(A), 1)), (LAYERS["rib"] / 8, 0, 0, 1), nearest(A, P, W), C, UV2=np.zeros((len(A), 2)))


def disc(cloth, at, out, r, tall, w, spot_="metal", n=12, rim=0.86):
    """A small round thing that lies flat: a button, a watch, a pendant."""
    a = unit(np.cross(out, [0.02, 0.01, 1.0])); b = np.cross(out, a); q = np.linspace(0, 2 * np.pi, n, endpoint=False); c = np.cos(q)[:, None] * a + np.sin(q)[:, None] * b; P = np.concatenate([at + c * r, at + c * r + out * tall * 0.7, at + c * r * rim + out * tall, [at + out * tall]]); F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(2) for j in range(n)] + [[2 * n + j, 2 * n + (j + 1) % n, 3 * n] for j in range(n)]
    F = F if np.cross(P[F[-1][1]] - P[F[-1][0]], P[F[-1][2]] - P[F[-1][0]]) @ out > 0 else [f[::-1] for f in F]; cloth.add(P, normals(P, F), np.tile(DETAIL[spot_], (len(P), 1)), (LAYERS["rib"] / 8, 0, 0, 1), np.tile(w, (len(P), 1)), F, UV2=np.zeros((len(P), 2)))


def necklace(cloth, spec, k, collar, first):
    """A fine chain that lies on the shirt, with a small round pendant."""
    P, W, T = worn(cloth, first); N = normals(P, T); c = collar.mean(0); a = np.linspace(-np.pi, np.pi, 49)[:-1]; ang = np.arctan2(collar[:, 0] - c[0], -(collar[:, 1] - c[1])); o = np.argsort(ang); B = np.column_stack([np.interp(a, ang[o], collar[o, i], period=2 * np.pi) for i in range(3)]); f = np.cos(a / 2) ** 6; e = unit((B - c) * [1, 1, 0]); G = B + e * (0.007 + 0.020 * f)[:, None] * k - UPZ * (0.002 + 0.055 * f)[:, None] * k; t = cKDTree(P)
    for _ in range(5): d, i = t.query(G, k=6); w = 1 / (d + 2e-3) ** 2; w /= w.sum(1, keepdims=True); nn = unit((N[i] * w[..., None]).sum(1)); deep = ((G[:, None] - P[i]) * N[i] * w[..., None]).sum((1, 2)); G = G + nn * (0.0030 * k - deep)[:, None]; G = 0.5 * G + 0.25 * (np.roll(G, 1, 0) + np.roll(G, -1, 0))
    if "open" in spec: d, i = t.query(G); hide = smooth(-0.004, 0.004, np.abs(G[:, 0]) - opening({"clothes": {"top": spec}}, collar[:, 2].min() + 0.004 * k, P[:, 2].min(), k)(G[:, 2])); G = G - N[i] * (0.009 * k * hide)[:, None]      # it goes under the jacket
    G = np.concatenate([G, G[:1]]); A, B, C = tube(G, 0.0013 * k, 4); cloth.add(A, B, np.tile(DETAIL["metal"], (len(A), 1)), (LAYERS["rib"] / 8, 0, 0, 1), nearest(A, P, W), C, UV2=np.zeros((len(A), 2))); m = G[24]; i = t.query(m)[1]; disc(cloth, m - UPZ * 0.008 * k, unit(N[i]), 0.0075 * k, 0.003 * k, W[i])


def watch(cloth, h, M, k):
    """A watch on the left wrist."""
    A = shape.limbs(h, M)["arm_l"]; q = np.linspace(0, 2 * np.pi, 21)[:-1]; at = 0.026 * k; r = A.curve(at)(q); rows = np.array([A.point(at + d * k, q, r + o * k) for d, o in ((-0.009, -0.001), (-0.0085, 0.0030), (0.0085, 0.0030), (0.009, -0.001))]); n = 20; P = rows.reshape(-1, 3); F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(3) for j in range(n)]; f = F[n]; F = F if np.cross(P[f[2]] - P[f[0]], P[f[3]] - P[f[1]]) @ (P[f[0]] - rows[1].mean(0)) > 0 else [x[::-1] for x in F]; w = 0.65 * np.eye(len(BONES))[IX["foretwist_l"]] + 0.35 * np.eye(len(BONES))[IX["hand_l"]]
    cloth.add(P, normals(P, F), np.tile(DETAIL["strap"], (len(P), 1)), (LAYERS["rib"] / 8, 0, 0, 1), np.tile(w, (len(P), 1)), F, UV2=np.zeros((len(P), 2))); back = M[IX["hand_l"], :3, 2]; j = int(np.argmax(unit(rows[2] - rows[2].mean(0)) @ back)); o = unit(rows[2][j] - rows[2].mean(0)); disc(cloth, (rows[1][j] + rows[2][j]) / 2 - o * 0.001 * k, o, 0.0155 * k, 0.0060 * k, w, n=18, rim=0.80)


def shirt(cloth, spec, h, M, ring, over, W, strips):
    """The collar of a shirt worn under the sweater: it stands up around the neck, folds over, and ends in two points at the front."""
    k = h.scale / 0.1; c = ring.mean(0); n = 41; ang = np.arctan2(ring[:, 0] - c[0], -(ring[:, 1] - c[1])); o = np.argsort(ang); gap = spec["clothes"]["top"].get("collar_gap", 0.13); a = np.linspace(gap, 2 * np.pi - gap, n); a = (a + np.pi) % (2 * np.pi) - np.pi; B = np.column_stack([np.interp(a, ang[o], ring[o, i], period=2 * np.pi) for i in range(3)]); e = unit(np.column_stack([B[:, :2] - c[:2], 0 * a])); f = np.abs(a) / np.pi; point = np.exp(-((f - 0.04 - (gap - 0.13) / np.pi) / 0.13) ** 2)
    rows = [(0, 2), (0.5, 12), (1.5, 21), (4.5, 24.5), (8.5, 22), (12, 13), (15.5, 3), (18, -6)]; Q = np.array([B + e * (u * k / 1000 + point * 0.006 * k * (i / 7) ** 2)[:, None] + UPZ * ((v + 4 * smooth(0.1, 0.8, f) - point * 17 * max(0, (i - 3) / 4) ** 1.4 - (1 - smooth(0.0, 0.25, f)) * 7) * k / 1000)[:, None] + np.column_stack([np.sign(a) * point * 0.010 * k * max(0, (i - 3) / 4), 0 * a, 0 * a]) for i, (u, v) in enumerate(rows)]); flat = Q.reshape(-1, 3); V, NV = over; t = cKDTree(V)
    for _ in range(3): d, i = t.query(flat, k=4); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); nn = unit((NV[i] * w[..., None]).sum(1)); deep = ((flat[:, None] - V[i]) * NV[i] * w[..., None]).sum((1, 2)); flat = flat + nn * (np.maximum(0.0045 - deep, 0) * (d[:, 0] < 0.04) * np.repeat(np.arange(8) > 3, n))[:, None]
    F = [[r * n + j, r * n + j + 1, (r + 1) * n + j + 1, (r + 1) * n + j] for r in range(7) for j in range(n - 1)]; q = F[5 * (n - 1) + n // 2]; F = F if np.cross(flat[q[2]] - flat[q[0]], flat[q[3]] - flat[q[1]]) @ e[n // 2] > 0 else [x[::-1] for x in F]; N = normals(flat, F); y = strips.y; strips.rows[("top", "shirt")] = (y, 0.020, False, "top"); strips.y += 0.024
    around = np.linspace(0, 1, n); up = np.linspace(0, 1, 8); uv = np.stack(np.meshgrid(0.004 + 0.74 * around, y + 0.020 * up), -1).reshape(-1, 2); cloth.add(flat, N, uv, (LAYERS["jersey"] / 8, 0.3, 0, 1), nearest(flat, over[0], W), F, UV2=np.stack(np.meshgrid(around * 0.4, up * 0.05), -1).reshape(-1, 2) / TILE["jersey"])


def glasses(meshes, g, h, W0):
    """Glasses from plain numbers: width and height of each lens, how round, how thick the frame, and its color (see cloth.py)."""
    from body import EYE
    k = h.scale / 0.1 * g.get("size", 1.0); eye = h.V[list(EYE)].mean(0); w, tall, round_, thick = g.get("width_mm", 48) / 2000 * k, g.get("height_mm", 40) / 2000 * k, g.get("round", 0.6), g.get("frame_mm", 2.6) / 2000 * k; nose = h.V[h.body]; nose = nose[(np.abs(nose[:, 0]) < 0.004) & (np.abs(nose[:, 2] - eye[2]) < 0.006)][:, 1].min(); front = min(nose - 0.002, eye[1] - 0.026 * k); q = np.linspace(0, 2 * np.pi, 28, endpoint=False); e = 2 + 4 * (1 - round_); one = np.eye(len(BONES))[IX["head"]]; cloth, clear_ = meshes["cloth"], meshes["cornea"]; spot_ = lambda n: np.tile([0.80, 0.97], (n, 1)); at = (0.7, 0.0, 0, 1)
    cx = max(eye[0] + 0.001, w + 0.008 * k); se = lambda c, s: np.sign(c) * np.abs(c) ** (2 / e); X_, Z_ = se(np.cos(q), 0) * w, se(np.sin(q), 0) * tall; bow = lambda x: front + 0.18 * np.maximum(np.abs(x) - 0.012, 0) ** 1.0 * 0.35
    def add(P, N, F): cloth.add(P, N, spot_(len(P)), at, np.tile(one, (len(P), 1)), F, UV2=np.zeros((len(P), 2)))
    for s in (1, -1):
        x = s * cx + X_ * s; line = np.column_stack([x, bow(x), eye[2] - 0.003 * k + Z_]); P, N, F = tube(np.concatenate([line, line[:1]]), thick, 5); add(P, N, F)
        c = np.array([[s * cx, bow(s * cx) - 0.001, eye[2] - 0.003 * k]]); L = np.concatenate([line, c]); F = [[j, (j + 1) % 28, 28] for j in range(28)]; F = F if s < 0 else [f[::-1] for f in F]; clear_.add(L, unit(np.column_stack([(L[:, 0] - s * cx) * 2, np.full(29, -1.0), (L[:, 2] - eye[2]) * 2])), np.zeros((29, 2)), (0, 0, 0, 1), np.tile(one, (29, 1)), F)
        ear = h.V[h.body]; ear = ear[(ear[:, 2] > eye[2] - 0.012) & (ear[:, 2] < eye[2] + 0.02)]; out = lambda y: (np.abs(ear[np.abs(ear[:, 1] - y) < 0.009][:, 0]).max() if (np.abs(ear[:, 1] - y) < 0.009).any() else 0.07 * k) + 0.003; x0 = s * (cx + w); ys = np.linspace(front + 0.008, eye[1] + 0.082 * k, 7); arm = np.array([[x0, bow(x0), eye[2] + 0.010 * k]] + [[s * max(out(y), cx + w - 0.004), y, eye[2] + 0.010 * k] for y in ys[1:]] + [[s * (out(ys[-1]) - 0.002), ys[-1] + 0.016 * k, eye[2] - 0.012 * k]]); P, N, F = tube(arm, thick * 0.9, 5); add(P, N, F)
    bridge = np.array([[x, bow(0) - 0.001, eye[2] + 0.004 * k + 0.004 * k * np.cos(x / (cx - w) * 1.4)] for x in np.linspace(-(cx - w), cx - w, 6)]); P, N, F = tube(bridge, thick, 5); add(P, N, F)


def shade(done, rays=96):
    """How open every point is to the light around it. Hair counts as half closed."""
    from trimesh import Trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    def body(names): n, P, T = 0, [], []; [(P.append(done[q]["P"]), T.append(done[q]["T"] + sum(len(p) for p in P[:-1]))) for q in names]; return RayMeshIntersector(Trimesh(np.concatenate(P), np.concatenate(T), process=False))
    solid, locks = body(["skin", "cloth"]), body(["hair"]); r = np.random.default_rng(4); u, v = (np.arange(rays) + 0.5) / rays, (np.arange(rays) * 0.618034) % 1; D = np.stack([np.sqrt(u) * np.cos(2 * np.pi * v), np.sqrt(u) * np.sin(2 * np.pi * v), np.sqrt(1 - u)], -1)
    for q in ("skin", "cloth", "hair"):
        m = done[q]; N = unit(m["N"]); a = unit(np.cross(N, np.where(np.abs(N[:, 2:]) < 0.9, UPZ, [1.0, 0, 0]))); b = np.cross(N, a); d = D[None, :, :1] * a[:, None] + D[None, :, 1:2] * b[:, None] + D[None, :, 2:] * N[:, None]; o = np.repeat(m["P"] + N * (0.004 if q == "hair" else 0.0022), rays, 0); d = d.reshape(-1, 3); far = o + d * 0.45
        # A short way only: what is far away is the room, and the room has its own light.
        hit = solid.intersects_first(o, d) >= 0; dim = locks.intersects_any(o, d) if q != "hair" else np.zeros(len(o), bool); open_ = 1 - np.maximum(hit * 1.0, dim * 0.55).reshape(-1, rays).mean(1); m["C"] = m["C"].copy(); m["C"][:, 3] = np.clip(0.12 + 0.95 * open_, 0, 1)


def paint_cloth(m, bakes, spec, h, M, floor, strips, size):
    """The color of the clothes, and their folds, seams, and shine, in one picture for each person."""
    from cloth import draw
    return draw(m, bakes, spec, h, M, floor, strips, size)


if __name__ == "__main__":
    if sys.argv[1] == "cut": cut(sys.argv[2], sys.argv[3])
    else: sew(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1024)
