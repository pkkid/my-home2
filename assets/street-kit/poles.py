"""Where the utility poles stand and where their wires hang. Shared by the pole and the wires."""
LINE = -24.75                                         # y of the poles
AT = (-107, -67, -27, 13, 53, 93)                     # x of the poles on the straight plan, see ground.py
ARM = 9.75                                            # height of the crossarm, its top
PINS = [(-0.86, ARM + 0.20), (0.62, ARM + 0.20), (0.0, 10.72)]      # insulators: across the road, and up. The front of the pole looks to -Y, the arm lies along y
NEUTRAL, CABLES = (-0.17, 8.35), [(-0.19, 6.55), (-0.18, 6.15)]
