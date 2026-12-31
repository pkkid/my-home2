// The lists of the best results: who gets on them, which names, and that they stay. Run: node web/server/scores.test.mjs
import assert from 'node:assert/strict';
import { STEP } from './condition.ts';
import { name } from './names.ts';
import { TEN } from './ranks.ts';
import { RULES, Scores } from './scores.ts';
import { AWAY, Visitors } from './visitors.ts';

// Names: plain, short, and nothing rude, however it is spelled. The rude ones are turned by 13 letters
for (const [n, to] of [
  ['Ann', 'Ann'],
  ['  Uncle   Bob ', 'Uncle Bob'],
  ['Zoë', 'Zoë'],
  ['Jean-Luc', 'Jean-Luc'],
  ["O'Neil", "O'Neil"],
  ['Max 99', 'Max 99'],
  ['Cassandra', 'Cassandra'],
  ['Hancock', 'Hancock'],
  ['Titus', 'Titus'],
  ['Nigel', 'Nigel'],
  ['Cumming', 'Cumming'],
  ['Dickens', 'Dickens'],
  ['Essex', 'Essex'],
  ['Raccoon', 'Raccoon'],
  ['Grape', 'Grape'],
  ['Assad', 'Assad'],
])
  assert.equal(name(n), to, n);
for (const n of [
  '',
  '   ',
  '1234',
  'Bob 1999',
  'www.a.de',
  'a@b',
  'a/b',
  '<b>x</b>',
  'Bob\n\u202e',
  'x'.repeat(13),
  '😀😀',
  'Анна',
  'a_b',
  5,
  null,
  {},
  'A&B',
  '!!!',
])
  assert.equal(name(n), null, String(n));
const turn = s => s.replace(/[a-z]/g, c => String.fromCharCode(((c.charCodeAt(0) - 84) % 26) + 97));
for (const n of ['shpx', 'fu1g', 'f u v g', 'shhhpx', 'qvpx', 'ovt nff', 'avttre', 'a1ttre', 'phag', 'uvgyre'])
  assert.equal(name(turn(n)), null, n);

