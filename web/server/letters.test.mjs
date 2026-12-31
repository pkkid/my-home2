// The rules of Sealed with Wax, and the computers that play it.   node web/server/letters.test.mjs [--pair 1,3] lets two levels play each other
import assert from 'node:assert/strict';
import {
  ALL,
  ANY,
  BARON,
  bit,
  CARDS,
  COUNTESS,
  GUARD,
  HANDMAID,
  KING,
  PRIEST,
  PRINCE,
  PRINCESS,
  Round,
  shuffled,
} from './letters.ts';
import { imagine, think } from './letters-mind.ts';
let seed = 7;
const chance = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
/** A round where everybody holds what is said here. The first player has just drawn the second card. */
const table = (hands, deck = [1, 1, 1, 2, 2, 3], aside = 4) =>
  new Round({
    deck: [...deck],
    aside,
    spare: [],
    turn: 0,
    over: false,
    players: hands.map(h => ({
      hand: [...h],
      out: !h.length,
      safe: false,
      played: [],
      known: hands.map(() => 0),
      heard: ANY,
    })),
  });
const play = (r, card, target = -1, guess = -1) => r.play({ card, target, guess });
const hands = r => r.s.players.map(p => p.hand[0]);

assert.equal(shuffled(chance).length, ALL);
assert.deepEqual(
  CARDS.slice(1).map(c => c.count),
  [5, 2, 2, 2, 2, 1, 1, 1],
);
{
  const r = Round.deal(4, 2, chance);
  assert.deepEqual(
    r.s.players.map(p => p.hand.length),
    [1, 1, 2, 1],
  );
  assert.equal(r.s.deck.length, 10);
  const two = Round.deal(2, 0, chance);
  assert.deepEqual([two.s.spare.length, two.s.deck.length], [3, 9]);
}
// ---- Guard: right and they are out, wrong only tells everybody what it is not. Never another Guard, never oneself
{
  const r = table([[8, GUARD], [5], [7]]);
  const e = play(r, GUARD, 1, 5);
  assert.ok(e.hit);
  assert.deepEqual([e.out, r.s.players[1].hand, r.s.players[1].played, r.s.turn], [[1], [], [5], 2]);
  assert.deepEqual(r.targets(PRIEST), [0]);
}
{
  const r = table([[8, GUARD], [5], [7]]);
  assert.equal(play(r, GUARD, 1, 4).hit, false);
  assert.equal(r.s.players[1].heard, ANY & ~bit(4));
  for (const [to, what] of [
    [1, GUARD],
    [0, 8],
    [1, -1],
    [1, 9],
  ])
    assert.equal(play(table([[8, GUARD], [1]]), GUARD, to, what), null);
}
{
  const r = table([[2, GUARD], [5]]);
  play(r, GUARD, 1, 5);
  assert.ok(r.s.over);
  assert.deepEqual(r.winners, [0]);
  assert.equal(r.moves().length, 0);
}
// ---- Priest: only whoever looks knows it, until that card is gone
{
  const r = table([[2, 4], [5], [7]]);
  play(r, PRIEST, 1);
  assert.deepEqual(
    r.s.players.map(p => p.known),
    [
      [0, 5, 0],
      [0, 0, 0],
      [0, 0, 0],
    ],
  );
  play(r, PRINCE, 2);
  assert.equal(r.s.players[0].known[1], 0);
}
// ---- Baron: the lower one is out, everybody learns that the other is higher, and a tie does nothing
{
  const r = table([[BARON, 7], [5], [1]]);
  assert.deepEqual(play(r, BARON, 1).out, [1]);
  assert.equal(r.s.players[0].heard, ANY & ~(bit(1) | bit(2) | bit(3) | bit(4) | bit(5)));
  assert.deepEqual(play(table([[BARON, 2], [5], [1]]), BARON, 1).out, [0]);
  const tie = table([[BARON, 5], [5], [1]]);
  assert.deepEqual(play(tie, BARON, 1).out, []);
  assert.deepEqual([tie.s.players[0].known[1], tie.s.players[1].known[0]], [5, 5]);
}
// ---- Handmaid: safe until the next own turn. With nobody to pick, a card does nothing, and a Prince has to be played on oneself
{
  const r = table([[HANDMAID, 7], [GUARD], [6]], [1, 1, 1, 2, 2, 2]);
  play(r, HANDMAID);
  assert.deepEqual(r.targets(GUARD), [2]);
  const two = table([[HANDMAID, 7], [GUARD]], [1, 1, 1, 1, 6]);
  play(two, HANDMAID);
  assert.deepEqual(two.targets(PRINCE), [1]);
  assert.ok(play(two, GUARD).idle);
  assert.equal(two.s.players[0].safe, false);
}
// ---- Prince: a new card, also for oneself. The Princess is out, and the card that was put aside is the last one there is
{
  const r = table([[PRINCE, 1], [PRINCESS], [6]]);
  const e = play(r, PRINCE, 1);
  assert.deepEqual([e.thrown, e.out, r.s.players[1].played, r.s.deck.length], [PRINCESS, [1], [PRINCESS], 5]);
  const own = table([[PRINCE, 1], [7]]);
  assert.equal(play(own, PRINCE, 0).thrown, 1);
  assert.equal(own.s.players[0].hand[0], 3);
  const last = table([[PRINCE, 1], [7]], []);
  play(last, PRINCE, 1);
  assert.equal(hands(last)[1], 4);
  assert.ok(last.s.over);
}
// ---- King: both know what they gave away, and what others know goes with the card
{
  const r = table([[KING, 8], [5], [3]]);
  r.s.players[2].known[0] = 8;
  play(r, KING, 1);
  assert.deepEqual([hands(r)[0], hands(r)[1]], [5, 8]);
  assert.deepEqual(
    [r.s.players[0].known[1], r.s.players[1].known[0], r.s.players[2].known[1], r.s.players[2].known[0]],
    [8, 5, 8, 0],
  );
}
// ---- Countess: goes first beside the King or a Prince, and only then. Princess: whoever plays her is out
{
  for (const c of [KING, PRINCE]) {
    assert.equal(play(table([[COUNTESS, c], [1]]), c, 1), null);
    assert.ok(play(table([[COUNTESS, c], [1]]), COUNTESS));
  }
  assert.ok(play(table([[COUNTESS, GUARD], [2]]), GUARD, 1, 2));
  assert.ok(play(table([[COUNTESS, PRINCESS], [2]]), COUNTESS));
  assert.deepEqual(play(table([[PRINCESS, 1], [5]]), PRINCESS).out, [0]);
}
// ---- the highest card wins, then whoever put more on the table, then both
{
  const r = table([[6], [6], [4]], []);
  r.s.over = true;
  assert.deepEqual(r.winners, [0, 1]);
  r.s.players[1].played = [5];
  assert.deepEqual(r.winners, [1]);
}
// ---- whole rounds: every card stays in the game exactly once, what players know is true, and what everybody heard is, too
{
  let turns = 0;
  for (let n = 0; n < 3000; n++) {
    const r = Round.deal(2 + (n % 3), 0, chance);
    for (; !r.s.over; turns++) {
      const all = r.moves();
      assert.ok(all.some(m => m.card !== PRINCESS));
      r.act(all[Math.floor(chance() * all.length)]);
      const { deck, aside, spare, players } = r.s;
      assert.equal(
        deck.length + spare.length + (aside ? 1 : 0) + players.reduce((k, p) => k + p.hand.length + p.played.length, 0),
        ALL,
      );
      for (const p of players) if (!p.out) p.known.forEach((c, i) => assert.ok(!c || players[i].hand.includes(c)));
      players.forEach((p, i) => {
        if (i !== r.s.turn && p.hand.length) assert.ok(p.heard & bit(p.hand[0]));
      });
    }
    assert.ok(r.winners.length);
  }
  console.log(`ok  3000 rounds, ${(turns / 3000).toFixed(1)} turns each`);
}
// ---- a computer imagines only what it cannot see, and never needs what it may not know
{
  const s = Round.deal(3, 0, chance).s;
  const a = imagine(s, 0, chance).s;
  assert.deepEqual(a.players[0].hand, s.players[0].hand);
  assert.deepEqual(
    [...a.deck, a.aside, ...a.players.flatMap(p => p.hand)].sort(),
    [...s.deck, s.aside, ...s.players.flatMap(p => p.hand)].sort(),
  );
  const again = structuredClone(s);
  again.deck.reverse();
  [again.players[1].hand, again.players[2].hand] = [again.players[2].hand, again.players[1].hand];
  seed = 99;
  const x = think(s, 3, chance);
  seed = 99;
  assert.deepEqual(think(again, 3, chance), x, 'the same move, whatever the others really hold');
}
// ---- whoever knows a card asks for it, and nobody plays the Princess
{
  const r = table([[GUARD, 4], [7], [5]]);
  r.s.players[0].known[1] = 7;
  assert.deepEqual(think(r.s, 3, chance), { card: GUARD, target: 1, guess: 7 });
  for (let i = 0; i < 60; i++)
    assert.notEqual(think(table([[PRINCESS, 1 + (i % 7)], [5], [2]]).s, 1 + (i % 3), chance).card, PRINCESS);
}
// ---- a stronger computer wins more often
const pair = process.argv.includes('--pair') ? process.argv.at(-1).split(',').map(Number) : null;
const duel = (a, b, n) => {
  let won = 0;
  for (let k = 0; k < n; k++) {
    const r = Round.deal(2, k % 2, chance);
    while (!r.s.over) r.act(think(r.s, r.s.turn ? b : a, chance));
    const w = r.winners;
    won += w.includes(0) ? 1 / w.length : 0;
  }
  return won / n;
};
if (pair)
  console.log(
    `level ${pair[0]} wins ${(duel(...pair, 1000) * 100).toFixed(1)}% of the rounds against level ${pair[1]}`,
  );
else {
  const w = duel(3, 1, 250);
  assert.ok(w > 0.53, `the hard one wins only ${w}`);
  const t = performance.now();
  for (let i = 0; i < 20; i++) think(Round.deal(4, 0, chance).s, 3, chance);
  console.log(
    `ok  the hard computer wins ${(w * 100).toFixed(0)}% against the easy one, and thinks ${((performance.now() - t) / 20).toFixed(1)} ms`,
  );
}
