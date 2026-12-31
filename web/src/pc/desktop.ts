// What a PC shows: a plain desktop of our own with the games of that PC, and the game that is running. It passes on keys, the mouse, and fingers.
import { first, GAMES, type Entry } from './games';
import { Chip, paper, sprite, type Game, type Pad } from './kit';
import type { Sounds } from '../engine/sound';
import { placeOf, TEN, type Row } from '../../server/ranks';
import { scores } from '../scores';

interface Around {
  sounds: Sounds;
  time: () => string;
  calm: boolean;
  touch: boolean;
}
const FONT = 'system-ui, "Segoe UI", Roboto, sans-serif';
const BOOT = 1.3;
const TILE = 156;
const STEP = 212;
const BAR = 46;
const LATE = 1.5; // LATE: seconds between the end of a round and the list
const HELD: Record<string, 'left' | 'right' | 'up' | 'down' | 'go'> = {
  ArrowLeft: 'left',
  KeyA: 'left',
  ArrowRight: 'right',
  KeyD: 'right',
  ArrowUp: 'up',
  KeyW: 'up',
  ArrowDown: 'down',
  KeyS: 'down',
  Space: 'go',
  Enter: 'go',
  KeyE: 'go',
  NumpadEnter: 'go',
};
/** Best results of this visit, by game. */
const BEST = new Map<string, number>();
/** Two hills under a morning sky: a different sky for every PC. */
const SKIES: [string, string, string, string][] = [
  ['#7fb2cf', '#e9d9b0', '#7ea868', '#5b8a54'],
  ['#56749c', '#e8b98e', '#5f8f63', '#41704f'],
  ['#3a3f6b', '#c07f9a', '#4b6a72', '#33505c'],
  ['#5a94b8', '#cfe3d0', '#5c9a72', '#3d7358'],
];
let made = 0;

interface Item {
  id: string;
  game: Entry | null;
  x: number;
  y: number;
  w: number;
  h: number;
  art: HTMLCanvasElement | null;
}

export class Desktop {
  /** The visitor chose to switch it off. */
  off = false;
  private g: CanvasRenderingContext2D;
  private w: number;
  private h: number;
  private back: HTMLCanvasElement;
  private items: Item[];
  private at = 0;
  private booting = -1;
  private time = '';
  private game: Game | null = null;
  private name = '';
  private entry!: Entry;
  private chip: Chip;
  private held = new Set<string>();
  private push = { x: 0, y: 0 };
  private arrow = { x: 0, y: 0, on: false, moved: false, down: false };
  private changed = true;
  private loading = '';
  private failed = 0;

  /** The list of the best over the game, which waits meanwhile. place: of this visitor, or -1. pass: the key that takes it away also begins the game. */
  private list: { place: number; pass: boolean; said: string; since: number } | null = null;
  private ended: { value: number; wait: number } | null = null;

