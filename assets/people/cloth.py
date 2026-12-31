"""The look of cloth: small repeating pictures of knit, rib, fleece, jersey, and denim, and the large picture of each person's clothes."""
import cv2, numpy as np
from scipy import ndimage
from rig import IX
from look import Look
from shape import unit
from skin import fill, noise, raster, rgb, smooth
from toon import style


def tiles(size=256):
    """One picture for each cloth: bumps in red and green, light and dark in blue. All of them repeat without a seam."""
    big = size * 4; y, x = (np.mgrid[0:big, 0:big] + 0.5) / big; g = np.random.default_rng(8); out = []
    def soft(scale, seed):
        r = np.random.default_rng(seed); f = np.fft.fft2(r.normal(size=(big, big))); ky, kx = np.meshgrid(np.fft.fftfreq(big) * big, np.fft.fftfreq(big) * big, indexing="ij"); n = np.fft.ifft2(f * np.exp(-((kx / scale[0]) ** 2 + (ky / scale[1]) ** 2))).real; return n / n.std()
    def loops_(nx, ny, fat, tilt=0.5):
        # Plain knitting: columns of small Vs. Every leg of a V is a fat, tilted grain.
        h = np.zeros_like(x)
        for side in (0, 1):
            u = x * nx + 0.5 * side; c = np.floor(u); fu = u - c - 0.5; v = y * ny + (0.5 * tilt) * (1 if side else -1) * fu * 2 + 0.25 * side * 0; fv = v - np.floor(v) - 0.5
            h = np.maximum(h, np.sqrt(np.clip(1 - (fu / 0.27) ** 2, 0, 1)) * (0.55 + 0.45 * np.sqrt(np.clip(1 - (fv / 0.5) ** 2, 0, 1)))) if side == 0 else np.maximum(h, np.sqrt(np.clip(1 - (fu / 0.27) ** 2, 0, 1)) * (0.55 + 0.45 * np.sqrt(np.clip(1 - (fv / 0.5) ** 2, 0, 1))))
        return h * fat
    fuzz = lambda k: k * soft((90, 90), 3) + 0.6 * k * soft((200, 200), 4)
    knit = loops_(10, 14, 1.0, 1.0) + fuzz(0.04)
    r = x * 6; fr = r - np.floor(r) - 0.5; rib = np.cos(fr * 2 * np.pi) * 0.9 + 0.28 * np.abs(np.sin(np.pi * (y * 16 + 0.5 * np.abs(fr) * 2))) * (np.abs(fr) < 0.3) + fuzz(0.05)
    fleece = 0.30 * soft((26, 26), 5) + 0.22 * soft((60, 60), 6) + 0.12 * soft((130, 130), 7); jersey = loops_(16, 18, 0.7, 0.9) + fuzz(0.05)
    d = (x * 16 + y * 16); fd = d - np.floor(d) - 0.5; warp = np.abs(np.sin(np.pi * x * 32)); denim = 0.8 * np.cos(fd * 2 * np.pi) * 0.6 + 0.25 * warp + 0.14 * soft((8, 120), 9) + 0.10 * soft((160, 20), 10)
    curl = soft((13, 13), 11); sherpa = np.exp(-(curl / 0.55) ** 2) * 0.9 + 0.35 * np.exp(-(soft((30, 30), 12) / 0.6) ** 2) + 0.05 * soft((120, 120), 13)
    fx, fy = np.abs(x * 5 % 1 - 0.5) * 2, np.abs(y * 5 % 1 - 0.5) * 2; waffle = np.maximum(fx, fy) ** 3 * 1.1 + fuzz(0.05) + 0.12 * np.abs(np.sin(np.pi * x * 40)) * np.abs(np.sin(np.pi * y * 40))
    for h, k in ((knit, 2.6), (rib, 3.4), (fleece, 1.7), (jersey, 1.2), (denim, 1.3), (sherpa, 2.6), (waffle, 3.0)):
        h = cv2.GaussianBlur(np.tile(h, (3, 3)).astype(np.float32), (0, 0), 1.5)[big:2 * big, big:2 * big]; px = np.gradient(np.pad(h, 1, mode="wrap"), axis=1)[1:-1, 1:-1] * big / 60, np.gradient(np.pad(h, 1, mode="wrap"), axis=0)[1:-1, 1:-1] * big / 60; N = np.dstack([-px[0] * k, px[1] * k, np.ones_like(h)]); N /= np.linalg.norm(N, axis=-1, keepdims=True)
        low, high = np.percentile(h, [3, 97]); s = np.clip((h - low) / (high - low), 0, 1); s = 0.5 + 0.30 * (s - s.mean()); out.append(cv2.resize((np.dstack([N[..., 0] * 0.5 + 0.5, N[..., 1] * 0.5 + 0.5, s]) * 255).astype(np.float32), (size, size), interpolation=cv2.INTER_AREA).round().astype(np.uint8))
    return out


