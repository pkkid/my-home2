"""How people move. Every clip is worked out in code on one plain body: feet that stand still on the ground first, everything else around them.

    clips.py <folder>       writes clips.npz: for each clip its times, the turn of every bone, and the way of the hips, and clips.json with its facts

Made for this project. No recorded movement is used.
"""
import json, sys
import numpy as np
from scipy.interpolate import CubicSpline
from human import Human
from pose import FRONT, UP, X, Rig, turn
from rig import BONES, FINGERS, IX, skeleton, unit
from skin import PLAIN

NEUTRAL = Human(PLAIN); RIG = Rig(skeleton(NEUTRAL)[0]); LEG = sum(RIG.leg); HEEL, BALL, LOW = 0.045, RIG.ball, RIG.ankle; WIDE = RIG.at[IX["thigh_l"]][0]; TAU = 2 * np.pi; TALL = LEG + LOW - RIG.high        # how far the hips rise when the legs are straight
EASY = {"all": (20, 26, 16), "index": (13, 20, 12), "middle": (18, 25, 15), "ring": (22, 28, 17), "little": (24, 28, 17), "thumb": (2, 12, 10), "fan": -2}
HANG = {"all": (30, 36, 22), "index": (20, 28, 16), "middle": (27, 35, 20), "ring": (32, 38, 22), "little": (35, 38, 22), "thumb": (5, 12, 12), "thumb_out": 46, "thumb_roll": 74, "fan": -4}      # a hand that hangs beside the thigh


def loop(keys):
    """A smooth curve through keys (phase, value) that closes on itself."""
    t, v = zip(*sorted(keys)); t, v = np.array([*t, t[0] + 1]), np.array([*v, v[0]], float); c = CubicSpline(t, v, bc_type="periodic"); return lambda x: c((x - t[0]) % 1 + t[0])


def foot(flat, pitch, side, yaw=0.0, lift=0.0, toe=0.0):
    """The ankle over a foot whose flat place on the floor is known. Toes up turn it over the heel, heel up over the ball, and the toes stay down."""
    k = 1 if side == "l" else -1; way = turn(UP, k * yaw) @ FRONT; p = np.array([flat[0], flat[1], LOW]); t = np.radians(pitch)
    if pitch > 0: c = p - way * HEEL - UP * LOW; r = p - c; a = np.array([r @ way, r[2]]); p = c + way * (a[0] * np.cos(t) - a[1] * np.sin(t)) + UP * (a[0] * np.sin(t) + a[1] * np.cos(t))
    elif pitch < 0: c = p + way * BALL - UP * (LOW - 0.012); r = p - c; a = np.array([r @ way, r[2]]); p = c + way * (a[0] * np.cos(t) - a[1] * np.sin(t)) + UP * (a[0] * np.sin(t) + a[1] * np.cos(t))
    return dict(at=p + UP * lift, pitch=pitch, yaw=yaw, toe=toe)


def step(x, stride, duty, way, spread, yaw, side, pitch, lift, mid=0.0):
    """One foot at phase x of its own step, which starts when it lands. It stands still on the ground for `duty` of the time, then swings."""
    travel = stride * duty; s = 1 if side == "l" else -1
    if x < duty: along = travel * (0.5 - x / duty); up = 0.0
    else:
        u = (x - duty) / (1 - duty); v = -stride * (1 - duty); h = np.array([2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2]); along = h @ [-travel / 2, v, travel / 2, v * 0.75]; up = lift(u)
    p = pitch(x); toe = max(0, -p) if x < duty else max(0, -p) * max(0, 1 - 5 * (x - duty) / (1 - duty)); flat = way * along + [s * spread, mid, 0]; return foot(flat, p, side, yaw, up, toe * 0.85)


def walk(t):
    S, D = 1.80 * LEG / 0.897, 0.53; roll = loop([(0, 19), (0.09, 1), (0.16, 0), (0.28, 0), (0.41, -16), (0.53, -52), (0.61, -58), (0.75, -22), (0.88, 14), (0.96, 21)]); up = lambda u: 0.055 * np.sin(np.pi * u) ** 1.5 + 0.012 * np.sin(np.pi * u); P = {}
    for s, o in (("l", 0), ("r", 0.5)): P["leg_" + s] = step((t + o) % 1, S, D, FRONT, 0.055, 5, s, roll, up, mid=0.02); P["leg_" + s]["out"] = 3
    c, si = np.cos(TAU * t), np.sin(TAU * t); bob = TALL - 0.053 - 0.032 * np.cos(2 * TAU * (t - 0.035)); P["move"] = np.array([0.016 * np.sin(TAU * (t - 0.02)), 0.0, bob]); P["hips"] = (-7.5 * c, 5, -3.2 * np.sin(TAU * (t + 0.02))); P["spine"] = (15 * np.cos(TAU * (t - 0.02)), 1 + 1.2 * np.cos(2 * TAU * t), 4.2 * np.sin(TAU * (t + 0.02))); P["head"], P["level"] = (0, 2 - 1.0 * np.cos(2 * TAU * (t + .1)), 0), 0.9
    for s, k in (("l", -1), ("r", 1)): a = k * np.cos(TAU * (t - 0.035)); f = 0.5 + 0.5 * k * np.cos(TAU * (t - 0.09)); P["arm_" + s] = dict(flex=1 + 27 * a, side=8 + 2 * f, bend=20 + 27 * f, roll=-10 - 8 * f, pron=22, wrist=-4 + 5 * k * np.sin(TAU * t), shrug=(0, 3 * a)); P["fingers_" + s] = EASY
    return P


