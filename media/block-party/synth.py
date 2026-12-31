"""The instruments of Block Party: everything is made from numbers, nothing is a recording. Used by make.py."""
import numpy as np
from numba import njit
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d
R = 44100
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)


@njit(cache=True)
def _blep(t, dt):
    if t < dt: t /= dt; return t + t - t * t - 1
    if t > 1 - dt: t = (t - 1) / dt; return t * t + t + t + 1
    return 0.0


@njit(cache=True)
def _osc(f, n, phase, kind, width, vib, vibrate_from, glide):
    """kind 0: saw, 1: pulse, 2: triangle, 3: sine. glide: how many semitones off it starts, gone after 40 ms."""
    out = np.empty(n); p = phase
    for i in range(n):
        t = i / R; k = f
        if vib > 0 and t > vibrate_from: k *= 2 ** (vib * min(1.0, (t - vibrate_from) / 0.15) * np.sin(2 * np.pi * 5.6 * t) / 12)
        if glide != 0: k *= 2 ** (glide * np.exp(-t / 0.014) / 12)
        dt = k / R
        if kind == 0: v = 2 * p - 1 - _blep(p, dt)
        elif kind == 1:
            q = (p + 1 - width) % 1.0; v = (1.0 if p < width else -1.0) + _blep(p, dt) - _blep(q, dt) + 1 - 2 * width
        elif kind == 2: v = 4 * abs(p - 0.5) - 1
        else: v = np.sin(2 * np.pi * p)
        out[i] = v; p += dt
        if p >= 1: p -= 1
    return out


@njit(cache=True)
def _lowpass(x, fc, q):
    """A filter whose frequency may change at every sample. fc: as long as x."""
    a = b = 0.0; out = np.empty(len(x)); k = 1 / q
    for i in range(len(x)):
        g = np.tan(np.pi * min(fc[i], 19000.0) / R); h = 1 / (1 + g * (g + k)); v3 = x[i] - b; v1 = h * a + g * h * v3; v2 = b + g * v1; a = 2 * v1 - a; b = 2 * v2 - b; out[i] = v2
    return out


@njit(cache=True)
def _bandpass(x, fc, q):
    a = b = 0.0; out = np.empty(len(x)); k = 1 / q; g = np.tan(np.pi * fc / R); h = 1 / (1 + g * (g + k))
    for i in range(len(x)): v3 = x[i] - b; v1 = h * a + g * h * v3; v2 = b + g * v1; a = 2 * v1 - a; b = 2 * v2 - b; out[i] = v1 * k
    return out


def env(n, a, d, s, r):
    """Attack, decay to s, and release after n samples. In seconds."""
    m = n + int(r * R); t = np.arange(m) / R; hold = n / R; e = np.minimum(t / a, 1) * (s + (1 - s) * np.exp(-np.maximum(t - a, 0) / d)); last = min(hold / a, 1) * (s + (1 - s) * np.exp(-max(hold - a, 0) / d))
    off = t > hold; e[off] = last * np.exp(-(t[off] - hold) / (r / 4.5)); e[-200:] *= np.linspace(1, 0, 200); return e


