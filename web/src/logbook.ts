// The log book in the shed. Whoever mows the lawn is asked for a name when the celebration is over, and everybody can read all pages in the shed. The service keeps the book and decides who
// may sign (web/server/logbook.ts). Its paper is drawn by paper/book.py. It asks for the pages one by one, when somebody looks at them.
import * as THREE from 'three/webgpu';
import { type Entry, LINES, type PageTold } from '../server/pages';
import { LONG } from '../server/ranks';
import type { BookTold } from '../server/logbook';
import { calm, touch, type Taker } from './engine/controls';
import type { Usable, World } from './engine/world';
import { scores } from './scores';
import LEFT from './paper/book-left.webp';
import RIGHT from './paper/book-right.webp';
import './logbook.css';

const ID = 'shed-log-book';
const WIDE = 460;
const HIGH = 650;
const SPINE = 14;
const TURN = 560; // where it lies, the size of a page in its own units, the gap between two pages, and how long one takes to turn, in ms
const REST = 1.2;
const SOON = 6.5; // seconds of quiet before the book opens by itself, and how long after the lawn was done at the earliest
const NO = {
  name: 'Not that one. Try the name your friends use.',
  not: "You didn't mow it. I was watching.",
  later: 'One moment. The ink is still wet.',
};
const INK = ['#2b3350', '#26356b', '#37363c', '#2b3350'];
const $ = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', text = '') => {
  const e = document.createElement(tag);
  e.className = cls;
  e.textContent = text;
  return e;
};
/** Always the same number from 0 to 1 for the same line, so that nobody's writing changes. */
const same = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};
const day = (d: number) =>
  new Date(d * 864e5).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' });

export class LogBook implements Taker {
  /** Talks to the service. Null while there is none. */
  link: ((...m: unknown[]) => void) | null = null;
  /** Just looking: reads, and does not sign. */
  tour = false;
  /** Set by the page. quiet: the celebration is over, so many seconds after the lawn was done, and the visitor does nothing else. taken: the book was opened, or closed. */
  quiet: (since: number) => boolean = () => false;
  taken: (on: boolean) => void = () => {};
  private root = $('div');
  private book = $('div', 'book');
  private bar = $('div', 'turns');
  private where = $('span');
  private known = new Map<number, PageTold>();
  private asked = new Set<number>();
  private last = 0;
  private lost = false;
  private may = false;
  private due = false;
  private since = 0;
  private still = 0;
  private on = false;
  private opened = 0;
  /** The page on the left, or the only one. */
  private at = 0;
  private draft = '';
  private sent = false;
  private fresh: [number, number] | null = null;
  private says = '';
  private moving: Animation[] = [];
  private settle: (() => void) | null = null;

