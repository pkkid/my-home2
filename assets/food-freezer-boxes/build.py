"""Frozen food for the basket: peas, waffles, a pizza box standing at the back, and a tub of ice cream."""
from groceries import *


def build():
    P = []; C = "cardboard-gray"
    def carton(x, y, w, d, h, front, sheet=FROZEN, top=None, side=None, yaw=0.0):   # printed on every face: front and back, sides, top
        a, b = w / 2, d / 2; Q = [picture(front, [(-a, -b, 0), (a, -b, 0), (a, -b, h), (-a, -b, h)], sheet), picture(front, [(a, b, 0), (-a, b, 0), (-a, b, h), (a, b, h)], sheet)]; X0, Y0, W, H = LABEL[front]
        def plain(cs, u0, v0, u1, v1): return quad("face", cs, sheet, ((X0 + u0 * W) / SHEET, (Y0 + v0 * H) / SHEET, (X0 + u1 * W) / SHEET, (Y0 + v1 * H) / SHEET))
        for s in (-1, 1): cs = [(s * a, -s * b * -1 * -1, 0), (s * a, s * b, 0), (s * a, s * b, h), (s * a, -s * b, h)]; Q.append(picture(side, cs, sheet) if side else plain(cs, 0.02, 0.02, 0.02 + d / w * 0.4, 0.10))
        Q.append(picture(top, [(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)], sheet) if top else plain([(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)], 0.02, 0.955, 0.98, 0.995)); [place(q, (x, y, 0.0005), (0, 0, yaw)) for q in Q]; return Q
    P += carton(-0.110, 0.025, 0.150, 0.040, 0.190, "peas", side="peas-side", yaw=2) + carton(-0.105, -0.035, 0.200, 0.059, 0.130, "waffles", top="waffles-top", yaw=-2)
    P += [place(q, (0.0, 0.075, 0.0005), (0, 0, 0)) for q in (picture("pizza", [(-0.1275, -0.017, 0), (0.1275, -0.017, 0), (0.1275, -0.017, 0.255), (-0.1275, -0.017, 0.255)], FROZEN), picture("pizza", [(0.1275, 0.017, 0), (-0.1275, 0.017, 0), (-0.1275, 0.017, 0.255), (0.1275, 0.017, 0.255)], FROZEN), picture("pizza-side", [(-0.1275, -0.017, 0.255), (0.1275, -0.017, 0.255), (0.1275, 0.017, 0.255), (-0.1275, 0.017, 0.255)], FROZEN))]
    for s in (-1, 1): P.append(quad("edge", [(s * 0.1275, 0.075 - s * 0.017, 0), (s * 0.1275, 0.075 + s * 0.017, 0), (s * 0.1275, 0.075 + s * 0.017, 0.255), (s * 0.1275, 0.075 - s * 0.017, 0.255)], FROZEN, (0.002 / SHEET, 0.286 / SHEET, 0.010 / SHEET, 0.318 / SHEET)))
    t = [wrap("ice", 0.0560, 0.004, 0.089, 180, FROZEN, n=44, r1=0.0610), lathe("base", [(0.0, 0.002), (0.0545, 0.0015), (0.0558, 0.0005), (0.0563, 0.0015), (0.0562, 0.0045)], C, segments=44), lathe("lid", [(0.0612, 0.0860), (0.0632, 0.0865), (0.0636, 0.0880), (0.0634, 0.0985), (0.0622, 0.1000), (0.0600, 0.1000), (0.0592, 0.0988), (0.0, 0.0985)], "plastic-white", segments=44)]; P += [place(o, (0.092, -0.040, 0), (0, 0, 20)) for o in t]; together("frozen", P, "dynamic")
