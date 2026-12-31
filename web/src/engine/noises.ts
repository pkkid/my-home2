// Sounds that are made from numbers: how each one is put together. It takes a moment, so a helper does it beside the picture (sound.worker.ts).
const TAU = Math.PI * 2;

/** One-pole filters. low keeps what is below the frequency, high what is above it. */
const low = (a: Float32Array, f: number, rate: number) => {
  const k = 1 - Math.exp((-TAU * f) / rate);
  let y = 0;
  for (let i = 0; i < a.length; i++) a[i] = y += (a[i] - y) * k;
  return a;
};
const high = (a: Float32Array, f: number, rate: number) => {
  const k = 1 - Math.exp((-TAU * f) / rate);
  let y = 0;
  for (let i = 0; i < a.length; i++) {
    y += (a[i] - y) * k;
    a[i] -= y;
  }
  return a;
};
const noise = (n: number) => Float32Array.from({ length: n }, () => Math.random() * 2 - 1);
/** Makes the end flow into the beginning. */
const loop = (a: Float32Array, fade: number) => {
  const n = a.length - fade;
  const b = a.slice(0, n);
  for (let i = 0; i < fade; i++) {
    const k = i / fade;
    b[i] = a[i] * Math.sqrt(k) + a[n + i] * Math.sqrt(1 - k);
  }
  return b;
};
/** The small bubbles that make water sound like water: short tones that rise a little as they die away. */
function bubbles(a: Float32Array, rate: number, count: number, lowest: number, highest: number, loud: number) {
  for (let q = 0; q < count; q++) {
    const at = Math.floor(Math.random() * a.length);
    const f = lowest * (highest / lowest) ** Math.random();
    const last = 0.012 + (9 / f) * Math.random();
    const v = loud * Math.random() ** 2;
    const n = Math.floor(last * 5 * rate);
    for (let i = 0; i < n; i++) {
      const t = i / rate;
      a[(at + i) % a.length] += v * Math.sin(TAU * f * t * (1 + t * 3)) * Math.exp(-t / last) * Math.min(1, i / 40);
    }
  }
  return a;
}
export const level = (a: Float32Array) => {
  let m = 0;
  for (const v of a) m = Math.max(m, Math.abs(v));
  if (m) for (let i = 0; i < a.length; i++) a[i] /= m;
  return a;
};
const ring = (rate: number, seconds: number, tones: [number, number, number][]) =>
  Float32Array.from({ length: Math.floor(rate * seconds) }, (_, i) =>
    tones.reduce((s, [f, v, last]) => s + v * Math.sin((TAU * f * i) / rate) * Math.exp(-i / rate / last), 0),
  );
const mix = (...all: Float32Array[]) => {
  const out = new Float32Array(Math.max(...all.map(a => a.length)));
  for (const a of all) for (let i = 0; i < a.length; i++) out[i] += a[i];
  return out;
};
const scale = (a: Float32Array, v: number | ((t: number) => number), rate = 1) => {
  for (let i = 0; i < a.length; i++) a[i] *= typeof v === 'number' ? v : v(i / rate);
  return a;
};

/** A throat: a hum of many tones, of which a mouth lets some through. f: how high, over time. mouth: pairs of how high and how wide. */
function voice(r: number, seconds: number, f: (t: number) => number, mouth: [number, number, number][], top = 26) {
  const out = new Float32Array(Math.floor(r * seconds));
  let a = 0;
  for (let i = 0; i < out.length; i++) {
    const h = f(i / r);
    a += (TAU * h) / r;
    let s = 0;
    for (let k = 1; k <= top && k * h < 3600; k++) {
      let v = 0;
      for (const [c, w, l] of mouth) v += l * Math.exp(-(((k * h - c) / w) ** 2));
      if (v > 0.01) s += (v / Math.sqrt(k)) * Math.sin(a * k + k * k);
    }
    out[i] = s;
  }
  return out;
}

