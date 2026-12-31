// The first thing visitors see: choosing who to be, the line outside when the house is full, and the way back after being away.
import type { Job } from '../server/floors';
import type { Round } from '../server/game';
import type { Mown } from '../server/lawn';
import { on } from './house';
import type { Controls } from './engine/controls';
import type { House, Listener } from './engine/together';
import { talk } from './lines';
import { needs } from './needs';
import { presence } from './presence';

export const PEOPLE = ['person-a', 'person-b', 'person-c', 'person-d'];
/** Milliseconds without any input until the page starts anew with nobody chosen, and how long before that it says so. In the shared house the service counts, with the same numbers (IDLE and WARN there). */
const IDLE = 600_000;
const WARN = 60_000;
const TELL = 30_000; // how often the service hears that somebody is there
const NODDED = 'nodded'; // kept for the page that comes next
const $ = (id: string) => document.getElementById(id)!;
const make = <K extends keyof HTMLElementTagNameMap>(tag: K, id: string, text = '') => {
  const e = document.createElement(tag);
  e.id = id;
  e.textContent = text;
  e.hidden = true;
  return e;
};
/** What the 3D side does with the news. */
export type News = Pick<
  Listener,
  | 'house'
  | 'set'
  | 'reset'
  | 'home'
  | 'sit'
  | 'mow'
  | 'lawn'
  | 'strip'
  | 'strips'
  | 'whole'
  | 'game'
  | 'table'
  | 'gone'
  | 'ring'
  | 'wave'
  | 'power'
  | 'lock'
> & {
  refused(): void;
  /** The main breaker works again after so many seconds. */
  wait(seconds: number): void;
  be(who: number): void;
  /** Whether the visitor may become somebody else right now. */
  free(): boolean;
  again(): void;
};

export class Entrance implements Listener {
  who = -1;
  private taken = new Set<number>();
  private place = 0;
  private full = false;
  private loaded = false;
  private over = false;
  private lone = false;
  private wish: ((who: number) => void) | null = null;
  private news: News | null = null;
  private early: House | null = null;
  private late: (() => void) | null = null;
  private cards = make('div', 'people');
  private note = make('p', 'line');
  private still = make('div', 'still');
  private pickme = make('p', 'pick', 'Pick one. They all walk the same.');
  private buttons: HTMLButtonElement[] = [];
  constructor(private controls: () => Controls | null) {
    $('who').prepend(this.note, this.cards);
    $('go').append(this.pickme);
    $('other').onclick = () => this.choose(true);
    this.note.setAttribute('role', 'status');
    this.still.setAttribute('role', 'alert');
    document.body.append(this.still);
    this.cards.setAttribute('role', 'group');
    this.cards.setAttribute('aria-label', 'Who do you want to be?');
    PEOPLE.forEach((id, i) => {
      const b = document.createElement('button');
      const face = new Image();
      const num = document.createElement('span');
      b.setAttribute('aria-label', `Character ${i + 1}`);
      num.textContent = `${i + 1}`;
      face.alt = '';
      face.onload = () => num.remove();
      face.src = `data/people/${id}.webp`;
      face.onerror = () => face.remove();
      b.append(num, face);
      b.onclick = () => this.pick(i);
      this.buttons.push(b);
      this.cards.append(b);
    });
    this.nodded = !!sessionStorage.getItem(NODDED);
    sessionStorage.removeItem(NODDED);
    if (this.nodded)
      this.asleep = new Promise(wake => {
        this.wake = wake;
      });
    presence(() => this.touched());
    setInterval(() => this.watch(), 5000);
  }
  /** This page started by itself, because the visitor before was idle for long. It takes no place until somebody is there. */
  readonly asleep: Promise<void> | null = null;
  private wake: (() => void) | null = null;
  private nodded: boolean;
  private seen = Date.now();
  private told = 0;
  /** Somebody is really there. */
  private touched() {
    this.wake?.();
    this.wake = null;
    const t = (this.seen = Date.now());
    if (this.over || (this.still.hidden && t - this.told < TELL)) return;
    this.told = t;
    this.still.hidden = true;
    this.here();
  }
  /** Without the service, nobody else counts how long nothing happened. */
  private watch() {
    if (!this.lone || this.who < 0 || this.over) return;
    const left = this.seen + IDLE - Date.now();
    if (left <= 0) this.out('idle');
    else if (left <= WARN && this.still.hidden) this.warn(Math.ceil(left / 1000));
  }
  /** The visitor rests: they may become somebody else, if nothing keeps them busy. */
  rest() {
    this.choose(false);
    $('other').hidden = !this.news?.free();
  }
  /** During a visit: the four characters instead of the visitor's own. */
  private choose(on: boolean) {
    const { classList } = $('start');
    const was = classList.contains('choose');
    if (on && !this.news?.free()) {
      this.rest();
      $('enter').focus();
      return;
    }
    classList.toggle('choose', on);
    if (on) this.buttons[this.who]?.focus();
    else if (was && classList.contains('again')) $('enter').focus();
  }
  /** Set by the page once there is a service to talk to. Without it, everyone is free to choose. */
  ask(be: (who: number) => void, here: () => void) {
    this.wish = be;
    this.here = here;
  }
  private here = () => {};
  /** The house is ready to walk in. */
  open(news: News) {
    this.news = news;
    this.loaded = true;
    if (this.early) {
      news.house(this.early);
      this.early = null;
    }
    news.game(this.round);
    for (const [n, told] of this.tables) news.table(n, told);
    if (this.breakers) news.power(this.breakers);
    if (this.shed) news.lock(this.shed);
    for (const [j, all] of this.dust) news.strips(j, all);
    this.dust.clear();
    if (this.who >= 0) news.be(this.who);
    if (this.lone) news.again();
    this.draw();
  } // again: the connection was lost while the house was loading

