// Talks to the small service that lets visitors see each other (web/server). Without it, everything works the same, only alone.

import { isJob, type Job } from '../../server/floors';
import type { Mown } from '../../server/lawn';
import type { Round } from '../../server/game';
import type { LockTold } from '../../server/lock';

/** What the others see of a visitor, in the axes of the house. pose: see POSES. held: see HELD. eye: height of the eyes above the feet, which matters while they sit or lie. */
export interface Pose {
  x: number;
  y: number;
  z: number;
  yaw: number;
  pitch: number;
  ahead: number;
  side: number;
  pose: number;
  eye: number;
  held: number;
  using: boolean;
  /** The way a hiding body points, as a yaw. */
  way?: number;
  /** How icky they are, the only thing anybody is told about somebody's needs: 0 to 3, and 4 more while their hands are clean. */
  dirt?: number;
}
export const POSES = [
    'stand',
    'chair',
    'drive',
    'lie',
    'swing',
    'jump',
    'climb',
    'tummy',
    'supine',
    'side',
    'ball',
    'wall',
    'peek',
    'count',
    'tree',
  ] as const,
  HELD = [
    '',
    'drink',
    'remote',
    'dart',
    'glass',
    'pack',
    'tray',
    'burger',
    'smore',
    'skewer',
    'bottle',
    'tool',
    'patty',
    'ladder',
    'bag',
    'vacuum',
    'washer',
    'can',
    'tin',
    'plate',
    'bowl',
    'tumbler',
    'pan',
    'load',
    'linen',
    'thing',
    'book',
    'armful',
    'soft',
    'lying',
    'box',
    'carton',
    'spoon',
    'wrench',
    'brush',
    'pail',
    'trowel',
    'ball',
    'ring',
    'basket',
    'bin',
    'scraper',
    'broom',
    'bulb',
    'oil',
    'crate',
    'mug',
    'bucket',
    'propane',
    'apple',
    'banana',
    'cushions',
    'mail',
    'toast',
    'pizza',
    'nibbles',
    'popsicle',
    'nozzle',
  ] as const;
export interface House extends Mown {
  set: Record<string, number[]>;
  sit: [number, string][];
  at: number[][];
}
/** What the page does with the news. */
export interface Listener {
  line(place: number): void;
  in(taken: number[], who: number): void;
  isTaken(who: number[]): void;
  you(who: number): void;
  house(h: House): void;
  set(name: string, value: number[]): void;
  /** The main breaker was used: everything goes home except what is in set. */
  reset(r: { by: number; dark: number; set: Record<string, number[]> }): void;
  /** Things that went home by themselves. */
  home(names: string[]): void;
  sit(who: number, seat: string): void;
  /** Somebody rang the doorbell, or waves. */
  ring(who: number): void;
  wave(who: number): void;
  refused(what: string, seconds?: number): void;
  /** How the breakers stand, and the lock on the shed. */
  power(state: number[]): void;
  lock(told: LockTold): void;
  mow(strokes: number[]): void;
  lawn(all: Mown): void;
  /** Floors that were vacuumed, and the driveway: more of it, or all of it. */
  strip(job: Job, more: number[]): void;
  strips(job: Job, all: Mown): void;
  /** Somebody finished a part, so what they missed fades away. */
  whole(job: Job | 'lawn', part: number): void;
  /** Hide and seek. */
  game(round: Round | null): void;
  /** A game somewhere in the house, by name: how it stands. */
  table(name: string, told: any): void;
  gone(who: number): void;
  warn(seconds: number): void;
  out(why: string): void;
  alone(): void;
}

/** The games in web/server that work like web/server/play.ts. */
const TABLES = [
  'chess',
  'corn',
  'rps',
  'race',
  'mile',
  'steeple',
  'rails',
  'letters',
  'chores',
  'scores',
  'round',
  'book',
];
const EVERY = 0.1;
const LATE = 0.16;
const KEEP = 25; // seconds between two messages, how far behind the others are shown, and between two signs of life
const turnTo = (a: number, b: number, k: number) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * k;
const pack = (p: Pose) => [
  Math.round(p.x * 100),
  Math.round(p.y * 100),
  Math.round(p.z * 100),
  Math.round(p.yaw * 500),
  Math.round(p.pitch * 100),
  Math.round(p.ahead * 20),
  Math.round(p.side * 20),
  p.pose,
  Math.round(p.eye * 50),
  p.held,
  +p.using + 2 * (p.dirt ?? 0),
  ...(p.way === undefined ? [] : [Math.round(p.way * 500)]),
];
const unpack = (n: number[]): Pose => ({
  x: n[0] / 100,
  y: n[1] / 100,
  z: n[2] / 100,
  yaw: n[3] / 500,
  pitch: n[4] / 100,
  ahead: n[5] / 20,
  side: n[6] / 20,
  pose: n[7],
  eye: n[8] / 50,
  held: n[9],
  using: !!(n[10] & 1),
  dirt: (n[10] >> 1) & 7,
  way: n[11] === undefined ? undefined : n[11] / 500,
});

