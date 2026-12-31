#!/usr/bin/env python3
"""Writes house/house.json from the architect's plans. Change a wall, a door, or a window here, then run it:
    python3 house/from_plan.py

Plan feet: u runs from the study end of the plan to the garage end, v from the garage doors to the back of the house.
The house was built as a mirror image of the plans (the videos and the pencil notes agree), so u turns into -x.
Lines on the plan are stud lines. Rooms are given by their inner wall faces, half a wall inside those lines."""
import json, math, pathlib

F = 0.3048
X = lambda u: round((21.667 - u) * F, 3)
Y = lambda v: round((v - 10.25) * F, 3)
P = lambda *pts: [[X(u), Y(v)] for u, v in pts][::-1]                 # mirrored, so turn the order around
box = lambda u0, v0, u1, v1: P((u0, v0), (u1, v0), (u1, v1), (u0, v1))
IN, OUT, HALF = 0.35, 0.11, 0.1875                                     # stud line to inner face, to the siding, half an inner wall
CEIL = 2.467                                                          # 8'-1 1/8"
EXT, INT = 0.14, 0.114

SIDE = dict(ridge=(4.352, 7.298), pitch=8 / 12)                         # the long roof beside bedroom 3: y and height of its ridge. Measured from the video (outside 0:12): 0.6 m higher and steeper than the plan
side = lambda y: round(SIDE['ridge'][1] - (SIDE['ridge'][0] - y) * SIDE['pitch'], 3)
Z = dict(basement=-2.638, garage=-0.42, main=0, upper=2.718)
rooms = {}
def room(id, level, name, floor, ceiling=CEIL, **kw): rooms[id] = dict(level=level, name=name, ceiling=ceiling, floor=floor, **kw)

# ---------------------------------------------------------------- main floor
RIDGE, PITCH = 23.5, 5 / 12                                            # the vault of the great room
room("study", "main", "Study", P((.35, 6.35), (11.81, 6.35), (11.81, 16.2), (10.0, 17.81), (.35, 17.81)))
room("closet-coats", "main", "Coat closet", box(12.19, 8.02, 15.48, 10.12))
room("great-room", "main", "Great room", P((.35, 18.19), (10.2, 18.19), (12.19, 16.38), (12.19, 10.5), (15.667, 10.5), (15.667, 21.98), (15.48, 21.98), (15.48, 35.65), (.35, 35.65)), "vault",
     vault=dict(ridge=dict(y=4.1, z=4.87), eaves=[dict(y=7.849, z=3.03), dict(y=-.076, z=3.02)]),      # fitted to six frames of the video, 0.6 m higher than the plan
     shelf=dict(plan=P((.35, 15.6), (10.2, 15.6), (10.2, 18.3), (.35, 18.3)), z=2.62, note="Plant shelf on top of the study, open to the great room, under the same slope"))
room("foyer", "main", "Foyer", P((15.667, 10.35), (27.48, 10.35), (27.48, 21.98), (24.2, 21.98), (24.2, 18.2), (19.5, 18.2), (19.5, 14.42), (15.667, 14.42)))
room("stairs", "main", "", P((15.667, 14.42), (19.5, 14.42), (19.5, 18.2), (24.2, 18.2), (24.2, 21.98), (15.667, 21.98)))
BAY = [(37.9, 10.35), (36.1, 8.35), (30.9, 8.35), (29.1, 10.35)]
room("dining", "main", "Dining room", P((27.86, 10.35), *BAY[::-1], (39.1, 10.35), (39.1, 21.92), (27.86, 21.92)), bay=dict(plan=P(*[(u, min(v, 10.4)) for u, v in BAY[::-1]]), ceiling=2.2))
NOOK = [(24.75, 35.65), (22.45, 38.05), (19.15, 38.05), (16.85, 35.65)]
room("kitchen", "main", "Kitchen", P((20.67, 22.36), (35.48, 22.36), (35.48, 35.65), *NOOK, (15.86, 35.65), (15.86, 24.55), (20.67, 24.55)))
room("pantry", "main", "Pantry", box(16.5, 22.36, 20.29, 24.17))
room("entry", "main", "Entry", P((35.86, 22.36), (43.76, 22.36), (43.76, 28.83), (40.52, 28.83), (40.52, 28.0), (35.86, 28.0)))
room("closet-entry", "main", "Closet", box(35.86, 28.38, 40.14, 30.2))
room("closet-shoes", "main", "Closet", box(35.86, 30.58, 40.14, 35.65))
room("laundry", "main", "Laundry", box(40.52, 29.21, 47.32, 35.65))
room("half-bath", "main", "Half bath", box(44.14, 22.36, 47.32, 28.83))
room("garage", "garage", "Garage", box(39.68, .35, 60.98, 21.98), 2.887)