def hurry(t):
    S, D = 2.80 * LEG / 0.897, 0.27; roll = loop([(0, 8), (0.045, 1), (0.09, 0), (0.14, -4), (0.22, -28), (0.30, -60), (0.45, -80), (0.62, -62), (0.80, -14), (0.92, 8)]); up = lambda u: 0.27 * np.sin(np.pi * min(u / 0.86, 1) ** 0.80) ** 1.35 + 0.05 * np.sin(np.pi * u); P = {}
    for s, o in (("l", 0), ("r", 0.5)): P["leg_" + s] = step((t + o) % 1, S, D, FRONT, 0.035, 3, s, roll, up, mid=-0.03); P["leg_" + s]["out"] = 2
    c = np.cos(TAU * (t - 0.05)); bob = TALL - 0.108 - 0.034 * np.cos(2 * TAU * (t - 0.15)); P["move"] = np.array([0.008 * np.sin(TAU * t), 0, bob]); P["hips"] = (-10 * c, 11, -3 * np.sin(TAU * (t + 0.05))); P["spine"] = (22 * c, 3 + 2 * np.cos(2 * TAU * (t - .1)), 3.5 * np.sin(TAU * (t + 0.05))); P["head"], P["level"] = (0, 3, 0), 0.92
    for s, k in (("l", -1), ("r", 1)): a = k * np.cos(TAU * (t - 0.06)); P["arm_" + s] = dict(flex=-4 + 36 * a, side=11, bend=84 + 14 * a, roll=-16 - 10 * a, pron=10, wrist=-6, shrug=(1, 6 * a)); P["fingers_" + s] = {"all": (42, 55, 30), "thumb": (10, 25, 20), "fan": -3}
    return P


def back(t):
    S, D = 1.36 * LEG / 0.897, 0.55; roll = loop([(0, -34), (0.10, -14), (0.22, 0), (0.38, 0), (0.50, 7), (0.55, 14), (0.68, 4), (0.84, -22), (0.95, -36)]); up = lambda u: 0.055 * np.sin(np.pi * u) ** 1.3; P = {}
    for s, o in (("l", 0), ("r", 0.5)): P["leg_" + s] = step((t + o) % 1, S, D, -FRONT, 0.075, 7, s, roll, up, mid=-0.01); P["leg_" + s]["out"] = 5
    c = np.cos(TAU * t); P["move"] = np.array([0.018 * np.sin(TAU * (t - 0.02)), 0, TALL - 0.062 - 0.016 * np.cos(2 * TAU * (t - 0.05))]); P["hips"] = (6 * c, 6, -2.5 * np.sin(TAU * t)); P["spine"] = (-11 * c, 3, 3 * np.sin(TAU * t)); P["head"], P["level"] = (0, 3, 0), 0.9
    for s, k in (("l", 1), ("r", -1)): a = k * np.cos(TAU * (t - 0.04)); P["arm_" + s] = dict(flex=4 + 15 * a, side=11, bend=30 + 8 * a, roll=-12, pron=22, wrist=-3); P["fingers_" + s] = EASY
    return P


def side(t, k=1):
    """Steps to the left (k = 1): that foot reaches out, the other closes up beside it."""
    S, D = 1.10 * LEG / 0.897, 0.53; roll = loop([(0, -16), (0.10, 0), (0.36, 0), (0.53, -24), (0.70, -26), (0.90, -20)]); up = lambda u: 0.05 * np.sin(np.pi * u) ** 1.2; way = X * k; P = {}; lead, close = ("l", "r") if k > 0 else ("r", "l")
    for s, o, off in ((lead, 0, 0.20), (close, 0.47, -0.20)): x = (t + o) % 1; g = step(x, S, D, way, 0, 6, s, roll, up, mid=0.0); g["at"] = g["at"] + way * off; g["out"] = 8; P["leg_" + s] = g
    P["move"] = np.array([k * 0.02 * np.cos(TAU * (t - 0.3)), 0, TALL - 0.062 - 0.020 * np.cos(2 * TAU * (t - 0.06))]); P["hips"] = (0, 6, k * (2.5 + 2.5 * np.cos(TAU * (t - 0.55)))); P["spine"] = (0, 3, -k * 2.5 * np.cos(TAU * (t - 0.55))); P["head"], P["level"] = (0, 2, 0), 0.9
    for s, q in (("l", 1), ("r", -1)): a = np.cos(TAU * (t - 0.25)); P["arm_" + s] = dict(flex=8 + 4 * q * a, side=15 + 5 * k * q * a, bend=34 + 5 * a, roll=-14, pron=24, wrist=-3); P["fingers_" + s] = EASY
    return P