def pan(x, p): return np.stack([x * np.cos(p * np.pi / 2), x * np.sin(p * np.pi / 2)], 1) * 1.414
def spread(n, voices, make, seed):
    """Several slightly different voices from left to right."""
    out = np.zeros((n, 2)); rng = np.random.default_rng(seed)
    for v in range(voices): out += pan(make((v - (voices - 1) / 2) / max(1, (voices - 1) / 2), rng.random()), 0.5 + 0.42 * ((v % 2) * 2 - 1) * (v // 2 + 1) / (voices // 2 + 1) if voices > 1 else 0.5)
    return out / np.sqrt(voices)
def filtered(x, fc, q=0.8): return np.stack([_lowpass(x[:, c].copy(), fc, q) for c in (0, 1)], 1)


def saws(m, long, *, voices=7, detune=0.16, bright=6000, dark=1200, close=0.18, q=0.8, a=0.004, d=0.4, s=0.6, r=0.12, vib=0.0, glide=0.0, seed=0):
    """The big one: many saws a little out of tune with each other. bright, dark, close: the filter falls from one to the other in that time."""
    n = int(long * R); e = env(n, a, d, s, r); k = len(e); x = spread(k, voices, lambda u, p: _osc(hz(m + u * detune), k, p, 0, 0.5, vib, 0.12, glide), seed + int(m)); t = np.arange(k) / R
    return filtered(x, dark + (bright - dark) * np.exp(-t / close), q) * e[:, None]
def pulse(m, long, *, width=0.5, bright=7000, dark=3000, close=0.1, a=0.002, d=0.15, s=0.5, r=0.05, vib=0.0, at=0.5, glide=0.0, voices=1, detune=0.06):
    n = int(long * R); e = env(n, a, d, s, r); k = len(e); t = np.arange(k) / R; x = spread(k, voices, lambda u, p: _osc(hz(m + u * detune), k, p if voices > 1 else 0.0, 1, width, vib, 0.1, glide), int(m)) if voices > 1 else pan(_osc(hz(m), k, 0.0, 1, width, vib, 0.1, glide), at)
    return filtered(x, dark + (bright - dark) * np.exp(-t / close), 0.75) * e[:, None]
def bell(m, long, at=0.5):
    """A bright pluck between a piano and a kalimba."""
    k = int((long + 0.5) * R); t = np.arange(k) / R; f = hz(m); mod = np.sin(2 * np.pi * f * 2 * t) * 1.6 * np.exp(-t / 0.09) + np.sin(2 * np.pi * f * 7 * t) * 0.35 * np.exp(-t / 0.03)
    x = (np.sin(2 * np.pi * f * t + mod) + 0.35 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.12)) * np.exp(-t / (0.16 + long * 0.35)) * np.minimum(t / 0.002, 1); x[-400:] *= np.linspace(1, 0, 400); return pan(x, at)
FORMANTS = {"ah": (780, 1180, 2700, 3500), "oh": (460, 860, 2600, 3300), "eh": (520, 1750, 2550, 3500), "oo": (330, 800, 2300, 3200)}
def voice(m, long, vowel="ah", glide=-1.5, seed=0):
    """A sung syllable, or close enough for a dance floor."""
    n = int(long * R); e = env(n, 0.012, 0.3, 0.75, 0.09); k = len(e); x = spread(k, 3, lambda u, p: _osc(hz(m + u * 0.07), k, p, 0, 0.5, 0.22, 0.16, glide), seed + int(m)); out = np.zeros_like(x)
    for f, g, q in zip(FORMANTS[vowel], (1.0, 0.75, 0.42, 0.25), (6, 8, 10, 11)):
        for c in (0, 1): out[:, c] += _bandpass(x[:, c].copy(), f, q) * g
    return (out * 1.9 + x * 0.05) * e[:, None]
def low(m, long, *, grit=0.5, bright=900, d=0.25, s=0.7, q=1.1):
    """Bass: a sine for the stomach and a saw for small speakers."""
    n = int(long * R); e = env(n, 0.004, d, s, 0.04); k = len(e); t = np.arange(k) / R; f = hz(m); sub = np.sin(2 * np.pi * f * t); saw = _osc(f, k, 0.0, 0, 0.5, 0, 0, 0) + 0.7 * _osc(hz(m + 12.07), k, 0.3, 1, 0.4, 0, 0, 0)
    x = sub * 0.85 + _lowpass(saw, 180 + bright * np.exp(-t / 0.09), q) * grit; return pan(np.tanh(x * 1.5) / 1.2 * e, 0.5)


# ------------------------------------------------ drums

def noise(n, seed): return np.random.default_rng(seed).normal(size=n) * 0.35
def band(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], "bandpass", fs=R, output="sos"), x)
def high(x, f, order=4): return sosfilt(butter(order, f, "highpass", fs=R, output="sos"), x, axis=0)
def kick(top=190, end=47, long=0.34, click=0.5):
    n = int(long * R); t = np.arange(n) / R; f = end + (top - end) * np.exp(-t / 0.028) + 900 * np.exp(-t / 0.0035); x = np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t / 0.15) * np.minimum(1, (long - t) / 0.05)
    x += band(noise(n, 5), 2200, 8000) * np.exp(-t / 0.004) * click * 2; return pan(np.tanh(x * 2.1) * 0.95, 0.5)
def clap(seed=1, long=0.26):
    n = int(long * R); t = np.arange(n) / R; e = sum(np.where(t >= d, np.exp(-(t - d) / 0.006), 0) for d in (0, 0.011, 0.021)) * 0.7 + np.where(t >= 0.03, np.exp(-(t - 0.03) / 0.07), 0); l, r = (band(noise(n, seed + k), 900, 5200) for k in (0, 1)); m = (l + r) / 2
    return np.stack([m * 0.7 + l * 0.5, m * 0.7 + r * 0.5], 1) * e[:, None] * 2.6
def snare(seed=3, long=0.24, tone=185):
    n = int(long * R); t = np.arange(n) / R; x = np.sin(2 * np.pi * (tone * t + 1.6 * (1 - np.exp(-t / 0.02)))) * np.exp(-t / 0.06) * 0.9; y = high(noise(n, seed), 1400, 2) * np.exp(-t / 0.075) * 1.5; return pan(np.tanh((x + y) * 1.4), 0.5)
def hat(seed=7, long=0.05, at=0.58):
    n = int(max(0.05, long * 3) * R); t = np.arange(n) / R; m = sum(np.sign(np.sin(2 * np.pi * f * t)) for f in (3170, 4210, 5430, 6789, 8123, 9561)) * 0.05; return pan(high(noise(n, seed) + m, 7600) * np.exp(-t / long) * np.minimum(1, (n / R - t) / 0.01) * 1.3, at)