# ---------------------------------------------------------------- upper floor
room("hall", "upper", "Hall", P((24.0, 18.2), (27.48, 18.2), (27.48, 18.52), (34.81, 18.52), (34.81, 21.64), (28.1, 21.64), (26.14, 23.9), (26.14, 24.48), (22.65, 24.48), (22.65, 21.98), (24.0, 21.98)))      # the hall reaches past the top of the stairs, as far as the short railing (video-upstairs 11 to 12, 224)
room("bedroom-2", "upper", "Bedroom", box(16.02, 24.86, 26.14, 35.65))
room("closet-bedroom-2", "upper", "Closet", box(16.02, 22.36, 20.4, 24.48))
room("closet-linen", "upper", "Linen", box(20.78, 22.36, 22.27, 24.48))
room("hall-bath", "upper", "Hall bath", P((26.52, 24.05), (28.27, 22.02), (34.81, 22.02), (34.81, 27.9), (26.52, 27.9)))
room("primary-bath", "upper", "Primary bath", P((26.52, 28.28), (31.82, 28.28), (31.82, 30.68), (34.81, 30.68), (34.81, 35.65), (26.52, 35.65)))
room("closet-bath", "upper", "Linen", box(32.2, 28.28, 34.81, 30.3))
room("primary-bedroom", "upper", "Primary bedroom", box(35.19, 18.52, 47.32, 35.65), "vault", vault=dict(ridge=dict(y=Y(27.17), z=round(Z["upper"] + CEIL + 8.83 / 3 * F, 3)), eaves=[dict(y=Y(36), z=Z["upper"] + CEIL), dict(y=Y(18.34), z=Z["upper"] + CEIL)]))
room("closet-primary", "upper", "Walk-in closet", box(41.2, 12.68, 47.32, 18.14), under=dict(a=[SIDE['ridge'][0], round(SIDE['ridge'][1] - .24, 3)], b=[Y(12.0), round(side(Y(12.0)) - .24, 3)], note="The roof comes down over the front of the closet, to 1.93 m at its end (upstairs video 2:18)"))
room("bedroom-3", "upper", "Bedroom", P((27.86, 7.85), (39.32, 7.85), (39.32, 12.72), (38.3, 12.72), (38.3, 18.14), (27.86, 18.14)))
room("closet-bedroom-3", "upper", "Closet", box(38.68, 13.1, 40.82, 18.14))

# ---------------------------------------------------------------- basement, its inner walls read from the video
LOW = 2.29
room("basement-hall", "basement", "Basement hall", P((15.6, 10.9), (27.0, 10.9), (27.0, 14.2), (30.1, 14.2), (30.1, 21.98), (24.6, 21.98), (24.6, 17.85), (19.88, 17.85), (19.88, 14.42), (15.6, 14.42)), LOW)
room("storage", "basement", "Storage", box(.95, 8.3, 15.2, 20.6), 2.55)
room("rec-room", "basement", "Rec room", P((.95, 21.0), (11.0, 21.0), (11.0, 23.9), (15.2, 23.9), (15.2, 22.36), (33.0, 22.36), (33.0, 35.0), (.95, 35.0)), 2.55)
room("closet-basement", "basement", "Closet", box(27.4, 10.9, 35.9, 13.8), LOW)
room("basement-bath", "basement", "Basement bath", box(30.5, 14.2, 35.9, 21.98), LOW)
room("closet-guest", "basement", "Closet", box(36.3, 10.9, 38.7, 23.9), LOW)
room("guest-room", "basement", "Guest room", P((33.4, 24.3), (45.62, 24.3), (45.62, 28.2), (46.7, 28.2), (46.7, 35.0), (33.4, 35.0)), LOW)
room("closet-utility", "basement", "Closet", box(45.91, 24.3, 46.7, 27.9), LOW)

