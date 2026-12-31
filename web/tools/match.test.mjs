// Checks the rules of the dart games.   node web/tools/match.test.mjs
import { CLOCK, CRICKET, DOWN, HIGH, LAST, marks, Match, number } from '../src/engine/match.ts';
let bad = 0;
const check = (n, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', n, ok ? '' : JSON.stringify(info));
};
const S = n => ({ points: n, name: `${n}` });
const D = n => ({ points: 2 * n, name: `Double ${n}` });
const T = n => ({ points: 3 * n, name: `Triple ${n}` });
const BULL = { points: 50, name: 'Bullseye!' };
const MISS = { points: 0, name: 'Missed' };
const play = (m, ...darts) => {
  for (const d of darts) {
    if (m.done) m.next();
    m.land(d);
  }
  return m;
};
let m = play(new Match(DOWN, 0), T(20), T(20), T(20));
check('301: 180 leaves 121', m.scores[0] === 121 && m.done && !m.over, m);
play(m, T(20), T(20), S(2));
check('301: 1 more than is left does not count, and the score goes back', m.scores[0] === 121 && m.bust && !m.over, m);
m.next();
m.land(T(20));
m.land(BULL);
check('301: 11 left', m.scores[0] === 11, m);
m.land(S(11));
check('301: exactly zero wins, without a double', m.over && m.winner === 0 && m.scores[0] === 0, m);
m.land(S(5));
check('nothing counts after the end', m.scores[0] === 0);
m = play(new Match(DOWN, 0), S(20));
play(m, T(20), T(20), T(20), T(20));
check('a turn has three darts', m.visits === 1 && m.thrown === 2, m);
m = new Match(DOWN, 0);
m.scores[0] = 10;
m.land(S(9));
m.land(S(2));
check('301: a turn ends right after too much', m.done && m.bust && m.thrown === 2 && m.scores[0] === 10, m);
m.next();
check('and the next one is fresh', !m.bust && m.thrown === 0 && m.visits === 1, m);
m = play(new Match(CLOCK, 0), S(1), D(2), T(3));
check('Around the Clock: doubles and triples count as their number', m.scores[0] === 4, m);
play(m, S(5), S(20), BULL);
check('only the next number counts', m.scores[0] === 4, m);
for (let n = 4; n <= 20; n++) play(m, S(n));
check('20 is the last', m.over && m.winner === 0, m);
check('a bullseye is no number', number(BULL) === 0 && number(MISS) === 0 && number(T(20)) === 20);
m = new Match(HIGH, 0);
for (let i = 0; i < 15; i++) play(m, S(10));
check('high score: over after five rounds', m.over && m.scores[0] === 150 && m.thrown === 3, m);
m = new Match(HIGH, 2, 0);
for (let r = 0; r < 5; r++) {
  play(m, S(20), S(20), S(20));
  check(`round ${r + 1} goes on until both threw`, !m.over && m.now === 2 && m.round === r + 1, m);
  play(m, S(20), S(20), S(r === 4 ? 1 : 20));
}
check('the higher score wins', m.over && m.winner === 0 && m.scores[0] === 300 && m.scores[1] === 281, m);
m = new Match(HIGH, 0, 1);
for (let i = 0; i < 30; i++) play(m, S(7));
check('a draw', m.over && m.winner === 2, m);
m = play(new Match(DOWN, 1), S(20), S(20), S(20), S(5));
m = m.join(3, [S(5)]);
check(
  'somebody joins: both begin anew, the dart that was thrown counts',
  m.scores[0] === 296 && m.scores[1] === 301 && m.two && m.visits === 0 && m.thrown === 1 && m.now === 1,
  m,
);
play(m, S(1), S(1), S(20));
check('they take turns', m.now === 3 && m.scores[1] === 281, m);
m.bust = true;
check(
  'told to the others and back',
  JSON.stringify(Match.from(m.state).state) === JSON.stringify(m.state) && Match.from(m.state).bust,
  m,
);
check(
  'nonsense is no match',
  Match.from([9, 1, 1, 1, 1, 1, 1, 1]) === null &&
    Match.from([1]) === null &&
    Match.from([1, 0, 0, 1.5, 0, 0, 0, 0]) === null,
);
m.quit();
check('somebody leaves: it is over without a winner', m.over && Match.from(m.state).ending === 'left', m);
for (const e of ['won']) {
  const q = new Match(DOWN, 0, 1);
  q.scores = [301, 20];
  q.turn = 1;
  q.land(S(20));
  const r = Match.from(q.state);
  check('the winner is told, too', r.winner === 1 && r.ending === e && r.thrown === 1, r);
}
// Cricket
const OUTER = { points: 25, name: 'Outer bull' };
check(
  'Cricket: marks',
  [T(20), D(15), S(17), BULL, OUTER, T(14), MISS].map(h => marks(h).join()).join(' ') ===
    '0,3 5,2 3,1 6,2 6,1 -1,0 -1,0',
  [T(20), D(15), S(17), BULL, OUTER, T(14), MISS].map(marks),
);
m = play(new Match(CRICKET, 0), T(20), T(20), T(19), T(18), T(17), T(16), T(15), BULL);
check(
  'alone there are no points, and the bull needs three',
  !m.over && m.scores[0] === 0 && m.open(0).join() === '25',
  m,
);
play(m, OUTER);
check('alone: everything closed, in so many darts', m.over && m.winner === 0 && m.darts === 9, m);
m = play(new Match(CRICKET, 1, 3), D(20), D(20), S(20));
check('what is over three counts, as long as the other one is open', m.scores[0] === 40 && m.marks[0][0] === 3, m);
play(m, T(20), T(20), S(7));
check('nothing for a number both have closed', m.scores[1] === 0 && m.marks[1][0] === 3, m);
play(m, S(20), MISS, MISS);
check('nor for the first one any more', m.scores[0] === 40, m);
play(m, T(19), T(18), T(17), MISS, MISS, MISS, T(16), T(15), BULL, MISS, MISS, MISS, OUTER);
check('all closed, but behind: it goes on', !m.over && !m.open(1).length && m.scores[1] === 0 && m.scores[0] === 40, m);
play(m, T(19));
check('until the points are there', m.over && m.winner === 1 && m.scores[1] === 57, m);
m = new Match(CRICKET, 2, 0);
play(m, T(19), S(15), MISS, T(20), S(18), D(18));
m.scores = [120, 7];
check(
  'told to the others and back, with all marks',
  JSON.stringify(Match.from(m.state)) ===
    JSON.stringify(Object.assign(Match.from(m.state), { marks: m.marks, players: [2, 0], scores: [120, 7] })) &&
    m.state.every(n => Math.abs(n) < 1e5),
  m.state,
);
m.marks = [Array(7).fill(3), Array(7).fill(3)];
check(
  'also when everything is closed',
  m.state.every(n => Math.abs(n) < 1e5) &&
    Match.from(m.state)
      .marks.flat()
      .every(n => n === 3),
  m.state,
);
const last = (a, b) => {
  const g = new Match(CRICKET, 0, 1);
  for (let v = 0; v < LAST * 2; v++) {
    if (g.over) return null;
    play(g, ...(v === 0 ? a : v === 1 ? b : [MISS, MISS, MISS]));
  }
  return g;
};
m = last([T(20), S(20), MISS], [T(19), T(19), MISS]);
check('after the last round the points decide', m?.over && m.winner === 1 && m.round === LAST, m);
m = last([T(20), S(15), MISS], [T(19), MISS, MISS]);
check('then the marks', m?.over && m.winner === 0, m);
m = last([S(20), MISS, MISS], [S(15), MISS, MISS]);
check('or it is a draw', m?.over && m.winner === 2, m);
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
