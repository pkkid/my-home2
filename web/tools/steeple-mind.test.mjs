// The computer players of the tile game play whole games against each other through the real table: every game ends.
//   node web/tools/steeple-mind.test.mjs [--pair 1,2 --games 10 --seed 3]      with a pair, it says how often the second one wins. Several can run at the same time
import assert from 'node:assert/strict';
import { replay, SteepleTable, unseen } from '../server/steeple-table.ts';
import { think } from '../src/tiles/mind.ts';
const option = (name, usual) => {
  const i = process.argv.indexOf(`--${name}`);
  return i < 0 ? usual : process.argv[i + 1];
};
let seed = +option('seed', 7) * 7919;
const chance = () => {
  seed = (seed * 48271) % 2147483647;
  return seed / 2147483647;
};
let slowest = 0;
let spent = 0;
let moves = 0;
/** Place 0 belongs to a visitor, for whom the first strength plays. */
function play(levels) {
  const t = new SteepleTable(chance);
  let now = 1;
  t.ask(0, 'k', ['up'], now);
  for (const l of levels.slice(1)) assert.ok(t.ask(0, 'k', ['add', l], now));
  assert.ok(t.ask(0, 'k', ['start'], now));
  let q = t.told(now);
  assert.equal(q.seats.length, levels.length);
  for (let i = 0; q.phase === 'on'; i++) {
    assert.ok(i < 72, 'the game ends');
    const from = performance.now();
    const m = think(replay(q.seats.length, q.first, q.laid), q.turn, q.hand, unseen(q), levels[q.turn], chance);
    const took = performance.now() - from;
    slowest = Math.max(slowest, took);
    spent += took;
    moves++;
    assert.ok(m, 'there is always a move');
    assert.ok(
      t.ask(0, 'k', ['lay', q.laid.length, m.move.x, m.move.y, m.move.turn, m.move.part], (now += 1000)),
      'the table takes it',
    );
    q = t.told(now);
  }
  assert.equal(q.laid.length + q.aside.length, 71);
  assert.equal(q.left, 0);
  const m = replay(q.seats.length, q.first, q.laid);
  m.finish();
  return m.score;
}
const pair = option('pair', '');
if (pair) {
  const [a, b] = pair.split(',').map(Number);
  const games = +option('games', 10);
  const sum = [0, 0];
  let won = 0;
  for (let g = 0; g < games; g++) {
    const s = play(g % 2 ? [b, a] : [a, b]);
    const [x, y] = g % 2 ? [s[1], s[0]] : s;
    won += y > x ? 1 : y === x ? 0.5 : 0;
    sum[0] += x;
    sum[1] += y;
  }
  console.log(
    `${b} against ${a}: won ${won} of ${games}, ${(sum[1] / games).toFixed(1)} to ${(sum[0] / games).toFixed(1)} points, ${(spent / moves).toFixed(0)} ms a move, ${slowest.toFixed(0)} at most`,
  );
} else {
  play([1, 2]);
  play([2, 1, 1, 2]);
  console.log('ok  whole computer games end');
}
