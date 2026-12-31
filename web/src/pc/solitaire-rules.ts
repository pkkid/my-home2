// The rules of Klondike with one-card draw, without any picture, so that a test can play it.

/** A card is a number from 0 to 51: the suit is a quarter of it (0 spades, 1 hearts, 2 clubs, 3 diamonds), and the rank goes from 0, the ace, to 12, the king. */
export const suit = (c: number) => Math.floor(c / 13),
  rank = (c: number) => c % 13,
  red = (c: number) => suit(c) % 2 === 1;
/** Where cards lie: the open pile, the four goals, and the seven columns. */
export type Place = 'waste' | `g${number}` | `t${number}`;
/** from 'stock': turn over the next card. */
export interface Move {
  from: Place | 'stock';
  to: Place;
  count: number;
}
interface State {
  stock: number[];
  waste: number[];
  goals: number[][];
  down: number[][];
  up: number[][];
  moves: number;
}

/** Deals that a careful player can win: the hints alone solve every one of them (pc-rules.test.mjs). */
export const DEALS =
  '1 2 4 6 7 8 12 13 15 19 22 23 24 25 28 30 31 32 33 36 39 44 45 49 50 52 53 56 58 59 63 66 67 68 69 70 74 75 76 82 83 86 90 91 92 94 95 100 101 103 107 109 110 111 112 113 114 116 117 118 119 120 124 125 128 130 132 133 134 135 136 137 141 142 144 145 146 147 149 151 152 157 160 161 162 163 166 168 170 172 174 175 177 179 180 181 182 183 187 188 190 193 194 195 202 203 206 209 210 212 213 214 215 216 219 221 223 226 228 229 233 235 237 241 247 248 249 252 253 256 258 259 261 264 268 270 275 276 279 281 284 286 288 289 290 291 292 294 295 299 302 303 304 306 307 308 310 312 314 315 319 321 322 324 327 328 330 331 334 337 339 340 342 343 347 350 351 353 355 360 361 362 363 364 365 367 368 371 372 378 382 385 388 389 391 393 396 397 398 399 403 404 406 407 412 413 414 415 416 417 421 425 426 428 431 432 433 434 435 436 438 439 441 444 446 448 450 453 456 457 459 460 461 463 465 466 468 473 474 475'
    .split(' ')
    .map(Number);

export class Klondike {
  stock: number[] = [];
  waste: number[] = [];
  goals: number[][] = [[], [], [], []];
  moves = 0;
  /** The columns: what lies face down, and what lies face up on it. The last card is on top. */
  down: number[][] = [];
  up: number[][] = [];
  private past: string[] = [];
  private seen = new Set<string>();

  constructor(random: () => number) {
    const all = Array.from({ length: 52 }, (_, i) => i);
    for (let i = 51; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [all[i], all[j]] = [all[j], all[i]];
    }
    for (let t = 0; t < 7; t++) {
      this.down.push(all.splice(0, t));
      this.up.push(all.splice(0, 1));
    }
    this.stock = all;
  }
  get won() {
    return this.goals.every(g => g.length === 13);
  }
  /** Nothing is hidden any more, so the rest is only putting cards away. */
  get clear() {
    return !this.stock.length && this.waste.length < 2 && this.down.every(d => !d.length);
  }
  private pile(p: Place) {
    return p === 'waste' ? this.waste : p[0] === 'g' ? this.goals[+p[1]] : this.up[+p[1]];
  }
  /** The cards that move when so many are taken from the top of a pile. */
  cards(from: Place, count = 1) {
    return this.pile(from).slice(-count);
  }
  may(from: Place, to: Place, count = 1) {
    if (from === to || to === 'waste') return false;
    const pile = this.pile(from);
    if (count < 1 || count > pile.length || (count > 1 && from[0] !== 't')) return false;
    const c = pile[pile.length - count];
    const on = this.pile(to).at(-1);
    if (to[0] === 'g')
      return count === 1 && (on === undefined ? rank(c) === 0 : suit(on) === suit(c) && rank(c) === rank(on) + 1);
    return on === undefined ? rank(c) === 12 : red(on) !== red(c) && rank(on) === rank(c) + 1;
  }

  // ------------------------------------------------ moving

