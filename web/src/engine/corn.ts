// Cornhole, as long as nobody plays: two boards and a crate with eight bags in the shed, how they are carried to the lawn and back, and what the prompts offer. The game itself is in corn-game.ts,
// which is loaded when the boards come out. The service keeps the game (web/server/corn.ts). Without it, the same rules run in this page.
import * as THREE from 'three/webgpu';
import { BASE, COURT, DEEP, FRONT, GRASS, lawn, LONG, SLOPE, WIDE } from '../../server/bags';
import type { CornTold } from '../../server/corn';
import { Around } from './around';
import type { Act } from './carry';
import type { CornGame } from './corn-game';
import { calm } from './controls';
import { toThree } from './coords';
import { solid, type Solid } from './player';
import type { Usable, World } from './world';

/** at, turn, roll: how a thing stands in the shed. */
interface Place {
  item: string;
  at: number[];
  turn: number;
  roll: number;
  parts: string[];
}
export interface CornConfig {
  chunk?: string;
  boards: Place[];
  bags: Place[];
  crate: Place;
  legs: { object: string; travel: number };
}
interface Pose {
  p: THREE.Vector3;
  q: THREE.Quaternion;
}
interface Board {
  root: THREE.Group;
  home: Pose;
  out: Pose;
  legs: THREE.Object3D[];
  light: Around;
  zones: string[];
  end: number;
  solid: Solid;
  /** The same for the mower, whose body starts higher: it would roll over the low end. */
  high: Solid;
  proxy: THREE.Mesh;
}
export interface Sack {
  root: THREE.Group;
  mesh: THREE.Mesh;
  home: Pose;
}

const UP = new THREE.Vector3(0, 1, 0);
const X = new THREE.Vector3(1, 0, 0);
const NEAR = 1.5;
const CARRY = 2.4;
const LAG = 0.45; // CARRY: seconds on the way to the lawn. LAG: how much later the next thing follows
const DOOR = [-9.95, 14.15, 0.75];
const FRONTED = [-8.2, 14.3, 0.5]; // through the middle of the doors of the shed, and in front of them
const ease = (k: number) => {
  const t = Math.min(1, Math.max(0, k));
  return t * t * (3 - 2 * t);
};
const pose = (c: Place): Pose => ({
  p: toThree(c.at),
  q: new THREE.Quaternion()
    .setFromAxisAngle(UP, THREE.MathUtils.degToRad(c.turn))
    .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, -1), THREE.MathUtils.degToRad(c.roll))),
});

export class Corn {
  told: CornTold | null = null;
  /** When that was, by the clock of this page. */
  heard = 0;
  game: CornGame | null = null;
  /** Talks to the service. Null while there is none. */
  link: ((...m: unknown[]) => void) | null = null;
  readonly boards: Board[];
  readonly bags: Sack[];
  readonly crate: THREE.Group;
  private shed: Around;
  private boxes: Around;
  readonly bagLight: Around;
  readonly bagZones = ['shed'];
  private coming: Promise<CornGame | null> | null = null;
  /** 0: everything is in the shed. 1: it is on the lawn. */
  private k = 0;
  private goal = 0;

