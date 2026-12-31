// Vacuumed floors and the washed driveway: told to everybody, kept between visits, small, and dirty again after two to three days. Run: node web/server/floors.test.mjs
import assert from 'node:assert/strict';
import { Condition, STEP } from './condition.ts';
import { CHORES } from './chores.ts';
import { AREAS, flat, JOBS, KINDS, strips } from './floors.ts';
import { left, steps } from './strips.ts';
import { Visitors } from './visitors.ts';
const DAY = 864e5;
const floor = []; // the living room, up and down, as somebody pushes it: with a little wobble
for (let x = -5.2, up = 1; x < 0; x += 0.24, up = -up)
  for (let k = 0; k <= 56; k++) {
    const t = up > 0 ? k : 56 - k;
    floor.push([
      +(x + Math.sin(k * 0.3) * 0.03).toFixed(2),
      +(6.4 + t * 0.08).toFixed(2),
      (up > 0 ? Math.PI : 0) + Math.sin(k * 0.7) * 0.05,
      k ? 0 : 1,
    ]);
  }
const vacuum = part => {
  for (let i = 0; i < floor.length; i += 15)
    assert.equal(part.hear(floor.slice(i, i + 15).flat()).length, floor.slice(i, i + 15).length * 4);
};

// Every area lies in the map of its job and has its chore, and no two of them overlap there
for (const a of AREAS) {
  const {
    bounds: [x0, y0, x1, y1],
  } = KINDS[a.job];
  const [u0, v0] = flat(a.box[0], a.box[1], a.floor);
  const [u1, v1] = flat(a.box[2], a.box[3], a.floor);
  assert.ok(u0 > x0 && v0 > y0 && u1 < x1 && v1 < y1, a.id);
  if (a.job === 'floors')
    assert.ok(
      CHORES.some(c => c.id === a.id && !c.keep),
      a.id,
    );
  a.flat = [u0, v0, u1, v1];
}
for (const a of AREAS)
  for (const b of AREAS)
    if (a !== b && a.job === b.job)
      assert.ok(
        a.flat[2] <= b.flat[0] || b.flat[2] <= a.flat[0] || a.flat[3] <= b.flat[1] || b.flat[3] <= a.flat[1],
        `${a.id} and ${b.id} share a place`,
      );

// Due again after two to three days, and never worse than in a fresh house
for (const j of JOBS) {
  const k = KINDS[j];
  let n = 0;
  while (left(k, n) > 1 - k.counts) n++;
  const due = (n * STEP) / DAY;
  assert.ok(steps(k) < 255);
  assert.ok(
    (steps(k) * STEP) / DAY >= 2 && (steps(k) * STEP) / DAY <= 4,
    `${j} is dirty after ${(steps(k) * STEP) / DAY} days`,
  );
  assert.ok(due >= 2 && due <= 3, `${j} is due after ${due} days`);
}

// Kept, small, and gone in the end. The limit holds whatever somebody sends
{
  let now = 1000 * DAY;
  const all = strips();
  const c = new Condition(all, () => now);
  vacuum(all.floors);
  const [[name, e]] = c.save();
  const bytes = e.data.byteLength;
  assert.equal(name, 'floors');
  assert.ok(bytes < 12000, `${bytes} bytes`);
  const later = strips();
  const d = new Condition(later, () => now);
  assert.ok(d.load(name, structuredClone(e)));
  assert.deepEqual(later.floors.show(), all.floors.show());
  assert.equal(d.load('drive', { ...e, data: e.data.slice(0, 9) }), false);
  now += KINDS.floors.days * DAY;
  assert.ok(d.pass());
  assert.deepEqual(d.save(), [['floors', null]]);
  const wild = strips().drive;
  const [x0, y0, x1, y1] = KINDS.drive.bounds;
  for (let i = 0; i < 9000; i++) {
    const x = x0 + Math.random() * (x1 - x0);
    const y = y0 + Math.random() * (y1 - y0);
    wild.hear([x, y, Math.random() * 6, 1, Math.min(x1, x + 0.1), y, 1, 0]);
  }
  assert.ok(wild.save().byteLength <= KINDS.drive.most * 8);
  console.log(`     a whole living room takes ${bytes} bytes`);
}

