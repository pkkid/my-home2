#!/usr/bin/env python3
"""Everything the piano in the living room needs, made from the song files: the pages in the book, who presses which key when with which finger, the recorded notes, and the hand.

    uv run --with lilypond --with mido --with numpy --with pillow media/piano/make.py [pages] [notes] [sound] [hand]

Without a word it makes everything. The results go into web/src/piano, where the site loads them only once somebody sits down to play. Sources and licenses are in media/piano/README.md.
sound needs the piano recordings once (see the README), hand needs build/piano/hand.npz from assets/hand-open/export_piano.py."""
import json, math, pathlib, random, subprocess, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; WORK, OUT = ROOT / "build/piano", ROOT / "web/src/piano"
WORK.mkdir(parents=True, exist_ok=True); (OUT / "pages").mkdir(parents=True, exist_ok=True); todo = set(sys.argv[1:]) or {"pages", "notes", "sound", "hand"}

# bpm: quarter notes per minute. bar: quarters per bar, up: quarters before the first full bar. phrase: bars that belong together. loud: (bar, how loud from 0 to 1), in between it changes evenly.
# pedal: quarters after which the pedal changes, or 0 for "with every new bass note", or a list of (from which quarter, pedal). also: more pedal changes, in quarters. turn: the quarter at which the leaf turns.
SONGS = [
    dict(id="gymnopedie", title="Gymnopédie No. 1", by="Satie", bpm=74, bar=3, up=0, phrase=4, loud=[(0, .36), (4, .46), (8, .40), (12, .44), (17, .52), (21, .40), (27, .50), (32, .54), (36, .42), (38, .30)], pedal=3, also=[]),
    dict(id="clair-de-lune", title="Clair de lune", by="Debussy", bpm=75, bar=4.5, up=0, phrase=4, loud=[(0, .34), (8, .38), (14, .38), (18, .43), (23, .51), (24, .45), (26, .26), (34, .34), (42, .28), (47, .18)], pedal=0, also=[], turn=117),
    dict(id="nocturne", title="Nocturne in E-flat", by="Chopin", bpm=64, bar=6, up=.5, phrase=4, loud=[(0, .48), (4, .46), (8, .46), (9, .36), (10, .62), (11, .50), (12, .52), (15, .44), (16, .26)], pedal=1.5, also=[]),
    dict(id="porch-light", title="Porch Light", by="", bpm=61, bar=4, up=0, phrase=4, loud=[(0, .30), (2, .42), (7, .46), (9, .38), (13, .50), (15, .56), (18, .44), (20, .50), (24, .40), (27, .22)], pedal=4, also=[34, 102 - 4]),
    dict(id="moth-at-the-window", title="Moth at the Window", by="", bpm=60, bar=3, up=0, phrase=4, loud=[(0, .24), (4, .36), (11, .30), (12, .40), (17, .48), (19, .36), (20, .46), (24, .60), (27, .36), (28, .33), (33, .26), (34, .20), (37, .14)], pedal=3, also=[]),
    dict(id="wasps-in-the-eaves", title="Wasps in the Eaves", by="", bpm=168, bar=3, up=0, phrase=8, loud=[(0, .36), (4, .37), (12, .40), (19, .45), (20, .34), (28, .38), (35, .47), (36, .28), (44, .32), (50, .42), (52, .35), (56, .49), (63, .49), (64, .39), (71, .52), (76, .49), (79, .54)], pedal=[(0, .5), (108, 3), (156, .5)], also=[]),
]
PITCH, FIRST_C = 0.0235, -26 * 0.0235 + 2 * 0.0235 - 7 * 0.0235; SHARP = {1: .02115, 3: .04935, 6: .09065, 8: .1175, 10: .14435}; WHITE = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}      # from assets/piano-upright-black/build.py


def key(midi):
    """Middle of a key in meters from the middle of the keyboard, and whether it is black."""
    octave, note = divmod(midi - 12, 12); c = FIRST_C + octave * 7 * PITCH
    return (c + SHARP[note], True) if note in SHARP else (c + (WHITE[note] + .5) * PITCH, False)


