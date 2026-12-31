// Checks the rules of chess and the computer player, without a browser. The table everybody plays at has its own test, web/server/table.test.mjs.   node web/tools/chess.test.mjs [--long]
// The numbers of positions are the well-known ones that chess programs are checked with ("perft").
import { think } from '../src/engine/chess-mind.ts';
import { BISHOP, KNIGHT, move, Position, QUEEN, replay, ROOK } from '../server/chess.ts';
let bad = 0;
const check = (n, ok, info = '') => {
  if (!ok) bad++;
  console.log(ok ? 'ok  ' : 'FAIL', n, ok ? '' : JSON.stringify(info));
};
const long = process.argv.includes('--long');
const sq = s => 'abcdefgh'.indexOf(s[0]) + (s[1] - 1) * 8;
const mv = s =>
  move(sq(s.slice(0, 2)), sq(s.slice(2, 4)), s[4] ? { q: QUEEN, r: ROOK, b: BISHOP, n: KNIGHT }[s[4]] : 0);
const count = (p, n) => {
  if (!n) return 1;
  let all = 0;
  for (const m of p.tries()) {
    if (p.go(m)) all += count(p, n - 1);
    p.undo();
  }
  return all;
};
const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
for (const [name, fen, ...known] of [
  ['the start', START, 20, 400, 8902, 197281, 4865609],
  [
    'castling, pins, and passing',
    'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1',
    48,
    2039,
    97862,
    4085603,
  ],
  ['rook endings with a passing pawn', '8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1', 14, 191, 2812, 43238, 674624],
  ['promotions', 'r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1', 6, 264, 9467, 422333],
  ['a check while castling', 'rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8', 44, 1486, 62379, 2103487],
  [
    'the middle of a game',
    'r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10',
    46,
    2079,
    89890,
    3894594,
  ],
])
  known.forEach((n, i) => {
    if (n > (long ? 1e9 : 2.2e6)) return;
    const p = Position.read(fen);
    const got = count(p, i + 1);
    check(
      `${name}: ${n} positions after ${i + 1}`,
      got === n && p.board.join() === Position.read(fen).board.join(),
      got,
    );
  });
check('the board begins as in the books', new Position().board.join() === Position.read(START).board.join());
const play = s => replay(s.split(' ').map(mv));
const ends = s => play(s)?.ending();
check("fool's mate", ends('f2f3 e7e5 g2g4 d8h4') === 'mate');
check('a pawn cannot jump over a piece', play('b1c3 g8f6 c2c4') === null);
check('no move out of turn', play('e2e4 d2d4') === null);
check('a pinned piece stays', play('e2e4 e7e5 d2d4 f8b4 b1d2 g8f6 d2f3') === null);
check(
  'the shortest stalemate',
  ends('e2e3 a7a5 d1h5 a8a6 h5a5 h7h5 h2h4 a6h6 a5c7 f7f6 c7d7 e8f7 d7b7 d8d3 b7b8 d3h7 b8c8 f7g6 c8e6') ===
    'stalemate',
);
check(
  'three times the same',
  ends('g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1') === null &&
    ends('g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1 f6g8') === 'repetition',
);
check(
  'a lost right to castle makes it another position',
  ends('e2e4 e7e5 e1e2 e8e7 e2e1 e7e8 e1e2 e8e7 e2e1 e7e8') === null,
);
{
  const p = Position.read('4k3/8/8/8/8/8/4R3/4K3 w - - 99 80');
  p.play(mv('e2e3'));
  check('fifty moves', p.ending() === 'fifty');
}
{
  const p = Position.read('7k/8/5KQ1/8/8/8/8/8 w - - 99 80');
  p.play(mv('g6g7'));
  check('mate counts more than fifty moves', p.ending() === 'mate');
}
for (const [f, end] of [
  ['4k3/8/8/8/8/8/8/4K3', 'material'],
  ['4k3/8/8/8/8/8/8/3NK3', 'material'],
  ['4kb2/8/8/8/8/8/8/2B1K3', 'material'],
  ['4k1b1/8/8/8/8/8/8/2B1K3', null],
  ['4k3/8/8/8/8/8/P7/4K3', null],
  ['3nk3/8/8/8/8/8/8/3NK3', null],
]) {
  const got = Position.read(`${f} w - - 0 1`).ending();
  check(`${f}: ${end ?? 'goes on'}`, got === end, got);
}
check('nonsense is no move', ![1.5, -1, 'e4', null, 99999, 0].some(m => new Position().allows(m)));
{
  // the computer plays whole games by the rules, takes about as long as told, and wins against somebody who moves without thinking
  let seed = 7;
  const chance = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return (seed + 0.5) / 0x80000000;
  };
  let slow = 0;
  let won = 0;
  let wrong = 0;
  for (let g = 0; g < 6; g++) {
    const p = new Position();
    const all = [];
    while (!p.ending() && all.length < 240) {
      let m;
      if ((all.length + g) % 2) {
        const list = p.moves();
        m = list[Math.floor(chance() * list.length)];
      } else {
        const t = performance.now();
        m = think(all, chance)?.move;
        slow = Math.max(slow, performance.now() - t);
        if (!p.allows(m)) {
          wrong++;
          break;
        }
      }
      p.play(m);
      all.push(m);
    }
    if (p.ending() === 'mate' && (all.length - 1 + g) % 2 === 0) won++;
  }
  check('the computer keeps the rules', !wrong);
  check('and wins against random moves', won >= 5, won);
  check('and answers within a second', slow < 1000, slow);
}
export { check, mv, play };
console.log(bad ? `${bad} problems` : 'all good');
process.exit(bad ? 1 : 0);
