// A game of cornhole: throwing the bags, how they bend and lie, and what the players are told. Loaded when the boards come out.
// The page works out every throw in the same way as the service does (web/server/bags.ts), and lets the bags settle into the places that the service names.
import * as THREE from 'three/webgpu';
import { Bag, Court, FRONT, GAP, POINTS, SIDE } from '../../server/bags';
import { BAGS, bagOf, Corn as Rules, POINTS_OF, type CornTold } from '../../server/corn';
import type { Act } from './carry';
import { CornScore } from './corn-score';
import { reshape } from './flat';
import { NEAR_LAYER } from './camera-layers';
import { calm, touch } from './controls';
import type { Corn, Sack } from './corn';

const FULL = 1.25;
const LEAST = 6.4;
const MOST = 10.6;
const UPWARD = THREE.MathUtils.degToRad(34); // seconds to full strength, how fast a bag leaves the hand at least and at most, in meters a second, and how steeply. A little over two thirds of the strength reaches the hole
const DRIFT = 0.011;
const STRAY = 0.0085;
const SPREAD = 0.012;
const GLIDE = 0.7;
const SAID = 3; // how far the sight wanders, how far off a throw goes to the side (in radians) and in strength, how long the bags take to their stacks, and how long a word about the last throw stays
const normal = () => Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random());
const ease = (k: number) => {
  const t = Math.min(1, Math.max(0, k));
  return t * t * (3 - 2 * t);
};
const SAY = { air: '', off: 'Missed', on: 'On the board', in: 'In the hole' } as const;
const v = new THREE.Vector3();
const n = new THREE.Vector3();
const tu = new THREE.Vector3();
const tv = new THREE.Vector3();
const t0 = new THREE.Vector3();

/** How much each of the four points of a row counts at this place, and how that changes along the way. Straight on past the last ones. */
function weigh(u: number): [number[], number[]] {
  const c = Math.min(1.5, Math.max(-1.5, u));
  const at = [-1.5, -0.5, 0.5, 1.5];
  const w: number[] = [];
  const d: number[] = [];
  at.forEach((a, i) => {
    const o = at.filter((_, k) => k !== i);
    const under = o.reduce((p, b) => p * (a - b), 1);
    w.push(o.reduce((p, b) => p * (c - b), 1) / under);
    d.push(((c - o[1]) * (c - o[2]) + (c - o[0]) * (c - o[2]) + (c - o[0]) * (c - o[1])) / under);
  });
  return [w.map((q, i) => q + d[i] * (u - c)), d];
}

