// The rules of chess, without any picture and without anybody who plays. The service uses them to refuse moves that are not allowed, the page to show those that are, and the computer
// player to think (web/src/engine/chess-mind.ts). tools/chess.test.mjs counts all positions a few moves deep and compares them with the known numbers.
//
// Squares are counted from a1 = 0 to h8 = 63, along the rows. Pieces are 1 to 6 for white and -1 to -6 for black. A move is one number: from + to * 64 + what a pawn becomes * 4096.

export const PAWN = 1,
  KNIGHT = 2,
  BISHOP = 3,
  ROOK = 4,
  QUEEN = 5,
  KING = 6;
export const from = (m: number) => m & 63,
  to = (m: number) => (m >> 6) & 63,
  becomes = (m: number) => m >> 12;
export const move = (a: number, b: number, piece = 0) => a + b * 64 + piece * 4096;
const BACK = [ROOK, KNIGHT, BISHOP, QUEEN, KING, BISHOP, KNIGHT, ROOK];
const LETTERS = ' pnbrqk';

// Where a piece could go on an empty board, worked out once for every square
const steps = (ways: number[][], far: number) =>
  Array.from({ length: 64 }, (_, s) =>
    ways
      .map(([x, y]) => {
        const list: number[] = [];
        for (
          let k = 1, a = (s % 8) + x, b = (s >> 3) + y;
          k <= far && a >= 0 && a < 8 && b >= 0 && b < 8;
          k++, a += x, b += y
        )
          list.push(b * 8 + a);
        return list;
      })
      .filter(l => l.length),
  );
const STRAIGHT = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];
const SLANTED = [
  [1, 1],
  [1, -1],
  [-1, 1],
  [-1, -1],
];
const HOPS = steps(
  [
    [1, 2],
    [2, 1],
    [2, -1],
    [1, -2],
    [-1, -2],
    [-2, -1],
    [-2, 1],
    [-1, 2],
  ],
  1,
).map(l => l.flat());
const NEXT = steps([...STRAIGHT, ...SLANTED], 1).map(l => l.flat());
const LINES = steps(STRAIGHT, 7);
const SLANTS = steps(SLANTED, 7);
/** Which rights to castle are gone once something leaves or reaches a square. 1: white, short. 2: white, long. 4 and 8: the same for black. */
const RIGHTS = new Uint8Array(64).fill(15);
RIGHTS[0] &= ~2;
RIGHTS[7] &= ~1;
RIGHTS[4] &= ~3;
RIGHTS[56] &= ~8;
RIGHTS[63] &= ~4;
RIGHTS[60] &= ~12;

/** How a game can end by itself. */
export type Ending = 'mate' | 'stalemate' | 'repetition' | 'fifty' | 'material';

export class Position {
  board = new Int8Array(64);
  /** 1: white moves. -1: black. */
  turn: 1 | -1 = 1;
  rights = 15;
  /** The square a pawn has just jumped over, or -1. */
  passed = -1;
  /** Half moves since a pawn moved or something was taken. */
  quiet = 0;
  private kings = [4, 60];
  private past: number[] = [];
  private keys: string[] = [];
  constructor() {
    for (let i = 0; i < 8; i++) {
      this.board[i] = BACK[i];
      this.board[8 + i] = PAWN;
      this.board[48 + i] = -PAWN;
      this.board[56 + i] = -BACK[i];
    }
    this.keys = [this.key];
  }

  /** From the usual notation, for tests. */
  static read(fen: string) {
    const p = new Position();
    const [rows, turn, castle, ep, quiet] = fen.split(' ');
    p.board.fill(0);
    rows.split('/').forEach((row, r) => {
      let x = 0;
      for (const c of row) {
        if (/\d/.test(c)) {
          x += +c;
          continue;
        }
        const k = LETTERS.indexOf(c.toLowerCase());
        const white = c !== c.toLowerCase();
        const s = (7 - r) * 8 + x++;
        p.board[s] = white ? k : -k;
        if (k === KING) p.kings[white ? 0 : 1] = s;
      }
    });
    p.turn = turn === 'w' ? 1 : -1;
    p.rights = [...'KQkq'].reduce((s, c, i) => s + (castle.includes(c) ? 1 << i : 0), 0);
    p.passed = ep && ep !== '-' ? 'abcdefgh'.indexOf(ep[0]) + (+ep[1] - 1) * 8 : -1;
    p.quiet = +(quiet ?? 0);
    p.keys = [p.key];
    return p;
  }

