"""Fresh fruit for the right drawer: apples, oranges, lemons, and green grapes."""
from groceries import *


def build():
    P = []
    for i, (x, y, t) in enumerate(((-0.105, -0.115, (6, 8, 10)), (-0.022, -0.120, (-10, 5, 90)), (-0.100, -0.030, (4, -12, 200)), (-0.018, -0.036, (12, 6, 300)))): P += standing(apple(i), (x, y, 0), t)
    for i, (x, y, t) in enumerate(((0.064, -0.112, (20, 10, 0)), (0.110, -0.040, (-15, 30, 50)), (-0.108, 0.052, (30, -14, 10)))): P += standing(orange(10 + i), (x, y, 0), t)
    P += lying(lemon(4), (0.032, -0.030 + 0.012, 0), 60) if False else []
    for i, (x, y, a) in enumerate(((0.075, 0.030, 150), (-0.070, 0.112, 20))): P += lying(lemon(4 + i), (x, y, 0), a)
    P += [place(o, (0.055, 0.110, 0), (0, 0, 8)) for o in grapes(6)]; together("fruit", P, "dynamic")