  constructor(
    readonly world: World,
    readonly cfg: CornConfig,
    find: (n: string) => THREE.Object3D,
    parent: THREE.Group,
  ) {
    const room = (p: THREE.Vector3) => world.plan.roomAt(p) ?? world.plan.outside;
    const group = (c: Place) => {
      const g = new THREE.Group();
      const h = pose(c);
      g.name = c.item;
      g.position.copy(h.p);
      g.quaternion.copy(h.q);
      parent.add(g);
      g.updateMatrixWorld(true);
      const parts = c.parts.map(find);
      const all = new Set(parts);
      for (const o of parts) if (!all.has(o.parent!)) g.attach(o);
      return g;
    };
    const light = (at: THREE.Vector3) => {
      const l = new Around(room(at));
      l.follow(room(at), at);
      return l;
    };
    this.boards = cfg.boards.map((c, i) => {
      const root = group(c);
      const home = pose(c);
      const legs: THREE.Object3D[] = [];
      const end = i ? 1 : -1;
      root.traverse(o => {
        if (o.name.endsWith(cfg.legs.object) || o.userData.part === cfg.legs.object) legs.push(o);
      });
      for (const l of legs) l.userData.rest = l.quaternion.clone();
      const proxy = new THREE.Mesh(
        new THREE.BoxGeometry(WIDE, DEEP + 0.02, LONG).translate(0, DEEP / 2, 0),
        new THREE.MeshBasicMaterial(),
      );
      proxy.layers.disableAll();
      proxy.name = 'corn-aim';
      root.add(proxy);
      const body = solid(
        [new THREE.Mesh(new THREE.BoxGeometry(WIDE, DEEP + 0.1, LONG).translate(0, DEEP / 2 - 0.05, 0))],
        null,
      );
      body.object = root;
      const high = solid([new THREE.Mesh(new THREE.BoxGeometry(WIDE, 1.2, LONG))], null);
      high.object = root;
      return {
        root,
        home,
        out: this.lies(end),
        legs,
        light: light(home.p),
        zones: ['shed'],
        end,
        solid: body,
        high,
        proxy,
      };
    });
    this.crate = group(cfg.crate);
    {
      const m = new THREE.Mesh(
        new THREE.BoxGeometry(0.38, 0.17, 0.23).translate(0, 0.085, 0),
        new THREE.MeshBasicMaterial(),
      );
      m.layers.disableAll();
      m.name = 'corn-aim';
      this.crate.add(m);
    }
    this.shed = light(this.crate.position);
    this.boxes = light(this.crate.position);
    this.bagLight = this.boxes;
    this.bags = cfg.bags.map(c => {
      const root = group(c);
      let mesh: THREE.Mesh | null = null;
      root.traverse(o => {
        if ((o as THREE.Mesh).isMesh) mesh ??= o as THREE.Mesh;
      });
      return { root, mesh: mesh!, home: pose(c) };
    });
  }
  private *meshes(o: THREE.Object3D) {
    const all: THREE.Mesh[] = [];
    o.traverse(m => {
      if ((m as THREE.Mesh).isMesh && m.name !== 'corn-aim') all.push(m as THREE.Mesh);
    });
    yield* all;
  }
  /** They take their light from wherever they are. */
  async dress() {
    const jobs: Promise<void>[] = [];
    const on = (o: THREE.Object3D, room: Around, zones: string[]) => {
      for (const m of this.meshes(o)) {
        if (m.userData.spot) m.userData.spot.zones = zones;
        jobs.push(
          this.world.materials.get((m.material as THREE.Material).name, { atlas: null, room }).then(q => {
            m.material = q;
          }),
        );
      }
    };
    for (const b of this.boards) on(b.root, b.light, b.zones);
    on(this.crate, this.shed, ['shed']);
    for (const b of this.bags) on(b.root, this.bagLight, this.bagZones);
    await Promise.all(jobs);
  }

  // ---------------------------------------------- the place on the lawn

