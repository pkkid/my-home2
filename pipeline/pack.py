#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with numba --with opencv-python-headless python
"""Collects what the browser needs for one scene into build/pack/.

    pipeline/pack.py <scene> [--old-light]      --old-light allows light baked for an earlier build

For the whole house every room gets its own files. A room whose light was baked for an earlier build is left out until it is baked again.
PACK=<folder> packs into another folder than build/pack, for trying things out. Nothing outside that folder is changed then.
"""
import gzip, hashlib, json, lzma, math, os, pathlib, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from numba import njit, prange
from scipy import ndimage
from scipy.spatial import cKDTree
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import change, lightcodec
from lightcodec import encode, probes
from cards_pack import pack as pack_cards, pack_leaves
from textures import compress
from previews import preview

ROOT = pathlib.Path(__file__).resolve().parent.parent; REAL = "PACK" not in os.environ; PACK = ROOT / "build/pack" if REAL else pathlib.Path(os.environ["PACK"]).absolute()
DENSE = 125                              # light map texels per meter beyond which half as many are plenty


def garden(f, count):
    """The light for plants outdoors. They work out the shade of their own leaves, so their probes are baked without any plants. But a tree also stands in the shade of its neighbors: this is the share of the real light, softened over a few meters, and half of it, because the plant itself is in there too."""
    bare = np.fromfile(f, np.float32).reshape(*count[::-1], -1); full = np.fromfile(f.parent.with_name(f.parent.name.removesuffix("-open")) / f.name, np.float32).reshape(bare.shape)
    from scipy.ndimage import uniform_filter
    a, b = (uniform_filter(v[..., :3].mean(-1), (1, 3, 3), mode="nearest") for v in (full, bare)); return (bare * np.sqrt(np.clip(a / np.maximum(b, 1e-12), 0.04, 1))[..., None]).astype(np.float32).tobytes()


@njit(parallel=True, cache=True)
def gather(flat, near, w, cap):
    """The weighted average of the neighbors of every texel. One stray bright neighbor must not spread, so none counts for more than the middle one plus cap."""
    out = np.empty((len(near), 3), np.float32); n = near.shape[1]
    for t in prange(len(near)):
        v = np.empty(n, np.float32)
        for c in range(3):
            for k in range(n): v[k] = flat[near[t, k] if w[t, k] > 0.01 else near[t, 0], c]
            top = np.median(v) + cap; s = 0.0
            for k in range(n): s += w[t, k] * min(v[k], top)
            out[t, c] = s
    return out


@njit(parallel=True, cache=True)
def gather_alike(flat, todo, near, w, like, shade, much_):
    """The same, but only neighbors that are about as bright count. What differs because they lie in more or less shade is taken out first, see Smoother.shade."""
    out = np.empty((len(near), 3), np.float32)
    for t in prange(len(near)):
        i = todo[t]; mine = (flat[i, 0] + flat[i, 1] + flat[i, 2]) / 3; much = 0.25; a, b, c = flat[i, 0] * 0.25, flat[i, 1] * 0.25, flat[i, 2] * 0.25
        for k in range(near.shape[1]):
            if w[t, k] <= 0: continue
            j = near[t, k]; s = much_[t] * (shade[i] - shade[j]); q = w[t, k] * math.exp(-(((flat[j, 0] + flat[j, 1] + flat[j, 2]) / 3 + s - mine) / like[t, 0]) ** 2); much += q; a += q * (flat[j, 0] + s); b += q * (flat[j, 1] + s); c += q * (flat[j, 2] + s)
        out[t, 0], out[t, 1], out[t, 2] = a / much, b / much, c / much
    return out


