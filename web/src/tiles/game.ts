// Playing the tile game at the dining table: the eyes go over the board, the pointer or a finger lays the tile, turns it, and chooses who goes where, and the computers think in a worker.
// table.ts loads this when the game comes out of its box, web/server/steeple-table.ts says how it stands, and panel.ts shows the names, the score, and the help.
import * as THREE from 'three/webgpu';
import { type Feature, FOLK, type Match, type Move, PARTS, type Score, SIZE } from '../../server/steeple';
import { replay, SteepleTable, type SteepleTold, unseen } from '../../server/steeple-table';
import { type Choice } from '../engine/choices';
import { calm, touch } from '../engine/controls';
import { reshape } from '../engine/flat';
import { Board, ease, type Gaze } from '../dining/board';
import { COMPUTER } from '../../server/seats';
import { LIES, STANDS } from './paint';
import { Panel } from './panel';
import { askew, COLORS as COLOR, cut, DEPTH, NAMES, Pieces, stone, THICK } from './pieces';
import type { TileTable } from './table';

const FOV = 44;
const HIGH = 0.016;
const OVER = 0.032;
const LEAN = 0.1;
// HIGH: how high a hand holds one above its place, and OVER the meeples. LEAN: how far standing meeples lean back for somebody who looks at the board from above, who would see only their heads otherwise
export const WORDS: Record<Feature, string> = { road: 'Road', city: 'City', monastery: 'Monastery', field: 'Farm' };
/** Something on its way: from where, to where, and how far it is. */
interface Way {
  from: THREE.Vector3;
  to: THREE.Vector3;
  t: number;
  long: number;
  high: number;
  wait: number;
}
interface Man {
  who: number;
  n: number;
  on: string;
  way: Way;
  lies: boolean;
  turn: number;
}
const m4 = new THREE.Matrix4();
const q4 = new THREE.Quaternion();
const e3 = new THREE.Euler();
const s3 = new THREE.Vector3();
const v3 = new THREE.Vector3();

export class Game extends Board<SteepleTold, TileTable, Pieces> {
  readonly panel: Panel;
  m: Match | null = null;
  private men: Man[] = [];
  private lays: { way: Way | null; spin: number }[] = [];
  private readonly size = SIZE;
  /** The middle of all tiles, where the eyes look. */
  private mid = new THREE.Vector2();
  private places: { x: number; y: number; turn: number }[] = [];
  /** The tile this visitor has laid, but not yet confirmed. */
  private put: { x: number; y: number; turn: number } | null = null;
  private part = -1;
  private spots: number[] = [];
  private want = 0;
  private over: { x: number; y: number } | null = null;
  private overSpot = -1;
  private sent = -1;
  private side = 1;
  private wide = 0;
  private mind: Worker | null = null;
  private asked = -1;
  private since = 0;

  constructor(at: TileTable) {
    super(at, new Pieces(at.world, at.center, at.turn), {
      css: 'tiles',
      names: NAMES,
      slant: 0.72,
      zoom: [0.75, 4],
      fov: FOV,
      from: SteepleTable.from,
    });
    this.panel = new Panel(this);
  }
  get mine() {
    return (
      this.told.phase === 'on' && this.told.turn === this.me && this.me >= 0 && this.sent !== this.told.laid.length
    );
  }
  // ---------------------------------------------- what every board needs, see board.ts

