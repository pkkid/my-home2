// The ten best of every game on the PCs, and the fastest miles on the walker in the craft room, shared by everybody and kept between visits. Of a visitor it holds only the name they typed and the result: not who or when.
//
// What a visitor can ask for, as ["scores", what, ...]:
//   start, game          begins to play, on the PC where they sit
//   add, game, value, name   a result for the list
// Everybody hears ["scores", { lists: { game: [[name, value], ...] } }], and whoever asked also { mine: { game, place } } with a place from 0, or -1 and why not.
//
// The page works out the result, so somebody who really wants to can send a wrong one. The service looks at what is possible at all: they sit at the right PC, have played long enough
// for it, and do not send all the time. For the rest there is web/tools/scores.mjs, with which the owner takes a line away.
import type { Chore } from './condition.ts';
import { FASTEST } from './mile.ts';
import { name } from './names.ts';
import { placeOf, TEN, type Row } from './ranks.ts';

const GAP = 6000;
const HOUR = 36e5;
const OFTEN = 20; // milliseconds between two results of one visitor, and how many an hour
/** seat: of the PC. less: a time in seconds, the shortest first. least, most: what can be reached. rate: the most points in a second, on average over the whole time, and `head` more for a lucky moment. */
interface Rule {
  seat: string;
  /** The name can be typed after getting up. */
  later?: boolean;
  /** A round can be left and go on later. */
  kept?: boolean;
  less?: boolean;
  least: number;
  most: number;
  rate?: number;
  head?: number;
}
const HOURS = 6 * 3600;
export const RULES: Record<string, Rule> = {
  solitaire: { seat: 'family-office-chair#0', less: true, least: 25, most: HOURS },
  minefield: { seat: 'bedroom-a-gaming-chair#0', less: true, least: 6, most: HOURS },
  mowing: { seat: 'office-chair-front#0', less: true, least: 45, most: HOURS },
  mile: { seat: 'family-elliptical', later: true, less: true, least: FASTEST, most: HOURS },
  path: { seat: 'office-chair-front#0', kept: true, least: 10, most: 2e6, rate: 400, head: 3000 },
  gnomes: { seat: 'office-chair-front#0', kept: true, least: 10, most: 2e6, rate: 400, head: 3000 },
  snake: { seat: 'family-office-chair#0', least: 1, most: 400, rate: 1.6, head: 5 },
  orbital: { seat: 'bedroom-b-gaming-chair#0', least: 50, most: 2e6, rate: 400, head: 1000 },
  snack: { seat: 'bedroom-b-gaming-chair#0', least: 10, most: 2e6, rate: 300, head: 2000 },
  laps: { seat: 'bedroom-b-gaming-chair#0', least: 25, most: 2e6, rate: 60, head: 1500 },
  epoch: { seat: 'bedroom-a-gaming-chair#0', least: 25, most: 5e6, rate: 500, head: 8000 },
};
export type Why = 'name' | 'soon' | 'odd' | 'low';
export interface ScoresTold {
  lists: Record<string, Row[]>;
  mine?: { game: string; place: number; why?: Why };
}
/** What the service remembers of a visitor for this, as long as they are here. game, since: what they play, and from when. first: when they began each game for the first time, because some can be left and finished later. sent: when they sent something. */
export interface Playing {
  game: string;
  since: number;
  first: Record<string, number>;
  sent: number[];
}

export class Scores implements Chore {
  readonly version = 1;
  dirty = false;
  private lists: Record<string, Row[]> = {};
  told(): ScoresTold {
    return { lists: structuredClone(this.lists) };
  }

  /** seat: where they sit. was: what is known about them. Returns what to remember, what they alone hear, and whether everybody has to hear of a list. */
  ask(
    [what, game, value, text]: unknown[],
    seat: string,
    was: Playing | undefined,
    t: number,
  ): { now?: Playing; mine?: ScoresTold['mine']; all?: ScoresTold } {
    if (typeof game !== 'string' || !Object.hasOwn(RULES, game)) return {};
    const rule = RULES[game];
    const sent = (was?.sent ?? []).filter(s => t - s < HOUR);
    if (what === 'start')
      return seat === rule.seat ? { now: { game, since: t, first: { [game]: t, ...was?.first }, sent } } : {};
    if (what !== 'add') return {};
    const no = (why: Why, now?: Playing) => ({ now, mine: { game, place: -1, why } });
    if (
      !was ||
      was.game !== game ||
      (seat !== rule.seat && !rule.later) ||
      typeof value !== 'number' ||
      !Number.isInteger(value) ||
      value < rule.least ||
      value > rule.most
    )
      return no('odd');
    const time = (t - (rule.less || rule.kept ? (was.first[game] ?? was.since) : was.since)) / 1000 + 2;
    if (rule.less ? time < rule.least : value > time * rule.rate! + rule.head!) return no('odd');
    if (sent.length >= OFTEN || (sent.length && t - sent.at(-1)! < GAP)) return no('soon');
    const who = name(text);
    if (!who) return no('name'); // another name can be sent at once
    const now = { ...was, since: t, sent: [...sent, t] };
    const rows = (this.lists[game] ??= []);
    const place = placeOf(rows, value, !!rule.less);
    if (place < 0) return no('low', now);
    rows.splice(place, 0, [who, value]);
    rows.length = Math.min(rows.length, TEN);
    this.dirty = true;
    return { now, mine: { game, place }, all: { lists: { [game]: structuredClone(rows) } } };
  }
  /** The owner takes a line away. place: from 1, and who has to stand there, so that nobody else goes by mistake. */
  strike(game: string, place: number, who: string) {
    const rows = Object.hasOwn(this.lists, game) ? this.lists[game] : null;
    if (!rows || rows[place - 1]?.[0] !== who) return false;
    rows.splice(place - 1, 1);
    if (!rows.length) delete this.lists[game];
    this.dirty = true;
    return true;
  }

  pass() {
    /* a list does not get old */
  }
  save() {
    return Object.keys(this.lists).length ? this.lists : null;
  }
  load(data: unknown) {
    if (!data || typeof data !== 'object' || Array.isArray(data)) return false;
    const all: Record<string, Row[]> = {};
    for (const [game, rows] of Object.entries(data)) {
      const rule = Object.hasOwn(RULES, game) ? RULES[game] : null;
      if (!rule || !Array.isArray(rows)) continue;
      const good = rows
        .filter(
          (r): r is Row =>
            Array.isArray(r) && !!name(r[0]) && Number.isInteger(r[1]) && r[1] >= rule.least && r[1] <= rule.most,
        )
        .map(([n, v]): Row => [n, v])
        .sort((a, b) => (rule.less ? a[1] - b[1] : b[1] - a[1]))
        .slice(0, TEN);
      if (good.length) all[game] = good;
    }
    this.lists = all;
    return true;
  }
}