def spin(t, k=1):
    """Turns on the spot to the left (k = 1), a quarter for each time round. The code turns the body; the feet are lifted one after the other."""
    P = {}; Q = 90
    for s, o in (("l", 0.0 if k > 0 else 0.5), ("r", 0.5 if k > 0 else 0.0)):
        x = (t + o) % 1; D = 0.64; q = 1 if s == "l" else -1; home = np.array([q * 0.105, 0.025, 0])
        if x < D: a = Q * (0.5 * D - x) ; lift, pitch = 0, -30 * max(0, (x - 0.50) / (D - 0.50)) ** 1.5
        else: u = (x - D) / (1 - D); e = u * u * (3 - 2 * u); a = Q * (-0.5 * D + D * e); lift = 0.045 * np.sin(np.pi * u) ** 1.2; pitch = -30 * (1 - u) ** 2 - 6 * np.sin(np.pi * u)
        a *= k; f = foot(turn(UP, a) @ home, pitch, s, 8, lift, max(0, -pitch) * 0.8 * (x < D)); yaw = 8 + q * a; f = foot(turn(UP, a) @ home, pitch, s, yaw, lift, max(0, -pitch) * 0.8 * (x < D)); f["out"] = 0.6 * yaw + 2; P["leg_" + s] = f
    w = np.cos(TAU * (t - (0.32 if k > 0 else 0.82))); P["move"] = np.array([0.030 * w, 0, TALL - 0.017 + 0.005 * np.cos(2 * TAU * t)]); P["hips"] = (k * 3 * np.sin(TAU * 2 * t), 3, 2 * w); P["spine"] = (k * 6, 2, -2.5 * w); P["head"], P["level"] = (k * 6, 2, 0), 0.6
    for s in "lr": P["arm_" + s] = dict(flex=5, side=11, bend=24, roll=-10, pron=24, wrist=-2); P["fingers_" + s] = EASY
    return P


def stand(t):
    """Eight seconds of standing: two breaths, and the weight goes over to one leg and back."""
    b = np.sin(TAU * 2 * t); w = np.sin(TAU * t) * 0.75 + 0.25 * np.sin(TAU * t + 0.9); d = np.sin(TAU * t + 1.9); P = {}; P["leg_l"] = dict(foot(np.array([0.108, 0.014, 0]), 0, "l", 9), out=8); P["leg_r"] = dict(foot(np.array([-0.112, 0.050, 0]), 0, "r", 13), out=11)
    P["move"] = np.array([0.021 * w + 0.004, 0.004 * d - 0.010, TALL - 0.0075 - 0.0025 * abs(w)]); P["hips"] = (1.2 * d, 0.5, -1.9 * w); P["spine"] = (-1.5 * d + 0.6 * w, 1.0 - 1.0 * b, 2.6 * w); P["head"], P["level"] = (1.6 * np.sin(TAU * t + 2.6), 1.2 + 0.7 * b, 0.8 * np.sin(TAU * t + 0.4)), 0.6
    for s, q in (("l", 1), ("r", -1)): P["arm_" + s] = dict(flex=1 + 0.8 * b + 0.8 * d * q, side=9 + 0.6 * b - 0.8 * w * q, bend=13 + 1.2 * b, roll=-6, pron=14, wrist=0, shrug=(1.0 * b - 1, 0)); P["fingers_" + s] = HANG
    return P


SEATED = 0.50        # how high the hip joints are in the sitting clips. The code moves them to the real seat, and the feet stay on the floor


def sit(t):
    b, d = np.sin(TAU * 2 * t), np.sin(TAU * t + 0.8); hip = SEATED * LEG / 0.897; P = {"move": np.array([0, 0, hip - RIG.high]), "hips": (0, -9, 0), "spine": (0.6 * d, 11 - 0.9 * b, 0.6 * d), "head": (1.5 * d, 2 + 0.6 * b, 0), "level": 0.8}; far = -(0.50 * LEG / 0.897)
    P["leg_l"] = dict(foot(np.array([0.125, far - 0.03, 0]), 0, "l", 7), out=5, pole=unit(FRONT + UP * 0.8)); P["leg_r"] = dict(foot(np.array([-0.13, far + 0.03, 0]), 0, "r", 9), out=6, pole=unit(FRONT + UP * 0.8))
    for s, q in (("l", 1), ("r", -1)): P["arm_" + s] = dict(flex=25, side=9 + 0.5 * b, bend=58, roll=-15, pron=62, wrist=-8, shrug=(b - 2, 2)); P["fingers_" + s] = {**EASY, "all": (16, 20, 12), "index": (12, 16, 10), "little": (18, 20, 12)}
    return P