class Smoother:
    """Cleans light maps along real surfaces.

    Trim and furniture edges are only a few texels wide, too narrow for the denoiser. Here each
    of those texels is averaged with others that are close by in the room and face the same way,
    whichever piece of the atlas they sit on. Then every piece is extended past its edges.
    """
    def __init__(self, folder, size, texel):
        pos, nor = (np.fromfile(folder / f"{k}.guide", np.float32).reshape(size, size, 3) for k in ("position", "normal"))
        hidden = np.fromfile(folder / "hidden.guide", np.uint8).reshape(size, size).astype(bool)      # texels buried in another object. Nothing else may take light from them
        nor = nor * 2 - 1; self.used = np.linalg.norm(nor, axis=-1) < 1.5; self.used &= np.abs(np.linalg.norm(nor, axis=-1) - 1) < 0.2
        depth = ndimage.distance_transform_edt(self.used); core = ndimage.maximum_filter(depth, 25)
        thin = self.used & (core < 12); rim = self.used & (depth < 2.5)
        todo = np.flatnonzero((thin | rim).ravel()); src = np.flatnonzero(self.used.ravel())
        P, N = pos.reshape(-1, 3), nor.reshape(-1, 3); r = texel * 3.2
        key = lambda i: np.hstack([P[i], N[i] * r * 1.6])                  # turning away counts as distance
        dist, near = cKDTree(key(src)).query(key(todo), k=28, distance_upper_bound=r * 2, workers=-1)
        w = np.where(np.isfinite(dist), np.exp(-(dist / r) ** 2 * 1.5), 0); near[near == len(src)] = 0
        # Only the same surface counts. Something just behind it, like the fins behind a heater's front, has light of its own.
        w *= np.exp(-(np.einsum("tkc,tc->tk", P[src[near]] - P[todo][:, None], N[todo]) / 0.004) ** 2)
        # Rim texels are often half buried in the wall behind them, so trust them less.
        w *= np.where(depth.ravel()[src][near] < 1.5, 0.15, 1) * np.where(hidden.ravel()[src][near], 1e-6, 1)
        self.todo, self.near, self.w = todo, src[near], (w / np.maximum(w.sum(1, keepdims=True), 1e-20)).astype(np.float32)
        # A second, wider look at every fourth texel takes out what is left of the noise. Only brightness that is nearly the same counts, so shadows keep their edges.
        some = np.sort(np.random.default_rng(3).choice(src, len(src) // 4, replace=False)); r = texel * 6.5; key2 = lambda i: np.hstack([P[i], N[i] * r])
        dist, near = cKDTree(key2(some)).query(key2(todo), k=40, distance_upper_bound=r * 2, workers=-1); w = np.where(np.isfinite(dist), np.exp(-(dist / r) ** 2 * 1.5), 0); near[near == len(some)] = 0
        w *= np.exp(-(np.einsum("tkc,tc->tk", P[some[near]] - P[todo][:, None], N[todo]) / 0.004) ** 2); w *= np.where(depth.ravel()[some][near] < 1.5, 0.3, 1) * np.where(hidden.ravel()[some][near], 1e-6, 1); self.wide, self.w2 = some[near], w.astype(np.float32); self.like = np.where(core.ravel()[todo] < 5, 0.5, 0.22)[:, None]      # the narrower, the noisier
        # Texels buried in another object take their light from the nearest open spot on the same surface.
        hidden &= self.used
        if folder.name.startswith("outside"): hidden |= self.used & self.behind(folder, size, key, P, N, texel)
        self.hid, open_ = np.flatnonzero(hidden.ravel()), np.flatnonzero((self.used & ~hidden).ravel())
        dist, near = cKDTree(key(open_)).query(key(self.hid), k=12, distance_upper_bound=max(texel * 5, 0.03), workers=-1)
        w = np.where(np.isfinite(dist), 1 / (dist + texel * 0.5) ** 2, 0); near[near == len(open_)] = 0
        w *= np.exp(-(np.einsum("tkc,tc->tk", P[open_[near]] - P[self.hid][:, None], N[self.hid]) / 0.006) ** 2) + 1e-12
        self.lone = w.sum(1) < 1e-6; self.hid_near, self.hid_w = open_[near], (w / np.maximum(w.sum(1, keepdims=True), 1e-9)).astype(np.float32)
        # The outermost texels of a piece often lie on its rounded edge, a millimeter wide, that looks into a dark gap. A texel is ten times as wide, so they show the light of the flat face beside them.
        far, at = ndimage.distance_transform_edt(depth < 1.9, return_indices=True); rim = np.flatnonzero((self.used & (depth < 1.9) & (far < 1.6)).ravel()); inner = np.ravel_multi_index(at.reshape(2, -1)[:, rim], self.used.shape)
        turned = (np.einsum("tc,tc->t", N[rim], N[inner]) < 0.97) & (np.linalg.norm(P[rim] - P[inner], axis=1) < texel * 3); self.edge, self.face = rim[turned], inner[turned]
        self.fill = ndimage.distance_transform_edt(~self.used, return_distances=False, return_indices=True)

        # How deep every spot lies in the shade of what is close to it, as a logarithm. A knob is hardly wider than a texel: averages would wash its shadow away or keep it, as luck has it.
        self.shade = np.zeros(size * size, np.float32)
        if not folder.name.startswith("outside"):                  # outdoors it is full of boards and shingles, which draw their own
            self.shade[:] = np.log(np.clip(np.fromfile(folder / "ao.guide", np.float32) / np.maximum(np.fromfile(folder / "share.guide", np.float32), 0.05), 0.2, 1)); self.shade[self.hid] = np.einsum("tk,tk->t", self.hid_w, self.shade[self.hid_near])
        near = self.shade[self.near]; self.usual = np.einsum("tk,tk->t", self.w, near); self.lean = (near - self.usual[:, None]) * self.w; self.spread = np.einsum("tk,tk->t", self.lean, near)

    def behind(self, folder, size, key, P, N, texel):
        """Texels of siding and shingles that reach under the board above. Nobody can see that spot, but one dark texel there shows as a dash on the wall.
        They are much darker than the surface around them, at every time of day."""
        days = [np.fromfile(f, np.float16).reshape(size, size, 3).astype(np.float32).mean(-1) for f in sorted(folder.glob("day-*.rgb16f")) if "+" not in f.stem and f.stat().st_size == size * size * 6]
        if not days: return np.zeros((size, size), bool)
        dark = np.all([v < 0.6 * ndimage.maximum_filter(np.where(self.used, v, 0), 5) for v in days], 0) & self.used; at = np.flatnonzero(dark); src = np.flatnonzero(self.used.ravel()); out = np.zeros(size * size, bool)
        dist, near = cKDTree(key(src)).query(key(at), k=40, distance_upper_bound=texel * 5, workers=-1); near[near == len(src)] = 0
        same = np.isfinite(dist) & (np.abs(np.einsum("tkc,tc->tk", P[src[near]] - P[at][:, None], N[at])) < 0.015); bad = np.ones(len(at), bool)
        for v in days: q = np.where(same, v.ravel()[src[near]], np.nan); bad &= v.ravel()[at] < 0.6 * np.nan_to_num(np.nanpercentile(q, 60, axis=1))
        out[at[bad]] = True
        # Siding tells exactly where: the last texel of a course, just below the next board. materials.ts draws the shade of that edge.
        laps = json.loads((ROOT / "materials/siding-vinyl-white/material.json").read_text())["laps"]; lean = laps["depth"] / math.hypot(laps["depth"], laps["pitch"]); tops = src[np.abs(N[src, 2] - lean) < 0.02]
        out[tops[(-(P[tops, 2] - laps["bottom"])) % laps["pitch"] < texel * 0.7]] = True; print(f"  {folder.name}: {bad.sum() / self.used.sum():.2%} behind other boards"); return out.reshape(size, size)

    def __call__(self, rgb):
        # Averages are taken on a log scale. Outdoors is a hundred times brighter than the crack
        # beside a door, and a plain average would let one bright texel light up the crack.
        tiny = max(float(rgb[self.used].mean()) * 1e-4, 1e-9); flat = np.log(np.maximum(rgb.reshape(-1, 3), 0) + tiny)
        flat[self.hid] = np.einsum("tk,tkc->tc", self.hid_w, flat[self.hid_near]); flat[self.hid[self.lone]] = np.log(tiny)
        # How much of that shade this light shows: little under a lamp that shines straight at it, nearly all of it in the light of the sky. Where there is too little to tell, most of it.
        much = np.clip((np.einsum("tk,tk->t", self.lean, flat.mean(1)[self.near]) + 0.9 * 0.01) / (self.spread + 0.01), 0, 1).astype(np.float32)
        flat[self.todo] = gather(flat, self.near, self.w, math.log(2.2)) + (much * (self.shade[self.todo] - self.usual))[:, None]
        for _ in range(2): flat[self.todo] = gather_alike(flat, self.todo, self.wide, self.w2, self.like, self.shade, much)
        flat[self.edge] = flat[self.face]
        return (np.exp(flat) - tiny).clip(0).reshape(rgb.shape)[tuple(self.fill)]


def half(rgb, used):
    """A light map at half the size. Only texels that lie on a surface count."""
    h, w, _ = rgb.shape; four = lambda a: a.reshape(h // 2, 2, w // 2, 2, -1).sum((1, 3)); n = four(used[..., None].astype(np.float32))
    return np.where(n > 0, four(rgb * used[..., None]) / np.maximum(n, 1), four(rgb) / 4).astype(np.float32), n[..., 0] > 0


def dimmed(src, cfg, shades):
    """How much of the daylight is left in every room with the shades of a room closed, in red, green, and blue. The browser uses it where there is no light for closed shades: at night, and while that is still loading."""
    for g in shades:
        for z, v in cfg["probes"].items():
            was, now = np.zeros(3), np.zeros(3)
            for t in cfg["times"]:                                   # the middle one of all probes: a few stand between the cloth and the glass, where it gets brighter
                a, b = (src / "probes" / z / f"day-{t}{x}.sh32f" for x in ("", f"+{g}"))
                if a.exists() and b.exists() and a.stat().st_size == b.stat().st_size == math.prod(v["count"]) * 108: a, b = (np.median(np.fromfile(f, np.float32).reshape(-1, 9, 3)[:, 0], 0) for f in (a, b)); was += a / a.sum(); now += b / a.sum()
            if was.sum(): cfg.setdefault("covers", {}).setdefault(g, {}).setdefault("left", {})[z] = [round(float(q), 4) for q in np.clip(now / was, 0, 1.2)]


def leave(cfg, chunk):
    """Takes one room out of the house."""
    c = cfg["chunks"].pop(chunk); gone = set(c["zones"])
    for a in c["atlases"]: del cfg["atlases"][a]
    for z in gone: cfg["zones"].pop(z, None); cfg["probes"].pop(z, None); cfg["see"].pop(z, None)
    for v in cfg["see"].values():
        for z in gone: v.pop(z, None)
    for k in ("switches", "seats", "opens", "water", "soaps", "baths", "tvs", "contacts", "movers"): cfg[k] = [q for q in cfg.get(k, []) if q["chunk"] != chunk]


def tight(data):
    """LZMA: an eighth smaller than gzip for shapes, which must arrive before anybody can walk. web/src/engine/lzma.ts unpacks it."""
    return b"LZM0" + len(data).to_bytes(4, "little") + lzma.compress(data, format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA1, "preset": 9 | lzma.PRESET_EXTREME, "lc": 0, "lp": 0, "pb": 0}])


def packed(path, data):
    """Packs a file with gzip. Its name does not say so, so that no server unpacks it on its own. files.ts does."""
    path.write_bytes(gzip.compress(data, 9, mtime=0))


def whole(path, data):
    """Writes beside the file and swaps it in, so an interrupted run never leaves half a file."""
    t = path.with_suffix(".part"); t.write_bytes(data); t.replace(path)


def main(scene):
    src, out = ROOT / "build" / scene, PACK / scene
    cfg = json.loads((src / "scene.json").read_text())
    names = [f"day-{t}" for t in cfg["times"]] + [f"lamp-{n}" for n in cfg["lamps"]]
    names += [f"{n}+open" for n in names] if cfg.get("door") else []; house = "chunks" in cfg
    stamp = lambda p: p.read_text() if p.exists() else ""
    shades = {e["cover"]["group"] for e in cfg.get("opens", []) if e.get("cover", {}).get("group")}
    if house:
        names += [f"day-{t}+{d}" for t in cfg["times"] for d in sorted({e.get("door", e["id"]) for e in cfg["opens"] if e.get("outdoors")} | shades)] + cfg.get("spills", [])
        for c in list(cfg["chunks"]):
            need = [a for a in cfg["chunks"][c]["atlases"] if any(stamp(src / "lightmaps" / a / f"day-{t}.stamp") != cfg["stamps"][a] for t in cfg["times"])]
            if need and "--old-light" not in sys.argv: print("LEFT OUT, bake it again:", c); leave(cfg, c)
    build = {a: cfg["stamps"][a] for a in cfg["atlases"]} if house else dict.fromkeys(cfg["atlases"], hashlib.sha1((src / "scene.glb").read_bytes()).hexdigest())
    old = [f"{a} {n}" for a in cfg["atlases"] for n in names if (src / "lightmaps" / a / f"{n}.rgb16f").exists()
           and stamp(src / "lightmaps" / a / f"{n}.stamp") != build[a]]
    unfit = set()
    if old and house and "--old-light" not in sys.argv:                   # one lamp that no longer fits is simply dark there
        for q in old:
            a, n = q.split(" "); unfit.add((a, n)); print("light left out:", q)
            if REAL: (src / "lightmaps" / a / f"{n}.rgb16f").unlink()
    elif old:
        print("WARNING: light baked for an earlier build:", ", ".join(old))
        if "--old-light" not in sys.argv:
            raise SystemExit("bake again, or pass --old-light for a quick look")
    # Everything is made in a folder beside the real one and put in its place at the end, so the page keeps working meanwhile, and a stopped run goes on where it was.
    place, out = out, out.with_name(f"{scene}.new"); out.mkdir(parents=True, exist_ok=True)
    for f in place.glob("*.light"):
        if not (out / f.name).exists(): os.link(f, out / f.name)
    kept = {f: f.stat().st_mtime for f in out.glob("*.light")}      # light that was not baked again is not encoded again
    closed = lambda atlas, f: out / f"{atlas}-{f.stem.partition('+')[0]}.light"      # the light with all doors closed, which the light with an open one is a small change of
    fresh = lambda f, made: made in kept and kept[made] > max(f.stat().st_mtime, *((ROOT / "pipeline" / n).stat().st_mtime for n in ("lightcodec.py", *(("change.py",) if "+" in f.stem else ()))))      # after changing Smoother or half, delete the .light files in build/pack
    for f in out.iterdir():
        if f not in kept: f.unlink()
    squeeze = ROOT / "web/tools/squeeze.mjs"; how = squeeze.read_bytes() + (ROOT / "web/src/engine/meshcodec.ts").read_bytes(); beds = ",".join(p for b in [*cfg.get("beds", []), *(e["cover"] for e in cfg.get("opens", []) if e.get("cover"))] for p in b["parts"]); unfolds = ",".join(p["object"] for o in cfg.get("opens", []) for p in o["parts"] if p["type"] == "unfold"); made = ROOT / "build/cache" / ("mesh" if REAL else f"mesh-{PACK.name}"); made.mkdir(parents=True, exist_ok=True)
    def geometry(q):                                              # rooms that did not change are not compressed again
        glb, name = q; keep = ",".join(filter(None, [beds, unfolds if name == "outside" else ""])); key = hashlib.sha1(b"lzma" + how + keep.encode() + glb.read_bytes()).hexdigest(); f = made / f"{name}-{key}.mesh"
        if not f.exists():
            part = out / f"{name}.part.glb"; side = part.with_suffix(".pieces"); subprocess.run(["node", squeeze, glb, part, *(["--yard"] if name == "outside" else []), *(["--keep", keep] if keep else [])], check=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL if house else None)
            for old in [*made.glob(f"{name}-{'?' * 40}.mesh"), *made.glob(f"{name}-{'?' * 40}.pieces")]: old.unlink()
            if side.exists(): side.replace(f.with_suffix(".pieces"))
            f.write_bytes(tight(part.read_bytes())); part.unlink()
        if REAL and house and f.with_suffix(".pieces").exists(): shutil.copy2(f.with_suffix(".pieces"), src / name / "pieces.json")      # which piece every point belongs to, for moving furniture. Visitors never get it
        shutil.copy2(f, out / f"{name}.mesh")                    # not named .gz, so that no server unpacks it on its own
    with ThreadPoolExecutor(3) as pool: list(pool.map(geometry, [(src / c / "room.glb", c) for c in cfg["chunks"]] if house else [(src / "scene.glb", "scene")]))
    tops = {}
    def top(f):
        if f not in tops: v = np.fromfile(f, np.float16)[::7].astype(np.float32); tops[f] = float(np.percentile(v, 99.9))
        return tops[f]
    brightest = lambda layer: max((top(p) for a in cfg["atlases"] if (p := src / "lightmaps" / a / f"{layer}.rgb16f").exists()), default=1)
    def usual(f):                                                 # how bright light has to be to need its full size
        day, plus, _ = f.stem.partition("+")
        if day.startswith("day-"): return top(f.with_name(f"{day}.rgb16f")) if plus else 0      # daylight always; what an open door adds, measured by the daylight of the same room
        return brightest(f.stem)
    grown = lambda m: ndimage.binary_dilation(m, iterations=2)
    index = {"atlases": {}, "probes": {}}
    for atlas, size in cfg["atlases"].items():
        jobs = []; index["atlases"][atlas] = {}
        texels = cfg["texels"] if house else json.loads((src / "atlases.json").read_text())
        smooth = changed = None
        dense = texels[atlas] > DENSE                                    # closets and fridges: finer than anybody can see
        for f in [p for n in names if (atlas, n) not in unfit and (p := src / "lightmaps" / atlas / f"{n}.rgb16f").exists() and p.stat().st_size == size * size * 6]:      # with --old-light, a map may still have the size of an earlier build
            made = out / f"{atlas}-{f.stem.replace('+', '-')}.light"; index["atlases"][atlas][f.stem] = made.name; base = closed(atlas, f) if "+" in f.stem and f.stem.startswith("day-") else None      # what a lamp throws out through a garage door stands alone
            if fresh(f, made) and (not base or base not in [j[0] for j in jobs] and kept.get(base, math.inf) <= kept[made]): continue
            smooth = smooth or Smoother(src / "lightmaps" / atlas, size, 1 / texels[atlas])
            weak = dense or "+shades-" not in f.stem and top(f) < 0.12 * usual(f)                     # a lamp seen from another room: soft and dim, so half the size is plenty
            jobs.append((made, f, weak, base))
        def press(j):                                                 # a few at a time: all the light of the house at once does not fit into memory
            made, f, weak, base = j; light = lambda f: smooth(np.fromfile(f, np.float16).reshape(size, size, 3).astype(np.float32)); rgb = light(f)
            if base:
                rgb, left = changed(rgb, light(f.with_name(f"{f.stem.partition('+')[0]}.rgb16f")), "+shades-" in f.stem)
                if left < 0.12: base = None; weak = True                    # blackout shades: what is left would drown in the steps of the bright light, so it stands alone. It is soft, and half the size is plenty
                rgb = rgb[tuple(smooth.fill)]
            rgb = rgb[::-1]                                             # top row first, like glTF
            rgb, used = half(rgb, smooth.used[::-1]) if weak else (rgb, smooth.used[::-1]); whole(made, encode(rgb, grown(used), lightcodec.DOOR if base else lightcodec.STEP, base=base.read_bytes() if base else None, day=f.stem.startswith("day-")))
        if any(j[3] for j in jobs): changed = change.Change(src / "lightmaps" / atlas, size, smooth.used)
        with ThreadPoolExecutor(3) as pool: list(pool.map(press, [j for j in jobs if not j[3]])); list(pool.map(press, [j for j in jobs if j[3]]))
    for vol in [v for v in cfg["probes"] if (src / "probes" / f"{v}-open").exists()]: cfg["probes"][f"{vol}-open"] = cfg["probes"][vol]      # outdoors, for plants, which work out their own shade
    for vol in cfg["probes"]:
        index["probes"][vol] = {}
        for f in [src / "probes" / vol / f"{n}.sh32f" for n in names]:
            if house and (not f.exists() or f.stat().st_size != math.prod(cfg["probes"][vol]["count"]) * 108): continue      # or it was baked for a grid of another size
            name = f"{vol}-{f.stem.replace('+', '-')}.sh"
            day, plus, what = f.stem.partition("+"); first = f.with_name(f"{day}.sh32f"); data = garden(f, cfg["probes"][vol]["count"]) if vol.endswith("-open") else f.read_bytes()
            if plus and day.startswith("day-") and first.exists() and first.stat().st_size == len(data): data = change.probes(np.frombuffer(data, np.float32), np.fromfile(first, np.float32), cfg["probes"][vol]["count"], what in shades).tobytes()
            (out / name).write_bytes(probes(data)); index["probes"][vol][f.stem] = name
    if shades: dimmed(src, cfg, shades)
    areas = {} if house else json.loads((src / "lamps.json").read_text())
    for k, v in areas.items():
        cfg["lamps"][k]["radiance"] = v
    cfg["baked"] = index
    if cfg.get("tv") or cfg.get("tvs"):                                                     # the screensaver. loop.mp4 comes from media/tv-loop/make.sh
        slides, tv = ROOT / "media/tv-slides", PACK / "tv"; tv.mkdir(parents=True, exist_ok=True)
        names = [p["file"] for p in json.loads((slides / "slides.json").read_text())["pictures"]]
        for n in names: shutil.copy2(slides / n, tv / n)
        (tv / "slides.json").write_text(json.dumps(names))
    for f in kept:
        if f.name not in {n for a in index["atlases"].values() for n in a.values()}: f.unlink()
    if (src / "lawn.json").exists():
        cfg["lawn"] = json.loads((src / "lawn.json").read_text()); packed(out / "lawn.f16", np.fromfile(src / "lawn.f32", np.float32).astype(np.float16).tobytes())
        cfg["lawn"]["grass"] = json.loads((ROOT / "plants/grass-lawn.json").read_text())
    if cfg.get("woods"):
        for w in cfg["woods"] if isinstance(cfg["woods"], list) else [cfg["woods"]]: pack_cards(w["set"], PACK / "plants" / w["set"])
    barks = set(); jobs = []; lut = PACK / "agx.lut"
    if lut.exists() and (raw := lut.read_bytes())[:2] != b"\x1f\x8b": packed(lut, raw)
    for pid in {p["plant"] for p in cfg.get("plants", [])}:
        d = PACK / "plants" / pid; grown = ROOT / "build/plants" / pid; pressed = grown / "pressed.bin"      # from against_walls.py: twigs that reached into the house are bent back
        jobs += [d, grown, pressed if house and pressed.exists() else grown / "plant.bin"]
    for f in (PACK / "plants").glob("*/plant.json"):         # the older scenes have plants of their own, which must be readable too
        if f.parent not in jobs and "arrays" in json.loads(f.read_text()) and (ROOT / "build/plants" / f.parent.name / "plant.bin").exists(): jobs += [f.parent, ROOT / "build/plants" / f.parent.name, ROOT / "build/plants" / f.parent.name / "plant.bin"]
    if jobs:
        subprocess.run(["node", ROOT / "web/tools/squeeze-plant.mjs", *jobs], check=True)
        def press_plant(d): whole(d / "plant.bin", tight((d / "plant.raw").read_bytes())); (d / "plant.raw").unlink()
        with ThreadPoolExecutor(4) as pool: list(pool.map(press_plant, jobs[::3]))
    for pid in {p["plant"] for p in cfg.get("plants", [])}:
        d = PACK / "plants" / pid
        if re.search(r'"(arborvitae|juniper|spruce-comb)-', (ROOT / "plants" / f"{pid}.json").read_text() if (ROOT / "plants" / f"{pid}.json").exists() else ""):
            (d / "plant.json").write_text(json.dumps({**json.loads((d / "plant.json").read_text()), "airy": True}))
        leaves = json.loads((d / "plant.json").read_text()).get("leafmap")
        if leaves: pack_leaves(leaves, PACK / "plants" / leaves)
        barks |= {json.loads((d / "plant.json").read_text()).get("wood", {}).get("material")} - {None}
    MADE = {"fruit-flesh-apple", "fruit-flesh-banana", "fruit-flesh-orange", "fabric-outdoor-beige", "food-bread", "food-popcorn", "food-fry", "food-pizza-cheese", "food-pizza-sauce", "food-ice-cherry", "food-ice-orange", "food-ice-lime"} if house else set()      # only on shapes that the web app makes itself
    used = MADE | barks | {t["sky"] for t in cfg["times"].values()} | ({m for c in cfg["chunks"].values() for m in c["materials"]} if house else set(json.loads((src / "materials.json").read_text()))) - {"plant-leaf"}

    def material(mid):
        d = PACK / "materials" / mid; d.mkdir(parents=True, exist_ok=True)
        f = ROOT / "materials" / mid / "material.json"      # paint-c6c2ba has no folder, see material_spec in bl/common.py
        spec = json.loads(f.read_text()) if f.exists() else {**json.loads((ROOT / "materials/paint-wall-gray/material.json").read_text()), "id": mid, "color": "#" + mid[6:]}
        if mid.startswith("sky-"):
            hdr = ROOT / "materials" / mid / "sky-nosun.hdr"
            if not (d / "sky.light").exists() or (d / "sky.light").stat().st_mtime < max(hdr.stat().st_mtime, (ROOT / "pipeline/lightcodec.py").stat().st_mtime):
                rgb = cv2.imread(str(hdr), cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32); whole(d / "sky.light", encode(rgb, step=lightcodec.SKY, floor=lightcodec.dark(rgb) - 4))
        else:
            spec["packed"] = compress(ROOT / "materials" / mid, spec, d); spec["small"] = [k for k in spec["packed"] if preview(d / f"{k}.ktx2")]
        for old in d.iterdir():
            if old.name not in ("material.json", "sky.light", *(f"{k}.ktx2" for k in spec.get("packed", [])), *(f"{k}-small.ktx2" for k in spec.get("small", []))):
                old.unlink()
        (d / "material.json").write_text(json.dumps({k: v for k, v in spec.items() if k not in ("source", "license", "authors", "resolution")}))

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(material, sorted(used)))
    cfg["materials"] = sorted(used)
    for other in PACK.glob("*/scene.json"):              # other scenes share this folder
        used |= set(json.loads(other.read_text()).get("materials", []))
    for old in (PACK / "materials").iterdir():
        if old.name not in used:
            shutil.rmtree(old)
    (out / "scene.json").write_text(json.dumps(cfg)); was = place.with_name(f"{scene}.old")
    if was.exists(): shutil.rmtree(was)
    if place.exists(): place.rename(was)
    out.rename(place); out = place
    if was.exists(): shutil.rmtree(was)
    print("packed", scene, f"{sum(f.stat().st_size for f in out.iterdir()) / 1e6:.1f} MB")


if __name__ == "__main__": main(sys.argv[1])