  protected packed() {
    this.m = null;
    this.men = [];
    this.lays = [];
  }
  protected heard(t: SteepleTold, was: SteepleTold | null, quick: boolean) {
    const same =
      !!was &&
      was.up &&
      was.phase !== 'set' &&
      t.phase !== 'set' &&
      was.first === t.first &&
      was.seats.length === t.seats.length &&
      was.laid.length <= t.laid.length &&
      was.laid.every((l, i) => l.join() === t.laid[i].join());
    if (same && this.m) this.more(t, was.laid.length);
    else {
      this.m = t.phase === 'set' ? null : replay(Math.max(1, t.seats.length), t.first, t.laid);
      this.lays = (this.m?.tiles ?? []).map(() => ({ way: null, spin: 0 }));
      this.men = [];
      this.center(true);
      this.panel.fresh();
      if (!was?.up || was.phase !== t.phase) this.reach.pan.set(0, 0);
    }
    this.sent = -1;
    this.put = null;
    this.part = -1;
    this.over = null;
    this.asked = -1;
    this.since = 0;
    this.places = this.mine && this.m ? this.m.places(t.hand) : [];
    this.stand(quick || !same);
    if (this.mine && was?.hand !== t.hand && this.busy) this.sound('rug', 1.5, 0.5);
    if (t.phase === 'over' && was?.phase === 'on') {
      this.panel.end();
      if (this.busy) this.sound('click', 0.6, 0.7);
    }
    if (this.mine && was?.phase === 'on' && was.turn !== t.turn && this.busy && this.story.busy)
      this.story.tell('Your turn', COLOR[this.me]);
  }
  /** Tiles that were laid since the last news. */
  private more(t: SteepleTold, known: number) {
    for (const [i, [kind, x, y, turn, part]] of t.laid.slice(known).entries()) {
      const who = (t.first + known + i) % t.seats.length;
      const own = who === this.me && this.sent === known + i;
      const paid = this.m!.lay(who, kind, { x, y, turn, part }) ?? [];
      const still = own || calm;
      this.lays.push({
        way: still ? null : { from: this.fromBag(), to: new THREE.Vector3(), t: 0, long: 0.75, high: 0.12, wait: 0 },
        spin: 0,
      });
      if (!own) {
        this.sound('rug', 1.5, 0.5);
        this.recount(who, kind, part, paid);
      }
      this.praise(paid, still ? 0.1 : 0.8);
    }
  }
  protected arrive(from: THREE.Vector3) {
    this.side = from.z < 0 ? -1 : 1;
  }
  protected drop() {
    this.undo();
    this.over = null;
  }
  protected special(code: string) {
    if (code === 'KeyR' || code === 'MouseRight') this.rotate();
    else if (this.put && (code === 'KeyE' || code === 'Enter' || code === 'Space')) this.done();
    else return false;
    return true;
  }
  protected undoes() {
    if (!this.put) return false;
    this.undo();
    return true;
  }
  protected seen(p: THREE.Vector3) {
    const { side, size, mid } = this;
    return { x: (p.x - mid.x * size) * side, y: (p.z + mid.y * size) * side };
  }
  protected get tips() {
    return this.mine ? `${super.tips}. Right button: turn` : super.tips;
  }
  protected get extras(): Choice[] {
    if (!this.mine) return [];
    const turn: Choice = ['Turn the tile', () => this.rotate()];
    if (!this.put) return [turn];
    return [['Done', () => this.done(), true], ['Take the tile back', () => this.undo()], turn];
  }
  protected gaze(camera: THREE.PerspectiveCamera, slim: boolean, dt: number): Gaze {
    const fov = slim ? 56 : FOV;
    const half = Math.tan((fov * Math.PI) / 360);
    const a = THREE.MathUtils.degToRad(slim ? 57 : THREE.MathUtils.clamp(47 - Math.log2(this.reach.zoom) * 6, 36, 49));
    // As close as possible with all tiles in the picture, and never closer than a board of 7 x 5. Before the first tile, most of the table
    const all = this.m?.tiles ?? [];
    const wide = Math.max(7, 2 + Math.max(0, ...all.map(t => t.x)) - Math.min(0, ...all.map(t => t.x)) + 1) * this.size;
    const deep = Math.max(5, 2 + Math.max(0, ...all.map(t => t.y)) - Math.min(0, ...all.map(t => t.y)) + 1) * this.size;
    const goal = this.m
      ? Math.min(1.7, Math.max(wide / 2 / (half * camera.aspect * (slim ? 0.96 : 0.72)), deep / 2 / (half * 0.86)))
      : 1.35;
    this.wide = calm || !this.wide || this.near < 0.05 ? goal : THREE.MathUtils.damp(this.wide, goal, 5, dt);
    const far = (this.far = this.wide / this.reach.zoom);
    if (this.busy && !touch && !this.panel.covers(this.cursor.x, this.cursor.y))
      this.reach.push(this.cursor, far * 0.75 * dt, 14);
    this.reach.within(Math.max(0.1, wide / 2), Math.max(0.1, deep / 2));
    const { side } = this;
    const { pan } = this.reach;
    const aim = new THREE.Vector3(this.mid.x * this.size + pan.x * side, 0, -this.mid.y * this.size + pan.y * side);
    const eye = new THREE.Vector3(aim.x, Math.sin(a) * far, aim.z + Math.cos(a) * far * side);
    return { eye, aim, fov };
  }
  protected move(dt: number) {
    let any = false;
    if (this.near) this.center(false, dt);
    const go = (w: Way) => {
      if (w.wait > 0) {
        w.wait -= dt;
        return false;
      }
      w.t = Math.min(1, w.t + dt / w.long);
      any = true;
      return w.t >= 1;
    };
    for (const l of this.lays)
      if (l.way && go(l.way)) {
        l.way = null;
        this.sound('thud', 2.7, 0.28);
      }
    for (const q of this.men) if (q.way.t < 1 && go(q.way) && q.n < FOLK) this.sound('click', 0.7, 0.3);
    if (this.busy) this.pick();
    this.carry(dt);
    return any;
  }
  tick(dt: number, eye: THREE.Vector3) {
    super.tick(dt, eye);
    if (this.ready && this.told.up && this.me >= 0) this.think(dt);
  }

