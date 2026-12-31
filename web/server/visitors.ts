// Who is in the house. At most four people, each a different character, and a line outside for everyone else.
// This file knows the rules and nothing about Cloudflare, so that it can be tested by itself. worker.ts connects it.
//
// Messages are JSON lists. From a visitor:
//   ["hi", key]            key: a random word the browser keeps until its tab closes, so that a reload comes back to the same place
//   ["be", who]            wants to be this character, 0 to 3. Also during a visit: a round of hide and seek goes on without them
//   ["at", ...numbers]     where they are and what they do, see web/src/engine/together.ts. Passed on as it is
//   ["set", name, value]   a door, a thing that lies somewhere else, or where the mower stands. The last word counts, and it stays so, see left.ts
//   ["reset"]              held the main breaker: everything goes home, at most every ten minutes. Not what somebody holds, rides, or plays. Chores start over only if all are done, and then without the ten minutes
//   ["sit", seat or ""]    takes a seat, or gets up
//   ["mow", ...numbers]    more grass was cut
//   ["strip", job, ...numbers]   more of a floor was vacuumed, or of the driveway washed, see floors.ts. The numbers are those of "mow"
//   ["whole", job, part]   all that counts of the lawn, a floor, the driveway, or the deck is done, so what was missed there is done too. The lawn has a second part: the mower is back in the shed
//   ["here"]               somebody really touched a key, the mouse, or the screen. Said twice a minute at most. Only this keeps a place, not what a page says by itself
//   ["ring"]               rings the doorbell. Only beside it, and not all the time
//   ["wave"]               waves, which everybody sees
//   ["play", 1 or 0]       hide and seek: wants to play, or stops, see game.ts
//   ["tag", who]           the seeker found this character
//   ["chore", id, add, [n, value, ...]]   did some more of a chore, see chores.ts
//   ["round"]              nothing is left to do, as this page sees it, see round.ts
//   ["power", n]           moved a breaker in the basement, see power.ts
//   ["unlock", [a, b, c]]  turned the wheels of the lock on the shed to these numbers, see lock.ts
//   ["mile", what, ...]    works on the walker in the craft room, or did a whole mile there, see mile.ts
//   ["scores", what, ...]  the lists of the best on the PCs, see scores.ts
//   ["voice", does, page]  takes part in talking, see voice.ts. The voices themselves go from browser to browser
//   ["call", who, what]    introduces their browser to that of another visitor. Passed on as it is, only between two characters who take part
//   ["relay"]              asks for access to the relay for voices, see relay.ts
//   ["book", "sign", name] writes a name into the log book in the shed, see logbook.ts
//   ["chess", what, ...]   something at the chess board, see table.ts. Other games work the same way, see `plays`, such as ["steeple", what, ...] for the tile game, ["rails", what, ...] for the train game, which shares the dining table with it, and ["letters", what, ...] for the card game
// To a visitor:
//   ["line", place]        waiting outside, 1 is next
//   ["in", { taken, who }] let in. who: their character from before a reload, or -1
//   ["taken", [who, ...]]  characters that somebody is
//   ["you", who]           they are this character now, followed by the state of the house in ["house", { set, sit, cut, old, at }]
//   ["lawn", { cut, old }]  all of the cut grass again, because it has grown a little, see lawn.ts
//   ["strips", job, { cut, old }]  all that was vacuumed or washed: for somebody who comes in, and again when some of it has worn off
//   ["chores", { id: state }]  how far the chores are: all of them for somebody who comes in, later those that changed
//   ["round", { left, back, party }]   when all chores start over, once all are done
//   ["at", who, ...], ["set", ...], ["sit", who, seat], ["mow", ...], ["strip", job, ...], ["whole", job, part], ["ring", who], ["wave", who], ["gone", who]
//   ["power", [how each breaker stands]]
//   ["lock", { code, place, open }]
//   ["no", "be" | "sit"]   somebody else was faster. Whoever was a character stays the same one
//   ["no", "reset", seconds]   the breaker was used just before
//   ["reset", { by, dark, set }]   everything goes home except what is in set. Dark for so many milliseconds. by: whose hand it was. The games follow by themselves
//   ["home", [name, ...]]   these things went home by themselves, because nobody touched them for long
//   ["game", round]        hide and seek, as in Round in game.ts, or null when it is over
//   ["scores", { lists, mine }]   the lists that changed, see scores.ts
//   ["book", { last, may, now, mine, why }]   the log book: how many pages it has, and whether this visitor may sign
//   ["chess", state]       how the game on the board stands, as in ChessTold in table.ts
//   ["voices", [[who, does, page, visit], ...]]   who takes part in talking. null instead of the list: there are no voices, because the relay has no keys
//   ["call", who, what]    from the browser of another visitor
//   ["relay", { servers, seconds }]   access to the relay. servers: null if there is none
//   ["warn", seconds]      about to lose their place, because nothing happened for a while
//   ["out", "idle" | "elsewhere" | "wrong"]

