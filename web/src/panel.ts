// The small bar in the upper right corner: a ring for each need, the button for the note on the fridge, and the sound. Below it the larger bars (Tab) and the note (T), and in the middle
// the sheet with everything there is to do. While Tab is held, a pointer of our own clicks on all of it, and the game keeps the mouse.
import { chores, worthwhile, type Line } from './chores';
import { touch, type Pointer } from './engine/controls';
import { on as has } from './house';
import { HELP, NEEDS, needs, type Need } from './needs';
import { BEGUN, FINISHED } from '../server/chores';
import NOTE from './paper/note.webp';
import SHEET from './paper/sheet.webp';

const NAMES: Record<Need, string> = {
  fed: 'Fed',
  hydrated: 'Hydrated',
  clean: 'Clean',
  rested: 'Rested',
  relaxed: 'Relaxed',
};
const ICONS: Record<Need | 'list' | 'sound' | 'mute' | 'go', string> = {
  fed: 'M7 3v7a2 2 0 0 0 2 2v9M4.5 3v5M9.5 3v5M7 3v5M17 3c-2 1.5-3 4-3 7v3h3m0-10v18',
  hydrated: 'M12 3c3.5 4.5 6 7.5 6 11a6 6 0 0 1-12 0c0-3.5 2.5-6.5 6-11zM9.5 14.5a2.7 2.7 0 0 0 2.3 2.6',
  clean:
    'M4 21V7a4 4 0 0 1 8 0M8.5 11a4 4 0 0 1 8 0zM9.5 14.5v1M12.5 14.5v1M15.5 14.5v1M9 18.5v1M12.5 18.5v1M16 18.5v1',
  rested: 'M20 14.5A8.5 8.5 0 1 1 10 4a6.8 6.8 0 0 0 10 10.5zM15 4h4l-4 5h4',
  relaxed:
    'M6 11V8a3 3 0 0 1 3-3h6a3 3 0 0 1 3 3v3M4 11a2 2 0 0 1 2 2v2h12v-2a2 2 0 1 1 3.5 1.5V18h-19v-3.5A2 2 0 0 1 4 11zM6 18v2M18 18v2',
  go: 'M6 3h5v8.500H6zM6 11.500h13a5.500 5.500 0 0 1-5 5.500l.6 4H7.500l.5-4.500A6 6 0 0 1 6 11.500zM8 6h1',
  list: 'M5 3.5h14v17H5zM8 9l1.2 1.2L11 8.3M13 9.5h3.5M8 15l1.2 1.2L11 14.3M13 15.5h3.5',
  sound: 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9a4 4 0 0 1 0 6M18 6.5a8 8 0 0 1 0 11',
  mute: 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.5l5 5M21 9.5l-5 5',
};
const ROUND = 2 * Math.PI * 18.5;
const FEW = touch ? 4 : 5;
const SHORT = 5; // the length of a ring, how many chores the note shows, and up to how many it shows all of them, without More
const TIMES = 4;
const KNOWN = 2;
const STAYS = 7;
const TOLD = 'pointer'; // the hint about Tab: shown so often at most, no more once Tab was held so often, for how many seconds, and the name under which the browser keeps the count
const icon = (n: keyof typeof ICONS) => `<svg class="i" viewBox="0 0 24 24"><path d="${ICONS[n]}"/></svg>`;
const key = (k: string) => (touch ? '' : `<kbd>${k}</kbd>`);
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const add = (parent: HTMLElement, id: string, html = '') => {
  const e = document.createElement('div');
  e.id = id;
  e.innerHTML = html;
  parent.append(e);
  return e;
};
const plain = (s: string) => s.replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
const PAPER = '<i class="paper"></i><i class="curl"></i>';
const started = (share: number) => (share < 0.35 ? 'Started' : share < 0.65 ? 'Half done' : 'Nearly done');

export class Panel implements Pointer {
  private bar = $('bar');
  private big: HTMLElement;
  private note: HTMLElement;
  private sheet: HTMLElement;
  private hint: HTMLElement;
  private arrow: HTMLElement;
  private rings: HTMLElement[];
  private rows: HTMLElement[];
  private open = { big: false, note: !touch && has.chores, sheet: false };
  private was = { big: false, note: false, sheet: false };
  private shown = -1;
  private listed = '';
  private lines: Line[] = [];
  private since = 9;
  private asked = { note: false, sheet: false };
  private ready = { note: false, sheet: false };
  private away = true;
  /** Set by the page: the name of a place, where the visitor is, whether something else needs the whole screen, and what a click on the sound does. */
  name: (place: string) => string = p => p;
  here: (place: string) => boolean = () => false;
  aside: () => boolean = () => false;
  sounds = () => {};
  done = () => {};

