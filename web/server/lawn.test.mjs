// The cut grass over days: growing, saving, damaged data, and limits, with a made-up clock. Run: node web/server/lawn.test.mjs
import assert from 'node:assert/strict';
import { Condition, STEP } from './condition.ts';
import { BOUNDS, COUNTS, DAYS, GROWN, HIGH, Lawn, left, line, LOW, MOST, tall } from './lawn.ts';
const DAY = 864e5;
const house = (t = 1000 * DAY) => {
  const c = { t };
  c.lawn = new Lawn();
  c.all = new Condition({ lawn: c.lawn }, () => c.t);
  return c;
};
/** What the page would draw: for every spot of 10 cm its age and the way of the stripe. */
const paint = ({ cut, old }) => {
  const N = 1300;
  const out = new Map();
  const ages = old.flatMap(([n, a]) => Array(n).fill(a));
  let q = null;
  for (let i = 0; i < cut.length; i += 4) {
    const p = cut.slice(i, i + 4);
    if (!p[3] && q) {
      const s = Math.sign((p[0] - q[0]) * Math.sin(p[2]) - (p[1] - q[1]) * Math.cos(p[2])) || 1;
      const [a, b] = line(...q);
      const [c, d] = line(...p);
      const m = Math.ceil(Math.hypot(p[0] - q[0], p[1] - q[1]) / 0.04) + 1;
      for (let u = 0; u <= 25; u++)
        for (let v = 0; v <= m; v++) {
          const at = k => (a[k] + ((b[k] - a[k]) * u) / 25) * (1 - v / m) + ((c[k] + ((d[k] - c[k]) * u) / 25) * v) / m;
          out.set(Math.floor(at(1) * 10 + 500) * N + Math.floor(at(0) * 10 + 600), [
            ages[i / 4],
            p[2] + (s < 0 ? Math.PI : 0),
          ]);
        }
    }
    q = p.slice(0, 3);
  }
  return out;
};
/** How much two lawns differ, as a share of their size. */
const differ = (a, b) => {
  let n = 0;
  for (const [k, [age, way]] of a) {
    const o = b.get(k);
    if (!o || o[0] !== age || Math.cos(o[1] - way) < 0.995) n++;
  }
  for (const k of b.keys()) if (!a.has(k)) n++;
  return n / Math.max(a.size, 1);
};
/** Stripes up and down, as the page tells them. */
const mow = (lawn, x0, x1, y0, y1, step = 0.18) => {
  let up = true;
  let n = 0;
  for (let x = x0; x <= x1; x += 0.9, up = !up) {
    const m = Math.floor((y1 - y0) / step);
    for (let k = 0; k <= m; k += 15) {
      const part = [];
      for (let i = k; i < Math.min(k + 15, m + 1); i++)
        part.push(
          +(x + Math.sin(i * 0.05) * 0.05).toFixed(2),
          +(up ? y0 + i * step : y1 - i * step).toFixed(2),
          +((up ? Math.PI : 0) + Math.sin(i * 0.3) * 0.004).toFixed(2),
          i ? 0 : 1,
        );
      lawn.hear(part);
      n += part.length / 4;
    }
  }
  return n;
};

