// The dining table with Sealed with Wax on it, through the service, with made-up visitors and a made-up clock.   node web/server/letters-table.test.mjs
import assert from 'node:assert/strict';
import { GOAL, Round } from './letters.ts';
import { LettersTable, PACE, SHOW, SLOW } from './letters-table.ts';
import { COMPUTER, FREE, GONE } from './seats.ts';
import { Visitors } from './visitors.ts';
let t = 1e6;
let seed = 11;
const key = n => `visitor-${String(n).padStart(12, '0')}`;
const chance = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
const play = (a, who) => {
  const m = new Round(a.save().state).moves()[0];
  const q = a.told(t);
  return a.ask(who, key(who), ['play', q.n, m.card, m.target, m.guess], (t += 1000));
};
const two = () => {
  const a = new LettersTable(chance);
  a.ask(0, key(0), ['up'], t);
  a.ask(1, key(1), ['sit'], t);
  a.ask(0, key(0), ['start'], t);
  return a;
};
const other = w => 1 - w;

// ---- before the game
{
  const a = new LettersTable();
  assert.equal(a.ask(0, key(0), ['sit'], t), false);
  assert.ok(a.ask(0, key(0), ['up'], t));
  assert.equal(a.ask(0, key(0), ['start'], t), false, 'nobody plays alone');
  assert.ok(a.ask(0, key(0), ['add', 3], t));
  assert.equal(a.ask(0, key(0), ['add', 7], t), false);
  assert.ok(a.ask(0, key(0), ['level', 1, 1], t));
  assert.ok(a.ask(1, key(1), ['sit'], t));
  assert.ok(a.ask(2, key(2), ['sit'], t));
  assert.equal(a.ask(0, key(0), ['add', 1], t), false, 'four at most');
  assert.equal(a.ask(0, key(0), ['down'], t), false);
  assert.ok(a.ask(0, key(0), ['start'], t));
  assert.equal(a.told(t).goal, GOAL[4]);
}
// ---- nobody plays for somebody else, twice, or against the rules, and nonsense changes nothing
{
  const a = two();
  const w = a.told(t).turn;
  assert.equal(play(a, other(w)), false);
  assert.ok(play(a, w));
  if (a.told(t).phase === 'on') {
    const { n } = a.told(t);
    assert.equal(a.ask(other(w), key(other(w)), ['play', n - 1, 1, w, 0], t), false);
    for (const m of [[n, 9, -1, -1], [n, 0, -1, -1], [n, 'x', {}, []], [n, 1, 77, 0], [n, 1, w, 9], [n], []])
      assert.equal(a.ask(other(w), key(other(w)), ['play', ...m], t), false);
  }
}
// ---- a whole game against a computer: it plays by itself, rounds follow each other, and the cubes end it
{
  const a = new LettersTable(chance);
  a.ask(0, key(0), ['up'], t);
  a.ask(0, key(0), ['add', 1], t);
  a.ask(0, key(0), ['start'], t);
  let rounds = 0;
  for (let i = 0; a.told(t).phase !== 'over'; i++) {
    assert.ok(i < 900);
    const q = a.told(t);
    if (q.phase === 'show') {
      assert.ok(q.players.some(p => p.open));
      rounds++;
      t += SHOW;
      assert.ok(a.tick(t));
      assert.equal(a.told(t).phase, 'on');
      assert.equal(a.told(t).turn, q.won[0], 'whoever won begins');
    } else if (q.turn === 0) assert.ok(play(a, 0));
    else {
      assert.ok(a.due <= t + PACE);
      t = Math.max(t + 1, a.due);
      a.tick(t);
    }
    const b = new LettersTable(chance);
    b.load(JSON.parse(JSON.stringify(a.save())));
    assert.deepEqual(b.told(t), a.told(t));
  }
  const q = a.told(t);
  assert.ok(rounds >= 4);
  assert.ok(q.seats.some(s => s.cubes === GOAL[2]));
  assert.ok(a.ask(0, key(0), ['again'], t));
  assert.deepEqual([a.told(t).phase, a.told(t).seats.map(s => s.cubes)], ['set', [0, 0]]);
}
// ---- somebody leaves: a computer stands in after a moment, and they get their place back
{
  const a = two();
  if (a.told(t).turn === 0) play(a, 0);
  a.leave(1, t);
  assert.equal(a.told(t).seats[1].who, GONE);
  const { n } = a.told(t);
  t += FREE + PACE;
  a.tick(t);
  assert.equal(a.told(t).n, n + 1);
  assert.ok(a.back(1, key(1), t));
  assert.equal(a.back(2, key(2), t), false);
  assert.equal(a.told(t).seats[1].who, 1);
}
// ---- somebody sits there and does nothing: only after a while, and only for one card
{
  const a = two();
  const w = a.told(t).turn;
  const o = other(w);
  assert.equal(a.ask(o, key(o), ['help'], t), false);
  t += SLOW;
  assert.ok(a.tick(t));
  assert.ok(a.told(t).slow);
  assert.ok(a.ask(o, key(o), ['help'], t));
  t += PACE;
  assert.ok(a.tick(t));
  assert.equal(a.told(t).n, 1);
  assert.ok(a.told(t).seats.every(s => !s.stand));
}
// ---- the service may sleep: with nobody at the table nothing is due forever, and an unfinished game waits
{
  const a = two();
  play(a, a.told(t).turn);
  a.leave(0, t);
  a.leave(1, t);
  a.rest(t);
  for (let i = 0; a.due !== null; i++) {
    assert.ok(i < 9);
    t = Math.max(t, a.due);
    a.tick(t);
  }
  assert.ok(a.stays());
  assert.equal(a.playing(), false);
  assert.ok(a.ask(3, key(3), ['sit'], t));
  assert.ok(a.ask(3, key(3), ['down'], t));
  assert.equal(a.stays(), false);
}
{
  const a = two();
  a.ask(0, key(0), ['near', 0], t);
  a.ask(1, key(1), ['near', 0], t);
  for (let i = 0; a.due !== null; i++) {
    assert.ok(i < 9, 'computers do not play for an empty room');
    t = Math.max(t, a.due);
    a.tick(t);
  }
}
// ---- without the service it goes on in the page, with the cubes
{
  const a = two();
  a.save().seats[0].cubes = 2;
  const b = LettersTable.from(a.told(t), 0, t, chance);
  const q = b.told(t);
  assert.deepEqual([q.seats.map(s => s.who), q.seats[0].cubes, q.phase, q.round], [[0, COMPUTER], 2, 'on', 1]);
}
// ---- through the real service: everybody hears the news, but each only their own cards, whoever comes in later too
{
  const v = new Visitors(() => t, chance);
  const come = n => {
    const l = {
      got: [],
      send: s => l.got.push(JSON.parse(s)),
      close() {},
      ask: (...m) => v.hear(l, JSON.stringify(['letters', ...m])),
      get game() {
        return l.got.findLast(m => m[0] === 'letters')?.[1];
      },
    };
    v.hello(l, key(n));
    v.hear(l, JSON.stringify(['be', n]));
    return l;
  };
  const a = come(0);
  const b = come(1);
  a.ask('up');
  b.ask('sit');
  a.ask('add', 2);
  a.ask('start');
  const c = come(2);
  const deals = v.save().plays.letters.state;
  [a, b].forEach((l, i) => assert.deepEqual(l.game.mine.hand, deals.players[i].hand));
  assert.equal(c.game.mine, null);
  assert.equal(c.game.phase, 'on');
  for (const l of [a, b, c])
    for (const m of l.got.filter(m => m[0] === 'letters')) {
      const { mine, ...open } = m[1];
      const text = JSON.stringify(open);
      assert.ok(!/"(hand|deck|known|heard|key)"/.test(text), 'nothing secret is told to everybody');
      assert.ok(open.players.every(p => !p.open));
    }
  v.hear(b, JSON.stringify(['be', 3]));
  assert.deepEqual(b.game.mine.hand, deals.players[1].hand, 'another character, the same cards');
  assert.equal(b.game.seats[1].who, 3);
}
console.log('ok  the table with the card game');
