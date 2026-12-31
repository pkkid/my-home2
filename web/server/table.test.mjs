// Plays chess through the service with made-up visitors and a made-up clock. Run: node web/server/table.test.mjs
import assert from 'node:assert/strict';
import { move, QUEEN } from './chess.ts';
import { COMPUTER, HOLD, REST, Table } from './table.ts';
import { STAY } from './left.ts';
import { AWAY, IDLE, Visitors } from './visitors.ts';
let t = 1e6;
const fresh = () => new Visitors(() => t);
const key = n => `visitor-${String(n).padStart(12, '0')}`;
let v = fresh();
const sq = s => 'abcdefgh'.indexOf(s[0]) + (s[1] - 1) * 8;
const mv = s => move(sq(s.slice(0, 2)), sq(s.slice(2, 4)), s[4] ? QUEEN : 0);
const come = (n, who = n) => {
  const l = {
    got: [],
    send: s => l.got.push(JSON.parse(s)),
    close() {},
    ask: (...m) => v.hear(l, JSON.stringify(['chess', ...m])),
    say: (...m) => v.hear(l, JSON.stringify(m)),
    play: s => l.ask('move', mv(s), l.game.moves.length),
    get game() {
      return l.got.findLast(m => m[0] === 'chess')?.[1];
    },
  };
  v.hello(l, key(n));
  l.say('be', who);
  return l;
};
const pass = ms => {
  t += ms;
  v.tick();
};
// Nobody plays: only the clock can be chosen, and nothing can be moved
const a = come(0);
const b = come(1);
assert.deepEqual(a.game.players, [-1, -1]);
a.play('e2e4');
a.ask('give');
a.ask('clock', 7);
assert.deepEqual([a.game.players, a.game.moves, a.game.clock], [[-1, -1], [], 0]);
a.ask('level', 900);
assert.equal(a.game.level, 1000);
a.ask('level', 1500);
assert.equal(b.game.level, 1500);
a.ask('clock', 5);
assert.equal(b.game.clock, 5);
a.ask('clock', 0);
// Alone against the computer, whose moves come from the same page. Nobody else can move for it
a.ask('sit', 1);
assert.deepEqual(b.game.players, [COMPUTER, 0]);
b.play('e2e4');
assert.equal(a.game.moves.length, 0);
a.play('e2e5');
assert.equal(a.game.moves.length, 0);
a.play('e2e4');
a.play('e7e5');
assert.equal(b.game.moves.length, 2);
a.ask('move', mv('g1f3'), 1);
a.ask('move', 'g1f3', 2);
a.ask('move', null, 2);
a.ask('move');
assert.equal(b.game.moves.length, 2);
// Somebody takes over from the computer, whatever side they asked for. Then everybody moves only their own pieces, and a third one only looks
b.ask('sit', 1);
assert.deepEqual(a.game.players, [1, 0]);
a.play('g1f3');
assert.equal(a.game.moves.length, 2);
b.play('g1f3');
assert.equal(a.game.moves.length, 3);
const c = come(2);
assert.equal(c.game.moves.length, 3);
c.ask('sit', 0);
c.play('b8c6');
c.ask('give');
c.ask('clear');
assert.deepEqual([c.game.players, c.game.moves.length, c.game.over], [[1, 0], 3, null]);
// A draw needs both, and a move is an answer, too
a.ask('draw');
assert.equal(b.game.draw, 1);
a.ask('draw');
a.ask('agree');
assert.equal(b.game.over, null);
b.ask('no');
assert.equal(b.game.draw, -1);
a.ask('draw');
a.play('b8c6');
assert.equal(b.game.draw, 1);
b.play('f1c4');
assert.equal(b.game.draw, -1);
b.ask('draw');
a.ask('draw');
assert.deepEqual(c.game.over, { how: 'agreed', won: -1 });
// Again, with the same two, on the sides they ask for. The clock begins with the first move, and only one of them runs
a.ask('clock', 5);
assert.deepEqual(a.game.players, [-1, -1]);
a.ask('sit', 0);
b.ask('sit', 1);
pass(60_000);
assert.deepEqual([a.game.players, a.game.left, a.game.runs], [[0, 1], [300_000, 300_000], -1]);
a.play('f2f3');
t += 20_000;
b.play('e7e5');
assert.deepEqual([a.game.left, a.game.runs], [[300_000, 280_000], 0]);
t += 5_000;
a.play('g2g4');
t += 1_000;
b.play('d8h4');
assert.deepEqual([a.game.over, a.game.left, a.game.runs], [{ how: 'mate', won: 1 }, [295_000, 279_000], -1]);
b.ask('sit', 0);
assert.deepEqual([a.game.players, a.game.moves], [[1, 0], []]);
c.say('here');
b.play('e2e4');
assert.equal(v.due <= t + 300_000, true);
pass(200_000);
c.say('here');
pass(99_999);
assert.equal(a.game.over, null);
pass(1);
assert.deepEqual(a.game.over, { how: 'time', won: 0 });
assert.equal(a.game.left[1], 0);
pass(REST);
assert.deepEqual(a.game.players, [-1, -1]);
// Thinking for long is fine for whoever is there. Sitting there without touching anything is being away
a.ask('clock', 0);
a.ask('sit', 0);
b.ask('sit', 1);
a.play('e2e4');
for (let i = 0; i < 9; i++) {
  for (const l of [a, b, c]) l.say('here');
  pass(60_000);
}
assert.deepEqual(
  a.got.filter(m => m[0] === 'warn' || m[0] === 'out'),
  [],
);
b.play('e7e5');
// The clock and the strength can still be set until the first move, by whoever plays
{
  const w = new Table();
  w.ask(0, 'k', ['sit', 0], t);
  assert.equal(w.ask(1, 'l', ['clock', 15], t), false);
  assert.equal(w.ask(0, 'k', ['clock', 15], t), true);
  assert.equal(w.ask(0, 'k', ['level', 600], t), true);
  assert.deepEqual([w.told(t).left, w.told(t).level], [[900_000, 900_000], 600]);
  w.ask(0, 'k', ['move', mv('e2e4'), 0], t);
  assert.equal(w.ask(0, 'k', ['clock', 3], t) || w.ask(0, 'k', ['level', 800], t), false);
  const s = new Table();
  s.load(JSON.parse(JSON.stringify(w.save())));
  assert.equal(s.told(t).level, 600);
}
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
a.play('d8d5');
assert.equal(a.game.moves.length, 2);
a.play('g1f3');
assert.equal(a.game.moves.length, 3);
b.play('e8e7');
b.play('d7d6');
assert.equal(a.game.moves.length, 4);
// A player reloads the page: nothing happens. They are gone for longer: they get their side back, also as somebody else
v.lost(b);
t += 5000;
v.tick();
const b2 = come(1);
assert.deepEqual([b2.game.players, b2.game.away, b2.game.moves.length], [[0, 1], [false, false], 4]);
v.lost(b2);
pass(AWAY);
assert.deepEqual(a.game.away, [false, true]);
pass(60_000);
a.say('here');
c.say('here');
const b3 = come(1, 3);
assert.deepEqual([a.game.players, a.game.away, a.game.over], [[0, 3], [false, false], null]);
// Another character is the same player. Somebody who only walked away can be replaced after a moment, and after a while the game is over
b3.say('be', 1);
assert.deepEqual(
  [a.game.players, a.game.away],
  [
    [0, 1],
    [false, false],
  ],
);
b3.ask('near', 0);
assert.equal(a.game.away[1], true);
c.ask('sit', 1);
assert.equal(a.game.players[1], 1);
b3.ask('near', 1);
b3.ask('near', 0);
t += 20_000;
c.ask('sit', 0);
assert.deepEqual(a.game.players, [0, 2]);
c.ask('near', 0);
for (let i = 0; i < 3; i++) {
  for (const l of [a, c]) l.say('here');
  pass(HOLD / 3);
}
assert.deepEqual(a.game.over, { how: 'left', won: 0 });
// Alone, the pieces can be put back in the middle of a game, and stay as they are when nobody is there, for anybody who wants to go on. The computer can say yes to a draw
a.ask('clear');
assert.deepEqual(a.game.players, [-1, -1]);
a.ask('sit', 0);
a.play('e2e4');
a.ask('draw');
a.ask('agree');
assert.equal(a.game.over.how, 'agreed');
a.ask('clear');
a.ask('sit', 0);
a.play('e2e4');
a.ask('near', 0);
for (let i = 0; i < 3; i++) {
  a.say('here');
  c.say('here');
  pass(HOLD / 3);
}
assert.deepEqual([a.game.moves.length, a.game.players, a.game.away], [1, [-2, COMPUTER], [true, false]]);
c.ask('sit', 0);
assert.deepEqual([a.game.moves.length, a.game.players, a.game.away], [1, [2, COMPUTER], [false, false]]);
c.play('e7e5');
assert.equal(a.game.moves.length, 2);
c.ask('clear');
assert.deepEqual(a.game.moves, []);
// Everybody leaves: the next one finds the board as it was left and plays on. Hours later it is as it always is
a.ask('sit', 0);
a.play('e2e4');
pass(IDLE);
const d = come(5, 0);
assert.deepEqual([d.game.players, d.game.moves.length], [[-2, COMPUTER], 1]);
d.ask('sit', 0);
d.play('e7e5');
assert.equal(d.game.moves.length, 2);
v.lost(d);
pass(AWAY);
assert.equal(v.due, t + STAY);
pass(STAY);
assert.equal(v.due, null);
assert.deepEqual(come(6, 0).game.moves, []);
// Away from the board first, and then out of the house: the next one with that character is somebody else, and the player can come back as another one
{
  const g = new Table();
  g.ask(0, 'one', ['sit', 0], 10);
  g.ask(1, 'two', ['sit', 1], 10);
  g.ask(0, 'one', ['near', 0], 20);
  assert.ok(g.leave(0, 30));
  assert.deepEqual(g.told(40).players, [-2, 1]);
  assert.equal(g.ask(0, 'new', ['give'], 50), false);
  assert.ok(g.back(2, 'one', 60));
  assert.deepEqual(
    [g.told(70).players, g.told(70).away],
    [
      [2, 1],
      [false, false],
    ],
  );
}
// Without the service the game goes on alone, against the computer
{
  const alone = Table.from(
    {
      players: [2, 1],
      moves: [mv('e2e4')],
      clock: 5,
      left: [1000, 9000],
      runs: 1,
      away: [false, false],
      draw: -1,
      over: null,
    },
    1,
    50,
  );
  assert.deepEqual(alone.told(1050).players, [COMPUTER, 1]);
  assert.equal(alone.told(1050).left[1], 8000);
  assert.ok(alone.ask(1, '', ['move', mv('e7e5'), 1], 1050));
}
console.log('ok   the chess board keeps its order');