  constructor(
    canvas: HTMLCanvasElement,
    games: string[],
    private around: Around,
  ) {
    this.g = canvas.getContext('2d')!;
    const w = (this.w = canvas.width);
    const h = (this.h = canvas.height);
    this.chip = new Chip(around.sounds);
    this.back = this.hills(SKIES[made++ % SKIES.length]);
    this.arrow.x = w / 2;
    this.arrow.y = h * 0.8;
    const known = games.filter(n => GAMES[n]);
    const x0 = w / 2 - ((known.length - 1) * STEP) / 2;
    this.items = known.map((id, i) => ({
      id,
      game: GAMES[id],
      x: x0 + i * STEP - TILE / 2,
      y: h * 0.42 - TILE / 2,
      w: TILE,
      h: TILE,
      art: sprite(GAMES[id].icon, GAMES[id].colors),
    }));
    this.items.push({ id: 'off', game: null, x: 14, y: h - BAR + 5, w: 138, h: BAR - 10, art: null });
  }
  private hills([high, low, far, near]: string[]) {
    const { w, h } = this;
    const g = paper(w, h);
    const sky = g.createLinearGradient(0, 0, 0, h * 0.8);
    sky.addColorStop(0, high);
    sky.addColorStop(1, low);
    g.fillStyle = sky;
    g.fillRect(0, 0, w, h);
    const hill = (y: number, tall: number, wave: number, shift: number, color: string) => {
      const c = g.createLinearGradient(0, y - tall, 0, h);
      c.addColorStop(0, color);
      c.addColorStop(1, '#22382c');
      g.fillStyle = c;
      g.beginPath();
      g.moveTo(0, h);
      for (let x = 0; x < w + 6; x += 6) g.lineTo(x, y - tall * (0.5 + 0.5 * Math.sin((x / w) * wave + shift)));
      g.lineTo(w, h);
      g.fill();
    };
    g.fillStyle = 'rgb(255 244 214 / 55%)';
    g.beginPath();
    g.arc(w * 0.78, h * 0.55, h * 0.075, 0, 7);
    g.fill();
    hill(h * 0.8, h * 0.16, 5, 0.6, far);
    hill(h * 0.94, h * 0.2, 3.4, 3.4, near);
    return g.canvas;
  }

  // ------------------------------------------------ on, off, and what runs

  power(on: boolean, atOnce: boolean) {
    this.off = false;
    this.quit();
    this.booting = on && !atOnce && !this.around.calm ? 0 : -1;
    this.at = 0;
    this.arrow.on = false;
    if (on && !atOnce) this.chip.tune([392, 587, 784], 0.11, { shape: 'sine', loud: 0.7 });
    this.changed = true;
  }
  get playing() {
    return !!this.game;
  }
  get running() {
    return this.game;
  }
  get steers() {
    return !!this.game?.steers;
  }
  get button() {
    return scores.asks ? '' : this.list ? 'Go on' : (this.game?.button ?? '');
  }
  get hints(): [string, string][] {
    return scores.asks
      ? [['Enter', 'Save the name']]
      : this.list
        ? [this.around.touch ? ['Tap', 'Go on'] : ['E', 'Go on']]
        : (this.game?.hints ??
          (this.booting >= 0
            ? []
            : this.around.touch
              ? [['Tap', 'Start a game']]
              : [['E', this.items[this.at].game ? 'Start' : 'Switch off']]));
  }
  /** Whether something has to be drawn though nobody sits here. */
  get waking() {
    return this.booting >= 0 || this.time !== this.around.time();
  }
  wants(code: string) {
    return !!this.game?.keys?.test(code);
  }
  /** Ends a game and goes back to the desktop. */
  quit() {
    this.loading = '';
    this.list = this.ended = null;
    if (scores.asks) scores.shut();
    if (this.game) {
      this.game.end?.();
      this.game = null;
      this.arrow.on = false;
    }
    this.chip.still();
    this.release();
    this.changed = true;
  }
  private async launch(it: Item) {
    if (!it.game) {
      this.off = true;
      return;
    }
    if (this.loading) return;
    const { game, id } = it;
    this.loading = id;
    this.failed = 0;
    this.changed = true;
    this.chip.tone(660, 0.07);
    try {
      const { start } = await game.load();
      if (this.loading !== id) return;
      this.release();
      this.name = first(id);
      this.entry = game;
      this.game = start({
        w: this.w,
        h: this.h,
        touch: this.around.touch,
        calm: this.around.calm,
        chip: this.chip,
        list: name => this.turn(name),
        best: {
          get: () => BEST.get(this.name) ?? null,
          set: v => {
            if (scores.link) this.ended = { value: Math.max(1, Math.floor(v)), wait: LATE };
            const old = BEST.get(this.name);
            if (old === undefined || (game.less ? v < old : v > old)) BEST.set(this.name, v);
          },
        },
      });
      this.arrow.on = !!this.game.mouse && !this.around.touch;
      this.arrow.x = this.w / 2;
      this.arrow.y = this.h * 0.7;
      if (scores.link) {
        scores.start(this.name);
        this.list = { place: -1, pass: !this.game.mouse, said: '', since: 0 };
      }
    } catch (e) {
      console.warn(`${game.name} did not load:`, (e as Error).message);
      this.failed = 4;
    }
    this.loading = '';
    this.changed = true;
  }

