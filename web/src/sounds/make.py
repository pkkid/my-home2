#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["numpy", "scipy"]
# ///
"""Cuts the CC0 recordings listed in README.md into steps.mp3 and around.mp3, and says in clips.json where every clip lies. Seconds everywhere.

  uv run web/src/sounds/make.py            fetches the recordings into build/sounds once, then cuts them
"""
import json, re, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from scipy.signal import butter, istft, sosfiltfilt, stft

HERE = Path(__file__).parent; RAW = HERE.parents[2] / 'build/sounds'; RATE = 48000; GAP = 0.08

# Every kind of floor: recording, where in it to look, how many steps, how long one lasts, and what lies below the voice of the floor.
STEPS = {
    'wood': (536770, 0, 13, 6, 0.30, 70), 'tile': (170506, 0.5, 22, 6, 0.26, 90), 'concrete': (565843, 2, 8.6, 6, 0.26, 90), 'rug': (509534, 0.2, 5.9, 6, 0.26, 55),
    'stairs': (398784, 0.3, 4.2, 6, 0.32, 70), 'grass': (505833, 0.6, 7.1, 6, 0.32, 250), 'gravel': (505831, 0.4, 14, 6, 0.32, 150), 'paver': (677069, 0.3, 17, 6, 0.24, 110),
    'asphalt': (117627, 0, 13, 6, 0.28, 200), 'deck': (399309, 0.3, 40, 6, 0.32, 70), 'hollow': (459970, 0, 26, 6, 0.32, 60),
}
# Single sounds: recording, from, to, lowest and highest tone that belongs to them. The same name again is another take.
ONCE = [
    ('robin', 616969, 1.15, 3.1, 1300, 7000), ('robin', 616969, 4.1, 5.45, 1300, 7000), ('robin', 616969, 5.55, 7.4, 1300, 7000), ('cardinal', 799265, 1.12, 4.98, 1300, 9500), ('sparrow', 171463, 3.35, 6.25, 2300, 9000),
    ('whitethroat', 616963, 2.25, 5.6, 2500, 9000), ('chickadee', 703254, 0.02, 1.3, 1500, 9000), ('jay', 57906, 4.9, 5.45, 1100, 6500), ('dove', 456930, 3.45, 7.8, 350, 1100),
    ('cricket', 480902, 0.35, 1.4, 2300, 6500), ('cricket', 480902, 3.5, 4.75, 2300, 6500), ('cricket', 480902, 5.6, 6.85, 2300, 6500),
    ('unlatch', 104020, 0.28, 0.68, 120, 11000), ('unlatch', 874892, 0.61, 0.95, 120, 11000), ('latch', 874892, 1.13, 1.5, 90, 11000), ('latch', 874892, 5.78, 6.15, 90, 11000), ('latch', 184307, 0.92, 1.3, 90, 11000),
    ('scrape', 219677, 0.32, 1.22, 120, 9000), ('scrape', 219677, 2.28, 3.24, 120, 9000), ('roll', 432633, 1.08, 1.98, 90, 9000), ('roll', 413027, 5.45, 6.7, 90, 9000), ('glide', 376407, 3.0, 4.2, 80, 9000), ('glide', 376407, 6.05, 7.2, 80, 9000),
    # Curtains on metal rings, cloth that slides, shades with cords, and the slats of a blind, up and down.
    ('rings', 202013, 0.12, 1.45, 250, 11000), ('rings', 344363, 0.75, 2.15, 250, 11000), ('rings', 345102, 0.68, 1.75, 250, 11000), ('drape', 718599, 0.06, 1.0, 180, 8000), ('drape', 542629, 0.72, 1.55, 180, 8000), ('drape', 542629, 3.35, 4.2, 180, 8000),
    ('shade', 614224, 0.3, 1.6, 200, 6500), ('shade', 553526, 0.7, 2.0, 200, 6500), ('blind-up', 145385, 0.05, 1.4, 200, 11000), ('blind-down', 145386, 0.45, 1.97, 200, 11000),
    # Fridges, other appliances, the shower door, toilet lids, the patio umbrella, and a soap pump.
    ('fridge-open', 513340, 0.5, 1.05, 70, 9000), ('fridge-open', 427089, 1.2, 1.95, 70, 9000), ('fridge-shut', 513340, 3.52, 4.15, 60, 9000), ('fridge-shut', 427089, 4.36, 5.05, 60, 9000), ('hatch-open', 426771, 0.1, 0.72, 80, 10000), ('hatch-shut', 272429, 0.55, 1.05, 60, 10000), ('hatch-shut', 503477, 3.06, 3.5, 60, 10000),
    ('slider', 455830, 0.55, 1.9, 120, 10000), ('slider', 455830, 4.2, 5.45, 120, 10000), ('lid', 272443, 0.76, 1.2, 90, 9000), ('lid', 630491, 0.0, 0.45, 90, 9000),
    ('umbrella-open', 463843, 0.36, 1.25, 120, 10000), ('umbrella-open', 351411, 0.14, 1.05, 120, 10000), ('umbrella-shut', 235491, 1.15, 2.45, 120, 10000), ('squirt', 499324, 2.05, 2.58, 200, 9000), ('squirt', 499324, 7.1, 7.68, 200, 9000), ('lather', 185057, 1.0, 3.9, 350, 9000),
]
# Sounds that go on. They flow into their own beginning.
LOOPS = [('crickets', 616609, 20, 24.6, 1800, 11000), ('filter', 635477, 12, 16.2, 150, 11000), ('fridge', 413566, 4, 7, 60, 6000)]

