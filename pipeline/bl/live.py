"""New light for furniture that moved, in seconds instead of a full bake.

    pipeline/run.sh house bake --live --rooms office        waits for lines like {"first": ["day-day"]} on its input, or {"finish": true}. web/tools/furniture-plugin.mjs starts it
    pipeline/run.sh quick office                            does all lights of one room once, after its layout file changed

Most light in a room stays the same when a sofa moves. So the good light is kept, and two rough bakes, from before and after the move,
say how much brighter or darker every spot becomes. They use the same random numbers, so their noise cancels out wherever nothing changed.

Everything is compared with the room as it was built: "placed" in room.json against the layout file. The light maps keep their layout, so nothing has to be
built again. Results go to build/house/live/<atlas>/. room.py takes them over when the room is built, and a later `bake --resume` replaces them with the good ones.
"""
import hashlib, json, math, os, pathlib, queue, shutil, sys, threading, time
import bpy, numpy as np
from mathutils import Matrix, Vector
from .common import ROOT
from .oidn import denoise

SAMPLES = 64
BASE = pathlib.Path(os.environ.get("FURNITURE_ROOT", ROOT))      # furniture-test.mjs works in a copy
LAYOUT = BASE / "house/layout"


def placed(rooms):
    """Where every piece of these rooms is, by the layout files: [x, y, z, degrees]. What stands inside another piece goes along with it."""
    out, inside = {}, {}
    for r in rooms:
        f = LAYOUT / f"{r}.json"
        if not f.exists(): continue
        d = json.loads(f.read_text())
        for i in d.get("items", []): out[i["id"]] = [*i["position"], i.get("rotation", 0)]
        for a in d.get("art", []) or []: out[a["id"]] = [*a["center"], 0]
        for e in d.get("inside", []) or []: inside[e["id"]] = e["in"]
    for l in json.loads((BASE / "house/lights.json").read_text())["lights"]:
        if l["room"] in rooms and "mount" in l and "asset" in l: out[l["id"]] = [*l["mount"], l.get("rotation", 0)]
    for k, v in inside.items():
        while v in inside: v = inside[v]
        if v in out and k not in out: out[k] = out[v]
    return out


def way(a, b):
    """The move from one place to another, as a matrix in house axes."""
    return Matrix.Translation(b[:3]) @ Matrix.Rotation(math.radians(b[3] - a[3]), 4, "Z") @ Matrix.Translation([-v for v in a[:3]])


def moves(built, rooms):
    now = placed(rooms); return {k: (built[k], now[k]) for k in sorted(built.keys() & now.keys()) if max(abs(a - b) for a, b in zip(built[k], now[k])) > 1e-4}


def key(m): return hashlib.sha1(json.dumps(m, sort_keys=True).encode()).hexdigest()[:12]


PIECES = {}
def mark(cfg):
    """Remembers which piece every point belongs to, before all of them are joined. room.py has joined many already: see tidy() in bl/house.py."""
    ids, joined = {}, []
    for o in list(bpy.data.objects):
        if o.type != "MESH": continue
        if o.get("pieces"):
            if o.data.users > 1: o.data = o.data.copy()
            here = np.array([0, *[ids.setdefault(n, len(ids) + 1) for n in o["pieces"].split(" ")]], np.int32); at = np.empty(len(o.data.vertices), np.float32); o.data.attributes["_PIECE"].data.foreach_get("value", at)
            a = o.data.attributes.new("piece", "INT", "POINT"); a.data.foreach_set("value", here[np.round(at).astype(int)])
            if o.get("atlas") not in cfg["atlases"]: joined.append(o)
            continue
        if "/" not in o.name: continue
        item = o.name.split("/")[0]
        if o.get("atlas") in cfg["atlases"]:
            if o.data.users > 1: o.data = o.data.copy()
            a = o.data.attributes.new("piece", "INT", "POINT"); a.data.foreach_set("value", [ids.setdefault(item, len(ids) + 1)] * len(o.data.vertices))
        elif not o.parent or o.parent.name.split("/")[0] != item: PIECES.setdefault(item, []).append(o)
    PIECES["#"] = ids; PIECES["+"] = joined