/** Another visitor: a few of their last positions, and the smooth way between them. */
export class Other {
  seat = '';
  private heard: { t: number; p: Pose }[] = [];
  constructor(readonly who: number) {}
  hear(n: number[], t: number) {
    this.heard.push({ t, p: unpack(n) });
    if (this.heard.length > 12) this.heard.shift();
  }
  /** Where they are now, or null if nothing was heard yet. */
  now(t: number): Pose | null {
    const h = this.heard;
    const at = t - LATE;
    if (!h.length) return null;
    let i = h.length - 1;
    while (i > 0 && h[i].t > at) i--;
    const a = h[i];
    const b = h[i + 1];
    if (!b || b.t <= at) return b?.p ?? (h.length - 1 === i && at - a.t > 0.4 ? { ...a.p, ahead: 0, side: 0 } : a.p);
    if (at <= a.t) return a.p;
    // Messages come only while something changes. After a pause the first step must not start in slow motion long ago.
    const from = Math.max(a.t, b.t - EVERY * 1.6);
    const k = Math.min(1, Math.max(0, (at - from) / (b.t - from)));
    const p = a.p;
    const q = b.p;
    const mix = (u: number, v: number) => u + (v - u) * k;
    if (Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z) > 3) return k < 0.5 ? p : q; // a jump through the room menu
    return {
      x: mix(p.x, q.x),
      y: mix(p.y, q.y),
      z: mix(p.z, q.z),
      yaw: turnTo(p.yaw, q.yaw, k),
      pitch: mix(p.pitch, q.pitch),
      ahead: mix(p.ahead, q.ahead),
      side: mix(p.side, q.side),
      pose: k < 0.5 ? p.pose : q.pose,
      eye: mix(p.eye, q.eye),
      held: q.held,
      using: q.using,
      dirt: q.dirt,
      way: p.way === undefined || q.way === undefined ? q.way : turnTo(p.way, q.way, k),
    };
  }
}

export class Together {
  readonly others = new Map<number, Other>();
  /** Seats somebody sits on. */
  readonly seats = new Map<string, number>();
  who = -1;
  on = false;
  private link: WebSocket | null = null;
  private since = 0;
  private quiet = 0;
  private last = '';
  private tries = 0;
  private ended = false;
  private strokes: number[] = [];
  private strips = new Map<Job, number[]>();
  private news = new Map<string, number[]>();

  /** Set by voice.ts: who can talk, and what sets up the connections for it. */
  talk: (kind: 'you' | 'voices' | 'call' | 'relay', a: any, b?: any) => void = () => {};

  constructor(
    private url: string,
    private say: Listener,
    /** Nobody is there yet, so no place is asked for. */
    asleep: Promise<void> | null = null,
  ) {
    if (asleep) void asleep.then(() => this.ended || this.open());
    else this.open();
  }