import { Condition } from './condition.ts';
import { CHORES, type Info, Tasks } from './chores.ts';
import { AREAS, isJob, JOBS, strips } from './floors.ts';
import { Lawn, PARKED } from './lawn.ts';
import { type BookTold, dayOf, earned, LogBook } from './logbook.ts';
import { DARK, Left } from './left.ts';
import { Game, type SavedGame } from './game.ts';
import type { Around, Play } from './play.ts';
import { RARE, type RoundTold, Rounds } from './round.ts';
import { Corn } from './corn.ts';
import { LettersTable } from './letters-table.ts';
import { Miles } from './mile.ts';
import { Races } from './race.ts';
import { RailsTable } from './rails-table.ts';
import { Signs } from './signs.ts';
import { SteepleTable } from './steeple-table.ts';
import { Table } from './table.ts';
import { inShed, Lock, nearLock } from './lock.ts';
import { nearPanel, Power } from './power.ts';
import { Scores, type Playing } from './scores.ts';
import { type Asked, LONGEST, may, talks, type Voice, voice, type Voiced } from './voice.ts';

export const PLACES = 4,
  AWAY = 20_000,
  IDLE = 600_000,
  WARN = 60_000,
  WAITING = 200;
const RATE = 40;
const BELL = 1400;
const BESIDE = 400;
const WAVE = 1500;
const LOOK = 20_000; // of messages a second, between two rings of the doorbell, and centimeters from the front door to whoever rings. WAVE: between two waves of one visitor. LOOK: between two looks for tools that lie around alone

/** How a visitor rides the mower and climbs, as in POSES in web/src/engine/together.ts. */
const DRIVES = 2;
const CLIMBS = 6;
/** What a thing says when it stands on the tray or rides on the mower (carry.ts), and the tray in the hand of a visitor, as in HELD in together.ts. */
const ON_TRAY = 5;
const RIDES = 3;
const TRAY = 6;

export interface Link {
  send(text: string): void;
  close(reason: string): void;
}
interface Person {
  key: string;
  who: number;
  link: Link | null;
  seen: number;
  lost: number;
  warned: boolean;
  at: number[] | null;
  seat: string;
  count: number;
  second: number;
  playing?: Playing;
  voice?: Voice;
  asked?: Asked;
  /** Their name at the relay, to end it. */
  relay?: string;
  /** Meters of lawn they mowed since it was last finished. */
  mown?: number;
  /** They may sign the log book, for this day. */
  pen?: number;
}
/** What has to be remembered while the service sleeps. When the last visitor leaves, only the state of the house remains in it, without any of them, until everything goes home. */
export interface Saved {
  inside: {
    key: string;
    who: number;
    seen: number;
    lost: number;
    at: number[] | null;
    seat: string;
    playing?: Playing;
    voice?: Voice;
    asked?: Asked;
    relay?: string;
    mown?: number;
    pen?: number;
  }[];
  line: { key: string; lost: number }[];
  set: [string, number[], number?][];
  since?: number;
  last?: number;
  game?: SavedGame | null;
  plays?: Record<string, unknown>;
}

/** Games that share a table. Only one of them lies there: whoever takes another one out packs up the first, if nobody else is playing it. */
const SHARED = [['steeple', 'rails', 'letters']];

const numbers = (v: unknown, most: number): v is number[] =>
  Array.isArray(v) &&
  v.length <= most &&
  v.every(n => typeof n === 'number' && Number.isFinite(n) && Math.abs(n) < 1e5);
const word = (v: unknown): v is string => typeof v === 'string' && v.length <= 80;

