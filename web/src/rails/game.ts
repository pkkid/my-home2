// Playing the train game at the dining table: the eyes go over the board, the pointer or a finger takes cards, chooses a line, and pays for it. The computers think in the service.
// table.ts loads this when the game comes out of its box, web/server/rails-table.ts says how it stands, and panel.ts shows the hand, the tickets, the score, and the help.
import * as THREE from 'three/webgpu';
import { ANY, CITIES, LAST, open as free, POINTS, ROUTES, TICKETS, ways } from '../../server/rails';
import { type Mine, RailsTable, type RailsTold } from '../../server/rails-table';
import { calm, touch } from '../engine/controls';
import { Board, ease, type Gaze, UP } from '../dining/board';
import { COMPUTER } from '../../server/seats';
import { LONG, middle, routeAt, SLOTS, TOWNS } from './layout';
import { LOADS, WORDS } from './paint';
import { Panel } from './panel';
import {
  CARDS,
  COLORS as COLOR,
  DECK,
  face,
  GLOWS,
  LEFT,
  NAMES,
  Pieces,
  RINGS,
  ROWS,
  THICK,
  TICKETS as PILE,
  tint,
  USED,
  WAGONS,
  WIDE,
} from './pieces';
import type { RailTable } from './table';

const FOV = 44;
/** A wooden car on its way to the line it was built for. */
interface Wagon {
  who: number;
  from: THREE.Vector3;
  to: THREE.Vector3;
  turn: number;
  long: number;
  t: number;
  wait: number;
}
/** An open card that somebody takes, or a new one that comes from the pile. */
interface Flight {
  k: number;
  from: [number, number];
  to: [number, number];
  t: number;
}
const m4 = new THREE.Matrix4();
const q4 = new THREE.Quaternion();
const s3 = new THREE.Vector3();
const v3 = new THREE.Vector3();
const NOTHING: Mine = { hand: Array(9).fill(0), tickets: [], offer: [] };
export const routeName = (r: number) => `${CITIES[ROUTES[r][0]][0]} to ${CITIES[ROUTES[r][1]][0]}`;

export class Game extends Board<RailsTold, RailTable, Pieces> {
  readonly panel: Panel;
  /** The line that is chosen, or -1, and which way of paying for it. */
  route = -1;
  way = 0;
  /** Tickets on offer that are to be kept. */
  readonly keeps = new Set<number>();
  /** The ticket below the pointer in the panel, or -1. */
  shows = -1;
  private wagons: Wagon[] = [];
  private flights: Flight[] = [];
  private sent = -1;
  private over = -1;

  constructor(at: RailTable) {
    super(at, new Pieces(at.world, at.center, at.turn), {
      css: 'rails',
      names: NAMES,
      slant: 0.95,
      zoom: [0.8, 4],
      fov: FOV,
      from: RailsTable.from,
    });
    this.panel = new Panel(this);
  }
  get own(): Mine {
    return this.told.mine ?? NOTHING;
  }
  /** It is this visitor's turn, and they have not chosen yet. */
  get mine() {
    const t = this.told;
    return t.phase === 'on' && t.turn === this.me && this.me >= 0 && this.sent !== t.n && !this.own.offer.length;
  }
  /** Tickets lie in front of this visitor. */
  get picking() {
    return this.own.offer.length > 0;
  }
  get least() {
    return this.told.phase === 'pick' ? 2 : 1;
  }

  // ---------------------------------------------- what every board needs, see board.ts