WHEEL = [np.array([0.165, 0.060, 0.930]), np.array([-0.165, 0.060, 0.930])]; SEAT = np.array([0, 0.43, 0.72]); GRIP = {"all": (52, 62, 38), "index": (46, 58, 34), "thumb": (6, 28, 26), "thumb_out": 34, "thumb_roll": 0, "fan": -2}


def drive(t):
    """On the mower, both hands on the wheel. The origin is on the floor below the hips; the code brings the hands to the real wheel."""
    b, d = np.sin(TAU * 3 * t), np.sin(TAU * 2 * t + 0.8); hip = 0.095; o = np.array([0, 0, SEAT[2] + hip]); P = {"move": np.array([0, 0, o[2] - RIG.high]), "hips": (0, -12, 0.4 * d), "spine": (0, 14 - 0.7 * b, -0.4 * d), "head": (0, 4, 0), "level": 0.9}
    for s, q in (("l", 1), ("r", -1)):
        P["leg_" + s] = dict(at=np.array([q * 0.17, -0.56, 0.36 + RIG.ankle]), pitch=14, yaw=8, out=9, pole=unit(FRONT + UP * 1.2)); w = WHEEL[0 if q > 0 else 1] - [0, SEAT[1], 0]; axis = unit([0, 0.5, 0.866]); into = np.array([-q, 0, 0.0]); wrist = w + axis * 0.030 + np.array([q * 0.045, 0.062, 0.0])
        P["arm_" + s] = dict(at=wrist, **{"in": "world"}, pole=(0.35, 0.45, -0.85), point=unit(np.array([-q * 0.50, -0.80, -0.12])), back=unit(np.array([q * 0.42, -0.10, 0.90])), mirror=False, shrug=(0, 5)); P["fingers_" + s] = GRIP
    return P


def lie(t):
    """On the back, looking up. The head points away from the front, and z is counted from the bed."""
    b = np.sin(TAU * 2 * t); T = {"move": np.array([0, 0, 0.105]) - RIG.hip * [0, 1, 1], "hips": (0, -90, 0), "spine": (0, 3 - 0.8 * b, 0), "head": (0, 7, 0), "level": 0.0}; hip = RIG.high - RIG.hip[2]
    for s, q in (("l", 1), ("r", -1)): T["leg_" + s] = dict(at=np.array([q * 0.135, -LEG * 0.996, 0.075]), turn=turn(UP, q * 0) @ turn(X, -72) @ turn(UP, q * 24), pole=unit(UP + X * q * 0.35 + FRONT * 0.05), out=0); T["arm_" + s] = dict(flex=3, side=17, bend=20, roll=-30, pron=52, wrist=2, shrug=(-2, -4)); T["fingers_" + s] = {**EASY, "all": (24, 28, 18)}
    return T


def jump(t):
    """Down, up, through the air, and a soft landing. The code moves the whole body; here only its shape changes. t: 0 to 1 over 0.9 seconds."""
    q = lambda *k: np.interp(t, [a for a, _ in k], [b for _, b in k]); e = lambda *k: CubicSpline([a for a, _ in k], [b for _, b in k], bc_type="clamped")(t); down = e((0, 0), (0.10, -0.12), (0.22, 0.0), (0.5, 0.0), (0.78, -0.01), (0.88, -0.13), (1, -0.02)); tuck = e((0, 0), (0.16, 0), (0.42, 1), (0.62, 0.75), (0.80, 0), (1, 0)); heel = e((0, 0), (0.08, 0), (0.24, -46), (0.42, -34), (0.66, -26), (0.80, -8), (0.86, 0), (1, 0)); arms = e((0, 0), (0.10, -28), (0.26, 48), (0.5, 38), (0.78, 22), (0.9, 6), (1, 0)); P = {}
    for s, k in (("l", 1), ("r", -1)): P["leg_" + s] = dict(foot(np.array([k * 0.105, 0.030 - 0.10 * tuck * (1 if k > 0 else 0.3), 0]), heel, s, 8, 0.17 * tuck * (1 if k > 0 else 0.75) + 0.0, 0.4 * max(0, -heel) * (t < 0.3)), out=7); P["arm_" + s] = dict(flex=4 + arms, side=10 + 16 * tuck, bend=18 + 34 * tuck - 0.2 * min(arms, 0), roll=-12, pron=24, wrist=-3); P["fingers_" + s] = EASY
    P["move"] = np.array([0, -0.01 - 0.25 * min(down, 0) * -0.3, TALL - 0.009 + down]); P["hips"] = (0, 2 - 105 * min(down, 0), 0); P["spine"] = (0, 2 - 30 * min(down, 0), 0); P["head"], P["level"] = (0, 1, 0), 0.75; return P