// ---- What is written down looks the same, and is small
{
  const h = house();
  const n = mow(h.lawn, 0, 9, -10, 5);
  const before = paint(h.lawn.show());
  const [[name, e]] = h.all.save();
  assert.equal(name, 'lawn');
  assert.equal(h.all.dirty, false);
  assert.deepEqual(h.all.save(), []);
  const w = house(h.t);
  assert.ok(w.all.load('lawn', structuredClone(e)));
  const d = differ(before, paint(w.lawn.show()));
  assert.ok(d < 0.03, `differs by ${d}`);
  assert.ok(w.lawn.size < n / 4, `${n} points became ${w.lawn.size}`);
  assert.deepEqual(paint(w.lawn.show()), paint(h.lawn.show()));
  assert.equal(w.all.dirty, false);
  // Again and again: nothing wears off
  let x = w;
  for (let i = 0; i < 20; i++) {
    x.lawn.dirty = true;
    const [[, f]] = x.all.save();
    x = house(h.t);
    assert.ok(x.all.load('lawn', f));
  }
  assert.ok(differ(before, paint(x.lawn.show())) < 0.03);
  // Tomorrow somebody mows the other half. The stripes of today are still there, one day older
  x.t += DAY;
  assert.ok(x.all.pass());
  mow(x.lawn, 9.9, 18, -10, 5);
  assert.equal(x.lawn.show().old.length, 2);
  assert.equal(x.lawn.show().old[0][1], GROWN / DAYS);
  assert.ok(left(GROWN / DAYS) > COUNTS);
  // A curve, and driving backward
  const c = house();
  const way = [];
  for (let i = 0; i < 300; i++) {
    const a = i * 0.06;
    way.push([Math.cos(a) * 3, Math.sin(a) * 3, a + Math.PI, i ? 0 : 1]);
  }
  for (let i = 1; i < 60; i++) {
    const [x, y, a] = way[299];
    way.push([x - Math.sin(a) * i * 0.18, y + Math.cos(a) * i * 0.18, a, 0]);
  }
  for (const p of way) c.lawn.hear(p);
  const was = paint(c.lawn.show());
  c.lawn.tidy();
  assert.ok(differ(was, paint(c.lawn.show())) < 0.04, `curve ${differ(was, paint(c.lawn.show()))}`);
  assert.ok(c.lawn.size < 220);
}

// ---- Growing: only by real time, also with nobody there, and gone in the end
{
  const h = house();
  mow(h.lawn, 0, 3, 0, 5);
  const [[, e]] = h.all.save();
  const later = days => {
    const w = house(h.t + days * DAY);
    assert.ok(w.all.load('lawn', structuredClone(e)));
    return w;
  };
  assert.equal(h.all.pass(), false);
  h.t += STEP - 1;
  assert.equal(h.all.pass(), h.t % STEP < STEP - 1 && Math.floor(h.t / STEP) > e.step);
  assert.equal((e.step * STEP) % STEP, 0);
  for (const d of [1, 2, 4])
    assert.ok(
      later(d)
        .lawn.show()
        .old.every(([, a]) => a === (d * GROWN) / DAYS),
    );
  assert.equal(left(0), 1);
  assert.equal(left(GROWN), 0);
  const after = d => left((d * GROWN) / DAYS);
  assert.ok(1 - after(4.9) < COUNTS && 1 - after(5.1) > COUNTS);
  assert.equal(tall(1), LOW);
  assert.ok(Math.abs(tall(0) - HIGH) < 1e-9 && tall(after(3)) > 0.06 && tall(after(7)) > 0.11 && tall(after(7)) < 0.13);
  const gone = later(DAYS);
  assert.deepEqual(gone.lawn.show(), { cut: [], old: [] });
  assert.deepEqual(gone.all.save(), [['lawn', null]]);
  assert.equal(later(4000).lawn.size, 0);
  // While somebody is there, step by step, it comes to the same
  const slow = later(0);
  for (let i = 0; i < GROWN - 1; i++) {
    slow.t += STEP;
    assert.ok(slow.all.pass());
  }
  assert.ok(slow.lawn.size > 0);
  slow.t += STEP;
  slow.all.pass();
  assert.equal(slow.lawn.size, 0);
  // The older half goes first, and the newer one keeps its shape where the two meet in one line
  const two = house();
  two.lawn.hear([0, 0, 0, 1, 0, 1, 0, 0]);
  two.t += STEP;
  two.all.pass();
  two.lawn.hear([0, 2, 0, 0, 0, 3, 0, 0]);
  const young = [...paint(two.lawn.show())].filter(([, [a]]) => a === 0).length;
  two.t += (GROWN - 1) * STEP;
  two.all.pass();
  assert.equal(paint(two.lawn.show()).size, young);
  two.lawn.dirty = true;
  const f = two.all.save()[0][1];
  const back = house(two.t);
  assert.ok(back.all.load('lawn', f));
  assert.equal(paint(back.lawn.show()).size, young);
  // A clock that is set back does not harm
  const early = house(h.t - STEP);
  assert.ok(early.all.load('lawn', e));
  assert.equal(early.all.pass(), false);
}

