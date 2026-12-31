// What visitors changed and left like that: doors, shades, fires, tools, the mower, and things that lie somewhere else than usual. It stays as it is when the last visitor goes, and is
// written down with the rest of the house, without who it was. After STAY with nobody in the house everything is back at its start, and the main breaker does the same at once.
//
// Everything here has a name and a few numbers, sent as ["set", name, numbers]. A name that is not in the list is at its start, so going home means being taken off the list. The page knows
// what the start looks like: `start` in world.shared, see "Things that stay as they were left" in docs/chores.md. So a new thing with a state needs nothing here, unless one can hold it in
// the hand (HELD) or it should go home by itself while somebody is in the house (LONE).

/** After so many milliseconds without anybody in the house everything goes home, and so does a single thing that nobody touched for as long. */
export const STAY = 5 * 36e5;
/** What a chore needs goes home much sooner, so that nobody has to search for it. */
export const SOON = 5 * 60_000;
export const TOOLS =
  /^(thing:(garage-wrench|spare-wrench-\d|basement-flue-brush|oil-can|light-bulb|roof-tar-can|roof-tar-trowel|grill-brush|broom|aquarium-bucket|kitchen-watering-can|(foyer|bedroom-a)-fish-food|soda-case|deck-cushions-\d|mail-bundle|garden-nozzle)|tool:(vacuum|washer))$/;
/** The main breaker works again after so many milliseconds, and the house is dark for so long. */
export const RESET = 10 * 60_000,
  DARK = 3000;
/** How many names there can be, how many things may lie around, and how close a visitor has to be for a thing not to go home by itself, in centimeters. */
const MOST = 400;
const THINGS = 120;
const NEAR = 900;

/** Who has it in the hand, by the beginning of its name, or -1. */
const HELD: [string, (v: number[]) => number][] = [
  ['thing:', v => (v[0] === 2 ? v[1] : -1)],
  ['tool:', v => (v[0] === 1 ? v[1] : -1)],
  ['ladder', v => (v[0] === 1 ? v[1] : -1)],
  ['darts:second', v => v[0]],
  ['darts:game', () => -1],
  ['darts', v => v[0]],
];
/** Things that go home by themselves, and where they are in their numbers: x, y, z in meters. */
const LONE: [string, (v: number[]) => number[] | null][] = [
  ['thing:', v => (v[0] === 1 ? v.slice(1, 4) : null)],
  ['tool:', v => (v[0] === 2 ? v.slice(1, 4) : null)],
];
const of = <T>(list: [string, T][], name: string) => list.find(([n]) => name.startsWith(n))?.[1];

export class Left {
  private set = new Map<string, { v: number[]; t: number }>();
  /** When the last visitor went, or 0. */
  private since = 0;
  private last = -Infinity;

  get all(): Record<string, number[]> {
    return Object.fromEntries([...this.set].map(([n, { v }]) => [n, v]));
  }
  get size() {
    return this.set.size;
  }
  holder(name: string) {
    const { v } = this.set.get(name) ?? {};
    return v ? (of(HELD, name)?.(v) ?? -1) : -1;
  }

  /** Somebody changed something. Returns false if there is no room for it. Things at home need no place on the list. */
  put(name: string, v: number[], t: number) {
    if (name.startsWith('thing:') && v.every(n => !n)) {
      this.set.delete(name);
      return true;
    }
    if (
      !this.set.has(name) &&
      (this.set.size >= MOST ||
        (name.startsWith('thing:') && [...this.set.keys()].filter(n => n.startsWith('thing:')).length >= THINGS))
    )
      return false;
    this.set.set(name, { v, t });
    return true;
  }
  /** The last visitor went. What they still had in the hand goes home, and so does music. */
  empty(t: number) {
    this.since = t;
    for (const n of [...this.set.keys()])
      if (this.holder(n) >= 0 || n === 'piano' || n === 'ukulele') this.set.delete(n);
  }
  /** Somebody is there again. Returns whether everything went home meanwhile. */
  woken(t: number) {
    const over = this.over(t);
    this.since = 0;
    return over;
  }
  /** Whether nobody was there for so long that everything goes home. */
  private over(t: number) {
    if (!this.since || t - this.since < STAY) return false;
    this.set.clear();
    return true;
  }
  get due() {
    return this.since ? this.since + STAY : null;
  }

  /** Things that nobody touched for long, and that nobody is near to. The time of a tool begins when the last one goes away from it. at: where the visitors are, in centimeters. tools: only those. Returns their names: they are at home now. */
  lone(t: number, at: number[][], tools = false) {
    const out: string[] = [];
    for (const [n, q] of this.set) {
      const tool = TOOLS.test(n);
      const p = tool || (!tools && t - q.t >= STAY) ? of(LONE, n)?.(q.v) : null;
      if (!p) continue;
      if (at.some(a => Math.hypot(a[0] - p[0] * 100, a[1] - p[1] * 100, a[2] - p[2] * 100) < NEAR)) {
        if (tool) q.t = t;
        continue;
      }
      if (t - q.t < (tool ? SOON : STAY)) continue;
      this.set.delete(n);
      out.push(n);
    }
    return out;
  }
  /** When the next tool may go home while somebody is there, or null. */
  get late() {
    let first = Infinity;
    for (const [n, { v, t }] of this.set) if (TOOLS.test(n) && of(LONE, n)?.(v)) first = Math.min(first, t + SOON);
    return first === Infinity ? null : first;
  }

  /** Seconds until the breaker works again, or 0. */
  waits(t: number) {
    return Math.max(0, Math.ceil((this.last + RESET - t) / 1000));
  }
  /** Everything goes home, except what `keeps` says. */
  reset(t: number, keeps: (name: string) => boolean) {
    this.last = t;
    for (const n of [...this.set.keys()]) if (!keeps(n)) this.set.delete(n);
  }

  save() {
    return {
      set: [...this.set].map(([n, { v, t }]): [string, number[], number] => [n, v, t]),
      since: this.since,
      last: Number.isFinite(this.last) ? this.last : 0,
    };
  }
  /** Throws if it makes no sense. */
  static from(s: { set: [string, number[], number?][]; since?: number; last?: number }, t: number) {
    const l = new Left();
    for (const [n, v, was] of s.set) {
      if (typeof n !== 'string' || !Array.isArray(v)) throw new Error('damaged');
      l.set.set(n, { v, t: was ?? t });
    }
    l.since = s.since ?? 0;
    l.last = s.last || -Infinity;
    return l;
  }
}
