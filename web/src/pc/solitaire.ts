// Solitaire on the PC of the craft room: Klondike with one-card draw. Drag cards, or click one and it goes where it fits.
import { clock, dice, type Game, type Kit } from './kit';
import { DEALS, Klondike, rank, red, suit, type Move, type Place } from './solitaire-rules';

const CW = 92;
const CH = 124;
const GAP = 12;
const TOP = 16;
const ROW = 158;
const FONT = 'system-ui, "Segoe UI", Roboto, sans-serif';
const NAMES = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K'];
const RED = '#bf2f2f';
const DARK = '#1f2a30';
const LIGHT = '#ffe2b2';
/** The hand goes on where it was when somebody looks up from the screen and comes back. */
let kept: { hand: Klondike; time: number } | null = null;
let dealt = Math.floor(Math.random() * DEALS.length);
interface Spot {
  x: number;
  y: number;
  open: boolean;
  z: number;
  place: Place | 'stock';
  count: number;
  shown: boolean;
}
interface Lying {
  x: number;
  y: number;
  flip: number;
  back: boolean;
}
interface Button {
  id: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

function shape(g: CanvasRenderingContext2D, s: number, x: number, y: number, r: number) {
  g.beginPath();
  if (s === 1) {
    g.moveTo(x, y + r);
    g.bezierCurveTo(x - r * 1.5, y - r * 0.1, x - r * 0.9, y - r * 1.15, x, y - r * 0.4);
    g.bezierCurveTo(x + r * 0.9, y - r * 1.15, x + r * 1.5, y - r * 0.1, x, y + r);
  } else if (s === 3) {
    g.moveTo(x, y - r);
    g.quadraticCurveTo(x + r * 0.3, y - r * 0.3, x + r * 0.78, y);
    g.quadraticCurveTo(x + r * 0.3, y + r * 0.3, x, y + r);
    g.quadraticCurveTo(x - r * 0.3, y + r * 0.3, x - r * 0.78, y);
    g.quadraticCurveTo(x - r * 0.3, y - r * 0.3, x, y - r);
  } else {
    if (s === 0) {
      g.moveTo(x, y - r);
      g.bezierCurveTo(x + r * 0.5, y - r * 0.4, x + r * 1.5, y + r * 0.1, x + r * 0.72, y + r * 0.56);
      g.bezierCurveTo(x + r * 0.4, y + r * 0.7, x + r * 0.1, y + r * 0.5, x, y + r * 0.3);
      g.bezierCurveTo(x - r * 0.1, y + r * 0.5, x - r * 0.4, y + r * 0.7, x - r * 0.72, y + r * 0.56);
      g.bezierCurveTo(x - r * 1.5, y + r * 0.1, x - r * 0.5, y - r * 0.4, x, y - r);
    } else
      for (const [a, b] of [
        [0, -0.5],
        [-0.5, 0.2],
        [0.5, 0.2],
      ]) {
        g.moveTo(x + (a + 0.44) * r, y + b * r);
        g.arc(x + a * r, y + b * r, r * 0.44, 0, 7);
      }
    g.moveTo(x, y);
    g.lineTo(x + r * 0.32, y + r);
    g.lineTo(x - r * 0.32, y + r);
    g.closePath();
  }
  g.fill();
}
/** The picture of every card, drawn once. The faces of the court are things from the garden. */
function print() {
  const card = (f: (g: CanvasRenderingContext2D) => void, color: string) => {
    const c = document.createElement('canvas');
    c.width = CW;
    c.height = CH;
    const g = c.getContext('2d')!;
    g.fillStyle = color;
    g.strokeStyle = 'rgb(20 30 26 / 45%)';
    g.lineWidth = 1.5;
    g.beginPath();
    g.roundRect(0.75, 0.75, CW - 1.5, CH - 1.5, 9);
    g.fill();
    g.stroke();
    f(g);
    return c;
  };
  const faces = Array.from({ length: 52 }, (_, c) =>
    card(g => {
      const color = red(c) ? RED : DARK;
      const s = suit(c);
      const r = rank(c);
      g.fillStyle = color;
      g.font = `700 25px ${FONT}`;
      g.textBaseline = 'middle';
      g.textAlign = 'left';
      g.letterSpacing = r === 9 ? '-3px' : '0px';
      g.fillText(NAMES[r], 7, 17);
      shape(g, s, CW - 17, 16, 9.5);
      if (r < 10) {
        shape(g, s, CW / 2, CH * 0.62, r ? 25 : 33);
        return;
      }
      const x = CW / 2;
      const y = CH * 0.6;
      g.fillStyle = red(c) ? '#f7dcd2' : '#d9e4e2';
      g.beginPath();
      g.roundRect(12, 36, CW - 24, CH - 46, 7);
      g.fill();
      g.fillStyle = color;
      g.strokeStyle = color;
      g.lineWidth = 4;
      g.lineCap = 'round';
      if (r === 12) {
        g.beginPath();
        g.moveTo(x - 23, y + 17);
        g.lineTo(x - 26, y - 13);
        g.lineTo(x - 11, y + 1);
        g.lineTo(x, y - 21);
        g.lineTo(x + 11, y + 1);
        g.lineTo(x + 26, y - 13);
        g.lineTo(x + 23, y + 17);
        g.closePath();
        g.fill();
        g.fillStyle = LIGHT;
        g.fillRect(x - 21, y + 8, 42, 4);
      } // a crown
      else if (r === 11) {
        for (let i = 0; i < 6; i++) {
          const a = (i * Math.PI) / 3;
          g.beginPath();
          g.ellipse(x + Math.cos(a) * 13, y - 4 + Math.sin(a) * 13, 10, 7.5, a, 0, 7);
          g.fill();
        }
        g.fillStyle = '#eab64a';
        g.beginPath();
        g.arc(x, y - 4, 8, 0, 7);
        g.fill();
        g.beginPath();
        g.moveTo(x, y + 18);
        g.lineTo(x, y + 29);
        g.stroke();
      } // a flower
      else {
        g.beginPath();
        g.moveTo(x - 13, y - 9);
        g.lineTo(x + 13, y - 9);
        g.lineTo(x + 16, y + 20);
        g.lineTo(x - 16, y + 20);
        g.closePath();
        g.fill();
        g.beginPath();
        g.moveTo(x + 14, y + 8);
        g.lineTo(x + 27, y - 9);
        g.stroke();
        g.beginPath();
        g.arc(x - 13, y + 4, 12, Math.PI * 0.55, Math.PI * 1.55);
        g.stroke();
        g.beginPath();
        g.moveTo(x + 22, y - 13);
        g.lineTo(x + 31, y - 7);
        g.stroke();
      } // a watering can
    }, '#fbf8f0'),
  );
  const back = card(g => {
    g.fillStyle = '#2f5d73';
    g.beginPath();
    g.roundRect(6, 6, CW - 12, CH - 12, 6);
    g.fill();
    g.save();
    g.clip();
    g.fillStyle = '#5b8ea0';
    for (let y = 0; y < 9; y++)
      for (let x = 0; x < 6; x++) {
        g.beginPath();
        g.ellipse(12 + x * 17 + (y % 2) * 8.5, 10 + y * 14, 7, 3, y % 2 ? 0.8 : -0.8, 0, 7);
        g.fill();
      }
    g.restore();
  }, '#fbf8f0');
  return { faces, back };
}

export class Solitaire implements Game {
  readonly mouse = true;
  readonly keys = /^Key[UHN]$/;
  readonly hints: [string, string][];
  hand: Klondike;
  private time: number;
  private pics = print();
  private lying: Lying[] = [];
  private spotsOf: Spot[] = [];
  private left: number;
  private buttons: Button[];
  private changed = true;
  private hold: {
    cards: number[];
    from: Place;
    x: number;
    y: number;
    dx: number;
    dy: number;
    dragged: boolean;
  } | null = null;
  private shine: { move: Move; left: number } | null = null;
  private note = '';
  private noteLeft = 0;
  private put = 0;
  private done = -1;
  private petals: { x: number; y: number; v: number; a: number; c: string }[] = [];
  private second = -1;