  /** From the axes of the court (see bags.ts) into the house. */
  toWorld(x: number, y: number, z: number, out = new THREE.Vector3()) {
    const [cx, cy, turn, cz] = COURT;
    const a = THREE.MathUtils.degToRad(turn);
    const c = Math.cos(a);
    const s = Math.sin(a);
    return out.set(cx + x * c - y * s, cz + z, -(cy + x * s + y * c));
  }
  /** And back. */
  toCourt(p: THREE.Vector3): [number, number, number] {
    const [cx, cy, turn, cz] = COURT;
    const a = THREE.MathUtils.degToRad(turn);
    const c = Math.cos(a);
    const s = Math.sin(a);
    const x = p.x - cx;
    const y = -p.z - cy;
    return [x * c + y * s, y * c - x * s, p.y - cz];
  }
  /** How a board stands at one end: its front edge toward the other one. */
  private lies(end: number): Pose {
    const c = Math.cos(SLOPE);
    const s = Math.sin(SLOPE);
    const o = this.toWorld(0, 0, 0);
    const way = (x: number, y: number, z: number) => this.toWorld(x, y, z).sub(o);
    const along = way(end * c, 0, s);
    const up = way(-end * s, 0, c);
    const x = along.clone().cross(up);
    return {
      p: this.toWorld(end * (FRONT + (LONG / 2) * c), 0, BASE + (LONG / 2) * s),
      q: new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, up, along.negate())),
    };
  }

  // ---------------------------------------------- news

  private load() {
    return (this.coming ??= import('./corn-game')
      .then(({ CornGame }) => (this.game = new CornGame(this)))
      .catch(e => {
        this.coming = null;
        console.warn('Cornhole did not start:', (e as Error).message);
        return null;
      }));
  }
  hear(told: CornTold) {
    const first = !this.told && !!this.link;
    const was = this.up;
    this.told = told;
    this.heard = performance.now();
    this.goal = told.up ? 1 : 0;
    if (first && told.up) {
      this.k = 1;
      this.place();
    } // it stood there before this visitor came
    else if (was && !told.up) for (const o of this.world.openings) if (/^shed-door/.test(o.cfg.id)) o.target = 1;
    if (this.game) this.game.hear(told, first);
    else if (told.up) void this.load().then(g => g?.hear(this.told!, true));
  }
  ask(...m: unknown[]) {
    if (this.link) this.link(...m);
    else void this.load().then(g => g?.alone(m));
  }
  /** The service is gone. */
  lost() {
    const had = this.link;
    this.link = null;
    if (had && this.told?.up) void this.load().then(g => g?.alone(null));
  }

  get up() {
    return !!this.told?.up;
  }
  /** Whether everything stands on the lawn. */
  get ready() {
    return this.up && this.k >= 1;
  }
  get moving() {
    return this.k !== this.goal;
  }
  /** Which side this visitor plays, or -1. */
  get side() {
    return this.told?.players.indexOf(this.world.who) ?? -1;
  }
  /** This visitor is in the middle of a game. */
  get playing() {
    return this.on && this.side >= 0;
  }
  /** Somebody plays right now. */
  get on() {
    const t = this.told;
    return !!t && t.players[0] !== -1 && !t.over;
  }

  // ---------------------------------------------- what can be done

  /** Whether the mower is where the boards go. */
  private get blocked() {
    const { mower } = this.world;
    if (!mower) return false;
    const [x, y] = this.toCourt(mower.at);
    return Math.abs(x) < FRONT + LONG + 0.9 && Math.abs(x) > FRONT - 0.9 && Math.abs(y) < 1.4;
  }
  offer(): Usable | null {
    const { told: t, side, on } = this;
    if (this.moving) return null;
    if (!t?.up)
      return {
        label: () => (this.blocked ? 'The mower stands where the boards go' : 'Set up cornhole on the lawn'),
        use: () => {
          if (!this.blocked) this.ask('up');
        },
        reach: 2.1,
      };
    const away = { label: 'Put cornhole away', use: () => this.ask('down') };
    const stop = { label: 'Stop playing', use: () => this.ask('stop') };
    if (on && side >= 0)
      return t.thrown === 8 && this.game?.calm
        ? { label: () => 'Pick up the bags', use: () => this.ask('next'), also: () => stop, reach: 3.1 }
        : { label: () => stop.label, use: stop.use, also: () => (t.alone ? away : null), reach: 2.1 };
    if (on) return t.alone ? { label: () => 'Play along', use: () => this.ask('play'), reach: 3.1 } : null;
    return {
      label: () => (t.over && side >= 0 ? 'Play again' : 'Play cornhole'),
      use: () => this.ask('play'),
      also: () => away,
      reach: 3.1,
    };
  }
  /** With a bag in the hand. */
  get action(): Act | null {
    return this.game?.action ?? null;
  }
  /** What to say when there is nothing to do. */
  get hint() {
    return this.game?.hint ?? '';
  }

  // ---------------------------------------------- moving everything

  /** From the shed through its doors to the lawn, or back, one thing after the other. */
  private way(from: Pose, to: Pose, k: number, spin: number, root: THREE.Object3D) {
    if (k <= 0 || k >= 1) {
      const e = k <= 0 ? from : to;
      root.position.copy(e.p);
      root.quaternion.copy(e.q);
      return;
    }
    const path = new THREE.CatmullRomCurve3(
      [
        from.p,
        toThree(DOOR),
        toThree(FRONTED),
        to.p
          .clone()
          .lerp(toThree(FRONTED), 0.25)
          .setY(to.p.y + 1.0),
        to.p,
      ],
      false,
      'centripetal',
    );
    const e = ease(k);
    root.position.copy(path.getPointAt(e));
    root.quaternion
      .slerpQuaternions(from.q, to.q, ease((e - 0.15) / 0.8))
      .premultiply(new THREE.Quaternion().setFromAxisAngle(UP, spin * Math.sin(Math.PI * e)));
  }
  /** Where a bag lies that nobody has thrown yet: in two stacks beside the board of whoever throws, the next one on top. Its middle, in the axes of the court, and how it is turned. */
  waits(i: number, end = this.told?.end ?? -1): [number, number, number, number] {
    const y = i < 4 ? -0.58 : 0.58;
    return [
      end * (FRONT + 0.32) + ((i % 3) - 1) * 0.004,
      y,
      lawn(y) + GRASS + (3 - (i % 4)) * 0.0295,
      ((i % 3) - 1) * 0.09,
    ];
  }
  place() {
    const all = CARRY + LAG * 2 + 0.06 * 8;
    const t = this.k * all;
    const at = (lag: number) => (t - lag) / CARRY;
    this.boards.forEach((b, i) => {
      const k = at(i * LAG);
      this.way(b.home, b.out, k, i ? 0.4 : -0.4, b.root);
      const open = ease((k - 0.72) / 0.28);
      for (const l of b.legs)
        l.quaternion
          .copy(l.userData.rest)
          .multiply(new THREE.Quaternion().setFromAxisAngle(X, THREE.MathUtils.degToRad(this.cfg.legs.travel) * open));
      b.root.updateMatrixWorld(true);
    });
    if (!this.game?.owns)
      this.bags.forEach((b, i) => {
        this.way(b.home, this.stack(i), at(2 * LAG + 0.06 * (7 - (i % 4))), 0, b.root);
        b.root.updateMatrixWorld(true);
      });
    const out = this.k > 0;
    for (const z of [...this.boards.map(b => b.zones), this.bagZones])
      z.splice(0, 9, ...(!out ? ['shed'] : this.k < 1 ? ['shed', 'outside'] : ['outside']));
    this.world.sky.shadows.touch();
    const { solids } = this.world;
    for (const b of this.boards) {
      const i = solids.indexOf(b.solid);
      if (this.k >= 1 && i < 0) solids.push(b.solid);
      else if (this.k < 1 && i >= 0) solids.splice(i, 1);
      const { fences } = this.world.mower ?? {};
      const n = fences?.indexOf(b.high) ?? 0;
      if (this.k >= 1 && n < 0) fences!.push(b.high);
      else if (this.k < 1 && n >= 0) fences?.splice(n, 1);
    }
  }
  private stack(i: number): Pose {
    const [x, y, z, turn] = this.waits(i);
    return {
      p: this.toWorld(x, y, z - 0.015),
      q: new THREE.Quaternion().setFromAxisAngle(UP, THREE.MathUtils.degToRad(COURT[2]) + turn),
    };
  }
  tick(dt: number, eye: THREE.Vector3) {
    if (this.moving) {
      const all = CARRY + LAG * 2 + 0.06 * 8;
      const was = this.k;
      if (calm) this.k = this.goal;
      else this.k = this.goal > this.k ? Math.min(1, this.k + dt / all) : Math.max(0, this.k - dt / all);
      this.place();
      if (this.k === this.goal) {
        this.world.sounds.play('thud', this.boards[0].root.position, 0.8, 0.6);
        if (!was || !this.k) this.world.sounds.play('thud', this.boards[1].root.position, 0.75, 0.5);
      }
    }
    for (const b of this.boards) this.lit(b.light, b.root.position, eye, dt);
    this.lit(this.shed, this.crate.position, eye, dt);
    this.lit(this.bagLight, this.bagAt, eye, dt);
    if (this.k >= 1 || this.game) this.game?.tick(dt);
  }
  /** Where the light of the bags comes from. */
  get bagAt() {
    return this.game?.owns ? this.game.middle : this.bags[0].root.position;
  }
  private spot = new THREE.Vector3();
  private lit(l: Around, p: THREE.Vector3, eye: THREE.Vector3, dt: number) {
    if (p.distanceToSquared(eye) > 900) return;
    this.spot.copy(p).setY(p.y + 0.25);
    l.follow(this.world.plan.roomAt(this.spot) ?? this.world.plan.outside, this.spot, dt);
  }
  /** The bag that a visitor has in their hand, for their character. */
  sample(who: number) {
    return this.bags[this.told?.players[1] === who ? 4 : 0].root;
  }
  near(p: THREE.Vector3) {
    const [x, y] = this.toCourt(p);
    return Math.abs(x) < FRONT + LONG + NEAR && Math.abs(y) < 4;
  }
}
