#!/usr/bin/env python3
"""The two songs of Block Party and what there is to slice in them.
uv run -q -p 3.12 --with numpy --with scipy --with numba media/block-party/make.py [song ...] [--charts]

Writes web/src/vr/songs/<song>.mp3 and <song>.json. Notes and blocks are written side by side here, in steps of a sixteenth, so they always fit together. --charts leaves the sound alone.
A bar of blocks has 16 signs: W A S D a block, x left and right, q up and left, e down and right, . nothing. There is never one with W and S together, because one finger does both."""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from synth import *
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "web/src/vr/songs"; LEAD = 0.25      # silence before the first beat, in seconds
FLIP = {"W": "S", "S": "W", "A": "D", "D": "A"}; BOTH = {"x": "AD", "q": "AW", "e": "SD"}; WEIGHT = [6, 1, 2, 1, 4, 1, 3, 1, 5, 1, 2, 1, 4, 1, 3, 1]


class Song:
    def __init__(self, name, title, bpm, bars, tail=3.0): self.name, self.title, self.bpm, self.bars = name, title, bpm, bars; self.step = 15 / bpm; self.long = LEAD + bars * 16 * self.step + tail; self.mix = Mix(self.long); self.kicks = []; self.parts = []; self.blocks = []; self.tune = {}; self.lift = 0
    def at(self, bar, step=0): return LEAD + (bar * 16 + step) * self.step
    def part(self, bar, name): self.parts.append([round(self.at(bar), 4), name])
    def line(self, bus, bar, notes, make, gain=1.0, up=0, short=0.92):
        """notes: (step, pitch, steps long)."""
        if bus in ("lead", "lead2"):
            for q, m, _ in notes: self.tune.setdefault(round(bar * 16 + q), m + up)
        for s, m, l in notes: self.mix.put(bus, self.at(bar, s), make(m + up + self.lift, l * self.step * short), gain)
    def hit(self, bus, bar, steps, sound, gain=1.0):
        for s in steps: self.mix.put(bus, self.at(bar, s), sound, gain)
    def kick(self, bar, steps=(0, 4, 8, 12), gain=1.0, sound=None):
        for s in steps: self.kicks.append(self.at(bar, s)); self.mix.put("kick", self.at(bar, s), KICK if sound is None else sound, gain)
    def chart(self, bar, *rows):
        for i, r in enumerate(rows):
            assert len(r) == 16, (self.name, bar + i, r)
            for s, c in enumerate(r):
                if c != ".": self.blocks.append((bar + i, s, BOTH.get(c, c)))


KICK = kick()
def grid(text): return [i for i, c in enumerate(text) if c != "."]


# ------------------------------------------------ Block Party: house, 126 beats a minute, A major