export class Visitors {
  private inside: Person[] = [];
  private line: Person[] = [];
  private left = new Left();
  private lawn = new Lawn();
  private strips = strips();
  private chores: Tasks;
  private power: Power;
  private lock: Lock;
  private scores = new Scores();
  private rounds: Rounds;
  /** What stays when everybody has left: the cut grass, the clean floors, and how far the chores are. */
  readonly condition: Condition;
  /** The log book in the shed. It stays forever, so it is no part of the condition. */
  readonly book = new LogBook();
  /** Something changed that must survive sleep, and is written down at once: who is here, and what they may do. loose: everything else, which can wait a minute, see keeper.ts. */
  dirty = false;
  loose = false;

  private now: () => number;
  private game: Game;
  private rung = -Infinity;
  private looked = -Infinity;
  private waved = new Map<number, number>();
  /** The games somewhere in the house, by the name their messages have. */
  private plays: Record<string, Play> = {
    chess: new Table(),
    corn: new Corn(),
    rps: new Signs(),
    race: new Races(),
    mile: new Miles(),
    steeple: new SteepleTable(),
    rails: new RailsTable(),
    letters: new LettersTable(),
  };
  constructor(now: () => number = Date.now, chance: () => number = Math.random, chores: Info[] = CHORES) {
    this.now = now;
    this.chance = chance;
    this.game = new Game(chance);
    this.power = new Power(chance);
    this.lock = new Lock(chance, () => this.shedded);
    this.chores = new Tasks(chores);
    this.rounds = new Rounds(
      {
        usual: Object.keys(this.chores.all).filter(id => !RARE.includes(id)),
        worn: ['lawn', ...JOBS],
        done: () => this.chores.done && this.power.tripped < 0,
        again: (id, parts) => this.comes(id, parts),
      },
      chance,
    );
    this.condition = new Condition(
      {
        power: this.power,
        lock: this.lock,
        lawn: this.lawn,
        ...this.strips,
        ...this.chores.all,
        round: this.rounds,
        scores: this.scores,
      },
      now,
    );
  }

  // ------------------------------------------------ voices

  /** Whether there are voices at all. Set by worker.ts, which knows if the relay has its keys. Without them pages show nothing about voices and never ask for a microphone. */
  speaking = false;
  /** Set by worker.ts: gets access to the relay for somebody, and ends it. */
  wants: ((link: Link, key: string) => void) | null = null;
  ends: ((user: string) => void) | null = null;
  private chance: () => number;
  private get told(): Voiced[] | null {
    return this.speaking ? this.voices : null;
  }
  private get voices(): Voiced[] {
    return this.inside.flatMap(p =>
      p.who >= 0 && p.voice?.does ? [[p.who, p.voice.does, p.voice.page, p.voice.visit]] : [],
    );
  }
  /** Somebody got access. Only the newest counts, and none for somebody who has left meanwhile. */
  relayed(key: string, user: string) {
    const p = this.inside.find(q => q.key === key);
    if (!p?.voice?.does) {
      this.ends?.(user);
      return false;
    }
    this.unrelay(p);
    p.relay = user;
    this.dirty = true;
    return true;
  }
  private unrelay(p: Person) {
    if (p.relay) this.ends?.(p.relay);
    p.relay = undefined;
  }

  // ------------------------------------------------ coming and going

  /** The first message of a connection. Returns false if it makes no sense. */
  hello(link: Link, key: unknown) {
    if (typeof key !== 'string' || !/^[\w-]{16,64}$/.test(key)) {
      link.send('["out","wrong"]');
      link.close('wrong');
      return false;
    }
    const known = [...this.inside, ...this.line].find(p => p.key === key);
    const t = this.now();
    if (!this.inside.length && this.left.woken(t)) this.fresh();
    if (known) {
      // back after a reload, or the same tab twice
      if (known.link && known.link !== link) {
        known.link.send('["out","elsewhere"]');
        known.link.close('elsewhere');
      }
      known.link = link;
      known.lost = 0;
      known.warned = false; // coming back is no sign of life, because a page does that by itself
      this.dirty = true;
      if (known.seat) {
        known.seat = '';
        this.tell(['sit', known.who, ''], known);
      } // a page that was loaded anew stands. One that still sits says so again
      if (this.inside.includes(known)) this.welcome(known);
      else this.count();
      return true;
    }
    if (this.line.length >= WAITING) {
      link.send('["out","full"]');
      link.close('full');
      return false;
    }
    this.line.push({ key, who: -1, link, seen: t, lost: 0, warned: false, at: null, seat: '', count: 0, second: 0 });
    this.dirty = true;
    this.fill();
    return true;
  }
  /** After sleep: the connection is still there, only the memory is gone. */
  again(link: Link, key: string) {
    const p = this.find(key);
    if (p) p.link = link;
    return !!p;
  }
  /** A connection ended. The place is kept for a moment, because it may be a reload. */
  lost(link: Link) {
    const p = this.of(link);
    if (p) {
      p.link = null;
      p.lost = this.now();
      this.dirty = true;
    }
  }