def fetch(i):
    f = RAW / f'{i}.mp3'
    if not f.exists():
        RAW.mkdir(parents=True, exist_ok=True); ask = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read()
        page = ask(f'https://freesound.org/s/{i}/').decode()
        if 'creativecommons.org/publicdomain/zero/1.0' not in page: raise SystemExit(f'{i} is not CC0')
        f.write_bytes(ask(re.search(r'data-mp3="([^"]+)"', page)[1].replace('-lq', '-hq')))
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-map_metadata', '-1', '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
SOUND = {}
def band(x, lo, hi): return sosfiltfilt(butter(3, [lo, min(hi, RATE * 0.49)], 'band', fs=RATE, output='sos'), x)
def quiet(x, most=14):
    """Takes the steady background away, by at most so many dB."""
    _, _, q = stft(x, RATE, nperseg=1024, noverlap=768); a = np.abs(q); noise = np.percentile(a, 15, axis=1, keepdims=True) * 1.6; g = np.clip((a ** 2 - noise ** 2) / (a ** 2 + 1e-20), 10 ** (-most / 10), 1) ** 0.5
    k = np.ones(3) / 3; g = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 0, g); g = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, g); return istft(q * g, RATE, nperseg=1024, noverlap=768)[1][:len(x)]
def env(x, ms=5): n = RATE * ms // 1000; return np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-14)
def heard(x):
    """How loud it is for an ear: without the deep tones, over its loudest 80 ms."""
    e = env(sosfiltfilt(butter(1, 400, 'high', fs=RATE, output='sos'), x), 20); return np.sqrt(np.convolve(e ** 2, np.ones(4) / 4, 'valid').max())
def soft(x, a=0.004, b=0.07): x = x.copy(); n, m = int(a * RATE), int(b * RATE); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2; return x
def steps(i, t0, t1, count, long, low):
    x = quiet(band(SOUND[i][int(t0 * RATE):int(t1 * RATE)], low, 12000), 18); e = env(x); order = np.argsort(-e); taken = []
    for k in order:      # the loudest moments, far enough apart to be steps of their own
        if e[k] < e[order[0]] * 0.05 or len(taken) >= 60: break
        if all(abs(k - q) > 76 for q in taken): taken.append(k)
    found = []
    for k in taken:
        a = k
        while a > max(0, k - 24) and e[a - 1] > e[k] * 0.16: a -= 1
        s = int((a * 0.005 - 0.006) * RATE); n = int(long * RATE)
        if s < 0 or s + n > len(x): continue
        found.append(x[s:s + n])
    loud = np.array([heard(f) for f in found]); mid = np.median(loud); best = np.argsort(np.abs(np.log(loud / mid)))[:count]; return [soft(found[b]) / heard(found[b]) * 0.12 * np.clip(loud[b] / mid, 0.8, 1.25) for b in sorted(best)]
def write(name, clips, rate, bits, level):
    """level: how loud every clip is, for the engine."""
    out, spots, t = [np.zeros(int(GAP * RATE))], {}, GAP
    for kind, x, tail in clips: out += [x, np.zeros(int(GAP * RATE))]; spots.setdefault(kind, []).append([round(t, 4), round((len(x) - tail) / RATE, 4)]); t = sum(map(len, out)) / RATE
    x = np.concatenate(out); peak = np.abs(x).max(); x *= 0.97 / peak; print(f'{name}: {len(x) / RATE:.1f} s, peak {peak:.2f}')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-map_metadata', '-1', '-fflags', '+bitexact', '-ar', str(rate), '-c:a', 'libmp3lame', '-b:a', bits, '-compression_level', '0', HERE / f'{name}.mp3'], input=x.astype(np.float32).tobytes(), check=True); return {'level': round(level * 0.97 / peak, 4), 'spots': spots}

if __name__ == '__main__':
    ids = {v[0] for v in STEPS.values()} | {o[1] for o in ONCE + LOOPS}
    with ThreadPoolExecutor(6) as pool: SOUND.update(zip(ids, pool.map(fetch, ids)))
    cut = {k: steps(*v) for k, v in STEPS.items()}
    # On a roof the grit of the shingles lies over a hollow deck.
    low = [sosfiltfilt(butter(2, 420, 'low', fs=RATE, output='sos'), d) for d in cut['deck']]; cut['roof'] = [a * 0.75 + b[:len(a)] * 0.9 for a, b in zip(cut['asphalt'], low)]
    once = []
    for name, i, a, b, lo, hi in ONCE: x = quiet(band(SOUND[i], lo, hi))[int(a * RATE):int(b * RATE)]; once.append((name, soft(x, 0.012, 0.09) / heard(x) * 0.12, 0))
    for name, i, a, b, lo, hi in LOOPS:      # a little of the beginning follows once more, for browsers that start a file late
        fade = int(0.5 * RATE); x = band(SOUND[i], lo, hi)[int(a * RATE):int(b * RATE) + fade]; n = len(x) - fade; k = np.sqrt(np.linspace(0, 1, fade)); y = x[:n].copy(); y[:fade] = x[:fade] * k + x[n:] * k[::-1]; tail = int(0.07 * RATE); once.append((name, np.concatenate([y, y[:tail]]) / heard(y) * 0.12, tail))
    spots = {'steps': write('steps', [(k, x, 0) for k, all in cut.items() for x in all], 32000, '48k', 0.12), 'around': write('around', once, 24000, '40k', 0.12)}
    (HERE / 'clips.json').write_text('{\n' + ',\n'.join(f' "{f}": {{ "level": {s["level"]}, "spots": {{\n' + ',\n'.join(f'  "{k}": {json.dumps(v)}' for k, v in s["spots"].items()) + '\n }}' for f, s in spots.items()) + '\n}\n')
