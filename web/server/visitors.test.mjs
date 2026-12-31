// Plays the rules of the shared house with made-up visitors and a made-up clock. Run: node web/server/visitors.test.mjs
import assert from 'node:assert/strict';
import { AWAY, IDLE, Visitors, WARN } from './visitors.ts';
import { STEP } from './condition.ts';
import { DARK, RESET, STAY } from './left.ts';
Math.random = () => 0.5;
let t = 1e6;
const v = new Visitors(() => t);
const key = n => `visitor-${String(n).padStart(12, '0')}`;
const come = n => {
  const l = {
    got: [],
    open: true,
    send: s => l.got.push(JSON.parse(s)),
    close: () => {
      l.open = false;
    },
    last: k => l.got.findLast(m => m[0] === k),
    say: (...m) => v.hear(l, JSON.stringify(m)),
  };
  v.hello(l, key(n));
  return l;
};
const a = [0, 1, 2, 3].map(come);
for (const l of a) assert.deepEqual(l.last('in')[1], { taken: [], who: -1 });
a[0].say('be', 0);
a[1].say('be', 0);
assert.deepEqual(a[1].last('no'), ['no', 'be']);
assert.deepEqual(a[1].last('taken'), ['taken', [0]]);
a[1].say('be', 1);
a[2].say('be', 2);
a[3].say('be', 3);
assert.deepEqual(a[3].last('you'), ['you', 3]);
const e = come(4);
const f = come(5);
assert.deepEqual(e.last('line'), ['line', 1]);
assert.deepEqual(f.last('line'), ['line', 2]);
e.say('be', 0);
assert.equal(e.last('you'), undefined);
a[0].say('at', 1, 2, 3);
assert.deepEqual(a[1].last('at'), ['at', 0, 1, 2, 3]);
assert.equal(a[0].last('at'), undefined);
a[0].say('at', 'x');
a[0].say('at', NaN);
assert.deepEqual(a[1].last('at'), ['at', 0, 1, 2, 3]);
a[0].say('set', 'front-door', [1]);
a[0].say('sit', 'sofa#1');
a[1].say('sit', 'sofa#1');
assert.deepEqual(a[1].last('no'), ['no', 'sit']);
a[2].say('mow', 1, 2, 3);
assert.equal(a[1].last('mow'), undefined);
a[2].say('mow', 1, 2, 3, 1, 1, 2.5, 3, 0);
assert.deepEqual(a[1].last('mow'), ['mow', 1, 2, 3, 1, 1, 2.5, 3, 0]);
// A reload comes back to the same place, and sees the house as it is
v.lost(a[3]);
t += AWAY - 1;
v.tick();
const back = come(3);
assert.equal(back.last('in')[1].who, 3);
const h = back.last('house')[1];
assert.deepEqual(
  [h.set, h.sit, h.cut, h.old, h.at],
  [{ 'front-door': [1] }, [[0, 'sofa#1']], [1, 2, 3, 1, 1, 2.5, 3, 0], [[2, 0]], [[0, 1, 2, 3]]],
);
// Whoever stays away loses it to the first in line, who may take the free character
v.lost(back);
t += AWAY;
v.tick();
assert.deepEqual(a[0].last('gone'), ['gone', 3]);
assert.deepEqual(e.last('in')[1], { taken: [0, 1, 2], who: -1 });
assert.deepEqual(f.last('line'), ['line', 1]);
e.say('be', 3);
assert.deepEqual(e.last('you'), ['you', 3]);
// The same tab twice: the older one goes
const twin = come(0);
assert.deepEqual(a[0].last('out'), ['out', 'elsewhere']);
assert.equal(a[0].open, false);
assert.equal(twin.last('you')[1], 0);
// Sleep: everything is still there afterwards
const s = JSON.parse(JSON.stringify(v.save()));
const w = new Visitors(() => t);
w.load(s);
assert.ok(w.again(twin, key(0)));
assert.equal(w.save().inside.length, 4);
assert.ok(!/cut|lawn/.test(JSON.stringify(s)));
for (const bad of [{}, { inside: 5 }, { inside: [null], line: [], set: [] }, { ...s, set: 7 }]) {
  const u = new Visitors(() => t);
  assert.throws(() => u.load(bad));
  assert.equal(u.due, null);
}
// Doing nothing: a warning, then out. A word in time keeps the place
t += IDLE - WARN;
v.tick();
assert.ok(a[1].last('warn'));
a[1].say('here');
a[2].say('at', 5, 0, 100, 0); // a page says such things by itself
a[2].say('rps', 'join');
t += WARN;
v.tick();
assert.deepEqual(a[2].last('out'), ['out', 'idle']);
assert.equal(a[1].last('out'), undefined);
// Too many messages at once are dropped, and nonsense does no harm
const n = twin.got.length;
for (let i = 0; i < 200; i++) a[1].say('at', i);
assert.ok(f.last('in'));
v.hear(a[1], 'x'.repeat(9000));
v.hear(a[1], '{');
const bad = { got: [], send: s => bad.got.push(s), close() {} };
assert.equal(v.hello(bad, 'short'), false);
assert.ok(twin.got.length - n <= 40);
// The doorbell: only from beside the door, not all the time, and everybody else hears it
t += 5000;
const rings = l => l.got.filter(m => (Array.isArray(m) ? m : JSON.parse(m))[0] === 'ring').length;
const heard = rings(f);
a[1].say('at', 900, 0, 100, 0);
a[1].say('ring');
assert.equal(rings(f), heard);
a[1].say('at', -90, 0, 100, 0, 0, 0, 0, 0, 82, 0, 0);
a[1].say('ring');
assert.equal(rings(f), heard + 1);
assert.deepEqual(f.last('ring'), ['ring', a[1].last('you')[1]]);
assert.equal(rings(a[1]), 0);
for (let i = 0; i < 10; i++) a[1].say('ring');
assert.equal(rings(f), heard + 1);
t += 1500;
a[1].say('ring', 'x'.repeat(50));
assert.equal(rings(f), heard + 2);
assert.deepEqual(f.last('ring').length, 2);
// Waving: once at a time, and only who did it is told
for (let i = 0; i < 5; i++) a[1].say('wave', 'nonsense');
assert.deepEqual(
  f.got.filter(m => m[0] === 'wave'),
  [['wave', a[1].last('you')[1]]],
);
t += 1500;
a[1].say('wave');
assert.equal(f.got.filter(m => m[0] === 'wave').length, 2);
assert.equal(a[1].last('wave'), undefined);
// Real time goes by while somebody is there: everybody gets the lawn anew, a little longer
t += STEP;
a[1].say('here');
assert.equal(a[1].last('lawn')[1].old[0][1], 1);
assert.deepEqual(a[1].last('lawn')[1].cut, [1, 2, 3, 1, 1, 2.5, 3, 0]);
// Also when the lawn is written down just then
t += STEP;
v.condition.save();
a[1].say('here');
assert.equal(a[1].last('lawn')[1].old[0][1], 2);
// The last one turns off the light. Doors and things stay as they were left, but what somebody held goes home, and nothing in what is kept is about anybody
a[1].say('set', 'thing:frog', [1, 2, 0, 3, 0, 0, 0, 0]);
a[1].say('set', 'thing:book', [2, 1, 0, 0, 0, 0, 0, 0]);
a[1].say('set', 'thing:cup', [1, 2, 0, 3, 0, 0, 0, 0]);
a[1].say('set', 'thing:cup', [0, 0, 0, 0, 0, 0, 0, 0]);
for (const l of [a[1], e, f, twin]) v.lost(l);
t += AWAY;
v.tick();
const rest = JSON.parse(JSON.stringify(v.save()));
assert.deepEqual([rest.inside, rest.line], [[], []]);
assert.ok(!/visitor-/.test(JSON.stringify(rest)));
assert.equal(v.due, t + STAY);
v.condition.again('lawn');
const kept = v.condition.save();
assert.deepEqual(
  kept.map(([n, e]) => [n, Object.keys(e)]),
  [['lawn', ['v', 'step', 'data']]],
);
assert.equal(kept[0][1].data.byteLength, 16);
const left = { 'front-door': [1], 'thing:frog': [1, 2, 0, 3, 0, 0, 0, 0] };
// The service sleeps meanwhile. Whoever comes in time finds it all, later everything is at home and nothing is kept any more
{
  const u = new Visitors(() => t + STAY - 1);
  const l = { got: [], send: s => l.got.push(JSON.parse(s)), close() {} };
  u.load(rest);
  u.hello(l, key(8));
  u.hear(l, '["be",2]');
  assert.deepEqual(l.got.findLast(m => m[0] === 'house')[1].set, left);
}
{
  const u = new Visitors(() => t + STAY);
  u.load(rest);
  u.tick();
  assert.equal(u.due, null);
  assert.equal(u.save(), null);
  const l = { got: [], send: s => l.got.push(JSON.parse(s)), close() {} };
  const w = new Visitors(() => t + STAY);
  w.load(rest);
  w.hello(l, key(8));
  w.hear(l, '["be",2]');
  assert.deepEqual(l.got.findLast(m => m[0] === 'house')[1].set, {});
}
const next = come(9);
next.say('be', 1);
assert.deepEqual(next.last('house')[1], { set: left, sit: [], cut: [1, 2, 3, 1, 1, 2.5, 3, 0], old: [[2, 2]], at: [] });
// The main breaker: everything goes home, but not what somebody holds or rides, and not twice in ten minutes
{
  const o = come(10);
  o.say('be', 2);
  next.say('set', 'thing:book', [2, 1, 0, 0, 0, 0, 0, 0]);
  next.say('set', 'tool:vacuum', [2, 1, 0, 1, 0]);
  next.say('set', 'mower', [1, 0, 1, 0, 0, 0, 0, 0]);
  next.say('at', 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0);
  o.say('reset');
  assert.deepEqual(next.last('reset')[1], {
    by: 2,
    dark: DARK,
    set: { 'thing:book': [2, 1, 0, 0, 0, 0, 0, 0], mower: [1, 0, 1, 0, 0, 0, 0, 0] },
  });
  assert.ok(next.last('chess'));
  o.say('reset');
  assert.deepEqual(o.last('no'), ['no', 'reset', RESET / 1000]);
  assert.equal(o.got.filter(m => m[0] === 'reset').length, 1);
  t += RESET;
  next.say('here');
  o.say('reset');
  assert.equal(o.got.filter(m => m[0] === 'reset').length, 2);
  // A thing nobody touched for hours goes home once nobody is near it
  o.say('set', 'thing:frog', [1, 2, 0, 3, 0, 0, 0, 0]);
  o.say('at', 200, 0, 300, 0);
  for (let i = 0; i < STAY / 1e5; i++) {
    t += 1e5;
    o.say('here');
    next.say('here');
    v.tick();
  }
  assert.equal(o.last('home'), undefined);
  o.say('at', 2000, 0, 300, 0);
  next.say('at', 2000, 0, 0, 0);
  v.tick();
  assert.deepEqual(next.last('home'), ['home', ['thing:frog']]);
}
t += 14 * 864e5;
const long = new Visitors(() => t);
assert.ok(long.condition.load('lawn', kept[0][1]));
const l = { got: [], send: s => l.got.push(JSON.parse(s)), close() {} };
long.hello(l, key(1));
long.hear(l, '["be",0]');
assert.deepEqual(l.got.findLast(m => m[0] === 'house')[1].cut, []);
// Another character during a visit: the others see the old one go and the new one take the seat, and nobody can be two people
{
  const u = new Visitors(() => t);
  const into = n => {
    const l = {
      got: [],
      send: x => l.got.push(JSON.parse(x)),
      close() {},
      last: k => l.got.findLast(m => m[0] === k),
      say: (...m) => u.hear(l, JSON.stringify(m)),
    };
    u.hello(l, key(n));
    return l;
  };
  const [p, q] = [into(20), into(21)];
  p.say('be', 0);
  q.say('be', 1);
  p.say('at', 1, 2, 3);
  p.say('sit', 'sofa#1');
  q.got.length = 0;
  p.say('be', 2);
  assert.deepEqual(p.last('you'), ['you', 2]);
  assert.deepEqual(
    q.got.filter(m => ['gone', 'taken', 'sit'].includes(m[0])),
    [
      ['gone', 0],
      ['taken', [2, 1]],
      ['sit', 2, 'sofa#1'],
    ],
  );
  p.say('at', 1, 2, 4);
  assert.deepEqual(q.last('at'), ['at', 2, 1, 2, 4]);
  p.got.length = 0;
  p.say('be', 1);
  assert.deepEqual(p.last('no'), ['no', 'be']);
  assert.equal(p.last('you'), undefined);
  p.say('at', 1, 2, 5);
  assert.deepEqual(q.last('at'), ['at', 2, 1, 2, 5]);
  q.say('be', 0);
  assert.deepEqual(q.last('you'), ['you', 0]); // refused, and still the same one. The first character is free again
}
// A reload stands up. Otherwise the seat would be taken until that visitor leaves
{
  const u = new Visitors(() => t);
  const into = n => {
    const l = {
      got: [],
      send: x => l.got.push(JSON.parse(x)),
      close() {},
      last: k => l.got.findLast(m => m[0] === k),
      say: (...m) => u.hear(l, JSON.stringify(m)),
    };
    u.hello(l, key(n));
    return l;
  };
  const [p, q] = [into(20), into(21)];
  p.say('be', 0);
  q.say('be', 1);
  p.say('sit', 'sofa#1');
  u.lost(p);
  into(20);
  assert.deepEqual(q.last('sit'), ['sit', 0, '']);
  q.say('sit', 'sofa#1');
  assert.equal(q.last('no'), undefined);
}
console.log('ok   the shared house keeps its rules');