  constructor() {
    const { bar } = this;
    bar.innerHTML = `<div id="hud"><button id="needsbutton" aria-label="Needs" title="Needs">${NEEDS.map(n => `<span class="ring" title="${NAMES[n]}"><svg class="c" viewBox="0 0 42 42"><circle class="bg" cx="21" cy="21" r="18.5"/><circle class="v" cx="21" cy="21" r="18.5"/></svg>${icon(n)}</span>`).join('')}<span id="wc" title="Bathroom" hidden>${icon('go')}</span>${key('Tab')}</button><i></i><button id="todobutton" aria-label="To do" title="To do">${icon('list')}<span id="count"></span>${key('T')}</button><i></i><button id="sound" title="Sound"></button></div>`;
    this.big = add(
      bar,
      'needs',
      NEEDS.map(
        n =>
          `<div class="need">${icon(n)}<span>${NAMES[n]}</span><span class="track"><i></i></span><span class="tip">${HELP[n]}</span></div>`,
      ).join('') +
        `<div class="need low" id="gorow" hidden>${icon('go')}<span>Bathroom</span><span class="tip">Any toilet will do</span></div>`,
    );
    this.note = add(bar, 'note', `${PAPER}<h2>To do</h2><div class="list"></div><button id="all"></button>`);
    this.sheet = add(
      document.body,
      'sheet',
      `<div class="page">${PAPER}<h1>Everything there is to do</h1><div class="list"></div><button id="shutsheet">Close</button></div>`,
    );
    this.hint = add($('words'), 'tabhint');
    this.arrow = add(
      document.body,
      'arrow',
      '<svg viewBox="0 0 22 26"><path d="M2 1v19l5-4.5 3.5 8 3.5-1.5-3.5-7.7H17z" fill="#fff" stroke="#111" stroke-width="1.5"/></svg>',
    );
    this.arrow.setAttribute('aria-hidden', 'true');
    this.rings = [...bar.querySelectorAll<HTMLElement>('.ring')];
    this.rows = ([...this.big.children] as HTMLElement[]).slice(0, NEEDS.length);
    this.sound(true);
    for (const [id, there] of [
      ['needsbutton', has.needs],
      ['todobutton', has.chores],
    ] as const)
      $(id).hidden = ($(id).nextElementSibling as HTMLElement).hidden = !there;
    if (touch) document.body.classList.add('fingers');
    const on = (id: string, act: () => void) => {
      $(id).onclick = () => {
        act();
        this.done();
      };
    };
    on('needsbutton', () => this.turn('big'));
    on('todobutton', () => this.turn('note'));
    on('sound', () => this.sounds());
    on('all', () => this.turn('sheet'));
    on('shutsheet', () => this.turn('sheet', false));
    addEventListener('resize', () => this.show());
  }

  sound(on: boolean) {
    const b = $('sound');
    b.innerHTML = icon(on ? 'sound' : 'mute') + key('M');
    b.setAttribute('aria-pressed', String(on));
    b.setAttribute('aria-label', on ? 'Sound on' : 'Sound off');
  }
  /** The key for the note. Returns whether it was that. */
  key(code: string) {
    if (code !== 'KeyT' || !has.chores) return false;
    if (!this.away) {
      if (!chores.tour) this.turn('note');
      this.tell();
    }
    return true;
  }
  /** Tab, only pressed: the needs. */
  tap() {
    if (!this.away) {
      this.turn('big');
      this.tell();
    }
  }
  /** Closes the sheet. Returns whether it was open. */
  shut() {
    const was = this.open.sheet;
    this.turn('sheet', false);
    return was;
  }
  private turn(what: keyof Panel['open'], to = !this.open[what]) {
    const { open } = this;
    if (open[what] === to || !(what === 'big' ? has.needs : has.chores)) return;
    open[what] = to;
    if (touch && to && what !== 'sheet') open[what === 'big' ? 'note' : 'big'] = false;
    this.since = 9;
    this.fill();
    this.show();
  }

  /** Shows what is open and nothing else. The note slides only while it is in view: one that comes back appears where it belongs. */
  private show() {
    const { open, was, note } = this;
    const now = {
      big: open.big,
      note: open.note && this.ready.note && !chores.tour,
      sheet: open.sheet && this.ready.sheet,
    };
    const down = `${now.big && !touch ? this.big.offsetHeight + parseFloat(getComputedStyle(this.big).marginTop) : 0}px`;
    if (now.note && note.style.getPropertyValue('--down') !== down) {
      const jump = !was.note;
      if (jump) note.style.transition = 'none';
      note.style.setProperty('--down', down);
      if (jump) {
        void note.offsetHeight;
        note.style.transition = '';
      }
    }
    this.big.classList.toggle('up', now.big);
    note.classList.toggle('up', now.note);
    this.sheet.classList.toggle('up', now.sheet);
    this.was = now;
    $('needsbutton').classList.toggle('on', now.big);
    $('todobutton').classList.toggle('on', open.note);
  }