def put(x, hit, size): out = np.zeros((size, size), np.float32); out[hit] = x; return out


def draw(m, bakes, spec, h, M, floor, strips, size):
    """Paints color, folds, seams, and shine. m: the finished clothes; bakes: the fine cloth from the simulation."""
    less = (style(spec) or {}).get("folds", 1.0); lo = size // 2; J = lambda n: M[IX[n], :3, 3] + [0, 0, floor]; k = h.scale / 0.1; top, bottom, feet = spec["clothes"]["top"], spec["clothes"]["bottom"], spec["clothes"]["shoes"]; T = m["T"]; uv = m["UV"]
    # Everything needed at each place of the picture: where it is, which way it faces, and which way the picture runs there.
    P, N = m["P"][T].reshape(-1, 3), m["N"][T].reshape(-1, 3); U = uv[T].reshape(-1, 2); q, u = P.reshape(-1, 3, 3), U.reshape(-1, 3, 2); e1, e2, d1, d2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; ok = np.abs(det) > 1e-10
    dPu = np.where(ok[:, None], (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / np.where(ok, det, 1)[:, None], 0); dPv = np.where(ok[:, None], (e2 * d1[:, :1] - e1 * d2[:, :1]) / np.where(ok, det, 1)[:, None], 0); first = P[:, 0].reshape(-1, 3).max(1) > -0.02; t = np.arange(len(P)).reshape(-1, 3)[ok & (U.reshape(-1, 3, 2)[:, :, 0].max(1) <= 1.0)]
    t = np.concatenate([t[~first[t[:, 0] // 3]], t[first[t[:, 0] // 3]]])      # where both sides share a place, the left one is drawn last
    img, hit = raster(U, t, np.column_stack([P, N, np.repeat(dPu, 3, 0), np.repeat(dPv, 3, 0)]), size); p, n, tu, tv = (img[hit][:, i:i + 3].astype(float) for i in (0, 3, 6, 9)); n = unit(n); mm = np.median(np.linalg.norm(tu, axis=1)) / size * 1000; mm = mm if mm > 0.05 else 1.0
    yy, xx = np.nonzero(hit); u_, v_ = (xx + 0.5) / size, 1 - (yy + 0.5) / size; col = np.ones((len(p), 3)); bump = np.zeros((size, size), np.float32); rough = np.full(len(p), 0.86); fold = n.copy(); area = np.zeros((size, size), np.uint8); H = np.zeros(len(p))
    for w, (name, V, F, FU) in enumerate(bakes, 1):
        V = V.astype(float); fn = np.zeros_like(V)
        for a in range(4): np.add.at(fn, F[:, a], np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]))
        fn = unit(fn); corner = np.arange(F.size).reshape(-1, 4); tri = np.concatenate([corner[:, [0, 1, 2]], corner[:, [0, 2, 3]]]); f, ht = raster(FU.reshape(-1, 2), tri, np.column_stack([fn[F].reshape(-1, 3), V[F].reshape(-1, 3)[:, 0]]), size); both = ht & hit; area[ht] = w; x_ = np.zeros((size, size), bool); x_[both] = True; s = x_[yy, xx]; g = f[yy[s], xx[s]]; same = g[:, 3] * p[s, 0] > -0.0004; fold[s] = np.where(same[:, None], unit(g[:, :3].astype(float)), n[s])
    on = area[yy, xx]; lab, many = ndimage.label(area > 0); lab = lab[yy, xx]; edge = np.zeros(len(p))
    for i in range(1, many + 1): a = np.zeros((size, size), np.uint8); a[yy[lab == i], xx[lab == i]] = 1; d = cv2.distanceTransform(cv2.copyMakeBorder(a, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)[1:-1, 1:-1]; edge[lab == i] = d[yy[lab == i], xx[lab == i]] * mm
    sleeve = np.zeros(len(p), bool)
    for i in range(1, many + 1): sleeve[lab == i] = np.abs(p[lab == i, 0]).mean() > 0.135 * k
    line = lambda d, at, wide: np.exp(-((d - at) / max(wide, mm * 0.55)) ** 2)
    calm = (0.35 + 0.65 * smooth(6, 24, edge)) * less; s = on > 0; fold[s] = unit(fold[s] * calm[s][:, None] + n[s] * (1 - calm[s])[:, None])
    # Everything else first, then the pieces.
    grain = noise(p, 0.02, 61, 3) * less ** 2
    def paint(mask, c): col[mask] = c
    a = on == 0; paint(a, rgb(top["color"])); tr = strips.rows
    for (name, what), (y, tall, rib, _) in tr.items():
        s = a & (v_ > y - 0.002) & (v_ < y + tall + 0.002) & (u_ < 0.75)
        if name in ("top", "bottom"): paint(s, rgb(spec["clothes"][name]["color"]) * (0.94 if rib else 1.0 if what == "hood" else 0.9))
        if what == "shirt": paint(s, rgb(top["shirt"]))
        if what == "sole": f = (v_ - y) / tall; paint(s, rgb(feet["sole"])); col[s] = np.where((np.abs(f[s] - 0.36) < 0.07)[:, None], rgb(feet.get("sole_line", feet["sole"])), col[s]); col[s] *= (1 - 0.35 * line(f[s], 0.62, 0.02))[:, None]; col[s & (f < 0.05)] *= 0.8; rough[s] = 0.62
    s = a & (u_ > 0.76) & (v_ < 0.34)
    if s.any():
        paint(s, rgb(feet["color"])); q = p[s] * [1, 1, 1]; f0, f1 = J("foot_l"), J("toe_l"); way = unit((f1 - f0) * [1, 1, 0]); side = np.array([-way[1], way[0], 0]); l, c = (q - f0) @ way / k * 1000, (q - f0) @ side / k * 1000; end = 142 - 0.012 * c ** 2; cap = smooth(0, 1.5, l - end); capc = rgb(feet.get("cap", feet["sole"])); parts_ = feet.get("accent"); up_ = q[:, 2] / k * 1000 - 0.7 * feet.get("chunky_mm", 0)
        if parts_: cap = np.maximum(smooth(-0.8, 0.8, 33 + 0.0011 * np.maximum(l - 70, 0) ** 2 + 4 * np.cos(l / 17) - up_) * smooth(40, 46, l), smooth(-0.8, 0.8, -20 - l + 0.12 * (up_ - 40))); capc = rgb(parts_)
        if not feet.get("laces"): cap = cap * 0
        col[s] = col[s] * (1 - cap[:, None]) + capc * cap[:, None]; rough[s] = 0.88 - 0.25 * cap
        wide = 15 + 0.10 * np.maximum(105 - l, 0); tongue = smooth(1, -1, np.abs(c) - wide) * smooth(108, 104, l) * (l > 5); rim = line(l, end - 4, 0.7) + line(l, end - 7, 0.7); lip = np.maximum(line(np.abs(c), wide + 3, 0.6) * (l < 112) * (l > 5), line(l, 112, 0.6) * (np.abs(c) < wide + 3)); heel = line(l, 2, 0.6) * (np.abs(c) > 15); hole = np.exp(-((np.abs(c) - wide - 6) / 2.0) ** 2) * (np.cos((l - 36) / 13 * 2 * np.pi) > 0.75) * (l < 96) * (l > 30)
        if not feet.get("laces"): tongue, rim, hole, lip, heel = (0 * l for _ in range(5))
        col[s] *= (1 - 0.22 * tongue - 0.18 * rim - 0.6 * hole)[:, None]; col[s] = col[s] + (rgb("#e9e5da") - col[s]) * (0.30 * np.maximum(lip, heel))[:, None]; H[s] = 0.5 * cap - 0.6 * tongue
    names = [b_[0] for b_ in bakes]; FL = np.column_stack([u_, v_]) * size * mm
    for i, (name, *_ ) in enumerate(bakes, 1):
        s = on == i; c = spec["clothes"][name]; b = rgb(c["color"]); d = edge[s]; q = p[s]; hem = J("hips")[2]; near = np.exp(-(d / 7) ** 2)
        if c["cloth"] == "denim":
            a_ = np.where(q[:, 0] > 0, 1, -1); kn = J("shin_l"); th = J("thigh_l"); front = smooth(0.2, 0.8, -n[s][:, 1]); back = smooth(0.3, 0.9, n[s][:, 1]); lx = np.abs(q[:, 0]) - np.interp(q[:, 2], [kn[2], th[2]], [kn[0], th[0]])
            look_ = Look(p, n, FL, mm, on == names.index("top") + 1, on == names.index("bottom") + 1, sleeve, edge, J, k) if name == "bottom" else None
            wear = 0.55 * front * np.exp(-(lx / 0.05) ** 2) * np.exp(-((q[:, 2] - (th[2] * 0.62 + kn[2] * 0.38)) / (0.16 * k)) ** 2) + 0.42 * front * np.exp(-(lx / 0.045) ** 2) * np.exp(-((q[:, 2] - kn[2]) / (0.065 * k)) ** 2) + 0.35 * back * np.exp(-((q[:, 2] - th[2] * 0.985) / (0.07 * k)) ** 2) * np.exp(-((np.abs(q[:, 0]) - 0.085 * k) / 0.05) ** 2)
            wear = wear * (1 + 0.25 * noise(q, 0.03, 63)) * c.get("faded", 1); streak = noise(q * [1, 1, 0.08], 0.0022, 62, 2) * less ** 2; light = np.clip(b * 1.25 + 0.17, 0, 1); jean = name == 'bottom' and c.get('jean')
            if jean: wear, slub = look_.jeans(s, c); streak = 2.0 * c.get('slub', 1) * slub; light = rgb(c.get('pale', '#c3d3e2'))
            x = np.clip(wear, 0, 1)[:, None]; v = b * (1 - x) + light * x; v = v * (1 + 0.055 * streak + 0.03 * grain[s])[:, None]; pucker = noise(q, 0.006, 64, 1) * less ** 2; v = v * (1 - 0.30 * (0.35 + 0.65 * less) * line(d, 0, 1.6) + 0.13 * near * pucker + 0.05 * line(d, 5, 2.5))[:, None]; h_ = 0.45 * smooth(0, 1.5, d) * smooth(9, 5, d) + 0.28 * near * pucker
            st = line(d, 3.0, 0.5) + 0.0; z0 = J("thigh_l")[2]; px, pz = (np.abs(q[:, 0]) - 0.088 * k) / k, (q[:, 2] - z0) / k; w_ = 0.062 - 0.10 * np.maximum(0.055 - pz, 0) * 0.25; inside = np.minimum(np.minimum(w_ - np.abs(px), 0.052 - pz), pz + 0.088 - 0.25 * np.abs(px)) * (n[s][:, 1] > 0.15) - 1.0 * (n[s][:, 1] <= 0.15); dm = inside * 1000; pocket = smooth(-0.4, 0.4, dm); h_ += 0.7 * pocket; v *= (1 - 0.28 * line(dm, -0.8, 0.9) + 0.06 * line(dm, 2, 2))[:, None]; st = np.maximum(st, line(dm, 2.2, 0.45)); st = np.maximum(st, line(dm, 7.5, 0.45) * 0.8)
            dash = 0.65 + 0.35 * np.sign(np.sin(q.sum(1) / 0.0011)); col[s] = v + (rgb(c.get("thread", "#b98a52")) - v) * (np.clip(st * dash, 0, 1) * (0.95 if jean else 0.55))[:, None]; H[s] = h_; rough[s] = 0.88
        else:
            v = np.repeat(b[None], s.sum(), 0)
            if c.get("stripes"):
                a_ = c["stripes"]; body_ = ~sleeve[s]; share = (q[:, 2] - J("hips")[2]) / (J("neck")[2] - J("hips")[2])
                for z0, z1 in a_["at"]: f = smooth(-0.002, 0.002, np.minimum(share - z0, z1 - share)) * body_; v = v * (1 - f[:, None]) + rgb(a_["color"]) * f[:, None]
            pucker = noise(q, 0.009, 65, 1); v = v * (1 + 0.010 * grain[s] - 0.22 * line(d, 0, 1.4) + 0.03 * near * pucker)[:, None]; h_ = 0.5 * smooth(0, 4, d) + 0.12 * near * pucker; st = 0 * d
            if c.get("pocket"):
                z0, hz = J("hips")[2] + c.get("hem_mm", 0) / 1000, 0.205 * k; f = (q[:, 2] - z0) / hz; wide = (0.165 - 0.065 * np.clip((f - 0.35) / 0.65, 0, 1)) * k; ins = np.minimum(wide - np.abs(q[:, 0]), z0 + hz - q[:, 2]) * (q[:, 1] < 0.0) - (q[:, 1] >= 0) * 1.0; ins = np.where(sleeve[s], -1, ins); dm = ins * 1000; h_ += 1.3 * smooth(-0.6, 0.8, dm); v *= (1 - 0.30 * line(dm, -1.2, 1.6))[:, None]; st = np.maximum(st, line(dm, 4, 0.5)); st = np.maximum(st, line(dm, 11, 0.5) * 0.8)
            if c["cloth"] in ("jersey", "fleece"): st = np.maximum(st, 0.8 * line(d, 5, 0.5) * (c["cloth"] == "fleece"))
            col[s] = v * (1 - 0.18 * np.clip(st, 0, 1))[:, None]; H[s] = h_ - 0.25 * np.clip(st, 0, 1); rough[s] = 0.92
    # Wide stripes, trousers that are turned up, a stripe down the leg, and the shirt below an open jacket.
    def bars(q, base, w):
        z = (q[:, 2] - J("hips")[2]) / k * 1000; f = np.abs((z / w["every_mm"]) % 1 - 0.5) * w["every_mm"]; f = smooth(w["wide_mm"] / 2 + 0.5, w["wide_mm"] / 2 - 0.5, f)[:, None]; return base * (1 - f) + rgb(w["color"]) * f
    where = lambda *what: np.any([a & (v_ > y - 0.002) & (v_ < y + tall + 0.002) & (u_ < 0.75) for (g, w), (y, tall, _, _) in tr.items() if w in what] or [np.zeros(len(p), bool)], 0); tops = on == names.index("top") + 1; legs = on == names.index("bottom") + 1; look = Look(p, n, FL, mm, tops, legs, sleeve, edge, J, k); crease = look.creases(top, bottom)
    if bottom.get("bars"): col[legs] = bars(p[legs], rgb(bottom["color"]), bottom["bars"]) * (col[legs] / np.maximum(rgb(bottom["color"]), 1e-3))
    if top.get("bars"): col[tops] = bars(p[tops], rgb(top["color"]), top["bars"]) * (col[tops] / np.maximum(rgb(top["color"]), 1e-3))
    for s, c in ((tops, top), (legs, bottom)):      # patterns go below the seams and the light and dark that are already painted
        flat = np.repeat(rgb(c["color"])[None], s.sum(), 0); new = flat
        for what, paint_ in (("dye", look.dye), ("blocks", look.blocks), ("checks", look.checks), ("dots", look.dots), ("side", look.side_stripes)):
            if c.get(what): new = paint_(s, new, c[what])
        if new is not flat: col[s] = new * (col[s] / np.maximum(flat, 1e-3))
        if c.get("heather"): f = 0.42 * noise(p[s] * [1, 1, 0.5], 0.0016, 87, 1) + 0.10 * noise(p[s], 0.011, 88, 1); f = np.clip(f * c["heather"], -1, 1)[:, None]; col[s] = col[s] * (1 - 0.28 * np.maximum(-f, 0)) + (1 - col[s]) * 0.24 * np.maximum(f, 0)
        if c.get("cables"): h_ = look.cables(s, c["cables"]) * smooth(0, 12, edge[s]); H[s] += 3.0 * h_; col[s] *= (0.80 + 0.26 * h_)[:, None]
        if c.get("quilt"): body_ = ~sleeve[s] | (not c["quilt"].get("body")); h_ = np.where(body_, look.quilt(s, c["quilt"]), 1); H[s] += 4.0 * h_ * body_; col[s] *= (0.66 + 0.40 * h_)[:, None]; rough[s] = np.where(body_, c["quilt"].get("rough", 0.55), rough[s])
    if bottom.get("cargo"): h_, dark, st = look.cargo(legs); H[legs] += h_; col[legs] *= (1 - dark)[:, None] * (1 - 0.16 * st)[:, None]
    if top.get("sleeve_color"): s = tops & sleeve; col[s] = col[s] / np.maximum(rgb(top["color"]), 1e-3) * rgb(top["sleeve_color"])
    if top.get("layer"):      # a T-shirt over a long-sleeved shirt: from here down the sleeve is the shirt below
        w = top["layer"]; z = p[:, 2] - (J("fore_l")[2] + w.get("up_mm", 45) / 1000 * k); s = tops & sleeve; f = smooth(0.0010, -0.0010, z[s]); c = np.repeat(rgb(w["color"])[None], s.sum(), 0); c = bars(p[s], c, w["bars"]) if w.get("bars") else c; col[s] = col[s] * (1 - f[:, None]) + (c * (1 + 0.02 * grain[s])[:, None]) * f[:, None]; col[s] *= (1 - 0.45 * np.exp(-((z[s] * 1000 + 3) / 5) ** 2) * f)[:, None] * (1 - 0.15 * line(z[s] * 1000, 9, 0.7))[:, None]; s = where("cuff"); col[s] = rgb(w["color"]) * 0.94
    for w in top.get("prints", []): col[tops] = look.printed(tops, col[tops], w)
    if top.get("cuff_color"): s = where("cuff"); col[s] = rgb(top["cuff_color"])
    if top.get("hem_color"): s = where("hem") & (v_ > tr[("top", "hem")][0] - 0.002) & (v_ < tr[("top", "hem")][0] + 0.022); col[s] = rgb(top["hem_color"])
    if bottom.get("turnup"): t_ = bottom["turnup"]; z = p[:, 2] - p[legs][:, 2].min(); w = t_["mm"] / 1000 * k; f = smooth(w + 0.0008, w - 0.0008, z) * legs; col = col * (1 - f[:, None]) + (rgb(t_["color"]) * (1 + 0.05 * grain)[:, None]) * f[:, None]; col *= (1 - 0.30 * line((z - w) * 1000, 0, 1.6) * legs)[:, None]; H += 0.9 * f
    if top.get("open"):
        from finish import opening
        o = top["open"]; s = tops | where("hem", "neck") & (p[:, 2] > J("hips")[2] - 0.15 * k); hem = tr.get(("top", "hem")); low = p[tops][:, 2].min() - (top.get("band_mm", 55) / 1000 * k if top.get("trim") == "rib" else 0); front = (p[:, 1] < np.interp(p[:, 2], [J("upchest")[2], J("neck")[2]], [J("upchest")[1] - 0.01, J("neck")[1] - 0.01])) * (n[:, 1] < 0.3); neck = where("neck"); high = p[neck][:, 2].min() if neck.any() else p[tops][:, 2].max(); w = opening(spec, high, low, k)(p[:, 2]); side = smooth(0.001, -0.001, np.abs(p[:, 0]) - w); f = np.where(neck, side * front if top.get("hood") else smooth(J("neck")[1] + 0.004, J("neck")[1] - 0.004, p[:, 1]), side * front) * s; c = np.repeat(rgb(o["inner"])[None], len(p), 0)
        if o.get("bars"): c = np.where((neck | (p[:, 2] > high - 0.012 * k))[:, None], c, bars(p, rgb(o["inner"]), o["bars"]))
        if o.get("print"): c[tops] = look.printed(tops, c[tops], o["print"])
        H = H * (1 - f * bool(top.get("cables") or top.get("quilt")))
        c = c * (1 - 0.30 * smooth(0.016 * k, 0.0, w - np.abs(p[:, 0])) * ~neck)[:, None] * (1 + 0.02 * grain)[:, None]; col = col * (1 - f[:, None]) + c * f[:, None]
    s = on > 0; cover = np.maximum(cv2.GaussianBlur(hit.astype(np.float32), (0, 0), 22 / mm)[hit], 0.2); rise = crease - cv2.GaussianBlur(put(crease, hit, size), (0, 0), 22 / mm)[hit] / cover; col[s] *= (1 + np.clip(0.062 * rise[s], -0.22, 0.10))[:, None]; H[s] += crease[s]
    if bottom.get('jean'): s = legs; f = (np.clip(rise[s] / 3.0, 0, 1) * 0.5 * bottom.get('faded', 1))[:, None]; col[s] = col[s] * (1 - f) + rgb(bottom.get('pale', '#c3d3e2')) * f
    if less < 1:      # beside a piece goes the color of that piece, not of the sweater, or light trousers get a dark thread along their seams
        far, (iy, ix) = ndimage.distance_transform_edt(area == 0, return_indices=True); s = (on == 0) & (far[yy, xx] < 12) & (col == rgb(top["color"])).all(1); at = np.zeros((size, size), int); at[yy, xx] = np.arange(len(yy)); col[s] = col[at[iy[yy[s], xx[s]], ix[yy[s], xx[s]]]]
    bump[hit] = H; bump = fill(bump[..., None], hit)[..., 0]; gx, gy = cv2.Sobel(bump, cv2.CV_32F, 1, 0, scale=1 / 8)[hit] / mm, cv2.Sobel(bump, cv2.CV_32F, 0, 1, scale=1 / 8)[hit] / mm
    tan = unit(tu - n * (tu * n).sum(1, keepdims=True)); bit = np.cross(n, tan); bit *= np.sign((bit * tv).sum(1, keepdims=True) + 1e-12); f = np.stack([(fold * tan).sum(1), (fold * bit).sum(1), np.maximum((fold * n).sum(1), 0.25)], -1); f[:, 0] = f[:, 0] / f[:, 2] - gx * 1.3; f[:, 1] = f[:, 1] / f[:, 2] + gy * 1.3; f[:, 2] = 1; f = unit(np.clip(f, -1.6, 1.6)); quiet = np.linalg.norm(tu, axis=1) < 1e-9; f[quiet] = [0, 0, 1]
    c = np.zeros((size, size, 3), np.float32); c[hit] = np.clip(col, 0.01, 0.95); s = np.zeros((size, size, 3), np.float32); s[hit] = np.column_stack([f[:, 0] * 0.5 + 0.5, f[:, 1] * 0.5 + 0.5, rough]); s[~hit] = [0.5, 0.5, 0.85]; c, s = fill(c, hit), fill(s, hit)
    # Plain spots for small things of one color: frames of glasses, socks, and laces.
    for x0, x1, color, shine in ((0.77, 0.83, (spec.get("glasses") or {}).get("color", "#1c1a19"), 0.30), (0.86, 0.94, feet.get("socks", "#d8d8d4"), 0.95), (0.945, 1.0, feet.get("laces") or "#e9e5da", 0.9)): q = (slice(0, int(0.09 * size)), slice(int(x0 * size), int(x1 * size))); c[q] = rgb(color); s[q] = [0.5, 0.5, shine]
    tint = lambda c, d: c if c else d
    for x0, x1, color, shine in ((0.77, 0.83, tint((top.get("open") or {}).get("band"), top["color"]), 0.9), (0.85, 0.91, spec["clothes"].get("metal", "#d9b368"), 0.28), (0.93, 0.99, tint(spec["clothes"].get("watch"), "#333333"), 0.6)): q = (slice(int(0.105 * size), int(0.175 * size)), slice(int(x0 * size), int(x1 * size))); c[q] = rgb(color); s[q] = [0.5, 0.5, shine]
    return (c * 255).round().astype(np.uint8), (np.clip(s, 0, 1) * 255).round().astype(np.uint8)