  /** Another way to play the same game, with a list of its own, which is shown first. */
  private turn(name: string) {
    if (name === this.name) return;
    this.name = name;
    if (!this.game || !scores.link) return; // it is only just starting
    scores.start(name);
    this.list = { place: -1, pass: false, said: '', since: performance.now() };
  }

  // ------------------------------------------------ what the visitor does

  private pad: Pad = { left: false, right: false, up: false, down: false, go: false, x: 0, y: 0 };
  private feel() {
    const { pad, push } = this;
    const keys = new Set([...this.held].map(c => HELD[c]));
    for (const k of ['left', 'right', 'up', 'down', 'go'] as const) pad[k] = keys.has(k);
    pad.x = +pad.right - +pad.left || push.x;
    pad.y = +pad.up - +pad.down || push.y;
    pad.left ||= push.x < -0.4;
    pad.right ||= push.x > 0.4;
    pad.up ||= push.y > 0.4;
    pad.down ||= push.y < -0.4;
    const long = Math.hypot(pad.x, pad.y);
    if (long > 1) {
      pad.x /= long;
      pad.y /= long;
    }
    return pad;
  }
  release() {
    this.held.clear();
    this.push.x = this.push.y = 0;
    if (this.arrow.down) {
      this.arrow.down = false;
      this.game?.point?.(this.arrow.x, this.arrow.y, 'up', false);
    }
  }
  key(code: string, down: boolean, again = false) {
    if (!down) {
      this.held.delete(code);
      return;
    }
    const what = HELD[code];
    if (what) this.held.add(code);
    if (this.booting >= 0) return;
    this.changed = true;
    if (this.over(what === 'go' ? 'go' : what && !again ? 'way' : '')) return;
    if (this.game) {
      if (this.game.mouse && what && what !== 'go') this.jump(what);
      else if (this.game.mouse && what === 'go') {
        if (!again) {
          const { x, y } = this.arrow;
          this.arrow.on = true;
          this.game.point?.(x, y, 'down', false);
          this.game.point?.(x, y, 'up', false);
        }
      } else if (!again || what !== 'go') this.game.press?.(what ?? code);
      return;
    }
    if (again && what === 'go') return;
    if (what === 'go') void this.launch(this.items[this.at]);
    else if (what) this.pick(what);
  }
  /** Something was pressed while a name or the list is on the screen. A direction takes away only a list that a game waits behind. Returns whether it was meant for that, and not for the game. */
  private over(what: 'go' | 'way' | '') {
    if (scores.asks) {
      scores.focus();
      return true;
    }
    const { list } = this;
    if (!list) return false;
    if ((what !== 'go' && !(what && list.pass)) || performance.now() - list.since < 400) return true;
    this.list = null;
    this.changed = true;
    return !list.pass;
  }
  /** The round is over: the name, if it is among the best, and then the list. */
  private finish(value: number) {
    const id = this.name;
    const e = this.entry;
    const place = placeOf(scores.lists[id] ?? [], value, !!e.less);
    const said = e.less ? e.best(value) : `${value} ${value === 1 ? 'point' : 'points'}`;
    const show = (place: number, said: string) => {
      if (this.name === id && this.game) {
        this.list = { place, pass: false, said, since: performance.now() };
        this.changed = true;
      }
    };
    this.release();
    if (place < 0) show(-1, `${said} this time`);
    else {
      this.changed = true;
      scores.ask(id, value, `${said}. That is place ${place + 1} in ${e.lists?.[id] ?? e.name}!`, p =>
        show(p, p < 0 ? `${said} this time` : ''),
      );
    }
  }
  private pick(way: string) {
    const last = this.items.length - 1;
    const was = this.at;
    this.arrow.on = false;
    if (way === 'down') this.at = last;
    else if (way === 'up') {
      if (this.at === last) this.at = 0;
    } else this.at = Math.min(last, Math.max(0, this.at + (way === 'right' ? 1 : -1)));
    if (was !== this.at) this.chip.tone(440, 0.04, { loud: 0.6 });
  }
  /** The arrow keys move the arrow to the next thing in that direction. */
  private jump(way: string) {
    const { arrow } = this;
    const [dx, dy] = way === 'left' ? [-1, 0] : way === 'right' ? [1, 0] : way === 'up' ? [0, -1] : [0, 1];
    let best: [number, number] | null = null;
    let least = Infinity;
    for (const p of this.game!.spots?.() ?? []) {
      const a = (p[0] - arrow.x) * dx + (p[1] - arrow.y) * dy;
      const b = Math.abs((p[0] - arrow.x) * dy) + Math.abs((p[1] - arrow.y) * dx);
      if (a < 6 || b > a * 2.5) continue;
      const far = a + b * 2;
      if (far < least) {
        least = far;
        best = p;
      }
    }
    if (best) this.to(best[0], best[1], 'move', false);
  }
  stick(x: number, y: number) {
    const { push } = this;
    const was = Math.abs(push.x) > 0.5 || Math.abs(push.y) > 0.5;
    const side = Math.abs(x) > Math.abs(y);
    const now = Math.max(Math.abs(x), Math.abs(y)) > 0.5;
    const way = side ? (x > 0 ? 'right' : 'left') : y > 0 ? 'up' : 'down';
    push.x = x;
    push.y = y;
    if (now && (!was || way !== this.leaning) && !this.over('way')) this.game?.press?.(way);
    this.leaning = now ? way : '';
  }
  private leaning = '';
  slide(dx: number, dy: number) {
    const { arrow } = this;
    if (this.booting >= 0 || (this.game && !this.game.mouse)) return;
    this.to(
      Math.min(this.w - 3, Math.max(2, arrow.x + dx)),
      Math.min(this.h - 3, Math.max(2, arrow.y + dy)),
      'move',
      false,
    );
  }
  press(down: boolean) {
    if (this.booting >= 0 || ((scores.asks || this.list) && (!down || this.over('go')))) return;
    if (this.game && !this.game.mouse) {
      if (down) this.game.press?.('go');
      return;
    }
    this.to(this.arrow.x, this.arrow.y, down ? 'down' : 'up', false);
  }
  touch(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (this.booting < 0) this.to(x, y, what, true);
  }
  private to(x: number, y: number, what: 'move' | 'down' | 'up', finger: boolean) {
    const { arrow } = this;
    if (what === 'down') arrow.down = true;
    if (what === 'up') arrow.down = false;
    arrow.x = x;
    arrow.y = y;
    arrow.on = !finger;
    this.changed = true;
    if ((scores.asks || this.list) && (what !== 'down' || this.over('go'))) return;
    if (this.game) {
      if (this.game.point) this.game.point(x, y, what, finger);
      else if (what === 'down') this.game.press?.('go');
      return;
    }
    const i = this.items.findIndex(
      t => x > t.x - 10 && x < t.x + t.w + 10 && y > t.y - 6 && y < t.y + t.h + (t.game ? 52 : 6),
    );
    if (i >= 0) {
      this.at = i;
      if (what === 'down') void this.launch(this.items[i]);
    }
  }

