#!/usr/bin/env python3
"""The third song of Block Party: Cioreh, by r3currsion, a friend of the owner, who said yes to using it here. It is not ours, and not free for others to use.
uv run -q -p 3.12 --with numpy --with scipy --with numba media/block-party/cioreh.py [--charts]        needs the whole song as build/music/cioreh.mp3

The song is five minutes long. This cuts it to two and a half at places where its notes fit, and finds the blocks by listening: where something new sounds in a sixteenth, and how high it is.
It is exactly 128 beats a minute from start to end, so its blocks lie on a grid like those of our own songs."""
import json, subprocess, sys
import numpy as np
from scipy.signal import stft
from make import LEAD, OUT, ROOT, charts
SR, BPM = 44100, 128; STEP = 15 / BPM; BAR = 16 * STEP; FIRST = 0.0245                      # where the first drum sits in the file
CUTS = [(40, 85), (98.5, 107.5), (148, 172.4)]; BLEND = [0.25, 0.004]                 # bars of the original, and how long the joints are, in bars: under the pads, and right on the drum
PARTS = [(0, "intro"), (10.75, "chorus"), (20, "verse"), (30.75, "chorus"), (39.5, "break"), (47, "build"), (54, "drop"), (64, "chorus"), (73.75, "outro")]
WANT = dict(intro=5, verse=6, chorus=8, drop=7, build=5, outro=3); WANT["break"] = 4           # blocks in a bar


def load():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / "build/music/cioreh.mp3"), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout; return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def cut(x):
    at = lambda bar: int(round((FIRST + bar * BAR) * SR)); early = int(.003 * SR); total = sum(b - a for a, b in CUTS); out = np.zeros((int((LEAD + total * BAR + .6) * SR), 2)); t = LEAD
    for i, (a, b) in enumerate(CUTS):
        fade = lambda k: max(8, int(BLEND[k] * BAR * SR)); lead = fade(i - 1) if i else early; tail = 0 if i < len(CUTS) - 1 else int(.5 * SR); p, q = at(a) - early, min(at(b) - early + tail, len(x)); start = int(round(t * SR)) - early
        # a joint lies before the beat, so the new part is all there when its first note sounds
        if i: p -= lead; start -= lead
        y = x[p:q].copy(); y[:lead] *= np.sin(np.linspace(0, np.pi / 2, lead))[:, None]
        if i < len(CUTS) - 1: n = fade(i); y[-n:] *= np.cos(np.linspace(0, np.pi / 2, n))[:, None]
        else: n = int(2.6 * BAR * SR); y[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.6
        out[start:start + len(y)] += y[:len(out) - start]; t += (b - a) * BAR
    return out, total


class Heard:
    """What charts() needs to know about a song, found in the sound."""
    def __init__(self, x, bars):
        self.step = STEP; self.tune = {}; self.blocks = []; hop = 256; f, _, Z = stft(x.mean(1), SR, nperseg=2048, noverlap=2048 - hop); A = np.abs(Z); L = np.log1p(3000 * A); N = int(bars * 16); fr = SR / hop; new = np.zeros((3, N))
        for k, (lo, hi) in enumerate(((180, 700), (700, 2800), (2800, 9000))):
            b = (f >= lo) & (f < hi); d = np.maximum(L[b][:, 3:] - L[b][:, :-3], 0).mean(0)          # louder than 17 ms ago
            for i in range(N): m = (LEAD + i * STEP) * fr; new[k, i] = d[max(0, int(m - 4)):int(m + 5)].max()
        near = lambda v: v / (np.convolve(v, np.ones(64) / 64, "same") + 1e-9); S = near(new[0]) * .8 + near(new[1]) * 1.2 + near(new[2]) * .5; same = S.copy()
        for g in (16, 32): same[g:] += S[:-g] * .35; same[:-g] += S[g:] * .35                         # what comes back in every bar counts more, so patterns can be learned
        S = same / same.mean() + np.tile([.55, 0, .12, 0, .35, 0, .12, 0, .45, 0, .12, 0, .35, 0, .15, 0], N // 16 + 1)[:N]
        note = 12 * np.log2(np.maximum(f, 20) / 440) + 69; use = (f > 250) & (f < 2600)
        for i in range(N): a = int((LEAD + i * STEP) * fr) + 3; p = (A[use][:, a:a + 12] ** 2).mean(1) * f[use] ** .6; self.tune[i] = int(round(note[use][np.argmax(p)]))
        name = lambda bar: [n for b, n in PARTS if b <= bar + 1e-6][-1]; picked = []
        for bar in range(int(np.ceil(bars))):
            want = WANT[name(bar + .5)]; got = []
            for i in sorted(range(bar * 16, min(N, bar * 16 + 16)), key=lambda i: -S[i]):
                if i < 12 or i > N - 40 or len(got) >= want: continue
                T = set(picked[-20:] + got) | {i}; row = i; n = 1
                while row - 1 in T: row -= 1
                while row + n in T: n += 1
                if n <= 3: got.append(i)                                                               # never more than three in a row
            picked += sorted(got)
        starts = {int(round(b * 16)) for b, n in PARTS if n in ("chorus", "drop")}; hand = "A"; last = -99
        for n, i in enumerate(picked):
            rise = self.tune[i] - self.tune[picked[n - 1]] if n else 0; again = i - last >= 4 and (rise > 2 and hand == "D" or rise < -2 and hand == "A") and i % 8; hand = hand if again else "D" if hand == "A" else "A"; last = i; gap = min([abs(i - j) for j in picked if j != i])
            both = i in starts or (i % 32 == 0 and gap >= 2 and name(i / 16) in ("chorus", "drop")); self.blocks.append((i // 16, i % 16, "AD" if both else hand))
        print(f"  {len(picked)} moments")


if __name__ == "__main__":
    x, bars = cut(load()); s = Heard(x, bars); info = {"title": "Cioreh", "by": "r3currsion", "bpm": BPM, "lead": LEAD, "bars": round(bars, 2), "seconds": round(len(x) / SR, 3), "parts": [[round(LEAD + b * BAR, 4), n] for b, n in PARTS], "charts": charts(s)}
    (OUT / "cioreh.json").write_text(json.dumps(info, separators=(",", ":")) + "\n"); print(f"  {len(x) / SR:.1f} s, {bars:.2f} bars")
    if "--charts" not in sys.argv:
        x *= .97 / max(.97, np.abs(x).max()); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "160k", str(OUT / "cioreh.mp3")], input=x.astype("<f4").tobytes(), check=True)