export const MAKE = {
  // What a body says when nobody cares for it (woes.ts): an empty stomach, a dry cough, a yawn, short breath. Then the flies, and two sounds from the bathroom.
  growl: r =>
    scale(
      bubbles(
        scale(
          voice(r, 1.5, t => 58 + 26 * Math.sin(t * 4.1) + 9 * Math.sin(t * 13), [
            [130, 90, 1],
            [310, 90, 0.4],
          ]),
          t => 0.55 + 0.45 * Math.sin(t * 27 + 3 * Math.sin(t * 5)),
          r,
        ),
        r,
        34,
        70,
        210,
        0.9,
      ),
      t => Math.min(1, t * 5) * Math.min(1, (1.5 - t) * 2.5),
      r,
    ),
  cough: r => {
    const out = new Float32Array(Math.floor(r * 0.85));
    for (const [at, v] of [
      [0, 1],
      [0.36, 0.75],
    ]) {
      const a = mix(
        scale(
          high(low(noise(r * 0.3), 2300, r), 380, r),
          t => 2.6 * Math.min(1, t * 260) * (Math.exp(-t / 0.035) + 0.3 * Math.exp(-t / 0.1)),
          r,
        ),
        scale(
          voice(r, 0.3, t => 190 - 230 * t, [
            [620, 260, 0.3],
            [1250, 300, 0.2],
          ]),
          t => Math.min(1, t * 90) * Math.exp(-t / 0.05),
          r,
        ),
      );
      const n = Math.floor(at * r);
      for (let i = 0; i < a.length && n + i < out.length; i++) out[n + i] += v * a[i];
    }
    return out;
  },
  yawn: r => {
    const long = 2.1;
    const up = (t: number) => Math.min(1, Math.max(0, (t - 0.55) / 0.35)) * Math.min(1, Math.max(0, (long - t) / 0.9));
    return mix(
      scale(
        voice(r, long, t => 150 + 85 * Math.sin(Math.PI * Math.min(1, Math.max(0, t - 0.4) / 1.5)) ** 1.5 - 18 * t, [
          [640, 240, 0.55],
          [1050, 220, 0.3],
          [260, 160, 0.4],
        ]),
        up,
        r,
      ),
      scale(
        high(low(noise(r * long), 1500, r), 420, r),
        t => (t < 0.6 ? 0.55 * Math.sin((Math.PI * t) / 0.6) : 0.35 * up(t)),
        r,
      ),
    );
  },
  pant: r =>
    scale(
      high(low(noise(r * 0.95), 1900, r), 480, r),
      t =>
        t < 0.38
          ? 0.6 * Math.sin((Math.PI * t) / 0.38)
          : t < 0.46
            ? 0
            : Math.sin(Math.PI * Math.min(1, (t - 0.46) / 0.49)) ** 0.8,
      r,
    ),
  buzz: r => {
    const n = r * 3;
    const out = new Float32Array(n);
    for (const [f, v, w] of [
      [196, 0.5, 1],
      [213, 0.35, 2],
      [181, 0.3, 3],
    ]) {
      let a = 0;
      for (let i = 0; i < n; i++) {
        const t = i / r;
        a += (TAU * f) / r;
        const p = a + 5 * Math.sin((TAU * t * w) / 3);
        out[i] +=
          v *
          (0.6 + 0.4 * Math.sin((TAU * t * (w + 1)) / 3)) *
          (Math.sin(p) + 0.6 * Math.sin(2 * p) + 0.4 * Math.sin(3 * p) + 0.25 * Math.sin(5 * p));
      }
    }
    return out;
  }, // whole turns in three seconds, so that nobody hears it start over
  tinkle: r =>
    scale(
      bubbles(scale(high(low(noise(r * 2.9), 4200, r), 900, r), 0.1), r, 430, 520, 1900, 0.6),
      t => Math.min(1, t * 3) * (t < 2.1 ? 1 : t < 2.25 ? 0.15 : t < 2.6 ? 0.6 * (1 - (t - 2.25) / 0.35) : 0),
      r,
    ),
  toot: r =>
    scale(
      voice(r, 0.5, t => 128 + 60 * t * t * 4 - 50 * Math.max(0, t - 0.36) * 4 + 5 * Math.sin(t * 90), [
        [330, 200, 0.8],
        [760, 260, 0.35],
      ]),
      t => Math.min(1, t * 40) * Math.min(1, (0.5 - t) * 12),
      r,
    ),
  // Fireworks far away: a mortar with a thin hiss behind it, a deep burst that rolls off the woods, and sparks that crackle. A rubber stamp on a pad of paper, and a pen that crosses something out.
  lift: r => {
    const a = scale(low(low(noise(r * 1.3), 320, r), 320, r), t => 3.2 * Math.exp(-t / 0.05), r);
    const hiss = scale(
      high(low(noise(r * 1.3), 4200, r), 1600, r),
      t => 0.16 * Math.min(1, t / 0.15) * Math.exp(-t / 0.5),
      r,
    );
    return mix(a, hiss);
  },
  burst: r => {
    const n = r * 2.6;
    const crack = scale(low(noise(n), 1500, r), t => 0.7 * Math.exp(-t / 0.028), r);
    const boom = scale(low(low(noise(n), 95, r), 95, r), t => 9 * Math.min(1, t / 0.006) * Math.exp(-t / 0.22), r);
    const roll = scale(
      low(low(noise(n), 150, r), 150, r),
      t => 1.5 * Math.min(1, t / 0.4) * Math.exp(-t / 0.6) * (0.7 + 0.3 * Math.sin(t * 13)),
      r,
    );
    return mix(crack, boom, roll);
  },
  crackling: r => {
    const n = Math.floor(r * 1.7);
    const out = new Float32Array(n);
    for (let k = 0; k < 130; k++) {
      const a = scale(high(noise(r * 0.007), 1500, r), t => Math.exp(-t / 0.0013), r);
      const at = Math.floor(n * (0.05 + 0.9 * Math.random() ** 0.8));
      const v = (0.2 + 0.8 * Math.random() ** 2) * (1 - (at / n) * 0.7);
      for (let i = 0; i < a.length && at + i < n; i++) out[at + i] += a[i] * v;
    }
    return out;
  },
  stamp: r =>
    mix(
      ring(r, 0.3, [
        [118, 1, 0.05],
        [205, 0.6, 0.03],
        [390, 0.25, 0.014],
      ]),
      scale(low(noise(r * 0.05), 1900, r), t => 1.2 * Math.exp(-t / 0.009), r),
    ),
  pen: r =>
    scale(
      high(low(noise(r * 0.42), 5200, r), 1300, r),
      t => Math.sin(Math.PI * Math.min(1, t / 0.42)) ** 0.6 * (0.75 + 0.25 * Math.sin(t * 150)),
      r,
    ),
  leaf: r => {
    const n = r * 0.5;
    const sweep = scale(
      high(low(noise(n), 3400, r), 700, r),
      t => Math.sin(Math.PI * Math.min(1, t / 0.46)) ** 1.6 * (0.7 + 0.3 * Math.sin(t * 61 + Math.sin(t * 23) * 2)),
      r,
    );
    const flop = scale(
      low(noise(n), 900, r),
      t => (t < 0.33 ? 0 : 1.1 * Math.min(1, (t - 0.33) / 0.006) * Math.exp(-(t - 0.33) / 0.028)),
      r,
    );
    return mix(sweep, flop);
  }, // a page of old paper that is turned
  // Kitchen appliances at work, a kernel that pops in its bag, coins in a piggy bank, and a plush toy with a squeaker in it.
  microwave: r =>
    loop(
      mix(
        ring(r, 4.4, [
          [120, 0.5, 1e6],
          [240, 0.2, 1e6],
          [360, 0.1, 1e6],
          [480, 0.05, 1e6],
        ]),
        scale(low(noise(r * 4.4), 900, r), 0.5),
      ),
      r * 0.4,
    ),
  warmth: r => {
    const n = Math.floor(r * 4);
    const out = loop(mix(ring(r, 4.4, [[120, 0.12, 1e6]]), scale(low(noise(r * 4.4), 500, r), 0.2)), r * 0.4);
    for (const at of [0.7, 1.9, 2.3, 3.4]) {
      const a = ring(r, 0.03, [
        [2900, 0.5, 0.004],
        [1500, 0.4, 0.006],
      ]);
      const from = Math.floor(at * r);
      for (let i = 0; i < a.length && from + i < n; i++) out[from + i] += a[i] * 0.5;
    }
    return out;
  },
  fan: r =>
    loop(
      mix(
        scale(high(low(noise(r * 4.4), 1500, r), 220, r), 1),
        ring(r, 4.4, [
          [96, 0.06, 1e6],
          [192, 0.05, 1e6],
        ]),
      ),
      r * 0.4,
    ),
  pop: r =>
    mix(
      ring(r, 0.09, [
        [420, 0.9, 0.009],
        [900, 0.5, 0.005],
      ]),
      scale(low(noise(r * 0.04), 2100, r), t => 1.1 * Math.exp(-t / 0.005), r),
    ),
  coins: r => {
    const out = new Float32Array(Math.floor(r * 0.42));
    for (let k = 0; k < 15; k++) {
      const f = 2300 + 2600 * Math.random();
      const a = ring(r, 0.09, [
        [f, 0.5, 0.014],
        [f * 1.63, 0.3, 0.008],
        [560, 0.35, 0.01],
      ]);
      const at = Math.floor(r * (0.004 + 0.3 * Math.random() ** 1.3));
      const v = 0.25 + 0.75 * Math.random();
      for (let i = 0; i < a.length && at + i < out.length; i++) out[at + i] += a[i] * v;
    }
    return out;
  },
  squeak: r => {
    const n = Math.floor(r * 0.42);
    const out = new Float32Array(n);
    const air = high(low(noise(n), 5200, r), 1500, r);
    let a = 0;
    for (let i = 0; i < n; i++) {
      const t = i / r;
      const f = t < 0.2 ? 880 + 620 * Math.sin(Math.PI * Math.min(1, t / 0.24)) : 1180 - 900 * (t - 0.2);
      const v =
        t < 0.2
          ? Math.min(1, t * 60) * Math.min(1, (0.2 - t) * 45 + 0.05)
          : 0.45 * Math.min(1, (t - 0.2) * 40) * Math.min(1, (0.42 - t) * 14);
      a += (TAU * f) / r;
      out[i] =
        v * (Math.sin(a) + 0.42 * Math.sin(2 * a) + 0.25 * Math.sin(3 * a) + 0.12 * Math.sin(5 * a) + 0.22 * air[i]);
    }
    return out;
  },
  // The basement: a breaker that snaps over, the burner of the boiler, a wrench on a nut, and a stiff brush in soot.
  breaker: r =>
    mix(
      ring(r, 0.18, [
        [1450, 0.5, 0.006],
        [620, 0.8, 0.014],
        [185, 0.9, 0.03],
      ]),
      scale(low(noise(r * 0.03), 3800, r), t => 1.1 * Math.exp(-t / 0.004), r),
    ),
  burner: r =>
    loop(
      mix(
        scale(low(low(noise(r * 5), 150, r), 150, r), 3),
        scale(high(low(noise(r * 5), 900, r), 250, r), 0.3),
        ring(r, 5, [
          [60, 0.12, 1e6],
          [120, 0.07, 1e6],
        ]),
      ),
      r * 0.6,
    ),
  ratchet: r => {
    const out = new Float32Array(Math.floor(r * 0.24));
    for (let k = 0; k < 5; k++) {
      const a = ring(r, 0.03, [
        [2700, 0.5, 0.004],
        [1250, 0.5, 0.006],
      ]);
      const at = Math.floor(r * 0.036 * k);
      for (let i = 0; i < a.length && at + i < out.length; i++) out[at + i] += a[i] * (0.6 + 0.1 * k);
    }
    return out;
  },
  brushing: r =>
    loop(
      scale(high(low(noise(r * 2.7), 5200, r), 900, r), t => 0.25 + 0.75 * Math.abs(Math.sin(t * 7)), r),
      r * 0.2,
    ),
  // Dry flakes in a tin: many tiny grains, soon over.
  // A washer turns its load to and fro in water; a dryer hums, and the clothes fall over and over; and three soft notes say that they are ready.
  washing: r => {
    const n = Math.floor(r * 4.8);
    const water = high(low(noise(n + r * 0.5), 900, r), 180, r);
    const out = loop(mix(water, scale(low(noise(n + r * 0.5), 140, r), 0.7)), r * 0.5);
    return scale(
      out,
      t => {
        const k = (t % 1.2) / 1.2;
        return 0.25 + 0.75 * Math.sin(Math.PI * Math.min(1, k * 1.35)) ** 2;
      },
      r,
    );
  },
  drying: r => {
    const n = r * 4;
    const out = loop(
      mix(
        low(low(noise(n + r * 0.4), 480, r), 480, r),
        ring(r, 4.4, [
          [59, 0.05, 1e6],
          [118, 0.06, 1e6],
        ]),
      ),
      r * 0.4,
    );
    const fall = low(noise(r * 0.12), 170, r);
    for (let k = 0; k < 4; k++) {
      const at = Math.floor(r * (k + 0.2));
      for (let i = 0; i < fall.length && at + i < out.length; i++)
        out[at + i] += 2.4 * fall[i] * Math.sin((Math.PI * i) / fall.length);
    }
    return out;
  },
  ready: r => {
    const out = new Float32Array(Math.floor(r * 2.2));
    for (const [at, f] of [
      [0, 784],
      [0.24, 988],
      [0.48, 1175],
    ]) {
      const a = ring(r, 1.5, [
        [f, 0.5, 0.32],
        [f * 2, 0.12, 0.16],
      ]);
      const from = Math.floor(r * at);
      for (let i = 0; i < a.length && from + i < out.length; i++) out[from + i] += a[i] * Math.min(1, i / (r * 0.008));
    }
    return out;
  },
  shake: r => {
    const out = new Float32Array(Math.floor(r * 0.26));
    for (let k = 0; k < 90; k++) {
      const a = ring(r, 0.02, [[2600 + 3800 * Math.random(), 0.5, 0.0016]]);
      const at = Math.floor(r * (0.004 + 0.17 * Math.random() ** 1.5));
      const v = 0.2 + 0.8 * Math.random();
      for (let i = 0; i < a.length && at + i < out.length; i++) out[at + i] += a[i] * v;
    }
    return out;
  },
  // Cereal that falls into a bowl: hundreds of small dry knocks on china.
  cereal: r => {
    const n = Math.floor(r * 1.6);
    const out = new Float32Array(n);
    for (let k = 0; k < 210; k++) {
      const a = ring(r, 0.03, [
        [1500 + 1900 * Math.random(), 0.5, 0.0022],
        [420 + 260 * Math.random(), 0.5, 0.004],
      ]);
      const at = Math.floor(Math.random() * n);
      const v = 0.15 + 0.85 * Math.random() ** 2;
      for (let i = 0; i < a.length; i++) out[(at + i) % n] += a[i] * v;
    }
    return out;
  },
  faucet: r => loop(bubbles(scale(high(low(noise(r * 4), 5200, r), 900, r), 0.5), r, 900, 500, 2600, 0.32), r * 0.4),
  tub: r => loop(bubbles(scale(high(low(noise(r * 5), 2200, r), 160, r), 1), r, 1500, 180, 1100, 0.42), r * 0.4),
  shower: r => loop(bubbles(scale(high(low(noise(r * 4), 7500, r), 1300, r), 0.8), r, 1400, 1200, 4200, 0.16), r * 0.4),
  click: r =>
    mix(
      ring(r, 0.05, [
        [2300, 0.6, 0.004],
        [950, 0.8, 0.007],
        [240, 0.5, 0.012],
      ]),
      scale(noise(r * 0.006), t => 0.6 * Math.exp(-t / 0.0015), r),
    ),
  crack: r =>
    mix(
      ring(r, 0.2, [
        [3100, 0.5, 0.012],
        [1750, 0.6, 0.02],
        [820, 0.5, 0.018],
      ]),
      scale(high(noise(r * 0.5), 1800, r), t => (t < 0.03 ? 1 : 0.55 * Math.exp(-(t - 0.03) / 0.11)), r),
    ),
  fizz: r =>
    bubbles(
      scale(high(noise(r * 3.5), 4200, r), t => 0.5 * Math.exp(-t / 0.9), r),
      r,
      700,
      2500,
      8000,
      0.25,
    ),
  sip: r =>
    scale(
      bubbles(new Float32Array(Math.floor(r * 0.7)), r, 26, 130, 420, 1),
      t => Math.min(1, t * 8) * Math.min(1, (0.7 - t) * 6),
      r,
    ),
  // A shoe on a hollow aluminum rung, and both sections of the ladder knocking against each other.
  rung: r =>
    mix(
      ring(r, 0.22, [
        [410, 0.8, 0.03],
        [1130, 0.4, 0.022],
        [2270, 0.16, 0.012],
        [170, 0.7, 0.02],
      ]),
      scale(low(noise(r * 0.02), 3000, r), t => 0.7 * Math.exp(-t / 0.004), r),
    ),
  rattle: r => {
    const out = new Float32Array(Math.floor(r * 0.7));
    for (const [at, v, up] of [
      [0, 0.7, 1],
      [0.07, 0.4, 1.31],
      [0.16, 0.9, 0.92],
      [0.21, 0.35, 1.18],
      [0.33, 0.5, 1.05],
      [0.41, 0.2, 1.4],
    ]) {
      const a = ring(r, 0.25, [
        [620 * up, 0.6, 0.035],
        [1490 * up, 0.5, 0.028],
        [3150 * up, 0.25, 0.014],
        [230 * up, 0.5, 0.02],
      ]);
      const n = Math.floor(at * r);
      for (let i = 0; i < a.length && n + i < out.length; i++) out[n + i] += a[i] * v;
    }
    return out;
  },
  clink: r =>
    ring(r, 0.35, [
      [2750, 0.5, 0.05],
      [4600, 0.35, 0.03],
      [1240, 0.4, 0.03],
      [310, 0.6, 0.02],
    ]),
  // Thin empty metal: many short tones that do not belong together, and a hollow one below them.
  clatter: r =>
    mix(
      ring(r, 0.4, [
        [1130, 0.7, 0.035],
        [1870, 0.55, 0.045],
        [2690, 0.5, 0.03],
        [3950, 0.4, 0.022],
        [5620, 0.3, 0.014],
        [470, 0.5, 0.02],
      ]),
      scale(high(noise(r * 0.05), 1500, r), t => 0.5 * Math.exp(-t / 0.006), r),
    ),
  thud: r =>
    mix(
      ring(r, 0.16, [
        [210, 1, 0.022],
        [340, 0.5, 0.014],
      ]),
      scale(low(noise(r * 0.03), 2600, r), t => 1.4 * Math.exp(-t / 0.005), r),
    ),
  // A drop into a bucket with a little water in it: a short tone that rises, and the metal around it.
  plink: r => {
    const out = ring(r, 0.42, [
      [1480, 0.22, 0.05],
      [2210, 0.12, 0.04],
      [640, 0.2, 0.035],
      [3300, 0.05, 0.02],
    ]);
    let a = 0;
    for (let i = 0; i < r * 0.09; i++) {
      const t = i / r;
      a += (2 * Math.PI * (720 + 9000 * t)) / r;
      out[i + Math.floor(r * 0.012)] += 0.8 * Math.sin(a) * Math.min(1, t * 400) * Math.exp(-t / 0.022);
    }
    return out;
  },
  // An arm that swings past, and the cloth in the air.
  swish: r =>
    scale(high(low(noise(r * 0.3), 1500, r), 320, r), t => 0.9 * Math.sin(Math.PI * Math.min(1, t / 0.3)) ** 2),
  ice: r =>
    ring(r, 0.3, [
      [3350, 0.6, 0.05],
      [5230, 0.4, 0.028],
      [2210, 0.35, 0.02],
      [6900, 0.2, 0.014],
      [640, 0.3, 0.01],
    ]),
  pour: r => loop(bubbles(scale(high(low(noise(r * 3), 3400, r), 700, r), 0.16), r, 700, 420, 1900, 0.5), r * 0.3),
  // A crust that breaks in many small steps, and a soft mouthful after it.
  bite: r => {
    const out = scale(low(noise(r * 0.42), 700, r), t => 0.9 * Math.min(1, t * 40) * Math.exp(-t / 0.09), r);
    for (let k = 0; k < 46; k++) {
      const at = Math.floor((0.02 + 0.24 * Math.random() ** 1.6) * r);
      const v = 0.2 + 0.8 * Math.random();
      const f = 900 + 2600 * Math.random();
      for (let i = 0; i < 0.012 * r && at + i < out.length; i++)
        out[at + i] +=
          v * (Math.random() * 2 - 1) * Math.exp(-i / r / 0.0022) +
          0.3 * v * Math.sin((TAU * f * i) / r) * Math.exp(-i / r / 0.003);
    }
    return out;
  },
  // The click of the spark, then the gas that catches with a soft puff.
  ignite: r =>
    mix(
      ring(r, 0.03, [
        [2900, 0.35, 0.003],
        [1300, 0.4, 0.004],
      ]),
      scale(
        low(noise(r * 0.9), 230, r),
        t => (t < 0.11 ? 0 : 6.5 * Math.min(1, (t - 0.11) * 22) * Math.exp(-(t - 0.11) / 0.16)),
        r,
      ),
    ),
  gas: r =>
    loop(mix(scale(high(low(noise(r * 5), 2600, r), 500, r), 0.35), scale(low(noise(r * 5), 170, r), 2.2)), r * 0.6),
  // The flutter of flames, with a snap now and then. Long enough that nobody hears it start over.
  crackle: r => {
    const n = r * 12;
    const slow = low(noise(n), 3, r);
    const top = slow.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    const out = low(noise(n), 260, r);
    for (let i = 0; i < n; i++) out[i] *= 0.75 * (1 + (0.8 * slow[i]) / top);
    for (let k = 0; k < 85; k++) {
      const at = Math.floor(Math.random() * n);
      const v = 0.12 + 0.75 * Math.random() ** 3;
      const last = 0.0008 + 0.004 * Math.random();
      const f = 700 + 2600 * Math.random();
      for (let i = 0; i < last * 6 * r; i++)
        out[(at + i) % n] +=
          v * ((Math.random() * 2 - 1) * 0.7 + 0.5 * Math.sin((TAU * f * i) / r)) * Math.exp(-i / r / last);
    }
    return loop(out, r * 0.5);
  },
  sizzle: r => {
    const n = r * 6;
    const slow = low(noise(n), 5, r);
    const top = slow.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    const out = high(low(noise(n), 9000, r), 2600, r);
    for (let i = 0; i < n; i++) out[i] *= 0.55 * (1 + (0.6 * slow[i]) / top);
    for (let k = 0; k < 420; k++) {
      const at = Math.floor(Math.random() * n);
      const v = 0.7 * Math.random() ** 2.4;
      const last = 0.0005 + 0.0016 * Math.random();
      for (let i = 0; i < last * 6 * r; i++) out[(at + i) % n] += v * (Math.random() * 2 - 1) * Math.exp(-i / r / last);
    }
    return loop(out, r * 0.4);
  },
  // One cylinder that fires 24 times in two seconds. Each stroke is a dull thump with a short bark from the muffler, never twice quite the same.
  engine: r => {
    const n = r * 2;
    const out = new Float32Array(n);
    const bark = high(low(noise(n), 1500, r), 240, r);
    const gap = n / 24;
    for (let k = 0; k < 24; k++) {
      const at = Math.floor(k * gap + (Math.random() - 0.5) * gap * 0.03);
      const v = 0.85 + Math.random() * 0.3;
      for (let i = 0; i < gap * 1.9; i++) {
        const t = i / r;
        const q = (at + i + n) % n;
        out[q] +=
          v *
          (Math.min(1, t * 700) *
            (0.9 * Math.sin(TAU * 62 * t) * Math.exp(-t / 0.028) +
              0.5 * Math.sin(TAU * 131 * t + 0.6) * Math.exp(-t / 0.017) +
              0.22 * Math.sin(TAU * 297 * t) * Math.exp(-t / 0.009)) +
            0.75 * bark[q] * Math.exp(-t / 0.013));
      }
    }
    const hum = high(low(noise(n + r * 0.3), 900, r), 500, r);
    const rattle = loop(hum, r * 0.3);
    for (let i = 0; i < n; i++)
      out[i] += rattle[i] * 0.12 + 0.025 * Math.sin((TAU * 411 * i) / r) + 0.018 * Math.sin((TAU * 822 * i) / r);
    return out;
  },
  starter: r =>
    scale(
      mix(
        ring(r, 0.95, [
          [172, 0.35, 1e6],
          [344, 0.25, 1e6],
          [688, 0.12, 1e6],
          [1033, 0.08, 1e6],
        ]),
        scale(high(low(noise(r * 0.95), 2400, r), 400, r), 0.4),
      ),
      t => (0.55 + 0.45 * Math.sin(TAU * 9 * t)) * Math.min(1, t * 30) * Math.min(1, (0.95 - t) * 14),
      r,
    ),
  // A small fast motor behind a rush of air, and a brush that whirrs under it.
  vacuum: r => {
    const n = r * 3;
    const air = loop(high(low(noise(n + r * 0.4), 3600, r), 420, r), r * 0.4);
    const deep = loop(low(noise(n + r * 0.4), 300, r), r * 0.4);
    for (let i = 0; i < n; i++) {
      const t = i / r;
      const hum =
        0.1 * Math.sin(TAU * 236 * t) +
        0.07 * Math.sin(TAU * 472 * t + 1) +
        0.05 * Math.sin(TAU * 1416 * t) * (1 + 0.3 * Math.sin(TAU * 5 * t)) +
        0.03 * Math.sin(TAU * 2124 * t);
      air[i] = air[i] * 0.55 + deep[i] * 0.5 + hum * (1 + 0.12 * Math.sin(TAU * 31 * t));
    }
    return air.slice(0, n);
  },
  // Water that leaves a narrow nozzle and hits the ground, and the pump that pushes it.
  jet: r =>
    loop(
      bubbles(
        mix(scale(high(low(noise(r * 4), 9000, r), 1700, r), 0.9), scale(high(low(noise(r * 4), 900, r), 200, r), 0.5)),
        r,
        900,
        1400,
        5200,
        0.12,
      ),
      r * 0.4,
    ),
  pump: r => {
    const n = r * 2;
    const out = loop(high(low(noise(n + r * 0.3), 1400, r), 200, r), r * 0.3);
    for (let i = 0; i < n; i++) {
      const t = i / r;
      out[i] =
        out[i] * 0.2 +
        (0.25 * Math.sin(TAU * 120 * t) +
          0.18 * Math.sin(TAU * 240 * t) +
          0.12 * Math.sin(TAU * 360 * t + 1) +
          0.08 * Math.sin(TAU * 720 * t)) *
          (0.85 + 0.15 * Math.sin(TAU * 24 * t));
    }
    return out;
  },
  blades: r => {
    const a = loop(mix(high(low(noise(r * 3), 1300, r), 260, r), scale(low(noise(r * 3), 240, r), 0.6)), r * 0.5);
    return scale(a, t => 0.8 + 0.2 * Math.sin(TAU * 56 * t), r);
  },
  // A garage door opener: the hum of its motor, the chain that clicks over the wheel, and rollers that rumble in the track. Made while the door starts, so it has
  // to be quick: the hum repeats a hundred times a second, and one noise serves for the chain and the rollers.
  opener: r => {
    const n = r * 3;
    const hum = ring(r, 0.01, [
      [100, 0.25, 1e6],
      [200, 0.175, 1e6],
      [300, 0.08, 1e6],
      [500, 0.035, 1e6],
    ]);
    const raw = noise(n + r * 0.3);
    const out = loop(low(raw.slice(), 260, r), r * 0.3);
    const chain = high(low(raw.subarray(0, n), 3200, r), 700, r);
    const gap = Math.floor(n / 42);
    const fade = Math.exp(-1 / r / 0.014);
    for (let i = 0; i < n; i++) out[i] = out[i] * 1.1 + hum[i % hum.length];
    for (let k = 0; k < 42; k++) {
      let v = 0.5 + Math.random() * 0.4;
      for (let i = k * gap; i < (k + 1) * gap; i++) {
        out[i] += v * chain[i];
        v *= fade;
      }
    }
    return out;
  },
  // Six neighbors who call "yay" and clap: a buzz for every voice, shaped by the two tones that make an A and then an E.
  cheer: r => {
    const n = Math.floor(r * 2.4);
    const out = new Float32Array(n);
    for (let k = 0; k < 6; k++) {
      const pitch = [118, 142, 176, 214, 238, 290][k] * (0.97 + Math.random() * 0.06);
      const at = Math.floor((0.02 + Math.random() * 0.16) * r);
      const last = 0.95 + Math.random() * 0.5;
      const big = k < 3 ? 1 : 1.17;
      let turn = Math.random();
      let a1 = 0;
      let a2 = 0;
      let b1 = 0;
      let b2 = 0;
      let c1 = 0;
      let c2 = 0;
      for (let i = 0; at + i < n && i < (last + 0.2) * r; i++) {
        const t = i / r;
        const u = Math.min(1, t / last);
        const f = pitch * (1 + 0.42 * Math.sin(Math.min(1, u * 1.6) * 2.2)) * (1 + 0.012 * Math.sin(TAU * 5.6 * t + k));
        turn = (turn + f / r) % 1;
        const s = 1 - 2 * turn + (Math.random() - 0.5) * 0.25;
        const e = Math.min(1, Math.max(0, (u - 0.1) / 0.5));
        const tone = (F: number, w: number, y1: number, y2: number) => {
          const q = Math.exp((-Math.PI * w) / r);
          return s * (1 - q) + 2 * q * Math.cos((TAU * F) / r) * y1 - q * q * y2;
        };
        const x = tone((760 - 330 * e) * big, 110, a1, a2);
        const y = tone((1500 + 650 * e) * big, 150, b1, b2);
        const z = tone(2750 * big, 230, c1, c2);
        a2 = a1;
        a1 = x;
        b2 = b1;
        b1 = y;
        c2 = c1;
        c1 = z;
        out[at + i] += (x + 0.6 * y + 0.35 * z) * Math.min(1, t * 14) * Math.min(1, Math.max(0, (last + 0.2 - t) * 4));
      }
    }
    level(out);
    for (let k = 0; k < 6; k++)
      for (let t = 0.35 + Math.random() * 0.2; t < 2.2; t += 0.17 + Math.random() * 0.07) {
        const at = Math.floor(t * r);
        const v = (0.25 + Math.random() * 0.25) * Math.min(1, (2.4 - t) * 1.4);
        const clap = high(low(noise(Math.floor(r * 0.05)), 2600 + k * 300, r), 700 + k * 90, r);
        for (let i = 0; i < clap.length && at + i < n; i++) out[at + i] += clap[i] * v * 2.2 * Math.exp(-i / r / 0.008);
      }
    return out;
  },
  // Three small trumpets: three quick notes and a long one. A lip starts dull and gets brighter, and wavers a little on the long note.
  fanfare: r => {
    const n = Math.floor(r * 2.1);
    const out = new Float32Array(n);
    const notes = [
      [0, 0.13, 392, 523.3, 659.3],
      [0.16, 0.13, 392, 523.3, 659.3],
      [0.32, 0.13, 392, 523.3, 659.3],
      [0.5, 1.35, 523.3, 659.3, 784],
    ];
    for (const [at, long, ...tones] of notes)
      for (const f of tones) {
        const from = Math.floor((at + Math.random() * 0.008) * r);
        const off = 1 + (Math.random() - 0.5) * 0.004;
        let turn = Math.random();
        for (let i = 0; from + i < n && i < (long + 0.12) * r; i++) {
          const t = i / r;
          const up = Math.min(1, t / 0.035);
          const down = Math.min(1, Math.max(0, (long + 0.12 - t) / 0.12));
          const loud = up * down * (long > 1 ? 0.72 + 0.28 * Math.min(1, t / 0.6) : 1);
          turn += (f * off * (1 + 0.004 * Math.min(1, t * 1.5) * Math.sin(TAU * 5.4 * t))) / r;
          let s = 0;
          for (let k = 1; k <= 8 && k * f < r / 2.2; k++)
            s += (Math.sin(TAU * k * turn) / k) * Math.exp(-(k - 1) * (0.75 - 0.5 * loud));
          out[from + i] += s * loud * 0.2;
        }
      }
    return out;
  },
  // A large slow fan and a compressor behind sheet metal: soft air, and a low tone under it. The tones fit a whole number of times into three seconds.
  hum: r =>
    mix(
      loop(
        mix(high(low(low(noise(r * 3.4), 520, r), 520, r), 90, r), scale(low(noise(r * 3.4), 160, r), 0.5)),
        Math.floor(r * 0.4),
      ),
      scale(
        ring(r, 3, [
          [60, 0.05, 1e6],
          [120, 0.09, 1e6],
          [240, 0.03, 1e6],
          [361, 0.012, 1e6],
        ]),
        t => 0.9 + 0.1 * Math.sin((TAU * 2 * t) / 3),
        r,
      ),
    ),
  whirr: r =>
    loop(
      mix(
        low(noise(r * 3), 420, r),
        ring(r, 3, [
          [118, 0.12, 1e6],
          [236, 0.07, 1e6],
        ]),
      ),
      r * 0.4,
    ),
  // Small motors that go around corners: each move is a soft tone with its own speed, one after the other, over the air of a little fan. A whole number of moves, so that it repeats without a seam.
  stepper: r => {
    const moves = [
      [0.22, 410],
      [0.13, 610],
      [0.3, 330],
      [0.09, 760],
      [0.26, 470],
      [0.17, 540],
      [0.34, 290],
      [0.11, 690],
      [0.24, 380],
      [0.2, 505],
      [0.29, 350],
      [0.15, 580],
    ];
    const n = Math.floor(r * moves.reduce((s, [t]) => s + t, 0));
    const out = loop(scale(high(low(noise(n + Math.floor(r * 0.3)), 1500, r), 300, r), 0.32), Math.floor(r * 0.3));
    let at = 0;
    for (const [last, f] of moves) {
      const m = Math.floor(last * r);
      let turn = 0;
      for (let i = 0; i < m && at + i < n; i++) {
        const e = Math.min(1, i / r / 0.03, (m - i) / r / 0.03);
        turn += (f * (0.75 + 0.25 * e)) / r;
        out[at + i] +=
          e * (0.12 * Math.sin(TAU * turn) + 0.05 * Math.sin(TAU * 2 * turn) + 0.022 * Math.sin(TAU * 3 * turn));
      }
      at += m;
    }
    return out;
  },
  // A small whistle without a pea: one high tone that jumps up as the breath comes, with air around it.
  whistle: r => {
    const n = Math.floor(r * 0.75);
    const air = high(low(noise(n), 5200, r), 1900, r);
    const out = new Float32Array(n);
    let turn = 0;
    for (let i = 0; i < n; i++) {
      const t = i / r;
      const e = Math.min(1, t / 0.025) * Math.min(1, (0.75 - t) / 0.09);
      const f =
        2480 *
        (1 - 0.09 * Math.exp(-t / 0.02) - 0.05 * Math.max(0, (t - 0.64) / 0.11)) *
        (1 + 0.006 * Math.sin(TAU * 27 * t));
      turn += f / r;
      out[i] =
        e *
        ((0.6 + 0.08 * Math.sin(TAU * 27 * t)) * Math.sin(TAU * turn) + 0.09 * Math.sin(TAU * 2 * turn) + 0.4 * air[i]);
    }
    return out;
  },
  // Leaves in a light breeze: thousands of soft touches, so it is noise, brighter where a gust passes. Two swells that do not belong together keep it from sounding even.
  breeze: r => {
    const n = r * 11;
    const top = (a: Float32Array) => a.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    const slow = low(low(noise(n), 0.5, r), 0.5, r);
    const quick = low(low(noise(n), 5, r), 5, r);
    const s = top(slow);
    const q = top(quick);
    const air = high(low(low(noise(n), 1500, r), 2600, r), 350, r);
    const hiss = high(low(noise(n), 6500, r), 2400, r);
    for (let i = 0; i < n; i++) {
      const g = Math.max(0, 0.55 + (0.5 * slow[i]) / s);
      const f = 1 + (0.35 * quick[i]) / q;
      air[i] = air[i] * g * f * 1.6 + hiss[i] * g * g * f * 0.32;
    }
    return loop(air, r);
  },
  // Tires on asphalt, and an engine that only just turns. No tone stands out, so it can be played slower and faster.
  // A big diesel that idles: slow, deep knocks of six cylinders, no two alike, and a fan behind them.
  truck: r => {
    const n = r * 3;
    const out = new Float32Array(n);
    const many = 78;
    const gap = n / many;
    const clack = high(low(noise(n), 2100, r), 420, r);
    for (let k = 0; k < many; k++) {
      const at = Math.floor(k * gap + (Math.random() - 0.5) * gap * 0.05);
      const v = 0.8 + 0.25 * Math.random() + (k % 6 === 2 ? 0.12 : 0);
      for (let i = 0; i < gap * 3; i++) {
        const t = i / r;
        const q = (at + i + n) % n;
        out[q] +=
          v *
          (Math.min(1, t * 400) *
            (Math.sin(TAU * 41 * t) * Math.exp(-t / 0.05) +
              0.55 * Math.sin(TAU * 87 * t + 0.4) * Math.exp(-t / 0.03) +
              0.2 * Math.sin(TAU * 176 * t) * Math.exp(-t / 0.016)) +
            0.5 * clack[q] * Math.exp(-t / 0.007));
      }
    }
    const fan = loop(low(low(noise(n + Math.floor(r * 0.5)), 520, r), 900, r), Math.floor(r * 0.5));
    const top = fan.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    for (let i = 0; i < n; i++) out[i] += (0.55 * fan[i]) / top;
    return out;
  },
  // A pump that pushes oil: a whine with overtones, and a soft rush.
  hydraulic: r => {
    const n = r * 2;
    const rush = loop(high(low(noise(n + Math.floor(r * 0.3)), 1900, r), 500, r), Math.floor(r * 0.3));
    return rush.slice(0, n).map((v, i) => {
      const t = i / r;
      const w = 1 + 0.16 * Math.sin(TAU * 13 * t);
      return (
        0.5 * v +
        w *
          (0.3 * Math.sin(TAU * 214 * t) +
            0.2 * Math.sin(TAU * 428 * t + 0.7) +
            0.13 * Math.sin(TAU * 856 * t) +
            0.06 * Math.sin(TAU * 1498 * t))
      );
    });
  },
  // Air that leaves the brakes at once.
  airbrake: r =>
    scale(
      high(low(noise(Math.floor(r * 0.9)), 7000, r), 900, r),
      t => Math.min(1, t * 220) * (Math.exp(-t / 0.16) + 0.25 * Math.exp(-t / 0.4)) * Math.min(1, (0.9 - t) * 12),
      r,
    ),
  car: r => {
    const n = Math.floor(r * 5.5);
    const slow = low(noise(n), 2, r);
    const top = slow.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    const out = mix(
      scale(high(low(low(noise(n), 1100, r), 1600, r), 260, r), 1.5),
      scale(low(low(noise(n), 150, r), 220, r), 2.6),
    );
    for (let i = 0; i < n; i++) out[i] *= 1 + (0.18 * slow[i]) / top;
    return mix(
      loop(out, Math.floor(r * 0.5)),
      scale(
        ring(r, 5, [
          [46, 0.1, 1e6],
          [92, 0.07, 1e6],
          [138, 0.03, 1e6],
        ]),
        t => 1 + 0.12 * Math.sin((TAU * 3 * t) / 5),
        r,
      ),
    );
  },
  // A piece of chalk on slate: a dry hiss that catches on every grain, and hardly any tone.
  chalk: r => {
    const n = Math.floor(r * 2.4);
    const slow = low(noise(n), 34, r);
    const top = slow.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    const out = mix(high(low(noise(n), 4200, r), 1500, r), scale(high(low(noise(n), 900, r), 380, r), 0.5));
    for (let i = 0; i < n; i++) out[i] *= 0.55 + (0.45 * slow[i]) / top;
    return loop(out, Math.floor(r * 0.3));
  },
  // A dry hinge: it sticks and slips, a few dozen to two hundred times a second, and the door sings along. Slower and lower toward the end.
  creak: r => {
    const n = Math.floor(r * 0.95);
    const out = new Float32Array(n);
    const one = ring(r, 0.03, [
      [640, 0.7, 0.006],
      [1180, 0.6, 0.005],
      [1930, 0.35, 0.0035],
      [2840, 0.16, 0.002],
    ]);
    let at = r * 0.02;
    while (at < n) {
      const t = at / n;
      const f =
        74 + 95 * Math.sin(Math.PI * Math.min(1, t * 1.15)) ** 1.5 + 22 * Math.sin(t * 23) + 10 * Math.sin(t * 61);
      const v = Math.sin(Math.PI * t) ** 0.6 * (0.7 + 0.3 * Math.sin(t * 37)) * (0.85 + 0.3 * Math.random());
      const from = Math.floor(at);
      for (let i = 0; i < one.length && from + i < n; i++) out[from + i] += one[i] * v;
      at += (r / f) * (0.96 + 0.08 * Math.random());
    }
    return high(out, 260, r);
  },
  // The hook of a swing that turns around: a short, dull rub of steel with a small knock in it. And the air past the ears of whoever sits on it.
  hook: r => {
    const n = Math.floor(r * 0.42);
    const out = new Float32Array(n);
    const one = ring(r, 0.025, [
      [470, 0.7, 0.007],
      [910, 0.45, 0.005],
      [1510, 0.2, 0.003],
    ]);
    let at = r * 0.01;
    while (at < n) {
      const t = at / n;
      const f = 58 + 60 * Math.sin(Math.PI * t) + 12 * Math.sin(t * 31);
      const v = Math.sin(Math.PI * t) ** 0.8 * (0.7 + 0.3 * Math.random());
      const from = Math.floor(at);
      for (let i = 0; i < one.length && from + i < n; i++) out[from + i] += one[i] * v;
      at += (r / f) * (0.93 + 0.14 * Math.random());
    }
    return high(
      mix(
        out,
        scale(
          ring(r, 0.12, [
            [330, 0.6, 0.02],
            [780, 0.3, 0.012],
          ]),
          0.5,
        ),
      ),
      200,
      r,
    );
  },
  rush: r => {
    const n = r * 5;
    const slow = low(noise(n), 2.5, r);
    const top = slow.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
    const out = high(low(low(noise(n), 620, r), 900, r), 110, r);
    for (let i = 0; i < n; i++) out[i] *= 1 + (0.35 * slow[i]) / top;
    return loop(out, r * 0.5);
  },
  // Two struck metal bars, the lower one a moment later: ding, dong. Bars ring with higher tones that do not fit the lowest one, and those die away first.
  chime: r => {
    const bar = (f: number, v: number) =>
      ring(r, 2.6, [
        [f, v, 0.75],
        [f * 1.003, v * 0.35, 0.6],
        [f * 2.76, v * 0.3, 0.22],
        [f * 5.4, v * 0.12, 0.07],
      ]);
    const out = new Float32Array(Math.floor(r * 3.4));
    const knock = scale(low(noise(r * 0.012), 2600, r), t => 0.25 * Math.exp(-t / 0.003), r);
    for (const [at, f, v] of [
      [0, 659.3, 0.6],
      [0.62, 523.3, 0.7],
    ]) {
      const a = mix(bar(f, v), knock);
      const q = Math.floor(at * r);
      for (let i = 0; i < a.length && q + i < out.length; i++) out[q + i] += a[i] * Math.min(1, i / (0.0015 * r));
    }
    return scale(out, t => Math.min(1, (3.4 - t) * 5), r);
  },
  // Four quick notes upward on a toy glockenspiel, the last one longest.
  hooray: r => {
    const out = new Float32Array(Math.floor(r * 1.5));
    [
      [0, 784],
      [0.09, 988],
      [0.18, 1175],
      [0.3, 1568],
    ].forEach(([at, f], k) => {
      const a = ring(r, 1.1, [
        [f, 0.6, k === 3 ? 0.32 : 0.14],
        [f * 2.76, 0.16, 0.05],
        [f * 5.4, 0.05, 0.02],
      ]);
      const q = Math.floor(at * r);
      for (let i = 0; i < a.length && q + i < out.length; i++) out[q + i] += a[i] * Math.min(1, i / r / 0.002);
    });
    return out;
  },
} satisfies Record<string, (rate: number) => Float32Array>;
export type Made = keyof typeof MAKE;
/** Everything as loud as it goes. */
export const make = (name: Made, rate: number) => level(MAKE[name](rate));
