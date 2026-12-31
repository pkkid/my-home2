// Plays rock, paper, scissors with made-up visitors and a made-up clock. Run: node web/server/signs.test.mjs
import assert from 'node:assert/strict';
import { ASKED, beats, CHOOSE, COUNT, QUIET, REST, SEEN } from './signs.ts';
import { AWAY, Visitors } from './visitors.ts';
let t = 1e6;
const fresh = () => new Visitors(() => t);
const key = n => `visitor-${String(n).padStart(12, '0')}`;
let v = fresh();
const come = n => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    say: (...m) => v.hear(l, JSON.stringify(m)),
    rps: (...m) => l.say('rps', ...m),
    get all() {
      return l.got.findLast(m => m[0] === 'rps')?.[1];
    },
    get duel() {
      return l.all?.[0] ?? null;
    },
  };
  v.hello(l, key(n));
  l.say('be', n);
  l.say('at', n * 100, 0, 0);
  return l;
};
const pass = ms => {
  t += ms;
  v.tick();
};
for (const [a, b, w] of [
  [0, 0, -1],
  [1, 1, -1],
  [2, 2, -1],
  [0, 1, 1],
  [1, 0, 0],
  [1, 2, 1],
  [2, 1, 0],
  [2, 0, 1],
  [0, 2, 0],
])
  assert.equal(beats(a, b), w, `${a} against ${b}`); // paper beats rock, scissors beat paper, rock beats scissors

const a = come(0);
const b = come(1);
const c = come(2);
// Only somebody who is here and near, and not oneself
a.rps('ask', 3);
a.rps('ask', 0);
a.rps('ask', 'x');
a.rps('ask');
assert.equal(a.duel, null);
b.say('at', 900, 0, 0);
a.rps('ask', 1);
assert.equal(a.duel, null);
b.say('at', 100, 250, 0);
a.rps('ask', 1);
assert.equal(a.duel, null);
b.say('at', 100, 0, 0);
a.rps('ask', 1);
assert.deepEqual([b.duel.phase, b.duel.two], ['ask', [0, 1]]);
// Only who was asked says yes, and nobody plays with two at a time
a.rps('yes');
c.rps('yes');
c.rps('ask', 1);
assert.equal(b.duel.phase, 'ask');
assert.equal(b.all.length, 1);
b.rps('yes');
assert.equal(a.duel.phase, 'choose');
// What somebody chose is a secret until both have, in every message to everybody. Nobody chooses twice, or for the last try
t += 500;
a.rps('pick', 5, 0);
a.rps('pick', 0, 1);
a.rps('pick', '0', 0);
assert.deepEqual(a.duel.ready, [false, false]);
a.rps('pick', 0, 0);
for (const l of [a, b, c]) {
  assert.deepEqual([l.duel.ready, l.duel.picks, l.duel.won], [[true, false], null, -1]);
  assert.ok(!JSON.stringify(l.got).includes('chosen'));
}
a.rps('pick', 1, 0);
b.rps('pick', 0, 0);
// Both at the same time. The same twice: again, with nothing left of the last try
assert.deepEqual([c.duel.phase, c.duel.picks, c.duel.won], ['show', [0, 0], -1]);
a.rps('stop');
a.rps('pick', 2, 0);
assert.equal(a.duel.phase, 'show');
pass(COUNT + SEEN - 1);
assert.equal(a.duel.phase, 'show');
pass(1);
assert.deepEqual([a.duel.phase, a.duel.try, a.duel.ready, a.duel.picks], ['choose', 1, [false, false], null]);
a.rps('pick', 0, 0);
assert.deepEqual(a.duel.ready, [false, false]);
b.rps('pick', 1, 1);
a.rps('pick', 0, 1);
assert.deepEqual([a.duel.phase, a.duel.won], ['show', 1]);
{
  const w = fresh();
  w.load(JSON.parse(JSON.stringify(v.save())));
  [a, b, c].forEach((l, n) => w.again(l, key(n)));
  v = w;
}
pass(COUNT + SEEN);
assert.deepEqual([a.duel.phase, a.duel.how, a.duel.wins, a.duel.picks], ['over', 'won', [0, 1], [0, 1]]);
// The other one asks for another game: the score goes on, seen from the other side. Two others have their own
b.rps('ask', 0);
assert.deepEqual(
  [a.duel.two, a.duel.wins],
  [
    [1, 0],
    [1, 0],
  ],
);
const d = come(3);
d.rps('ask', 2);
assert.equal(a.all.length, 2);
c.rps('no');
assert.equal(a.all[1].how, 'no');
d.rps('ask', 2);
assert.equal(a.all[1].phase, 'over');
t += QUIET;
d.rps('ask', 2);
assert.equal(a.all.at(-1).phase, 'ask');
d.rps('no');
// Nobody answers, nobody chooses, or walks away
pass(ASKED);
assert.equal(a.duel, null);
a.rps('ask', 1);
b.rps('yes');
a.rps('pick', 0, 0);
pass(CHOOSE);
assert.deepEqual([a.duel.how, a.duel.won, a.duel.picks, a.duel.ready], ['late', -1, null, [false, false]]);
pass(REST);
assert.equal(a.duel, null);
a.rps('ask', 1);
b.rps('yes');
b.say('at', 2000, 0, 0);
b.rps('pick', 0, 0);
assert.equal(a.duel.how, 'left');
b.say('at', 100, 0, 0);
a.rps('ask', 1);
b.rps('yes');
b.rps('stop');
assert.equal(a.duel.how, 'left');
a.rps('ask', 1);
b.rps('yes');
t += 1000;
v.lost(b);
pass(AWAY);
assert.equal(a.duel.how, 'left');
pass(REST);
assert.equal(a.duel, null);
assert.equal(v.due > t, true);
console.log('ok   rock, paper, scissors keeps its rules');