class Room:
    def __init__(self, g):
        self.g, self.cfg = g, g["cfg"]; self.ids = PIECES.pop("#", {}); joined = PIECES.pop("+", []); self.loose = {k: [(o, o.matrix_world.copy()) for o in v] for k, v in PIECES.items()}; self.rest = {}
        for a, o in [*((a, o) for a, (o,) in g["atlas_objs"].items()), *((o.name, o) for o in joined)]:
            n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); who = np.zeros(n, np.int32)
            if "piece" in o.data.attributes: o.data.attributes["piece"].data.foreach_get("value", who)
            self.rest[a] = (o, v.reshape(-1, 3), who, np.array(o.matrix_world, np.float64))
        self.state = None; self.pose_of = None

    def arrange(self, m, atlas, opened):
        """Puts every piece where it belongs, and the doors for this light."""
        g = self.g; inside = bool(g["inner"](atlas)); want = (key(m), inside, opened, g["ajar"])
        if self.pose_of == want: return
        for obs in self.loose.values():
            for o, w in obs: o.matrix_world = w
        g["pose"](self.cfg, lambda e: g["arrange"](e, inside, opened))
        for k, (a, b) in m.items():
            for o, _ in self.loose.get(k, []): o.matrix_world = way(a, b) @ o.matrix_world
        if self.state != want[0]:
            for o, v, who, w in self.rest.values():
                p = v.copy(); back = np.linalg.inv(w)
                for k, (a, b) in m.items():
                    q = who == self.ids.get(k, -1)
                    if q.any(): t = back @ np.array(way(a, b), np.float64) @ w; p[q] = v[q] @ t[:3, :3].T + t[:3, 3]
                o.data.vertices.foreach_set("co", p.ravel().astype(np.float32)); o.data.update()
            self.state = want[0]
        bpy.context.view_layer.update(); self.pose_of = want

    def bake(self, layer, atlas, m):
        g, L = self.g, self.g["L"]; base, _, opened = layer.partition("+"); kind, _, name = base.partition("-"); lamps = self.cfg["lamps"]
        g["ajar"] = lamps[name].get("inside", "") if kind == "lamp" else ""; self.arrange(m, atlas, opened)
        L.off(); k = 1 / self.cfg["times"][name]["scale"] if kind == "day" else 100.0
        if kind == "day": L.sky(name, k); L.sunlight(name, k, bounced=True)      # both at once saves half the time
        else: L.lamp(name, k)
        # Rare, very bright paths leave spots. Both bakes leave them out.
        was = self.good(layer, atlas); bpy.context.scene.cycles.sample_clamp_indirect = 0 if was is None else max(300 * k / math.pi * float(np.median(was[::7, ::7].mean(-1)[was[::7, ::7].mean(-1) > 0])), 1e-6)
        bpy.context.scene.cycles.samples = SAMPLES; g["run_bake"](g["atlas_objs"][atlas], {"DIRECT", "INDIRECT"}, use_clear=True)
        return g["refill"](g["read"](g["images"][atlas])[..., :3] / k * math.pi, atlas)

    def before(self, layer, atlas):
        """The rough light of the room as it was built. Made once, then kept."""
        d = self.g["OUT"] / "rough" / atlas; f = d / f"{layer}-{self.g['stamp_of'](atlas)[:12]}-{SAMPLES}{self.g['METHOD']}.rgb16f"; size = self.cfg["atlases"][atlas]
        if f.exists(): return np.fromfile(f, np.float16).reshape(size, size, 3).astype(np.float32)
        r = self.bake(layer, atlas, {}); d.mkdir(parents=True, exist_ok=True)
        for old in d.glob(f"{layer}-{'?' * 12}-*.rgb16f"): old.unlink()
        r.astype(np.float16).tofile(f); return r

    def good(self, layer, atlas):
        f = self.g["OUT"] / "lightmaps" / atlas / f"{layer}.rgb16f"; size = self.cfg["atlases"][atlas]; stamp = f.with_suffix(".stamp")
        return np.fromfile(f, np.float16).reshape(size, size, 3).astype(np.float32) if f.exists() and f.stat().st_size == size * size * 6 and stamp.exists() and stamp.read_text() == self.g["stamp_of"](atlas) else None

    def light(self, layer, atlas, m):
        """The good light times how much the rough light changed. A plain difference would carry the grain of the rough bakes over as spots on the walls."""
        aux = self.g["aux"][atlas]; was = self.good(layer, atlas); a, b = self.before(layer, atlas), self.bake(layer, atlas, m); peak = max(np.percentile(b, 99.9), 1e-12); clean = lambda x: denoise(np.maximum(x, 0) / peak, aux) * peak
        new = clean(b)
        if was is None: return new
        used = (np.linalg.norm(aux[1], axis=-1) < 1.2).astype(np.float32); share = {r: self.g["blur"](used, r) + 1e-3 for r in (4, 8, 24)}; soft = lambda x, r: self.g["blur"](x * used, r) / share[r]
        fresh = new; old, new = clean(a).mean(-1), new.mean(-1); e = 0.1 * soft(old + new, 8) / 2 + 0.01 * np.median(old[used > 0]) + 1e-12; k = np.log(np.clip((new + e) / (old + e), 0.03, 30))
        # Only where a whole patch gets brighter or darker. Grain goes both ways.
        far = np.abs(soft(k, 4)); real = np.clip((far - 0.04) / 0.11, 0, 1) * np.clip((far / np.maximum(soft(np.abs(k), 4), 1e-6) - 0.4) / 0.4, 0, 1); real = np.clip(self.g["blur"](real.astype(np.float32), 4) * 4, 0, 1)
        # In a deep old shadow there is nothing to multiply. Such spots take the new light itself, as bright as the good light around them would have it.
        calm = (1 - np.clip(far / 0.1, 0, 1)) + 1e-3; fit = np.clip(soft(was.mean(-1) * calm, 24) / np.maximum(soft(old * calm, 24), 1e-12), 0.6, 1.8); much = np.clip((soft(np.abs(k) * real, 4) - 0.2) / 0.35, 0, 1)[..., None]
        return much * fresh * fit[..., None] + (1 - much) * was * np.exp(k * real)[..., None]