  /** All chores are done: the note comes to the middle of the picture with this on it, and goes back with null. Returns false as long as its paper has not arrived. */
  feature(html: string | null) {
    const { note } = this;
    if (html === null) {
      if (this.featured) {
        this.featured = '';
        this.open.note = this.before;
        note.classList.remove('finale', 'stamped');
        this.listed = '';
        this.fill();
        this.show();
      }
      return true;
    }
    this.fetch('note');
    if (!this.ready.note || this.away) return false;
    if (!this.featured) this.before = this.open.note;
    this.featured = html;
    this.open.note = true;
    note.querySelector('.list')!.innerHTML = html;
    $('all').hidden = true;
    this.show();
    const r = note.getBoundingClientRect();
    const down = parseFloat(note.style.getPropertyValue('--down')) || 0;
    const big = Math.min(1.5, (innerWidth * 0.9) / r.width, (innerHeight * 0.86) / r.height);
    note.style.setProperty('--x', `${innerWidth / 2 - r.left - r.width / 2}px`);
    note.style.setProperty('--y', `${innerHeight * 0.47 - r.top - r.height / 2 + down}px`);
    note.style.setProperty('--big', String(big));
    note.classList.add('finale');
    return true;
  }
  stamp() {
    this.note.classList.add('stamped');
  }
  private featured = '';
  private before = false;
  /** When all of it starts over, for the note. */
  private again() {
    const { left } = chores;
    return chores.back
      ? 'Here it all comes again.'
      : left === null
        ? ''
        : left < 90
          ? 'It all starts over any moment now.'
          : `It all starts over in ${Math.round(left / 60)} minutes.`;
  }

  /** Looks a few times a second whether something changed, and writes only that. */
  tick(dt: number, walks: boolean) {
    if ((this.left -= dt) < 0 && this.said && !this.held) this.say('');
    if ((this.since += dt) < 0.4) return;
    this.since = 0;
    const away = !walks || this.aside();
    if (away !== this.away) {
      this.away = away;
      document.body.classList.toggle('aside', away);
      if (away) this.shut();
      else this.tell();
    }
    if (away) return;
    this.fill();
  }
  /** The paper and its writing are loaded only once somebody looks at them, and shown when they are complete. */
  private fetch(what: 'note' | 'sheet') {
    if (this.asked[what]) return;
    this.asked[what] = true;
    const e = this[what];
    const pic = new Image();
    pic.src = what === 'note' ? NOTE : SHEET;
    const go = () => {
      e.querySelector<HTMLElement>('.paper')!.style.backgroundImage = `url("${pic.src}")`;
      e.classList.add('seen');
      void e.offsetHeight;
      this.ready[what] = true;
      this.listed = '';
      this.fill();
      this.show();
    };
    Promise.all([document.fonts.load('18px "Suburbia Hand"'), pic.decode()]).then(go, go);
  }
  private fill() {
    if (!has.needs && !has.chores) return;
    const go = chores.tour ? 0 : needs.bathroom;
    const key = NEEDS.reduce((k, n) => k * 101 + Math.round(needs.level[n] * 100), go);
    if (key !== this.shown) {
      this.shown = key;
      const low: string[] = [];
      $('wc').hidden = $('gorow').hidden = !go;
      $('wc').classList.toggle('urgent', go === 2);
      NEEDS.forEach((n, i) => {
        const v = needs.level[n];
        const is = needs.low(n);
        if (is) low.push(NAMES[n]);
        this.rings[i].classList.toggle('low', is);
        this.rings[i].classList.toggle('empty', needs.stage(n) === 2);
        this.rows[i].classList.toggle('empty', needs.stage(n) === 2);
        (this.rings[i].querySelector('.v') as SVGElement).style.strokeDasharray =
          `${(v * ROUND).toFixed(1)} ${ROUND.toFixed(1)}`;
        this.rows[i].classList.toggle('low', is);
        this.rows[i].querySelector<HTMLElement>('.track i')!.style.width = `${Math.round(v * 100)}%`;
      });
      $('needsbutton').setAttribute(
        'aria-label',
        low.length ? `Needs. Low: ${low.join(', ')}${go ? '. Bathroom' : ''}` : go ? 'Needs. Bathroom' : 'Needs',
      );
      this.show();
    }
    if (!this.away) for (const what of ['note', 'sheet'] as const) if (this.open[what]) this.fetch(what);
    if (this.featured) return;
    const again = this.again();
    this.lines = chores.lines(this.here);
    const all = worthwhile(this.lines);
    const sure = all.length > 0 || this.lines.length === chores.all.length;
    const n = all.length <= SHORT ? all.length : FEW;
    const top = all.slice(0, n);
    const sheet = this.open.sheet;
    const text = [
      chores.tour,
      again,
      sure,
      all.length,
      sheet,
      ...top.map(l => `${l.id}${this.about(l)}${Math.round(l.share * 100)}`),
      ...(sheet ? this.lines.map(l => `${l.stage}${Math.round(l.share * 100)}`) : []),
    ].join();
    if (text === this.listed) return;
    this.listed = text;
    $('count').textContent = sure ? String(all.length) : ''; // the lawn is measured first
    $('todobutton').hidden = ($('todobutton').nextElementSibling as HTMLElement).hidden = chores.tour || !has.chores;
    if (!this.ready.note) return;
    this.note.querySelector('.list')!.innerHTML =
      top.map(l => this.line(l, l.short, this.about(l))).join('') || (sure ? '<div class="none">All done.</div>' : '');
    if (again && !chores.tour)
      this.note
        .querySelector('.list')!
        .insertAdjacentHTML(top.length ? 'afterbegin' : 'beforeend', `<div class="again">${again}</div>`);
    const more = $('all');
    more.hidden = n === all.length;
    more.textContent = `More (${all.length - n})`;
    if (sheet) {
      const groups = [...new Set(this.lines.map(l => l.group))];
      this.sheet.querySelector('.list')!.innerHTML = groups
        .map(
          g =>
            `<section><h2>${g}</h2>${this.lines
              .filter(l => l.group === g)
              .map(l => this.line(l, l.name))
              .join('')}</section>`,
        )
        .join('');
    }
  }
  private about(l: Line) {
    return l.stage === BEGUN
      ? (l.count ?? started(l.share))
      : l.here
        ? 'Here'
        : this.name(chores.room(l.id) || l.place);
  }
  private line(l: Line, name: string, about = '') {
    return `<div class="chore${l.stage === FINISHED ? ' done' : l.stage === BEGUN ? ' has' : ''}"><span class="w">${plain(name)}</span>${about ? `<span class="p">${plain(about)}</span>` : ''}${l.stage === BEGUN ? `<span class="far"><i style="width:${Math.max(2, Math.round(l.share * 100))}%"></i></span>` : ''}</div>`;
  }