# ---------------------------------------------------------------- openings
openings = []
def op(id, kind, level, a, b, wall, at, width, bottom, top, depth=INT, **kw):
    """at: the middle on the plan, in feet, on the center line of the wall."""
    o = dict(id=id, kind=kind, level=level, rooms=[a, b], wall=wall, center=[X(at[0]), Y(at[1])], width=round(width, 3), bottom=round(bottom, 3), top=round(top, 3), depth=round(depth, 3)); o.update(kw); openings.append(o); return o
def door(id, level, a, b, wall, at, width, hinge, into, top=2.04, kind="door", depth=INT, **kw):
    """hinge: lo or hi, along x or y. into: the direction the leaf swings to, + or - along the other axis."""
    o = op(id, kind, level, a, b, wall, at, width, 0, top, depth, opens="yes", **kw); w = o["width"]; cx, cy = o["center"]; s = 1 if into == "+" else -1
    def leaf(hinge, w, span):
        if "angle" in o:
            t = math.radians(o["angle"]); d, n = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t)); e = (-1 if hinge == "lo" else 1) * span / 2; f = o["angle"] + (0 if hinge == "lo" else 180); q = f + (90 * s if hinge == "lo" else -90 * s)
            return dict(hinge=[round(cx + d[0] * e + n[0] * s * depth / 2, 3), round(cy + d[1] * e + n[1] * s * depth / 2, 3)], width=round(w, 3), **{"from": f, "to": q})
        if wall in ("front", "back"): return dict(hinge=[round(cx + (-1 if hinge == "lo" else 1) * span / 2, 3), round(cy + s * depth / 2, 3)], width=round(w, 3), **{"from": 0 if hinge == "lo" else 180, "to": (90 if s > 0 else -90) if hinge == "lo" else (90 if s > 0 else 270)})
        return dict(hinge=[round(cx + s * depth / 2, 3), round(cy + (-1 if hinge == "lo" else 1) * span / 2, 3)], width=round(w, 3), **{"from": 90 if hinge == "lo" else 270, "to": (0 if s > 0 else 180) if hinge == "lo" else (360 if s > 0 else 180)})
    o["swing"] = [leaf("lo", w / 2, w), leaf("hi", w / 2, w)] if hinge == "both" else [leaf(hinge, w, w)]
    return o
ft = lambda f, i=0: (f + i / 12) * F
HEAD = ft(6, 10)
def window(id, level, a, wall, at, w, h, top=HEAD, depth=EXT, **kw): return op(id, "window", level, a, "outside", wall, at, w, top - h, top, depth, **kw)
fr, bk, lt, rt = 10 + .12, 36 - .12, "left", "right"                    # left is toward the garage, right toward the great room

# front and sides of the main floor
f = door("front-door", "main", "foyer", "outside", "front", (21.667, 10.12), ft(3), "lo", "+", depth=EXT, sidelights=dict(width=ft(1), transom=ft(1)))
for s, n in ((-1, "right"), (1, "left")): window(f"front-sidelight-{n}", "main", "foyer", "front", (21.667 + s * 2.15, 10.12), ft(1), 1.95, top=2.04)
window("front-transom", "main", "foyer", "front", (21.667, 10.12), ft(5, 5), ft(0, 11), top=2.04 + ft(1, 1))
window("study-window", "main", "study", "front", (6, 6.12), ft(5, 5), ft(5, 6), units=2)
window("dining-window", "main", "dining", "front", (33.5, 8.12), ft(3, 8), ft(5, 6), top=2.05)
for s, n in ((-1, "right"), (1, "left")):
    a, b = (30.0, 9.35), (37.0, 9.35); c = a if s < 0 else b; ang = math.degrees(math.atan2(2.0, 1.8)); window(f"dining-window-{n}", "main", "dining", "front", (c[0] + s * .17, c[1] - .15), ft(1, 9), ft(5, 6), top=2.05, angle=round(ang if s < 0 else -ang, 2))