# ------------------------------------------------ pages and notes, engraved
def engrave():
    import lilypond
    for s in SONGS:
        r = subprocess.run([str(lilypond.executable()), "-s", "-dno-point-and-click", "--png", "-dresolution=300", "-danti-alias-factor=2", str(HERE / "songs" / f"{s['id']}.ly")], cwd=WORK, capture_output=True, text=True)
        if r.returncode or "warning" in r.stderr: print(s["id"], r.stderr[-1500:])


def pages():
    from PIL import Image
    paper = Image.open(ROOT / "materials/paper-sheet-music/color.jpg").convert("RGB"); w, h = paper.size; tone = np.median(np.asarray(paper.resize((64, 48))).reshape(-1, 3), 0)
    for s in SONGS:
        files = sorted(WORK.glob(f"{s['id']}-page*.png")); assert len(files) % 2 == 0, s["id"]
        for k, f in enumerate(files):
            ink = Image.open(f).convert("L").resize((1024, 1356), Image.LANCZOS); a = np.asarray(ink, float) / 255; rgb = np.clip(tone[None, None] * (a[..., None] ** 1.15 * .93 + .07), 0, 255).astype(np.uint8); Image.fromarray(rgb).save(OUT / "pages" / f"{s['id']}-{k + 1}.webp", quality=62, method=6)
        s["pages"] = len(files)


# ------------------------------------------------ played by a person
def read(s, hand):
    """(start, length, key) in quarters."""
    import mido
    m = mido.MidiFile(WORK / f"{s['id']}-{hand}.midi"); out = []
    for t in m.tracks:
        at, on = 0, {}
        for e in t:
            at += e.time
            if e.type == "note_on" and e.velocity: on.setdefault((e.channel, e.note), []).append(at)
            elif e.type in ("note_off", "note_on") and on.get((e.channel, e.note)): a = on[(e.channel, e.note)].pop(0); out.append((a / m.ticks_per_beat, (at - a) / m.ticks_per_beat, e.note))
    best = {}                                                   # the same key from two voices is one key
    for a, d, n in out: k = (round(a, 3), n); best[k] = max(best.get(k, 0), d)
    return sorted((a, d, n) for (a, n), d in best.items())


def clock(s, end):
    """Quarters to seconds: a little forward in the middle of a phrase, held back at its end, and slower and slower at the end of the piece."""
    q = np.arange(0, end + 8, .05); bar = (q - s["up"]) / s["bar"]; p = np.mod(bar / s["phrase"], 1); last = (end - s["up"]) / s["bar"]
    speed = 1 + .05 * np.sin(np.pi * np.clip(p, 0, 1)) - .10 * np.clip((p - .86) / .14, 0, 1) ** 2 - .32 * np.clip((bar - last + 2.2) / 2.2, 0, 1) ** 1.5
    if s["id"] == "nocturne": speed -= .17 * np.clip(1 - np.abs(bar - 11.75) / .5, 0, 1)                      # rall. before the theme comes back
    if s["id"] == "clair-de-lune": speed += .09 * np.clip((bar - 17) / 4, 0, 1) * (bar < 24) - .10 * np.clip(1 - np.abs(bar - 25.3) / 1.2, 0, 1)
    t = np.concatenate([[0], np.cumsum(.05 * 60 / s["bpm"] / speed)[:-1]]); return lambda x: float(np.interp(x, q, t))


REST = {1: -.052, 2: -.0245, 3: 0., 4: .0235, 5: .047}; GIVE = {1: .030, 2: .014, 3: .011, 4: .011, 5: .018}      # where the fingers of a right hand lie beside the middle one, and how easily each reaches further
LIMIT = {1: (-.088, -.005), 2: (-.045, -.006), 3: (-.016, .014), 4: (.012, .042), 5: (.034, .066)}; MIDDLE = np.arange(-.09, .0901, .001)      # how far each can be from there at all
from itertools import combinations


