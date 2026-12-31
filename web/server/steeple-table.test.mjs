// The dining table with the tile game on it, through the service, with made-up visitors and a made-up clock.   node web/server/steeple-table.test.mjs
import assert from 'node:assert/strict';
import { replay, SteepleTable, unseen } from './steeple-table.ts';
import { COMPUTER, FREE, GONE, SLOW } from './seats.ts';
import { Visitors } from './visitors.ts';
let t = 1e6;
const key = n => `visitor-${String(n).padStart(12, '0')}`;

/** Lays the hand somewhere allowed, for whoever's turn it is. */
const lay = (table, who) => {
  const q = table.told(t);
  const m = replay(q.seats.length, q.first, q.laid);
  const p = m.places(q.hand)[0];
  return table.ask(who, key(who), ['lay', q.laid.length, p.x, p.y, p.turn, -1], (t += 1000));
};
const two = () => {
  const a = new SteepleTable(() => 0);
  a.ask(0, key(0), ['up'], t);
  a.ask(1, key(1), ['sit'], t);
  a.ask(0, key(0), ['start'], t);
  return a;
};

// ---- before the game
{
  const a = new SteepleTable();
  assert.equal(a.stays(), false);
  assert.equal(a.ask(0, key(0), ['sit'], t), false, 'nothing works while it is in the box');
  assert.ok(a.ask(0, key(0), ['up'], t));
  assert.equal(a.ask(0, key(0), ['start'], t), false, 'nobody plays alone');
  assert.ok(a.ask(0, key(0), ['add', 3], t));
  assert.equal(a.ask(0, key(0), ['add', 7], t), false);
  assert.ok(a.ask(0, key(0), ['level', 1, 1], t));
  assert.equal(a.ask(0, key(0), ['drop', 0], t), false);
  assert.ok(a.ask(1, key(1), ['sit'], t));
  assert.equal(a.ask(1, key(1), ['sit'], t), false);
  assert.ok(a.ask(2, key(2), ['sit'], t));
  assert.equal(a.told(t).seats.length, 4);
  assert.equal(a.ask(0, key(0), ['add', 1], t), false, 'four at most');
  assert.equal(a.ask(0, key(0), ['down'], t), false, 'not while others sit there');
  assert.ok(a.ask(0, key(0), ['start'], t));
  assert.equal(a.ask(3, key(3), ['down'], t), false);
}
// ---- nobody is told what is in the bag, and nobody lays for somebody else or twice
{
  const a = two();
  const q = a.told(t);
  assert.equal(q.left, 70);
  assert.ok(!JSON.stringify(q).includes('bag'));
  assert.equal(
    unseen(q).reduce((x, y) => x + y),
    70,
  );
  assert.equal(q.turn, 0);
  assert.equal(lay(a, 1), false);
  assert.ok(lay(a, 0));
  assert.equal(a.ask(0, key(0), ['lay', 0, 0, 1, 0, -1], t), false);
  assert.equal(a.told(t).turn, 1);
  assert.equal(a.ask(1, key(1), ['lay', 1, 40, 40, 0, -1], t), false);
  assert.equal(a.ask(1, key(1), ['lay', 1, 'x', null, {}, []], t), false);
}
// ---- somebody leaves: the other one lays for them after a moment, and they get their place back
{
  const a = two();
  lay(a, 0);
  a.leave(1, t);
  assert.equal(a.told(t).seats[1].who, GONE);
  assert.equal(lay(a, 0), false);
  t += FREE;
  assert.equal(a.due <= t, true);
  assert.ok(a.tick(t), 'everybody hears that the computer lays now');
  assert.ok(a.told(t).seats[1].stand);
  assert.ok(lay(a, 0));
  assert.ok(a.back(1, key(1), t));
  assert.equal(a.told(t).seats[1].who, 1);
  assert.equal(a.back(2, key(2), t), false);
  lay(a, 0);
  assert.ok(lay(a, 1));
}
// ---- somebody else takes the place of one who left, and of a computer
{
  const a = two();
  a.leave(1, t);
  assert.equal(a.ask(2, key(2), ['sit'], t), false);
  t += FREE;
  assert.ok(a.ask(2, key(2), ['sit'], t));
  assert.equal(a.told(t).seats[1].who, 2);
  assert.equal(a.back(1, key(1), t), false);
  a.ask(0, key(0), ['stop'], t);
  assert.equal(a.told(t).seats[0].who, COMPUTER);
  assert.ok(a.ask(3, key(3), ['sit'], t));
  assert.equal(a.told(t).seats[0].who, 3);
}
// ---- somebody sits there and does nothing
{
  const a = two();
  assert.equal(a.ask(1, key(1), ['help'], t), false);
  t += SLOW;
  assert.ok(a.tick(t));
  assert.ok(a.told(t).slow);
  assert.equal(a.ask(0, key(0), ['help'], t), false);
  assert.ok(a.ask(1, key(1), ['help'], t));
  assert.ok(lay(a, 1));
  assert.equal(a.told(t).seats[0].stand, false, 'only for one tile');
}
// ---- a whole game, through saving and loading at every step, then again with the same players
{
  let a = two();
  for (let i = 0; a.told(t).phase === 'on'; i++) {
    assert.ok(i < 72);
    assert.ok(lay(a, a.told(t).turn));
    const b = new SteepleTable();
    b.load(JSON.parse(JSON.stringify(a.save())));
    assert.deepEqual(b.told(t), a.told(t));
    a = b;
  }
  assert.equal(a.told(t).left, 0);
  assert.ok(a.ask(1, key(1), ['again'], t));
  assert.deepEqual([a.told(t).phase, a.told(t).seats.map(s => s.who)], ['set', [0, 1]]);
}
// ---- time never stands still for the service, whoever is away
{
  const a = two();
  a.leave(0, t);
  a.leave(1, t);
  for (let i = 0; a.due !== null; i++) {
    assert.ok(i < 9, 'the service is not woken forever');
    t = Math.max(t, a.due);
    a.tick(t);
  }
  assert.ok(t);
}
// ---- the last one leaves: a game stays on the table, an empty table goes back into the box
{
  const a = two();
  lay(a, 0);
  a.leave(0, t);
  a.leave(1, t);
  a.rest(t);
  assert.ok(a.stays());
  assert.equal(a.playing(), false);
  assert.ok(a.ask(3, key(3), ['sit'], t));
  assert.ok(a.told(t).seats[1].stand);
  assert.ok(a.ask(3, key(3), ['down'], t));
  assert.equal(a.stays(), false);
  const b = new SteepleTable();
  b.ask(0, key(0), ['up'], t);
  b.leave(0, t);
  b.rest(t);
  assert.equal(b.stays(), false);
  a.load(null);
  assert.equal(a.told(t).up, false);
}
// ---- after a game the count keeps everybody's place, however long they are gone
{
  const a = two();
  lay(a, 0);
  const s = a.save();
  s.phase = 'over';
  a.leave(1, t);
  for (let k = 1; k < 9; k++) a.tick(t + k * 100_000);
  assert.equal(a.save().seats.length, 2);
}
// ---- without the service it goes on in the page
{
  const a = two();
  lay(a, 0);
  const b = SteepleTable.from(a.told(t), 0, t);
  const q = b.told(t);
  assert.deepEqual(
    q.seats.map(s => s.who),
    [0, COMPUTER],
  );
  assert.equal(q.left, a.told(t).left);
  assert.equal(q.hand, a.told(t).hand);
  assert.ok(lay(b, 0));
  assert.ok(lay(b, 0));
}
// ---- through the real service: everybody hears the news, and whoever comes in later too
{
  const v = new Visitors(() => t);
  const come = n => {
    const l = {
      got: [],
      send: s => l.got.push(JSON.parse(s)),
      close() {},
      ask: (...m) => v.hear(l, JSON.stringify(['steeple', ...m])),
      get game() {
        return l.got.findLast(m => m[0] === 'steeple')?.[1];
      },
    };
    v.hello(l, key(n));
    v.hear(l, JSON.stringify(['be', n]));
    return l;
  };
  const a = come(0);
  const b = come(1);
  a.ask('up');
  assert.ok(b.game.up);
  b.ask('sit');
  a.ask('start');
  assert.equal(b.game.phase, 'on');
  assert.equal(come(2).game.phase, 'on');
}
console.log('ok  the table with the tile game');
