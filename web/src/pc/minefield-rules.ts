// The rules of Minefield, without anything to see. Every field can be solved by thinking: nobody ever has to guess.

export const COLS = 16,
  ROWS = 11,
  MINES = 28;
const near = (q: number) => {
  const x = q % COLS;
  const y = Math.floor(q / COLS);
  const out: number[] = [];
  for (let j = y - 1; j <= y + 1; j++)
    for (let i = x - 1; i <= x + 1; i++)
      if (i >= 0 && j >= 0 && i < COLS && j < ROWS && (i !== x || j !== y)) out.push(j * COLS + i);
  return out;
};
export const NEAR = Array.from({ length: COLS * ROWS }, (_, q) => near(q));

/** What follows from the numbers that can be seen: places that are safe, and places with a mine. */
export function think(open: Uint8Array, count: Uint8Array, known: Set<number>) {
  type Rule = { at: number[]; mines: number };
  const rules: Rule[] = [];
  const safe = new Set<number>();
  const mines = new Set<number>();
  for (let q = 0; q < open.length; q++)
    if (open[q] && count[q]) {
      const all = NEAR[q].filter(n => !open[n]);
      const at = all.filter(n => !known.has(n));
      if (at.length) rules.push({ at, mines: count[q] - (all.length - at.length) });
    }
  const learn = (r: Rule) => {
    if (r.mines === 0) for (const n of r.at) safe.add(n);
    else if (r.mines === r.at.length) for (const n of r.at) mines.add(n);
  };
  for (const r of rules) learn(r);
  if (safe.size || mines.size) return { safe, mines };
  // One number sees everything another one sees, and more: the rest follows
  for (const a of rules)
    for (const b of rules)
      if (
        a !== b &&
        a.at.length < b.at.length &&
        Math.abs(a.at[0] - b.at[0]) < COLS * 3 &&
        a.at.every(n => b.at.includes(n))
      )
        learn({ at: b.at.filter(n => !a.at.includes(n)), mines: b.mines - a.mines });
  if (!safe.size && !mines.size) {
    let left = MINES - known.size;
    const rest: number[] = [];
    for (let q = 0; q < open.length; q++) if (!open[q] && !known.has(q)) rest.push(q);
    if (rest.length && (left === 0 || left === rest.length)) learn({ at: rest, mines: left });
  } // the last ones can be counted
  return { safe, mines };
}

export class Field {
  mine = new Uint8Array(COLS * ROWS);
  count = new Uint8Array(COLS * ROWS);
  open = new Uint8Array(COLS * ROWS);
  flag = new Uint8Array(COLS * ROWS);
  begun = false;
  /** The mine that went off, or -1. */
  lost = -1;
  private random: () => number;
  constructor(random: () => number) {
    this.random = random;
  }

  get flags() {
    return this.flag.reduce((n, f) => n + f, 0);
  }
  get left() {
    return this.open.reduce((n, o) => n - o, COLS * ROWS - MINES);
  }
  get won() {
    return this.begun && this.lost < 0 && this.left === 0;
  }
  get over() {
    return this.lost >= 0 || this.won;
  }

  /** Lays the mines after the first place was chosen, so that nothing is under it or beside it. Tries until thinking is enough to solve it. */
  private lay(first: number) {
    const free = Array.from({ length: COLS * ROWS }, (_, q) => q).filter(q => q !== first && !NEAR[first].includes(q));
    let best = Infinity;
    let kept = this.mine;
    let counts = this.count;
    for (let i = 0; i < 400 && best > 0; i++) {
      const mine = new Uint8Array(COLS * ROWS);
      const bag = [...free];
      for (let k = 0; k < MINES; k++) {
        const j = k + Math.floor(this.random() * (bag.length - k));
        [bag[k], bag[j]] = [bag[j], bag[k]];
        mine[bag[k]] = 1;
      }
      const count = mine.map((_, q) => NEAR[q].reduce((n, p) => n + mine[p], 0));
      const left = solve(mine, count, first);
      if (left < best) {
        best = left;
        kept = mine;
        counts = count;
      }
    }
    this.mine = kept;
    this.count = counts;
    this.begun = true;
  }
  /** Uncovers a place. On a number whose mines all have flags, everything else around it. Returns the places that were uncovered, in the order they open. */
  dig(q: number): number[] {
    if (this.over || this.flag[q]) return [];
    if (!this.begun) this.lay(q);
    let start = [q];
    if (this.open[q]) {
      if (!this.count[q] || NEAR[q].reduce((n, p) => n + this.flag[p], 0) !== this.count[q]) return [];
      start = NEAR[q].filter(p => !this.open[p] && !this.flag[p]);
    }
    const hit = start.find(p => this.mine[p]);
    if (hit !== undefined) {
      this.lost = hit;
      return [hit];
    }
    const out: number[] = [];
    spread(start, this.open, this.count, p => {
      this.flag[p] = 0;
      out.push(p);
    });
    return out;
  }
  mark(q: number) {
    if (this.over || this.open[q]) return false;
    this.flag[q] ^= 1;
    return true;
  }
  /** A place that is certainly safe, seen from what is uncovered. -1: there is none, or a flag is wrong. */
  hint(): number {
    if (!this.begun) return Math.floor(ROWS / 2) * COLS + COLS / 2;
    const known = new Set<number>();
    for (;;) {
      const { safe, mines } = think(this.open, this.count, known);
      if (safe.size) return [...safe][0];
      if (!mines.size) return -1;
      for (const m of mines) known.add(m);
    }
  }
}
/** Uncovers places, and everything around those without a number. */
function spread(start: number[], open: Uint8Array, count: Uint8Array, each: (q: number) => void) {
  const list = [...start];
  for (let i = 0; i < list.length; i++) {
    const q = list[i];
    if (open[q]) continue;
    open[q] = 1;
    each(q);
    if (!count[q]) for (const p of NEAR[q]) if (!open[p]) list.push(p);
  }
}
/** Solves a field by thinking alone. Returns how many safe places stay covered. */
export function solve(mine: Uint8Array, count: Uint8Array, first: number) {
  const open = new Uint8Array(mine.length);
  const known = new Set<number>();
  let left = mine.length - MINES;
  spread([first], open, count, () => {
    left--;
  });
  while (left) {
    const { safe, mines } = think(open, count, known);
    if (!safe.size && !mines.size) break;
    for (const m of mines) known.add(m);
    spread([...safe], open, count, () => {
      left--;
    });
  }
  return left;
}
