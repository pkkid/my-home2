// Plays hide and seek with made-up visitors and a made-up clock. Run: node web/server/game.test.mjs
import assert from 'node:assert/strict';
import { CALL, HIDE, QUIET, REST, SEEK } from './game.ts';
import { AWAY, IDLE, Visitors, WARN } from './visitors.ts';
let t = 1e6;
let dice = 0;
const fresh = () =>
  new Visitors(
    () => t,
    () => dice,
  );
const key = n => `visitor-${String(n).padStart(12, '0')}`;
let v = fresh();
const come = n => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    say: (...m) => v.hear(l, JSON.stringify(m)),
    get game() {
      return l.got.findLast(m => m[0] === 'game')?.[1];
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
// One alone cannot play. With a second one, the round starts at once when both want to
const a = come(0);
a.say('play', 1);
assert.equal(a.game, null);
const b = come(1);
a.say('play', 1);
assert.deepEqual(b.game, { phase: 'call', players: [0], seeker: -1, found: [], won: [], left: CALL });
b.say('play', 1);
assert.deepEqual(a.game, { phase: 'hide', players: [0, 1], seeker: 0, found: [], won: [], left: HIDE });
a.say('tag', 1);
assert.equal(a.game.found.length, 0);
// Time is told by the service, also in the middle of a round
t += 1000;
const c = come(2);
assert.equal(c.game.phase, 'hide');
assert.equal(c.game.left, HIDE - 1000);
assert.equal(v.due, t + HIDE - 1000);
pass(HIDE - 1000);
assert.equal(c.game.phase, 'seek');
c.say('play', 1);
assert.equal(c.game.players.length, 2);
// Only the seeker finds somebody, only players, only close by, and only once
b.say('tag', 0);
a.say('tag', 2);
a.say('tag', 0);
a.say('tag', 'x');
assert.equal(a.game.phase, 'seek');
b.say('at', 900, 0, 0);
a.say('tag', 1);
assert.equal(a.game.phase, 'seek');
b.say('at', 100, 0, 200);
a.say('tag', 1);
assert.deepEqual([c.game.phase, c.game.found, c.game.won], ['over', [1], [1]]);
// The next round: whoever was found first seeks. Who does not join is left alone, and the call ends by itself
a.say('play', 1);
assert.deepEqual([c.game.phase, c.game.players, c.game.won], ['call', [0], [1]]);
b.say('play', 1);
assert.equal(c.game.phase, 'call');
pass(CALL);
assert.deepEqual([c.game.phase, c.game.seeker, c.game.players], ['hide', 1, [0, 1]]);
// The service sleeps and wakes up in the middle of it
{
  const w = fresh();
  w.load(JSON.parse(JSON.stringify(v.save())));
  for (const [l, n] of [
    [a, 0],
    [b, 1],
    [c, 2],
  ])
    w.again(l, key(n));
  v = w;
}
pass(HIDE);
assert.deepEqual([a.game.phase, a.game.seeker], ['seek', 1]);
// The seeker leaves: the round is over, without a winner. After a while it is forgotten
v.lost(b);
t += AWAY - 1;
v.tick();
assert.equal(a.game.phase, 'seek');
pass(1);
assert.deepEqual([a.game.phase, a.game.won, a.game.players], ['over', [], [0]]);
pass(REST);
assert.equal(a.game, null);
// Three players: one leaves, one is found, and the last one found wins. Whoever changes who they are leaves too
dice = 0.99;
const d = come(3);
for (const l of [a, c, d]) l.say('play', 1);
assert.deepEqual([a.game.phase, a.game.seeker], ['hide', 3]);
pass(HIDE);
for (const l of [a, c]) l.say('at', 300, 0, 0);
a.say('be', 1);
assert.deepEqual([d.game.phase, d.game.players], ['seek', [2, 3]]);
d.say('tag', 2);
assert.deepEqual([d.game.phase, d.game.won], ['over', [2]]);
for (const l of [a, c, d]) l.say('play', 1);
assert.equal(d.game.seeker, 2);
pass(HIDE);
a.say('play', 0);
assert.equal(d.game.phase, 'seek');
d.say('play', 0);
assert.deepEqual([d.game.phase, d.game.won, d.game.players], ['over', [], [2]]);
pass(REST);
// Nobody is found: everyone still hidden wins. Sitting still for that long is not being away
for (const l of [a, c, d]) l.say('play', 1);
pass(HIDE);
for (let i = 0; i < SEEK / 10000 - 1; i++) pass(10000);
assert.equal(d.game.phase, 'seek');
pass(10000);
assert.deepEqual([d.game.phase, d.game.won.sort()], ['over', [1, 2]]);
assert.ok(!a.got.some(m => m[0] === 'warn' || m[0] === 'out'));
pass(REST);
assert.ok(HIDE + SEEK < IDLE - WARN);
// Nobody comes: nobody is asked again for a while
a.say('play', 1);
pass(CALL);
assert.equal(c.game, null);
c.say('play', 1);
assert.equal(c.game, null);
t += QUIET;
c.say('play', 1);
assert.equal(c.game.phase, 'call');
c.say('play', 0);
assert.equal(c.game, null);
console.log('ok   hide and seek keeps its rules');