  private pick(who: number) {
    if (this.taken.has(who)) return;
    const inside = $('start').classList.contains('again');
    if (inside && (who === this.who || !this.news?.free())) {
      this.rest();
      return;
    }
    if (this.wish && !this.lone && !this.nodded) {
      this.wish(who);
      return;
    }
    this.you(who);
  }
  /** The service has a character for this visitor, who stays that one if another is refused. */
  private given = false;
  private draw() {
    if (this.over) return;
    const waiting = this.full;
    this.cards.hidden = waiting;
    this.note.hidden = false;
    $('enter').hidden = waiting || !this.loaded || this.who < 0;
    $('keys').hidden = waiting;
    $('progress').hidden = this.loaded;
    $('tour').hidden = !this.loaded || (!on.chores && !waiting); // without chores, everybody is just looking. It still lets somebody in while the house is full
    $('start').classList.toggle('full', waiting);
    this.pickme.hidden = waiting || !this.loaded || this.who >= 0;
    this.note.textContent = waiting
      ? this.place > 1
        ? `Four people in the house is plenty. You're number\u00a0${this.place} in line, and you'll get in by yourself. No cutting. Can't wait? Look around on your own.`
        : "Four people in the house is plenty. You're next, and you'll get in by yourself. Can't wait? Look around on your own."
      : this.lone
        ? 'Who are you today?'
        : this.nodded
          ? 'You nodded off, so your place went back in line. Who are you?'
          : 'Who are you today?';
    this.buttons.forEach((b, i) => {
      const t = this.taken.has(i);
      b.disabled = t;
      b.title = t ? 'Somebody else is this one right now' : '';
      b.setAttribute('aria-pressed', String(i === this.who));
    });
  }
  private end(text: string) {
    this.over = true;
    this.still.hidden = true;
    document.exitPointerLock?.();
    this.controls()?.hold(true);
    $('start').classList.remove('gone', 'again', 'choose');
    $('start').classList.add('over');
    this.cards.hidden =
      this.pickme.hidden =
      $('keys').hidden =
      $('enter').hidden =
      $('progress').hidden =
      $('tour').hidden =
        true;
    $('start').classList.remove('full');
    this.note.hidden = false;
    this.note.textContent = text;
    const b = document.createElement('button');
    b.textContent = 'Come back in';
    b.onclick = () => {
      needs.end();
      location.reload();
    };
    $('go').append(b);
    b.focus();
  }

