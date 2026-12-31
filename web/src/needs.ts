// What a visitor needs: five bars that fall slowly while they play and rise with what they do. They are their own, are never sent anywhere, and end with the visit. A low one
// has small, silly consequences, and an empty one a few more, but none of them ever stops anybody for good (woes.ts shows them). This file holds only the rules, so that it can be tested without a browser. living.ts sees what the visitor does, and panel.ts shows the bars.

export const NEEDS = ['fed', 'hydrated', 'clean', 'rested', 'relaxed'] as const;
export type Need = (typeof NEEDS)[number];
export type Effect = Partial<Record<Need, number>>;

// ------------------------------------------------ all numbers. 1 is a full bar.
/** Everybody starts comfortable: somewhere between these. */
const START = [0.8, 0.9];
/** How much is lost in a minute of play. Whoever cares for none of them sees the first signs after 20 to 26 minutes, and never within the first 20. */
const FALLS: Record<Need, number> = { fed: 0.026, hydrated: 0.0272, clean: 0.026, rested: 0.025, relaxed: 0.027 };
/** At night everybody gets tired so many times faster. */
const NIGHT = 1.1;
/** From here on a bar is low, and from here on it counts as empty, about 8 minutes later. */
export const LOW = 0.25,
  EMPTY = 0.05;
/** Dirt comes in three steps: smudges, then a smell and footprints, then flies. */
const DIRT = [LOW, 0.15, EMPTY];
/** What low and empty needs do. Times are in seconds. Two numbers in a row: somewhere between them. */
export const WOES = {
  fed: { growl: [60, 100], tries: 3, within: 5, pace: 0.85 }, // empty: walks slower, no hurrying and no jumping, but so many tries within so many seconds give one jump, so that nobody is ever stuck
  hydrated: { cough: [50, 90], hurry: 3, rest: 5 }, // empty: so long they can hurry, and so long they are out of breath afterwards
  rested: {
    yawn: [55, 95],
    lids: 0.3,
    pace: 0.75,
    nods: [22, 40],
    drops: 1.3,
    doze: 12,
    sleeps: 3.5,
    again: 45,
    gives: 0.03,
  }, // empty: how far the lids hang, how fast they walk, how often the eyes fall shut while they are up, and for how long, after how long on a sofa or bed they nod off, for how long, how soon again, and what it is worth
  sleep: { still: 4, below: 0.85, shuts: 5, opens: 26, lasts: 30 }, // in bed: whoever lies still so long, and is less rested than that, falls asleep. Then the eyes shut, open again, and the whole of it takes so many seconds
  relaxed: { grumble: [70, 110], shake: 0.0016, slam: 2.6, bang: 1.9 }, // empty: how far the hand shakes, in meters, how much faster doors move, and how much louder they shut
  clean: { print: 40, trail: 5 }, // how long a footprint and a puff of the smell last
  empty: { sooner: 0.45, nags: 70, slowest: 0.55 }, // empty needs make themselves heard so much sooner, and every so many seconds the house says something about one of them. Nobody gets slower than that, however many are empty
  faint: {
    of: ['fed', 'hydrated', 'rested'] as Need[],
    after: 120,
    warns: 35,
    falls: 1.6,
    lasts: 9,
    wakes: 1.6,
    gives: 0.12,
  }, // with one of these at nothing at all for so long, somebody faints: so long before that it is said, then they fall, lie there, and get up with a little of it back
  words: 7, // how long a line stays
};
/** Now and then a visitor has to go. No sixth bar: only an icon that comes once it is time. A minute fills this much, and so do sips and bites. */
export const BLADDER = {
  minute: 0.02,
  sip: 0.04,
  sparkling: 0.05,
  coffee: 0.05,
  spoonful: 0.02,
  burger: 0.015,
  dinner: 0.015,
  smore: 0.01,
  fruit: 0.012,
  apart: 25,
  urgent: 4,
  pace: 0.8,
  stride: 0.62, // minutes between two times at the very least, minutes from the icon until it is urgent, and then how fast they walk and how long a step is
  least: 0.4,
  sits: 4,
  away: 3.2,
  reminds: 25, // how full it has to be for a visit to count, seconds on the toilet, how far they get without flushing before somebody says so, in meters, and seconds until that is said again
};
/** Hands that were washed stay clean for so many minutes, while the rest of the visitor does not. */
const HANDS = 6;
/** What one of these does. */
const ONCE = {
  sip: { hydrated: 0.08 },
  sparkling: { hydrated: 0.09 },
  spoonful: { fed: 0.08, hydrated: 0.015 },
  burger: { fed: 0.14, hydrated: -0.01 },
  smore: { fed: 0.05, relaxed: 0.03 },
  fruit: { fed: 0.06, hydrated: 0.02 },
  dinner: { fed: 0.13, relaxed: 0.05 },
  toast: { fed: 0.06 },
  pizza: { fed: 0.09, relaxed: 0.01 },
  fries: { fed: 0.05, hydrated: -0.005 },
  popcorn: { fed: 0.035, relaxed: 0.03, hydrated: -0.005 },
  popsicle: { fed: 0.02, hydrated: 0.035, relaxed: 0.03 }, // one sip or bite. A can has 10, a glass 5, a bowl of cereal 8, a burger 5, a s'more 4, a dinner 6, toast and pizza 4, popcorn and fries 6, a popsicle 5
  hands: { clean: 0.25 }, // with soap, and rinsed
  teeth: { clean: 0.15, relaxed: 0.03 },
  coffee: { rested: 0.045, hydrated: 0.03, relaxed: 0.01 }, // a mug has 8 sips
} satisfies Record<string, Effect>;
/** What a minute of these does. */
const MINUTE = {
  shower: { relaxed: 0.1 },
  tub: { relaxed: 0.15 },
  washing: { clean: 1.6 }, // water alone feels good, but only soap washes
  sleep: { rested: 2.9, relaxed: 0.3 }, // with the eyes shut: one sleep fills the whole bar
  sit: { rested: 0.05, relaxed: 0.06 },
  tv: { relaxed: 0.25 },
  pc: { relaxed: 0.25 },
  party: { relaxed: 0.3 },
  piano: { relaxed: 0.35 },
  ukulele: { relaxed: 0.3 },
  darts: { relaxed: 0.3 },
  chess: { relaxed: 0.25 },
  cornhole: { relaxed: 0.3, rested: -0.01 },
  reading: { relaxed: 0.35 },
  training: { rested: -0.09, clean: -0.13, hydrated: -0.13, fed: -0.03, relaxed: 0.14 }, // hard work that feels good
} satisfies Record<string, Effect>;
/** Some things help only up to here. Washing hands is no shower. */
const UPTO: Record<string, number> = { hands: 0.6, teeth: 0.75, coffee: 0.85 };
/** And these do nothing for somebody who is already icky. Only a shower does. */
const SMALL: readonly string[] = ['hands', 'teeth'];
/** What to do about a bar that is low. */
export const HELP: Record<Need, string> = {
  fed: 'Eat something',
  hydrated: 'Get a drink',
  clean: 'Take a shower, with soap',
  rested: 'Get some sleep, in bed',
  relaxed: 'Watch some TV',
};
const KEPT = 60_000;
const KEY = 'needs'; // after a reload the bars stay as they were, if it took no longer than this, in milliseconds
// ------------------------------------------------