def swing(t):
    """On the swing: both hands high on the chains, legs a little forward."""
    b = np.sin(TAU * t); hip = 0.095 + 0.50; P = {"move": np.array([0, 0, hip - RIG.high]), "hips": (0, -6 + 2 * b, 0), "spine": (0, 8 - 2 * b, 0), "head": (0, 2, 0), "level": 0.7}
    for s, q in (("l", 1), ("r", -1)): P["leg_" + s] = dict(at=np.array([q * 0.10, -0.60 - 0.05 * b, 0.17 + 0.03 * b]), pitch=10, yaw=5, out=4, pole=unit(FRONT + UP * 0.9)); P["arm_" + s] = dict(at=np.array([q * 0.250, -0.086, hip + 0.52]), **{"in": "world"}, pole=(0.55, 0.25, -0.8), point=unit(np.array([-q * 0.15, -0.55, 0.82])), back=unit(np.array([q * 0.85, 0.40, 0.42])), mirror=False); P["fingers_" + s] = GRIP
    return P


# Poses for hide and seek. Each person comes down to the floor by their own size and clothes (`rest` in people.ts), so heights here only have to be about right.
OPEN = {"all": (6, 8, 5), "thumb": (0, 6, 6), "thumb_out": 30, "fan": 3}; SOFT = {**EASY, "all": (14, 18, 12)}
def on_floor(x, y, z): return np.array([x, y, z]) - RIG.hip * [0, 1, 1]
def reached(at, point, back, pole, shrug=(0, 0)): return dict(at=np.array(at, float), **{"in": "world"}, point=unit(np.array(point, float)), back=unit(np.array(back, float)), pole=pole, mirror=False, shrug=shrug)


def tummy(t):
    """Flat on the front, the head ahead, the chin over the hands."""
    b = np.sin(TAU * 2 * t); P = {"move": on_floor(0, 0.10, 0.115), "hips": (0, 89, 0), "spine": (0, -9 - 0.6 * b, 0), "head": (0, -50, 0), "level": 0.0}
    for s, q in (("l", 1), ("r", -1)): P["leg_" + s] = dict(at=np.array([q * 0.15, 0.10 + LEG * 1.075, 0.06]), turn=turn(UP, -q * 22) @ turn(X, 172), pole=unit(-UP + X * q * 0.5), out=0); P["arm_" + s] = reached([q * 0.10, -0.58, 0.02 + 0.02 * (q > 0)], [-q * 0.85, -0.45, 0], [0, 0.1, 1], (0.9, -0.2, 0.42), (9, 8)); P["fingers_" + s] = OPEN
    return P


def crawl(t):
    """On the tummy, forward: one elbow reaches, the other knee comes up beside the body, and then the other way round. The trunk hardly rises."""
    c = np.cos(TAU * t); P = tummy(0.0); P["move"] = on_floor(0.02 * c, 0.10, 0.125); P["hips"] = (0, 88, 5 * c); P["spine"] = (-6 * c, -11, 0); P["head"] = (4 * c, -50, 0)
    for s, q in (("l", 1), ("r", -1)):
        a = q * np.cos(TAU * (t - 0.05)); k = 0.5 - 0.5 * q * np.cos(TAU * (t + 0.03)); lift = 0.03 * max(0, q * np.sin(TAU * t)); P["arm_" + s] = reached([q * 0.19, -0.60 - 0.11 * a, 0.03 + lift], [-q * 0.35, -0.95, 0], [0, 0.1, 1], (0.95, -0.2, 0.30), (9, 8 + 5 * a))
        P["leg_" + s] = dict(at=np.array([q * (0.15 + 0.09 * k), 0.10 + LEG * (1.07 - 0.32 * k), 0.06]), turn=turn(UP, -q * (22 + 25 * k)) @ turn(X, 172), pole=unit(-UP * (1 - k) * 0.8 + X * q * (0.5 + k) + FRONT * 0.3 * k), out=0)
    return P


def supine(t):
    """On the back, thin as a board: legs together, arms close to the sides."""
    P = lie(t); P["head"] = (0, 6, 0)
    for s, q in (("l", 1), ("r", -1)): P["leg_" + s] = dict(at=np.array([q * 0.085, -LEG * 0.996, 0.135]), turn=turn(X, -78) @ turn(UP, q * 10), pole=unit(UP + X * q * 0.2), out=0); P["arm_" + s] = dict(flex=4, side=9, bend=14, roll=-20, pron=40, wrist=0, shrug=(-1, 0)); P["fingers_" + s] = SOFT
    return P