let t = 1e9;
const v = new Visitors(() => t);
const key = n => `visitor-${String(n).padStart(12, '0')}`;
const come = (n, at = v) => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    last: k => l.got.findLast(m => m[0] === k),
    say: (...m) => at.hear(l, JSON.stringify(m)),
  };
  at.hello(l, key(n));
  return l;
};
const a = come(0);
const b = come(1);
a.say('be', 0);
b.say('be', 1);
assert.deepEqual(a.last('scores'), ['scores', { lists: {} }]);
const mine = l => l.last('scores')[1].mine;
const list = (l, g) => l.last('scores')[1].lists[g];
// Only at the right PC, after a start, and with enough time for it
a.say('scores', 'add', 'snake', 20, 'Ann');
assert.equal(mine(a).why, 'odd');
a.say('scores', 'start', 'snake');
t += 60_000;
a.say('scores', 'add', 'snake', 20, 'Ann');
assert.equal(mine(a).why, 'odd');
a.say('sit', RULES.snake.seat);
a.say('scores', 'start', 'snake');
t += 10_000;
a.say('scores', 'add', 'snake', 90, 'Ann');
assert.equal(mine(a).why, 'odd');
t += 60_000;
a.say('scores', 'add', 'snake', 20.5, 'Ann');
assert.equal(mine(a).why, 'odd');
a.say('scores', 'add', 'snake', 20, 'a@b');
assert.equal(mine(a).why, 'name');
assert.equal(b.last('scores')[1].mine, undefined);
a.say('scores', 'add', 'snake', 20, ' Ann ');
assert.deepEqual(mine(a), { game: 'snake', place: 0 });
assert.deepEqual(list(b, 'snake'), [['Ann', 20]]);
assert.deepEqual(list(a, 'snake'), [['Ann', 20]]);
assert.equal(b.last('scores')[1].mine, undefined);
// Not all the time. Same results stay in the order they came, and only ten stay
t += 1000;
a.say('scores', 'add', 'snake', 2, 'Ann');
assert.equal(mine(a).why, 'soon');
for (let i = 0; i < TEN; i++) {
  t += 60_000;
  a.say('scores', 'add', 'snake', 20 + (i % 3), `Bob ${i}`);
}
const rows = list(b, 'snake');
assert.equal(rows.length, TEN);
assert.deepEqual(rows.slice(0, 4), [
  ['Bob 2', 22],
  ['Bob 5', 22],
  ['Bob 8', 22],
  ['Bob 1', 21],
]);
assert.deepEqual(rows.at(-1)[0], 'Bob 6');
t += 60_000;
a.say('scores', 'add', 'snake', 20, 'Late');
assert.equal(mine(a).why, 'low');
for (let i = 0; i < 20; i++) {
  t += 10_000;
  a.say('scores', 'add', 'snake', 1, 'Late');
}
assert.equal(mine(a).why, 'soon');
t += 36e5;
// Times: the shortest first. A game that was left and is finished later still counts
a.say('at', 1);
a.say('scores', 'start', 'solitaire');
t += 10_000;
a.say('scores', 'add', 'solitaire', 200, 'Ann');
assert.equal(mine(a).why, 'odd');
t += 240_000;
a.say('scores', 'start', 'snake');
t += 1000;
a.say('scores', 'start', 'solitaire');
t += 4000;
a.say('scores', 'add', 'solitaire', 200, 'Ann');
assert.equal(mine(a).place, 0);
t += 60_000;
a.say('scores', 'add', 'solitaire', 5, 'Ann');
assert.equal(mine(a).why, 'odd');
a.say('scores', 'add', 'solitaire', 150, 'Zoë');
assert.deepEqual(list(b, 'solitaire'), [
  ['Zoë', 150],
  ['Ann', 200],
]);
// A lawn that is left and goes on later keeps the time it had
a.say('sit', RULES.gnomes.seat);
a.say('scores', 'start', 'gnomes');
t += 1000;
a.say('scores', 'add', 'gnomes', 40000, 'Ann');
assert.equal(mine(a).why, 'odd');
t += 600_000;
a.say('scores', 'start', 'gnomes');
t += 7000;
a.say('scores', 'add', 'gnomes', 40000, 'Ann');
assert.equal(mine(a).place, 0);
for (const bad of [
  [],
  ['start'],
  ['add', '__proto__', 5, 'Ann'],
  ['add', 'chess', 5, 'Ann'],
  ['add', 'snake', NaN, 'Ann'],
  [{}, []],
])
  a.say('scores', ...bad);
// It stays when everybody has left, through sleep, and for days. An old state without lists loads, and a damaged one starts afresh
const saved = JSON.parse(JSON.stringify(v.condition.save()));
const part = saved.find(([n]) => n === 'scores')[1];
assert.ok(!/visitor-|"who"/.test(JSON.stringify(part)));
const house = JSON.parse(JSON.stringify(v.save()));
assert.ok(house.inside[0].playing);
{
  const w = new Visitors(() => t + 40 * STEP);
  for (const [n, e] of saved) if (n !== 'scores') assert.ok(w.condition.load(n, e), n);
  for (const p of house.inside) delete p.playing;
  w.load(house);
  assert.deepEqual(w.best, {});
  const c = come(2, w);
  c.say('be', 2);
  assert.deepEqual(c.last('scores')[1], { lists: {} });
}
{
  const w = new Visitors(() => t + 40 * STEP);
  assert.ok(w.condition.load('scores', part));
  assert.deepEqual(w.best, v.best);
  w.condition.renew();
  assert.deepEqual(w.best, v.best);
  assert.equal(w.strike('snake', 1, 'Nobody'), false);
  assert.equal(w.strike('snake', 1, 'Bob 2'), true);
  assert.equal(w.best.snake[0][0], 'Bob 5');
  assert.ok(w.condition.dirty);
  assert.equal(w.strike('constructor', 1, 'x'), false);
}
for (const bad of [
  null,
  5,
  [],
  { snake: 5 },
  { snake: [[1, 2], ['a@b', 5], ['Ann', 1e9], null] },
  { nothing: [['Ann', 5]] },
]) {
  const s = new Scores();
  s.load(bad);
  assert.deepEqual(s.told().lists, {});
}
v.lost(a);
v.lost(b);
t += AWAY;
v.tick();
assert.equal(v.best.snake.length, TEN);
console.log('scores: all good');