  /** A random word for this tab. A reload keeps it, and nothing else is stored. */
  private get key() {
    let k = sessionStorage.getItem('visitor');
    if (!k)
      sessionStorage.setItem(
        'visitor',
        (k = [...crypto.getRandomValues(new Uint8Array(18))].map(b => b.toString(36).padStart(2, '0')).join('')),
      );
    return k;
  }
  private open() {
    let link: WebSocket;
    try {
      link = new WebSocket(this.url);
    } catch {
      this.say.alone();
      return;
    }
    this.link = link;
    const late = setTimeout(() => {
      if (!this.on) link.close();
    }, 6000);
    link.onopen = () => {
      this.on = true;
      this.tries = 0;
      link.send(JSON.stringify(['hi', this.key]));
    };
    link.onmessage = e => {
      if (typeof e.data === 'string' && e.data !== '.') this.hear(JSON.parse(e.data));
    };
    link.onclose = () => {
      clearTimeout(late);
      if (this.link !== link) return;
      this.on = false;
      this.others.clear();
      this.seats.clear();
      this.talk('voices', null);
      if (this.ended) return;
      if (this.tries++ < 5) setTimeout(() => this.open(), 700 * 2 ** this.tries * (0.7 + Math.random() * 0.6));
      if (this.tries === 1 || this.tries === 6) this.say.alone(); // goes on alone, and comes back when it can
    };
  }
  private hear(m: any[]) {
    if (this.ended) return;
    const [kind, a, ...rest] = m;
    const t = performance.now() / 1000;
    const { say } = this;
    const other = (who: number) => {
      let o = this.others.get(who);
      if (!o) this.others.set(who, (o = new Other(who)));
      return o;
    };
    if (kind === 'at') other(a).hear(rest, t);
    else if (kind === 'set') say.set(a, rest[0]);
    else if (kind === 'reset') say.reset(a);
    else if (kind === 'home') say.home(a);
    else if (kind === 'mow') say.mow([a, ...rest]);
    else if (kind === 'lawn') say.lawn(a);
    else if (kind === 'strip') {
      if (isJob(a)) say.strip(a, rest);
    } else if (kind === 'strips') {
      if (isJob(a)) say.strips(a, rest[0]);
    } else if (kind === 'whole') {
      if (a === 'lawn' || isJob(a)) say.whole(a, rest[0]);
    } else if (kind === 'sit') {
      this.seated(a, rest[0]);
      say.sit(a, rest[0]);
    } else if (kind === 'game') say.game(a);
    else if (kind === 'ring') say.ring(a);
    else if (kind === 'wave') say.wave(a);
    else if (TABLES.includes(kind)) say.table(kind, a);
    else if (kind === 'line') say.line(a);
    else if (kind === 'in') say.in(a.taken, a.who);
    else if (kind === 'taken') say.isTaken(a);
    else if (kind === 'you') {
      this.who = a;
      this.last = '';
      say.you(a);
      this.talk('you', a);
    } else if (kind === 'house') {
      this.others.clear();
      this.seats.clear();
      for (const [who, ...n] of a.at) other(who).hear(n, t);
      for (const [who, seat] of a.sit) this.seated(who, seat);
      say.house(a);
    } else if (kind === 'gone') {
      this.others.delete(a);
      this.seated(a, '');
      say.gone(a);
    } else if (kind === 'power') say.power(a);
    else if (kind === 'lock') say.lock(a);
    else if (kind === 'no') say.refused(a, rest[0]);
    else if (kind === 'voices' || kind === 'call' || kind === 'relay') this.talk(kind, a, rest[0]);
    else if (kind === 'warn') say.warn(a);
    else if (kind === 'out') {
      this.ended = true;
      say.out(a);
    }
  }
  private seated(who: number, seat: string) {
    for (const [s, w] of this.seats) if (w === who) this.seats.delete(s);
    if (seat) this.seats.set(seat, who);
  }
  private send(m: unknown) {
    if (this.link?.readyState === WebSocket.OPEN) {
      this.link.send(JSON.stringify(m));
      this.quiet = 0;
    }
  }

  be(who: number) {
    this.send(['be', who]);
  }
  /** Something in the house changed by this visitor's hand. Only the newest value counts. */
  set(name: string, value: number[]) {
    this.news.set(
      name,
      value.map(v => Math.round(v * 1000) / 1000),
    );
  }
  sit(seat: string) {
    this.send(['sit', seat]);
  }
  mow(stroke: number[]) {
    this.strokes.push(...stroke);
  }
  strip(job: Job, more: number[]) {
    const all = this.strips.get(job);
    if (all) all.push(...more);
    else this.strips.set(job, [...more]);
  }
  /** All that counts of this part is done. What was done just before is told first. */
  whole(job: Job | 'lawn', part: number) {
    this.finished.push([job, part]);
  }
  private finished: [string, number][] = [];
  ring() {
    this.send(['ring']);
  }
  /** Held the main breaker. Returns whether the service can do it. */
  reset() {
    if (!this.on || this.who < 0) return false;
    this.send(['reset']);
    return true;
  }
  wave() {
    this.send(['wave']);
  }
  /** Wants to play hide and seek, or stops. */
  play(yes: boolean) {
    this.send(['play', +yes]);
  }
  tag(who: number) {
    this.send(['tag', who]);
  }
  /** Something this visitor wants in one of the games in TABLES. */
  ask(name: string, ...what: unknown[]) {
    this.send([name, ...what]);
  }
  /** The visitor did something. */
  here() {
    this.send(['here']);
  }
  leave() {
    this.ended = true;
    this.on = false;
    this.others.clear();
    this.seats.clear();
    this.link?.close();
  }

  /** Call every frame. Sends only what changed, ten times a second at most. */
  update(dt: number, me: Pose) {
    if (!this.on || this.who < 0) return;
    this.since += dt;
    this.quiet += dt;
    if (this.since < EVERY) return;
    this.since = 0;
    for (const [n, v] of this.news) this.send(['set', n, v]);
    this.news.clear();
    if (this.strokes.length) {
      this.send(['mow', ...this.strokes.splice(0, 60)]);
    }
    for (const [job, all] of this.strips) {
      this.send(['strip', job, ...all.splice(0, 60)]);
      if (!all.length) this.strips.delete(job);
    }
    if (!this.strokes.length && !this.strips.size) for (const f of this.finished.splice(0)) this.send(['whole', ...f]);
    const n = pack(me);
    const text = n.join();
    if (text !== this.last) {
      this.last = text;
      this.send(['at', ...n]);
    }
    if (this.quiet > KEEP) {
      this.quiet = 0;
      if (this.link?.readyState === WebSocket.OPEN) this.link.send('.');
    }
  }
}