def side_curl(t):
    """Curled up on the left side, knees and hands pulled in."""
    b = np.sin(TAU * 2 * t); P = {"move": on_floor(0, 0.10, 0.17), "hips": (0, -16, 90), "spine": (0, 46 - 1.2 * b, 0), "head": (0, 20, 0), "level": 0.0}
    for s, z, d in (("l", 0.07, 0.0), ("r", 0.22, 0.05)): P["leg_" + s] = dict(at=np.array([-0.24 - d, -0.02, z]), turn=turn(-FRONT, 90) @ turn(X, -25), pole=unit(FRONT + X * 0.9), out=0); P["fingers_" + s] = SOFT
    P["arm_l"] = dict(at=[0.05, -0.27, -0.02], pole=(0.2, -0.2, -1), point=unit([-0.35, -0.55, 0.8]), back=unit([0.9, -0.3, 0.2]), mirror=False); P["arm_r"] = dict(at=[-0.03, -0.30, -0.10], pole=(0.35, -0.1, -1), point=unit([0.35, -0.55, 0.75]), back=unit([-0.9, -0.35, 0.2]), mirror=False); return P


def ball(t):
    """On the floor, hugging the knees."""
    b = np.sin(TAU * 2 * t); P = {"move": on_floor(0, 0.14, 0.10), "hips": (0, -30, 0), "spine": (0, 74 - 1.4 * b, 0), "head": (0, -12, 0), "level": 0.0}
    for s, q in (("l", 1), ("r", -1)): P["leg_" + s] = dict(foot(np.array([q * 0.085, -0.34, 0]), 0, s, 6), out=3, pole=unit(UP + FRONT * 0.4)); P["arm_" + s] = reached([q * 0.10, -0.42, 0.27 + 0.03 * (q > 0)], [-q * 0.95, -0.12, -0.2], [0, -0.9, 0.35], (0.85, 0.1, -0.5), (0, 14)); P["fingers_" + s] = {"all": (18, 24, 14), "thumb": (2, 8, 8)}
    return P


def wall(t):
    """Thin against a wall behind, palms on it, holding the breath."""
    b = np.sin(TAU * t); P = {"move": np.array([0, 0.0, TALL - 0.012]), "hips": (0, -1, 0), "spine": (0, -3 - 0.4 * b, 0), "head": (24 * np.sin(TAU * t + 0.6), 0, 0), "level": 0.5}
    for s, q in (("l", 1), ("r", -1)): P["leg_" + s] = dict(foot(np.array([q * 0.105, 0.03, 0]), 0, s, 24), out=14); P["arm_" + s] = reached([q * 0.37, 0.075, 0.93], [q * 0.50, 0.0, -0.86], [0, -1, 0], (0.6, 0.5, -0.5), (3, -6)); P["fingers_" + s] = {**OPEN, "fan": 6}
    return P


def peek(t):
    """Leans out to the left, round a corner straight ahead, with both hands on the wall."""
    b = 0.5 - 0.5 * np.cos(TAU * t); k = 0.80 + 0.20 * b; P = {"move": np.array([0.10 * k, 0.03, TALL - 0.075]), "hips": (0, 6, 7 * k), "spine": (0, 5, 27 * k), "head": (-4, 2, 4), "level": 0.35}
    P["leg_l"] = dict(foot(np.array([0.21, 0.02, 0]), 0, "l", 12), out=10); P["leg_r"] = dict(foot(np.array([-0.15, 0.10, 0]), -24 * k, "r", 8, 0, 20 * k), out=6)
    P["arm_l"] = reached([0.12, -0.33, 1.27], [0.25, -0.30, 0.9], [0.15, 1, 0.2], (0.8, -0.1, -0.7), (0, 4)); P["arm_r"] = reached([-0.17, -0.32, 1.28], [-0.1, -0.25, 0.95], [0, 1, 0.25], (0.8, -0.1, -0.7), (0, 4)); P["fingers_l"] = P["fingers_r"] = OPEN; return P


def count(t):
    """The seeker counts: face in the arms, against a wall ahead."""
    n = np.sin(TAU * 4 * t); P = {"move": np.array([0, 0.10, TALL - 0.022]), "hips": (0, 5, 0), "spine": (0, 9 + 0.8 * n, 0), "head": (0, 16 + 2.0 * n, 0), "level": 0.0}
    P["leg_l"] = dict(foot(np.array([0.11, 0.12, 0]), 0, "l", 7), out=6); P["leg_r"] = dict(foot(np.array([-0.11, 0.20, 0]), 0, "r", 9), out=6)
    for s, q in (("l", 1), ("r", -1)): P["arm_" + s] = reached([-q * 0.02, -0.33 + 0.03 * (q > 0), 1.46 + 0.05 * (q > 0)], [-q * 0.95, 0.05, 0.25], [0, 0.6, 0.8], (1, -0.45, 0.0), (10, 12)); P["fingers_" + s] = SOFT
    return P


