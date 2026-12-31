// The log book in the shed. Whoever finished mowing the lawn may write their name in it, and it stays there forever: only the name they typed, and the day.
//
// It is no part of condition.ts, because nothing that starts the house afresh may touch it. Every page is written down by itself under its own number (worker.ts), and only the last one is
// ever written to. So a damaged page spoils no other. It is never written over either: the book then goes on with a new page. Pages are read one at a time, when somebody turns to them.
//
// What a visitor can ask for: ["book", "sign", name]. They hear ["book", { last, may, now, mine, why }]:
//   last     the number of the last page, from 1, or 0 as long as nobody has written anything. Everybody hears it when it changed
//   may      whether this visitor may sign. now: they earned it in this moment
//   mine     [page, line] of what they just wrote. why: it could not be written: `name`, `not` (no right to), or `later`
// Pages are read at /logbook?page=3, also by somebody who only looks around and has no connection.
import { name } from './names.ts';
import { LINES, type Entry, type PageTold } from './pages.ts';

export interface BookTold {
  last?: number;
  may?: boolean;
  now?: true;
  mine?: [number, number];
  why?: 'name' | 'not' | 'later';
}
/** How a page is written down. */
interface Kept {
  v: 1;
  lines: Entry[];
}
/** sound: all of it could be read, so it can be written to. */
interface Page {
  lines: Entry[];
  sound: boolean;
}

// ------------------------------------------------ who may sign. All of it is here.
/** Meters of mowing. Whoever drives the last stripe has to have done at least so much of it in this visit. */
export const FINISHER = 5;
/** Anybody else who is there needs this share of all the stripes. */
export const HELPER = 0.1;
/** All stripes on the lawn have to be at least so long together, or it cannot be done: a page alone cannot say so. */
export const WHOLE = 300;
/** Whether somebody who mowed so many meters may sign. finished: they did the last of it. all: the stripes of everybody that can be seen. */
export const earned = (mown: number, finished: boolean, all: number) =>
  all >= WHOLE && mown >= (finished ? FINISHER : Math.max(FINISHER, all * HELPER));

/** A new day begins at six in the morning by the clock of the service (UTC), so that an evening on the mower is still the same day in most of America. */
const DAWN = 6 * 36e5;
const DAY = 864e5;
const MOST = 99_999_999;
/** Days since the first of January 1970. */
export const dayOf = (t: number) => Math.floor((t - DAWN) / DAY);

const entry = (e: unknown): e is Entry =>
  Array.isArray(e) &&
  e.length === 2 &&
  typeof e[0] === 'string' &&
  e[0].length > 0 &&
  e[0].length <= 60 &&
  Number.isInteger(e[1]) &&
  e[1] > 0 &&
  e[1] < 1e6; // not name(): a stricter list of names must never take away what is written already

export class LogBook {
  /** The number of the last page. */
  last = 0;
  /** Whether it is known what is in the book. Until then nobody writes, because that could go over something. */
  open = false;
  private pages = new Map<number, Page>();
  private unsaved = new Set<number>();

  /** What was written down as the last page, or nothing at all for an empty book. */
  begin(last: number, kept?: unknown) {
    if (this.open) return;
    this.last = last;
    if (last) this.load(last, kept);
    this.open = true;
  }
  /** Takes over a page. One that is damaged shows what can still be read of it. */
  load(n: number, kept: unknown) {
    if (this.pages.has(n)) return;
    const k = kept as Kept | null | undefined;
    const lines = k && typeof k === 'object' && k.v === 1 && Array.isArray(k.lines) ? k.lines : null;
    const good = lines?.filter(entry).slice(0, LINES) ?? [];
    this.pages.set(n, { lines: good, sound: !!lines && good.length === lines.length });
  }
  /** Whether this page still has to be fetched. */
  misses(n: number) {
    return n >= 1 && n <= this.last && !this.pages.has(n);
  }
  /** One page. Null if there is none with this number. */
  read(n: number): PageTold | null {
    const p = this.pages.get(n);
    return p && n <= this.last
      ? { page: n, last: this.last, lines: structuredClone(p.lines), ...(p.sound ? {} : { worn: true }) }
      : null;
  }
  /** Only the last pages stay in memory. */
  tidy() {
    for (const n of this.pages.keys()) if (n < this.last - 1 && !this.unsaved.has(n)) this.pages.delete(n);
  }

  /** Somebody writes their name. Returns where, or why not. */
  sign(text: unknown, day: number): [number, number] | 'name' | 'later' {
    const who = name(text);
    if (!who) return 'name';
    if (!this.open || this.last >= MOST) return 'later';
    let p = this.pages.get(this.last);
    if (!p || !p.sound || p.lines.length >= LINES) this.pages.set(++this.last, (p = { lines: [], sound: true }));
    p.lines.push([who, day]);
    this.unsaved.add(this.last);
    return [this.last, p.lines.length - 1];
  }
  /** The owner takes a line away. line: from 1, and who has to stand there, so that nobody else goes by mistake. */
  strike(n: number, line: number, who: string) {
    const p = this.pages.get(n);
    if (!p || !p.sound || p.lines[line - 1]?.[0] !== who) return false;
    p.lines.splice(line - 1, 1);
    this.unsaved.add(n);
    return true;
  }

  get dirty() {
    return this.unsaved.size > 0;
  }
  /** The pages that have to be written down. */
  save(): [number, Kept][] {
    const all = [...this.unsaved].map((n): [number, Kept] => [
      n,
      { v: 1, lines: structuredClone(this.pages.get(n)!.lines) },
    ]);
    this.unsaved.clear();
    return all;
  }
  /** It could not be written down, so it has to be tried again. */
  again(n: number) {
    this.unsaved.add(n);
  }
}
