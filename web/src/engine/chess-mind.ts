// The computer player at the chess board. It plays like somebody who knows the rules and likes a game now and then: it looks one or two moves ahead, takes what hangs, and sometimes does not
// see a piece from far away. Runs in chess.worker.ts, and in tools/chess.test.mjs, which also measures how strong it is.
import { BISHOP, from, KING, KNIGHT, move, PAWN, Position, QUEEN, ROOK, to } from '../../server/chess.ts';

/** What a piece is worth, in hundredths of a pawn. */
const WORTH = [0, 100, 310, 325, 500, 930, 0];
const MATE = 100_000;
/** How many of the answers it does not see: near ones, and those by pieces that come from far away. And how many of its own moves do not come to its mind. mood: how far its opinion of a move is off. */
export const HABITS = { near: 0.16, far: 0.36, own: 0.17, mood: 62, ahead: 2 };
/** The strengths one can choose at the chess clock (LEVELS in web/server/table.ts). 1000 was measured against another program, and the others against it by self-play: 800 came out 201 below, 1200 185 above, and 1500 460 above. 600 lies between two settings that were measured, 329 and 442 below. */
export const STRENGTHS: Record<number, typeof HABITS> = {
  600: { near: 0.38, far: 0.66, own: 0.4, mood: 148, ahead: 2 },
  800: { near: 0.28, far: 0.54, own: 0.3, mood: 100, ahead: 2 },
  1000: HABITS,
  1200: { near: 0.05, far: 0.13, own: 0.06, mood: 32, ahead: 2 },
  1500: { near: 0.06, far: 0.14, own: 0.07, mood: 30, ahead: 3 },
};

// Where pieces like to stand, seen from white: in the middle, developed, pawns forward, the king in a corner until few pieces are left
const LIKES = [PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING, 7].map(kind =>
  Int16Array.from({ length: 64 }, (_, s) => {
    const x = s & 7;
    const y = s >> 3;
    const off = Math.max(Math.abs(x - 3.5), Math.abs(y - 3.5)) - 0.5;
    const wide = Math.abs(x - 3.5) + Math.abs(y - 3.5);
    if (kind === PAWN)
      return (
        (x > 1 && x < 6 ? [0, 0, 6, 22, 28, 40, 70, 0] : [0, 8, 6, 6, 12, 30, 60, 0])[y] -
        (y === 1 && (x === 3 || x === 4) ? 14 : 0)
      );
    if (kind === KNIGHT) return Math.round(28 - wide * 9);
    if (kind === BISHOP) return Math.round(14 - off * 7 + (y > 0 ? 6 : -6));
    if (kind === ROOK) return y === 6 ? 18 : y === 0 && (x === 3 || x === 4) ? 8 : 0;
    if (kind === QUEEN) return y === 0 ? 0 : Math.round(6 - off * 4);
    if (kind === KING) return y === 0 ? (x === 6 || x === 1 ? 34 : x === 4 ? 4 : x === 2 ? 22 : 10) : -18 * y;
    return Math.round(26 - wide * 9);
  }),
);

/** How good the position is for whoever moves. */
export function judge(p: Position) {
  const { board: b } = p;
  let sum = 0;
  let white = 0;
  let black = 0;
  for (let s = 0; s < 64; s++) {
    const v = b[s];
    if (!v) continue;
    if (v > 0) {
      if (v !== KING) {
        sum += WORTH[v] + LIKES[v - 1][s];
        if (v !== PAWN) white += WORTH[v];
      }
    } else if (v !== -KING) {
      sum -= WORTH[-v] + LIKES[-v - 1][s ^ 56];
      if (v !== -PAWN) black += WORTH[-v];
    }
  }
  const w = p.king(1);
  const k = p.king(-1);
  const late = Math.min(1, Math.max(0, (3600 - white - black) / 2600));
  sum +=
    LIKES[KING - 1][w] * (1 - late) +
    LIKES[6][w] * late -
    LIKES[KING - 1][k ^ 56] * (1 - late) -
    LIKES[6][k ^ 56] * late;
  // Somebody with nothing left is pushed to the edge, or a won game would never end
  const chase = (mine: number, his: number) =>
    5 * (Math.abs((his & 7) - 3.5) + Math.abs((his >> 3) - 3.5)) +
    5 * (14 - Math.abs((mine & 7) - (his & 7)) - Math.abs((mine >> 3) - (his >> 3)));
  if (!black && white >= 500) sum += chase(w, k);
  if (!white && black >= 500) sum -= chase(k, w);
  return Math.round(sum) * p.turn;
}

