// A mile on the walker with made-up visitors and a made-up clock: who gets a crown, who sees it, and when it is gone. Run: node web/server/mile.test.mjs
import assert from 'node:assert/strict';
import { FASTEST, Miles } from './mile.ts';
import { AWAY, Visitors } from './visitors.ts';
import { RULES } from './scores.ts';
import { MILES, TOP } from '../src/upkeep/stride.ts';
let t = 1e6;
let v = new Visitors(() => t);
const key = n => `visitor-${String(n).padStart(12, '0')}`;
const come = (n, who = n) => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    say: (...m) => v.hear(l, JSON.stringify(m)),
    mile: (...m) => l.say('mile', ...m),
    get worn() {
      return l.got.findLast(m => m[0] === 'mile')[1].worn;
    },
  };
  v.hello(l, key(n));
  l.say('be', who);
  l.say('at', 0, 0, 0, 0, 0, 0, 0, 0, 80, 0, 0);
  return l;
};
assert.equal(FASTEST, Math.round(3600 / (MILES * TOP)), 'a mile at full speed counts, and nothing faster');
const a = come(0);
const b = come(1);
assert.deepEqual(b.worn, []);
// Without beginning, too early, too fast, or nonsense: nothing
a.mile('done', 400);
a.mile('go');
a.mile('done', 400);
t += 300_000;
a.mile('done', 400);
a.mile('done', 200);
a.mile('done', 'x');
a.mile('done');
a.mile('done', null);
assert.deepEqual(b.worn, []);
// A whole one: everybody sees it, and whoever comes later. Another one needs its own time, and the best counts
a.mile('go');
t += 100_000;
a.mile('done', 399.6);
assert.deepEqual([a.worn, b.worn], [[[0, 400]], [[0, 400]]]);
assert.deepEqual(come(2).worn, [[0, 400]]);
a.mile('done', 360);
assert.deepEqual(b.worn, [[0, 400]]);
t += 361_000;
a.mile('done', 361);
assert.deepEqual(b.worn, [[0, 361]]);
// It comes along to another character, survives sleep, a reload, and the main breaker, and goes with the visitor
a.say('be', 3);
assert.deepEqual(b.worn, [[3, 361]]);
{
  const w = new Visitors(() => t);
  w.load(JSON.parse(JSON.stringify(v.save())));
  w.again(a, key(0));
  w.again(b, key(1));
  v = w;
}
a.say('at', 0, 0, 0, 0, 0, 0, 0, 0, 80, 0, 0);
assert.deepEqual(come(0, 3).worn, [[3, 361]]);
{
  const m = new Miles();
  m.ask(0, 'k', ['go'], 0);
  assert.ok(m.playing());
}
v.lost(b);
v.lost(a);
const c = come(0, 3);
v.lost(c);
t += AWAY;
v.tick();
const d = come(5, 3);
assert.deepEqual(d.worn, []);
d.say('be', 0);
assert.deepEqual(d.worn, []);
// The list of the fastest: from the walker only, not faster than possible, not before that much time went by, and the name can be typed after getting off
{
  v = new Visitors(() => t);
  const a = come(10, 0);
  const b = come(11, 1);
  const mine = () => a.got.findLast(m => m[0] === 'scores')[1].mine;
  const add = (s, who = 'Ann') => a.say('scores', 'add', 'mile', s, who);
  a.say('scores', 'start', 'mile');
  t += 400_000;
  add(400);
  assert.equal(mine().why, 'odd');
  a.say('sit', RULES.mile.seat);
  a.say('scores', 'start', 'mile');
  t += 100_000;
  add(400);
  assert.equal(mine().why, 'odd');
  t += 300_000;
  add(FASTEST - 1);
  assert.equal(mine().why, 'odd');
  a.say('sit', '');
  add(400);
  assert.deepEqual(mine(), { game: 'mile', place: 0 });
  t += 10_000;
  add(380, 'Bob');
  assert.deepEqual(b.got.findLast(m => m[0] === 'scores')[1].lists.mile, [
    ['Bob', 380],
    ['Ann', 400],
  ]);
}
console.log('ok   a mile keeps its rules');