// Through the service: the others hear of it at once, whoever comes later sees it, and nonsense does nothing
{
  let now = 1000 * DAY;
  const v = new Visitors(() => now);
  const come = n => {
    const l = {
      got: [],
      send: s => l.got.push(JSON.parse(s)),
      close() {},
      say: (...m) => v.hear(l, JSON.stringify(m)),
      last: (...k) => l.got.findLast(m => k.every((w, i) => m[i] === w)),
    };
    v.hello(l, `made-up-visitor-${n}`);
    l.say('be', n);
    return l;
  };
  const a = come(0);
  const b = come(1);
  assert.deepEqual(b.last('strips', 'floors')[2].cut, []);
  a.say('strip', 'floors', 1, 7, 0, 1, 1, 7.1, 0, 0);
  assert.deepEqual(b.last('strip'), ['strip', 'floors', 1, 7, 0, 1, 1, 7.1, 0, 0]);
  assert.equal(a.last('strip'), undefined);
  const n = b.got.length;
  for (const bad of [
    [],
    ['floors'],
    ['floors', 1],
    ['floors', 1, 7, 'x', 0],
    ['floors', 99, 99, 0, 0],
    ['roof', 1, 7, 0, 1],
    ['constructor', 1, 7, 0, 1],
    ['floors', ...Array(64).fill(1)],
  ])
    a.say('strip', ...bad);
  assert.equal(b.got.length, n);
  assert.equal(come(2).last('strips', 'floors')[2].cut.length, 8);
  assert.ok(v.condition.dirty);
  now += STEP;
  a.say('here');
  assert.deepEqual(b.last('strips', 'floors')[2].old, [[2, 1]]);
}
console.log('ok   floors and driveway are cleaned, kept, and get dusty again');
// A finished room is done as a whole: for everybody, after a restart, and only until the dust is back
{
  let now = 1000 * DAY;
  const v = new Visitors(() => now);
  const come = n => {
    const l = {
      got: [],
      send: s => l.got.push(JSON.parse(s)),
      close() {},
      say: (...m) => v.hear(l, JSON.stringify(m)),
      last: k => l.got.findLast(m => m[0] === k),
    };
    v.hello(l, `made-up-visitor-key-${n}`);
    l.say('be', n);
    return l;
  };
  const a = come(0);
  const b = come(1);
  a.say('whole', 'floors', 3);
  assert.equal(b.last('whole'), undefined);
  a.say('strip', 'floors', 1, 7, 0, 1, 1, 7.1, 0, 0);
  a.say('mow', 3, 3, 0, 1, 3, 4, 0, 0);
  for (const bad of [[], ['floors', 9], ['floors', 'x'], ['roof', 1], ['lawn', 2]]) a.say('whole', ...bad);
  assert.equal(b.last('whole'), undefined);
  a.say('whole', 'floors', 3);
  assert.deepEqual(b.last('whole'), ['whole', 'floors', 3]);
  assert.equal(a.last('whole'), undefined);
  a.say('whole', 'lawn', 1);
  assert.deepEqual(come(2).last('house')[1].whole, [[1, 0]]);
  a.say('whole', 'lawn', 2);
  assert.deepEqual(b.last('whole'), ['whole', 'lawn', 2], 'the mower is back');
  const kept = v.condition.save();
  const w = new Visitors(() => now);
  for (const [n, e] of kept) assert.ok(w.condition.load(n, structuredClone(e)), n);
  w.condition.chores.floors.pass(2);
  assert.deepEqual(w.condition.chores.floors.show().whole, [[3, 2]]);
  w.condition.chores.floors.pass(steps(KINDS.floors));
  assert.equal(w.condition.chores.floors.show().whole, undefined);
}
// A new round takes everything away: strips, and that a room was finished after them, also when the strips are older
{
  const s = Object.values(strips())[0];
  const [x0, y0, x1, y1] = s.kind.bounds;
  const x = (x0 + x1) / 2;
  const y = (y0 + y1) / 2;
  s.hear([x, y, 0, 1, x, y + 0.3, 0, 0]);
  s.pass(1);
  assert.ok(s.finish(1));
  for (let i = 0; i < 6; i++) s.wear(6);
  assert.deepEqual(s.show(), { cut: [], old: [] });
}
