// Reading. Any book that a visitor picks up can be opened: the first pages of old books that belong to everybody. The text comes when somebody opens one. Reading is quiet, and good against a bad day.
import type * as THREE from 'three/webgpu';
import { calm, touch, type Closeup } from '../engine/controls';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';
import { training } from './elliptical';
import './reader.css';

/** Which book lies where. Every other one gets one of them by its name. */
const TITLES: [RegExp, string][] = [
  [/^coffee/, 'holmes'],
  [/^console/, 'time'],
  [/^primary-chest/, 'walden'],
  [/^primary/, 'pride'],
  [/^bedroom-a-dresser/, 'alice'],
  [/^bedroom-a/, 'oz'],
  [/^bedroom-b-nightstand/, 'island'],
  [/^bedroom-b-side/, 'whale'],
  [/^bedroom-b/, 'garden'],
  [/^family-chest-book-1/, 'monster'],
  [/^family/, 'garden'],
];
const REST = 'holmes';
const IS = /(^|-)books?(-|$)/;
const WALKS = /^Key[WS]$/;
const PAGE = 430;
const HIGH = 590;
const GAP = 76;
const SWIPE = 45; // which things are books, and one page: how wide its text is, how high, and how much is between two of them, in units of the paper
interface Book {
  title: string;
  author: string;
  text: string[];
}
/** Whether this visitor reads now. */
export const reading = { now: false };

export class Reader implements Work, Closeup {
  busy = false;
  paused = false;
  private at = 0;
  private pages = 1;
  private root = document.createElement('div');
  private flow = document.createElement('div');
  private window_ = document.createElement('div');
  private nr = [document.createElement('span'), document.createElement('span')];
  private book = '';
  private all: Record<string, Book> | null = null;
  private kept = new Map<string, number>();
  private from: { x: number; y: number } | null = null;
  private two = true;
  private opened = 0;
  constructor(private world: World) {
    const { root, flow, window_ } = this;
    root.id = 'reader';
    root.hidden = true;
    root.setAttribute('role', 'dialog');
    const sheet = document.createElement('div');
    sheet.className = 'sheet';
    window_.className = 'window';
    flow.className = 'flow';
    window_.append(flow);
    this.nr[0].className = 'nr left';
    this.nr[1].className = 'nr right';
    sheet.append(window_, ...this.nr);
    const shut = document.createElement('button');
    shut.textContent = 'Close the book';
    shut.onpointerdown = e => {
      e.preventDefault();
      e.stopPropagation();
      this.leave();
    };
    shut.hidden = !touch;
    root.append(sheet, shut);
    document.body.append(root);
    addEventListener('resize', () => {
      if (this.busy) this.fit();
    });
    world.closeup = this;
    const { carry } = world;
    const was = carry.laid;
    // A book gets its action when somebody takes it, because most lie in their rooms as a part of them until then
    carry.laid = t => {
      was(t);
      const { item, kind } = t.cfg;
      if (kind === 'book' && IS.test(item) && !carry.works.has(item))
        carry.works.set(item, () =>
          this.busy || training.now
            ? null
            : { label: this.kept.has(this.title(item)) ? 'Read on' : 'Read', use: () => void this.open(item) },
        );
    };
  }
  private title(item: string) {
    return TITLES.find(([r]) => r.test(item))?.[1] ?? REST;
  }

  async open(item: string) {
    this.book = this.title(item);
    this.busy = true;
    reading.now = true;
    this.opened = performance.now();
    this.at = this.kept.get(this.book) ?? 0;
    document.body.classList.add('reading');
    this.world.sounds.play('leaf', this.world.eyes.position, 0.8);
    this.flow.replaceChildren();
    this.root.hidden = false;
    this.root.setAttribute('aria-label', 'A book');
    this.fit();
    try {
      this.all ??= (await import('./books.json')).default as Record<string, Book>;
    } catch {
      this.flow.textContent = 'The pages stick together. Try again in a moment.';
      return;
    }
    if (!this.busy) return;
    const b = this.all[this.book];
    const make = (tag: string, text: string, cls = '') => {
      const e = document.createElement(tag);
      e.textContent = text;
      e.className = cls;
      return e;
    };
    this.root.setAttribute('aria-label', b.title);
    this.flow.replaceChildren(
      make('h2', b.title),
      make('p', b.author, 'by'),
      ...b.text.map((t, i) => make('p', t, i ? '' : 'first')),
      make('p', 'The next pages are glued shut. Kids.', 'end'),
    );
    await document.fonts.ready;
    this.fit();
    if (!calm)
      this.root.firstElementChild!.animate(
        [
          { transform: 'translateY(5%)', opacity: 0 },
          { transform: 'none', opacity: 1 },
        ],
        { duration: 260, easing: 'ease-out' },
      );
  }
  leave() {
    if (!this.busy) return;
    this.busy = reading.now = false;
    this.kept.set(this.book, this.at);
    this.root.hidden = true;
    document.body.classList.remove('reading');
    this.world.sounds.play('thud', this.world.eyes.position, 1.5, 0.3);
  }