def tree(t):
    """Plays a tree: one foot against the other leg, arms up like branches, swaying a little."""
    b = np.sin(TAU * t); P = {"move": np.array([0.055, 0, TALL - 0.010]), "hips": (0, 0, 1.5 * b), "spine": (0, 0, 3.0 * b), "head": (0, 0, 1.5 * b), "level": 0.5}
    P["leg_l"] = dict(foot(np.array([0.045, 0.02, 0]), 0, "l", 5), out=4); P["leg_r"] = dict(at=np.array([-0.045, 0.0, 0.42]), turn=turn(UP, -62) @ turn(X, 52), pole=unit(-X + FRONT * 0.55), out=0)
    P["arm_l"] = dict(at=[0.47 + 0.01 * b, -0.02, 0.36], pole=(0.8, 0.2, -0.7), point=unit([0.45, -0.1, 0.9]), back=unit([-0.6, 0.7, 0.3]), mirror=False, shrug=(12, 0)); P["arm_r"] = dict(at=[-0.36 + 0.01 * b, -0.02, 0.50], pole=(0.8, 0.2, -0.7), point=unit([0.25, -0.1, 1]), back=unit([0.7, 0.7, -0.1]), mirror=False, shrug=(14, 0)); P["fingers_l"] = P["fingers_r"] = {**OPEN, "fan": 11}; return P


# Layers for one arm. They replace the right arm of whatever the rest of the body does.
CAN = {"index": (34, 44, 26), "middle": (40, 46, 28), "ring": (44, 48, 30), "little": (48, 48, 30), "thumb": (4, 14, 20), "thumb_out": 26, "thumb_roll": 0, "fan": 0}; REMOTE = {"index": (22, 40, 24), "middle": (48, 58, 34), "ring": (54, 60, 36), "little": (56, 60, 36), "thumb": (2, 10, 10), "thumb_out": 16, "thumb_roll": 45}


def arm_only(f):
    def made(t): P = stand(0.0); P.update(f(t)); return P
    return made


def hold_can(t): b = np.sin(TAU * t); return {"arm_r": dict(at=[-0.225, -0.285, -0.235 + 0.003 * b], pole=(0.35, 0.55, -0.9), point=unit([0.28, -0.95, 0.10]), back=unit([0.95, 0.28, 0.10]), shrug=(0, 2)), "fingers_r": CAN}
def hold_remote(t): b = np.sin(TAU * t); return {"arm_r": dict(at=[-0.195, -0.310, -0.215 + 0.003 * b], pole=(0.35, 0.55, -0.9), point=unit([0.22, -0.95, 0.12]), back=unit([0.62, 0.05, 0.75]) , shrug=(0, 2)), "fingers_r": REMOTE}


def sip(t):
    """Up to the mouth, a tilt, and down again. t: 0 to 1 over 1.9 seconds."""
    e = lambda *k: CubicSpline([a for a, _ in k], [b for _, b in k], bc_type="clamped")(t); up = e((0, 0), (0.30, 1), (0.72, 1), (1, 0)); tip = e((0, 0), (0.24, 0.25), (0.42, 1), (0.62, 1), (0.80, 0.2), (1, 0)); mix = lambda a, b, k: np.array(a, float) * (1 - k) + np.array(b, float) * k; mouth = MOUTH + np.array([-0.072, -0.052, -0.055]) + tip * np.array([0.0, 0.0, 0.030])
    return {"arm_r": dict(at=mix([-0.225, -0.285, -0.235], mouth, up), pole=mix((0.35, 0.55, -0.9), (0.50, 0.34, -0.95), up), point=unit(mix(unit([0.28, -0.95, 0.10]), [0.80, -0.08 + 0.30 * tip, 0.55 + 0.25 * tip], up)), back=unit(mix(unit([0.95, 0.28, 0.10]), [0.45, -0.75, 0.10 - 0.55 * tip + 0.05], up)), shrug=(3 * up, 4 * up)), "fingers_r": CAN, "head": (2 * up, 2 - 15 * tip, 0), "level": 0.6}


def use(t):
    """Reaches out and touches something ahead. t: 0 to 1 over 0.9 seconds."""
    e = lambda *k: CubicSpline([a for a, _ in k], [b for _, b in k], bc_type="clamped")(t); r = e((0, 0), (0.42, 1), (0.58, 1), (1, 0)); mix = lambda a, b, k: np.array(a, float) * (1 - k) + np.array(b, float) * k; w = REST_WRIST
    return {"arm_r": dict(at=mix(w, [-0.13, -0.50, -0.06], r), pole=mix((0.3, 0.8, -0.3), (0.55, 0.25, -0.9), r), point=unit(mix(REST_POINT, [0.05, -0.98, 0.05], r)), back=unit(mix(REST_BACK, [0.35, 0.05, 0.93], r)), shrug=(1 * r, 9 * r)), "fingers_r": {n: tuple(mix(EASY.get(n, EASY["all"]), v, r)) for n, v in {"index": (8, 12, 8), "middle": (22, 30, 18), "ring": (30, 38, 22), "little": (34, 40, 24), "thumb": (6, 14, 12)}.items()}}