  /** Says in words what somebody did, while the eyes are over the board. */
  private recount(who: number, kind: number, part: number, paid: Score[]) {
    if (!this.busy) return;
    const goes = {
      road: 'a highwayman onto the road',
      city: 'a knight into the city',
      monastery: 'a monk into the monastery',
      field: 'a farmer into the field',
    };
    const name = who === this.me ? 'You' : NAMES[who];
    const own = who === this.me;
    this.story.tell(
      `${name} ${own ? 'lay' : 'lays'} a tile${part < 0 ? '' : ` and ${own ? 'send' : 'sends'} ${goes[PARTS[kind][part].kind]}`}.${paid.map(s => ` ${s.who.map(w => (w === this.me ? 'You' : NAMES[w])).join(' and ')} ${s.who.length > 1 || s.who[0] === this.me ? 'get' : 'gets'} ${s.points} for a ${WORDS[s.kind].toLowerCase()}.`).join('')}`,
      COLOR[who],
    );
  }
  /** Says what scored, where it happened. */
  private praise(paid: Score[], wait: number) {
    paid.forEach((s, i) => {
      const at = v3.set(0, 0, 0).clone();
      for (const n of s.tiles) at.add(this.local(this.m!.tiles[n].x, this.m!.tiles[n].y));
      at.divideScalar(s.tiles.length);
      this.panel.praise(s, at, wait + i * 0.6);
    });
    if (paid.length) setTimeout(() => this.sound('click', 0.8, 0.6), wait * 1000);
  }

  // ---------------------------------------------- where things are. Local: seen from the middle of the table, x to the right and z to the front