  constructor(private world: World) {
    const { root, book, bar } = this;
    root.id = 'logbook';
    root.hidden = true;
    root.tabIndex = -1;
    root.setAttribute('role', 'dialog');
    root.setAttribute('aria-label', 'The log book');
    const b = (cls: string, text: string, label: string, act: () => void) => {
      const e = $('button', cls, text);
      e.type = 'button';
      e.setAttribute('aria-label', label);
      e.onclick = act;
      return e;
    };
    bar.append(
      b('back', '‹', 'Page back', () => this.turn(-1)),
      this.where,
      b('on', '›', 'Next page', () => this.turn(1)),
      b('shut', 'Close', 'Close the log book', () => this.close()),
    );
    if (!touch)
      [...bar.querySelectorAll('button')].forEach((e, i) => {
        const k = $('kbd', '', 'ADQ'[i]);
        if (i) e.append(k);
        else e.prepend(k);
      });
    root.append(book, bar);
    document.body.append(root);
    for (const [n, p] of [
      ['--left', LEFT],
      ['--right', RIGHT],
    ])
      root.style.setProperty(n, `url("${p}")`);
    let from: { x: number; y: number } | null = null;
    let swiped = false;
    root.addEventListener('pointerdown', e => {
      from = { x: e.clientX, y: e.clientY };
      swiped = false;
    });
    root.addEventListener('pointerup', e => {
      if (!from) return;
      const dx = e.clientX - from.x;
      const dy = e.clientY - from.y;
      from = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > 1.5 * Math.abs(dy)) {
        swiped = true;
        this.turn(dx < 0 ? 1 : -1);
      }
    });
    root.addEventListener('click', e => {
      if (swiped || performance.now() - this.opened < 400 || (e.target as Element).closest('button, input, form'))
        return;
      if (!(e.target as Element).closest('.page, .turns')) {
        this.close();
        return;
      } // the finger that opened it is still coming up
      const page = (e.target as Element).closest<HTMLElement>('.page');
      const line = page?.querySelector('input');
      if (line) line.focus({ preventScroll: true });
      else if (page) {
        const r = book.getBoundingClientRect();
        this.turn(e.clientX < r.left + r.width * (this.two ? 0.5 : 0.35) ? -1 : 1);
      }
    });
    addEventListener('resize', () => this.fit());
    visualViewport?.addEventListener('resize', () => this.lift());
    world.offers.push((_, at) => this.offer(at));
  }

  // ---------------------------------------------- what the service says
  hear(told: BookTold) {
    if (told.last !== undefined && (told.last !== this.last || !told.mine)) {
      this.known.delete(this.last);
      this.known.delete(told.last);
      this.last = Math.max(1, told.last);
    }
    if (told.may !== undefined) this.may = told.may;
    if (told.now) {
      this.due = true;
      this.since = 0;
      this.still = 0;
    }
    if (!this.may) this.due = false;
    this.sent = false;
    if (told.mine) {
      const [page, line] = told.mine;
      this.fresh = [page, line];
      this.known.delete(page);
      this.last = Math.max(this.last, page);
      this.says = "It's in the book now. That stays.";
      this.draft = '';
      if (this.on) {
        this.at = this.left(page);
        void this.fetch(page).then(() => {
          if (!this.on) return;
          this.draw();
          this.scratch();
        });
      }
      return;
    }
    if (told.why) {
      this.says = NO[told.why];
      if (told.why === 'name') this.draft = scores.name = '';
    }
    if (this.on) this.draw();
    if (told.why === 'name') this.focus();
  }
  forget() {
    this.link = null;
    this.may = this.due = this.sent = false;
    if (this.on) this.draw();
  }

  /** Gets a page. The address answers everybody, so that those who only look can read, too. */
  private async fetch(n: number): Promise<PageTold | null> {
    if (n && this.known.has(n)) return this.known.get(n)!;
    if (this.asked.has(n)) return null;
    this.asked.add(n);
    let p: PageTold | null = null;
    try {
      const r = await fetch(`/logbook?page=${n}`, { cache: 'no-store', signal: AbortSignal.timeout(8000) });
      p = r.ok ? ((await r.json()) as PageTold | null) : null;
    } catch {
      /* the service is not there */
    }
    this.asked.delete(n);
    this.lost = !p;
    if (p) {
      this.last = Math.max(1, p.last);
      this.known.set(p.page || 1, p);
    } else if (n)
      setTimeout(() => {
        if (this.on)
          void this.fetch(n).then(q => {
            if (q && this.on) this.draw();
          });
      }, 5000);
    return p;
  }

  // ---------------------------------------------- open and closed
  get busy() {
    return this.on;
  }
  /** What the corner says while the book waits for a name. */
  get hint() {
    return this.due && this.since > SOON && this.still < REST
      ? 'The log book wants your name. Stand still for a moment'
      : '';
  }
  private offer(at: THREE.Vector3): Usable | null {
    const p = this.world.cfg.placed?.[ID];
    if (!p || Math.hypot(at.x - p[0], -at.z - p[1]) > 0.16 || at.y < p[2] - 0.04 || at.y > p[2] + 0.1) return null;
    return { label: () => (this.may ? 'Sign the log book' : 'Read the log book'), reach: 2.1, use: () => this.open() };
  }
  /** Opens it at the last written page. */
  open() {
    if (this.on) return;
    this.on = true;
    this.due = false;
    this.opened = performance.now();
    this.says = '';
    this.fresh = null;
    this.at = this.left(this.last || 1);
    this.taken(true);
    const { root } = this;
    root.hidden = false;
    document.body.classList.add('logging');
    this.fit();
    this.world.sounds.play('leaf', this.world.eyes.position, 0.85);
    void document.fonts.load('28px "Suburbia Hand"');
    if (!calm)
      this.book.animate(
        [
          { transform: 'translateY(6%) rotate(-1.6deg)', opacity: 0 },
          { transform: 'none', opacity: 1 },
        ],
        { duration: 340, easing: 'cubic-bezier(.2,.8,.3,1)' },
      );
    root.focus({ preventScroll: true });
    void this.fetch(0).then(async p => {
      if (!this.on) return;
      this.at = this.left(this.last || 1);
      if (p && this.may && this.target()[0] > this.last) this.at = this.left(this.target()[0]);
      this.draw();
      if (!touch) setTimeout(() => this.focus(), 500);
    });
  }
  close() {
    if (!this.on) return;
    this.stop();
    this.on = false;
    this.root.hidden = true;
    this.root.style.translate = '';
    document.body.classList.remove('logging');
    document.getElementById('view')?.focus({ preventScroll: true });
    this.taken(false);
  }
  /** Closes it for Esc. Returns whether it was open. */
  shut() {
    const was = this.on;
    this.close();
    return was;
  }
  /** Call once per frame. The book opens by itself once everything is over and the visitor rests. */
  tick(dt: number) {
    if (!this.due) return;
    this.since += dt;
    this.still = this.since > SOON && this.quiet(this.since) ? this.still + dt : 0;
    if (this.still >= REST) this.open();
  }
  private focus() {
    this.book.querySelector('input')?.focus({ preventScroll: true });
  }

  // ---------------------------------------------- the keys. The mouse is free meanwhile, and the page gets clicks and fingers itself
  key(code: string, down: boolean, again = false) {
    if (code === 'KeyM') return false;
    if (!down || again) return true;
    if (/^(KeyD|ArrowRight|PageDown|Space)$/.test(code)) this.turn(1);
    else if (/^(KeyA|ArrowLeft|PageUp)$/.test(code)) this.turn(-1);
    else if (code === 'Home') this.go(0);
    else if (code === 'End') this.go(this.end);
    else if (code === 'KeyQ' || code === 'KeyE') this.close();
    else if (code === 'Enter') this.focus();
    return true;
  }
  release() {}
  slide() {}
  press() {}
  point() {}
  stick() {}

  // ---------------------------------------------- pages. Number 0 is the inside of the cover, with a word from the neighbor
  private two = true;
  /** The page on the left when this one shows. */
  private left(n: number) {
    return this.two ? n - (n % 2) : n;
  }
  /** Where the next name goes. */
  private target(): [number, number] {
    const n = this.last || 1;
    const p = this.known.get(n);
    return p && (p.worn || p.lines.length >= LINES) ? [n + 1, 0] : [n, p?.lines.length ?? 0];
  }
  private get end() {
    return this.left(this.may ? this.target()[0] : this.last || 1);
  }
  private fit() {
    const w = innerWidth;
    const h = innerHeight;
    const two = w > h * 1.18;
    const { root } = this;
    root.classList.toggle('two', two);
    const low = h < 500;
    const k = Math.min(
      (w - (two ? (low ? 150 : 90) : 26)) / (two ? 2 * WIDE + SPINE : WIDE),
      (h - (low ? 16 : touch || !two ? 120 : 130)) / HIGH,
      1.75,
    );
    root.style.setProperty('--k', `${k}px`);
    if (two !== this.two) {
      this.two = two;
      this.at = this.left(this.at || 1);
    }
    if (this.on) {
      this.stop();
      this.draw();
    }
  }
  /** Lifts the line above the keyboard of a phone. */
  private lift() {
    const v = visualViewport;
    const line = this.book.querySelector('input');
    if (!v || !this.on || !line) {
      this.root.style.translate = '';
      return;
    }
    this.root.style.translate = '';
    const r = line.form!.getBoundingClientRect();
    const over = r.bottom + 16 - (v.offsetTop + v.height);
    this.root.style.translate = over > 0 ? `0 ${-over}px` : '';
  }

  private draw() {
    if (this.settle) return;
    const line = this.book.querySelector('input');
    const had = line === document.activeElement && !!line;
    this.book.replaceChildren(...this.sides(this.at), this.rings());
    this.tell();
    if (had) this.focus();
    for (const n of [this.at, this.at + 1, this.at - 1, this.at - 2])
      if (n > 0 && n <= this.last && !this.known.has(n))
        void this.fetch(n).then(p => {
          if (p && this.on) this.draw();
        });
  }
  private sides(at: number) {
    return this.two ? [this.page(at, 'left'), this.page(at + 1, 'right')] : [this.page(at, 'right')];
  }
  private tell() {
    const all = Math.max(this.last, 1);
    const n = this.two ? this.at + 1 : this.at;
    this.where.textContent = `${Math.min(Math.max(n, 1), Math.max(all, this.end))} / ${Math.max(all, this.may ? this.target()[0] : 0)}`;
    (this.bar.querySelector('.back') as HTMLButtonElement).disabled = this.at <= 0;
    (this.bar.querySelector('.on') as HTMLButtonElement).disabled = this.at >= this.end;
  }

  /** One page as it is known. */
  private page(n: number, side: 'left' | 'right') {
    const e = $('div', `page ${side}`);
    const spot = $('i', 'stain');
    const r = (k: number) => same(n * 9 + k);
    spot.style.cssText = `left:${r(1) * 90}%;top:${r(2) * 90}%;width:${18 + r(3) * 40}%;rotate:${r(4) * 360}deg;opacity:${0.35 + r(5) * 0.65}`;
    const clip = $('div', 'clip');
    clip.append(spot);
    e.append(clip);
    if (n === 0) {
      e.classList.add('first');
      const s = $('div', 'hello');
      s.append(
        ...['Lawn log', 'You mow it, you sign it.', 'Name and day. No speeches.', 'The pen stays in the shed.'].map(
          (t, i) => $(i ? 'p' : 'h2', '', t),
        ),
      );
      e.append(s);
      return e;
    }
    const p = this.known.get(n);
    const [page, row] = this.target();
    const signs = this.may && !!this.link && n === page && (n > this.last || !!p);
    e.append($('b', 'head', 'Who mowed it'), $('b', 'head when', 'When'));
    if (n <= Math.max(this.last, page)) e.append($('span', 'nr', String(n)));
    (p?.lines ?? []).forEach((l, i) => e.append(...this.entry(l, n, i)));
    const foot = signs ? this.form(row) : $('p', 'foot', this.foot(n, p));
    e.append(foot);
    return e;
  }
  private entry([name, d]: Entry, n: number, i: number) {
    const r = (k: number) => same(n * 131 + i * 17 + k);
    const top = `calc(${118 + i * 42} * var(--k))`;
    const who = $('span', 'who', name);
    const when = $('span', 'when', name ? day(d) : '');
    const fresh = this.fresh?.[0] === n && this.fresh[1] === i;
    who.style.cssText = `top:${top};rotate:${(r(1) * 2.4 - 1.3).toFixed(2)}deg;font-size:calc(${(27 + r(2) * 5).toFixed(1)} * var(--k));letter-spacing:${(r(3) * 0.05 - 0.015).toFixed(3)}em;text-indent:${(r(4) * 0.5).toFixed(2)}em;color:${INK[Math.floor(r(5) * INK.length)]}`;
    when.style.cssText = `top:${top};rotate:${(r(6) * 1.6 - 0.9).toFixed(2)}deg;color:${who.style.color}`;
    if (fresh) for (const e of [who, when]) e.classList.add('fresh');
    return [who, when];
  }
  private foot(n: number, p?: PageTold) {
    if (this.lost && !p)
      return this.link
        ? 'This page is stuck. Give it a moment.'
        : "Can't get at the pen or the rest of the pages right now.";
    if (!p) return n > this.last ? '' : 'Hold on. These pages stick.';
    if (p.worn && !p.lines.length) return 'Water got to this page.';
    if (n < this.last) return p.worn ? 'Water got to the rest of it.' : '';
    if (this.fresh?.[0] === n && this.says) return this.says;
    const left = LINES - p.lines.length;
    if (this.tour) return 'Just looking? Then no signing. Fair is fair.';
    if (!this.link) return 'The pen is dry right now. Nobody can sign.';
    return !p.lines.length
      ? 'Nobody yet. Figures. The mower is right there.'
      : !left
        ? 'Full page. There is always another one.'
        : left === 1
          ? 'One line left on this page. The mower is right there.'
          : `${left} lines left on this page. The mower is right there.`;
  }
  /** The line for the name, and what stands below the last one. */
  private form(row: number) {
    const f = $('form', 'sign');
    const line = $('input');
    const note = $(
      'p',
      '',
      this.says || (touch ? 'Good work. Tap the line and write your name.' : 'Good work. Write your name on the line.'),
    );
    const small = $('small', '', 'Everybody can read it. A nickname is fine.');
    const sign = $('button', '', 'Sign');
    const skip = $('button', 'skip', 'Not now');
    const put = $('div');
    f.autocomplete = 'off';
    f.noValidate = true;
    Object.assign(line, {
      type: 'text',
      maxLength: LONG,
      autocomplete: 'off',
      spellcheck: false,
      enterKeyHint: 'done',
      value: this.draft || scores.name,
    });
    line.autocapitalize = 'words';
    line.setAttribute('aria-label', 'Your name for the log book');
    line.style.top = `calc(${118 + row * 42} * var(--k))`;
    note.setAttribute('role', 'status');
    sign.type = 'submit';
    skip.type = 'button';
    sign.disabled = this.sent;
    line.oninput = () => {
      this.draft = line.value;
    };
    line.onfocus = () => setTimeout(() => this.lift(), 60);
    line.onblur = () => {
      this.root.style.translate = '';
    };
    skip.onclick = () => this.close();
    f.onsubmit = e => {
      e.preventDefault();
      const name = line.value.trim();
      if (this.sent) return;
      if (!name) {
        this.focus();
        return;
      }
      if (!this.link) return;
      this.draft = scores.name = name;
      this.sent = sign.disabled = true;
      note.textContent = '...';
      this.link('sign', name);
      if (touch) line.blur();
    };
    for (const k of ['keydown', 'keyup'] as const)
      f.addEventListener(k, e => {
        if (e.key !== 'Escape') e.stopPropagation();
      }); // letters are for the name and not for the book or the mower
    put.append(sign, skip);
    f.append(line, note, small, put);
    return f;
  }
  /** The pen writes the name. */
  private scratch() {
    const { sounds, eyes } = this.world;
    for (const [ms, rate] of [
      [60, 1.15],
      [420, 0.95],
      [900, 1.25],
    ])
      setTimeout(
        () => {
          if (this.on) sounds.play('pen', eyes.position, rate);
        },
        calm ? 0 : ms,
      );
    setTimeout(() => {
      this.fresh = this.fresh && [this.fresh[0], -1];
    }, 2500);
  }

  /** The wire rings: pairs of thin loops through the holes. */
  private rings() {
    const NS = 'http://www.w3.org/2000/svg';
    const s = document.createElementNS(NS, 'svg');
    const w = this.two ? 60 : 44;
    s.setAttribute('viewBox', `0 0 ${w} ${HIGH}`);
    s.setAttribute('class', 'rings');
    s.setAttribute('aria-hidden', 'true');
    const [a, b] = this.two ? [8, 52] : [3, 37];
    let dark = '';
    let wire = '';
    let shine = '';
    for (let y = 31; y < 625; y += 28)
      for (const d of [-2.6, 2.6]) {
        const arc = (o: number) =>
          `M${a} ${y + d + o}C${a + 3} ${y + d - 9 + o} ${b - 3} ${y + d - 9 + o} ${b} ${y + d + o}`;
        dark += arc(3.4);
        wire += arc(0);
        shine += `M${a + 9} ${y + d - 6}Q${(a + b) / 2} ${y + d - 7.8} ${b - 11} ${y + d - 6.2}`;
      }
    for (const [cls, d] of [
      ['dark', dark],
      ['wire', wire],
      ['shine', shine],
    ]) {
      const p = document.createElementNS(NS, 'path');
      p.setAttribute('class', cls);
      p.setAttribute('d', d);
      s.append(p);
    }
    return s;
  }

  private stop() {
    for (const m of this.moving) m.cancel();
    this.moving = [];
    const s = this.settle;
    this.settle = null;
    s?.();
  }
  private turn(way: 1 | -1) {
    this.go(this.at + way * (this.two ? 2 : 1));
  }
  private go(to: number) {
    this.stop();
    to = Math.max(0, Math.min(this.end, to));
    if (to === this.at || !this.on) return;
    const from = this.at;
    const ahead = to > from;
    this.at = to;
    this.says = '';
    this.world.sounds.play('leaf', this.world.eyes.position, 0.94 + Math.random() * 0.16);
    if (calm) {
      this.draw();
      return;
    }
    // One leaf turns over the rings: its front is a right page and its back a left one. What lies below it already belongs to where it goes
    const { two, book } = this;
    const lo = Math.min(from, to);
    const hi = Math.max(from, to);
    const leaf = $('div', 'leaf');
    const front = this.page(two ? lo + 1 : lo, 'right');
    const back = two ? this.page(hi, 'left') : $('div', 'page left blank');
    const under = two ? [this.page(lo, 'left'), this.page(hi + 1, 'right')] : [this.page(hi, 'right')];
    leaf.append(front, back);
    const shade = $('i', 'shade');
    under.at(-1)!.append(shade);
    book.replaceChildren(...under, leaf, this.rings());
    this.tell();
    const over = [{ transform: 'rotateY(0deg)' }, { transform: 'rotateY(-180deg)' }];
    const how: KeyframeAnimationOptions = {
      duration: TURN,
      easing: 'cubic-bezier(.45,.05,.35,1)',
      direction: ahead ? 'normal' : 'reverse',
      fill: 'both',
    };
    const m = leaf.animate(over, how);
    this.moving = [
      m,
      shade.animate([{ opacity: 0.55 }, { opacity: 0 }], how),
      ...(two ? [] : [back.animate([{ opacity: 1, offset: 0.7 }, { opacity: 0 }], how)]),
    ]; // fading the leaf itself would make it flat, and show its writing from behind this.settle = () => { this.draw(); }; m.onfinish = () => { this.moving = []; this.settle = null; if (this.on) this.draw(); };
  }
}