def block_party():
    s = Song("block-party", "Block Party", 126, 64)
    F, D, A, E, C, B = [54, 61, 66, 69, 73], [50, 62, 66, 69, 76], [57, 61, 64, 69, 73], [52, 59, 64, 68, 71], [49, 61, 64, 68, 76], [47, 62, 66, 69, 74]
    CL, SN, HC, HO, SH, CR, BO = clap(), snare(), hat(), hat(8, 0.16, 0.42), shaker(), crash(), boom()
    stab = lambda m, l: saws(m, l, voices=7, detune=0.17, bright=7500, dark=1600, close=0.16, d=0.3, s=0.6, r=0.1); lead = lambda m, l: saws(m, l, voices=5, detune=0.1, bright=9000, dark=4200, close=0.2, d=0.5, s=0.75, r=0.12, vib=0.1, glide=-0.6, seed=40)
    pluck = lambda m, l: pulse(m, l, width=0.5, bright=5200, dark=700, close=0.09, d=0.16, s=0.12, r=0.12, voices=3); pad = lambda m, l: saws(m, l, voices=7, detune=0.14, bright=1500, dark=1900, close=1.0, a=0.35, d=1, s=0.9, r=0.7); chip = lambda m, l: pulse(m, l, width=0.25, bright=9000, dark=5000, s=0.35, voices=3)
    bass = lambda m, l: low(m, l, grit=0.55); ding = lambda m, l: bell(m, l, 0.5)
    BEAT = grid("x..x..x...x.x..."); LONG = [(0, 3), (3, 3), (6, 4), (10, 2), (12, 4)]
    def groove(bar, n, clapped=True, hats=2, crashed=True, full=True):
        for b in range(bar, bar + n):
            s.kick(b)
            if clapped: s.hit("clap", b, (4, 12), CL)
            if hats: s.hit("hats", b, (2, 6, 10, 14), HO, 0.8)
            if hats > 1: s.hit("hats", b, range(16), HC, 0.35); s.hit("hats", b, range(0, 16, 1), SH, 0.4); s.hit("hats", b, (3, 7, 11), HC, 0.35)
            if full and (b - bar) % 8 == 7: s.hit("clap", b, (8, 10, 11, 13, 14, 15), SN, 0.55); [s.mix.put("clap", s.at(b, 8 + 2 * i), tom(50 - 4 * i, 0.3 + 0.13 * i), 0.7) for i in range(4)]
        if crashed: s.hit("fx", bar, (0,), CR)
    def chords(bus, bar, row, make, rhythm, up=0, bottom=1):
        for i, ch in enumerate(row): s.line(bus, bar + i, [(a, m, l) for a, l in rhythm for m in ch[bottom:]], make, up=up)
    def basses(bar, row, busy=True):
        for i, ch in enumerate(row):
            r = ch[0] - 12 if ch[0] >= 50 else ch[0]; r = r if r >= 40 else r; s.line("bass", bar + i, [(2, r, 2), (6, r, 2), (10, r, 2), (14, r, 2)] + ([(3.98, r + 12, 0.9), (11.98, r + 12, 0.9), (0, r, 1.4), (8, r, 1.4)] if busy else [(0, r, 2), (8, r, 2)]), bass)
    # The tune
    V = [[(0, 81, 3), (6, 76, 2), (8, 78, 2), (10, 76, 4)], [(0, 80, 3), (6, 76, 2), (8, 71, 6)], [(0, 81, 3), (6, 78, 2), (8, 73, 2), (10, 76, 4)], [(2, 74, 2), (4, 78, 2), (6, 81, 2), (8, 78, 6)],
         [(0, 81, 3), (6, 76, 2), (8, 78, 2), (10, 76, 4)], [(0, 80, 3), (6, 76, 2), (8, 83, 4), (12, 80, 4)], [(0, 81, 3), (6, 78, 2), (8, 85, 2), (10, 83, 4)], [(0, 74, 2), (2, 78, 2), (4, 81, 2), (6, 83, 2), (8, 85, 6)]]
    H = [[(0, 78, 3), (3, 78, 3), (6, 76, 2), (8, 73, 2), (10, 76, 2), (12, 78, 2), (14, 81, 2)], [(0, 81, 3), (3, 78, 3), (6, 76, 2), (8, 78, 6), (14, 76, 2)], [(0, 76, 3), (3, 76, 3), (6, 73, 2), (8, 71, 2), (10, 73, 2), (12, 76, 2), (14, 78, 2)], [(0, 76, 3), (3, 71, 3), (6, 73, 2), (8, 71, 4), (12, 76, 2), (14, 80, 2)],
         [(0, 78, 3), (3, 78, 3), (6, 76, 2), (8, 73, 2), (10, 76, 2), (12, 78, 2), (14, 81, 2)], [(0, 81, 3), (3, 83, 3), (6, 81, 2), (8, 78, 4), (12, 81, 2), (14, 83, 2)], [(0, 85, 3), (3, 83, 3), (6, 81, 2), (8, 83, 2), (10, 81, 2), (12, 78, 2), (14, 76, 2)], [(0, 76, 3), (3, 80, 3), (6, 83, 2), (8, 83, 7)]]
    G = [[(0, 73, 6), (6, 76, 2), (8, 78, 8)], [(0, 76, 6), (6, 74, 2), (8, 71, 8)], [(0, 73, 6), (6, 76, 2), (8, 81, 8)], [(0, 80, 8), (8, 76, 8)], [(0, 78, 6), (6, 81, 2), (8, 85, 8)], [(0, 83, 4), (4, 81, 4), (8, 76, 8)], [(0, 78, 4), (4, 81, 4), (8, 83, 4), (12, 81, 4)], [(0, 83, 14)]]
    RUN = lambda ch: [(12, ch[2] + 12, 1), (13, ch[3] + 12, 1), (14, ch[4] + 12, 1), (15, ch[3] + 12, 1)]

    s.part(0, "intro"); row = [F, D, A, E]
    for i, ch in enumerate(row): s.line("pluck", i, [(a, m, l) for a, l in LONG for m in ch[1:]], lambda m, l, i=i: pulse(m, l, width=0.5, bright=900 + 1300 * i, dark=350 + 200 * i, close=0.1, d=0.2, s=0.2, r=0.12, voices=3))
    for b in range(4): s.kick(b); s.hit("hats", b, range(0, 16, 2) if b > 1 else (), SH, 0.6)
    s.hit("fx", 0, (0,), CR, 0.7); s.mix.put("fx", s.at(2), riser(2 * 16 * s.step), 0.6)
    s.part(4, "verse"); row = [A, E, F, D] * 2; groove(4, 4, hats=1); groove(8, 4, crashed=False, full=False); s.hit("clap", 11, (10, 12, 13, 14, 15), SN, 0.5); basses(4, row, False); chords("pluck", 4, row, pluck, LONG)
    for i, n in enumerate(V): s.line("lead2", 4 + i, n, ding); s.line("lead2", 4 + i, n, chip, 0.28)
    chords("pad", 8, row[4:], pad, [(0, 16)])
    P = [[(0, 78, 4), (4, 81, 4), (8, 78, 4), (12, 81, 4)], [(0, 80, 4), (4, 83, 4), (8, 80, 4), (12, 83, 4)], [(k, 81 if k % 4 == 0 else 85, 2) for k in range(0, 16, 2)], [(k, 83 if k % 4 == 0 else 88, 2) for k in range(0, 8, 2)]]
    def build(bar, roll):
        row = [D, E, F, E]; chords("pad", bar, row[:3], pad, [(0, 16)]); s.line("pad", bar + 3, [(0, m, 8) for m in E[1:]], pad)
        for i, n in enumerate(P): s.line("lead2", bar + i, n, ding, 0.8); s.line("pluck", bar + i, [(k, m, 1.6) for k in range(0, 16 if i < 3 else 8, 2) for m in row[i][1:]], lambda m, l, i=i: pulse(m, l, bright=1500 + 1500 * i, dark=600 + 500 * i, close=0.1, s=0.3, voices=3), 0.8)
        for b in range(2): s.kick(bar + b)
        for b, st in enumerate([range(0, 16, 4), range(0, 16, 4), range(0, 16, 2), range(0, 8)]): [s.mix.put("roll", s.at(bar + b, k), SN, 0.35 + 0.65 * (b * 16 + k) / 56) for k in st]
        s.mix.put("fx", s.at(bar), riser((3 * 16 + 8) * s.step), 1.2); s.line("vox", bar + 3, [(8, 81, 1.7), (10, 81, 1.7), (12, 83, 1.7), (14, 85, 1.7)] if roll else [(8, 81, 3), (12, 85, 3.4)], lambda m, l: voice(m, l, "ah"), 0.9)
    s.part(12, "build"); build(12, False)
    def drop(bar, tune, vox, extra):
        row = [F, D, A, E] * 2; groove(bar, 8); basses(bar, row); chords("chords", bar, row, stab, LONG); s.mix.put("boom", s.at(bar), BO)
        for i, n in enumerate(tune):
            s.line("lead", bar + i, n, lead); s.line("lead", bar + i, n, chip, 0.35, up=12)
            if vox: s.line("vox", bar + i, n, lambda m, l: voice(m, l, "oh" if m % 5 < 2 else "ah"), up=-12)
            if extra: s.line("arp", bar + i, [(k, row[i][1 + (0, 2, 1, 3, 2, 1, 3, 2)[k % 8]] + 12, 1) for k in range(16)], chip)
            if extra and i in (1, 3, 5): s.line("lead2", bar + i, RUN(row[i]), ding, 1.2, up=12)
            if extra and i == 0: s.line("lead2", bar + i, [(10, 81, 1), (11, 85, 1), (12, 90, 1)], ding, 1.2)
    s.part(16, "drop"); drop(16, H, False, False); drop(24, H, True, False)
    s.part(32, "break"); row = [D, E, F, C, D, A, B, E]; chords("pad", 32, row, pad, [(0, 16)]); s.hit("fx", 32, (0,), CR, 0.8); s.mix.put("boom", s.at(32), BO, 0.8)
    for i, n in enumerate(G):
        s.line("lead2", 32 + i, n, lambda m, l: bell(m, l * 1.3, 0.5), 1.1); s.line("vox", 32 + i, n, lambda m, l: voice(m, l, "oo", -0.7), 0.55); s.line("bass", 32 + i, [(0, row[i][0] - (12 if row[i][0] >= 50 else 0), 15)], lambda m, l: low(m, l, grit=0.15, bright=200), 0.7)
        s.line("arp", 32 + i, [(k, row[i][1 + (0, 1, 2, 3, 2, 1, 2, 3)[k // 2]] + 12, 1.5) for k in range(0, 16, 2)], ding, 0.7)
        if i >= 4: s.hit("hats", 32 + i, range(0, 16, 2), SH, 0.8); s.hit("clap", 32 + i, (8,), CL, 0.6)
    s.part(40, "build"); build(40, True)
    s.part(44, "drop"); drop(44, H, True, False); H2 = [list(n) for n in H]; H2[7] = [(0, 80, 4), (4, 83, 4), (8, 88, 7)]; drop(52, H2, True, True)
    for i, n in enumerate(H2): s.line("lead", 52 + i, [(a, {78: 73, 81: 78, 76: 73, 73: 69, 71: 68, 80: 76, 83: 80, 85: 81, 88: 83}.get(m, m - 4), l) for a, m, l in n], lead, 0.55)      # a second voice under the tune
    s.part(60, "outro"); row = [F, D, A, E]; groove(60, 4, full=False); basses(60, row); chords("pluck", 60, row, pluck, LONG); chords("chords", 60, row, stab, LONG)
    O = [H[4], H[5], H[6], [(0, 76, 3), (3, 80, 3), (6, 83, 8)]]
    for i, n in enumerate(O): s.line("lead", 60 + i, n, lead); s.line("lead2", 60 + i, n, ding)
    s.line("chords", 64, [(0, m, 10) for m in A[1:]], lambda m, l: saws(m, l, bright=8000, dark=600, close=0.6, d=0.8, s=0.3, r=1.0)); s.line("lead", 64, [(0, 81, 8)], lead); s.line("bass", 64, [(0, 45, 8)], bass); s.kick(64, (0,)); s.hit("fx", 64, (0,), CR); s.mix.put("boom", s.at(64), BO)

    s.chart(2, "D...A...D...A...", "D...A...W...A...")
    s.chart(4, "W.....A.D.S.....", "D.....A.W.......", "W.....A.D.S.....", "..A.D.A.W.......", "D.....S.D.A.....", "W.....A.D...A...", "D.....A.W.A.....", "A.D.A.D.x.......")
    s.chart(12, "D...A...D...A...", "W...A...W...A...", "D.A.D.A.D.A.D.A.", "W.A.W.A.x.......")
    hook = ["D..A..D.A.D.A.W.", "A..D..S.W.....A.", "D..A..D.S.D.A.D.", "A..D..A.x...D.A.", "W..A..D.S.D.A.D.", "A..W..A.D...A.D.", "A..D..A.W.A.D.A.", "D..A..D.x......."]
    s.chart(16, *hook); s.chart(24, *hook[:7], "D..A..D.x.D.A.x.")
    s.chart(32, "D.....A.D.......", "W.....A.S.......", "D.....A.W.......", "A.......D.......", "D.....A.W.......", "D...A...S.......", "D...A...W...A...", "x...............")
    s.chart(40, "D...A...W...A...", "D.A.D.A.W.A.D.A.", "D.A.W.A.D.S.D.A.", "DADADADAx.......")
    s.chart(44, "x..A..D.A.D.A.W.", *hook[1:4], "q..A..D.S.D.A.D.", *hook[5:7], "D..A..D.x.D.A.x.")
    s.chart(52, "x..A..D.A.DAD.A.", "D..A..S.W...DADA", "D..A..W.S.D.A.D.", "A..D..A.x...ADAD", "A..W..A.D.S.D.A.", "D..A..S.W...ADAD", "x..D..A.W.A.D.A.", "q...e...x.......")
    s.chart(60, "D..A..D.A.D.A.D.", "A..W..A.D...A.D.", "A..D..A.W.A.D.A.", "D..A..x.........", "x...............")
    return s, dict(kick=-14.5, bass=-15.5, chords=-18.5, lead=-17, lead2=-20.5, pluck=-23, vox=-21, arp=-25.5, pad=-23, clap=-22.5, hats=-27, roll=-23, fx=-25, boom=-20), (16, 60), dict(room=dict(lead=0.16, lead2=0.3, chords=0.14, pluck=0.2, vox=0.3, pad=0.3, clap=0.13, arp=0.2, roll=0.12, fx=0.2), echo=dict(lead=0.2, lead2=0.32, vox=0.24, arp=0.2, pluck=0.12), step=3)


# ------------------------------------------------ Sprinkler Season: fast and silly, 160 beats a minute, D major and then E

def sprinkler():
    s = Song("sprinkler-season", "Sprinkler Season", 160, 68); s.lift = 2      # written in C
    C, G, Am, F, Em, Dm, Ab = [48, 60, 64, 67, 72], [43, 59, 62, 67, 71], [45, 60, 64, 69, 72], [41, 60, 65, 69, 76], [40, 59, 64, 67, 74], [50, 62, 65, 69, 72], [45, 61, 64, 69, 73]
    CL, SN, HC, HO, CR, BO, SH = clap(31, 0.2), snare(33, 0.2, 200), hat(37, 0.035), hat(38, 0.12, 0.42), crash(1.8), boom(), shaker(39); KD = kick(200, 52, 0.26, 0.6)
    chip = lambda m, l: pulse(m, l, width=0.25, bright=10000, dark=6500, s=0.55, d=0.2, vib=0.22, glide=-1.0, at=0.5); wide = lambda m, l: saws(m, l, voices=5, detune=0.11, bright=10000, dark=4800, close=0.15, d=0.4, s=0.7, r=0.09, glide=-0.5, seed=60); toy = lambda m, l: pulse(m, l, width=0.5, bright=8000, dark=2500, close=0.06, d=0.1, s=0.15, r=0.06, at=0.5)
    stab = lambda m, l: saws(m, l, voices=5, detune=0.15, bright=8500, dark=1800, close=0.1, d=0.2, s=0.45, r=0.07); pad = lambda m, l: saws(m, l, voices=7, detune=0.14, bright=1800, dark=2300, close=1, a=0.2, d=1, s=0.9, r=0.5); bass = lambda m, l: low(m, l, grit=0.75, bright=1900, d=0.12, s=0.5); ding = lambda m, l: bell(m, l, 0.5)
    def drums(bar, n, kind="full", fill=True):
        for b in range(bar, bar + n):
            if kind == "half": s.kick(b, (0, 10), sound=KD); s.hit("clap", b, (8,), SN); s.hit("hats", b, range(0, 16, 2), HC, 0.7); continue
            s.kick(b, sound=KD); s.hit("clap", b, (4, 12), SN, 0.9); s.hit("clap", b, (4, 12), CL, 0.5); s.hit("hats", b, (2, 6, 10, 14), HO, 0.9); s.hit("hats", b, range(16), HC, 0.45)
            if kind == "full": s.hit("clap", b, (7, 9), SN, 0.16); s.hit("hats", b, range(1, 16, 2), SH, 0.5)
            if fill and (b - bar) % 8 == 7: s.hit("clap", b, (8, 9, 10, 13, 14, 15), SN, 0.6); [s.mix.put("clap", s.at(b, 10 + i), tom(55 - 3 * i, 0.25 + 0.1 * i), 0.7) for i in range(6)]
            elif fill and (b - bar) % 4 == 3: s.hit("clap", b, (14, 15), SN, 0.45)
        s.hit("fx", bar, (0,), CR)
    def basses(bar, row, kind="gallop"):
        for i, ch in enumerate(row):
            r = ch[0]; s.line("bass", bar + i, [(k, r + (12 if k % 4 == 2 else 0), 1.7) for k in range(0, 16, 2)] if kind == "gallop" else [(0, r, 3), (3, r, 3), (6, r + 12, 2), (8, r, 4), (12, r, 2), (14, r + 12, 2)] if kind == "skip" else [(0, r, 9), (10, r, 5)], bass)
    def chords(bus, bar, row, make, rhythm, gain=1.0):
        for i, ch in enumerate(row): s.line(bus, bar + i, [(a, m, l) for a, l in rhythm for m in ch[1:]], make, gain)
    OFF = [(2, 1.5), (6, 1.5), (10, 1.5), (14, 1.5)]; SKIP = [(0, 3), (3, 3), (6, 2), (8, 4), (12, 4)]
    def arps(bar, row, gain=1.0, up=12):
        for i, ch in enumerate(row): s.line("arp", bar + i, [(k, ch[1 + (0, 1, 2, 3, 2, 3, 1, 2)[k % 8]] + up, 0.9) for k in range(16)], toy, gain)
    T = [[(0, 81, 2), (2, 79, 2), (4, 76, 4), (8, 79, 4), (12, 81, 2), (14, 84, 2)], [(0, 83, 4), (4, 79, 4), (8, 79, 2), (10, 81, 2), (12, 83, 4)], [(0, 79, 4), (4, 83, 2), (6, 81, 2), (8, 79, 2), (10, 76, 2), (12, 74, 2), (14, 76, 2)], [(0, 76, 6), (6, 72, 2), (8, 74, 2), (10, 76, 2), (12, 79, 2), (14, 81, 2)],
         [(0, 81, 2), (2, 79, 2), (4, 76, 4), (8, 79, 4), (12, 81, 2), (14, 84, 2)], [(0, 86, 4), (4, 83, 2), (6, 79, 2), (8, 81, 2), (10, 83, 2), (12, 86, 4)], [(0, 88, 4), (4, 86, 2), (6, 84, 4), (10, 84, 2), (12, 79, 4)], [(0, 84, 8), (8, 79, 2), (10, 81, 2), (12, 83, 4)]]
    END = [(0, 84, 4), (4, 83, 4), (8, 84, 7)]; CH = [F, G, Em, Am, F, G, C, C]
    U = [[(0, 76, 2), (4, 79, 2), (6, 76, 2), (8, 72, 2), (10, 74, 2), (12, 76, 3)], [(0, 74, 3), (4, 71, 2), (6, 74, 2), (8, 79, 4), (12, 77, 2), (14, 76, 2)], [(0, 76, 3), (4, 81, 2), (6, 79, 2), (8, 76, 2), (10, 74, 2), (12, 72, 3)], [(0, 74, 2), (2, 76, 2), (4, 77, 2), (6, 81, 2), (8, 79, 4), (12, 76, 2), (14, 74, 2)],
         [(0, 76, 2), (4, 79, 2), (6, 76, 2), (8, 72, 2), (10, 74, 2), (12, 76, 3)], [(0, 74, 3), (4, 71, 2), (6, 74, 2), (8, 79, 4), (12, 77, 2), (14, 76, 2)], [(0, 81, 3), (4, 84, 2), (6, 83, 2), (8, 81, 2), (10, 79, 2), (12, 76, 3)], [(0, 77, 2), (2, 79, 2), (4, 81, 2), (6, 84, 2), (8, 83, 6)]]
    Q = [[(0, 81, 3), (3, 79, 3), (6, 77, 2), (8, 76, 4), (12, 77, 4)], [(0, 79, 3), (3, 77, 3), (6, 74, 2), (8, 79, 8)], [(0, 79, 3), (3, 76, 3), (6, 83, 2), (8, 79, 4), (12, 76, 4)], [(0, 81, 3), (3, 84, 3), (6, 83, 2), (8, 81, 8)], [(0, 81, 3), (3, 84, 3), (6, 81, 2), (8, 86, 4), (12, 84, 4)], [(0, 83, 3), (3, 86, 3), (6, 83, 2), (8, 79, 8)], [(0, 83, 3), (4, 83, 3), (8, 86, 3), (12, 86, 3)], [(0, 86, 2), (2, 88, 2), (4, 86, 2), (6, 83, 2), (8, 86, 4)]]
    X = [[(0, 77, 6), (6, 76, 2), (8, 74, 8)], [(0, 79, 6), (6, 76, 2), (8, 71, 8)], [(0, 81, 6), (6, 84, 2), (8, 81, 4), (12, 79, 4)], [(0, 83, 12), (12, 79, 4)], [(0, 86, 6), (6, 84, 2), (8, 81, 8)], [(0, 83, 6), (6, 79, 2), (8, 76, 8)], [(0, 81, 4), (4, 84, 4), (8, 88, 4), (12, 86, 4)], [(0, 86, 15)]]

    s.part(0, "intro")
    for i, n in enumerate(T[:3] + [[(0, 76, 4), (4, 79, 4), (8, 83, 7)]]): s.line("lead2", i, n, chip); s.kick(i, (0,) if i < 2 else (0, 8) if i < 3 else (0, 4, 8), sound=KD)
    chords("pluck", 0, [F, G, Em, G], toy, [(0, 2)]); chords("pluck", 2, [Em, G], toy, OFF); s.hit("hats", 2, range(0, 16, 2), HC); s.hit("clap", 3, (8, 10, 12, 13, 14, 15), SN, 0.7); s.hit("fx", 0, (0,), CR, 0.6)
    s.part(4, "verse"); row = [C, G, Am, F, C, G, Am, G]; drums(4, 8, "plain"); basses(4, row, "gallop"); chords("pluck", 4, row, stab, OFF)
    for i, n in enumerate(U): s.line("lead2", 4 + i, n, chip); s.line("lead2", 4 + i, n, ding, 0.6, up=12)
    s.part(12, "pre"); row = [F, G, Em, Am, F, G, G, G]; drums(12, 6, "plain", False); basses(12, row[:6], "skip"); chords("chords", 12, row[:7], stab, SKIP, 0.8); chords("pad", 12, row[:7], pad, [(0, 16)])
    for i, n in enumerate(Q): s.line("lead2", 12 + i, n, chip); s.line("vox", 12 + i, n, lambda m, l: voice(m, l, "eh"), 0.8, up=-12)
    def ramp(bar): s.kick(bar, sound=KD); [s.mix.put("roll", s.at(bar + b, k), SN, 0.4 + 0.6 * (b * 16 + k) / 24) for b, st in enumerate([range(0, 16, 2), range(0, 8)]) for k in st]; s.mix.put("fx", s.at(bar - 2), riser(56 * s.step), 1.2)
    ramp(18); s.hit("clap", 19, (12, 14, 15), SN, 0.7)
    def chorus(bar, second):
        for half in (0, 8):
            b0 = bar + half; drums(b0, 8); basses(b0, CH); chords("chords", b0, CH, stab, SKIP if second else [(0, 2), (3, 2), (6, 1.5), (8, 2), (11, 2), (14, 1.5)]); arps(b0, CH, 1.0 if second or half else 0.7)
            for i, n in enumerate(T[:7] + [END if half else T[7]]):
                s.line("lead", b0 + i, n, wide); s.line("lead", b0 + i, n, chip, 0.6)
                if half: s.line("vox", b0 + i, n, lambda m, l: voice(m, l, "ah" if m % 3 else "eh"), up=-12)
                if second: s.line("lead", b0 + i, [(a, m + 12, l) for a, m, l in n], chip, 0.25)
        s.mix.put("boom", s.at(bar), BO)
    s.part(20, "chorus"); chorus(20, False)
    s.part(36, "break"); row = [Dm, Em, F, G, Dm, Em, F, G]; drums(36, 8, "half"); basses(36, row, "long"); chords("pad", 36, row, pad, [(0, 16)]); arps(36, row, 0.7)
    for i, n in enumerate(X): s.line("lead2", 36 + i, n, lambda m, l: bell(m, l * 1.2)); s.line("vox", 36 + i, n, lambda m, l: voice(m, l, "oo", -0.8), 0.9)
    s.part(44, "build"); row = [F, G, Ab, Ab]; chords("pad", 44, row[:3], pad, [(0, 16)]); chords("chords", 44, row[:3], stab, [(k, 1.6) for k in range(0, 16, 2)], 0.6); s.kick(44, sound=KD); s.kick(45, sound=KD); basses(44, row[:2], "gallop"); s.hit("clap", 44, (4, 12), CL); s.hit("clap", 45, (4, 12), CL); ramp(46)
    for i, n in enumerate([[(0, 77, 4), (4, 81, 4), (8, 84, 4), (12, 81, 4)], [(k, 79 if k % 4 == 0 else 83, 2) for k in range(0, 16, 2)], [(k, 81 if k % 4 == 0 else 85, 2) for k in range(0, 16, 2)], [(k, 85 if k % 4 == 0 else 88, 2) for k in range(0, 8, 2)]]): s.line("lead2", 44 + i, n, chip); s.line("lead2", 44 + i, n, ding, 0.7)
    s.line("vox", 47, [(8, 81, 1.7), (10, 83, 1.7), (12, 85, 3.4)], lambda m, l: voice(m, l, "eh"), 1.1)
    s.part(48, "chorus"); s.lift = 4; chorus(48, True)
    s.part(64, "outro"); drums(64, 4); basses(64, CH[4:]); chords("chords", 64, CH[4:7] + [G], stab, SKIP); arps(64, CH[4:])
    for i, n in enumerate(T[4:7] + [[(0, 79, 2), (2, 81, 2), (4, 83, 2), (6, 86, 2), (8, 83, 4), (12, 86, 4)]]): s.line("lead", 64 + i, n, wide); s.line("lead", 64 + i, n, chip, 0.7)
    s.line("chords", 68, [(0, m, 8) for m in C[1:]], lambda m, l: saws(m, l, bright=9000, dark=700, close=0.5, d=0.6, s=0.3, r=0.9)); s.line("lead", 68, [(0, 84, 6)], wide); s.line("bass", 68, [(0, 48, 6)], bass); s.kick(68, (0,), sound=KD); s.hit("fx", 68, (0,), CR); s.mix.put("boom", s.at(68), BO)

    s.chart(1, "D...A...D.A.D...", "A...D.A.D.A.D...", "D...A...x.......")
    s.chart(4, "D...A.D.A.D.A...", "W...A.D.A...D.A.", "D...A.D.S.D.A...", "D.A.D.A.W...A.D.", "A...D.A.D.A.D...", "A...D.S.W...A.D.", "A...W.A.D.A.D...", "A.D.A.D.x.......")
    s.chart(12, "D..A..D.A...D...", "A..D..S.W.......", "D..A..W.A...D...", "A..D..A.x.......", "D..A..D.W...A...", "D..A..D.S.......", "x...x...q...q...", "D.A.D.A.x.......")
    hook = ["D.A.D...A...D.A.", "W...A...D.A.D...", "A...D.A.D.S.D.A.", "D.....A.D.A.D.A.", "D.S.D...A...D.A.", "W...A.D.A.D.A...", "W...A.D...A.D...", "x.......A.D.A..."]; END2 = "x...q...x......."
    s.chart(20, *hook, *hook[:7], END2)
    s.chart(36, "D.....A.W.......", "D.....A.S.......", "D.....A.D...A...", "x...........A...", "W.....A.D.......", "D.....A.S.......", "D...A...W...A...", "x...............")
    s.chart(44, "D...A...W...A...", "D.A.D.A.D.A.D.A.", "W.A.W.A.D.S.D.A.", "D.A.D.A.x.......")
    s.chart(48, "x.A.D...A...D.A.", "q...A...D.A.D...", "x...D.A.D.S.D.A.", "W.....A.D.A.D.A.", "x.S.D...A...D.A.", "q...A.D.A.D.A...", "q...A.D...A.D...", "x.......DADAD...", "x.A.D.A.D...D.A.", "q...A.D.A.D.A...", "x...D.A.W.A.D.A.", "W...A.D.A.D.S.D.", "x.A.D...A.D.S.D.", "q...A.D.A.D.A...", "q...A.D...A.D...", END2)
    s.chart(64, "D.A.D...A...D.A.", "W...A.D.A.D.A...", "W...A.D...A.D...", "A.D.A.D.x...x...", "x...............")
    return s, dict(kick=-15, bass=-16.5, chords=-19.5, lead=-17, lead2=-19.5, pluck=-23, vox=-22, arp=-25.5, pad=-24, clap=-20, hats=-27, roll=-22, fx=-25.5, boom=-21), (20, 36), dict(room=dict(lead=0.13, lead2=0.18, chords=0.1, pluck=0.12, vox=0.26, pad=0.25, clap=0.12, arp=0.12, roll=0.1, fx=0.2), echo=dict(lead=0.17, lead2=0.22, vox=0.2, arp=0.12), step=6)


# ------------------------------------------------ mixing and writing

DUCK = dict(bass=0.85, chords=0.75, pluck=0.55, pad=0.75, arp=0.5, lead=0.28, lead2=0.2, vox=0.3, hats=0.15, fx=0.35, boom=0.5); SHAPE = {"bass": [(20, 0), (60, 0), (250, -2), (900, 0), (4000, -3)], "lead": [(100, -30), (260, -4), (500, 0), (2500, 1.5), (5000, 0), (12000, 1)], "lead2": [(100, -30), (260, -4), (500, 0), (16000, 0)], "vox": [(100, -30), (300, -3), (1000, 0), (3000, 2), (12000, 2)], "chords": [(90, -36), (180, -8), (350, -2), (800, -1), (2000, -2.5), (6000, 1), (14000, 2)], "pad": [(90, -36), (200, -8), (500, 0), (16000, 2)], "pluck": [(90, -36), (200, -6), (500, 0), (16000, 2)], "arp": [(200, -36), (500, -4), (1000, 0), (16000, 0)]}
CALM = {"intro": 0.7, "verse": 0.68, "pre": 0.76, "build": 0.78, "break": 0.78, "outro": 0.95}; WIDE = {"chords": 1.9, "pad": 2.0, "lead": 1.45, "vox": 1.6, "pluck": 1.8, "arp": 1.6}      # how loud a part is beside the best one, and how far an instrument reaches to the sides
def wider(x, k): mid, side = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * k; return np.stack([mid + side, mid - side], 1)
def finish(s, levels, loudest, wet):
    a, b = (int(s.at(x) * R) for x in loudest); mix = s.mix; rms = lambda x: float(np.sqrt((x ** 2).mean())) + 1e-9
    def level(k, x):                                   # as loud as asked while it plays, not over the silence around it
        w = R // 4; p = (x[:len(x) // w * w] ** 2).mean(1).reshape(-1, w).mean(1); on = p[p > p.max() * 0.03]; return x * 10 ** (levels[k] / 20) / (float(np.sqrt(on.mean())) + 1e-9)
    total = np.zeros((mix.n, 2)); dry = {}
    for k in list(mix.bus): x = mix.bus.pop(k); x = wider(x, WIDE[k]) if k in WIDE else x; dry[k] = level(k, eq(x, SHAPE[k]) if k in SHAPE else x)
    send = sum(dry[k] * g for k, g in wet["room"].items() if k in dry); again = sum(dry[k] * g for k, g in wet["echo"].items() if k in dry); d1, d2 = duck(mix.n, s.kicks, 0.7), None
    for k, x in dry.items(): total += x * duck(mix.n, s.kicks, DUCK[k]) if k in DUCK else x
    total += (room(send + echo(again, wet["step"] * s.step) * 0.5) * 1.1 + echo(again, wet["step"] * s.step)) * d1; ends = [p[0] for p in s.parts[1:]] + [s.long]
    ride = np.ones(mix.n)
    for (t0, name), t1 in zip(s.parts, ends): ride[int(t0 * R):int(t1 * R)] = CALM.get(name, 1)
    total *= uniform_filter1d(ride, int(0.03 * R))[:, None]; full = rms(total[a:b]); out = master(total / full * rms(total), 0.23 * rms(total) / full)
    out[:int((LEAD - 0.004) * R)] = 0; fade = int(1.2 * R); out[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2; return out


def follow(s, rows):
    """High notes of the tune are sliced above, low ones below, as long as one finger has time for it."""
    T = [b * 16 + k for b, k, _ in rows]; H = [h for *_, h in rows]; P = []
    for t in T: P.append(s.tune.get(t, P[-1] if P else 76))
    free = lambda i, other: all(H[j] != other and other not in H[j] or abs(T[j] - T[i]) * s.step >= 0.34 for j in range(max(0, i - 6), min(len(H), i + 7)))
    for i in range(1, len(H) - 1):
        a, p, b = P[i - 1], P[i], P[i + 1]
        if H[i] == "D" and p >= a and p >= b and p > min(a, b) and free(i, "S") and H[i - 1] != "W": H[i] = "W"
        elif H[i] == "A" and p <= a and p <= b and p < max(a, b) and free(i, "W") and H[i - 1] != "S": H[i] = "S"
    for side, other in (("A", "S"), ("D", "W")):                    # the same key four times running is dull, so the third one goes the other way
        run = []
        for i, h in enumerate(H):
            if h == side: run.append(i)
            elif h in (other, "x", "q", "e"): run = []
            if len(run) == 4:
                if free(run[2], "W" if other == "S" else "S"): H[run[2]] = other
                run = run[3:]
    return [(b, k, h) for (b, k, _), h in zip(rows, H)]


def charts(s):
    """All blocks for the hardest level, and fewer for the others: the strongest beats first, never closer than a gap."""
    rows = follow(s, sorted(s.blocks)); full = [(b * 16 + k, h, WEIGHT[k] + (1.5 if len(h) > 1 else 0)) for b, k, h in rows]; out = {}
    for name, gap in (("easy", 0.56), ("normal", 0.34), ("hard", 0)):
        kept = []
        for t, h, w in sorted(full, key=lambda x: (-x[2], x[0])):
            if all(abs(t - u) * s.step >= gap - 1e-6 for u, _ in kept): kept.append((t, h))
        kept = [(k, h) for _, k, h in follow(s, [(0, t, h) for t, h in sorted(kept)])]; done = []; last = ["", ""]; times = {}
        for t, h in kept:
            if name == "easy" and len(h) > 1: h = "D" if last[-1] in "AS" else "A"
            if len(h) == 1:
                hand = lambda c: c in "WD"
                if name != "hard" and last[-1] and last[-2] and hand(h) == hand(last[-1]) == hand(last[-2]): h = FLIP[h] if False else {"W": "A", "D": "A", "A": "D", "S": "D"}[h]
                if h in "WS" and (t - times.get(FLIP[h], -99)) * s.step < 0.3: h = "D" if h == "W" else "A"
                last.append(h)
            for c in h: done.append([round(LEAD + t * s.step, 4), c]); times[c] = t
        out[name] = done; T = sorted({t for t, _ in done}); n = len(done); same = min((b - a for c in "WASD" for a, b in zip([t for t, k in done if k == c], [t for t, k in done if k == c][1:])), default=0); two = min((abs(a - b) for a, k in done if k == "W" for b, q in done if q == "S"), default=9)
        print(f"  {name}: {n} blocks, {n / (T[-1] - T[0]):.1f} a second, {' '.join(f'{c} {sum(k == c for _, k in done)}' for c in 'WASD')}, same key after {same:.2f} s, W and S after {two:.2f} s")
    return out


def one(make, names, sound):
    s, levels, loudest, wet = make()
    if names and s.name not in names: return
    print(s.title, flush=True); info = {"title": s.title, "bpm": s.bpm, "lead": LEAD, "bars": s.bars, "seconds": round(s.long, 3), "parts": s.parts, "charts": charts(s)}; (OUT / f"{s.name}.json").write_text(json.dumps(info, separators=(",", ":")) + "\n")
    if not sound: return
    x = finish(s, levels, loudest, wet); raw = (x * 32767).astype("<i2").tobytes(); to = OUT / f"{s.name}.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(R), "-ac", "2", "-i", "-", "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "160k", str(to)], input=raw, check=True); print(f"  {to.name}: {s.long:.0f} s, {to.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    from multiprocessing import Process
    OUT.mkdir(parents=True, exist_ok=True); names = [a for a in sys.argv[1:] if a[0] != "-"]; jobs = [Process(target=one, args=(m, names, "--charts" not in sys.argv)) for m in (block_party, sprinkler)]
    for j in jobs: j.start()
    for j in jobs: j.join()
    sys.exit(any(j.exitcode for j in jobs))