  /** One page or two, as large as fits, and how many there are. */
  private fit() {
    const w = innerWidth;
    const h = innerHeight;
    const two = (this.two = w > h * 1.1);
    const k = Math.min(
      (w - 30) / ((two ? 2 : 1) * (PAGE + GAP)),
      (h - (touch && !two ? 170 : 110)) / (HIGH + 100),
      1.7,
    );
    this.root.classList.toggle('two', two);
    this.root.style.setProperty('--k', `${k}px`);
    const step = (PAGE + GAP) * k;
    this.pages = Math.max(1, Math.round((this.flow.scrollWidth + GAP * k) / step));
    this.at = Math.min(this.at, this.pages - 1);
    if (two) this.at -= this.at % 2;
    this.show();
  }
  private show() {
    const { two, at, pages, nr } = this;
    this.flow.style.translate = `calc(${-at * (PAGE + GAP)} * var(--k))`;
    nr[0].textContent = two ? String(at + 1) : '';
    nr[1].textContent = two ? (at + 1 < pages ? String(at + 2) : '') : String(at + 1);
  }
  private turn(way: 1 | -1) {
    const step = this.two ? 2 : 1;
    const to = this.at + way * step;
    if (to < 0 || to >= this.pages) {
      if (to >= this.pages) this.leave();
      return;
    }
    this.at = to;
    this.world.sounds.play('leaf', this.world.eyes.position, 0.94 + Math.random() * 0.16);
    this.show();
    if (!calm)
      this.window_.animate(
        [
          { opacity: 0, transform: `translateX(${way * 1.5}%)` },
          { opacity: 1, transform: 'none' },
        ],
        { duration: 230, easing: 'ease-out' },
      );
  }

  get line() {
    return touch ? '' : `<kbd>D</kbd>Turn the page${this.at ? '<kbd>A</kbd>Back' : ''}<kbd>Q</kbd>Close the book`;
  }
  key(code: string, down: boolean, again = false) {
    if (/^(Escape|Key[MTH]|F\d+|Shift.+|Alt.+|Control.+|Meta.+|Tab)$/.test(code)) return false;
    if (!down || again) return true;
    if (WALKS.test(code)) {
      this.leave();
      return false;
    }
    if (/^(KeyD|KeyE|ArrowRight|ArrowDown|PageDown|Space|Enter)$/.test(code)) {
      if (performance.now() - this.opened > 250) this.turn(1);
    } else if (/^(KeyA|ArrowLeft|ArrowUp|PageUp|MouseRight)$/.test(code)) this.turn(-1);
    else if (/^(KeyQ|KeyG|KeyF)$/.test(code)) this.leave();
    return true;
  }
  release() {
    this.from = null;
  }
  slide() {}
  stick() {}
  aim() {}
  press(down: boolean) {
    if (down && !touch && performance.now() - this.opened > 250) this.turn(1);
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (what === 'down') {
      this.from = { x, y };
      return;
    }
    if (what !== 'up' || !this.from) return;
    const dx = x - this.from.x;
    this.from = null;
    if (performance.now() - this.opened < 400) return;
    this.turn(Math.abs(dx) > SWIPE ? (dx < 0 ? 1 : -1) : x < innerWidth * 0.35 ? -1 : 1);
  }
  look(_: THREE.PerspectiveCamera): null {
    return null;
  }
  tick() {
    const { held } = this.world.carry;
    if (this.busy && (held?.cfg.kind !== 'book' || training.now)) this.leave();
  }
}