  line(place: number) {
    this.nodded = false;
    this.lone = false;
    this.full = true;
    this.place = place;
    this.draw();
  }
  in(taken: number[], who: number) {
    const mine = this.who;
    this.full = this.lone = this.nodded = false;
    this.given = who >= 0;
    this.taken = new Set(taken);
    if (who >= 0) {
      this.who = who;
      if (mine >= 0 && mine !== who && !this.taken.has(mine)) this.wish?.(mine);
    } else if (this.who >= 0) {
      if (this.taken.has(this.who)) this.lose();
      else this.wish?.(this.who);
    }
    this.draw();
  } // after a lost connection, the same character again if it is still free
  isTaken(who: number[]) {
    this.taken = new Set(who);
    this.taken.delete(this.who);
    this.draw();
  }
  you(who: number) {
    this.given = true;
    this.who = who;
    this.taken.delete(who);
    this.news?.be(who);
    this.draw();
    this.choose(false);
    if (this.late) {
      this.late();
      this.late = null;
    }
  }
  /** Somebody took this character while the connection was gone: choose again. */
  private lose() {
    this.who = -1;
    const { classList } = $('start');
    classList.remove('choose');
    if (!this.loaded || (!classList.contains('gone') && !classList.contains('again'))) return;
    $('enter').textContent = 'Come in';
    ($('esc') as HTMLButtonElement).disabled = true;
    talk('in');
    document.exitPointerLock?.();
    const c = this.controls();
    c?.hold(true);
    classList.remove('gone', 'again');
    this.late = () => {
      c?.hold(false);
      $('enter').focus();
    };
  }
  house(h: House) {
    if (this.news) this.news.house(h);
    else this.early = h;
  }
  set(name: string, value: number[]) {
    if (this.news) this.news.set(name, value);
    else if (this.early) this.early.set[name] = value;
  }
  sit(who: number, seat: string) {
    if (this.news) this.news.sit(who, seat);
    else if (this.early) {
      this.early.sit = this.early.sit.filter(s => s[0] !== who);
      if (seat) this.early.sit.push([who, seat]);
    }
  }
  mow(n: number[]) {
    if (this.news) this.news.mow(n);
    else this.early?.cut.push(...n);
  }
  lawn(all: Mown) {
    if (this.news) this.news.lawn(all);
    else if (this.early) Object.assign(this.early, { whole: undefined }, all);
  }
  whole(job: Job | 'lawn', part: number) {
    if (this.news) {
      this.news.whole(job, part);
      return;
    }
    const all = job === 'lawn' ? this.early : this.dust.get(job);
    if (all) all.whole = [...(all.whole ?? []).filter(w => w[0] !== part), [part, 0]];
  }
  game(round: Round | null) {
    this.round = round;
    this.news?.game(round);
  }
  private round: Round | null = null;
  ring(who: number) {
    this.news?.ring(who);
  }
  wave(who: number) {
    this.news?.wave(who);
  }
  strip(job: Job, n: number[]) {
    if (this.news) this.news.strip(job, n);
    else this.dust.get(job)?.cut.push(...n);
  }
  strips(job: Job, all: Mown) {
    if (this.news) this.news.strips(job, all);
    else this.dust.set(job, all);
  }
  private dust = new Map<Job, Mown>();
  table(name: string, told: any) {
    this.tables.set(name, name === 'chores' ? { ...this.tables.get(name), ...told } : told);
    this.news?.table(name, told);
  }
  private tables = new Map<string, any>();
  gone(who: number) {
    this.taken.delete(who);
    if (this.news) this.news.gone(who);
    else this.sit(who, '');
    this.draw();
  }
  power(state: number[]) {
    this.breakers = state;
    this.news?.power(state);
  }
  private breakers: number[] | null = null;
  lock(told: Parameters<News['lock']>[0]) {
    this.shed = told;
    this.news?.lock(told);
  }
  private shed: Parameters<News['lock']>[0] | null = null;
  reset(r: Parameters<Listener['reset']>[0]) {
    if (this.news) this.news.reset(r);
    else if (this.early) this.early.set = r.set;
  }
  home(names: string[]) {
    if (this.news) this.news.home(names);
    else for (const n of names) delete this.early?.set[n];
  }
  refused(what: string, seconds = 0) {
    if (what === 'reset') {
      this.news?.wait(seconds);
      return;
    }
    if (what === 'sit') this.news?.refused();
    else if (!this.given) this.lose();
    this.draw();
  }
  warn(seconds: number) {
    this.still.textContent = `Did you nod off? Move or press a key within ${seconds} seconds to keep your place.`;
    this.still.hidden = false;
  }
  out(why: string) {
    if (why === 'idle' && navigator.onLine) {
      // back to the first screen, with nobody chosen
      this.over = true;
      needs.end();
      sessionStorage.setItem(NODDED, '1');
      location.reload();
      return;
    }
    this.end(
      why === 'idle'
        ? 'You nodded off, so your place went to the next visitor.'
        : why === 'elsewhere'
          ? 'The house is open in another tab.'
          : 'The house is very busy right now. Please try again a little later.',
    );
  }
  /** Only wants to look around: alone, and without one of the four places, so this works when the house is full, too. Returns whether the house was as the others left it. */
  look() {
    const was = this.given;
    this.alone();
    this.you(Math.max(0, this.who));
    return was;
  }
  alone() {
    this.full = this.nodded = false;
    this.lone = true;
    this.taken.clear();
    this.news?.again();
    this.draw();
  }
}
