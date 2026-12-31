// Runs against the clock with made-up visitors and a made-up clock, and measures the ground of a run. Run: node web/server/race.test.mjs
import assert from 'node:assert/strict';
import { MOST, RUN, Swath } from './race.ts';
import { AWAY, Visitors } from './visitors.ts';
let t = 1e6;
const fresh = () => new Visitors(() => t);
const key = n => `visitor-${String(n).padStart(12, '0')}`;
let v = fresh();
const POSE = 2;
const come = n => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    say: (...m) => v.hear(l, JSON.stringify(m)),
    race: (...m) => l.say('race', ...m),
    ride: on => l.say('at', 0, 0, 0, 0, 0, 0, 0, on ? POSE : 0, 80, 0, 0),
    get told() {
      return l.got.findLast(m => m[0] === 'race')[1];
    },
  };
  v.hello(l, key(n));
  l.say('be', n);
  l.ride(false);
  return l;
};
const run = (l, area, ms = RUN) => {
  l.ride(true);
  l.race('go');
  t += ms;
  l.race('done', area);
  l.ride(false);
};
const a = come(0);
const b = come(1);
const c = come(2);
assert.equal(a.told, null);
// Only from the seat, and one at a time
a.race('go');
assert.equal(b.told, null);
a.ride(true);
a.race('go');
assert.equal(b.told.who, 0);
b.ride(true);
b.race('go');
b.race('stop');
b.race('done', 5);
assert.equal(b.told.who, 0);
a.race('stop');
assert.equal(b.told, null);
// The best run of each counts, the best one first. Too early, too much, or nonsense counts nothing, but ends the run
run(a, 180.04);
assert.deepEqual(c.told, { who: -1, runs: [[0, 180]], last: [0, 180], count: 1 });
run(b, 201);
run(a, 150);
assert.deepEqual(
  [c.told.runs, c.told.last, c.told.count],
  [
    [
      [1, 201],
      [0, 180],
    ],
    [0, 150],
    3,
  ],
);
for (const [area, ms] of [
  [250, RUN / 2],
  [MOST + 1, RUN],
  [-1, RUN],
  ['x', RUN],
  [null, RUN],
]) {
  run(c, area, ms);
  assert.deepEqual([a.told.who, a.told.count, a.told.runs.length], [-1, 3, 2]);
}
a.race('done', 300);
assert.equal(a.told.count, 3);
run(c, 90, RUN * 2);
assert.equal(a.told.runs.at(-1)[1], 90);
// Sleep in between changes nothing. Somebody new sees the runs, too
{
  const w = fresh();
  w.load(JSON.parse(JSON.stringify(v.save())));
  [a, b, c].forEach((l, n) => w.again(l, key(n)));
  v = w;
}
const d = come(3);
assert.equal(d.told.runs.length, 3);
// Whoever leaves takes their run along, also in the middle of one. Then the mower is free, and somebody who got off without a word blocks nobody
b.ride(true);
b.race('go');
v.lost(b);
t += AWAY;
for (const l of [a, c, d]) l.say('here');
v.tick();
assert.deepEqual([a.told.who, a.told.runs.map(r => r[0])], [-1, [0, 2]]);
c.ride(true);
c.race('go');
c.ride(false);
a.ride(true);
a.race('go');
assert.equal(d.told.who, 0);
// Nothing is left of anybody when the house is empty
for (const l of [a, c, d]) v.lost(l);
t += AWAY;
v.tick();
assert.ok(!/visitor-|"race":\{"who":-1,"runs":\[\[/.test(JSON.stringify(v.save())));
assert.equal(come(0).told, null);

// The ground: 10 meters straight are 11 square meters. The same way again adds nothing, and beside it only what is new
const near = (x, y, m) => assert.ok(Math.abs(x - y) < y * 0.12, `${m}: ${x.toFixed(2)} instead of ${y}`);
const all = new Swath(() => true);
const way = (s, x, from, to, step = 0.05) => {
  s.lift();
  for (let y = from; step > 0 ? y <= to + 1e-9 : y >= to - 1e-9; y += step) s.add(x, y, step > 0 ? Math.PI : 0);
};
way(all, 0.02, 0, 10);
near(all.area, 11, 'straight');
const once = all.area;
way(all, 0.02, 10, 0, -0.05);
near(all.area, 11, 'back again');
assert.ok(all.area - once < 0.3);
way(all, 0.57, 0, 10);
near(all.area, 16.5, 'half beside');
way(all, 5, 0, 10, 0.4);
near(all.area, 27.5, 'with few pictures a second it is as much');
const half = new Swath(x => x < 0);
way(half, 0, 0, 10);
near(half.area, 5.5, 'half of it is no grass');
const jump = new Swath(() => true);
jump.add(0, 0, 0);
jump.lift();
jump.add(0, 9, 0);
assert.ok(jump.area < 1);
// Nobody can be faster than the service believes: full speed, straight on
const best = new Swath(() => true);
for (let y = 0; y <= (3.4 * RUN) / 1000; y += 0.057) best.add(0.03, y, Math.PI);
assert.ok(best.area < MOST && best.area > MOST * 0.8, `${best.area}`);
console.log('all good');