def shaker(seed=9, at=0.35): n = int(0.09 * R); t = np.arange(n) / R; return pan(band(noise(n, seed), 5000, 11000) * np.sin(np.pi * np.clip(t / 0.09, 0, 1)) ** 2, at)
def tom(m, at=0.5): n = int(0.3 * R); t = np.arange(n) / R; f = hz(m) * (1 + 0.9 * np.exp(-t / 0.03)); return pan(np.tanh(np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t / 0.11) * 1.6), at)
def crash(long=2.2, seed=11):
    n = int(long * R); t = np.arange(n) / R; m = sum(np.sin(2 * np.pi * f * t + f) for f in (3312, 4127, 5241, 6373, 7819, 9127)) * 0.025; return np.stack([high(noise(n, seed + c) + m, 3800) * np.exp(-t / (long * 0.24)) * np.minimum(1, (long - t) / 0.2) for c in (0, 1)], 1)
def boom(): n = int(1.6 * R); t = np.arange(n) / R; f = 34 + 70 * np.exp(-t / 0.12); return pan(np.tanh(np.sin(2 * np.pi * np.cumsum(f) / R) * 1.5) * np.exp(-t / 0.42) * np.minimum(1, (1.6 - t) / 0.2), 0.5)
def riser(long, seed=13):
    n = int(long * R); t = np.arange(n) / R; k = t / long; out = np.stack([_lowpass(high(noise(n, seed + c), 500, 2), 400 * (30 ** k), 1.6) for c in (0, 1)], 1); s = _osc(110.0, n, 0, 0, 0.5, 0, 0, 0) * 0
    sweep = np.sin(2 * np.pi * np.cumsum(220 * 8 ** (k ** 1.4)) / R) * 0.12; return (out + pan(sweep + s, 0.5)) * (k ** 1.7)[:, None]
def fall(long=1.2, seed=17): return riser(long, seed)[::-1]


# ------------------------------------------------ the desk

class Mix:
    def __init__(self, seconds): self.n = int(seconds * R); self.bus = {}
    def put(self, bus, at, sound, gain=1.0):
        b = self.bus.setdefault(bus, np.zeros((self.n, 2))); i = int(round(at * R)); a = max(0, -i); m = min(len(sound), self.n - i)
        if m > a: b[i + a:i + m] += sound[a:m] * gain
    def __getitem__(self, k): return self.bus.setdefault(k, np.zeros((self.n, 2)))
def room(x, long=1.6, dull=5200, seed=21, early=0.012):
    n = int(long * R); t = np.arange(n) / R; ir = np.random.default_rng(seed).normal(size=(n, 2)) * np.exp(-t / (long / 6.2))[:, None]; ir = sosfilt(butter(1, [240, dull], "bandpass", fs=R, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); d = int(early * R)
    out = fftconvolve(x, ir, axes=0)[:len(x)]; return np.concatenate([np.zeros((d, 2)), out[:-d]])
def echo(x, step, back=0.42, times=5, dull=4200):
    """From side to side."""
    out = np.zeros_like(x); y = sosfilt(butter(1, [300, dull], "bandpass", fs=R, output="sos"), x, axis=0)
    for k in range(1, times + 1): d = int(step * k * R); z = y[:-d] * back ** k; out[d:] += np.stack([z.mean(1) * (1.3 if k % 2 else 0.35), z.mean(1) * (0.35 if k % 2 else 1.3)], 1)
    return out
def eq(x, points):
    """points: (frequency, decibels), joined by lines."""
    n = len(x); f = np.fft.rfftfreq(n, 1 / R); g = np.interp(np.log2(np.maximum(f, 10)), [np.log2(p[0]) for p in points], [p[1] for p in points]); return np.fft.irfft(np.fft.rfft(x, axis=0) * (10 ** (g / 20))[:, None], n, axis=0)
def duck(n, kicks, deep, back=0.23):
    """How everything else makes room for the kick."""
    g = np.ones(n); m = int(back * R); shape = 1 - deep * (1 - (np.arange(m) / m) ** 1.6)
    for k in kicks: i = int(k * R); j = min(m, n - i); g[i:i + j] = np.minimum(g[i:i + j], shape[:j])
    return np.minimum(g, 1)[:, None] if n else g
def master(x, loud, top=0.89):
    """loud: how hard it is pushed against the ceiling."""
    x = high(x, 28, 2); x = x / np.sqrt((x ** 2).mean()) * loud; x = np.tanh(x * 0.9) / 0.9 * 0.6 + x * 0.4; peak = maximum_filter1d(np.abs(x).max(1), int(0.006 * R)); g = np.minimum(1, top / np.maximum(peak, 1e-9)); g = -maximum_filter1d(-g, int(0.006 * R)); g = uniform_filter1d(g, int(0.006 * R)); return np.clip(x * g[:, None], -0.97, 0.97)