  protected packed() {
    this.wagons = [];
    this.flights = [];
  }
  protected heard(t: RailsTold, was: RailsTold | null, quick: boolean) {
    const fresh = !was?.up || was.n > t.n || was.phase === 'set' || was.seats.length !== t.seats.length;
    if (fresh) {
      this.wagons = [];
      this.reach.pan.set(0, 0);
      this.panel.fresh();
    }
    t.owner.forEach((who, r) => {
      if (who < 0 || (!fresh && was!.owner[r] === who)) return;
      SLOTS[r].forEach((s, i) => {
        const to = new THREE.Vector3(LEFT + s.x, THICK, s.y);
        const still = quick || fresh || calm;
        this.wagons.push({
          who,
          from: still ? to : this.home(who),
          to,
          turn: s.turn,
          long: LONG[r],
          t: still ? 1 : 0,
          wait: i * 0.13,
        });
      });
    });
    const { did } = t;
    if (!fresh && did && t.n !== was!.n) {
      if (did.who !== this.me && this.busy)
        this.story.tell(
          `${this.last}.${did.what === 'claim' ? ` ${POINTS[ROUTES[did.route!][2]]} ${POINTS[ROUTES[did.route!][2]] === 1 ? 'point' : 'points'}.` : ''}`,
          COLOR[did.who],
        );
      if (did.what === 'card') {
        if (!calm) {
          if (did.slot! >= 0)
            this.flights.push(
              { k: did.card!, from: ROWS(did.slot!), to: this.edge(did.who), t: 0 },
              { k: 9, from: DECK, to: ROWS(did.slot!), t: -0.35 },
            );
          else this.flights.push({ k: 9, from: DECK, to: this.edge(did.who), t: 0 });
        }
        this.sound('rug', 1.9, 0.4);
      } else if (did.what === 'look') this.sound('rug', 1.5, 0.45);
      else if (did.what === 'claim')
        this.panel.praise(
          `+${POINTS[ROUTES[did.route!][2]]}`,
          routeName(did.route!),
          did.who,
          this.at3(...middle(did.route!)),
        );
    }
    if (t.n !== was?.n || t.phase !== was?.phase || t.turn !== was?.turn) {
      this.sent = -1;
      if (this.mine && was?.phase === 'on' && was.turn !== t.turn && this.busy && this.story.busy)
        this.story.tell('Your turn', COLOR[this.me]);
      if (!this.mine || (this.route >= 0 && !this.payable(this.route).length)) this.route = -1;
    }
    for (const k of this.keeps) if (!this.own.offer.includes(k)) this.keeps.delete(k);
    if (t.phase === 'over' && was && was.phase !== 'over' && was.phase !== 'set') {
      this.panel.end();
      if (this.busy) this.sound('click', 0.6, 0.7);
    }
  }
  protected arrive(from: THREE.Vector3) {
    this.pieces.face(from.z >= 0);
  }
  protected drop() {
    this.route = this.over = this.shows = -1;
  }
  protected special(code: string) {
    if (/^Digit[1-6]$/.test(code)) this.take(code === 'Digit6' ? -1 : +code[5] - 1);
    else if (code === 'KeyR' || code === 'MouseRight') {
      const n = this.pays().length;
      if (n) {
        this.way = (this.way + 1) % n;
        this.panel.draw();
      }
    } else return false;
    return true;
  }
  protected undoes() {
    if (this.route < 0) return false;
    this.pick(-1);
    return true;
  }
  protected ground(up = THICK) {
    return super.ground(up);
  }
  protected seen(p: THREE.Vector3) {
    return { x: p.x - LEFT, y: p.z };
  }
  protected get hushed() {
    return super.hushed || this.picking;
  }
  get line() {
    if (this.panel.helping) return '<span>How to play</span>';
    if (this.route >= 0) return `<span>${routeName(this.route)}</span>`;
    if (this.over >= 0 && !touch) {
      const [, , long, c] = ROUTES[this.over];
      const w = this.why(this.over);
      return `<span>${routeName(this.over)}: ${w || `${long} ${long === 1 ? 'card' : 'cards'}, ${WORDS[c]}, ${POINTS[long]} ${POINTS[long] === 1 ? 'point' : 'points'}`}</span>`;
    }
    return super.line;
  }
  /** The whole board between the panel at the right and the cards at the bottom. On phones held upright it lies between the list above and the cards below. Two fingers bring it closer, and one moves it. The view gets wider there instead of higher, because of the lamp over the table. */
  protected gaze(camera: THREE.PerspectiveCamera, slim: boolean, dt: number): Gaze {
    const fov = slim ? Math.min(112, (Math.atan(0.55 / 0.9 / camera.aspect) * 360) / Math.PI) : FOV;
    const half = Math.tan((fov * Math.PI) / 360);
    const a = THREE.MathUtils.degToRad(slim ? 74 : 71);
    const wide = slim ? 1.1 : 1.12;
    const deep = 0.72;
    const room = slim ? 1 : 0.82;
    const { pan, zoom } = this.reach;
    const far = (this.far =
      Math.max(wide / 2 / (half * camera.aspect * room), slim ? 0 : deep / 2 / (half * 0.8)) /
      Math.max(zoom, slim ? 1 : 0));
    if (this.busy && !touch && zoom > 1.05 && !this.panel.covers(this.cursor.x, this.cursor.y))
      this.reach.push(this.cursor, far * 0.6 * dt, 10);
    pan.x = THREE.MathUtils.clamp(pan.x, -0.55, 0.75);
    pan.y = THREE.MathUtils.clamp(pan.y, -0.35, 0.35);
    const span = far * half;
    const aim = new THREE.Vector3(
      LEFT + 0.005 + pan.x + (slim ? 0 : span * camera.aspect * 0.17),
      0,
      pan.y + span * (slim ? 0.12 : 0.23),
    );
    const eye = new THREE.Vector3(aim.x, Math.sin(a) * far, aim.z + Math.cos(a) * far);
    return { eye, aim, fov };
  }
  protected move(dt: number) {
    let any = this.flights.length > 0;
    for (const w of this.wagons)
      if (w.t < 1) {
        if (w.wait > 0) {
          w.wait -= dt;
          continue;
        }
        w.t = Math.min(1, w.t + dt / 0.55);
        any = true;
        if (w.t >= 1) this.sound('click', 0.8 + Math.random() * 0.15, 0.32);
      }
    for (const f of this.flights) f.t += dt / 0.5;
    this.flights = this.flights.filter(f => f.t < 1);
    if (this.busy && !touch) {
      this.aimAt();
      const shows = this.panel.hover(this.cursor.x, this.cursor.y);
      if (shows !== this.shows) {
        this.shows = shows;
        this.dirty = true;
      }
    }
    return any;
  }