def facts():
    """Where the hand hangs and where the mouth is, seen from the chest, in the pose at rest."""
    global MOUTH, REST_WRIST, REST_POINT, REST_BACK
    P = stand(0.0); W = RIG.place(*RIG.solve(P)); up = W[IX["upchest"]]; T = up[:3, :3] @ np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]); see = lambda p: T.T @ (p - up[:3, 3]); hand = W[IX["hand_r"]]; m = np.array([-1.0, 1, 1]); REST_WRIST, REST_POINT, REST_BACK = see(hand[:3, 3]) , T.T @ hand[:3, 1] * m, T.T @ hand[:3, 2] * m; head = W[IX["head"]]; bind = RIG.M[IX["head"]]; mouth = np.array([0, -0.152, 1.5229]); MOUTH = see(head[:3, :3] @ bind[:3, :3].T @ (mouth - bind[:3, 3]) + head[:3, 3])


facts(); RIGHT = [IX[b] for b in BONES if b.endswith("_r") and b.split("_")[0].rstrip("123") in ("clavicle", "arm", "armtwist", "fore", "foretwist", "hand", *FINGERS)]; HEAD = [IX["neck"], IX["head"]]; k = LEG / 0.897
CLIPS = {      # name: function, seconds, pictures a second, loops, facts for the code
    "stand": (stand, 8.0, 7.5, True, {}), "walk": (walk, 1.80 * k / 2.4, 30, True, {"stride": 1.80 * k, "way": "front", "contact": {"l": [0, 0.53], "r": [0.5, 1.03]}}), "hurry": (hurry, 2.80 * k / 4.3, 36, True, {"stride": 2.80 * k, "way": "front", "contact": {"l": [0, 0.27], "r": [0.5, 0.77]}}), "back": (back, 1.36 * k / 2.4, 30, True, {"stride": 1.36 * k, "way": "back", "contact": {"l": [0, 0.55], "r": [0.5, 1.05]}}),
    "side-left": (lambda t: side(t, 1), 1.10 * k / 2.4, 30, True, {"stride": 1.10 * k, "way": "left", "contact": {"l": [0, 0.53], "r": [0.53, 1.06]}}), "side-right": (lambda t: side(t, -1), 1.10 * k / 2.4, 30, True, {"stride": 1.10 * k, "way": "right", "contact": {"r": [0, 0.53], "l": [0.53, 1.06]}}), "turn-left": (lambda t: spin(t, 1), 0.9, 20, True, {"turn": 90, "contact": {"l": [0, 0.64], "r": [0.5, 1.14]}}), "turn-right": (lambda t: spin(t, -1), 0.9, 20, True, {"turn": -90, "contact": {"r": [0, 0.64], "l": [0.5, 1.14]}}),
    "jump": (jump, 0.9, 30, False, {}), "sit": (sit, 8.0, 5, True, {"hip": SEATED * k}), "drive": (drive, 6.0, 5, True, {"hip": SEAT[2] + 0.095}), "swing": (swing, 3.0, 5, True, {"hip": 0.595}), "lie": (lie, 8.0, 5, True, {}),
    "tummy": (tummy, 8.0, 4, True, {}), "crawl": (crawl, 1.4, 20, True, {"stride": 0.62}), "supine": (supine, 8.0, 4, True, {}), "side": (side_curl, 8.0, 4, True, {}), "ball": (ball, 8.0, 4, True, {}), "wall": (wall, 6.0, 5, True, {}), "peek": (peek, 5.0, 6, True, {}), "count": (count, 8.0, 6, True, {}), "tree": (tree, 5.0, 5, True, {}),
    "hold-can": (arm_only(hold_can), 4.0, 4, True, {"layer": "right-arm"}), "hold-remote": (arm_only(hold_remote), 4.0, 4, True, {"layer": "right-arm"}), "sip": (arm_only(sip), 1.9, 20, False, {"layer": "right-arm-and-head"}), "use": (arm_only(use), 0.9, 20, False, {"layer": "right-arm"})}


def make(folder):
    out, info = {}, {"leg": LEG, "hip": RIG.hip.tolist(), "clips": {}}
    for n, (f, sec, fps, loops, fact) in CLIPS.items():
        m = max(2, int(round(sec * fps))); t = np.arange(m + 1) / m; both = [RIG.solve(f(min(x, 1.0) % 1.0 if loops else x)) for x in t]; out[n + ".t"], out[n + ".R"], out[n + ".hips"] = t * sec, np.array([b[0] for b in both]), np.array([b[1] for b in both]); info["clips"][n] = {"seconds": round(sec, 4), "loop": loops, **fact, "bones": [BONES[i] for i in RIGHT] + (["neck", "head"] if fact.get("layer", "").endswith("head") else []) if "layer" in fact else "all"}
    np.savez(f"{folder}/clips.npz", **out); open(f"{folder}/clips.json", "w").write(json.dumps(info, indent=1)); return info


if __name__ == "__main__": i = make(sys.argv[1]); print(len(i["clips"]), "clips, leg", round(i["leg"], 3), {n: c.get("stride") and round(c["stride"], 3) for n, c in i["clips"].items()})