  private look() {
    return JSON.stringify({
      stock: this.stock,
      waste: this.waste,
      goals: this.goals,
      down: this.down,
      up: this.up,
      moves: this.moves,
    } satisfies State);
  }
  get undoable() {
    return this.past.length > 0;
  }
  /** Takes the last move back. It counts as a move of its own. */
  undo() {
    const last = this.past.pop();
    if (!last) return false;
    const { moves } = this;
    Object.assign(this, JSON.parse(last) as State);
    this.moves = moves + 1;
    this.seen.clear();
    return true;
  }
  move(from: Place, to: Place, count = 1) {
    if (!this.may(from, to, count)) return false;
    this.past.push(this.look());
    this.pile(to).push(...this.pile(from).splice(-count));
    this.moves++;
    if (from[0] === 't') {
      const t = +from[1];
      if (!this.up[t].length && this.down[t].length) this.up[t].push(this.down[t].pop()!);
    }
    return true;
  }
  /** Turns over the next card, or turns the open pile around when there is none left. */
  draw() {
    if (!this.stock.length && !this.waste.length) return false;
    this.past.push(this.look());
    this.moves++;
    if (this.stock.length) this.waste.push(this.stock.pop()!);
    else {
      this.stock = this.waste.reverse();
      this.waste = [];
    }
    return true;
  }
  play(m: Move) {
    return m.from === 'stock' ? this.draw() : this.move(m.from, m.to, m.count);
  }

  // ------------------------------------------------ help

  /** Where cards go when somebody only clicks on them. */
  best(from: Place, count = 1): Place | null {
    if (count === 1 && from[0] !== 'g') for (let g = 0; g < 4; g++) if (this.may(from, `g${g}`)) return `g${g}`;
    let empty: Place | null = null;
    for (let t = 0; t < 7; t++) {
      const to: Place = `t${t}`;
      if (!this.may(from, to, count)) continue;
      if (this.up[t].length) return to;
      empty ??= to;
    }
    return empty && from[0] === 't' && !this.down[+from[1]].length && count === this.up[+from[1]].length ? null : empty; // a king that lies alone already has its own column
  }
  /** Whether a card can go to its goal without being missed: nothing that could still need it is out. */
  private safe(c: number) {
    const top = (s: number) => this.goals.find(g => g.length && suit(g[0]) === s)?.length ?? 0;
    const others = red(c) ? [0, 2] : [1, 3];
    return rank(c) < 2 || others.every(s => top(s) >= rank(c));
  }
  /** A sensible next move, or null when none is left that leads anywhere. once: never the same idea twice, for a bot that would go around in circles. */
  hint(once = false): Move | null {
    const at = JSON.stringify([this.stock.length, this.goals, this.down.map(d => d.length), this.up]);
    const ways: { m: Move; worth: number }[] = [];
    const add = (from: Place, to: Place, count: number, worth: number) => ways.push({ m: { from, to, count }, worth });
    const top = (from: Place, worth: number) => {
      const c = this.cards(from)[0];
      if (c === undefined) return;
      for (let g = 0; g < 4; g++)
        if (this.may(from, `g${g}`)) {
          add(from, `g${g}`, 1, this.safe(c) ? 100 : worth);
          break;
        }
    };
    for (let t = 0; t < 7; t++) {
      const from: Place = `t${t}`;
      const n = this.up[t].length;
      if (!n) continue;
      top(from, n === 1 && this.down[t].length ? 85 : 30);
      for (let u = 0; u < 7; u++)
        if (this.may(from, `t${u}`, n)) {
          if (this.down[t].length) add(from, `t${u}`, n, 80 + this.down[t].length);
          else if (this.up[u].length && this.kingWaits()) add(from, `t${u}`, n, 60);
        }
    }
    top('waste', 50);
    for (let t = 0; t < 7; t++) if (this.may('waste', `t${t}`)) add('waste', `t${t}`, 1, 45);
    ways.sort((a, b) => b.worth - a.worth);
    if (ways.length) return ways[0].m;
    // Would any card of the stock fit somewhere? Then turn the next one over.
    const goal = (c: number) =>
      this.goals.some(g => (g.length ? suit(g[0]) === suit(c) && rank(c) === g.length : rank(c) === 0));
    const column = (c: number) =>
      this.up.some(u => (u.length ? red(u.at(-1)!) !== red(c) && rank(u.at(-1)!) === rank(c) + 1 : rank(c) === 12));
    if ([...this.stock, ...this.waste].some(c => goal(c) || column(c))) return { from: 'stock', to: 'waste', count: 1 };
    // The last idea: move part of a column, so that the card below it can go to its goal
    if (once) {
      if (this.seen.has(at)) return null;
      this.seen.add(at);
    }
    for (let t = 0; t < 7; t++)
      for (let n = 1; n < this.up[t].length; n++)
        if (goal(this.up[t].at(-n - 1)!))
          for (let u = 0; u < 7; u++)
            if (this.may(`t${t}`, `t${u}`, n)) return { from: `t${t}`, to: `t${u}`, count: n };
    return null;
  }
  /** Whether an empty column would be of use now. */
  private kingWaits() {
    return (
      this.up.some((u, t) => u.length && rank(u[0]) === 12 && this.down[t].length) ||
      [...this.waste, ...this.stock].some(c => rank(c) === 12)
    );
  }
}
