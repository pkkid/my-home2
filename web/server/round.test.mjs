// A new round of chores an hour after the last one was done, and tools that find their way home, with a made-up clock. Run: node web/server/round.test.mjs
import assert from 'node:assert/strict';
import { CHORES, FINISHED, WAITS } from './chores.ts';
import { STEP } from './condition.ts';
import { SOON, STAY } from './left.ts';
import { OVER, RARE, REST, Rounds } from './round.ts';
import { AWAY, Visitors } from './visitors.ts';
const kept = CHORES.filter(c => c.keep).map(c => c.id);
const usual = kept.filter(id => !RARE.includes(id));
for (const r of RARE)
  assert.ok(
    CHORES.some(c => c.id === r),
    r,
  );
const house = () => {
  const disk = new Map();
  const h = {
    t: Math.ceil(1e12 / STEP) * STEP,
    v: null,
    come(n) {
      const l = {
        got: [],
        send: s => l.got.push(JSON.parse(s)),
        close() {},
        last: k => l.got.findLast(m => m[0] === k)?.[1],
        say: (...m) => h.v.hear(l, JSON.stringify(m)),
      };
      h.v.hello(l, `made-up-visitor-${n}`);
      l.say('be', n);
      return l;
    },
    finish(l) {
      for (const id of kept) {
        const [done, , ...own] = l.last('chores')[id] ?? [];
        l.say(
          'chore',
          id,
          1 - (done ?? 0),
          own.slice(0, CHORES.find(c => c.id === id).keep.most?.length ?? 0).flatMap((_, i) => [i, 0]),
        );
        h.t += 100;
      }
      l.say('mow', 1, 2, 3, 1, 1, 2.5, 3, 0);
    },
    /** Sleeps, forgets everything that is not written down, and wakes up. */ again() {
      for (const [n, e] of h.v.condition.save())
        if (e) disk.set(n, structuredClone(e));
        else disk.delete(n);
      const s = h.v.save();
      const v = new Visitors(() => h.t);
      for (const [n, e] of disk) assert.ok(v.condition.load(n, structuredClone(e)), n);
      if (s) v.load(JSON.parse(JSON.stringify(s)));
      h.v = v;
    },
  };
  h.v = new Visitors(() => h.t);
  return h;
};
// Nobody can say it is done while something is left. Then everybody hears of it, once. After an hour all of it comes back, over a minute, grass and dust in parts
{
  const h = house();
  const a = h.come(0);
  const b = h.come(1);
  a.say('round');
  assert.deepEqual(b.last('round'), { left: null, back: false });
  h.finish(a);
  a.say('round');
  assert.deepEqual(b.last('round'), { left: REST / 1000, back: false, party: true });
  const n = b.got.length;
  b.say('round');
  assert.equal(b.got.length, n);
  h.t += REST / 2;
  a.say('here');
  assert.equal(h.come(2).last('round').left, REST / 2000);
  assert.equal(h.come(3).last('round').party, undefined);
  h.t += REST / 2 - 1000;
  a.say('here');
  b.say('here');
  h.v.tick();
  assert.equal(b.last('round').back, false);
  assert.ok(h.v.due <= h.t + 1000);
  let all = {};
  const seen = [];
  const from = b.got.length;
  for (let i = 0; i < 70; i++) {
    h.t += 1000;
    if (h.v.due <= h.t) h.v.tick();
    if (i % 9 === 0) for (const l of [a, b]) l.say('here');
    const now = b.got
      .slice(from)
      .filter(m => m[0] === 'chores')
      .map(m => m[1]);
    all = Object.assign({}, ...now);
    seen.push(usual.filter(id => all[id]?.[1] === WAITS).length);
  }
  assert.ok(seen[2] < 6 && seen[30] > 1 && seen[30] < usual.length && seen[65] === usual.length, seen.join());
  assert.ok(b.got.slice(from).filter(m => m[0] === 'lawn').length >= 4);
  assert.deepEqual(b.last('lawn').cut, []);
  assert.deepEqual(b.last('round'), { left: null, back: false });
  assert.equal(h.v.save().inside.length, 2);
}
// With nobody there it happens too, through sleep, and the house is asleep again afterwards. An unfinished list keeps its usual time
{
  const h = house();
  const a = h.come(0);
  h.finish(a);
  a.say('round');
  h.v.lost(a);
  h.t += AWAY;
  h.v.tick();
  h.again();
  const { due } = h.v;
  assert.ok(due > h.t && due <= h.t + REST);
  h.t = due;
  h.v.tick();
  h.again();
  while (h.v.due !== null && h.v.due <= h.t + STAY) {
    h.t = h.v.due;
    h.v.tick();
  }
  h.again();
  assert.equal(h.v.due, null);
  const c = h.come(1).last('chores');
  for (const id of usual) assert.equal(c[id][1], WAITS, id);
  const many = RARE.filter(id => c[id]?.[1] === WAITS).length;
  assert.ok(many >= 1 && many <= 3, many);
}
{
  const h = house();
  const a = h.come(0);
  h.finish(a);
  a.say('chore', 'dishes', -1);
  a.say('round');
  assert.equal(a.last('round').left, null);
}
// The main breaker does not wait for the hour, not even right after it was used, but only when everything is done
{
  const h = house();
  const a = h.come(0);
  const pull = () => a.say('reset');
  const run = () => {
    for (let i = 0; i < 65; i++) {
      h.t += 1000;
      h.v.tick();
    }
  };
  a.say('chore', 'dishes', 1);
  const { dishes } = a.last('chores');
  pull();
  assert.ok(a.last('reset'));
  run();
  assert.equal(a.last('round').back, false);
  assert.equal(h.v.chores.all.dishes.state[1], dishes[1]);
  h.finish(a);
  a.say('round');
  assert.equal(a.last('round').left, REST / 1000);
  pull();
  assert.equal(a.last('no'), undefined);
  assert.deepEqual(a.last('round'), { left: null, back: true });
  run();
  for (const id of usual) assert.equal(h.v.chores.all[id].state[1], WAITS, id);
  assert.equal(a.last('round').back, false);
  pull();
  assert.equal(a.last('no'), 'reset');
}
// Two or three of the rare ones each time, never the same as the last time, and each of them soon has its turn
{
  let t = 1000;
  let came = [];
  const r = new Rounds({ usual: ['a'], worn: ['lawn'], done: () => true, again: id => came.push(id) });
  const had = new Map();
  let last = '';
  for (let i = 0; i < 60; i++) {
    came = [];
    assert.ok(r.finish(t));
    assert.ok(!r.finish(t));
    t += REST;
    r.tick(t, true);
    assert.ok(came.length < 4);
    assert.ok(!r.finish(t));
    t += OVER + 1;
    r.tick(t, true);
    assert.equal(came.filter(q => q === 'lawn').length, 5);
    assert.ok(came.includes('a'));
    const rare = came.filter(q => RARE.includes(q)).sort();
    assert.ok(rare.length === 2 || rare.length === 3);
    assert.notEqual(rare.join(), last);
    last = rare.join();
    for (const q of rare) had.set(q, i);
    assert.equal(r.on, false);
    for (const q of RARE) assert.ok(i - (had.get(q) ?? 0) < 25, q);
  }
  for (const bad of [
    null,
    5,
    {},
    { since: -1, last: [], queue: [] },
    { since: 0, last: ['x'], queue: [] },
    { since: 0, last: [], queue: 7 },
  ])
    assert.equal(r.load(bad), false);
}
// Another lamp each time
{
  const h = house();
  const a = h.come(0);
  let was = -1;
  for (let i = 0; i < 20; i++) {
    h.v.chores.all.bulb.again();
    const now = h.v.chores.all.bulb.state[2];
    assert.notEqual(now, was);
    was = now;
  }
  assert.ok(a.last('chores').bulb[1] <= FINISHED);
}
// A wrench on the basement floor goes home five minutes after the last one went away from it. The frog beside it stays, and so does what somebody holds
{
  const h = house();
  const a = h.come(0);
  const b = h.come(1);
  const wait = (ms, at) => {
    for (let i = 0; i < ms; i += 30_000) {
      h.t += 30_000;
      a.say('at', ...at);
      for (const l of [a, b]) l.say('here');
      if (h.v.due <= h.t) h.v.tick();
    }
  };
  for (const n of ['garage-wrench', 'frog']) a.say('set', `thing:${n}`, [1, -2, -1.69, -9, 0, 0, 0, 0]);
  a.say('set', 'thing:oil-can', [2, 0, 0, 0, 0, 0, 0, 0]);
  wait(3 * SOON, [-200, -169, -600]);
  assert.equal(b.last('home'), undefined);
  wait(SOON - 60_000, [500, 0, 900]);
  assert.equal(b.last('home'), undefined);
  wait(90_000, [500, 0, 900]);
  assert.deepEqual(b.last('home'), ['thing:garage-wrench']);
  assert.ok(!/wrench/.test(JSON.stringify(h.v.save().set)));
  a.say('set', 'thing:garage-wrench', [1, -2, -1.69, -9, 0, 0, 0, 0]);
  for (const l of [a, b]) h.v.lost(l);
  h.t += SOON + AWAY;
  h.v.tick();
  const c = h.come(2);
  assert.deepEqual(Object.keys(c.last('house').set), ['thing:frog']);
}
console.log('ok   chores start over after an hour, and tools go home');