  private find(key: string) {
    return [...this.inside, ...this.line].find(p => p.key === key);
  }
  private of(link: Link) {
    return [...this.inside, ...this.line].find(p => p.link === link);
  }
  private tell(message: unknown, but?: Person) {
    const text = JSON.stringify(message);
    for (const p of this.inside) if (p !== but && p.link) p.link.send(text);
  }
  private get taken() {
    return this.inside.filter(p => p.who >= 0).map(p => p.who);
  }
  private welcome(p: Person) {
    p.link?.send(JSON.stringify(['in', { taken: this.taken.filter(w => w !== p.who), who: p.who }]));
    if (p.who >= 0) this.show(p);
  }
  private show(p: Person) {
    p.link?.send(JSON.stringify(['you', p.who]));
    const others = this.inside.filter(q => q !== p && q.who >= 0);
    this.homeward(true);
    this.grow();
    p.link?.send(
      JSON.stringify([
        'house',
        {
          set: this.left.all,
          sit: others.filter(q => q.seat).map(q => [q.who, q.seat]),
          ...this.lawn.show(),
          at: others.filter(q => q.at).map(q => [q.who, ...q.at!]),
        },
      ]),
    );
    for (const j of JOBS) p.link?.send(JSON.stringify(['strips', j, this.strips[j].show()]));
    if (this.chores.any) p.link?.send(JSON.stringify(['chores', this.chores.show()]));
    p.link?.send(JSON.stringify(['round', this.rounds.told(this.now())]));
    p.link?.send(JSON.stringify(['power', this.power.told()]));
    p.link?.send(JSON.stringify(['lock', this.lock.told()]));
    p.link?.send(JSON.stringify(['scores', this.scores.told()]));
    p.link?.send(JSON.stringify(['book', { last: this.book.last, may: p.pen !== undefined } satisfies BookTold]));
    p.link?.send(JSON.stringify(['voices', this.told]));
    p.link?.send(JSON.stringify(['game', this.game.told(this.now())]));
    for (const [name, q] of Object.entries(this.plays)) p.link?.send(JSON.stringify(this.said(name, q, p)));
  }
  /** How a game stands, for one visitor. What only they may know is added for them alone. */
  private said(name: string, q: Play, p: Person) {
    const told = q.told(this.now());
    return [name, q.secret && told ? { ...told, mine: q.secret(p.who) } : told];
  }
  private spread(name: string) {
    const q = this.plays[name];
    if (!q.secret) this.tell([name, q.told(this.now())]);
    else for (const p of this.inside) p.link?.send(JSON.stringify(this.said(name, q, p)));
  }
  private news(name: string, changed: boolean) {
    if (changed) {
      this.loose = true;
      this.spread(name);
    }
  }
  /** The same for all of them. */
  private every(act: (p: Play) => boolean) {
    for (const [name, p] of Object.entries(this.plays)) this.news(name, act(p));
  }
  private get around(): Around {
    return { here: this.taken, at: who => this.inside.find(q => q.who === who)?.at ?? null };
  }
  private round(changed: boolean) {
    if (changed) {
      this.loose = true;
      this.tell(['game', this.game.told(this.now())]);
    }
  }
  /** Tells everyone in the line which place they have. */
  private count() {
    this.line.forEach((p, i) => p.link?.send(JSON.stringify(['line', i + 1])));
  }
  private fill() {
    while (this.inside.length < PLACES) {
      const i = this.line.findIndex(p => p.link);
      if (i < 0) break;
      const [p] = this.line.splice(i, 1);
      p.seen = this.now();
      this.inside.push(p);
      this.dirty = true;
      this.welcome(p);
    }
    this.count();
  }
  private remove(p: Person, why?: string) {
    if (why && p.link) {
      p.link.send(JSON.stringify(['out', why]));
      p.link.close(why);
    }
    p.link = null;
    this.dirty = true;
    this.unrelay(p);
    const was = this.inside.includes(p);
    this.inside = this.inside.filter(q => q !== p);
    this.line = this.line.filter(q => q !== p);
    if (!was) {
      this.count();
      return;
    }
    if (p.who >= 0) {
      this.round(this.game.leave(p.who, this.now()));
      this.every(q => q.leave(p.who, this.now()));
      this.tell(['gone', p.who]);
      this.tell(['taken', this.taken]);
      if (p.voice?.does) this.tell(['voices', this.told]);
    }
    if (!this.inside.length) {
      const t = this.now();
      this.left.empty(t);
      for (const q of Object.values(this.plays)) q.rest(t);
    }
    this.fill(); // for the next one, everything is as this one left it. fill() lets in whoever waits
    if (this.inside.length) this.left.woken(this.now());
  }

