// The chores as this visitor sees them: how far each one is, what is on the note, and telling everybody when some of it gets done. The rules are in web/server/chores.ts.
import {
  BEGUN,
  called,
  CHORES,
  FINISHED,
  GROUPS,
  Tasks,
  WAITS,
  type Info,
  type State,
  type Told,
} from '../server/chores.ts';
import { LEFT } from '../server/housework.ts';
import { RARE, Rounds, type RoundTold } from '../server/round.ts';
import { needs } from './needs.ts';

const EVERY = 0.1;
const HOLD = 600; // seconds between two messages, and for how long, in milliseconds, news cannot undo what this visitor just did
const MINE = 4000;
const HUSH = 8000;
const ASK = 3; // a chore was finished by this visitor if they did something for it in so many milliseconds. After a visitor came in, nothing counts as finished just now for so long. Seconds between two words to the service that nothing is left
/** One line of the note. share: how much is done, from 0 to 1. */
/** A chore that was finished just now. mine: by this visitor. */
export interface Finished {
  id: string;
  name: string;
  mine: boolean;
}
export interface Line {
  id: string;
  name: string;
  short: string;
  place: string;
  group: Info['group'];
  share: number;
  stage: number;
  here: boolean;
  /** Like 3 of 5, for chores that count. */
  count?: string;
}

export class Chores {
  /** Talks to the service. Null while there is none. */
  link: ((id: string, add: number, set: number[]) => void) | null = null;
  /** For somebody who only wants to look around: everything is done, and nothing they do counts. The others notice nothing. */
  tour = false;
  private tasks: Tasks;
  private unsent = new Map<string, { add: number; set: Map<number, number> }>();
  private busy = new Map<string, number>();
  private since = 0;
  private elsewhere = new Map<string, () => number | null>();
  private own: Rounds;
  private was = new Map<string, boolean>();
  private did = new Map<string, number>();
  private hush = 0;
  private asked = 0;
  private until: number | null = null;
  /** Told about every chore that was finished in this moment, about the last one, and that a round has begun or is over. */
  finished: (c: Finished) => void = () => {};
  party: () => void = () => {};
  /** Tells the service that nothing is left, as this page sees it. Null while there is no service. */
  claim: (() => void) | null = null;
  /** Without the service: grass, dust, or pollen comes back. */
  worn: (id: string) => void = () => {};
  /** Everything comes back right now. */
  back = false;
  readonly all: Info[];
  constructor(all: Info[] = CHORES) {
    this.all = all;
    this.tasks = new Tasks(all);
    this.own = new Rounds({
      usual: Object.keys(this.tasks.all).filter(id => !RARE.includes(id)),
      worn: all.filter(c => !c.keep && c.id !== 'breaker').map(c => c.id),
      done: () => this.done,
      again: id => {
        if (this.tasks.all[id]) this.tasks.all[id].again();
        else this.worn(id);
      },
    });
  }

  /** For a chore that is kept somewhere else, like the lawn: how much of it is done, from 0 to 1, or null as long as that is not known. */
  measure(id: string, share: () => number | null) {
    this.elsewhere.set(id, share);
  }

  /** The room a chore is about this time, if that changes. */
  room: (id: string) => string = () => '';

  /** Part of a chore got done by this visitor: how much more, from 0 to 1. set: its own numbers that changed, as pairs of which one and what it is now. */
  work(id: string, add: number, set: [number, number][] = []) {
    if (this.tour) return;
    const info = this.all.find(c => c.id === id);
    if (!info || !Number.isFinite(add)) return;
    if (add > 0) this.did.set(id, performance.now());
    this.effort(info, add);
    const task = this.tasks.all[id];
    if (!task) return;
    const before = task.state[0];
    if (!task.work(add, set)) return;
    const u = this.unsent.get(id) ?? { add: 0, set: new Map() };
    u.add += task.state[0] - before;
    for (const [i, v] of set) u.set.set(i, v);
    this.unsent.set(id, u);
    this.busy.set(id, performance.now());
  }
  private effort(info: Info, add: number) {
    if (add > 0) needs.effect(info.needs, Math.min(1, add));
  }

