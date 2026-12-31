"""Writes the finished people and their clips as GLB files.

    glb.py person <id> <folder> [<file>]     <id>.glb, or another file for an outfit: four meshes on one skeleton
    glb.py clips <folder>           people-clips.glb: the same skeleton with all clips, and no mesh

The files keep the names of the materials only. The pictures are in materials/. From the axes of Blender to those of glTF: x, z, -y.
"""
import json, pathlib, struct, sys
import numpy as np
from rig import BONES, PARENT

C = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]); HERE = pathlib.Path(__file__).parent
FLOAT, U8, U16 = 5126, 5121, 5123


def quat(R):
    """Turns as x, y, z, w."""
    R = np.asarray(R); m = R.reshape(-1, 3, 3); K = np.stack([1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]], -1); b = K.argmax(1); q = np.zeros((len(m), 4)); a = lambda i, j: m[:, i, j]
    parts = {0: (K[:, 0], a(1, 0) + a(0, 1), a(0, 2) + a(2, 0), a(2, 1) - a(1, 2)), 1: (a(1, 0) + a(0, 1), K[:, 1], a(2, 1) + a(1, 2), a(0, 2) - a(2, 0)), 2: (a(0, 2) + a(2, 0), a(2, 1) + a(1, 2), K[:, 2], a(1, 0) - a(0, 1)), 3: (a(2, 1) - a(1, 2), a(0, 2) - a(2, 0), a(1, 0) - a(0, 1), K[:, 3])}
    for k, p in parts.items(): s = b == k; q[s] = np.stack(p, -1)[s]
    return (q / np.linalg.norm(q, axis=1, keepdims=True)).reshape(*R.shape[:-2], 4)


class File:
    def __init__(self): self.d = {"asset": {"version": "2.0", "generator": "assets/people/glb.py"}, "bufferViews": [], "accessors": [], "nodes": [], "scenes": [{"nodes": []}], "scene": 0}; self.b = bytearray()
    def put(self, a, kind, comp, target=None, norm=False, bounds=False):
        a = np.asarray(a); raw = a.astype({FLOAT: "<f4", U8: "u1", U16: "<u2"}[comp]); w = raw.shape[1] if raw.ndim > 1 else 1; step = raw.itemsize * w; pad = -step % 4 if target == 34962 else 0
        data = np.pad(raw.reshape(len(raw), -1).view("u1").reshape(len(raw), -1), ((0, 0), (0, pad))).tobytes() if pad else raw.tobytes(); view = {"buffer": 0, "byteOffset": len(self.b), "byteLength": len(data)} | ({"target": target} if target else {}) | ({"byteStride": step + pad} if pad else {}); self.b += data + b"\0" * (-len(data) % 4); self.d["bufferViews"].append(view)
        acc = {"bufferView": len(self.d["bufferViews"]) - 1, "componentType": comp, "count": len(raw), "type": kind} | ({"normalized": True} if norm else {}) | ({"min": np.atleast_1d(raw.min(0)).tolist(), "max": np.atleast_1d(raw.max(0)).tolist()} if bounds else {}); self.d["accessors"].append(acc); return len(self.d["accessors"]) - 1
    def save(self, path):
        self.d["buffers"] = [{"byteLength": len(self.b)}]; j = json.dumps(self.d, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(self.b)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(self.b), b"BIN\0") + self.b)
    def bones(self, M, name, extras):
        """The skeleton below one node. Returns the numbers of the bones."""
        n = self.d["nodes"]; root = len(n); n.append({"name": name, "extras": extras, "children": [root + 1]}); self.d["scenes"][0]["nodes"] = [root]
        for i, b in enumerate(BONES):
            p = PARENT[i]; R = M[p, :3, :3].T @ M[i, :3, :3] if p >= 0 else C @ M[i, :3, :3]; t = M[p, :3, :3].T @ (M[i, :3, 3] - M[p, :3, 3]) if p >= 0 else C @ M[i, :3, 3]; kids = [root + 1 + j for j, q in enumerate(PARENT) if q == i]; n.append({"name": b, "translation": t.tolist(), "rotation": quat(R).tolist()} | ({"children": kids} if kids else {}))
        return [root + 1 + i for i in range(len(BONES))]


