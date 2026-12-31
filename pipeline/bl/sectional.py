"""How an overhead garage door moves: its sections hang on hinges, and their rollers follow a track up, around a bend, and back under the ceiling.

Used by assets/door-garage-overhead and assets/garage-opener-rail for their shapes, and by bl/room.py for the way of every part. All numbers are in
the axes of the door asset: z = 0 is the garage floor, y = 0 the middle of the wall, and the room lies toward -y.
"""
import math

WALL = 0.14 / 2                                          # half the thickness of the outer wall
HIGH, THICK, FACE = 2.337, 0.045, -WALL - 0.010 - 0.045     # the door, and the y of its room side
STEP = HIGH / 4                                          # the height of one section
ROLL = FACE - 0.038                                        # the y of the rollers in the upright part of the track
BEND, CORNER, BACK = 0.305, 2.172, -2.72                    # radius of the bend, where it starts, and how far the track goes back
PIN = 0.028                                                # the hinge pins lie this far inside the track, toward the door
PINS = [0.065, STEP, 2 * STEP, 3 * STEP, 2.207]                # the height of every pin while the door is closed. The last one is the roller at the top
TRAVEL = 2.287                                              # how far the door runs. Open, its lower edge stays just inside the opening
CABLE = (-WALL - 0.048, 2.552), (FACE - 0.010, 0.075)         # a cable: where it leaves its drum, and where it holds the lowest section
RAIL, REST, HOLD = 2.631, -0.3275, (FACE - 0.045, 2.273)        # the arm: the height of its pin on the trolley, where that is with the door closed, and its pin on the top section


def track(n=10):
    """The line the rollers follow, as (y, z)."""
    return [(ROLL, 0.03), (ROLL, 1.0), (ROLL, CORNER)] + [(ROLL - BEND + BEND * math.cos(a), CORNER + BEND * math.sin(a)) for a in (math.pi / 2 * j / n for j in range(1, n + 1))] + [(-1.4, 2.273), (BACK, 2.280)]


def along(s):
    """The place of a pin that has gone s from the floor."""
    if s <= CORNER: return ROLL + PIN, s
    r = BEND + PIN; a = (s - CORNER) / r
    if a <= math.pi / 2: return ROLL - BEND + r * math.cos(a), CORNER + r * math.sin(a)
    d = s - CORNER - r * math.pi / 2; return ROLL - BEND - d, CORNER + r + d * 0.0048


def pins(gone):
    """Where all pins are after the door went up by `gone`. The distance between two pins never changes."""
    at = [PINS[0] + gone]; closed = [along(q) for q in PINS]
    for k in range(4):
        want, here = math.dist(closed[k], closed[k + 1]), along(at[-1]); lo, hi = at[-1], at[-1] + want * 1.2
        for _ in range(50): mid = (lo + hi) / 2; lo, hi = (mid, hi) if math.dist(along(mid), here) < want else (lo, mid)
        at.append((lo + hi) / 2)
    return [along(s) for s in at]


def ways(steps=64):
    """The way of every part from closed to open, in even steps of the distance: how far it moves in y and z, how far it turns around x in degrees,
    and how long it is, compared with the closed door. Only the cables change their length."""
    out = {n: [] for n in ("section-1", "section-2", "section-3", "section-4", "trolley", "arm", "cables")}; angle = lambda a, b: math.atan2(b[1] - a[1], b[0] - a[0]); closed = pins(0)
    reach = math.dist(HOLD, (REST, RAIL))
    for i in range(steps + 1):
        now = pins(TRAVEL * i / steps)
        for k in range(4):
            t = angle(now[k], now[k + 1]) - angle(closed[k], closed[k + 1]); out[f"section-{k + 1}"].append([now[k][0] - closed[k][0], now[k][1] - closed[k][1], math.degrees(t)])
            if k: continue                                    # the cables hold the lowest section
            y, z = CABLE[1][0] - closed[0][0], CABLE[1][1] - closed[0][1]; end = (now[0][0] + y * math.cos(t) - z * math.sin(t), now[0][1] + y * math.sin(t) + z * math.cos(t))
            out["cables"].append([0, 0, math.degrees(angle(CABLE[0], end) - angle(*CABLE)), math.dist(CABLE[0], end) / math.dist(*CABLE)])
        y, z = HOLD[0] - closed[3][0], HOLD[1] - closed[3][1]; hold = (now[3][0] + y * math.cos(t) - z * math.sin(t), now[3][1] + y * math.sin(t) + z * math.cos(t)); go = hold[0] - math.sqrt(reach ** 2 - (RAIL - hold[1]) ** 2)
        out["trolley"].append([go - REST, 0, 0]); out["arm"].append([go - REST, 0, math.degrees(angle((go, RAIL), hold) - angle((REST, RAIL), HOLD))])
    return {n: [[round(v, 5) for v in f] for f in w] for n, w in out.items()}


if __name__ == "__main__":
    for n, w in ways(8).items(): print(n, w)