TALL = ft(5, 6) + ft(0, 11) + .05
window("great-back-right", "main", "great-room", "back", (3, bk), ft(2, 8), TALL, top=2.65, transom=ft(0, 11)); window("great-back-left", "main", "great-room", "back", (13.17, bk), ft(2, 8), TALL, top=2.65, transom=ft(0, 11))
window("great-side-back", "main", "great-room", rt, (.12, 32.5), ft(2, 8), TALL, top=2.65, transom=ft(0, 11)); window("great-side-front", "main", "great-room", rt, (.12, 21), ft(2, 8), TALL, top=2.65, transom=ft(0, 11))
ang = math.degrees(math.atan2(2.4, 2.3))
door("deck-door", "main", "kitchen", "outside", "back", (20.8, 38.28), ft(2, 8), "hi", "-", kind="glass-door", depth=EXT)
for s, n in ((-1, "right"), (1, "left")): window(f"nook-window-{n}", "main", "kitchen", "back", (20.8 + s * 2.97, 37.02), ft(2, 2), ft(4, 8), top=2.04, angle=round(-ang if s < 0 else ang, 2))
window("kitchen-window", "main", "kitchen", "back", (29.1, bk), ft(4), ft(3, 6), units=2, casement=True)
window("laundry-window", "main", "laundry", "back", (43.6, bk), ft(2, 6), ft(3, 4)); window("half-bath-window", "main", "half-bath", lt, (47.55, 25.86), ft(2), ft(3, 2))
op("garage-overhead", "overhead-door", "garage", "garage", "outside", "front", (50.333, .12), ft(16), 0, ft(7, 8), EXT)
door("garage-service-door", "garage", "garage", "outside", "back", (50.0, 22.09), ft(2, 8), "hi", "-", depth=EXT, half_glass=True); openings[-1]["opens"] = "no"; openings[-1]["bottom"] = .02

# inside the main floor
open_wall = lambda id, a, b, wall, at, w, top=2.04, level="main", depth=INT, **kw: op(id, "passage", level, a, b, wall, at, w, 0, top, depth, **kw)
VAULT = lambda v: round(4.87 - (4.1 - Y(v)) * (4.87 - 3.02) / 4.176 - .004, 3)      # open up to the slope of the great room (video)
open_wall("great-foyer", "great-room", "foyer", lt, (15.667, 12.46), ft(3, 11), VAULT(14.42), depth=.004, border=True, tops=[VAULT(10.5), VAULT(14.42)])
open_wall("great-stairs", "great-room", "stairs", lt, (15.667, 18.2), ft(7, 6.7), VAULT(21.98), depth=.004, border=True, tops=[VAULT(14.42), VAULT(21.98)])
open_wall("great-kitchen", "great-room", "kitchen", lt, (15.67, 29.7), ft(10, 8), 2.13)
open_wall("foyer-dining", "foyer", "dining", lt, (27.67, 14.35), ft(7), 2.13); open_wall("foyer-kitchen", "foyer", "kitchen", "back", (25.95, 22.17), ft(2, 8), 2.13)
open_wall("kitchen-entry", "kitchen", "entry", lt, (35.67, 26.42), ft(2, 10), 2.13)      # right after the fridge, a piece of wall before it (video 188 to 197)
door("study-doors", "main", "study", "great-room", lt, (12, 13.75), ft(4, 8), "both", "+", kind="french-doors")
door("closet-coats-door", "main", "closet-coats", "great-room", "back", (13.95, 10.31), ft(2, 4), "lo", "+", depth=.116)
door("pantry-door", "main", "pantry", "kitchen", "back", (18.4, 24.36), ft(2), "lo", "+", depth=.116)
door("entry-garage-door", "main", "entry", "garage-steps", "front", (42.2, 22.17), ft(2, 8), "lo", "+", depth=.116); openings[-1]["rooms"] = ["entry", "garage"]
door("closet-entry-door", "main", "closet-entry", "entry", "front", (38.6, 28.19), ft(2, 4), "hi", "-", depth=.116)
door("half-bath-door", "main", "half-bath", "entry", rt, (43.95, 25.54), ft(2), "lo", "+", depth=.116); openings[-1]["swing"][0]["to"] = -60      # folds back toward the wall, or nobody gets past it
op("laundry-doorway", "doorway", "main", "laundry", "entry", "front", (42.2, 29.02), ft(2, 8), 0, 2.04, .116)      # trimmed like a door, but without one (owner)
door("closet-shoes-door", "main", "closet-shoes", "laundry", lt, (40.33, 32.165), ft(2, 4), "lo", "+", depth=.116)