export type Moment = keyof typeof ONCE;
export type Pastime = keyof typeof MINUTE;
const within = (v: number) => Math.min(1, Math.max(0, v));

export class Needs {
  readonly level: Record<Need, number>;
  private over = false;
  /** How full the bladder is, minutes since it was last empty, minutes since it was full, and minutes for which washed hands stay clean. */
  bladder = 0;
  private dry = 0;
  private due = 0;
  private washed = 0;
  constructor(chance: () => number = Math.random) {
    this.level = Object.fromEntries(NEEDS.map(n => [n, START[0] + chance() * (START[1] - START[0])])) as Record<
      Need,
      number
    >;
  }

  /** Something helped, or cost something. The one call for every activity. */
  give(need: Need, amount: number) {
    if (Number.isFinite(amount)) this.level[need] = within(this.level[need] + amount);
  }
  /** Several at once, so many times as much. upto: a bar that is already fuller gets nothing. */
  effect(e: Effect, times = 1, upto = 1) {
    for (const n of NEEDS) {
      const by = (e[n] ?? 0) * times;
      if (by <= 0) this.give(n, by);
      else if (this.level[n] < upto) this.give(n, Math.min(by, upto - this.level[n]));
    }
  }
  did(what: Moment) {
    if (what === 'hands') this.washed = HANDS;
    const { clean, ...rest } = ONCE[what] as Effect;
    this.effect(SMALL.includes(what) && this.low('clean') ? rest : ONCE[what], 1, UPTO[what]);
    const by = (BLADDER as Record<string, number>)[what];
    if (by && what !== 'hands' && what !== 'teeth') this.fill(by);
  }
  /** Fuller by so much, but never full again too soon after the last time. */
  private fill(by: number) {
    this.bladder = Math.max(this.bladder, Math.min(1, this.bladder + by, this.dry / BLADDER.apart));
  }
  /** It is time: 0 is no, 1 is yes, 2 is urgent. */
  get bathroom() {
    return this.bladder < 1 ? 0 : this.due < BLADDER.urgent ? 1 : 2;
  }
  relieve() {
    this.bladder = this.dry = this.due = 0;
  }
  /** So many seconds go by, in which the visitor does all of this. */
  pass(seconds: number, doing: readonly Pastime[] = [], night = false) {
    const minutes = seconds / 60;
    for (const n of NEEDS) this.give(n, -FALLS[n] * (night && n === 'rested' ? NIGHT : 1) * minutes);
    for (const d of doing) this.effect(MINUTE[d], minutes, UPTO[d]);
    this.washed = Math.max(0, this.washed - minutes);
    this.dry += minutes;
    if (this.bladder >= 1) this.due += minutes;
    else this.fill(BLADDER.minute * minutes);
  }
  low(need: Need) {
    return this.level[need] < LOW;
  }
  /** 0 is fine, 1 is low, 2 is empty. */
  stage(need: Need) {
    return +(this.level[need] < LOW) + +(this.level[need] < EMPTY);
  }
  /** How icky they are, from 0 to 3, and whether their hands are cleaner than that. */
  get dirt() {
    return DIRT.filter(d => this.level.clean < d).length;
  }
  get cleanHands() {
    return this.washed > 0;
  }

