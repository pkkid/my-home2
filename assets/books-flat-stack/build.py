"""Four craft books in a pile, spines to the front, the largest at the bottom."""
from famkit import *


def build():
    data = load("materials/book-spines-shelf/make.py"); z = 0; objs = []
    for i, (turn, dx, dy) in enumerate(((0.0, 0, 0), (1.4, 0.001, 0.002), (-2.0, -0.003, 0.004), (3.0, 0.004, 0.006))):
        o, t = book("flat", i, soft=i in (1, 3), cover=i == 3); h, d = data.BOOKS["flat"][i][1] / 1000, data.BOOKS["flat"][i][2] / 1000
        o.data.transform(Matrix.Translation((dx, dy - 0.085, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix(((0, 0, 1, -h / 2), (0, 1, 0, 0), (-1, 0, 0, t), (0, 0, 0, 1)))); z += t + 0.0002; objs.append(o)
    center([join("books", objs)])
