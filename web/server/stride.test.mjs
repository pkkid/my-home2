// The walker in the craft room: whoever builds up slowly gets fast, whoever hammers the keys does not, and it stops by itself.
import assert from 'node:assert/strict';
import test from 'node:test';
import { MILES, Stride, TOP } from '../src/upkeep/stride.ts';
const run = (s, seconds, pace) => {
  let left = 0;
  let side = 1;
  const said = new Set();
  for (let t = 0; t < seconds; t += 1 / 60) {
    if ((left -= 1 / 60) <= 0 && pace(t)) {
      s.step((side = -side));
      left = 1 / (2 * pace(t));
    }
    s.tick(1 / 60);
    if (s.say) said.add(s.say);
  }
  return said;
};
test('building up slowly works', () => {
  const s = new Stride();
  s.start();
  const said = run(s, 30, t => Math.min(1.2, 0.5 + t * 0.05));
  assert.ok(s.mph > 4.5, `${s.mph}`);
  assert.ok(s.miles > 0.015 && s.miles < 0.075, `${s.miles}`);
  assert.ok(![...said].some(x => /fast/.test(x)), [...said].join());
});
test('hammering the keys slips', () => {
  const s = new Stride();
  s.start();
  const said = run(s, 10, () => 4);
  assert.ok(s.mph < 2, `${s.mph}`);
  assert.ok([...said].some(x => /fast/.test(x)));
});
test('steps that are too slow drag, and it stops without any', () => {
  const s = new Stride();
  s.start();
  run(s, 20, t => Math.min(1, 0.5 + t * 0.05));
  const said = run(s, 8, () => 0.28);
  assert.ok([...said].some(x => /slow|still/.test(x)));
  run(s, 12, () => 0);
  assert.equal(s.speed, 0);
});
test('the same foot twice does nothing', () => {
  const s = new Stride();
  s.start();
  s.step(-1);
  s.tick(0.5);
  assert.equal(s.step(-1), false);
});
test('a mile: 10 miles an hour at most, a word at every quarter, and getting off only pauses it', () => {
  assert.ok(Math.abs(MILES * TOP - 10) < 0.05);
  const s = new Stride();
  const at = [];
  s.start();
  let left = 0;
  let side = 1;
  const go = (until, most) => {
    for (let t = 0; t < most && s.miles < until; t += 1 / 60) {
      if ((left -= 1 / 60) <= 0) {
        s.step((side = -side));
        left = 1 / (2 * Math.min(1.8, Math.max(0.5, s.speed + 0.2)));
      }
      if (s.tick(1 / 60)) at.push([s.quarters, s.miles, s.mile]);
    }
  };
  go(0.6, 900);
  assert.equal(at.length, 2);
  assert.ok(s.mph > 9 && s.mph <= 10.01, `${s.mph}`);
  const { miles, time } = s;
  s.start();
  assert.deepEqual([s.miles, s.time, s.speed], [miles, time, 0]);
  go(1.01, 900);
  assert.deepEqual(
    at.map(a => a[0]),
    [1, 2, 3, 4],
  );
  assert.deepEqual(
    at.slice(0, 3).map(a => a[2]),
    [0, 0, 0],
  );
  assert.ok(Math.abs(at[3][1] - 1) < 0.001 && at[3][2] > 359 && at[3][2] < 480, `${at[3]}`);
  const first = s.mile;
  go(2.01, 900);
  assert.equal(s.quarters, 8);
  assert.ok(s.mile > 359 && s.mile < first, `${s.mile}`);
});