  private local(x: number, y: number, up = 0) {
    return new THREE.Vector3(x * this.size, up, -y * this.size);
  }
  private fromBag() {
    return this.pieces.bag.position.clone().setY(0.1);
  }
  /** The first tile lies in the middle of the table, and nothing moves for the others: where the table ends, the game ends (REACH in steeple.ts). Only the eyes go to the middle of what lies there. */
  private center(quick: boolean, dt = 0) {
    let a = 0;
    let b = 0;
    let c = 0;
    let d = 0;
    for (const { x, y } of this.m?.tiles ?? []) {
      a = Math.min(a, x);
      b = Math.max(b, x);
      c = Math.min(c, y);
      d = Math.max(d, y);
    }
    const k = quick || calm ? 1 : 1 - Math.exp(-dt * 4);
    this.mid.x += ((a + b) / 2 - this.mid.x) * k;
    this.mid.y += ((c + d) / 2 - this.mid.y) * k;
  }
  /** Every meeple goes where the rules say: onto a tile, onto the score, or home beside the bag. */
  private stand(quick: boolean) {
    const { m } = this;
    const t = this.told;
    const n = t.seats.length;
    if (this.men.some(q => q.who >= n)) this.men = this.men.filter(q => q.who < n);
    for (let who = 0; who < n; who++)
      for (let k = this.men.filter(q => q.who === who).length; k < FOLK + 1; k++)
        this.men.push({
          who,
          n: k,
          on: '',
          way: { from: new THREE.Vector3(), to: new THREE.Vector3(), t: 1, long: 1, high: 0, wait: 0 },
          lies: false,
          turn: Math.sin(k * 7.3 + who * 2.1) * 0.22,
        });
    const goals = (m?.folk ?? []).map(f => ({ who: f.who, key: `${f.tile}/${f.part}` }));
    for (const q of this.men)
      if (q.n < FOLK && q.on && !goals.some(g => g.who === q.who && g.key === q.on)) {
        q.on = '';
        this.send(q, quick, 0.9);
      }
    for (const g of goals)
      if (!this.men.some(q => q.who === g.who && q.on === g.key)) {
        const q = this.men.findLast(q => q.who === g.who && q.n < FOLK && !q.on);
        if (q) {
          q.on = g.key;
          this.send(q, quick, g.who === this.me ? 0 : 0.75);
        }
      }
    for (const q of this.men)
      if (q.n === FOLK) this.send(q, quick, 0.5);
      else if (quick) this.send(q, true, 0);
    this.dirty = true;
  }
  private send(q: Man, quick: boolean, wait: number) {
    const to = this.target(q);
    const { way } = q;
    if (!quick && way.to.distanceTo(to) < 1e-5) return;
    way.from.copy(quick || calm ? to : this.now(way));
    way.to.copy(to);
    way.t = quick || calm ? 1 : 0;
    way.long = 0.45 + way.from.distanceTo(to) * 0.5;
    way.high = 0.04 + way.from.distanceTo(to) * 0.12;
    way.wait = calm ? 0 : wait;
  }
  private target(q: Man) {
    if (q.n === FOLK) {
      const points = this.m?.score[q.who] ?? 0;
      const [x, y] = stone(points);
      const k = [
        [-1, -1],
        [1, -1],
        [-1, 1],
        [1, 1],
      ][q.who];
      q.lies = false;
      return new THREE.Vector3(-0.81 + x + k[0] * 0.0085, 0.004, y + k[1] * 0.0055);
    }
    if (q.on && this.m) {
      const [n, part] = q.on.split('/').map(Number);
      const t = this.m.tiles[n];
      q.lies = PARTS[t.kind][part].kind === 'field';
      return this.onTile(t.x, t.y, t.kind, t.turn, part);
    }
    q.lies = false;
    return new THREE.Vector3(0.725 + q.n * 0.0245, 0, -0.17 + q.who * 0.085);
  }
  /** Where a meeple on this part of a tile stands. */
  private onTile(x: number, y: number, kind: number, turn: number, part: number) {
    const [u, v] = STANDS[kind][part];
    const a = (turn * Math.PI) / 2;
    const dx = u - 0.5;
    const dy = 0.5 - v;
    const c = Math.cos(a);
    const s = Math.sin(a);
    const { size } = this;
    const X = x + dx * c + dy * s;
    const Y = y + dy * c - dx * s;
    return this.local(X, Y, THICK * size);
  }
  private now(w: Way) {
    const k = ease(Math.min(1, w.t));
    const p = new THREE.Vector3().lerpVectors(w.from, w.to, k);
    p.y += w.high * 4 * k * (1 - k);
    return p;
  }