# upper floor
window("foyer-dormer-window", "upper", "foyer", "front", (21.667, 8.12), ft(4), ft(4), top=2.2)
for u, n in ((30.67, "right"), (36.33, "left")): window(f"bedroom-3-window-{n}", "upper", "bedroom-3", "front", (u, 7.62), ft(2, 8), ft(5, 2))
window("bedroom-2-window", "upper", "bedroom-2", "back", (21.17, bk), ft(3, 4), ft(4, 6)); window("primary-bath-window", "upper", "primary-bath", "back", (28.3, bk), ft(2), ft(3))
window("primary-window", "upper", "primary-bedroom", "back", (41.33, bk), ft(5, 5), ft(5, 2), units=2)
door("bedroom-2-door", "upper", "bedroom-2", "hall", "front", (24.8, 24.67), ft(2, 6), "lo", "+", depth=.116); open_wall("closet-bedroom-2-opening", "closet-bedroom-2", "bedroom-2", "back", (18.2, 24.67), ft(4), 2.04, "upper", .116)
door("closet-linen-door", "upper", "closet-linen", "hall", lt, (22.46, 23.35), ft(1, 8), "hi", "-", depth=.116)
door("hall-bath-door", "upper", "hall-bath", "hall", "front", (31.0, 21.83), ft(2, 2), "lo", "+", depth=.116); openings[-1]["swing"][0]["to"] = 78      # stops before the shower curtain
door("bedroom-3-door", "upper", "bedroom-3", "hall", "back", (29.35, 18.33), ft(2, 6), "hi", "-", depth=.116)
door("primary-door", "upper", "primary-bedroom", "hall", rt, (35, 20.1), ft(2, 6), "lo", "-", depth=.116)
door("primary-bath-door", "upper", "primary-bath", "primary-bedroom", lt, (35, 32.2), ft(2, 4), "lo", "+", depth=.116)
door("closet-bath-door", "upper", "closet-bath", "primary-bath", "back", (33.4, 30.49), ft(2), "lo", "+", depth=.116)
door("closet-primary-door", "upper", "closet-primary", "primary-bedroom", "back", (44.6, 18.33), ft(2), "lo", "-", depth=.116)
op("closet-bedroom-3-doors", "sliding-doors", "upper", "closet-bedroom-3", "bedroom-3", rt, (38.49, 15.7), ft(4), 0, 2.04, .116, opens="yes")