  // ------------------------------------------------ what visitors say

  hear(link: Link, text: string) {
    const p = this.of(link);
    if (!p || text.length > (text.startsWith('["call"') ? LONGEST : 4000)) return;
    const t = this.now();
    const second = Math.floor(t / 1000);
    if (p.second !== second) {
      p.second = second;
      p.count = 0;
    }
    if (++p.count > RATE) return;
    let m: unknown;
    try {
      m = JSON.parse(text);
    } catch {
      return;
    }
    if (!Array.isArray(m) || !this.inside.includes(p)) return;
    const [kind, ...rest] = m;
    this.grow();
    if (kind === 'here' || kind === 'be') {
      p.seen = t;
      p.warned = false;
      this.loose = true;
    }
    if (kind === 'be') {
      const who = rest[0];
      if (!Number.isInteger(who) || who < 0 || who >= PLACES) return;
      if (this.inside.some(q => q !== p && q.who === who)) {
        link.send('["no","be"]');
        link.send(JSON.stringify(['taken', this.taken]));
        return;
      }
      const old = p.who;
      p.who = who;
      this.dirty = true;
      if (old >= 0 && old !== who) {
        this.round(this.game.leave(old, t));
        this.every(q => q.leave(old, t));
        this.tell(['gone', old], p);
      }
      this.tell(['taken', this.taken], p);
      if (old >= 0 && old !== who && p.seat) this.tell(['sit', who, p.seat], p);
      this.every(q => q.back(who, p.key, t));
      this.show(p);
      if (p.voice?.does) this.tell(['voices', this.told]);
      return;
    }
    if (p.who < 0) return;
    if (kind === 'at' && numbers(rest, 16)) {
      p.at = rest;
      this.loose = true;
      if (t - this.looked > LOOK) {
        this.looked = t;
        this.homeward(true);
      }
      this.tell(['at', p.who, ...rest], p);
    } else if (kind === 'set' && word(rest[0]) && numbers(rest[1], 8) && this.left.put(rest[0], rest[1], t)) {
      this.loose = true;
      this.tell(['set', rest[0], rest[1]], p);
    } else if (kind === 'sit' && word(rest[0])) {
      const seat = rest[0];
      if (seat && this.inside.some(q => q !== p && q.seat === seat)) {
        link.send('["no","sit"]');
        return;
      }
      p.seat = seat;
      this.loose = true;
      this.tell(['sit', p.who, seat], p);
    } else if (kind === 'mow' && numbers(rest, 60)) {
      const cut = this.lawn.hear(rest);
      p.mown = (p.mown ?? 0) + this.lawn.went;
      this.loose = true;
      if (cut.length) this.tell(['mow', ...cut], p);
    } else if (kind === 'strip' && isJob(rest[0]) && numbers(rest.slice(1), 60)) {
      const done = this.strips[rest[0]].hear(rest.slice(1) as number[]);
      if (done.length) this.tell(['strip', rest[0], ...done], p);
    } else if (kind === 'whole') {
      const [job, part] = rest;
      const on =
        job === 'lawn'
          ? this.lawn
          : isJob(job) && AREAS.some(a => a.job === job && a.label === part) && this.strips[job];
      if (on && on.finish(part as number)) {
        this.tell(['whole', job, part], p);
        if (on === this.lawn && part === PARKED) this.pens(p, t);
      }
    } else if (kind === 'chore') {
      const told = this.chores.hear(rest);
      if (told) this.tell(['chores', told]);
    } // also whoever did it, so that everybody agrees
    else if (kind === 'round') {
      if (this.rounds.finish(t)) {
        this.loose = true;
        this.tell(['round', { ...this.rounds.told(t), party: true } satisfies RoundTold]);
      }
    } else if (kind === 'power') {
      if (nearPanel(p.at) && this.power.flip(rest[0] as number)) this.tell(['power', this.power.told()]);
    } else if (kind === 'unlock') {
      if (nearLock(p.at) && this.lock.try(rest[0])) this.tell(['lock', this.lock.told()]);
    } else if (kind === 'reset') {
      if (nearPanel(p.at)) this.reset(p, t);
    } else if (kind === 'ring') {
      if (!p.at || Math.hypot(p.at[0], p.at[2]) > BESIDE || Math.abs(p.at[1]) > 200 || t - this.rung < BELL) return;
      this.rung = t;
      this.tell(['ring', p.who], p);
    } else if (kind === 'wave') {
      if (!p.at || t - (this.waved.get(p.who) ?? -Infinity) < WAVE) return;
      this.waved.set(p.who, t);
      this.tell(['wave', p.who], p);
    } else if (kind === 'play') this.round(rest[0] ? this.game.join(p.who, this.taken, t) : this.game.leave(p.who, t));
    else if (kind === 'tag' && Number.isInteger(rest[0]))
      this.round(this.game.tag(p.who, rest[0], p.at, this.inside.find(q => q.who === rest[0])?.at ?? null, t));
    else if (kind === 'scores') {
      const { now, mine, all } = this.scores.ask(rest, p.seat, p.playing, t);
      if (now) {
        p.playing = now;
        this.loose = true;
      }
      if (all) this.tell(['scores', all], p);
      if (mine) link.send(JSON.stringify(['scores', { lists: {}, ...all, mine }]));
    } else if (kind === 'voice') {
      const v = this.speaking && voice(rest, p.voice, this.chance);
      if (v) {
        p.voice = v;
        this.dirty = true;
        if (!v.does) this.unrelay(p);
        this.tell(['voices', this.told]);
      }
    } else if (kind === 'call') {
      const q = this.inside.find(q => q !== p && q.who === rest[0]);
      if (q?.link && p.voice && q.voice && talks(p.voice.does, q.voice.does))
        q.link.send(JSON.stringify(['call', p.who, rest[1]]));
    } else if (kind === 'relay') {
      const asked =
        p.voice?.does && this.inside.some(q => q !== p && q.voice && talks(p.voice!.does, q.voice.does))
          ? may(p.asked, t)
          : null;
      if (asked) {
        p.asked = asked;
        this.dirty = true;
        if (this.wants) {
          this.wants(link, p.key);
          return;
        }
      }
      link.send('["relay",{"servers":null,"seconds":0}]');
    } else if (kind === 'book') {
      if (rest[0] === 'sign') this.sign(p, rest[1]);
    } else if (
      typeof kind === 'string' &&
      Object.hasOwn(this.plays, kind) &&
      (rest[0] !== 'up' || this.room(kind, p, t))
    )
      this.news(kind, this.plays[kind].ask(p.who, p.key, rest, t, this.around));
  }