  // ---------------------------------------------- a reload is no new visit
  save(store: Pick<Storage, 'setItem'>, now = Date.now()) {
    if (!this.over)
      try {
        store.setItem(
          KEY,
          JSON.stringify({
            at: now,
            level: NEEDS.map(n => +this.level[n].toFixed(3)),
            more: [this.bladder, this.dry, this.due, this.washed].map(v => +v.toFixed(3)),
          }),
        );
      } catch {
        /* the next visit starts anew */
      }
  }
  load(store: Pick<Storage, 'getItem' | 'removeItem'>, now = Date.now()) {
    try {
      const q = JSON.parse(store.getItem(KEY) ?? 'null');
      store.removeItem(KEY);
      if (
        !q ||
        !(now - q.at >= 0 && now - q.at < KEPT) ||
        !Array.isArray(q.level) ||
        q.level.length !== NEEDS.length ||
        !q.level.every((v: unknown) => typeof v === 'number' && v >= 0 && v <= 1)
      )
        return;
      NEEDS.forEach((n, i) => {
        this.level[n] = q.level[i];
      });
      if (
        Array.isArray(q.more) &&
        q.more.length === 4 &&
        q.more.every((v: unknown) => typeof v === 'number' && v >= 0)
      ) {
        [this.bladder, this.dry, this.due, this.washed] = q.more;
        this.bladder = within(this.bladder);
      }
    } catch {
      /* damaged */
    }
  }
  /** The visit is over: whoever comes back starts anew. */
  end() {
    this.over = true;
  }
}

/** Whoever is dry runs out of breath: hurrying lasts a little, and then it takes a moment until it works again. */
export class Breath {
  private spent = 0;
  private rests = 0;
  /** They pant now. */
  get out() {
    return this.rests > 0;
  }
  /** hurrying: they move and want to be fast. Returns whether they may. */
  tick(dt: number, hurrying: boolean, dry: boolean) {
    const { hurry, rest } = WOES.hydrated;
    if (!dry) {
      this.spent = this.rests = 0;
      return true;
    }
    if (this.rests > 0) {
      this.rests -= dt;
      return false;
    }
    this.spent = hurrying ? this.spent + dt : Math.max(0, this.spent - dt);
    if (this.spent < hurry) return true;
    this.spent = 0;
    this.rests = rest;
    return false;
  }
}
/** Whoever is hungry does not jump. But if they really try, they do, so a wish to get out of somewhere always works. */
export class Hop {
  private tries: number[] = [];
  may(now: number, hungry: boolean) {
    if (!hungry) return true;
    const { tries, within: long } = WOES.fed;
    this.tries = [...this.tries.filter(t => now - t < long), now];
    if (this.tries.length < tries) return false;
    this.tries = [];
    return true;
  }
}
/** Somewhere between two numbers. */
export const between = ([a, b]: number[], chance = Math.random()) => a + (b - a) * chance;
/** Those of this visitor. */
export const needs = new Needs();

/** Set by woes.ts: this visitor sleeps now. */
export const slumber = { now: false };