  constructor(private kit: Kit) {
    const { w } = kit;
    const side = Math.min(248, w - 7 * CW - 6 * GAP - 30);
    this.left = Math.round((w - side - 7 * CW - 6 * GAP) / 2);
    const x = w - side - 4;
    const bw = side - 14;
    this.hints = kit.touch
      ? []
      : [
          ['E', 'Play the card'],
          ['U', 'Undo'],
          ['H', 'Hint'],
        ];
    this.buttons = [
      ['undo', 'Undo'],
      ['hint', 'Hint'],
      ['new', 'New deal'],
    ].map(([id, label], i) => ({ id, label, x, y: 210 + i * 66, w: bw, h: 54 }));
    if (kept) {
      this.hand = kept.hand;
      this.time = kept.time;
      this.settle(true);
    } else {
      this.hand = null!;
      this.time = 0;
      this.deal();
    }
  }
  private deal() {
    dealt = (dealt + 1 + Math.floor(Math.random() * (DEALS.length - 1))) % DEALS.length;
    this.hand = new Klondike(dice(DEALS[dealt]));
    this.time = 0;
    this.done = -1;
    this.petals = [];
    this.shine = null;
    this.note = '';
    this.hold = null;
    const { stock } = this.places();
    this.lying = Array.from({ length: 52 }, () => ({ x: stock[0], y: stock[1], flip: 0, back: false }));
    this.settle(this.kit.calm);
    this.kit.chip.burst(0.25, { from: 5000, to: 900, loud: 0.5 });
  }
  private places() {
    const x = (i: number) => this.left + i * (CW + GAP);
    return { x, stock: [x(0), TOP], waste: [x(1), TOP], goal: (i: number) => [x(3 + i), TOP] };
  }
  /** Works out where every card belongs. at once: puts it there. */
  private settle(now = false) {
    const { hand, kit } = this;
    const at = this.places();
    const out: Spot[] = [];
    const pile = (cards: number[], place: Place | 'stock', x: number, y: number, open: boolean) =>
      cards.forEach((c, i) => {
        out[c] = { x, y, open, z: i, place, count: 1, shown: i >= cards.length - 2 };
      });
    pile(hand.stock, 'stock', at.stock[0], at.stock[1], false);
    pile(hand.waste, 'waste', at.waste[0], at.waste[1], true);
    hand.goals.forEach((g, i) => {
      const [x, y] = at.goal(i);
      pile(g, `g${i}`, x, y, true);
    });
    for (let t = 0; t < 7; t++) {
      const d = hand.down[t];
      const u = hand.up[t];
      const step = Math.min(30, (kit.h - ROW - CH - 10 - d.length * 9) / Math.max(1, u.length - 1));
      d.forEach((c, i) => {
        out[c] = { x: at.x(t), y: ROW + i * 9, open: false, z: i, place: `t${t}`, count: 0, shown: true };
      });
      u.forEach((c, i) => {
        out[c] = {
          x: at.x(t),
          y: ROW + d.length * 9 + i * step,
          open: true,
          z: 20 + i,
          place: `t${t}`,
          count: u.length - i,
          shown: true,
        };
      });
    }
    this.spotsOf = out;
    this.changed = true;
    if (now) this.lying = out.map(s => ({ x: s.x, y: s.y, flip: +s.open, back: false }));
    kept = { hand, time: this.time };
  }