  /** Clears the table for this game. Returns whether there is room now. */
  private room(name: string, p: Person, t: number) {
    const others = SHARED.find(q => q.includes(name))?.filter(q => q !== name) ?? [];
    for (const q of others)
      if (this.plays[q].stays()) this.news(q, this.plays[q].ask(p.who, p.key, ['down'], t, this.around));
    return others.every(q => !this.plays[q].stays());
  }

  // ------------------------------------------------ the log book in the shed

  private booked(p: Person, told: BookTold) {
    p.link?.send(JSON.stringify(['book', told]));
  }
  /** The lawn is done and the mower is home: whoever really mowed may sign. by: who did the last of it. */
  private pens(by: Person, t: number) {
    const all = this.lawn.length;
    for (const p of this.inside) {
      if (p.who >= 0 && earned(p.mown ?? 0, p === by, all)) {
        p.pen = dayOf(t);
        this.booked(p, { may: true, now: true });
      }
      p.mown = 0;
    }
    this.dirty = true;
  }
  /** The grass is long again, so nobody signs for it any more. */
  private dry() {
    if (!this.lawn.finished(1))
      for (const p of this.inside)
        if (p.pen !== undefined) {
          p.pen = undefined;
          this.dirty = true;
          this.booked(p, { may: false });
        }
  }
  private sign(p: Person, text: unknown) {
    if (p.pen === undefined) {
      this.booked(p, { may: false, why: 'not' });
      return;
    }
    const mine = this.book.sign(text, p.pen);
    if (typeof mine === 'string') {
      this.booked(p, { why: mine });
      return;
    }
    p.pen = undefined;
    this.dirty = true;
    this.booked(p, { last: this.book.last, may: false, mine });
    this.tell(['book', { last: this.book.last } satisfies BookTold], p);
  }
  /** The owner takes a line out of the book. The page has to be loaded. */
  erase(page: number, line: number, who: string) {
    const ok = this.book.strike(page, line, who);
    if (ok) this.tell(['book', { last: this.book.last } satisfies BookTold]);
    return ok;
  }