/** The shape of a bag that follows its sixteen points. */
class Skin {
  private flat: Float32Array;
  private ways: Float32Array;
  private w: Float32Array;
  private dx: Float32Array;
  private dy: Float32Array;
  readonly mesh: THREE.Mesh;
  private at = Array.from({ length: POINTS }, () => new THREE.Vector3());
  constructor(
    readonly sack: Sack,
    private corn: Corn,
  ) {
    const { mesh, root } = sack;
    this.mesh = mesh;
    root.updateMatrixWorld(true);
    const m = root.matrixWorld.clone().invert().multiply(mesh.matrixWorld);
    const turn = new THREE.Matrix3().getNormalMatrix(m);
    const g = mesh.geometry;
    const p = g.getAttribute('position');
    const q = g.getAttribute('normal');
    const size = p.count;
    const fresh = new THREE.BufferGeometry();
    this.flat = new Float32Array(size * 3);
    this.ways = new Float32Array(size * 3);
    this.w = new Float32Array(size * POINTS);
    this.dx = new Float32Array(size * POINTS);
    this.dy = new Float32Array(size * POINTS);
    for (let i = 0; i < size; i++) {
      v.fromBufferAttribute(p as any, i)
        .applyMatrix4(m)
        .toArray(this.flat, i * 3);
      n.fromBufferAttribute(q as any, i)
        .applyMatrix3(turn)
        .normalize()
        .toArray(this.ways, i * 3);
      const [a, da] = weigh(v.x / GAP);
      const [b, db] = weigh(-v.z / GAP);
      for (let k = 0; k < POINTS; k++) {
        const r = Math.floor(k / SIDE);
        const c = k % SIDE;
        this.w[i * POINTS + k] = a[r] * b[c];
        this.dx[i * POINTS + k] = da[r] * b[c];
        this.dy[i * POINTS + k] = a[r] * db[c];
      }
    }
    for (const [name, a] of Object.entries(g.attributes))
      if (name !== 'position' && name !== 'normal') fresh.setAttribute(name, a);
    fresh.setAttribute('position', new THREE.BufferAttribute(this.flat.slice(), 3));
    fresh.setAttribute('normal', new THREE.BufferAttribute(this.ways.slice(), 3));
    fresh.setIndex(g.index);
    fresh.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 0.17);
    fresh.boundingBox = new THREE.Box3(new THREE.Vector3(-0.13, -0.13, -0.13), new THREE.Vector3(0.13, 0.13, 0.13));
    fresh.computeBoundingBox = fresh.computeBoundingSphere = () => {};
    if (mesh.parent !== root) root.add(mesh);
    mesh.geometry = fresh;
    mesh.position.set(0, 0, 0);
    mesh.quaternion.identity();
    mesh.scale.setScalar(1);
    mesh.updateMatrixWorld(true);
  }
  /** Flat again, as it lies in the crate. */
  rest() {
    const g = this.mesh.geometry;
    for (const [name, from] of [
      ['position', this.flat],
      ['normal', this.ways],
    ] as const) {
      const a = g.getAttribute(name) as THREE.BufferAttribute;
      (a.array as Float32Array).set(from);
      a.needsUpdate = true;
    }
  }
  /** p: the points, in the axes of the court. */
  bend(p: ArrayLike<number>) {
    const { at, flat, ways, w, dx, dy } = this;
    const g = this.mesh.geometry;
    const to = g.getAttribute('position') as THREE.BufferAttribute;
    const way = g.getAttribute('normal') as THREE.BufferAttribute;
    const P = to.array as Float32Array;
    const N = way.array as Float32Array;
    const mid = this.sack.root.position.set(0, 0, 0);
    for (let k = 0; k < POINTS; k++) {
      this.corn.toWorld(p[k * 3], p[k * 3 + 1], p[k * 3 + 2], at[k]);
      mid.addScaledVector(at[k], 1 / POINTS);
    }
    for (const a of at) a.sub(mid);
    this.sack.root.quaternion.identity();
    for (let i = 0; i < to.count; i++) {
      v.set(0, 0, 0);
      tu.set(0, 0, 0);
      tv.set(0, 0, 0);
      for (let k = 0; k < POINTS; k++) {
        const a = at[k];
        const j = i * POINTS + k;
        v.addScaledVector(a, w[j]);
        tu.addScaledVector(a, dx[j]);
        tv.addScaledVector(a, dy[j]);
      }
      tu.normalize();
      tv.normalize();
      n.crossVectors(tu, tv).normalize();
      v.addScaledVector(n, flat[i * 3 + 1] - 0.015).toArray(P, i * 3);
      t0.set(0, 0, 0)
        .addScaledVector(tu, ways[i * 3])
        .addScaledVector(n, ways[i * 3 + 1])
        .addScaledVector(tv, -ways[i * 3 + 2])
        .normalize()
        .toArray(N, i * 3);
    }
    to.needsUpdate = way.needsUpdate = true;
    this.sack.root.updateMatrixWorld(true);
  }
}

export class CornGame {
  /** Whether the bags follow the game, and not the way from the shed. */
  owns = false;
  /** Where the bags are, for their light. */
  readonly middle = new THREE.Vector3();
  private skins: Skin[];
  private now: Float64Array[];
  private glides: ({ from: Float64Array; to: number[]; t: number; high: number } | null)[] = Array(BAGS).fill(null);
  private court: Court | null = null;
  private flies = -1;
  private rules: Rules | null = null;
  private shown = '';
  private sent = '';
  private word = '';
  private worded = 0;
  private time = 0;
  /** Since when this visitor holds the key, in seconds, or -1. */
  private charge = -1;
  private swung = 9;
  private hand = new THREE.Group();
  private sample: THREE.Mesh;
  private bar = document.createElement('div');
  private button: HTMLButtonElement | null = null;
  private inBox = false;
  private close = false;
  private blues: THREE.Material;

  private readonly paper = new CornScore();
  /** What every bag counted for a moment ago. */
  private lay: string[] = [];