# basement
BLOCK = .3
S = lambda *a, **k: window(*a, depth=BLOCK, **k)
op("rec-slider", "sliding-door", "basement", "rec-room", "outside", "back", (23.6, 35.45), ft(6), 0, 2.04, BLOCK, opens="yes")
S("rec-window", "basement", "rec-room", "back", (8.6, 35.45), ft(5, 4), ft(4), top=2.04, units=2); S("guest-window", "basement", "guest-room", "back", (39.3, 35.45), ft(5, 4), ft(4), top=2.04, units=2)
S("rec-side-window", "basement", "rec-room", rt, (.45, 31.4), ft(2, 8), ft(1, 4), top=2.24, glass_block=True); S("storage-window", "basement", "storage", rt, (.45, 15.33), ft(2, 8), ft(1, 4), top=2.24, glass_block=True); S("guest-side-window", "basement", "guest-room", lt, (47.2, 32.67), ft(2, 8), ft(1, 4), top=2.24, glass_block=True)
door("storage-door", "basement", "storage", "basement-hall", lt, (15.4, 12.4), ft(2, 6), "lo", "+", depth=.122)
door("closet-basement-door", "basement", "closet-basement", "basement-hall", rt, (27.2, 12.5), ft(2, 6), "lo", "+", depth=.122)
door("basement-bath-door", "basement", "basement-bath", "basement-hall", rt, (30.3, 18.6), ft(2, 4), "lo", "-", depth=.122)
door("rec-hall-door", "basement", "rec-room", "basement-hall", "front", (26.35, 22.17), ft(2, 8), "hi", "-", depth=.116)
door("bath-closet-door", "basement", "basement-bath", "closet-guest", lt, (36.1, 18.4), ft(2, 4), "lo", "-", depth=.122)
door("closet-guest-door", "basement", "closet-guest", "guest-room", "back", (37.5, 24.1), ft(2, 3), "lo", "-", depth=.122)
op("guest-doors", "sliding-doors", "basement", "guest-room", "rec-room", rt, (33.2, 30.26), ft(4, 10), 0, 2.04, .122, opens="yes", pocket=True)
door("closet-utility-door", "basement", "closet-utility", "guest-room", rt, (45.765, 25.74), ft(2, 4), "lo", "+", depth=.09)
openings[-1]["opens"] = "no"      # the treadmill stands in front of it (video-basement 143 to 162)

# ---------------------------------------------------------------- stairs
T = .75
def tread(u0, v0, u1, v1): return box(min(u0, u1), min(v0, v1), max(u0, u1), max(v0, v1))
up, dn = Z["upper"] / 13, -Z["basement"] / 13
stairs = [dict(id="stairs-up", **{"from": "main", "to": "upper"}, risers=13, rise=up, landing=6, treads=[tread(15.667, 14.42 + T * i, 19.5, 14.42 + T * (i + 1)) for i in range(5)] + [tread(15.667, 18.17, 19.5, 21.98)] + [tread(19.5 + T * i, 18.2, 19.5 + T * (i + 1), 21.98) for i in range(6)], note="6 risers to the landing, then 7. Climbs from the foyer to the back beside the great room, turns left at the landing, and ends at the hall. 9 inch treads"),
          dict(id="stairs-down", **{"from": "basement", "to": "main"}, risers=13, rise=dn, landing=6, treads=[tread(15.667, 14.45 + T * i, 19.7, 14.45 + T * (i + 1)) for i in range(5)] + [tread(15.667, 18.2, 19.7, 21.98)] + [tread(19.7 + T * i, 18.2, 19.7 + T * (i + 1), 21.98) for i in range(6)], note="Under the other stairs. Starts beside the kitchen passage, without a door")]
line = lambda *pts: [[X(u), Y(v)] for u, v in pts]
NOSE, HAND = .02, .9
railings = [dict(id="rail-flight-1-right", level="main", path=line((15.78, 14.3), (15.78, 18.25)), foot=[round(up * .5, 3), round(up * 6 + .02, 3)], hand=[round(up + .86, 3), round(up * 6 + .9, 3)], look="Great room side. White balusters on a white skirt, oak handrail stained dark brown, square newel with a ball at the foot"),
            dict(id="rail-landing", level="main", path=line((15.78, 18.25), (15.78, 21.9)), foot=[round(up * 6 + .02, 3)] * 2, hand=[round(up * 6 + .92, 3)] * 2, look="Along the landing toward the great room"),
            dict(id="rail-flight-1-left", level="main", path=line((19.4, 14.3), (19.4, 18.2)), foot=[round(up * .5, 3), round(up * 6 + .02, 3)], hand=[round(up + .86, 3), round(up * 6 + .9, 3)], look="Foyer side"),
            dict(id="rail-flight-2", level="main", path=line((19.4, 18.3), (24.0, 18.3)), foot=[round(up * 6.5, 3), round(up * 13, 3)], hand=[round(up * 7 + .86, 3), round(Z["upper"] + .92, 3)], look="Foyer side of the upper flight"),
            dict(id="rail-hall", level="upper", path=line((24.0, 18.3), (27.48, 18.3)), foot=[round(Z["upper"] + .02, 3)] * 2, hand=[round(Z["upper"] + .92, 3)] * 2, look="Upper hall, over the foyer"),
            dict(id="rail-hall-stairs", level="upper", path=line((24.0, 22.08), (22.65, 22.08)), foot=[round(Z["upper"] + .02, 3)] * 2, hand=[round(Z["upper"] + .92, 3)] * 2, look="A short piece along the side of the last steps, from a newel at the top riser to the end of the wall", skip=True),
            dict(id="rail-well", level="main", path=line((19.6, 18.1), (24.1, 18.1)), foot=[.02] * 2, hand=[.92] * 2, look="Foyer floor, along the opening of the basement stairs")]