  /** Somebody is in the shed, or rides the mower, which lives there. */
  private get shedded() {
    return this.inside.some(p => p.at && (inShed(p.at) || p.at[7] === DRIVES));
  }

  /** The owner takes a line off a list, see worker.ts. */
  strike(game: string, place: number, who: string) {
    const ok = this.scores.strike(game, place, who);
    if (ok) this.tell(['scores', { lists: { [game]: this.scores.told().lists[game] ?? [] } }]);
    return ok;
  }
  get best() {
    return this.scores.told().lists;
  }

  // ------------------------------------------------ everything goes home

  /** The main breaker. Whoever holds, rides, climbs, or plays something keeps it. Clothes belong to whoever wears them. */
  private reset(p: Person, t: number) {
    const { left } = this;
    const wait = this.rounds.waits ? 0 : left.waits(t);
    if (wait) {
      p.link?.send(JSON.stringify(['no', 'reset', wait]));
      return;
    }
    const here = this.inside.filter(q => q.who >= 0);
    const does = (pose: number) => here.some(q => q.at?.[7] === pose);
    const darts = here.some(q => q.who === left.holder('darts'));
    left.reset(
      t,
      n =>
        here.some(q => q.who === left.holder(n)) ||
        (n.startsWith('wear:') && here.some(q => n === `wear:${q.who}`)) ||
        (n === 'mower' && does(DRIVES)) ||
        (n === 'ladder' && does(CLIMBS)) ||
        n === 'piano' ||
        n === 'ukulele' ||
        (n.startsWith('thing:') &&
          here.some(
            q =>
              (left.all[n][0] === ON_TRAY && q.at?.[9] === TRAY) || (left.all[n][0] === RIDES && q.at?.[7] === DRIVES),
          )) ||
        (darts && n.startsWith('darts')),
    );
    this.dirty = true;
    this.tell(['reset', { by: p.who, dark: DARK, set: left.all }]);
    this.power.start();
    this.fresh(true);
    if (this.rounds.hurry(t)) this.over();
  }
  /** The games as in a fresh house, and what the chores want to do about it. gently: not those that somebody plays. */
  private fresh(gently = false) {
    this.dirty = true;
    for (const [name, q] of Object.entries(this.plays))
      if (!gently || !q.playing()) {
        q.load(null);
        this.spread(name);
      }
    this.condition.renew();
    this.tell(['power', this.power.told()]);
    this.tell(['lock', this.lock.told()]);
    if (this.chores.any) this.tell(['chores', this.chores.show()]);
  }

  // ------------------------------------------------ time

