"""A calm piece for the TV's own program: plucked notes over soft chords, 24 seconds, loops without a seam. uv run -q --with numpy media/tv-loop/music.py out.wav"""
import sys, wave
import numpy as np
R, T = 48000, 24.0; n = int(R * T); out = np.zeros((n, 2)); rng = np.random.default_rng(3)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(at, sig, pan, gain):                                    # what rings past the end is heard at the start
    i = (int(at * R) + np.arange(len(sig))) % n; np.add.at(out, i, np.stack([sig * np.cos(pan * np.pi / 2), sig * np.sin(pan * np.pi / 2)], 1) * gain)
def pluck(m, long=3.2):
    t = np.arange(int(long * R)) / R; f = hz(m); s = sum(a * np.sin(2 * np.pi * f * k * t * (1 + 0.0002 * k * k)) * np.exp(-t * (1.3 + 0.9 * k)) for k, a in ((1, 1), (2, 0.42), (3, 0.2), (4, 0.11), (5, 0.05))); return s * np.minimum(t / 0.004, 1)
def pad(m, long):
    t = np.arange(int(long * R)) / R; f = hz(m); env = np.sin(np.pi * np.clip(t / long, 0, 1)) ** 0.8; return env * sum(np.sin(2 * np.pi * f * d * t + p) for d, p in ((1, 0), (1.003, 1.3), (0.997, 2.1), (2.001, 0.5))) / 4
beat = T / 32; chords = [(50, 57, 62, 66), (47, 54, 62, 66), (43, 55, 59, 62), (45, 57, 61, 64)] * 2       # D, Bm, G, A
for c, ch in enumerate(chords):
    for m in ch[1:]: put(c * 4 * beat - 0.5, pad(m, 4 * beat + 1.0), 0.5, 0.055)
    put(c * 4 * beat, pluck(ch[0] - 12 if ch[0] > 45 else ch[0], 4), 0.5, 0.20)
    tones = [ch[1], ch[2], ch[3], ch[2] + 12, ch[3], ch[2], ch[3] + 12 if c % 2 else ch[1] + 12, ch[3]]
    for k, m in enumerate(tones): put((c * 4 + k / 2) * beat + rng.uniform(0, 0.008), pluck(m + 12), 0.3 + 0.4 * (k % 2), 0.075 * (1.15 if k % 4 == 0 else 0.9))
tune = [(0, 78), (1.5, 76), (2, 74), (4, 73), (5.5, 74), (6, 78), (8, 79), (9.5, 78), (10, 74), (12, 76), (14, 73), (16, 78), (17.5, 81), (18, 78), (20, 78), (21, 76), (22, 74), (24, 79), (25.5, 78), (26, 76), (28, 76), (29.5, 73), (30, 69)]
for b, m in tune: put(b * beat, pluck(m, 3.5), 0.56, 0.13)
wet = np.fft.irfft(np.fft.rfft(out, axis=0) * np.fft.rfft(rng.normal(size=(n, 2)) * np.exp(-np.arange(n) / R * 3.2)[:, None] * 0.0045, axis=0), n, axis=0)
out = out + wet; out *= 0.7 / np.abs(out).max()
with wave.open(sys.argv[1], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((out * 32767).astype("<i2").tobytes())