def fingers(events):
    """Which finger takes which key: the way through the piece that stretches and jumps the least. events: [(time, [x], [black])] for a right hand. Returns the fingers and where the middle finger is."""
    options = []
    for t, xs, black in events:
        o = []
        for f in combinations(range(1, 6), len(xs)):
            mid = (min(xs) + max(xs)) / 2 + MIDDLE; bad = sum((((x - mid) - REST[i]) / GIVE[i]) ** 2 * .5 + (np.maximum(0, np.maximum(LIMIT[i][0] - (x - mid), (x - mid) - LIMIT[i][1])) / .004) ** 2 for i, x in zip(f, xs)); m = int(np.argmin(bad)); h = float(mid[m]); cost = float(bad[m]) + sum(b and (.9 if i == 1 else .35 if i == 5 else 0) for i, b in zip(f, black))
            if len(xs) == 1: cost += {1: .5, 2: 0, 3: 0, 4: .15, 5: .4}[f[0]]
            o.append((f, h, cost))
        options.append(o)
    best = [c for *_, c in options[0]]; back = []
    for k in range(1, len(events)):
        dt = events[k][0] - events[k - 1][0]; now, frm = [], []
        for f, h, c in options[k]:
            costs = []
            for (g, i, _), b in zip(options[k - 1], best):
                move = abs(h - i) / .022 / (1 + 1.6 * dt); again = sum(4 / (1 + 6 * dt) for a, x in zip(f, events[k][1]) for e, y in zip(g, events[k - 1][1]) if a == e and abs(x - y) > .004); costs.append(b + move + again)
            j = int(np.argmin(costs)); now.append(costs[j] + c); frm.append(j)
        best = now; back.append(frm)
    j = int(np.argmin(best)); way = [j]
    for frm in reversed(back): j = frm[j]; way.append(j)
    return [options[k][j][:2] for k, j in enumerate(reversed(way))]