  king(side: 1 | -1) {
    return this.kings[side > 0 ? 0 : 1];
  }
  /** Whether `by` attacks a square. */
  attacked(s: number, by: 1 | -1) {
    const { board: b } = this;
    const x = s & 7;
    const low = s - by * 8;
    if (low >= 0 && low < 64) {
      if (x > 0 && b[low - 1] === by) return true;
      if (x < 7 && b[low + 1] === by) return true;
    }
    for (const q of HOPS[s]) if (b[q] === by * KNIGHT) return true;
    for (const q of NEXT[s]) if (b[q] === by * KING) return true;
    for (const l of LINES[s])
      for (const q of l) {
        const v = b[q] * by;
        if (v) {
          if (v === ROOK || v === QUEEN) return true;
          break;
        }
      }
    for (const l of SLANTS[s])
      for (const q of l) {
        const v = b[q] * by;
        if (v) {
          if (v === BISHOP || v === QUEEN) return true;
          break;
        }
      }
    return false;
  }
  get check() {
    return this.attacked(this.king(this.turn), -this.turn as 1 | -1);
  }

  /** Every move of the one whose turn it is that follows the way the pieces go. Some may leave the king in check. takes: only those that take something or make a queen. */
  tries(takes = false) {
    const { board: b, turn: t } = this;
    const out: number[] = [];
    for (let s = 0; s < 64; s++) {
      const kind = b[s] * t;
      if (kind <= 0) continue;
      if (kind === PAWN) {
        const x = s & 7;
        const ahead = s + 8 * t;
        const last = t > 0 ? s >= 48 : s < 16;
        const put = (q: number) => {
          if (last) for (const k of [QUEEN, KNIGHT, ROOK, BISHOP]) out.push(move(s, q, k));
          else out.push(move(s, q));
        };
        if (!b[ahead] && (!takes || last)) {
          put(ahead);
          if ((t > 0 ? s < 16 : s >= 48) && !b[ahead + 8 * t]) out.push(move(s, ahead + 8 * t));
        }
        if (x > 0 && (b[ahead - 1] * t < 0 || ahead - 1 === this.passed)) put(ahead - 1);
        if (x < 7 && (b[ahead + 1] * t < 0 || ahead + 1 === this.passed)) put(ahead + 1);
      } else if (kind === KNIGHT || kind === KING) {
        for (const q of (kind === KING ? NEXT : HOPS)[s]) {
          const v = b[q] * t;
          if (v < 0 || (!v && !takes)) out.push(move(s, q));
        }
        if (kind === KING && !takes) this.castles(s, out);
      } else {
        if (kind !== BISHOP) this.slide(LINES[s], s, takes, out);
        if (kind !== ROOK) this.slide(SLANTS[s], s, takes, out);
      }
    }
    return out;
  }
  private slide(lines: number[][], s: number, takes: boolean, out: number[]) {
    const { board: b, turn: t } = this;
    for (const l of lines)
      for (const q of l) {
        const v = b[q] * t;
        if (v > 0) break;
        if (v < 0 || !takes) out.push(move(s, q));
        if (v) break;
      }
  }
  /** The king may not be in check, cross a square that is attacked, or jump over anything. */
  private castles(s: number, out: number[]) {
    const { board: b, turn: t } = this;
    const mine = t > 0 ? this.rights & 3 : this.rights >> 2;
    const foe = -t as 1 | -1;
    if (!mine || this.attacked(s, foe)) return;
    if (mine & 1 && !b[s + 1] && !b[s + 2] && !this.attacked(s + 1, foe)) out.push(move(s, s + 2));
    if (mine & 2 && !b[s - 1] && !b[s - 2] && !b[s - 3] && !this.attacked(s - 1, foe)) out.push(move(s, s - 2));
  }
  /** All moves that are allowed. */
  moves() {
    return this.tries().filter(m => {
      const ok = this.go(m);
      this.undo();
      return ok;
    });
  }
  allows(m: unknown): m is number {
    return Number.isInteger(m) && this.moves().includes(m as number);
  }