/** The best takes first, because then most others need no look. */
const order = (p: Position, list: number[]) => {
  const worth = (m: number) => {
    const c = Math.abs(p.board[to(m)]);
    return (c ? WORTH[c] * 10 - WORTH[Math.abs(p.board[from(m)])] / 10 + 1000 : 0) + (m >> 12 ? WORTH[m >> 12] : 0);
  };
  return list
    .map(m => [worth(m), m])
    .sort((a, b) => b[0] - a[0])
    .map(q => q[1]);
};
/** Goes on while pieces are taken, or it would think that a queen for a pawn is a good deal. */
function calm(p: Position, a: number, b: number, deep: number): number {
  let best = judge(p);
  if (best >= b || !deep) return best;
  a = Math.max(a, best);
  for (const m of order(p, p.tries(true))) {
    if (p.go(m)) best = Math.max(best, -calm(p, -b, -a, deep - 1));
    p.undo();
    a = Math.max(a, best);
    if (a >= b) break;
  }
  return best;
}
function search(p: Position, deep: number, a: number, b: number, far: number): number {
  if (deep <= 0) return calm(p, a, b, 4);
  let best = -Infinity;
  for (const m of order(p, p.tries())) {
    const ok = p.go(m);
    if (ok) best = Math.max(best, -search(p, deep - 1, -b, -a, far + 1));
    p.undo();
    a = Math.max(a, best);
    if (a >= b) return best;
  }
  return best === -Infinity ? (p.check ? far - MATE : 0) : best;
}

/** The first moves that everybody knows. */
const BOOK = [
  'e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 c2c3 g8f6 d2d3 d7d6',
  'e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6',
  'e2e4 e7e5 g1f3 g8f6 b1c3 b8c6',
  'e2e4 e7e5 g1f3 d7d6 d2d4 e5d4 f3d4 g8f6',
  'e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3',
  'e2e4 e7e6 d2d4 d7d5 b1c3 g8f6',
  'e2e4 c7c6 d2d4 d7d5 e4d5 c6d5',
  'e2e4 d7d5 e4d5 d8d5 b1c3 d5a5',
  'd2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c1g5 f8e7',
  'd2d4 d7d5 g1f3 g8f6 c1f4 e7e6 e2e3',
  'd2d4 g8f6 c2c4 e7e6 b1c3 f8b4',
  'd2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6',
  'c2c4 e7e5 b1c3 g8f6 g1f3 b8c6',
  'g1f3 d7d5 d2d4 g8f6',
].map(l =>
  l.split(' ').map(w => move(...([0, 2].map(i => w.charCodeAt(i) - 97 + (+w[i + 1] - 1) * 8) as [number, number]))),
);

export interface Thought {
  move: number;
  /** What it thinks of its own game, in hundredths of a pawn. */
  score: number;
}
/** The next move of a game, given by all moves so far. */
export function think(moves: number[], chance: () => number = Math.random, habits = HABITS): Thought | null {
  const p = new Position();
  for (const m of moves) p.play(m);
  const all = p.moves();
  if (!all.length) return null;
  const known = BOOK.filter(l => l.length > moves.length && moves.every((m, i) => m === l[i]))
    .map(l => l[moves.length])
    .filter(m => all.includes(m));
  if (known.length && chance() < 0.9) return { move: known[Math.floor(chance() * known.length)], score: 0 };
  const gauss = () => Math.sqrt(-2 * Math.log(1 - chance())) * Math.cos(2 * Math.PI * chance());
  const last = moves.length ? to(moves.at(-1)!) : -1;
  const far = (m: number) =>
    Math.max(Math.abs((from(m) & 7) - (to(m) & 7)), Math.abs((from(m) >> 3) - (to(m) >> 3))) > 2;
  const left = p.board.reduce((n, v) => n + +(v !== 0), 0);
  const deep = habits.ahead - 1 + (left <= 7 ? 1 : 0);
  // What was just moved is in everybody's eye, so taking it back is never forgotten. Everything else can be
  const blind = new Map<number, boolean>();
  const unseen = (m: number) => {
    let u = blind.get(m);
    if (u === undefined) blind.set(m, (u = chance() < (far(m) ? habits.far : habits.near)));
    return u;
  };
  const seen =
    p.check || all.length < 6
      ? all
      : all.filter(m => (to(m) === last && p.board[last]) || chance() >= habits.own * (far(m) ? 1.5 : 1));
  let best: Thought | null = null;
  for (const m of order(p, seen.length ? seen : all)) {
    p.go(m);
    let worst = Infinity;
    let some = false;
    const floor = best ? best.score - 4 * habits.mood : -Infinity;
    for (const r of order(p, p.tries())) {
      const ok = p.go(r);
      if (ok) {
        some = true;
        if (to(r) === to(m) || !unseen(r)) worst = Math.min(worst, search(p, deep - 1, floor, worst, 2));
      }
      p.undo();
      if (worst < floor) break;
    }
    const score = some ? (worst === Infinity ? -judge(p) : worst) : p.check ? MATE : 0;
    p.undo();
    if (score === MATE) return { move: m, score };
    const felt = score + gauss() * habits.mood;
    if (!best || felt > best.score) best = { move: m, score: felt };
  }
  return best;
}
/** Whether it takes a draw: not when it is winning, and not before the game got going. */
export const settles = (moves: number[], score: number) => moves.length >= 30 && score < 40;