  /** How a farmer lies in the grass: on the back, with the middle of the body where the rules have put it. */
  private lying(at: THREE.Vector3, kind: number, turn: number, part: number, high: number) {
    const a = LIES[kind][part] - (turn * Math.PI) / 2;
    at.x -= (Math.sin(a) * high) / 2;
    at.z -= (Math.cos(a) * high) / 2;
    at.y += (high * DEPTH) / 2;
    return m4.compose(at, q4.setFromEuler(e3.set(Math.PI / 2, a, 0, 'YXZ')), s3.setScalar(high));
  }
  /** Writes all shapes again. */
  protected write() {
    const { pieces: p, m, size } = this;
    const t = this.told;
    const flat = (x: number, y: number, z: number, wide: number) =>
      m4.compose(v3.set(x, y, z), q4.identity(), s3.set(wide, 1, wide));
    const turned = (at: THREE.Vector3, turn: number, tilt = 0, bit = 0) =>
      m4.compose(at, q4.setFromEuler(e3.set(tilt, bit - (turn * Math.PI) / 2, 0, 'XYZ')), s3.set(size, size, size));
    let k = 0;
    (m?.tiles ?? []).forEach((q, i) => {
      const w = this.lays[i]?.way;
      const at = this.local(q.x, q.y);
      if (w) {
        w.to.copy(at);
        at.copy(this.now(w));
      }
      const [ax, ay, bit] = askew(q.x, q.y);
      at.x += ax * size;
      at.z += ay * size;
      p.tiles.set(k, turned(at, q.turn, w ? 0.25 * Math.sin(Math.PI * Math.min(1, w.t)) : 0, bit), cut(q.kind));
      p.soft.set(k++, at.y < 0.004 ? flat(at.x, 0.0004, at.z, size * 1.16) : null);
    });
    // The tile in the hand: laid but not confirmed, below the pointer, or beside the bag
    if (t.hand >= 0) {
      let at = new THREE.Vector3(0.68, 0, -0.34);
      let turn = this.want;
      let bit = 0;
      if (this.put) {
        const a = askew(this.put.x, this.put.y);
        at = this.local(this.put.x + a[0], this.put.y - a[1]);
        bit = a[2];
        turn = this.put.turn;
      } else if (this.grip) {
        at.copy(this.grip);
        if (this.over) turn = this.turnAt(this.over);
      } else if (this.over && this.mine) {
        at = this.local(this.over.x, this.over.y, size * 0.22);
        turn = this.turnAt(this.over);
      }
      p.tiles.set(k, turned(at, turn, 0, bit), cut(t.hand));
      p.soft.set(k++, flat(at.x, 0.0004, at.z, size * 1.16));
    }
    for (; k < 74; k++) {
      p.tiles.set(k, null);
      p.soft.set(k, null);
    }
    const tall = Math.min(0.0195, size * 0.43);
    const lean = this.busy ? -LEAN * this.side : 0;
    const seen = [0, 0, 0, 0];
    this.men.forEach((q, i) => {
      const at = this.now(q.way);
      const high = q.n === FOLK ? 0.0165 : q.on ? tall : 0.021;
      const still = q.way.t >= 1;
      const lies = q.lies && q.way.t > 0.5 && !!q.on;
      if (q.on && still) at.copy(this.stood(q));
      const rise = at.y;
      p.soft.set(74 + i, still ? flat(at.x, rise + 0.0004, at.z, high * 1.5) : null);
      p.soft.set(106 + i, still ? flat(at.x, rise + 0.0005, at.z, high * (lies ? 1.2 : 0.95)) : null);
      if (lies) {
        const [n, part] = q.on.split('/').map(Number);
        const t = m!.tiles[n];
        this.lying(at, t.kind, t.turn, part, high);
      } else
        m4.compose(at, q4.setFromEuler(e3.set(q.n < FOLK && q.on ? lean : 0, q.turn, 0, 'YXZ')), s3.setScalar(high));
      p.folk[q.who].set(seen[q.who]++, m4, (u, v) => [u + q.n * 0.37 + q.who * 0.11, v + q.n * 0.23]);
    });
    for (let i = this.men.length; i < 32; i++) {
      p.soft.set(74 + i, null);
      p.soft.set(106 + i, null);
    }
    p.folk.forEach((f, i) => {
      for (let j = seen[i]; j < 8; j++) f.set(j, null);
    });
    // A meeple who may go there soon, shown at once
    if (this.put && this.part >= 0 && this.me >= 0) {
      const at = this.onTile(this.put.x, this.put.y, t.hand, this.put.turn, this.part);
      const q = this.men.findLast(q => q.who === this.me && q.n < FOLK && !q.on);
      const lies = PARTS[t.hand][this.part].kind === 'field';
      if (q) {
        if (lies) this.lying(at, t.hand, this.put.turn, this.part, tall);
        else m4.compose(at, q4.setFromEuler(e3.set(lean, q.turn, 0, 'YXZ')), s3.setScalar(tall));
        p.folk[this.me].set(q.n, m4);
      }
    }
    const cells = new Map(this.mine ? this.places.map(q => [`${q.x},${q.y}`, q]) : []);
    let c = 0;
    for (const q of cells.values())
      if (c < 160 && !(this.put && this.put.x === q.x && this.put.y === q.y)) {
        const at = this.local(q.x, q.y, 0.0008);
        p.marks.set(c++, flat(at.x, at.y, at.z, size * 0.97), (u, v) => [u, v]);
      }
    for (; c < 160; c++) p.marks.set(c, null);
    for (let i = 0; i < 12; i++) {
      const part = this.put ? this.spots[i] : undefined;
      if (part === undefined) {
        p.spots.set(i, null);
        continue;
      }
      const at = this.onTile(this.put!.x, this.put!.y, t.hand, this.put!.turn, part);
      p.spots.set(
        i,
        flat(at.x, at.y + 0.0006, at.z, size * (part === this.overSpot || part === this.part ? 0.27 : 0.2)),
        (u, v) => [u, v],
      );
    }
    p.stir(true);
  }
  private stood(q: Man) {
    const [n, part] = q.on.split('/').map(Number);
    const t = this.m!.tiles[n];
    return this.onTile(t.x, t.y, t.kind, t.turn, part);
  }