  constructor(private corn: Corn) {
    this.skins = corn.bags.map(b => new Skin(b, corn));
    this.now = corn.bags.map((_, i) => this.stacked(i, -1));
    this.bar.id = 'power';
    this.bar.append(document.createElement('i'));
    this.bar.hidden = true;
    document.body.append(this.bar);
    this.sample = new THREE.Mesh(this.skins[0].mesh.geometry.clone(), this.skins[0].mesh.material);
    this.blues = this.skins[4].mesh.material as THREE.Material;
    this.sample.layers.set(NEAR_LAYER);
    this.sample.position.set(0, -0.015, 0);
    this.hand.add(corn.world.carry.copy('edge'), this.sample);
    this.hand.children[0].visible = true;
    this.sample.layers.set(NEAR_LAYER);
    corn.world.arms.watch(this.hand);
    this.hand.visible = false;
    corn.world.scene.add(this.hand);
    reshape();
    addEventListener('keyup', e => {
      if (e.code === 'KeyE') this.release();
    });
    addEventListener('pointerup', e => {
      if (e.button === 0 && !touch) this.release();
    });
    addEventListener('blur', () => {
      this.charge = -1;
    });
    if (touch) {
      const b = (this.button = document.createElement('button'));
      b.id = 'throw';
      b.textContent = 'Hold to throw';
      b.hidden = true;
      let id = -1;
      b.onpointerdown = e => {
        e.preventDefault();
        id = e.pointerId;
        b.setPointerCapture(id);
        this.pull();
      };
      b.onpointerup = e => {
        if (e.pointerId === id) this.release();
      };
      b.onpointercancel = () => {
        this.charge = -1;
      };
      document.body.append(b);
    }
  }
  private get told() {
    return this.corn.told!;
  }
  private get eyes() {
    return this.corn.world.eyes;
  }
  private stacked(i: number, end = this.told.end) {
    const b = new Bag();
    const [x, y, z, turn] = this.corn.waits(i, end);
    b.put(x, y, z, turn);
    return b.p.slice();
  }

  // ---------------------------------------------- news

  /** quick: without showing how it came to this. */
  hear(told: CornTold, quick = false) {
    if (!told.up) {
      this.owns = false;
      this.court = null;
      this.shown = '';
      this.word = '';
      for (const s of this.skins) s.rest();
      this.corn.place();
      return;
    }
    const key = `${told.round}:${told.end}:${told.thrown}:${told.players.join()}`;
    const last = told.last;
    const fresh = key !== this.shown;
    if (!this.owns) {
      if (this.corn.moving) return;
      this.owns = true;
      quick = true;
    }
    if (!fresh && !quick) return;
    this.shown = key;
    if (!quick && last && told.thrown > 0 && told.since < last.took + 1500) {
      const mark = `${told.round}:${last.n}`;
      if (this.sent === mark) this.sent = '';
      else this.fly(last.bag, last.way);
      return;
    } // a throw of this visitor flies already
    this.court = null;
    this.flies = -1;
    told.bags.forEach((p, i) => {
      const to = p ? p.map(q => q / 1000) : [...this.stacked(i)];
      if (quick) {
        this.now[i].set(to);
        this.glides[i] = null;
        this.skins[i].bend(this.now[i]);
      } else this.glide(i, to, 0.35);
    });
    this.corn.world.sky.shadows.touch();
  }
  private glide(i: number, to: number[], high: number) {
    const far = Math.hypot(this.now[i][0] - to[0], this.now[i][1] - to[1], this.now[i][2] - to[2]);
    if (far < 1e-3) return;
    this.glides[i] = { from: this.now[i].slice(), to, t: 0, high: far > 0.3 ? high : 0 };
  }
  /** Goes on without the service, or without ever having had one. m: what this visitor asks for. */
  alone(m: unknown[] | null) {
    const t = Date.now();
    const me = this.corn.world.who;
    const had = this.corn.told;
    this.rules ??= had?.up ? Rules.from(had, me, t) : new Rules();
    if (m) this.rules.ask(me, 'me', m, t, { here: [me], at: () => null });
    this.corn.hear(this.rules.told(t));
  }

  /** Nothing flies. */
  get calm() {
    return !this.court && this.glides.every(g => !g);
  }

  // ---------------------------------------------- the throw