  // ------------------------------------------------ the picture

  tick(dt: number) {
    let news = this.changed;
    this.changed = false;
    if (this.booting >= 0) {
      this.booting += dt;
      if (this.booting > BOOT) this.booting = -1;
      news = true;
    }
    if (this.failed > 0 && (this.failed -= dt) <= 0) news = true;
    if (this.game) {
      if (this.list || scores.asks) return news;
      if (this.ended && (this.ended.wait -= dt) <= 0) {
        const { value } = this.ended;
        this.ended = null;
        if (scores.link) this.finish(value);
        return true;
      }
      if (this.game.tick(dt, this.feel())) news = true;
    } else if (this.time !== this.around.time()) news = true;
    return news;
  }
  draw() {
    const { g, w, h } = this;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalAlpha = 1;
    this.time = this.around.time();
    if (this.booting >= 0) {
      this.boot();
      return;
    }
    if (this.game) {
      g.save();
      this.game.draw(g);
      g.restore();
      if (this.list) this.best(this.list);
      else if (scores.asks) {
        g.fillStyle = 'rgb(10 16 20 / 60%)';
        g.fillRect(0, 0, w, h);
      }
      if (this.arrow.on && this.game.mouse) this.pointer();
      return;
    }
    g.drawImage(this.back, 0, 0);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    this.items.forEach((t, i) => {
      const here = i === this.at;
      const { x, y } = t;
      if (!t.game) {
        g.fillStyle = 'rgb(16 24 28 / 62%)';
        g.fillRect(0, h - BAR, w, BAR);
        g.fillStyle = here ? '#ffe2b2' : 'rgb(255 255 255 / 13%)';
        g.beginPath();
        g.roundRect(x, y, t.w, t.h, 8);
        g.fill();
        g.fillStyle = here ? '#22251f' : '#f4f1ea';
        g.font = `600 17px ${FONT}`;
        g.fillText('Switch off', x + t.w / 2, y + t.h / 2 + 1);
        return;
      }
      g.fillStyle = 'rgb(14 22 28 / 30%)';
      g.beginPath();
      g.roundRect(x + 3, y + 7, t.w, t.h, 24);
      g.fill();
      g.fillStyle = '#1d2a33';
      g.beginPath();
      g.roundRect(x, y, t.w, t.h, 24);
      g.fill();
      if (here) {
        g.strokeStyle = '#ffe2b2';
        g.lineWidth = 6;
        g.stroke();
      }
      const s = Math.floor(116 / Math.max(t.art!.width, t.art!.height));
      g.imageSmoothingEnabled = false;
      g.drawImage(
        t.art!,
        Math.round(x + (t.w - t.art!.width * s) / 2),
        Math.round(y + (t.h - t.art!.height * s) / 2),
        t.art!.width * s,
        t.art!.height * s,
      );
      g.imageSmoothingEnabled = true;
      const best = BEST.get(first(t.id));
      const line = this.loading === t.id ? 'Loading' : best === undefined ? '' : `Best ${t.game.best(best)}`;
      g.shadowColor = 'rgb(0 0 0 / 70%)';
      g.shadowBlur = 6;
      g.fillStyle = '#fff';
      g.font = `650 23px ${FONT}`;
      g.fillText(t.game.name, x + t.w / 2, y + t.h + 27);
      g.font = `500 17px ${FONT}`;
      g.fillText(line, x + t.w / 2, y + t.h + 53);
      g.shadowBlur = 0;
      g.shadowColor = 'transparent';
    });
    g.fillStyle = '#f4f1ea';
    g.textAlign = 'right';
    g.font = `600 19px ${FONT}`;
    g.fillText(this.time, w - 20, h - BAR / 2 + 1);
    if (this.failed > 0) {
      g.textAlign = 'center';
      g.fillText('That did not load. Try again in a moment.', w / 2, h - BAR / 2 + 1);
    }
    if (this.arrow.on) this.pointer();
  }
  private best({ place, said, pass }: { place: number; said: string; pass: boolean }) {
    const { g, w, h } = this;
    const e = this.entry;
    const rows: Row[] = scores.lists[this.name] ?? [];
    const W = Math.min(430, w - 40);
    const H = 508;
    const x = (w - W) / 2;
    const y = (h - H) / 2;
    const line = 33;
    g.fillStyle = 'rgb(10 16 20 / 60%)';
    g.fillRect(0, 0, w, h);
    g.fillStyle = '#1d2a33';
    g.beginPath();
    g.roundRect(x, y, W, H, 18);
    g.fill();
    g.strokeStyle = 'rgb(255 226 178 / 40%)';
    g.lineWidth = 2;
    g.stroke();
    g.textBaseline = 'middle';
    g.textAlign = 'center';
    g.fillStyle = '#ffe2b2';
    g.font = `650 27px ${FONT}`;
    g.fillText(`${e.lists?.[this.name] ?? e.name}: the best`, w / 2, y + 37);
    g.fillStyle = 'rgb(244 241 234 / 75%)';
    g.font = `500 17px ${FONT}`;
    g.fillText(
      place >= 0
        ? `You are number ${place + 1}`
        : said ||
            (rows.length ? (e.less ? 'The shortest time wins' : 'The most points win') : 'Nobody is on this list yet'),
      w / 2,
      y + 67,
    );
    for (let i = 0; i < TEN; i++) {
      const r = rows[i];
      const v = y + 104 + i * line;
      const mine = i === place;
      if (mine) {
        g.fillStyle = '#ffe2b2';
        g.beginPath();
        g.roundRect(x + 14, v - line / 2 + 1, W - 28, line - 2, 7);
        g.fill();
      }
      g.fillStyle = mine ? '#22251f' : r ? '#f4f1ea' : 'rgb(244 241 234 / 28%)';
      g.font = `${mine ? 700 : 550} 20px ${FONT}`;
      g.textAlign = 'right';
      g.fillText(String(i + 1), x + 52, v + 1);
      g.fillText(r ? e.best(r[1]) : '', x + W - 28, v + 1);
      g.textAlign = 'left';
      g.fillText(r ? r[0] : '. . .', x + 70, v + 1, W - 200);
    }
    g.textAlign = 'center';
    g.fillStyle = 'rgb(244 241 234 / 75%)';
    g.font = `500 17px ${FONT}`;
    const t = this.around.touch;
    g.fillText(
      pass ? (t ? 'Tap to begin' : 'Any key to begin') : t ? 'Tap to go on' : 'E or a click to go on',
      w / 2,
      y + H - 24,
    );
  }
  private boot() {
    const { g, w, h } = this;
    const t = this.booting;
    g.fillStyle = '#0b1114';
    g.fillRect(0, 0, w, h);
    g.globalAlpha = Math.min(1, t / 0.3);
    g.strokeStyle = '#8fc27a';
    g.lineCap = 'round';
    g.lineWidth = 9;
    const x = w / 2;
    const y = h * 0.47;
    for (const [dx, tall] of [
      [-26, 34],
      [-9, 58],
      [9, 48],
      [27, 30],
    ]) {
      const k = Math.min(1, Math.max(0, t / 0.7)) * tall;
      g.beginPath();
      g.moveTo(x + dx * 0.7, y + 30);
      g.quadraticCurveTo(x + dx * 0.7, y + 30 - k * 0.6, x + dx, y + 30 - k);
      g.stroke();
    }
    g.fillStyle = '#22323a';
    g.beginPath();
    g.roundRect(x - 90, h * 0.68, 180, 6, 3);
    g.fill();
    g.fillStyle = '#ffe2b2';
    g.beginPath();
    g.roundRect(x - 90, h * 0.68, Math.max(6, 180 * Math.min(1, t / (BOOT - 0.15))), 6, 3);
    g.fill();
    g.globalAlpha = 1;
  }
  private pointer() {
    const { g } = this;
    const { x, y } = this.arrow;
    g.beginPath();
    [
      [0, 0],
      [0, 25],
      [6, 19.5],
      [10.5, 29],
      [15, 27],
      [10.8, 17.6],
      [18.5, 17.6],
    ].forEach(([a, b], i) => (i ? g.lineTo(x + a, y + b) : g.moveTo(x + a, y + b)));
    g.closePath();
    g.lineJoin = 'round';
    g.strokeStyle = '#15191b';
    g.lineWidth = 4;
    g.stroke();
    g.fillStyle = '#fff';
    g.fill();
  }
}