def say(**k): print("LIVE " + json.dumps(k), flush=True)


def run(g):
    cfg, room = g["cfg"], Room(g); mine = sorted(g["mine"]); rooms = [r for c in mine for r in (*cfg["chunks"][c]["rooms"], *cfg["chunks"][c]["closets"])]; built = {k: v for k, v in cfg.get("placed", {}).items()}
    asked = queue.Queue(); batch = "--batch" in sys.argv; hear = lambda q: (q.get("first", first), batch or bool(q.get("finish")))
    if not batch: threading.Thread(target=lambda: [asked.put(l) for l in sys.stdin] and None or asked.put(None), daemon=True).start()
    layers = list(g["layers"]); first = []; done = {}; out = BASE / "build/house/live"
    say(ready=mine, atlases=sorted(cfg["atlases"], key=lambda a: bool(g["inner"](a))))
    while True:
        try:
            while True:
                q = asked.get_nowait()
                if q is None: return
                first, batch = hear(json.loads(q))
        except queue.Empty: pass
        m = moves(built, rooms); k = key(m); jobs = [(l, a) for a in sorted(cfg["atlases"], key=lambda a: bool(g["inner"](a))) for l in layers if g["reach"](l, a) and (g["OUT"] / "lightmaps" / a / f"{l}.rgb16f").exists()]
        if not m:                                                  # everything is back where it was, and so is its light
            for a in cfg["atlases"]:
                if (out / a).exists(): shutil.rmtree(out / a); say(back=a)
            for j in [j for j in done if done[j] != k]: del done[j]
        jobs.sort(key=lambda j: (bool(g["inner"](j[1])), j[0] not in first, "+" in j[0]))
        todo = [j for j in jobs if done.get(j) != k] if m else [j for j in jobs if done.get(j) != k and not (g["OUT"] / "rough" / j[1] / f"{j[0]}-{g['stamp_of'](j[1])[:12]}-{SAMPLES}.rgb16f").exists()]
        if not todo or (batch and not m and "--batch" not in sys.argv):      # nothing left to do, or only light to prepare for a move that will not come
            if batch: break
            try: q = asked.get(timeout=1.0)
            except queue.Empty: continue
            if q is None: return
            first, batch = hear(json.loads(q)); continue
        layer, atlas = todo[0]; t = time.time()
        if not m: room.before(layer, atlas); done[layer, atlas] = k; say(warm=layer, atlas=atlas, seconds=round(time.time() - t, 1), left=len(todo) - 1, first=sum(j[0] in first and not g["inner"](j[1]) for j in todo) - (layer in first)); continue
        rgb = room.light(layer, atlas, m)
        if not np.isfinite(rgb).all(): raise SystemExit(f"bad light: {layer} {atlas}")
        d = out / atlas; d.mkdir(parents=True, exist_ok=True); f = d / f"{layer}.rgb16f"; f.with_suffix(".key").unlink(missing_ok=True); part = f.with_suffix(".part"); rgb.astype(np.float16).tofile(part); part.replace(f); f.with_suffix(".key").write_text(f"{g['stamp_of'](atlas)} {k}")
        done[layer, atlas] = k; say(layer=layer, atlas=atlas, key=k, seconds=round(time.time() - t, 1), left=len(todo) - 1, first=sum(j[0] in first and not g["inner"](j[1]) for j in todo) - (layer in first and not g["inner"](atlas)))