# ---------------------------------------------------------------- outside
o = OUT
outline_main = P((-o, 6 - o), (12 + o, 6 - o), (12 + o, 7.67 - o), (15.667 + o, 7.67 - o), (15.667 + o, 10 - o), (28.9, 10 - o), (30.8, 8 - o), (36.2, 8 - o), (38.1, 10 - o), (39.33 - o, 10 - o), (39.33 - o, -o), (61.33 + o, -o), (61.33 + o, 22.17 + o), (47.67 + o, 22.17 + o), (47.67 + o, 36 + o), (24.95, 36 + o), (22.6, 38.4), (19.0, 38.4), (16.65, 36 + o), (-o, 36 + o), (-o, 29.6), (-2.1, 29.6), (-2.1, 24.4), (-o, 24.4))
outline_upper = P((15.667 - o, 10 - o), (19 - o, 10 - o), (19 - o, 8 - o), (24.33 + o, 8 - o), (24.33 + o, 10 - o), (27.33 - o, 10 - o), (27.33 - o, 7.5 - o), (39.67 + o, 7.5 - o), (39.67 + o, 12.33 - o), (47.67 + o, 12.33 - o), (47.67 + o, 36 + o), (15.667 - o, 36 + o))
outline_low = P((0, 7.33), (15.5, 7.33), (15.5, 10), (39.33, 10), (39.33, 22.17), (47.67, 22.17), (47.67, 36), (0, 36))
z = lambda feet: round(feet * F, 3)
M, S7 = 17.25, 7 / 12
roofs = [dict(id="main-front", ridge=dict(y=Y(23), z=z(M + 13 * S7)), eave=dict(y=Y(10), z=z(M)), axis="y", pitch="7 in 12", covers="two story part, u 15.67 to 41.2"), dict(id="side-front", ridge=dict(y=SIDE["ridge"][0], z=SIDE["ridge"][1]), eave=dict(y=-2.8, z=side(-2.8)), axis="y", pitch="8 in 12", x=-5.97, covers="u 41.2 to 47.67: a long slope from a lower ridge down to the garage. Seen in the aerial photo, height from the video (outside 0:12)"), dict(id="main-back", ridge=dict(y=Y(23), z=z(M + 13 * S7)), eave=dict(y=Y(36), z=z(M)), axis="y", pitch="7 in 12"),
         dict(id="great-front", ridge=dict(y=Y(23.04), z=z(8.45 + 17.04 * S7)), eave=dict(y=Y(6), z=z(8.45)), axis="y", pitch="7 in 12", covers="study, great room, and porch"), dict(id="great-back", ridge=dict(y=Y(23.04), z=z(8.45 + 17.04 * S7)), eave=dict(y=Y(36), z=z(8.45 + (17.04 - 12.96) * S7)), axis="y", pitch="7 in 12"),
         *[dict(id=f"{n}-{s}", ridge=dict(x=X(c), z=z(e + w * p)), eave=dict(x=X(c + (w if s == "left" else -w)), z=z(e)), axis="x", pitch=f"{round(p * 12)} in 12", gable=True) for n, c, w, e, p in (("garage", 50.33, 11, 8.45, 8 / 12), ("study", 6, 6, 8.45, 10 / 12), ("bedroom", 33.5, 6.17, M, 9 / 12), ("dormer", 21.667, 2.67, M, 10 / 12)) for s in ("left", "right")]]