  /** Makes a move. Returns false if it leaves the own king in check, and then it has to be taken back. */
  go(m: number) {
    const { board: b, turn: t } = this;
    const a = from(m);
    const c = to(m);
    const piece = b[a];
    const kind = piece * t;
    let taken = b[c];
    this.past.push(m, taken, this.rights, this.passed, this.quiet);
    b[a] = 0;
    b[c] = m >> 12 ? (m >> 12) * t : piece;
    if (kind === PAWN && c === this.passed) {
      b[c - 8 * t] = 0;
      taken = -t;
    }
    this.passed = kind === PAWN && Math.abs(c - a) === 16 ? (a + c) >> 1 : -1;
    if (kind === KING) {
      this.kings[t > 0 ? 0 : 1] = c;
      if (c - a === 2) {
        b[c - 1] = b[c + 1];
        b[c + 1] = 0;
      } else if (a - c === 2) {
        b[c + 1] = b[c - 2];
        b[c - 2] = 0;
      }
    }
    this.rights &= RIGHTS[a] & RIGHTS[c];
    this.quiet = kind === PAWN || taken ? 0 : this.quiet + 1;
    this.turn = -t as 1 | -1;
    return !this.attacked(this.king(t), this.turn);
  }
  undo() {
    const { board: b, past } = this;
    this.quiet = past.pop()!;
    this.passed = past.pop()!;
    this.rights = past.pop()!;
    const taken = past.pop()!;
    const m = past.pop()!;
    const a = from(m);
    const c = to(m);
    const t = (this.turn = -this.turn as 1 | -1);
    b[a] = m >> 12 ? t : b[c];
    b[c] = taken;
    if (b[a] === t && c === this.passed) b[c - 8 * t] = -t;
    if (b[a] === t * KING) {
      this.kings[t > 0 ? 0 : 1] = a;
      if (c - a === 2) {
        b[c + 1] = b[c - 1];
        b[c - 1] = 0;
      } else if (a - c === 2) {
        b[c - 2] = b[c + 1];
        b[c + 1] = 0;
      }
    }
  }
  /** A move of the real game, not of somebody who only thinks about it. */
  play(m: number) {
    this.go(m);
    this.keys.push(this.key);
  }

  /** What makes two positions the same one: who stands where, whose turn it is, and what is still allowed. A pawn that jumped counts only if it can really be taken in passing. */
  private get key() {
    const p = this.passed;
    let ep = -1;
    if (p >= 0) {
      for (const m of this.tries(true))
        if (to(m) === p && Math.abs(this.board[from(m)]) === PAWN) {
          if (this.go(m)) ep = p;
          this.undo();
        }
    }
    return `${this.board.join('')}${this.turn}${this.rights},${ep}`;
  }

  /** How the game is over now, or null. A third time the same, and fifty moves without progress, end it without anybody asking for it. */
  ending(): Ending | null {
    if (!this.moves().length) return this.check ? 'mate' : 'stalemate';
    if (this.bare) return 'material';
    if (this.quiet >= 100) return 'fifty';
    const now = this.keys.at(-1);
    return this.keys.filter(k => k === now).length >= 3 ? 'repetition' : null;
  }
  /** Nobody can win any more: only kings, with one knight or bishop at most, or with bishops that all stand on the same color. */
  private get bare() {
    let light = 0;
    let dark = 0;
    let knights = 0;
    for (let s = 0; s < 64; s++) {
      const k = Math.abs(this.board[s]);
      if (!k || k === KING) continue;
      if (k === KNIGHT) knights++;
      else if (k === BISHOP) {
        if (((s >> 3) + s) & 1) light++;
        else dark++;
      } else return false;
    }
    return knights ? knights + light + dark <= 1 : !light || !dark;
  }
  /** Whether this side has enough left to win if the other one runs out of time. */
  could(side: 1 | -1) {
    let n = 0;
    for (const v of this.board) {
      const k = v * side;
      if (k === PAWN || k === ROOK || k === QUEEN) return true;
      if (k === KNIGHT || k === BISHOP) n++;
    }
    return n > 1;
  }
}

/** A game from its moves, or null if one of them was not allowed. */
export function replay(moves: number[]) {
  const p = new Position();
  for (const m of moves) {
    if (!p.allows(m)) return null;
    p.play(m);
  }
  return p;
}