  // ---------------------------------------------- the own turn

  /** The own hand takes the tile out of the bag, brings it to where the pointer is, and lets go, so that it covers nothing while the visitor thinks. Fingers on a screen are hands enough. */
  private hand: THREE.Group | null = null;
  /** Where the tile in the hand is. */
  private grip: THREE.Vector3 | null = null;
  /** From 1 to 0 while the hand lets go, once it has brought the tile. */
  private holds = 1;
  private carry(dt: number) {
    const { world } = this.at;
    const on = this.busy && !touch && this.mine && !this.put && this.near > 0.6 && !this.panel.helping;
    if (!on) {
      if (this.grip) {
        this.grip = null;
        this.dirty = true;
      }
      if (!this.mine) this.holds = 1;
      if (this.hand) this.hand.visible = false;
      return;
    }
    if (!this.hand) {
      const fist = world.carry.copy('edge');
      if (!fist.children.length) return;
      fist.traverse(o => {
        o.userData.lively = true;
        o.frustumCulled = false;
      });
      this.hand = new THREE.Group();
      this.hand.name = 'tile-hand';
      this.hand.add(fist);
      world.scene.add(this.hand);
      world.arms.watch(this.hand);
      reshape();
    }
    const free = this.ground(OVER);
    const to = this.over
      ? this.local(this.over.x, this.over.y, HIGH)
      : free
        ? free.set(THREE.MathUtils.clamp(free.x, -0.62, 0.72), OVER, THREE.MathUtils.clamp(free.z, -0.42, 0.42))
        : (this.grip ?? this.fromBag());
    this.grip ??= this.holds > 0 ? this.fromBag() : to.clone();
    const far = this.grip.distanceTo(to);
    if (far > 1e-5) {
      this.grip.lerp(to, calm || far < 2e-4 ? 1 : 1 - Math.exp(-dt * 14));
      this.dirty = true;
    }
    if (far < 0.012 || this.holds < 1) this.holds = Math.max(0, this.holds - dt / 0.3);
    const {
      hand,
      side,
      pieces: { root },
    } = this;
    hand.visible = this.holds > 0;
    if (!hand.visible) return;
    hand.position.set(
      this.grip.x + side * (this.size * 0.479 + 0.006 + (1 - this.holds) * 0.16),
      this.grip.y + (this.size * THICK) / 2 + (1 - this.holds) * 0.05,
      this.grip.z + side * (1 - this.holds) * 0.1,
    );
    root.localToWorld(hand.position);
    hand.quaternion.copy(root.getWorldQuaternion(q4));
    if (side < 0) hand.quaternion.multiply(q4.setFromAxisAngle(s3.set(0, 1, 0), Math.PI));
    hand.updateMatrixWorld(true);
    world.carry.glow(hand.position, dt);
  }