  // ---------------------------------------------- the pointer, while Tab is held
  private x = 0;
  private y = 0;
  private over: Element | null = null;
  private held = false;
  private left = 0;
  private said = '';
  get useful() {
    return !this.away && (has.needs || has.chores);
  }
  free(on: boolean) {
    if (on === this.held) return;
    this.held = on;
    document.body.classList.toggle('free', on);
    if (on) {
      const r = $('hud').getBoundingClientRect();
      this.x = r.left + r.width / 2;
      this.y = r.bottom + 34;
      const n = this.count('used');
      this.say(n <= KNOWN ? `Click a button. Let go of ${key('Tab')} to walk on` : '');
      this.slide(0, 0);
    } else {
      this.over?.classList.remove('over');
      this.over = null;
      this.say('');
      this.shut();
    }
  }
  slide(dx: number, dy: number) {
    this.x = Math.min(innerWidth - 4, Math.max(0, this.x + dx));
    this.y = Math.min(innerHeight - 4, Math.max(0, this.y + dy));
    this.arrow.style.transform = `translate(${this.x}px, ${this.y}px)`;
    const at = document.elementFromPoint(this.x, this.y)?.closest('button') ?? null;
    if (at !== this.over) {
      this.over?.classList.remove('over');
      at?.classList.add('over');
      this.over = at;
    }
  }
  press() {
    this.slide(0, 0);
    (this.over as HTMLElement | null)?.click();
    this.slide(0, 0);
  }
  roll(dy: number) {
    const at = document.elementFromPoint(this.x, this.y)?.closest('#sheet');
    if (at) at.scrollTop += dy;
  }

  private say(html: string) {
    if (html !== this.said) {
      this.said = html;
      if (html) this.hint.innerHTML = html;
      this.hint.classList.toggle('up', !!html);
    }
  }
  /** The hint for whoever does not know about Tab yet. */
  private tell() {
    if (
      touch ||
      !this.useful ||
      this.held ||
      this.said ||
      !document.pointerLockElement ||
      this.counts.used >= KNOWN ||
      this.counts.told >= TIMES
    )
      return;
    this.count('told');
    this.left = STAYS;
    this.say(`Hold ${key('Tab')} for the pointer`);
  }
  private counts = (() => {
    try {
      const q = JSON.parse(localStorage.getItem(TOLD) ?? '');
      return { told: +q.told || 0, used: +q.used || 0 };
    } catch {
      return { told: 0, used: 0 };
    }
  })();
  private count(what: 'told' | 'used') {
    const n = ++this.counts[what];
    if (n <= 9)
      try {
        localStorage.setItem(TOLD, JSON.stringify(this.counts));
      } catch {
        /* then it is told again */
      }
    return n;
  }
}