  /** Where the cars of a player come from, and where their cards go: a corner of the table each. */
  private edge(who: number): [number, number] {
    return who === this.me
      ? [-0.1, 0.5]
      : ([
          [-0.85, -0.3],
          [-0.85, 0.3],
          [0.85, -0.3],
          [0.85, 0.3],
        ][who] as [number, number]);
  }
  private home(who: number) {
    const [x, z] = this.edge(who);
    return new THREE.Vector3(x, 0.05, z);
  }
  private at3(x: number, y: number) {
    return new THREE.Vector3(LEFT + x, THICK, y);
  }

  /** Writes all shapes again. */
  protected write() {
    const { pieces: p } = this;
    const t = this.told;
    const lying = (x: number, y: number, z: number, turn: number, w: number, d: number) =>
      m4.compose(v3.set(x, y, z), q4.setFromAxisAngle(UP, -turn), s3.set(w, 1, d));
    let k = 0;
    for (const w of this.wagons) {
      if (k >= WAGONS) break;
      const e = ease(Math.max(0, Math.min(1, w.t)));
      const at = new THREE.Vector3().lerpVectors(w.from, w.to, e);
      at.y += Math.sin(Math.PI * e) * 0.09;
      p.cars.set(k, m4.compose(at, q4.setFromAxisAngle(UP, -w.turn), s3.set(w.long / 0.0292, 1, 1)), tint(w.who));
      p.soft.set(k++, w.t >= 1 ? lying(w.to.x, THICK + 0.0004, w.to.z, w.turn, w.long * 1.12, 0.0125) : null);
    }
    for (let i = k; i < WAGONS; i++) {
      p.cars.set(i, null);
      p.soft.set(i, null);
    }
    // The cards beside the board
    let c = 0;
    const lay = (f: number, x: number, z: number, high: number, up = 0, turn = 0) => {
      if (c >= CARDS) return;
      p.cards.set(c, m4.compose(v3.set(x, up, z), q4.setFromAxisAngle(UP, turn), s3.set(1, high, 1)), face(f));
      p.soft.set(WAGONS + c++, up ? null : lying(x, 0.0004, z, -turn, WIDE * 1.12, (WIDE / 1.55) * 1.16));
    };
    const coming = this.flights.filter(f => f.k === 9 && f.from === DECK && f.t < 1).map(f => f.to[1]);
    if (t.up && t.phase !== 'set') {
      t.row.forEach((f, i) => {
        const [x, z] = ROWS(i);
        if (f >= 0 && !coming.includes(z)) lay(f, x, z, 0.0008, 0, Math.sin(i * 5 + f) * 0.02);
      });
      if (t.deck) lay(9, ...DECK, 0.0008 + t.deck * 0.00028);
      if (t.pile) lay(10, ...PILE, 0.0008 + t.pile * 0.0003);
      const used = this.used;
      if (used >= 0) lay(used, ...USED, 0.0012, 0, 0.07);
    }
    for (const f of this.flights)
      if (f.t > 0) {
        const e = ease(Math.min(1, f.t));
        lay(
          f.k,
          f.from[0] + (f.to[0] - f.from[0]) * e,
          f.from[1] + (f.to[1] - f.from[1]) * e,
          0.0008,
          0.012 + Math.sin(Math.PI * e) * 0.07,
        );
      }
    for (; c < CARDS; c++) {
      p.cards.set(c, null);
      p.soft.set(WAGONS + c, null);
    }
    // What glows: the chosen line, the one below the pointer, and quietly every line that could be paid for now
    let g = 0;
    const shine = (r: number, wide: number) => {
      for (const s of SLOTS[r])
        if (g < GLOWS)
          p.glow.set(g++, lying(LEFT + s.x, THICK + 0.0009, s.y, s.turn, LONG[r] + wide, 0.0092 + wide), (u, v) => [
            u,
            v,
          ]);
    };
    if (this.busy && this.mine && !t.drawn) {
      if (this.route < 0)
        for (let r = 0; r < ROUTES.length; r++) if (r !== this.over && this.payable(r).length) shine(r, 0.006);
    }
    if (this.busy) for (const r of new Set([this.over, this.route])) if (r >= 0) shine(r, 0.013);
    for (; g < GLOWS; g++) p.glow.set(g, null);
    // Rings around the towns of the tickets that somebody thinks about
    const towns = new Set<number>();
    if (this.busy) {
      for (const q of this.shows >= 0 ? [this.shows] : this.picking ? this.own.offer : []) {
        towns.add(TICKETS[q][0]);
        towns.add(TICKETS[q][1]);
      }
      if (this.over >= 0 || this.route >= 0)
        for (const r of [this.over, this.route])
          if (r >= 0) {
            towns.add(ROUTES[r][0]);
            towns.add(ROUTES[r][1]);
          }
    }
    let o = 0;
    for (const i of towns)
      if (o < RINGS)
        p.rings.set(o++, lying(LEFT + TOWNS[i][0], THICK + 0.0012, TOWNS[i][1], 0, 0.029, 0.029), (u, v) => [u, v]);
    for (; o < RINGS; o++) p.rings.set(o, null);
    p.stir(true);
  }
  /** The color on top of the played cards, as far as this page saw it, or -1. */
  private get used() {
    const { did } = this.told;
    if (did?.what === 'claim') this.top = did.paid!.findIndex(n => n > 0);
    else if (this.told.n === 0) this.top = -1;
    return this.top;
  }
  private top = -1;