  /** Whether this visitor can throw right now, wherever they stand. */
  private get turn() {
    const { corn } = this;
    const t = corn.told;
    return corn.ready && !!t && corn.on && t.turn === corn.side && t.thrown < BAGS && this.calm && !this.sent;
  }
  get holding() {
    const { tool, ladder } = this.corn.world;
    return this.turn && this.inBox && !tool && !ladder?.mine;
  }
  get leans() {
    return this.holding;
  }
  /** Where the sight is, away from the middle of the view: to the right, in radians. */
  sight(): [number, number] {
    const k = calm ? 0 : DRIFT;
    const t = this.time;
    return [k * (Math.sin(t * 1.5) + 0.6 * Math.sin(t * 2.6 + 1)), k * 0.25 * Math.sin(t * 1.9)];
  }
  /** From 0 to 1 and back again. */
  private get power() {
    const k = (this.charge / FULL) % 2;
    return this.charge < 0 ? 0 : k < 1 ? k : 2 - k;
  }
  get action(): Act | null {
    return this.holding && !touch
      ? {
          label: this.charge < 0 ? 'Hold to swing' : 'Let go to throw',
          use: () => this.pull(),
          also: () => ({ label: 'Stop playing', use: () => this.corn.ask('stop') }),
        }
      : null;
  }
  private pull() {
    if (!this.holding || this.charge >= 0 || this.swung < 0.4) return;
    const { world } = this.corn;
    if (world.carry.held) world.putting.aside();
    this.charge = 0;
  }
  private release() {
    if (this.charge < 0) return;
    const p = this.power;
    const held = this.charge;
    this.charge = -1;
    if (!this.holding || held < 0.09) return; // only a short tap
    const [x] = this.sight();
    const way = new THREE.Vector3(0, 0, -1).applyQuaternion(this.eyes.getWorldQuaternion(new THREE.Quaternion()));
    const yaw = Math.atan2(-way.x, -way.z) - x + normal() * STRAY;
    const speed = (LEAST + (MOST - LEAST) * p) * (1 + normal() * SPREAD);
    this.toss(yaw, speed);
  }
  /** yaw: which way, as in the player. speed: in meters a second. */
  toss(yaw: number, speed: number) {
    const { corn } = this;
    const eye = this.eyes.getWorldPosition(new THREE.Vector3());
    const ahead = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));
    const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
    const from = eye.clone().addScaledVector(ahead, 0.45).addScaledVector(right, 0.16);
    from.y -= 0.72;
    // The hand is beside the eyes, so the way bends in until it meets the line of sight at the other board
    const [x, y, z] = corn.toCourt(from);
    const aim = corn.toCourt(eye.clone().addScaledVector(ahead, 2 * FRONT + 1.0));
    const flat = Math.hypot(aim[0] - x, aim[1] - y);
    const a = Math.cos(UPWARD) * speed;
    const way = [
      x,
      y,
      z,
      ((aim[0] - x) / flat) * a,
      ((aim[1] - y) / flat) * a,
      Math.sin(UPWARD) * speed,
      0.7 + Math.random() * 0.3,
    ].map(q => Math.round(q * 1e4) / 1e4);
    const t = this.told;
    const bag = bagOf(t.thrown, t.alone ? 0 : t.first);
    if (corn.link) this.sent = `${t.round}:${t.thrown}`;
    this.swung = 0;
    if (corn.link) this.fly(bag, way);
    corn.world.sounds.play('swish', from, 1, 0.7);
    corn.ask('throw', t.thrown, way);
  }
  private fly(bag: number, way: number[]) {
    const all = Array.from({ length: BAGS }, () => new Bag());
    this.glides.forEach((g, i) => {
      if (g) {
        this.now[i].set(g.to);
        this.skins[i].bend(this.now[i]);
        this.glides[i] = null;
      }
    });
    this.lying.forEach((p, i) => {
      if (p) {
        all[i].p.set(this.now[i]);
        all[i].q.set(this.now[i]);
        all[i].waits = false;
      }
    });
    this.lay = (this.paper.told ?? this.told).lies.map((l, i) => (i === bag ? 'air' : l));
    this.court = new Court(all);
    all[bag].throw({ at: way.slice(0, 3), v: way.slice(3, 6), spin: way[6] });
    this.flies = bag;
    this.word = '';
  }
  /** Which bags lie somewhere after a throw. */
  private get lying() {
    const t = this.told;
    const thrown = new Set<number>();
    const last = t.last?.n ?? -1;
    for (let i = 0; i < t.thrown; i++) if (i !== last || this.sent) thrown.add(bagOf(i, t.alone ? 0 : t.first));
    return Array.from({ length: BAGS }, (_, i) => thrown.has(i));
  }

  // ---------------------------------------------- what is said

  /** The line below what can be done: how the last throw went. The score is on the paper in the corner. */
  get note() {
    const { corn } = this;
    const t = corn.told;
    if (!t?.up || !this.close || corn.moving) return '';
    const word = this.time < this.worded + SAID ? this.word : '';
    return word.endsWith(SAY.in) ? '' : word;
  }
  get hint() {
    const { corn } = this;
    const t = corn.told;
    if (!t?.up || !this.close || corn.moving) return '';
    const { side } = corn;
    const more = this.note;
    const small = more ? `<small>${more}</small>` : '';
    if (t.over && this.calm) {
      const who = side >= 0 ? (t.over.won === side ? 'You win' : 'They win') : t.over.won ? 'Blue wins' : 'Red wins';
      return `${t.over.left ? 'The game is over. ' : ''}${who}${small}`;
    }
    if (!corn.on) return '';
    if (side < 0) return more;
    if (!this.calm) return more;
    if (t.away[1 - side]) return `They went away for a moment${small}`;
    if (t.thrown === BAGS) return `Walk over and pick up the bags${small}`;
    if (t.turn !== side) return `Their throw${small}`;
    return this.inBox ? (touch ? more : '') : `Go to the bags, beside the board${small}`;
  }

  // ---------------------------------------------- every frame

  tick(dt: number) {
    const { corn } = this;
    const { world } = corn;
    const t = corn.told;
    this.time += dt;
    if (this.rules?.tick(Date.now())) corn.hear(this.rules.told(Date.now()));
    if (!t?.up) {
      this.hide();
      return;
    }
    if (!this.owns && corn.ready) this.hear(t, true);
    if (!this.owns) {
      this.hide();
      return;
    }
    const eye = this.eyes.getWorldPosition(new THREE.Vector3());
    const [x, y] = corn.toCourt(eye);
    const out = x * t.end;
    this.close = Math.abs(x) < FRONT + 4.5 && Math.abs(y) < 4.5;
    this.inBox =
      out > FRONT - 0.25 &&
      out < FRONT + 1.9 &&
      Math.abs(y) < 1.7 &&
      Math.abs(eye.y - corn.toWorld(x, y, 0).y) < 2.4 &&
      !world.seated();
    let any = false;
    const { court } = this;
    if (court) {
      any = true;
      const goes = court.tick(dt);
      for (const h of court.hits.splice(0)) {
        const at = corn.toWorld(...court.bags[h.bag].middle);
        world.sounds.play(
          'thud',
          at,
          h.on === 'board' ? 0.72 : h.on === 'lawn' ? 0.5 : 0.95,
          Math.min(1, h.hard / 5) * (h.on === 'board' ? 1.3 : 0.6),
        );
      }
      court.bags.forEach((b, i) => {
        if (b.waits || (b.still && i !== this.flies && !this.stirred.has(i))) return;
        if (b.still) this.stirred.delete(i);
        else this.stirred.add(i);
        this.now[i].set(b.p);
        this.skins[i].bend(b.p);
      });
      court.bags.forEach((b, i) => {
        if (b.waits || this.lay[i] === 'in' || court.judge(b) !== 'in') return;
        const was = POINTS_OF[this.lay[i] as 'on'] ?? 0;
        this.lay[i] = 'in';
        if (!this.close && corn.side < 0) return;
        this.paper.hole(i >> 2, was);
        world.sounds.play('hooray', eye);
      });
      if ((!goes || court.time > 8) && !this.sent) {
        this.court = null;
        this.stirred.clear();
        const { bags, lies } = t;
        bags.forEach((p, i) => {
          if (p)
            this.glide(
              i,
              p.map(q => q / 1000),
              0,
            );
        });
        this.word = `${corn.side >= 0 && !t.alone && t.last ? (Math.floor(this.flies / 4) === corn.side ? 'You: ' : 'They: ') : ''}${SAY[lies[this.flies]] ?? ''}`;
        this.worded = this.time;
        this.flies = -1;
      }
    }
    this.glides.forEach((g, i) => {
      if (!g) return;
      any = true;
      g.t = Math.min(1, g.t + dt / (g.high ? GLIDE : 0.25));
      const k = ease(g.t);
      const up = g.high * 4 * k * (1 - k);
      for (let c = 0; c < POINTS * 3; c++)
        this.now[i][c] = g.from[c] + (g.to[c] - g.from[c]) * k + (c % 3 === 2 ? up : 0);
      this.skins[i].bend(this.now[i]);
      if (g.t === 1) this.glides[i] = null;
    });
    const plays = corn.on || (!!t.over && corn.side >= 0);
    this.paper.tick(
      dt,
      plays && (corn.side >= 0 || this.close) && !corn.moving && !world.mower?.riding ? t : null,
      corn.side,
      this.calm && !this.sent,
    );
    if (any) world.sky.shadows.touch();
    this.middle.copy(corn.toWorld(...this.mid()));
    this.swing(dt);
  }
  private stirred = new Set<number>();
  /** The bag that moves, or else the last one that was thrown. */
  private mid(): [number, number, number] {
    const i = this.flies >= 0 ? this.flies : (this.told.last?.bag ?? 0);
    const p = this.now[i];
    let x = 0;
    let y = 0;
    let z = 0;
    for (let k = 0; k < POINTS; k++) {
      x += p[k * 3];
      y += p[k * 3 + 1];
      z += p[k * 3 + 2];
    }
    return [x / POINTS, y / POINTS, z / POINTS];
  }
  private hide() {
    this.paper.tick(0, null, -1, true);
    for (const b of this.corn.bags) b.root.visible = true;
    this.hand.visible = false;
    this.bar.hidden = true;
    if (this.button) this.button.hidden = true;
  }

  /** The hand with the bag: it swings back with the strength, comes forward with the throw, and takes the next bag. */
  private swing(dt: number) {
    const { corn, hand } = this;
    const { world } = corn;
    const t = this.told;
    const ready = this.holding;
    const next = bagOf(Math.min(t.thrown, BAGS - 1), t.alone ? 0 : t.first);
    this.swung += dt;
    if (this.charge >= 0) {
      if (ready) this.charge += dt;
      else this.charge = -1;
    }
    const s = this.swung;
    const throwing = s < 0.42;
    hand.visible = (ready || throwing) && !world.carry.held;
    this.corn.bags.forEach((b, i) => {
      b.root.visible = !(ready && i === next);
    });
    this.sample.visible = !throwing || s < 0.12;
    if (this.button) this.button.hidden = !ready;
    this.bar.hidden = this.charge < 0;
    if (this.charge >= 0) (this.bar.firstChild as HTMLElement).style.height = `${(this.power * 100).toFixed(1)}%`;
    if (!hand.visible) {
      this.came = 0;
      return;
    }
    this.came = throwing ? 0 : Math.min(1, this.came + dt / 0.3);
    this.sample.material = next < 4 ? this.skins[0].mesh.material : this.blues;
    const back = this.power;
    const go = throwing ? Math.sin((Math.min(1, s / 0.3) * Math.PI) / 2) : 0;
    const cam = this.eyes as THREE.PerspectiveCamera;
    this.draw += (back - this.draw) * (1 - Math.exp(-dt * 16));
    const across = 0.52 * Math.tan((cam.fov * Math.PI) / 360) * cam.aspect; // half of what a narrow phone shows at the distance of the hand
    const at = new THREE.Vector3(
      Math.min(0.23, across * 0.62),
      -0.18 -
        (1 - ease(this.came)) * (throwing ? 0 : 0.3) -
        this.draw * 0.06 +
        go * 0.12 -
        (s > 0.3 && throwing ? (s - 0.3) * 3 : 0),
      -0.52 + this.draw * 0.13 - go * 0.3,
    );
    cam.updateMatrixWorld();
    hand.position.copy(cam.localToWorld(at));
    hand.quaternion
      .copy(cam.quaternion)
      .multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.35 - this.draw * 0.7 + go * 0.9, 0.12, 0)));
    world.carry.glow(hand.position, dt);
    hand.updateMatrixWorld(true);
  }
  private came = 0;
  private draw = 0;
}
