"""Turns a plain description of a pose into the turn of every bone. Only numpy.

Everything is said in the axes of Blender, in meters and degrees: x to the person's left, -y to the front, z up. Legs always reach for a place
on the floor. Arms either swing (angles) or reach for a place too.
"""
import numpy as np
from rig import BONES, FINGERS, IX, PARENT, frame, unit

X, FRONT, UP = np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, 1.0]); UPRIGHT = frame(UP, FRONT); FLIP = np.array([-1.0, 1, 1])


def turn(axis, deg):
    a = np.radians(deg); x, y, z = unit(axis); c, s = np.cos(a), np.sin(a); C = 1 - c; return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def body(yaw=0, pitch=0, roll=0):
    """yaw: to the left. pitch: leaning forward. roll: leaning to the left."""
    return turn(UP, yaw) @ turn(X, pitch) @ turn(-FRONT, roll)


def reach(a, b, l0, l1, pole):
    """The middle joint of a limb from a to b. pole: the way the joint points."""
    d = b - a; far = np.linalg.norm(d); d = d / far; far = min(far, (l0 + l1) * 0.9985); t = (l0 * l0 - l1 * l1 + far * far) / (2 * far); up = unit(pole - d * (pole @ d)); return a + d * t + up * np.sqrt(max(l0 * l0 - t * t, 0)), a + d * far


def twist(R0, R):
    """How far R is turned around its own y axis, compared with R0 swung straight to it. In degrees."""
    y0, y1 = R0[:, 1], R[:, 1]; v = np.cross(y0, y1); c = y0 @ y1; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); S = (np.eye(3) + K + K @ K / (1 + c)) @ R0; return np.degrees(np.arctan2(S[:, 0] @ R[:, 2], S[:, 2] @ R[:, 2]))