def perform(s):
    dice = random.Random(s["id"]); hands = [read(s, "left"), read(s, "right")]; both = {(round(a, 2), n) for a, _, n in hands[0]}; hands[1] = [v for v in hands[1] if (round(v[0], 2), v[2]) not in both]; end = max(a + d for h in hands for a, d, _ in h); T = clock(s, end); level = lambda q: float(np.interp((q - s["up"]) / s["bar"], *zip(*s["loud"])))
    if isinstance(s["pedal"], list): change = [q for (a, step), (b, _) in zip(s["pedal"], [*s["pedal"][1:], (end + 4, 0)]) for q in np.arange(a, b, step).tolist()]
    elif s["pedal"]: change = [s["up"] + k * s["pedal"] for k in range(int(end / s["pedal"]) + 2)]
    else:                                                       # with every new bass note on a beat
        change, bass = [0], 200
        for a in sorted({a for a, *_ in hands[0]}):
            low = min(n for b, _, n in hands[0] if b == a)
            if abs(a / 1.5 - round(a / 1.5)) < .01 and (low <= bass + 4 or a - change[-1] >= 4.4): change.append(a); bass = low
    change = sorted({*change, *s["also"], end + 4}); notes, tracks, far, lost = [], [], 0, 0
    for side, part in enumerate(hands):
        groups = {}
        for a, d, n in part: groups.setdefault(round(a, 2), []).append((a, d, n))
        sign = 1 if side else -1; events = []; mine = []
        for g in sorted(groups):
            G = sorted(groups[g], key=lambda v: sign * v[2])
            while len(G) > 5 or abs(key(G[0][2])[0] - key(G[-1][2])[0]) > .26:                      # more than a hand can hold: the inner notes sound all the same
                gone = G.pop(len(G) // 2 if len(G) > 5 else 0); lost += 1; mine.append([gone, 0, None])
            events.append((T(g), [sign * key(n)[0] for *_, n in G], [key(n)[1] for *_, n in G])); mine += [[v, k, len(events) - 1] for k, v in enumerate(G)]
        way = fingers(events); tracks.append([])
        for (t, xs, black), (f, h) in zip(events, way): tracks[-1].append([round(t * 1000), round(sign * h * 1e4), 430 if any(b and i == 1 for b, i in zip(black, f)) else max(180 if xs[-1] - xs[0] > .13 else 0, round(100 * np.mean(black)))])      # with the thumb on a black key, or a wide chord, the whole hand goes further in
        top = {g: max(n for *_, n in groups[g]) for g in groups}
        for (a, d, n), k, e in mine:
            g = round(a, 2); L = level(a); tune = side and n == top[g]; low = not side and n == min(v[2] for v in groups[g]) and d >= 1.4; roll = 0.011 * (k if len(groups[g]) > 2 else 0)
            v = L * (1.16 if tune else .92 if low else .66 if not side else .70) + dice.uniform(-.025, .025); t = T(a) + (.012 if tune else 0) + roll + dice.uniform(-.006, .006); up = T(a + d); off = max(up, T(next(c for c in change if c > a + .02)) + .06)
            notes.append(dict(t=max(0, t), up=up, off=off, n=n, v=v, side=side, f=way[e][0][k] if e is not None else 0, h=way[e][1] * sign if e is not None else 0, e=e))
        # The pedal holds the sound, so a finger may leave its key as soon as the hand has to go on.
        def leaves(e):                                              # when the hand sets off to the chord e, as along() in pianist.ts has it
            (a, i, _), (b, h, _) = tracks[-1][e - 1], tracks[-1][e]; gap = (b - a) / 1000; return b / 1000 - .9 * min(gap * .85, .10 + abs(h - i) / 1e4)
        own = [q for q in notes if q["side"] == side and q["f"]]; own.sort(key=lambda q: q["t"])
        for i, q in enumerate(own):
            x = key(q["n"])[0]
            for r in own[i + 1:]:
                if r["t"] > q["up"] + .05: break
                if r["t"] - q["t"] < .03: continue
                reach = sign * (x - r["h"]) - REST[q["f"]]
                if r["f"] == q["f"] or abs(reach) > 1.8 * GIVE[q["f"]]: q["up"] = max(q["t"] + .07, min(q["up"], r["t"] - .06, leaves(r["e"]) + .02)); break
            q["up"] = max(q["t"] + .07, q["up"] - .02); far += abs(sign * (x - q["h"]) - REST[q["f"]]) > 3 * GIVE[q["f"]]
    # The same key cannot go down again before it came up
    for n in {q["n"] for q in notes}:
        l = sorted((q for q in notes if q["n"] == n), key=lambda q: q["t"])
        for a, b in zip(l, l[1:]): a["up"] = max(a["t"] + .04, min(a["up"], b["t"] - .05)); a["off"] = min(a["off"], b["t"] + .02)
    notes.sort(key=lambda q: q["t"]); length = T(end) + 1.6; print(f"  {s['id']}: {len(notes)} notes, {length:.0f} s, {far} long reaches, {lost} more than a hand holds, loudest {max(q['v'] for q in notes):.2f}")
    ms = lambda x: round(x * 1000); out = dict(id=s["id"], title=s["title"], by=s["by"], pages=s.get("pages") or len(list((OUT / "pages").glob(f"{s['id']}-*.webp"))), length=round(length, 2), hands=tracks, notes=[v for q in notes for v in (ms(q["t"]), ms(q["up"] - q["t"]), ms(q["off"] - q["t"]), q["n"], round(min(1, q["v"]) * 100), q["side"] * 8 + q["f"])])
    if "turn" in s: out["turn"] = round(T(s["turn"]) - .5, 2)
    return out


# ------------------------------------------------ recorded notes, and the hand
def sour(x, k, sr=44100):
    """How many cents a recorded key is away from its pitch, measured at its first two partials."""
    y = x[int(.2 * sr):int(3 * sr)]; n = 2 ** 20; X = np.abs(np.fft.rfft(y * np.hanning(len(y)), n)); f = 440 * 2 ** ((k - 69) / 12); out = []
    for h in (1, 2): lo, hi = (int(f * h * q * n / sr) for q in (.955, 1.047)); m = lo + int(np.argmax(X[lo:hi])); out.append((X[m], 1200 * np.log2(m * sr / n / f / h)))
    return sum(a * c for a, c in out) / sum(a for a, _ in out)


def sound(songs):
    """Every third key of the soft layer, as short mp3 files one after another. Notes ring only as long as the songs need.
    The old piano is out of tune in the bass, by up to half a semitone, so every key is tuned here, a little wide at both ends like a real piano. Its two microphones partly cancel each other when mixed, so only the left one is used, as loud as both."""
    src = next((WORK / "upright").rglob("samples")); used = [n for s in songs for n in s["notes"][3::6]]; names = "C C# D D# E F F# G G# A A# B".split(); have = {(int(p.stem[-3]) + 1) * 12 + names.index(p.stem[:-3]): p for p in src.glob("*vL.flac")}
    near = sorted({min(have, key=lambda k: abs(k - n)) for n in used}); blob, index, sr = b"", [], 44100
    for k in near:
        both = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", have[k], "-f", "f32le", "-ar", str(sr), "-"], check=True, capture_output=True).stdout, "<f4").reshape(-1, 2); x = both[:, 0].astype(float); one = slice(0, sr)
        x *= np.sqrt((both[one] ** 2).mean() / (x[one] ** 2).mean()); off = sour(x, k) - float(np.interp(k, [27, 60, 93], [-8, 0, 6])); at = np.arange(0, len(x) - 1, 2 ** (-off / 1200))
        x = np.interp(at * 8, np.arange(len(x) * 8), np.fft.irfft(np.fft.rfft(x, m := len(x) * 2) * 8, m * 8)[:len(x) * 8])                      # eight times finer first, so that tuning adds no noise
        x = x[max(0, int(np.argmax(np.abs(x) > .003)) - 48):]; long = 7.5 if k < 48 else 6 if k < 66 else 4.5 if k < 84 else 3; x = x[:int(long * sr)]; t = np.arange(len(x)) / sr; end = min(long, len(x) / sr); x *= np.clip((end - t) / (end * .45), 0, 1)
        f = WORK / f"note-{k}.mp3"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-b:a", "128k", "-write_xing", "0", "-id3v2_version", "0", f], input=(x * .83).astype("<f4").tobytes(), check=True)
        d = f.read_bytes(); index.append([k, len(blob), len(d)]); blob += d; print(f"    key {k}: tuned by {-off:+.0f} cents, loudest {np.abs(x).max() * .83:.2f}")
    (OUT / "notes.bin").write_bytes(blob); print(f"  {len(near)} recorded notes, {len(blob) / 1e6:.2f} MB, keys {min(used)} to {max(used)}"); return index


def hand():
    """hand.bin: a line of JSON, then for every part places (3 x int16, in 1/50 mm), normals and nothing (4 x int8), texture coordinates (2 x float32), bones (4 x uint8), weights (4 x uint8), and triangles (uint16)."""
    d = np.load(WORK / "hand.npz"); head, blob = dict(joints=np.round(d["joints"], 5).tolist(), frames=np.round(d["frames"], 4).tolist(), parts=[]), b""
    for name, mat in (("skin", "skin-hand"), ("nails", "nail-hand"), ("sleeve", "knit-sleeve-gray")):
        v, t, b, w = (d[f"{name}_{k}"] for k in "vtbw"); w = np.round(w * 255).astype(int); w[:, 0] += 255 - w.sum(1); n = np.round(v[:, 3:6] / np.linalg.norm(v[:, 3:6], axis=1, keepdims=True) * 127)
        head["parts"].append(dict(material=mat, points=len(v), corners=t.size))
        blob += np.round(v[:, :3] * 5e4).astype("<i2").tobytes() + b"\0" * (len(v) * 6 % 4) + np.c_[n, np.zeros(len(v))].astype("i1").tobytes() + v[:, 6:8].astype("<f4").tobytes() + b.astype("u1").tobytes() + w.astype("u1").tobytes() + t.astype("<u2").tobytes() + b"\0" * (t.size * 2 % 4)
    text = json.dumps(head, separators=(",", ":")).encode(); text += b" " * (-(len(text) + 1) % 4) + b"\n"; (OUT / "hand.bin").write_bytes(text + blob); print(f"  hand {len(text + blob) / 1e3:.0f} KB")


old = json.loads((OUT / "songs.json").read_text()) if (OUT / "songs.json").exists() else {}
if todo & {"pages", "notes"}: engrave()
if "pages" in todo: pages()
songs = [perform(s) for s in SONGS] if "notes" in todo else old["songs"]
index = sound(songs) if "sound" in todo else old["recorded"]
if "hand" in todo: hand()
(OUT / "songs.json").write_text(json.dumps(dict(recorded=index, songs=songs), separators=(",", ":"), ensure_ascii=False) + "\n")
print({p.name: p.stat().st_size for p in sorted(OUT.rglob("*")) if p.is_file()})