// ---- Damaged, older, newer, and too large: a fresh lawn, never an error
{
  const h = house();
  mow(h.lawn, 0, 3, 0, 5);
  const good = h.all.save()[0][1];
  const buf = (...n) => Int16Array.from(n).buffer;
  const bad = data => ({ ...good, data });
  const all = [
    null,
    undefined,
    5,
    'x',
    [],
    {},
    { cut: [1, 2, 3] },
    { ...good, v: 0 },
    { ...good, v: 2 },
    { ...good, step: NaN },
    { ...good, step: -1 },
    { ...good, step: 'x' },
    { ...good, step: good.step + 100 },
    bad(null),
    bad([1, 2]),
    bad(new ArrayBuffer(0)),
    bad(good.data.slice(0, 13)),
    bad(new ArrayBuffer((MOST + 1) * 8)),
    bad(buf(0, 0, 0, 0)),
    bad(buf(30000, 0, 0, 256)),
    bad(buf(0, 0, 9000, 256)),
    bad(buf(0, 0, 0, 256 + GROWN + 1)),
    bad(buf(0, 0, 0, -1)),
    bad(buf(0, 0, 0, 600)),
    bad(buf(0, 0, 0, 256, 900, 0, 0, 0)),
  ];
  for (const e of all) {
    const w = house(h.t);
    assert.equal(w.all.load('lawn', e), false, JSON.stringify(e));
    assert.equal(w.lawn.size, 0);
    w.lawn.hear([0, 0, 0, 1, 0, 1, 0, 0]);
    assert.equal(w.lawn.size, 2);
  }
  assert.equal(house().all.load('nonsense', good), false);
  let seed = 7;
  const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  for (let i = 0; i < 500; i++) {
    const d = new Uint8Array(good.data.slice(0));
    for (let k = 0; k < 4; k++) d[Math.floor(rnd() * d.length)] = rnd() * 256;
    const w = house(h.t);
    if (w.all.load('lawn', bad(d.buffer))) {
      w.lawn.tidy();
      w.lawn.show();
    } else assert.equal(w.lawn.size, 0);
  }
}

// ---- What a browser says is never trusted
{
  const { lawn } = house();
  assert.deepEqual(lawn.hear([1, 2, 3]), []);
  assert.deepEqual(lawn.hear([BOUNDS[2] + 1, 0, 0, 1, 0, -9999, 0, 0]), []);
  assert.equal(lawn.dirty, false);
  assert.deepEqual(lawn.hear([0, 0, 99, 0]), [0, 0, -1.531, 1]);
  assert.deepEqual(lawn.hear([0, 40, 0, 0]), [0, 40, 0, 1], 'a jump over the whole yard cuts nothing');
  assert.deepEqual(lawn.hear([0, 39, 0, 7]), [0, 39, 0, 1]);
  assert.deepEqual(lawn.hear([0, 39, 0, 0, 999, 0, 0, 0, 0, 38, 0, 0]), [0, 39, 0, 0, 0, 38, 0, 1]);
  // Somebody who sends as much as they can, all over the place
  const wild = house();
  let seed = 3;
  const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  for (let i = 0; i < 12000; i++) {
    const x = BOUNDS[0] + 2 + rnd() * 110;
    const y = BOUNDS[1] + 2 + rnd() * 60;
    wild.lawn.hear([x, y, rnd() * 6, 1, x + rnd(), y + rnd(), rnd() * 6, 0]);
    assert.ok(wild.lawn.size <= MOST * 2 + 2);
  }
  const t = performance.now();
  const [[, e]] = wild.all.save();
  const ms = performance.now() - t;
  assert.ok(e.data.byteLength <= MOST * 8);
  assert.ok(ms < 1500, `${ms} ms`);
  assert.ok(house(wild.t).all.load('lawn', e));
  // The same lawn, mown over and over
  const often = house();
  for (let i = 0; i < 40; i++) mow(often.lawn, 0, 9, -10, 5);
  const f = often.all.save()[0][1];
  assert.ok(f.data.byteLength < 3000, `${f.data.byteLength} bytes`);
  const whole = house();
  const points = mow(whole.lawn, -18, 24, -16, 34);
  const t1 = performance.now();
  const size = whole.all.save()[0][1].data.byteLength;
  console.log(
    `     the whole lawn: ${points} points, saved in ${size} bytes and ${(performance.now() - t1).toFixed(0)} ms. The worst case took ${ms.toFixed(0)} ms, ${e.data.byteLength} bytes`,
  );
  assert.ok(size < 40000);
}
console.log('ok   the grass is cut, kept, and grows back');