  // ------------------------------------------------ playing

  private did(goal: boolean) {
    this.shine = null;
    this.noteLeft = 0;
    this.settle(this.kit.calm);
    if (goal)
      this.kit.chip.tone(520 + ((22 * this.hand.goals.reduce((n, g) => n + g.length, 0)) % 500), 0.12, {
        shape: 'triangle',
      });
    else this.kit.chip.burst(0.05, { from: 4500, to: 1200, loud: 0.8 });
    if (this.hand.won) this.finish();
    else if (!this.hand.hint()) this.say('No helpful move is left');
  }
  private finish() {
    this.done = 0;
    this.kit.best.set(Math.max(1, Math.floor(this.time)));
    kept = null;
    this.kit.chip.tune([523, 659, 784, 1047, 784, 1047], 0.13, { shape: 'triangle' });
  }
  private say(note: string) {
    this.note = note;
    this.noteLeft = 5;
    this.changed = true;
  }
  private no() {
    this.kit.chip.tone(170, 0.09, { shape: 'triangle', loud: 0.7 });
  }
  private go(from: Place, to: Place | null, count: number) {
    if (to && this.hand.move(from, to, count)) {
      this.did(to[0] === 'g');
      return true;
    }
    return false;
  }
  private choose(id: string) {
    const { hand } = this;
    if (id === 'new') {
      this.kit.chip.tone(500, 0.05);
      this.deal();
    } else if (this.done >= 0) return;
    else if (id === 'undo') {
      if (hand.undo()) {
        this.noteLeft = 0;
        this.shine = null;
        this.settle(this.kit.calm);
        this.kit.chip.burst(0.05, { from: 2500, to: 900, loud: 0.8 });
      } else this.no();
    } else {
      const move = hand.hint();
      if (move) {
        this.shine = { move, left: 2.2 };
        this.kit.chip.tone(620, 0.07, { shape: 'triangle' });
      } else {
        this.no();
        this.say('No helpful move is left');
      }
      this.changed = true;
    }
  }
  press(what: string) {
    if (what === 'KeyU') this.choose('undo');
    if (what === 'KeyH') this.choose('hint');
    if (what === 'KeyN') this.choose('new');
  }
  /** The card, pile, or button at a place. */
  private hit(x: number, y: number): { card: number } | { stock: true } | { button: string } | null {
    for (const b of this.buttons)
      if (x > b.x && x < b.x + b.w && y > b.y - 5 && y < b.y + b.h + 5) return { button: b.id };
    const { stock } = this.places();
    if (x > stock[0] - 4 && x < stock[0] + CW + 4 && y < stock[1] + CH + 6) return { stock: true };
    let card = -1;
    let z = -1;
    this.spotsOf.forEach((s, c) => {
      if (s.open && s.z > z && x > s.x - 4 && x < s.x + CW + 4 && y > s.y && y < s.y + CH) {
        card = c;
        z = s.z;
      }
    });
    return card < 0 ? null : { card };
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    const { hand, hold } = this;
    if (what === 'down') {
      const h = this.hit(x, y);
      this.hold = null;
      if (!h) return;
      if ('button' in h) {
        this.choose(h.button);
        return;
      }
      if (this.done >= 0 || this.finishing) return;
      if ('stock' in h) {
        if (hand.draw()) this.did(false);
        else this.no();
        return;
      }
      const s = this.spotsOf[h.card];
      const from = s.place as Place;
      this.hold = { cards: hand.cards(from, s.count), from, x, y, dx: x - s.x, dy: y - s.y, dragged: false };
    } else if (what === 'move' && hold) {
      if (!hold.dragged && Math.hypot(x - hold.x, y - hold.y) > 7) hold.dragged = true;
      if (hold.dragged) {
        hold.x = x;
        hold.y = y;
        this.changed = true;
      }
    } else if (what === 'up' && hold) {
      this.hold = null;
      const n = hold.cards.length;
      if (!hold.dragged) {
        if (!this.go(hold.from, hand.best(hold.from, n), n)) this.no();
        return;
      }
      // The place it covers most
      const cx = x - hold.dx;
      const cy = y - hold.dy;
      const at = this.places();
      let to: Place | null = null;
      let most = 300;
      const over = (px: number, py: number, high: number, place: Place) => {
        const a = Math.max(0, CW - Math.abs(cx - px)) * Math.max(0, Math.min(cy + CH, py + high) - Math.max(cy, py));
        if (a > most && hand.may(hold.from, place, n)) {
          most = a;
          to = place;
        }
      };
      for (let i = 0; i < 4; i++) {
        const [px, py] = at.goal(i);
        over(px, py, CH, `g${i}`);
      }
      for (let t = 0; t < 7; t++) over(at.x(t), ROW, this.kit.h - ROW, `t${t}`);
      for (const c of hold.cards) this.lying[c].back = true;
      if (!this.go(hold.from, to, n)) this.changed = true;
    }
  }
  /** For the arrow keys: every card that can be used, the pile, and the buttons. */
  spots(): [number, number][] {
    const { stock, x } = this.places();
    const out: [number, number][] = [
      [stock[0] + CW / 2, stock[1] + CH / 2],
      ...this.buttons.map(b => [b.x + b.w / 2, b.y + b.h / 2] as [number, number]),
    ];
    this.spotsOf.forEach((s, c) => {
      if (!s.open || !s.shown) return;
      const { place } = s;
      if (place[0] === 't') {
        const u = this.hand.up[+place[1]];
        const top = s.count === 1;
        out.push([x(+place[1]) + CW / 2, top ? s.y + 60 : (s.y + this.spotsOf[u[u.length - s.count + 1]].y) / 2]);
      } else if (this.hand.cards(place as Place)[0] === c) out.push([s.x + CW / 2, s.y + CH / 2]);
    });
    return out;
  }
  private get finishing() {
    return this.hand.clear && !this.hand.won;
  }