  private turnsAt({ x, y }: { x: number; y: number }) {
    return this.places.filter(p => p.x === x && p.y === y).map(p => p.turn);
  }
  /** The turn that fits there: the wanted one, or the next one after it. */
  private turnAt(c: { x: number; y: number }) {
    const all = this.turnsAt(c);
    for (let i = 0; i < 4; i++) if (all.includes((this.want + i) % 4)) return (this.want + i) % 4;
    return this.want;
  }
  rotate() {
    if (!this.mine) return;
    const c = this.put ?? this.over;
    if (c) {
      const all = this.turnsAt(c);
      const now = this.put?.turn ?? this.turnAt(c);
      for (let i = 1; i < 5; i++)
        if (all.includes((now + i) % 4)) {
          this.want = (now + i) % 4;
          break;
        }
      if (this.put) this.lay(c);
    } else this.want = (this.want + 1) % 4;
    this.sound('rug', 1.9, 0.35);
    this.dirty = true;
  }
  private lay(c: { x: number; y: number }) {
    const part = this.put && this.put.x === c.x && this.put.y === c.y ? this.part : -1;
    this.put = { ...c, turn: this.turnAt(c) };
    this.spots = this.m!.left(this.me) ? this.m!.spots(this.told.hand, this.put) : [];
    this.part = this.spots.includes(part) ? part : -1;
    this.over = null;
    this.dirty = true;
    this.panel.draw();
  }
  /** Whether a tile is laid and waits for its meeple. */
  get waits() {
    return !!this.put;
  }
  undo() {
    this.put = null;
    this.part = -1;
    this.spots = [];
    this.dirty = true;
    this.panel.draw();
  }
  done() {
    if (!this.mine || !this.put) return;
    const move: Move = { ...this.put, part: this.part };
    const n = this.told.laid.length;
    this.sent = n;
    this.at.ask('lay', n, move.x, move.y, move.turn, move.part);
    this.sound('thud', 2.6, 0.3);
    this.dirty = true;
    this.panel.draw();
  }
  /** What the meeple would be there, in a word. */
  get job() {
    if (!this.put || this.part < 0) return '';
    const { kind } = PARTS[this.told.hand][this.part];
    return {
      road: 'on the road, as a highwayman',
      city: 'into the city, as a knight',
      monastery: 'into the monastery, as a monk',
      field: 'to the field, as a farmer until the end',
    }[kind];
  }
  /** What a click does, or E. */
  protected click() {
    const { x, y } = this.cursor;
    if (this.choices.press(x, y) || this.panel.click(x, y)) return;
    if (!this.mine) return;
    this.pick();
    if (this.put && this.overSpot >= 0) {
      this.part = this.part === this.overSpot ? -1 : this.overSpot;
      this.sound('click', 1.4, 0.35);
    } else if (this.over) {
      this.lay(this.over);
      this.sound('thud', 2.8, 0.25);
    } else if (this.put) {
      const c = this.cell();
      if (c && c.x === this.put.x && c.y === this.put.y) this.rotate();
    }
    this.dirty = true;
    this.panel.draw();
  }
  private cell() {
    const p = this.ground(THICK * this.size);
    return p && { x: Math.round(p.x / this.size), y: Math.round(-p.z / this.size) };
  }
  /** What is below the pointer: a place for the tile, or one for a meeple. */
  private pick() {
    const was = `${this.over?.x},${this.over?.y},${this.overSpot}`;
    this.over = null;
    this.overSpot = -1;
    if (this.mine && this.camera && !this.panel.covers(this.cursor.x, this.cursor.y)) {
      if (this.put) {
        const p = this.ground(THICK * this.size);
        let best = this.size * (touch ? 0.2 : 0.15);
        if (p)
          for (const s of this.spots) {
            const at = this.onTile(this.put.x, this.put.y, this.told.hand, this.put.turn, s);
            const d = Math.hypot(at.x - p.x, at.z - p.z);
            if (d < best) {
              best = d;
              this.overSpot = s;
            }
          }
      }
      if (this.overSpot < 0) {
        const c = this.cell();
        if (
          c &&
          this.places.some(q => q.x === c.x && q.y === c.y) &&
          !(this.put && this.put.x === c.x && this.put.y === c.y)
        )
          this.over = c;
      }
    }
    if (was !== `${this.over?.x},${this.over?.y},${this.overSpot}`) this.dirty = true;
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
    if (this.mine) {
      if (!this.put) return 'Your tile. Choose a place for it';
      if (this.part >= 0) return `Your meeple goes ${this.job}`;
      return this.spots.length
        ? 'Choose a spot for a meeple, or leave it at that'
        : this.m!.left(this.me)
          ? 'Nobody can go there. Everything is taken'
          : 'All your meeples are busy';
    }
    const s = t.seats[t.turn];
    return s?.who === COMPUTER
      ? `${NAMES[t.turn]} thinks`
      : s?.stand
        ? `The computer plays for ${NAMES[t.turn]}`
        : `${NAMES[t.turn]}'s turn`;
  }
  /** The computers think in the page of the first player who is here. If nothing comes from there, the next page does it. */
  private think(dt: number) {
    const t = this.told;
    if (t.phase !== 'on' || !t.seats[t.turn]?.stand) return;
    const first = t.seats
      .filter(s => s.who >= 0 && s.who !== COMPUTER && !s.away)
      .findIndex(s => s.who === this.at.world.who);
    const n = t.laid.length;
    this.since += dt;
    if (first < 0 || this.since < first * 7 || (this.asked === n && this.since < 9 + first * 7)) return;
    if (this.story.busy || this.lays.some(l => l.way) || this.men.some(q => q.way.t < 1)) return;
    this.asked = n;
    this.since = first * 7;
    const began = performance.now();
    if (!this.mind) {
      this.mind = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
      this.mind.onerror = () => {
        this.mind = null;
      };
    }
    this.mind.onmessage = ({ data: d }) =>
      setTimeout(
        () => {
          if (d.move && d.n === this.told.laid.length)
            this.at.ask('lay', d.n, d.move.x, d.move.y, d.move.turn, d.move.part);
        },
        Math.max(0, 1500 - (performance.now() - began)),
      );
    this.mind.postMessage({
      players: t.seats.length,
      first: t.first,
      laid: t.laid,
      hand: t.hand,
      rest: unseen(t),
      level: t.seats[t.turn].level,
    });
  }
}