class Rig:
    """The joints of one body at rest."""
    def __init__(self, M):
        self.M = M; self.R0 = M[:, :3, :3]; self.at = np.array([self.R0[p].T @ (M[i, :3, 3] - M[p, :3, 3]) if p >= 0 else M[i, :3, 3] for i, p in enumerate(PARENT)]); L = lambda a, b: np.linalg.norm(M[IX[a], :3, 3] - M[IX[b], :3, 3])
        self.leg = L("thigh_l", "shin_l"), L("shin_l", "foot_l"); self.arm = L("arm_l", "fore_l"), L("fore_l", "hand_l"); self.hip = M[IX["hips"], :3, 3]; self.ankle = M[IX["foot_l"], 2, 3]; self.ball = np.linalg.norm((M[IX["toe_l"], :3, 3] - M[IX["foot_l"], :3, 3])[:2]); self.high = M[IX["thigh_l"], 2, 3]
        self.rest = np.array([self.R0[p].T @ self.R0[i] if p >= 0 else self.R0[i] for i, p in enumerate(PARENT)])

    def solve(self, p):
        """p: hips (move, turn), spine, head, and for each side leg, arm, fingers. Returns the turn of each bone against its parent, and where the hips are."""
        G, at = [None] * len(BONES), np.zeros((len(BONES), 3)); s = lambda n, R: G.__setitem__(IX[n], R)
        def put(n): i = IX[n]; q = PARENT[i]; at[i] = at[q] + G[q] @ self.at[i]; return at[i]
        H = body(*p.get("hips", (0, 0, 0))); at[0] = self.hip * [0, 1, 1] + p.get("move", np.zeros(3)); s("hips", H @ UPRIGHT); R = H; sp = np.array(p.get("spine", (0, 0, 0)), float)
        for n, f in (("spine", 0.30), ("chest", 0.35), ("upchest", 0.35)): put(n); R = R @ body(*(sp * f)); s(n, R @ UPRIGHT)
        T = R; hd = np.array(p.get("head", (0, 0, 0)), float); level = p.get("level", 0.0)                            # level: how much the head keeps looking ahead whatever the body does
        free = body(*hd); own = T @ body(*hd); mix = self.between(own, free, level); put("neck"); s("neck", self.between(T, mix, 0.45) @ UPRIGHT); put("head"); s("head", mix @ UPRIGHT)
        for t in "lr": put(f"eye_{t}"); put(f"lid_{t}"); s(f"eye_{t}", G[IX["head"]] @ turn(X, p.get("gaze", 0))); s(f"lid_{t}", G[IX["head"]] @ turn(X, p.get("lids", 0)))
        for t, k in (("l", 1), ("r", -1)):
            m = FLIP if k < 0 else np.ones(3); g = p["leg_" + t]; hip = put("thigh_" + t); put_ = lambda v: np.asarray(v, float) * m
            foot = turn(UP, k * g.get("yaw", 6)) @ turn(X, -g.get("pitch", 0)) @ turn(-FRONT, k * g.get("roll", 0)) if "turn" not in g else g["turn"]; pole = turn(UP, k * g.get("out", 6)) @ unit(g.get("pole", FRONT) * m); knee, an = reach(hip, np.asarray(g["at"], float), *self.leg, pole)
            side = pole; s("thigh_" + t, frame(knee - hip, side)); put("shin_" + t); s("shin_" + t, frame(an - knee, side - 0 * side)); put("foot_" + t); s("foot_" + t, foot @ UPRIGHT @ FOOT); put("toe_" + t); s("toe_" + t, turn(foot @ X, -g.get("toe", 0)) @ G[IX["foot_" + t]])
            a = p["arm_" + t]; put("clavicle_" + t); lift, fore_ = a.get("shrug", (0, 0)); c = turn(UP, -k * fore_) @ turn(-FRONT, -k * lift) @ unit(self.R0[IX["clavicle_l"], :, 1] * m); s("clavicle_" + t, frame(T @ c, T @ UP)); sh = put("arm_" + t)
            if "at" in a:
                w = np.asarray(a["at"], float); w = at[IX["upchest"]] + T @ w if a.get("in", "chest") == "chest" else w; el, w = reach(sh, w, *self.arm, (T @ (np.asarray(a.get("pole", (0.25, 0.75, -0.6)), float) * m))); y, z, v = el - sh, None, w - el
                out = np.cross(np.cross(y, v), w - sh); z = out if np.linalg.norm(out) > 1e-6 else T @ -FRONT; z = z if z @ (el - (sh + w) / 2) > 0 else -z; Ra, Rf = frame(y, z), frame(v, z); q = lambda n, d: (np.asarray(a[n], float) * (m if a.get("mirror", True) else 1)) if n in a else d; Q = T if a.get("in", "chest") == "chest" else np.eye(3); Rh = frame(Q @ q("point", FRONT), Q @ q("back", X * k))
            else:
                flex, side_, roll, bend, pron, wrist = (a.get(n, d) for n, d in (("flex", 0), ("side", 8), ("roll", 0), ("bend", 15), ("pron", 0), ("wrist", 0))); Ra = turn(FRONT, side_) @ turn(X, -flex) @ frame(-UP, -FRONT) @ turn(UPY, roll); Rf = Ra @ turn(X, -bend); Rh = Rf @ turn(UPY, 90 + pron) @ turn(X, -wrist) @ turn(FZ, a.get("tilt", 0))
                S = np.diag(m); Ra, Rf, Rh = (T @ S @ r @ S for r in (Ra, Rf, Rh))
            # The skin of the upper arm turns bit by bit: hardly at the shoulder, fully at the elbow. The lower arm takes half of the turn of the hand.
            i = IX["arm_" + t]; pa = G[PARENT[i]] @ self.rest[i]; tw = twist(pa, Ra); s("arm_" + t, Ra @ turn(UPY, -0.55 * tw)); put("armtwist_" + t); s("armtwist_" + t, Ra); at[IX["fore_" + t]] = sh + Ra[:, 1] * self.arm[0]; s("fore_" + t, Rf); put("foretwist_" + t); q = IX["hand_" + t]; tw = twist(Rf @ self.rest[q], Rh); s("foretwist_" + t, Rf @ turn(UPY, 0.6 * tw)); s("hand_" + t, Rh)
            f = p.get("fingers_" + t, {})
            for n in FINGERS:
                c = f.get(n, f.get("all", (12, 18, 12))); fan = f.get("fan", 0) * {"index": -1, "middle": -0.2, "ring": 0.6, "little": 1.4}.get(n, 0)
                for j in range(3):
                    i = IX[f"{n}{j + 1}_{t}"]; r = self.rest[i].copy()
                    if n == "thumb": c = f.get("thumb", (0, 8, 8)); e = turn(UPY, k * f.get("thumb_roll", 38) * (j == 0)) @ turn(FZ, k * f.get("thumb_out", 12) * (j == 0)) @ turn(X, -c[j]); G[i] = G[PARENT[i]] @ r @ e
                    else: G[i] = G[PARENT[i]] @ straight(r, j) @ turn(FZ, k * fan * (j == 0)) @ turn(X, -c[j])
        L = np.array([G[p_].T @ G[i] if (p_ := PARENT[i]) >= 0 else G[i] for i in range(len(BONES))]); return L, at[0]

    def between(self, A, B, k):
        """A turn between two others."""
        D = A.T @ B; c = np.clip((np.trace(D) - 1) / 2, -1, 1); a = np.degrees(np.arccos(c)); v = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]); return A if a < 1e-4 else A @ turn(v, a * k)

    def place(self, L, hips):
        """Where every bone is in the end, as 4x4 matrices."""
        W = np.zeros((len(BONES), 4, 4)); W[:, 3, 3] = 1
        for i, p in enumerate(PARENT): W[i, :3, :3] = W[p, :3, :3] @ L[i] if p >= 0 else L[i]; W[i, :3, 3] = W[p, :3, 3] + W[p, :3, :3] @ self.at[i] if p >= 0 else hips
        return W

    def skin(self, W): return np.einsum("bij,bjk->bik", W, np.linalg.inv(self.M))


UPY, FZ = np.array([0, 1.0, 0]), np.array([0, 0, 1.0]); FOOT = np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])         # from upright to lying flat: along the foot, and up


def straight(r, j):
    """Fingers start from straight, whatever the resting hand does. Only their spread stays."""
    y = r[:, 1] * [0.12, 1, 0]; return frame(y, FZ) if j == 0 else np.eye(3)


def bend(z, L, hips):
    """A finished person (from finish.py) in a pose, as the same kind of file."""
    r = Rig(z["M"]); S = r.skin(r.place(L, hips)); out = {k: z[k] for k in z.files}
    for q in ("skin", "cornea", "hair", "cloth"): A = (S[z[q + ".J"]] * z[q + ".W"][..., None, None]).sum(1); P = z[q + ".P"]; out[q + ".P"] = np.einsum("nij,nj->ni", A[:, :3, :3], P) + A[:, :3, 3]; N = np.einsum("nij,nj->ni", A[:, :3, :3], z[q + ".N"]); out[q + ".N"] = unit_rows(N)
    return out
def unit_rows(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