  /** News from the service, about all chores or only some. */
  hear(told: Told | null) {
    if (Object.keys(told ?? {}).length > 9) this.quiet(this.was.size ? 0 : HUSH);
    for (const [id, state] of Object.entries(told ?? {})) {
      const task = this.tasks.all[id];
      if (!task) continue;
      if (performance.now() - (this.busy.get(id) ?? -Infinity) < HOLD) {
        this.stale.set(id, state);
        if (state[0] > task.state[0] && !this.unsent.has(id)) task.load([state[0], state[1], ...task.state.slice(2)]);
        continue;
      } // somebody helps
      task.load(state);
      this.stale.delete(id);
    }
  }
  /** The house was reset, and there is no service that would say so. */
  renew() {
    for (const t of Object.values(this.tasks.all)) t.renew();
  }
  /** What the service said while this visitor was at it. It counts as soon as they pause. */
  private stale = new Map<string, State>();
  tick(dt: number) {
    if ((this.since += dt) < EVERY) return;
    const late = this.since;
    this.since = 0;
    this.notice(late);
    for (const [id, u] of this.unsent) this.link?.(id, Math.min(1, Math.max(-1, u.add)), [...u.set].flat());
    this.unsent.clear();
    for (const [id, state] of this.stale)
      if (performance.now() - (this.busy.get(id) ?? -Infinity) >= HOLD) {
        this.tasks.all[id].load(state);
        this.stale.delete(id);
      }
  }

  // ---------------------------------------------- finished ones, and the rounds, see web/server/round.ts
  /** What is finished now was so before: nobody is praised for it. ms: for how long that goes on. */
  private quiet(ms: number) {
    this.was.clear();
    this.hush = Math.max(this.hush, performance.now() + ms);
  }
  /** Whether nothing at all is left to do. The lawn and the floors are measured first. */
  get done() {
    return this.all.every(c => this.state(c.id)?.[1] === FINISHED);
  }
  /** Seconds until all of it starts over, or null while something is left to do. */
  get left() {
    return this.until === null || this.tour ? null : Math.max(0, (this.until - performance.now()) / 1000);
  }
  /** News about the round. */
  turn(told: RoundTold) {
    this.until = told.left === null ? null : performance.now() + told.left * 1000;
    this.back = !!told.back;
    if (told.party && !this.tour) this.party();
  }
  /** The same without the service: all of it starts over, if all is done. */
  hurry() {
    this.own.hurry(performance.now());
  }
  /** The connection is gone. This page goes on by itself, and nothing that changes now is anybody's work. */
  lost() {
    this.claim = null;
    this.link = null;
    this.until = null;
    this.back = false;
    this.quiet(HUSH);
  }
  /** Looks at once whether something was finished. */
  look() {
    this.notice(0);
  }
  private notice(dt: number) {
    if (this.tour) return;
    const t = performance.now();
    const calm = t < this.hush;
    for (const c of this.all) {
      const s = this.state(c.id);
      if (!s) continue;
      const now = s[1] === FINISHED;
      const before = this.was.get(c.id);
      this.was.set(c.id, now);
      if (!now || before !== false) continue;
      const mine = t - (this.did.get(c.id) ?? -Infinity) < MINE;
      if (mine || !calm) this.finished({ id: c.id, name: this.lines().find(l => l.id === c.id)?.name ?? c.name, mine });
    }
    if (this.claim) {
      if (this.until === null && !this.back && (this.asked -= dt) < 0 && this.done) {
        this.asked = ASK;
        this.claim();
      }
      return;
    }
    if (this.until === null && this.done && this.own.finish(t)) this.turn({ ...this.own.told(t), party: true });
    const { turned } = this.own.tick(t, true);
    if (turned) this.turn(this.own.told(t));
  }

  /** How far a chore is: done from 0 to 1, whether it waits, was begun, or is finished, and its own numbers. Null while that is not known. */
  state(id: string): State | null {
    if (this.tour) return [1, FINISHED, ...(this.tasks.all[id]?.state.slice(2) ?? []).map(() => 0)];
    const task = this.tasks.all[id];
    if (task) return task.state;
    const share = this.elsewhere.get(id)?.() ?? null;
    return share === null ? null : [share, share >= 1 ? FINISHED : share > 0 ? BEGUN : WAITS];
  }
  /** All chores, by group. here: whether the visitor is at this place. */
  lines(here: (place: string) => boolean = () => false): Line[] {
    const out = this.all.flatMap(c => {
      const s = this.state(c.id);
      const [name, short] = called(c, s);
      return s
        ? [
            {
              id: c.id,
              name,
              short,
              place: c.place,
              group: c.group,
              share: s[0],
              stage: s[1],
              here: here(c.place),
              ...(c.enough && {
                count: `${Math.min(c.enough, s.slice(2).filter(v => v <= LEFT).length)} of ${c.enough}`,
              }),
            },
          ]
        : [];
    });
    return GROUPS.flatMap(g => out.filter(l => l.group === g));
  }
}
/** What is still to do, the most worthwhile first: half-finished jobs and what is close by, then what needs it most. */
export function worthwhile(lines: Line[]) {
  const rank = (l: Line) => +(l.stage === BEGUN) + +l.here;
  return lines.filter(l => l.stage !== FINISHED).sort((a, b) => rank(b) - rank(a) || a.share - b.share);
}
/** Those of the house. */
export const chores = new Chores();