  // ---------------------------------------------- the own turn

  /** The ways to pay for a line right now. */
  payable(r: number) {
    const t = this.told;
    const i = this.me;
    return i < 0 || !free(r, i, t.owner, t.seats.length) || ROUTES[r][2] > t.seats[i].cars
      ? []
      : ways(r, this.own.hand);
  }
  private pays() {
    return this.route < 0 ? [] : this.payable(this.route);
  }
  /** Why a line cannot be built, in a few words. */
  why(r: number) {
    const t = this.told;
    const i = this.me;
    const [, , long, c] = ROUTES[r];
    if (t.owner[r] >= 0) return `${t.owner[r] === i ? 'You built' : `${NAMES[t.owner[r]]} built`} it`;
    if (i < 0) return '';
    if (!free(r, i, t.owner, t.seats.length)) return 'The line beside it is taken';
    if (long > t.seats[i].cars) return 'Not enough train cars left';
    if (!this.payable(r).length) return `Takes ${long} ${long === 1 ? 'card' : 'cards'}, ${WORDS[c]}`;
    return t.drawn ? 'You already took a card' : '';
  }
  take(slot: number) {
    const t = this.told;
    if (!this.mine || (slot < 0 ? !t.deck : t.row[slot] < 0 || (t.row[slot] === ANY && t.drawn))) return;
    this.send('card', slot);
  }
  look3() {
    if (this.mine && !this.told.drawn && this.told.pile) this.send('tickets');
  }
  pay() {
    const w = this.pays()[this.way];
    if (!this.mine || this.told.drawn || !w) return;
    this.sound('thud', 2.4, 0.3);
    this.send('claim', this.route, ...w);
    this.route = -1;
  }
  keep() {
    if (this.keeps.size < Math.min(this.least, this.own.offer.length)) return;
    const some = [...this.keeps];
    this.at.ask('keep', this.told.n, some);
    this.shows = -1;
    this.sound('rug', 1.6, 0.4);
  }
  toggle(ticket: number) {
    if (this.keeps.has(ticket)) this.keeps.delete(ticket);
    else this.keeps.add(ticket);
    this.sound('click', 1.3, 0.3);
    this.dirty = true;
    this.panel.draw();
  }
  pick(r: number) {
    this.route = r;
    this.way = 0;
    this.dirty = true;
    this.panel.draw();
  }
  private send(what: string, ...m: number[]) {
    this.sent = this.told.n;
    this.at.ask(what, this.told.n, ...m);
    this.dirty = true;
    this.panel.draw();
  }
  /** What a click does, or E. */
  protected click() {
    const { x, y } = this.cursor;
    if (this.choices.press(x, y) || this.panel.click(x, y)) return;
    this.aimAt();
    if (this.over >= 0) {
      if (this.mine && !this.told.drawn && this.payable(this.over).length) {
        this.pick(this.route === this.over ? -1 : this.over);
        this.sound('click', 1.4, 0.35);
      } else this.panel.say(`${routeName(this.over)}. ${this.why(this.over)}`);
      return;
    }
    const p = this.ground();
    if (p && this.mine) {
      const on = ([a, b]: [number, number]) => Math.abs(p.x - a) < WIDE / 2 && Math.abs(p.z - b) < WIDE / 3.1;
      for (let i = 0; i < 5; i++)
        if (on(ROWS(i))) {
          this.take(i);
          return;
        }
      if (on(DECK)) {
        this.take(-1);
        return;
      }
      if (on(PILE)) {
        this.look3();
        return;
      }
    }
    if (this.route >= 0) this.pick(-1);
  }
  /** Which line is below the pointer. */
  private aimAt() {
    const was = this.over;
    const { x, y } = this.cursor;
    this.over = -1;
    if (this.told.phase !== 'set' && !this.panel.covers(x, y)) {
      const p = this.ground();
      if (p) this.over = routeAt(p.x - LEFT, p.z, touch ? 0.017 : 0.011);
    }
    if (this.over !== was) {
      this.dirty = true;
    }
  }
  /** What somebody did last. */
  get last() {
    const { did } = this.told;
    if (!did) return '';
    const who = did.who === this.me ? 'You' : NAMES[did.who];
    if (did.what === 'claim') return `${who} built ${routeName(did.route!)}`;
    if (did.what === 'card')
      return did.card! < 0
        ? `${who} took a card from the pile`
        : `${who} took ${did.card === ANY ? 'an engine' : LOADS[did.card!].toLowerCase()}`;
    if (did.what === 'look') return `${who} looked at new tickets`;
    return did.kept ? `${who} kept ${did.kept} ${did.kept === 1 ? 'ticket' : 'tickets'}` : `${who} could do nothing`;
  }
  get status() {
    const t = this.told;
    if (t.phase === 'set')
      return this.me < 0
        ? 'Take a place to play'
        : t.seats.length < 2
          ? 'Add a computer, or wait for somebody to join'
          : 'Ready when you are';
    if (t.phase === 'over') return this.panel.winner;
    if (this.picking)
      return this.told.phase === 'pick' ? 'Choose your tickets. Keep at least two' : 'Keep at least one ticket';
    if (t.phase === 'pick') return 'The others are choosing their tickets';
    const end = t.last > 0 ? 'Last turn. ' : '';
    if (this.mine)
      return t.drawn
        ? `${end}Take a second card`
        : touch
          ? `${end}Your turn`
          : `${end || 'Your turn. '}Take cards, build a line, or draw tickets`;
    const s = t.seats[t.turn];
    if (!s) return '';
    return s.who === COMPUTER
      ? `${NAMES[t.turn]} thinks`
      : s.stand
        ? `The computer plays for ${NAMES[t.turn]}`
        : t.turn === this.me
          ? 'One moment'
          : `${NAMES[t.turn]}'s turn`;
  }
  /** The end is near: somebody has few cars left. */
  get ending() {
    return this.told.seats.some(s => s.cars <= LAST) || this.told.last >= 0;
  }
}