  /** What waits for a room without people: a breaker that trips, and the lock on the shed. */
  private quietly() {
    if (
      this.power.trip(
        this.inside.flatMap(p => (p.at ? [p.at] : [])),
        !!this.game.due,
      )
    )
      this.tell(['power', this.power.told()]);
    if (this.lock.tick(this.shedded)) this.tell(['lock', this.lock.told()]);
  }
  /** A chore, or a part of it, is to be done again. */
  private comes(id: string, parts: number) {
    if (id === 'breaker') this.power.soon();
    else if (id === 'lawn') this.lawn.wear(parts);
    else if (isJob(id)) this.strips[id].wear(parts);
    else this.chores.all[id]?.again();
  }
  /** A new round of chores, once its time has come. */
  private over() {
    const t = this.now();
    const { again, turned } = this.rounds.tick(
      t,
      this.inside.some(p => p.link),
    );
    if (turned) {
      this.loose = true;
      this.tell(['round', this.rounds.told(t)]);
    }
    for (const id of new Set(again))
      if (id === 'lawn') {
        this.tell(['lawn', this.lawn.show()]);
        this.dry();
      } else if (isJob(id)) this.tell(['strips', id, this.strips[id].show()]);
      else if (id !== 'breaker' && this.chores.all[id]) this.tell(['chores', this.chores.show([id])]);
  }
  /** Tools that lie around alone, and things that did for hours. */
  private homeward(tools = false) {
    const home = this.left.lone(
      this.now(),
      this.inside.flatMap(p => (p.at ? [p.at] : [])),
      tools,
    );
    if (home.length) {
      this.loose = true;
      this.tell(['home', home]);
    }
  }
  /** Real time goes by for the house, too. */
  private grow() {
    const late = this.condition.pass();
    this.over();
    this.quietly();
    if (!late) return;
    this.tell(['lawn', this.lawn.show()]);
    this.dry();
    for (const j of JOBS) this.tell(['strips', j, this.strips[j].show()]);
    if (this.chores.any) this.tell(['chores', this.chores.show()]);
  }
  /** Removes who is gone, and warns who does nothing. */
  tick() {
    this.grow();
    const t = this.now();
    if (!this.inside.length) {
      if (this.left.due !== null && t >= this.left.due) {
        this.left = new Left();
        this.fresh();
      }
    } else this.homeward();
    this.round(this.game.tick(t));
    this.every(q => q.tick(t));
    for (const p of [...this.inside, ...this.line]) {
      if (!p.link && t - p.lost >= AWAY) this.remove(p);
      else if (p.link && this.inside.includes(p)) {
        const still = t - p.seen;
        if (still >= IDLE) this.remove(p, 'idle');
        else if (still >= IDLE - WARN && !p.warned) {
          p.warned = true;
          p.link.send(JSON.stringify(['warn', Math.round((IDLE - still) / 1000)]));
        }
      }
    }
  }
  /** Whether the house is not as it was at the start. */
  private get kept() {
    return (
      this.left.size > 0 || this.condition.away || this.rounds.on || Object.values(this.plays).some(q => q.stays())
    );
  }
  /** When `tick` has something to do next, or null if nobody is here and everything is at home. */
  get due() {
    let first = this.inside.length
      ? Math.min(
          this.game.due ?? Infinity,
          ...Object.values(this.plays).map(q => q.due ?? Infinity),
          this.left.late ?? Infinity,
        )
      : Infinity;
    first = Math.min(first, this.rounds.due ?? Infinity);
    for (const p of [...this.inside, ...this.line]) {
      if (!p.link) first = Math.min(first, p.lost + AWAY);
      else if (this.inside.includes(p)) first = Math.min(first, p.seen + IDLE - (p.warned ? 0 : WARN));
    }
    if (!this.inside.length && this.kept) first = Math.min(first, this.left.due ?? Infinity);
    return first === Infinity ? null : first;
  }

  save(): Saved | null {
    this.dirty = this.loose = false;
    if (!this.inside.length && !this.line.length && !this.kept) return null;
    return {
      inside: this.inside.map(({ key, who, seen, lost, at, seat, playing, voice, asked, relay, mown, pen }) => ({
        key,
        who,
        seen,
        lost,
        at,
        seat,
        playing,
        voice,
        asked,
        relay,
        mown,
        pen,
      })),
      line: this.line.map(({ key, lost }) => ({ key, lost })),
      ...this.left.save(),
      game: this.game.save(),
      plays: Object.fromEntries(Object.entries(this.plays).map(([name, q]) => [name, q.save()])),
    };
  }
  /** Throws if it makes no sense, and then nothing has changed. */
  load(s: Saved) {
    const t = this.now();
    const person = { link: null, warned: false, count: 0, second: 0 };
    const left = Left.from(s, t);
    const inside = s.inside.map(p => ({ ...person, ...p, lost: p.lost || t }));
    const line = s.line.map(p => ({ ...person, who: -1, seen: t, at: null, seat: '', ...p, lost: p.lost || t }));
    this.inside = inside;
    this.line = line;
    this.left = left;
    this.game.load(s.game);
    for (const [name, q] of Object.entries(this.plays)) q.load(s.plays?.[name] ?? null);
  }
}