grade = [("driveway at the garage", 50, -1, -.47), ("garage front left", 62, 0, -.5), ("porch step", 21.667, 2, -.52), ("dining bay", 33.5, 6.5, -.5), ("study front", 6, 5, -.62), ("study front right", -1, 5, -.75), ("south side", -2, 14, -1.15), ("south side by the filter", -3, 22, -1.75), ("great room back corner", -1.5, 35, -2.66), ("garage left", 62.3, 12, -.95), ("garage back left", 62.3, 23, -1.45), ("service door", 50, 23, -1.55), ("north wall", 48.7, 29, -1.95), ("north back corner", 48.7, 36, -2.45), ("patio", 24, 40, -2.68), ("patio far", 24, 50, -2.74), ("patio left", 40, 40, -2.62)]
house = dict(
    note="The measured house. Written by house/from_plan.py, change it there. Meters. Origin: middle of the front door at floor height. x right as seen from the street, y toward the backyard, z up. The front faces west. Room outlines are inner wall faces, so what is left between them is wall. Opening heights are from the floor of their level. Outdoors, the height of an item counts from the ground or deck under it.",
    levels={"basement": dict(z=Z["basement"], outline=[outline_low]), "garage": dict(z=Z["garage"], outline=[]), "main": dict(z=0, outline=[outline_main]), "upper": dict(z=Z["upper"], outline=[outline_upper])},
    plans={"basement-floor": ["basement"], "main-floor": ["main", "garage"], "upper-floor": ["upper"]}, walls=dict(interior=INT, exterior=EXT),
    outside=["exterior", "front", "deck", "patio", "pool", "backyard", "side-yard", "street"], rooms=rooms, openings=openings, stairs=stairs, railings=railings, heaters=[],
    voids=[dict(level="upper", name="Open to foyer and stairs", label=[X(20), Y(14)], floor=P((15.667, 10.35), (27.48, 10.35), (27.48, 18.2), (24.0, 18.2), (24.0, 21.98), (15.667, 21.98)))],
    dormer=dict(plan=box(19.35, 8.35, 23.98, 10.45), z=[round(Z["upper"] + .8, 3), round(Z["upper"] + 2.25, 3)], note="Deep shelf in front of the window over the front door"),
    roofs=roofs, garage_step=dict(plan=box(40.6, 20.9, 43.8, 21.98), z=[-.42, -.21]), chase=dict(plan=box(-2, 24.5, 0.2, 29.5), top=3.3), nook=dict(plan=P((24.95, 35.5), (24.95, 36 + o), (22.6, 38.4), (19.0, 38.4), (16.65, 36 + o), (16.65, 35.5)), top=2.62, peak=3.25, bottom=-.33),
    dining_bay=dict(plan=P((28.9, 10.2), (28.9, 10 - o), (30.8, 8 - o), (36.2, 8 - o), (38.1, 10 - o), (38.1, 10.2)), bottom=-.42, top=2.42),
    porch=dict(slab=dict(outline=box(15.8, 5.9, 27.5, 9.9), top_z=-.18), step=dict(outline=box(18.4, 4.8, 25, 5.95), top_z=-.35), columns=[dict(xy=[X(u), Y(6.45)], size=.2, z=[-.18, 2.36]) for u in (16.2, 18.9, 24.4, 27.1)], look="Brick pavers with a bull nose edge. Four white square posts"),
    grade=dict(note="Ground height from the main floor", points=[dict(at=n, xy=[X(u), Y(v)], z=h) for n, u, v, h in grade]), front_faces="west", beams=[], skylights=[])
path = pathlib.Path(__file__).with_name("house.json"); path.write_text(json.dumps(house, indent=1) + "\n"); print(f"{len(rooms)} rooms, {len(openings)} openings")