def whole(w):
    """Shares as whole numbers that add up to 255."""
    a = np.floor(w * 255).astype(int); a[:, 0] += 255 - a.sum(1); return a


def person(who, folder, to=None):
    to = pathlib.Path(to or HERE / f"{who}.glb")
    z = np.load(f"{folder}/{who}.npz"); f = File(); facts = {**json.loads(str(z["facts"])), "hair": json.loads((HERE / f"{who}.json").read_text())["hair"]["color"]}; joints = f.bones(z["M"], who, facts); four = np.eye(4); four[:3, :3] = C; inv = np.array([np.linalg.inv(four @ m) for m in z["M"]]); f.d["skins"] = [{"joints": joints, "skeleton": joints[0], "inverseBindMatrices": f.put(inv.transpose(0, 2, 1).reshape(-1, 16), "MAT4", FLOAT)}]; f.d["materials"], f.d["meshes"] = [], []; number = who.split("-")[1]
    for k, mat in (("skin", f"skin-{who}"), ("cornea", "skin-cornea"), ("hair", "hair-strands"), ("cloth", f"cloth-people-{number}")):
        P, N, UV = z[k + ".P"] @ C.T, z[k + ".N"] @ C.T, z[k + ".UV"]; V = lambda *a, **b: f.put(*a, target=34962, **b); at = {"POSITION": V(P, "VEC3", FLOAT, bounds=True), "NORMAL": V(N, "VEC3", FLOAT), "TEXCOORD_0": V(np.column_stack([UV[:, 0], 1 - UV[:, 1]]), "VEC2", FLOAT), "JOINTS_0": V(z[k + ".J"], "VEC4", U8), "WEIGHTS_0": V(whole(z[k + ".W"]), "VEC4", U8, norm=True)}
        if k != "cornea": at["COLOR_0"] = V(np.round(z[k + ".C"] * 255), "VEC4", U8, norm=True)
        if k == "cloth": U = z[k + ".UV2"]; at["TEXCOORD_1"] = V(np.column_stack([U[:, 0], 1 - U[:, 1]]), "VEC2", FLOAT)
        f.d["materials"].append({"name": mat, "doubleSided": k == "hair"}); f.d["meshes"].append({"name": k, "primitives": [{"attributes": at, "indices": f.put(z[k + ".T"].ravel(), "SCALAR", U16, target=34963), "material": len(f.d["materials"]) - 1}]}); f.d["nodes"].append({"name": k, "mesh": len(f.d["meshes"]) - 1, "skin": 0}); f.d["nodes"][0]["children"].append(len(f.d["nodes"]) - 1)
    f.save(to); print(to.stem, round(to.stat().st_size / 1e6, 2), "MB")


def clips(folder):
    from clips import RIG
    z = np.load(f"{folder}/clips.npz"); info = json.loads(open(f"{folder}/clips.json").read()); f = File(); J = f.bones(RIG.M, "people-clips", info); f.d["animations"] = []
    for n, c in info["clips"].items():
        t = f.put(z[n + ".t"], "SCALAR", FLOAT, bounds=True); R = z[n + ".R"].copy(); R[:, 0] = C @ R[:, 0]; q = quat(R); sign = np.sign((q[1:] * q[:-1]).sum(-1)); sign[sign == 0] = 1; q[1:] *= np.cumprod(sign, 0)[..., None]; use = range(len(BONES)) if c["bones"] == "all" else [BONES.index(b) for b in c["bones"]]; S, H = [], []
        for i in use: S.append({"input": t, "output": f.put(q[:, i], "VEC4", FLOAT), "interpolation": "LINEAR"}); H.append({"sampler": len(S) - 1, "target": {"node": J[i], "path": "rotation"}})
        if c["bones"] == "all": S.append({"input": t, "output": f.put(z[n + ".hips"] @ C.T, "VEC3", FLOAT), "interpolation": "LINEAR"}); H.append({"sampler": len(S) - 1, "target": {"node": J[0], "path": "translation"}})
        f.d["animations"].append({"name": n, "samplers": S, "channels": H})
    f.save(HERE / "people-clips.glb"); print("people-clips", round((HERE / "people-clips.glb").stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__": person(*sys.argv[2:5]) if sys.argv[1] == "person" else clips(sys.argv[2])