  // ------------------------------------------------ the picture

  tick(dt: number) {
    const { hand } = this;
    if (hand.moves && this.done < 0) {
      this.time += dt;
      if (kept) kept.time = this.time;
    }
    const s = Math.floor(this.time);
    let news = this.changed || s !== this.second;
    this.second = s;
    this.changed = false;
    this.lying.forEach((l, c) => {
      const t = this.spotsOf[c];
      const k = 1 - Math.exp(-dt * 17);
      const dx = t.x - l.x;
      const dy = t.y - l.y;
      if (dx || dy) {
        if (Math.hypot(dx, dy) < 0.7) {
          l.x = t.x;
          l.y = t.y;
          l.back = false;
        } else {
          l.x += dx * k;
          l.y += dy * k;
        }
        news = true;
      }
      if (l.flip !== +t.open) {
        l.flip = Math.min(1, Math.max(0, l.flip + (t.open ? dt : -dt) * 6));
        news = true;
      }
    });
    if (this.shine && (this.shine.left -= dt) <= 0) {
      this.shine = null;
      news = true;
    }
    if (this.noteLeft > 0 && (this.noteLeft -= dt) <= 0) news = true;
    if (this.finishing && (this.put += dt) > 0.11) {
      this.put = 0;
      for (const from of ['waste', 't0', 't1', 't2', 't3', 't4', 't5', 't6'] as Place[]) {
        const to = hand.best(from);
        if (to?.[0] === 'g') {
          this.go(from, to, 1);
          break;
        }
      }
    }
    if (this.done >= 0) {
      this.done += dt;
      if (!this.kit.calm && this.done < 5 && this.petals.length < 90)
        this.petals.push({
          x: Math.random() * this.kit.w,
          y: -20,
          v: 70 + Math.random() * 90,
          a: Math.random() * 6,
          c: ['#f2a7b5', '#ffe2b2', '#fff', '#e98c6a'][this.petals.length % 4],
        });
      for (const p of this.petals) {
        p.y += p.v * dt;
        p.a += dt * 2;
        p.x += Math.sin(p.a) * 30 * dt;
      }
      this.petals = this.petals.filter(p => p.y < this.kit.h + 20);
      if (this.petals.length) news = true;
    }
    return news;
  }
  private card(g: CanvasRenderingContext2D, c: number, x: number, y: number, flip = 1) {
    const { faces, back } = this.pics;
    const pic = flip > 0.5 ? faces[c] : back;
    const k = Math.max(0.04, Math.abs(1 - 2 * flip));
    if (k > 0.99) g.drawImage(pic, Math.round(x), Math.round(y));
    else g.drawImage(pic, x + (CW * (1 - k)) / 2, y, CW * k, CH);
  }
  draw(g: CanvasRenderingContext2D) {
    const {
      hand,
      hold,
      kit: { w, h },
    } = this;
    const at = this.places();
    g.fillStyle = '#2c6650';
    g.fillRect(0, 0, w, h);
    g.fillStyle = '#255844';
    g.fillRect(this.buttons[0].x - 14, 0, w, h);
    g.lineWidth = 2.5;
    g.strokeStyle = 'rgb(255 255 255 / 22%)';
    const frame = (x: number, y: number) => {
      g.beginPath();
      g.roundRect(x + 1, y + 1, CW - 2, CH - 2, 9);
      g.stroke();
    };
    frame(at.stock[0], at.stock[1]);
    if (!hand.stock.length && hand.waste.length) {
      g.beginPath();
      g.arc(at.stock[0] + CW / 2, at.stock[1] + CH / 2, 21, 0.6, 5.6);
      g.stroke();
      const a = 5.6;
      const ax = at.stock[0] + CW / 2 + 21 * Math.cos(a);
      const ay = at.stock[1] + CH / 2 + 21 * Math.sin(a);
      g.beginPath();
      g.moveTo(ax - 12, ay);
      g.lineTo(ax + 1, ay + 2);
      g.lineTo(ax + 3, ay - 12);
      g.stroke();
    }
    for (let i = 0; i < 4; i++) {
      const [x, y] = at.goal(i);
      frame(x, y);
      g.fillStyle = 'rgb(255 255 255 / 20%)';
      g.font = `700 40px ${FONT}`;
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.fillText('A', x + CW / 2, y + CH / 2 + 2);
    }
    for (let t = 0; t < 7; t++) frame(at.x(t), ROW);
    const held = new Set(hold?.dragged ? hold.cards : []);
    const order = this.spotsOf
      .map((s, c) => ({ c, s, l: this.lying[c], far: Math.hypot(s.x - this.lying[c].x, s.y - this.lying[c].y) > 3 }))
      .filter(o => !held.has(o.c) && (o.s.shown || o.far))
      .sort((a, b) => +a.far - +b.far || a.s.z - b.s.z);
    for (const { c, l } of order) this.card(g, c, l.x, l.y, l.flip);
    if (this.shine) {
      const { move } = this.shine;
      const glow = (x: number, y: number, high: number) => {
        g.strokeStyle = LIGHT;
        g.lineWidth = 6;
        g.beginPath();
        g.roundRect(x - 1, y - 1, CW + 2, high + 2, 10);
        g.stroke();
      };
      if (move.from === 'stock') glow(at.stock[0], at.stock[1], CH);
      else {
        const cs = hand.cards(move.from, move.count);
        const a = this.spotsOf[cs[0]];
        const b = this.spotsOf[cs.at(-1)!];
        const to =
          move.to[0] === 'g'
            ? at.goal(+move.to[1])
            : [at.x(+move.to[1]), hand.up[+move.to[1]].length ? this.spotsOf[hand.up[+move.to[1]].at(-1)!].y : ROW];
        glow(a.x, a.y, b.y - a.y + CH);
        glow(to[0], to[1], CH);
      }
    }
    if (hold?.dragged) {
      const step = 28;
      const x = hold.x - hold.dx;
      const y = hold.y - hold.dy;
      g.fillStyle = 'rgb(0 0 0 / 28%)';
      g.beginPath();
      g.roundRect(x + 6, y + 9, CW, CH + step * (hold.cards.length - 1), 10);
      g.fill();
      hold.cards.forEach((c, i) => {
        this.card(g, c, x, y + i * step);
        Object.assign(this.lying[c], { x, y: y + i * step });
      });
    }
    const { x, w: bw } = this.buttons[0];
    const best = this.kit.best.get();
    g.textAlign = 'left';
    g.textBaseline = 'alphabetic';
    g.fillStyle = 'rgb(255 255 255 / 72%)';
    g.font = `500 19px ${FONT}`;
    g.fillText('Time', x, 40);
    g.fillText('Moves', x, 112);
    if (best !== null) g.fillText(`Best ${clock(best)}`, x, 190);
    g.fillStyle = '#fff';
    g.font = `650 33px ${FONT}`;
    g.fillText(clock(this.time), x, 74);
    g.fillText(String(hand.moves), x, 146);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    for (const b of this.buttons) {
      g.globalAlpha = (b.id === 'undo' && !hand.undoable) || (b.id !== 'new' && this.done >= 0) ? 0.45 : 1;
      g.fillStyle = b.id === 'new' && this.done >= 0 ? LIGHT : '#f1ecdf';
      g.beginPath();
      g.roundRect(b.x, b.y, b.w, b.h, 9);
      g.fill();
      g.fillStyle = DARK;
      g.font = `650 21px ${FONT}`;
      g.fillText(b.label, b.x + b.w / 2, b.y + b.h / 2 + 1);
    }
    g.globalAlpha = 1;
    if (this.noteLeft > 0) {
      g.fillStyle = LIGHT;
      g.font = `600 18px ${FONT}`;
      const words = this.note.split(' ');
      const lines = [''];
      for (const word of words) {
        if (g.measureText(`${lines.at(-1)} ${word}`).width > bw) lines.push(word);
        else lines[lines.length - 1] = `${lines.at(-1)} ${word}`.trim();
      }
      lines.forEach((l, i) => g.fillText(l, x + bw / 2, 436 + i * 24));
    }
    for (const p of this.petals) {
      g.fillStyle = p.c;
      g.beginPath();
      g.ellipse(p.x, p.y, 9, 5, p.a, 0, 7);
      g.fill();
    }
    if (this.done >= 0) {
      const cx = this.left + (7 * CW + 6 * GAP) / 2;
      g.fillStyle = 'rgb(16 30 26 / 82%)';
      g.beginPath();
      g.roundRect(cx - 220, 240, 440, 150, 18);
      g.fill();
      g.fillStyle = LIGHT;
      g.font = `700 40px ${FONT}`;
      g.fillText('All put away', cx, 290);
      g.fillStyle = '#fff';
      g.font = `500 23px ${FONT}`;
      g.fillText(`${clock(this.time)} and ${hand.moves} moves`, cx, 340);
    }
  }
}
export const start = (kit: Kit) => new Solitaire(kit);
