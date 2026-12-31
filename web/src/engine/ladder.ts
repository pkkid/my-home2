// The extension ladder from the shed: a visitor carries it with both hands, leans it against an eave, climbs it, and walks on the roofs.
// It is somewhere on one of four ways: on its hooks, in somebody's hands, standing at an eave, or lying on the ground. Every way fits into a few numbers, which the other visitors get.
import * as THREE from 'three/webgpu';
import { leftward } from './arms';
import { Around } from './around';
import { NEAR_LAYER } from './camera-layers';
import { toThree } from './coords';
import type { Act } from './carry';
import { barred } from './grasp';
import type { Hold } from './limb';
import type { Materials, Room } from './materials';
import { ease } from './openings';
import { shove, solid, type Player, type Seat, type Slope, type Solid } from './player';
import type { Sounds } from './sound';
import { USUAL } from './stature';
import { tsl } from './tsl';
const { uniform, vec3 } = tsl;

/** The part of a step in which a hand or foot is in the air. In between, all four hold on. */
const MOVE = 0.32;
/** An edge of a roof where the ladder may lean, in house coordinates. out: away from the house. */
export interface Eave {
  id: string;
  from: number[];
  to: number[];
  z: number;
  out: number[];
}
/** One slope of a roof: the rectangle it covers, a point on it, and how much it rises along x and y. */
export interface Slant {
  id: string;
  plan: number[];
  at: number[];
  fall: number[];
}
/** at, turn, roll: how it hangs on its hooks. rungs: see asset.json. */
export interface LadderConfig {
  item: string;
  chunk?: string;
  at: number[];
  turn: number;
  roll: number;
  parts: { base: string; fly: string };
  long: number;
  travel: number;
  rungs: { first: number; apart: number; count: number; base: number; fly: number; back: number };
  eaves: Eave[];
  roofs: Slant[];
  /** Raised beds: nobody puts a ladder between the lettuce. */
  beds: number[][];
}
export interface LadderWorld {
  solids: Solid[];
  room: (p: THREE.Vector3) => Room;
  /** '' outdoors. */
  zone: (p: THREE.Vector3) => string;
  sounds: Sounds;
  calm: () => boolean;
  moved: () => void;
  sit: (seat: Seat, left?: () => void) => void;
  empty: (climbs?: boolean) => void;
  /** Whether something is in the right hand. */
  full: () => boolean;
  /** The visitor's right hand around a rung, and later also the left one. */
  hands: THREE.Group;
}

const HOME = 0;
const HELD = 1;
const STANDS = 2;
const LIES = 3;
const LEAN = THREE.MathUtils.degToRad(14.5);
const PAST = 0.8; // how far it leans, the usual one in four, and how far it reaches past the eave, so that there is something to hold on to
const CLIMB = 0.85;
const QUICK = 1.45;
const EYES = 1.55;
const AWAY = 0.02; // meters a second on the rungs, and where the eyes of the climber are, seen from the feet
const ON = 0.45;
const OVER = 0.95; // the way from the ground to the first rung, and from the last one onto the roof
const HIGH = 1.6;
const STEEP = 1.0;
const HILLY = 0.5; // what counts as up on a roof. Steeper roofs than STEEP cannot be walked on, and those steeper than HILLY only slowly
const TILTS = [0, 0.15, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3];
const UP = new THREE.Vector3(0, 1, 0);
const X = new THREE.Vector3(1, 0, 0);
const fix = new THREE.Vector3();
const q0 = new THREE.Quaternion();
const m0 = new THREE.Matrix4();

interface Pose {
  p: THREE.Vector3;
  q: THREE.Quaternion;
  out: number;
}
/** A place where it can stand. s: how far up the ladder the eave is. low, high: where a visitor stands before and after. */
interface Stand {
  value: number[];
  s: number;
  low: THREE.Vector3;
  high: THREE.Vector3;
  out: THREE.Vector3;
}
interface Lip {
  off: number;
  y: number;
}

export class Ladder {
  readonly root = new THREE.Group();
  readonly solid: Solid;
  readonly seat: Seat;
  readonly proxy: THREE.Mesh;
  readonly ghost = new THREE.Group();
  /** So bright that the outline shows the same by day and by night. */
  readonly bright: any = uniform(1);
  private glow: any = uniform(0);
  private base: THREE.Object3D;
  private fly: THREE.Object3D;
  private rest: THREE.Vector3;
  private ghostFly = new THREE.Group();
  private home: Pose;
  private light: Around;
  private value = [HOME];
  private shown: Pose;
  private from: Pose;
  private k = 1;
  private boxes = new Map<number, Solid>();
  private lips = new Map<string, Lip>();
  /** Somebody else is on it, and somebody else is on a roof. */
  busy = false;
  crowded = false;
  /** Rooms it may be seen in. */
  readonly zones = ['shed'];
  /** What there is to say for a moment. */
  note = '';
  private said = 0;

  constructor(
    readonly cfg: LadderConfig,
    find: (n: string) => THREE.Object3D,
    parent: THREE.Group,
    private world: LadderWorld,
  ) {
    this.home = {
      p: toThree(cfg.at),
      q: new THREE.Quaternion()
        .setFromAxisAngle(UP, THREE.MathUtils.degToRad(cfg.turn))
        .multiply(q0.setFromAxisAngle(new THREE.Vector3(0, 0, -1), THREE.MathUtils.degToRad(cfg.roll))),
      out: 0,
    };
    this.shown = this.copy(this.home);
    this.from = this.copy(this.home);
    this.base = find(cfg.parts.base);
    this.fly = find(cfg.parts.fly);
    this.root.name = cfg.item;
    this.root.position.copy(this.home.p);
    this.root.quaternion.copy(this.home.q);
    parent.add(this.root);
    this.root.updateMatrixWorld(true);
    this.root.attach(this.base);
    this.root.attach(this.fly);
    this.rest = this.fly.position.clone();
    this.solid = { ...this.boxed(0) };
    this.light = new Around(world.room(this.home.p));
    this.light.follow(world.room(this.home.p), this.home.p);
    this.proxy = new THREE.Mesh(
      new THREE.BoxGeometry(0.46, 1, 0.16).translate(0, 0.5, 0.036),
      new THREE.MeshBasicMaterial(),
    );
    this.proxy.layers.disableAll();
    this.proxy.scale.y = cfg.long;
    this.proxy.name = 'ladder-aim';
    this.root.add(this.proxy); // nobody has to aim at a rung
    this.seat = {
      id: cfg.item,
      eye: new THREE.Vector3(),
      way: new THREE.Vector3(),
      stand: new THREE.Vector3(),
      lying: false,
      drives: true,
      exact: true,
    };
    const m: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
    m.colorNode = vec3(1, 0.96, 0.88).mul(this.bright);
    m.opacityNode = this.glow;
    m.fog = false;
    m.name = 'ladder-ghost';
    for (const [o, to] of [
      [this.base, this.ghost],
      [this.fly, this.ghostFly],
    ] as const)
      o.traverse(c => {
        if (!(c as any).isMesh) return;
        const g = new THREE.Mesh((c as THREE.Mesh).geometry, m);
        g.matrixAutoUpdate = false;
        g.matrix.copy(this.root.matrixWorld).invert().multiply(c.matrixWorld);
        g.layers.set(NEAR_LAYER);
        g.renderOrder = 5;
        to.add(g);
      });
    this.ghost.add(this.ghostFly);
    this.ghost.visible = false;
    parent.add(this.ghost);
    this.put();
  }
  get meshes() {
    const out: THREE.Mesh[] = [];
    for (const o of [this.base, this.fly])
      o.traverse(c => {
        if ((c as any).isMesh) out.push(c as THREE.Mesh);
      });
    return out;
  }
  async dress(materials: Materials) {
    await Promise.all(
      this.meshes.map(async m => {
        m.material = await materials.get((m.material as THREE.Material).name, { atlas: null, room: this.light });
      }),
    );
  }

  // ------------------------------------------------ where it is

  private copy(p: Pose): Pose {
    return { p: p.p.clone(), q: p.q.clone(), out: p.out };
  }
  /** One box around it for bodies. */
  private boxed(out: number) {
    let s = this.boxes.get(out);
    if (!s) {
      const h = this.cfg.long + out;
      const o = new THREE.Mesh(new THREE.BoxGeometry(0.44, h, 0.13).translate(0, h / 2, 0.036));
      this.boxes.set(out, (s = solid([o], null)));
      s.object = this.root;
    }
    return s;
  }
  private pose(v: number[]): Pose {
    if (v[0] === STANDS || v[0] === LIES)
      return {
        p: new THREE.Vector3(v[1], v[2], v[3]),
        q: new THREE.Quaternion().setFromAxisAngle(UP, v[4]).multiply(q0.setFromAxisAngle(X, -v[5])),
        out: v[0] === STANDS ? v[6] : 0,
      };
    return v[0] === HELD && this.hand ? this.hand : this.home;
  }
  private put() {
    const { p, q, out } = this.shown;
    this.root.position.copy(p);
    this.root.quaternion.copy(q);
    this.fly.position.copy(this.rest);
    this.fly.position.y += out;
    this.proxy.scale.y = this.cfg.long + out;
    this.root.updateMatrixWorld(true);
  }
  /** Changes where it is. Everybody sees it glide there. */
  private go(v: number[], instant = false) {
    const was = this.value;
    this.value = v;
    this.stand = null;
    this.from = this.copy(this.shown);
    this.k = instant ? 1 : 0;
    const s = this.boxed(v[0] === STANDS ? v[6] : 0);
    this.solid.bvh = s.bvh;
    this.solid.reach = v[0] === HELD ? -1e9 : s.reach;
    if (v[0] !== HELD) {
      this.hand = null;
      this.shown = this.pose(v);
      this.put();
      this.shown = instant ? this.shown : this.copy(this.from);
    }
    if (!instant && String(was) !== String(v)) this.world.sounds.play('rattle', this.from.p);
    this.world.moved();
  }
  get mode() {
    return this.value[0];
  }
  get stands() {
    return this.mode === STANDS;
  }
  /** Which way whoever climbs it faces. */
  get facing() {
    return this.value[4] ?? 0;
  }
  get atHome() {
    return this.mode === HOME;
  }
  /** This visitor has it. */
  mine = false;
  /** The character of another visitor who has it, or -1. */
  get holder() {
    return this.mode === HELD && !this.mine ? this.value[1] : -1;
  }

  // ------------------------------------------------ the others

  news(me: number) {
    return this.mine ? [HELD, me] : this.value;
  }
  /** me: this visitor's character. The lower number keeps what two took at once. */
  hear(v: number[], me: number, instant = false) {
    if (this.mine) {
      if (v[0] !== HELD || v[1] > me) return;
      this.mine = false;
    }
    this.hand = null;
    this.go([...v], instant);
  }
  /** Where the visitor is who has it. */
  led(feet: THREE.Vector3, yaw: number, dt: number) {
    this.hold(feet, yaw, dt);
  }
  /** It goes back to its hooks, because whoever had it is gone. */
  back() {
    this.mine = false;
    this.go([HOME]);
  }

  // ------------------------------------------------ in the hands

  private hand: Pose | null = null;
  private yaw = 0;
  private tilt = 0;
  private shift = 0;
  /** How far it is to the next solid thing. */
  private free(from: THREE.Vector3, way: THREE.Vector3, far: number) {
    const ray = new THREE.Ray(from, way);
    const local = new THREE.Ray();
    let best = far;
    for (const s of this.world.solids) {
      if (s === this.solid) continue;
      const m = s.object?.matrixWorld;
      if (m && Math.hypot(m.elements[12] - from.x, m.elements[14] - from.z) > s.reach + far) continue;
      const h = s.bvh.raycastFirst(
        m ? local.copy(ray).applyMatrix4(m0.copy(m).invert()) : ray,
        THREE.DoubleSide,
        0,
        best,
      );
      if (h && h.distance < best) best = h.distance;
    }
    return best;
  }
  /** On its side at the right hip. Its ends keep out of walls: it slides along itself first, and then its front goes up. */
  private hold(feet: THREE.Vector3, yaw: number, dt: number) {
    const fresh = !this.hand;
    const turn = Math.atan2(Math.sin(yaw - this.yaw), Math.cos(yaw - this.yaw));
    this.yaw = fresh ? yaw : this.yaw + turn * (1 - Math.exp(-dt * 11));
    const s = Math.sin(this.yaw);
    const c = Math.cos(this.yaw);
    const ahead = new THREE.Vector3(-s, 0, -c);
    const right = new THREE.Vector3(c, 0, -s);
    const half = this.cfg.long / 2;
    const mid = feet.clone().addScaledVector(right, 0.4).addScaledVector(ahead, 0.12);
    mid.y += 0.78;
    const side = this.free(feet.clone().setY(mid.y), right, 0.55);
    if (side < 0.55) mid.addScaledVector(right, side - 0.55);
    const along = (t: number) => ahead.clone().multiplyScalar(Math.cos(t)).addScaledVector(UP, Math.sin(t));
    let tilt = TILTS[TILTS.length - 1];
    let shift = 0;
    for (const t of TILTS) {
      const d = along(t);
      const a = this.free(mid, d, half * 2) - 0.06;
      const b = this.free(mid, d.clone().negate(), half * 2) - 0.06;
      if (a + b >= half * 2 || t === tilt) {
        tilt = t;
        shift = THREE.MathUtils.clamp(0, Math.min(half - b, a - half), Math.max(half - b, a - half));
        break;
      }
    }
    const k = fresh ? 1 : 1 - Math.exp(-dt * 8);
    this.tilt += (tilt - this.tilt) * k;
    this.shift += (shift - this.shift) * k;
    const y = along(this.tilt);
    const x = UP.clone().addScaledVector(y, -y.y).normalize();
    const z = x.clone().cross(y);
    this.hand = {
      p: mid.addScaledVector(y, this.shift - half),
      q: new THREE.Quaternion().setFromRotationMatrix(m0.makeBasis(x, y, z)),
      out: 0,
    };
  }
  /** Where the wrists of whoever carries it are, left and right. */
  /** The upper rail, in the right hand of whoever carries it: at the side, from its middle, as people do. */
  rails(): (Hold | null)[] {
    const along = new THREE.Vector3(0, 1, 0).applyQuaternion(this.root.quaternion);
    return [null, { kind: 'rung', frame: barred(this.grasps()[1], along), free: true }];
  }
  grasps() {
    const { root, cfg, shift } = this;
    const half = cfg.long / 2 - shift;
    return [
      root.localToWorld(new THREE.Vector3(0.225, half + 0.2, 0.05)),
      root.localToWorld(new THREE.Vector3(0.235, half - 0.1, 0.0)),
    ];
  }

  private grab(player: Player) {
    if (this.mode === HELD || this.busy || this.climbing) return;
    this.world.empty();
    this.mine = true;
    this.last.copy(player.feet);
    this.lastYaw = player.yaw;
    this.hand = null;
    this.go([HELD, 0]);
  }
  private last = new THREE.Vector3();
  private lastYaw = 0;

  // ------------------------------------------------ leaning it against an eave

  /** The height of the ground below a point, or null. */
  private ground(x: number, z: number, from: number) {
    const ray = new THREE.Ray(new THREE.Vector3(x, from, z), new THREE.Vector3(0, -1, 0));
    let y = -Infinity;
    for (const s of this.world.solids)
      if (!s.object) {
        const h = s.bvh.raycastFirst(ray, THREE.DoubleSide);
        if (h) y = Math.max(y, h.point.y);
      }
    return y > -Infinity ? y : null;
  }
  /** The outermost edge up there, which is the gutter where there is one. */
  lip(e: Eave): Lip {
    let l = this.lips.get(e.id);
    if (!l) {
      l = { off: 0, y: e.z };
      const at = (off: number) =>
        toThree([(e.from[0] + e.to[0]) / 2 + e.out[0] * off, (e.from[1] + e.to[1]) / 2 + e.out[1] * off, e.z + 0.3]);
      for (let off = 0.3; off > -0.1; off -= 0.005) {
        const p = at(off);
        const y = this.ground(p.x, p.z, p.y);
        if (y !== null && y > e.z - 0.25) {
          l = { off, y };
          break;
        }
      }
      this.lips.set(e.id, l);
    }
    return l;
  }
  private clear(a: THREE.Vector3, b: THREE.Vector3, radius: number) {
    return !this.world.solids.some(s => s !== this.solid && shove(s, a, b, radius, fix));
  }

  private standAt(e: Eave, t: number, near: number, player: Player): Stand | null {
    const { cfg } = this;
    const lip = this.lip(e);
    const back = -cfg.rungs.back;
    const sin = Math.sin(LEAN);
    const cos = Math.cos(LEAN);
    const out = new THREE.Vector3(e.out[0], 0, -e.out[1]);
    const len = Math.hypot(e.to[0] - e.from[0], e.to[1] - e.from[1]);
    const edge = toThree([
      e.from[0] + ((e.to[0] - e.from[0]) * t) / len,
      e.from[1] + ((e.to[1] - e.from[1]) * t) / len,
      lip.y,
    ]).addScaledVector(out, lip.off);
    const side = new THREE.Vector3(out.z, 0, -out.x);
    const foot = edge.clone();
    let g: number | null = near;
    let s = 0;
    let was = near;
    for (let k = 0; k < 4; k++) {
      was = g;
      s = (lip.y - g - back * sin) / cos;
      foot.copy(edge).addScaledVector(out, s * sin - back * cos);
      const l = this.ground(foot.x + side.x * 0.2, foot.z + side.z * 0.2, lip.y - 0.35);
      const r = this.ground(foot.x - side.x * 0.2, foot.z - side.z * 0.2, lip.y - 0.35);
      if (l === null || r === null || Math.abs(l - r) > 0.09) return null;
      g = (l + r) / 2;
    }
    if (Math.abs(g - was) > 0.03 || Math.abs(g - near) > 0.5 || lip.y - g < 1.5) return null;
    if (
      cfg.beds.some(
        ([x0, y0, x1, y1]) => foot.x > x0 - 0.28 && foot.x < x1 + 0.28 && -foot.z > y0 - 0.05 && -foot.z < y1 + 0.05,
      )
    )
      return null;
    foot.y = g;
    const need = Math.ceil((s + PAST - cfg.long) / cfg.rungs.apart - 1e-6) * cfg.rungs.apart;
    const pulled = THREE.MathUtils.clamp(need, 0, cfg.travel);
    if (cfg.long + pulled < s + 0.55) return null;
    const value = [STANDS, foot.x, foot.y, foot.z, Math.atan2(out.x, out.z), LEAN, pulled].map(
      v => Math.round(v * 1000) / 1000,
    );
    const { p, q } = this.pose(value);
    const at = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z).applyQuaternion(q).add(p);
    if (
      ![-0.2, 0.2].every(x => this.clear(at(x, 0.2, 0.04), at(x, s - 0.2, 0.04), 0.05)) ||
      !this.clear(at(0, 0.8, 0.36), at(0, s + 1.2, 0.36), 0.2)
    )
      return null;
    const ends = this.ends(foot, edge, out, lip.y, player);
    return ends && { value, s, out, ...ends };
  }
  private ends(foot: THREE.Vector3, edge: THREE.Vector3, out: THREE.Vector3, eave: number, player: Player) {
    let low: THREE.Vector3 | null = null;
    let high: THREE.Vector3 | null = null;
    for (const d of [0.5, 0.65, 0.8, 1]) {
      const p = foot.clone().addScaledVector(out, d);
      const y = player.room(p);
      if (y !== null) {
        low = p.setY(y);
        break;
      }
    }
    for (const d of [0.68, 0.85, 1.05]) {
      const p = edge.clone().addScaledVector(out, -d);
      const y = this.ground(p.x, p.z, eave + 1.4);
      if (y === null || y < eave - 0.1) continue;
      const r = player.room(p.setY(y));
      if (r !== null) {
        high = p.setY(r);
        break;
      }
    }
    return low && high && { low, high };
  }
  /** The best place at an eave in front of the visitor. */
  private seek(player: Player): Stand | null {
    const { feet, yaw } = player;
    const look = [-Math.sin(yaw), Math.cos(yaw)];
    const x = feet.x;
    const y = -feet.z;
    const all: { e: Eave; t: number; cost: number }[] = [];
    for (const e of this.cfg.eaves) {
      if (feet.y > e.z - 1.2) continue;
      const len = Math.hypot(e.to[0] - e.from[0], e.to[1] - e.from[1]);
      const w = [(e.to[0] - e.from[0]) / len, (e.to[1] - e.from[1]) / len];
      const away = (x - e.from[0]) * e.out[0] + (y - e.from[1]) * e.out[1];
      const to = -(look[0] * e.out[0] + look[1] * e.out[1]);
      if (away < 0.1 || away > 4 || to < 0.4) continue;
      const beside =
        (x - e.from[0]) * w[0] +
        (y - e.from[1]) * w[1] +
        THREE.MathUtils.clamp((away * (look[0] * w[0] + look[1] * w[1])) / to, -1.5, 1.5);
      if (beside < -1.2 || beside > len + 1.2) continue;
      const t0 = THREE.MathUtils.clamp(beside, 0.32, len - 0.32);
      for (const d of [0, 0.12, -0.12, 0.25, -0.25, 0.4, -0.4, 0.6, -0.6, 0.9, -0.9])
        if (t0 + d >= 0.3 && t0 + d <= len - 0.3)
          all.push({ e, t: t0 + d, cost: away + Math.abs(d) * 1.5 + Math.abs(beside - t0) });
    }
    for (const { e, t } of all.sort((a, b) => a.cost - b.cost)) {
      const s = this.standAt(e, t, feet.y, player);
      if (s) return s;
    }
    return null;
  }
  private offer: Stand | null = null;
  private asked = { at: new THREE.Vector3(1e9, 0, 0), yaw: 9, wait: 0 };
  /** Asked again only after the visitor moved, and a few times a second at most. */
  private look(dt: number, player: Player) {
    const a = this.asked;
    a.wait -= dt;
    if (!this.mine) {
      this.offer = null;
      a.yaw = 9;
    } else if (a.wait < 0 && (a.at.distanceToSquared(player.feet) > 4e-4 || Math.abs(a.yaw - player.yaw) > 0.01)) {
      a.wait = 0.12;
      a.at.copy(player.feet);
      a.yaw = player.yaw;
      this.offer = this.seek(player);
    }
    const on = !!this.offer && this.mine;
    this.glow.value = THREE.MathUtils.damp(this.glow.value, on ? 0.34 : 0, 14, dt);
    this.ghost.visible = this.glow.value > 0.01;
    if (on) {
      const { p, q, out } = this.pose(this.offer!.value);
      this.ghost.position.copy(p);
      this.ghost.quaternion.copy(q);
      this.ghostFly.position.y = out;
    }
  }

  // ------------------------------------------------ laying it down

  /** A flat place on the ground in front of these feet, the ladder across the view if it fits. */
  private floor(feet: THREE.Vector3, yaw: number): number[] | null {
    const { long } = this.cfg;
    for (const far of [0.9, 1.3, 0.6, 1.8, 2.4])
      for (let k = 0; k < 12; k++)
        for (const ahead of [0, 0.7, -0.7, 1.5, -1.5, 3.1]) {
          const a = yaw + Math.PI / 2 + ((k % 2 ? 1 : -1) * Math.ceil(k / 2) * Math.PI) / 12;
          const d = new THREE.Vector3(-Math.sin(a), 0, -Math.cos(a));
          const mid = feet
            .clone()
            .add(new THREE.Vector3(-Math.sin(yaw + ahead), 0, -Math.cos(yaw + ahead)).multiplyScalar(far));
          const foot = mid.clone().addScaledVector(d, -long / 2);
          if (
            this.world.zone(mid.clone().setY(feet.y + 0.8)) ||
            this.free(feet.clone().setY(feet.y + 0.7), mid.clone().sub(feet).setY(0).normalize(), far) < far - 0.05
          )
            continue;
          const ys = [0, 0.25, 0.5, 0.75, 1].map(t =>
            this.ground(foot.x + d.x * long * t, foot.z + d.z * long * t, feet.y + 0.9),
          );
          if (ys.some(y => y === null || Math.abs(y - feet.y) > 0.5)) continue;
          const h = ys as number[];
          const rise = h[4] - h[0];
          const over = Math.max(...h.map((y, i) => y - h[0] - (rise * i) / 4));
          const under = Math.min(...h.map((y, i) => y - h[0] - (rise * i) / 4));
          if (over - under > 0.1) continue;
          const tip = Math.asin(rise / long);
          foot.y = h[0] + over + 0.05;
          const w = new THREE.Vector3(d.z, 0, -d.x);
          const at = (t: number, x: number) =>
            foot
              .clone()
              .addScaledVector(d, long * t)
              .addScaledVector(w, x)
              .setY(foot.y + rise * t + 0.2);
          if (![-0.2, 0, 0.2].every(x => this.clear(at(0.02, x), at(0.98, x), 0.1))) continue;
          return [LIES, foot.x, foot.y, foot.z, Math.atan2(-d.x, -d.z), Math.PI / 2 - tip].map(
            v => Math.round(v * 1000) / 1000,
          );
        }
    return null;
  }
  /** Lays it down near these feet. Where there is no room at all, it goes back to its hooks. */
  drop(feet = this.last, yaw = this.lastYaw) {
    if (!this.mine) return;
    this.mine = false;
    this.go(this.floor(feet, yaw) ?? [HOME]);
  }

  // ------------------------------------------------ climbing

  climbing = false;
  private at = 0;
  private stand: Stand | null = null;
  private rung = 0;
  private falls: { from: THREE.Vector3; over: THREE.Vector3; to: THREE.Vector3; k: number } | null = null;
  /** On the ladder, or on the way down without it. */
  get busyHere() {
    return this.climbing || !!this.falls;
  }
  /** The two ends of the way, worked out from where it stands. */
  private way(player: Player): Stand | null {
    if (this.stand || !this.stands) return this.stand;
    const v = this.value;
    const { p, q } = this.pose(v);
    const out = new THREE.Vector3(Math.sin(v[4]), 0, Math.cos(v[4]));
    let best: { s: number; edge: THREE.Vector3; y: number } | null = null;
    for (const e of this.cfg.eaves) {
      const l = this.lip(e);
      const a = toThree([...e.from.slice(0, 2), 0]);
      const o = new THREE.Vector3(e.out[0], 0, -e.out[1]);
      if (o.dot(out) < 0.99) continue;
      const s = (l.y - p.y + this.cfg.rungs.back * Math.sin(LEAN)) / Math.cos(LEAN);
      const edge = new THREE.Vector3(0, s, -this.cfg.rungs.back).applyQuaternion(q).add(p);
      const along = new THREE.Vector3(o.z, 0, -o.x);
      const b = toThree([...e.to.slice(0, 2), 0]);
      const t = edge.clone().sub(a).dot(along);
      const u = b.clone().sub(a).dot(along);
      if (Math.abs(edge.clone().sub(a).dot(o) - l.off) < 0.06 && t > Math.min(0, u) && t < Math.max(0, u))
        best = { s, edge, y: l.y };
    }
    const ends = best && this.ends(p, best.edge, out, best.y, player);
    return (this.stand = best && ends && { value: v, s: best.s, out, ...ends });
  }
  private climb(player: Player, top: boolean) {
    const w = this.way(player);
    if (!w || this.busy || this.busyHere) return;
    this.world.empty(true);
    this.climbing = true;
    this.at = top ? this.length - OVER : ON;
    this.rung = Math.round(this.step(this.at) / this.cfg.rungs.apart);
    this.seat.way.copy(w.out).negate();
    this.seat.stand.copy(top ? w.high : w.low);
    this.place();
    this.world.sit(this.seat, () => {
      this.climbing = false;
    });
  }
  /** How far up the ladder the feet are, when the visitor is this far along the whole way. */
  private step(at: number) {
    return this.cfg.rungs.first + THREE.MathUtils.clamp(at - ON, 0, this.length - ON - OVER);
  }
  private get length() {
    return ON + OVER + Math.max(0.2, this.stand!.s - 0.1 - this.cfg.rungs.first);
  }
  /** The spot of the feet on the rungs, seen from the front of the ladder. */
  private rungs(s: number, z = 0) {
    return new THREE.Vector3(0, s, z).applyQuaternion(this.root.quaternion).add(this.root.position);
  }
  private place() {
    const w = this.stand!;
    const at = this.at;
    const s = this.step(at);
    const eye = this.rungs(s).addScaledVector(w.out, AWAY);
    const tall = this.player?.high ?? USUAL;
    eye.y += EYES + tall - USUAL;
    const { calm } = this.world;
    const beat = ((s - this.cfg.rungs.first) / this.cfg.rungs.apart) * Math.PI;
    if (at < ON) eye.lerpVectors(new THREE.Vector3(w.low.x, w.low.y + tall, w.low.z), eye, ease(Math.max(0, at / ON)));
    else if (at > this.length - OVER) {
      const k = THREE.MathUtils.clamp((at - this.length + OVER) / OVER, 0, 1);
      const e = ease(k);
      eye.lerpVectors(eye, new THREE.Vector3(w.high.x, w.high.y + tall, w.high.z), e);
      eye.y += Math.sin(Math.PI * e) * 0.1;
    } else if (!calm()) {
      eye.y -= Math.abs(Math.sin(beat)) * 0.028;
      eye.x += w.out.z * Math.sin(beat) * 0.014;
      eye.z -= w.out.x * Math.sin(beat) * 0.014;
    }
    this.seat.eye.copy(eye);
    this.seat.stand.copy(at > this.length / 2 ? w.high : w.low);
    const e = ease(THREE.MathUtils.clamp((at - this.length + OVER) / OVER, 0, 1));
    this.feet.copy(this.rungs(s, 0.1)).lerp(at < ON ? w.low : w.high, at < ON ? 1 - Math.max(0, at / ON) : e);
  }
  /** The feet of whoever climbs here, for the others and the mirrors. */
  readonly feet = new THREE.Vector3();
  /** Moves the climber. Returns true when the visitor stands again. */
  private move(player: Player, dt: number) {
    if (this.falls) {
      const f = this.falls;
      f.k = Math.min(1, f.k + dt / 1.5);
      const k = f.k;
      const a = f.from.clone().lerp(f.over, ease(Math.min(1, k * 1.8)));
      const b = f.over.clone().lerp(f.to, ease(THREE.MathUtils.clamp((k - 0.3) / 0.7, 0, 1)));
      this.seat2.eye.copy(k < 0.3 ? a : a.lerp(b, Math.min(1, (k - 0.3) / 0.25)));
      this.feet.copy(this.seat2.eye);
      this.feet.y -= player.high;
      if (k === 1) player.release();
      return;
    }
    if (!this.climbing) return;
    if (!this.stands || !this.stand) {
      this.seat.stand.copy(this.feet);
      player.release();
      return;
    }
    if (!player.settled) return;
    const go = Math.abs(player.move.y) > 0.15 ? THREE.MathUtils.clamp(player.move.y, -1, 1) : 0;
    const was = this.at;
    this.at += go * (player.fast ? QUICK : CLIMB) * dt;
    this.at = THREE.MathUtils.clamp(this.at, 0, this.length);
    if (was !== this.at) this.place();
    const n = Math.round(this.step(this.at) / this.cfg.rungs.apart);
    if (n !== this.rung) {
      this.rung = n;
      this.world.sounds.play('rung', this.feet);
    }
    if ((go < 0 && this.at === 0) || (go > 0 && this.at === this.length)) player.release();
  }
  private left: THREE.Group | null = null;
  /** The visitor's own hands go from rung to rung. */
  private grip() {
    const { hands } = this.world;
    const on = this.climbing && !!this.stand && hands.children.length > 0;
    hands.visible = on;
    if (!on) {
      this.reached = 0;
      return;
    }
    if (!this.left) {
      // the left hand is the right one, mirrored
      this.left = new THREE.Group();
      this.left.name = 'left-hand';
      const flip = new THREE.Matrix4().makeScale(-1, 1, 1);
      hands.updateMatrixWorld(true);
      const back = hands.matrixWorld.clone().invert();
      const right = new THREE.Group();
      right.add(...hands.children);
      right.traverse(o => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        const g = m.geometry.clone();
        g.applyMatrix4(back.clone().multiply(m.matrixWorld)).applyMatrix4(flip);
        leftward(g);
        const i = g.index!;
        for (let k = 0; k < i.count; k += 3) {
          const a = i.getX(k);
          i.setX(k, i.getX(k + 1));
          i.setX(k + 1, a);
        }
        const q = new THREE.Mesh(g, m.material);
        q.layers.mask = m.layers.mask;
        this.left!.add(q);
      });
      hands.add(this.left, right);
    }
    const s = this.step(this.at);
    const y = this.rungs(s).y;
    const all = this.grips(y, this.player!.high).slice(2);
    const away = Math.max(0, (this.at - this.length + OVER) / OVER);
    const k = (this.reached = THREE.MathUtils.clamp(
      this.reached + (this.seat.eye.distanceTo(this.player!.camera.position) < 0.25 ? 0.07 : 0),
      0,
      1,
    ));
    const low = (1 - ease(k)) * 0.5 + ease(Math.min(1, away * 1.6)) * 0.9;
    all.forEach(({ n, x, lift }, i) => {
      const h = hands.children[i];
      const c = this.cfg.rungs;
      const p = this.root.localToWorld(
        new THREE.Vector3(x, c.first + n * c.apart + lift * 0.03, this.front(n) + lift * 0.07),
      );
      h.position.copy(p);
      h.position.y -= low;
      h.rotation.y = this.facing;
    });
    hands.children[1].visible = !this.world.full();
  }
  private reached = 0;
  /** Where hands and feet of a climber hold on, in the world: feet left and right, then wrists left and right. y: height of their feet. */
  holds(y: number, eye: number) {
    const { first, apart } = this.cfg.rungs;
    return this.grips(y, eye).map(({ n, x, lift }, i) =>
      this.root.localToWorld(
        i > 1
          ? new THREE.Vector3(x, first + n * apart - 0.015, this.front(n) + 0.072 + lift * 0.09)
          : new THREE.Vector3(x, first + n * apart + 0.1, this.front(n) + 0.13 + lift * 0.08),
      ),
    );
  }
  /** The rungs that both hands of a climber hold, left and right, see limb.ts. */
  bars(y: number, eye: number) {
    const c = this.cfg.rungs;
    const turn = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), this.facing);
    return this.grips(y, eye)
      .slice(2)
      .map(({ n, x, lift }) => ({
        kind: 'rung',
        frame: new THREE.Matrix4().compose(
          this.root.localToWorld(
            new THREE.Vector3(x, c.first + n * c.apart + lift * 0.03, this.front(n) + lift * 0.07),
          ),
          turn,
          new THREE.Vector3(1, 1, 1),
        ),
      }));
  }
  /** The depth of the rung somebody meets first. */
  private front(n: number) {
    const { apart, fly, base } = this.cfg.rungs;
    return n * apart >= this.shown.out - 0.02 ? -fly : -base;
  }
  /** One foot and the other hand go at a time, two rungs each. n: which rung, also in between. lift: how far off the rung, 0 to 1. */
  private grips(y: number, eye: number) {
    // eye: how high the eyes of the climber are above the feet. Small people hold on one rung lower
    const over = eye < 1.55 ? 3 : 4;
    const { first, apart, count } = this.cfg.rungs;
    const up = new THREE.Vector3(0, 1, 0).applyQuaternion(this.root.quaternion).y;
    const u = Math.max(0, ((y - this.root.position.y) / up - first) / apart);
    const most = Math.round(this.shown.out / apart) + count - 1;
    const limb = (o: number) => {
      const v = (u + o) / 2;
      const n = Math.floor(v);
      const k = v - n;
      return {
        n: n * 2 - o + 2 * ease(THREE.MathUtils.clamp(k / MOVE, 0, 1)),
        lift: k < MOVE ? Math.sin((Math.PI * k) / MOVE) : 0,
      };
    };
    const l = limb(0);
    const r = limb(1);
    return [
      { ...l, x: -0.1 },
      { ...r, x: 0.1 },
      { n: r.n + over, lift: r.lift, x: -0.1 },
      { n: l.n + over, lift: l.lift, x: 0.1 },
    ].map(g => ({ ...g, n: THREE.MathUtils.clamp(g.n, 0, most) }));
  }

  // ------------------------------------------------ up on the roofs

  private slant(x: number, y: number) {
    let best: { r: Slant; z: number } | null = null;
    for (const r of this.cfg.roofs) {
      const [x0, y0, x1, y1] = r.plan;
      if (x < x0 - 0.1 || x > x1 + 0.1 || y < y0 - 0.1 || y > y1 + 0.1) continue;
      const z = r.at[2] + r.fall[0] * (x - r.at[0]) + r.fall[1] * (y - r.at[1]);
      if (!best || z > best.z) best = { r, z };
    }
    return best;
  }
  /** Whether these feet are up on a roof. */
  aloft(feet: { x: number; y: number; z: number }) {
    if (feet.y < HIGH) return false;
    const s = this.slant(feet.x, -feet.z);
    return !!s && feet.y > s.z - 0.4;
  }
  /** The way down for something that rolls: the direction in which the roof at this point falls, or null if it is on none. Gutters count. */
  downhill(p: THREE.Vector3) {
    for (const r of this.cfg.roofs) {
      const [x0, y0, x1, y1] = r.plan;
      const x = p.x;
      const y = -p.z;
      const much = Math.hypot(...r.fall);
      if (
        p.y < HIGH ||
        much < 0.05 ||
        x < x0 - 0.3 ||
        x > x1 + 0.3 ||
        y < y0 - 0.3 ||
        y > y1 + 0.3 ||
        Math.abs(p.y - (r.at[2] + r.fall[0] * (x - r.at[0]) + r.fall[1] * (y - r.at[1]))) > 0.35
      )
        continue;
      return new THREE.Vector3(-r.fall[0] / much, 0, r.fall[1] / much);
    }
    return null;
  }
  /** Whether a point is in the open air above a roof, also where the ceiling below it is higher elsewhere. */
  above(x: number, y: number, z: number) {
    if (z < HIGH) return false;
    const s = this.slant(x, y);
    return !!s && z > s.z;
  }
  /** For the walk: how the roof under the feet slopes. */
  readonly slope: Slope = feet => {
    if (feet.y < HIGH) return null;
    const x = feet.x;
    const y = -feet.z;
    const all = this.cfg.roofs.filter(r => x >= r.plan[0] && x <= r.plan[2] && y >= r.plan[1] && y <= r.plan[3]);
    const r = all.find(r => Math.abs(feet.y - (r.at[2] + r.fall[0] * (x - r.at[0]) + r.fall[1] * (y - r.at[1]))) < 0.2);
    if (!r) return null;
    const much = Math.hypot(r.fall[0], r.fall[1]);
    return much < HILLY
      ? null
      : { way: new THREE.Vector3(-r.fall[0] / much, 0, r.fall[1] / much), slides: much > STEEP };
  };
  /** The way down for somebody on a roof while the ladder is gone: over the nearest low eave in front of them. */
  private down(player: Player) {
    const { feet, yaw } = player;
    const x = feet.x;
    const y = -feet.z;
    if (this.stands || !this.aloft(feet)) return null;
    for (const e of this.cfg.eaves) {
      const len = Math.hypot(e.to[0] - e.from[0], e.to[1] - e.from[1]);
      const w = [(e.to[0] - e.from[0]) / len, (e.to[1] - e.from[1]) / len];
      const away = (x - e.from[0]) * e.out[0] + (y - e.from[1]) * e.out[1];
      const t = (x - e.from[0]) * w[0] + (y - e.from[1]) * w[1];
      if (
        away > 0.2 ||
        away < -1.3 ||
        t < 0 ||
        t > len ||
        Math.abs(feet.y - e.z) > 0.7 ||
        -Math.sin(yaw) * e.out[0] + Math.cos(yaw) * e.out[1] < 0.2
      )
        continue;
      for (const far of [0.7, 0.95, 1.3, 1.7]) {
        const l = this.lip(e);
        const p = toThree([x + e.out[0] * (far + l.off - away), y + e.out[1] * (far + l.off - away), 0]);
        const g = this.ground(p.x, p.z, l.y - 0.2);
        if (g === null || g > l.y - 1.3) continue;
        const r = player.room(p.setY(g));
        if (r !== null) return p.setY(r);
      }
    }
    return null;
  }
  /** Whoever fell or jumped between dense shrubs climbs out to the nearest open ground. */
  private high = false;
  private scramble(player: Player) {
    if (player.seated) return;
    if (player.jumping || this.aloft(player.feet)) {
      this.high = true;
      return;
    }
    if (!this.high) return;
    this.high = false;
    if (this.world.zone(player.feet.clone().setY(player.feet.y + 1))) return;
    const { feet } = player;
    const step = 0.15;
    const seen = new Map<string, THREE.Vector3 | null>();
    const spot = (i: number, j: number, y: number) => {
      const k = `${i},${j}`;
      if (!seen.has(k)) {
        const p = new THREE.Vector3(feet.x + i * step, y, feet.z + j * step);
        const at = [0, 0.45, 0.9, 1.5].map(down => player.room(p.setY(y - down))).find(v => v !== null) ?? null;
        seen.set(k, at === null || this.world.zone(p.clone().setY(at + 1)) ? null : p.setY(at));
      }
      return seen.get(k)!;
    };
    /** Whether somebody who starts there gets almost a meter away, on foot. */
    const open = (i0: number, j0: number, y: number) => {
      const todo = [[i0, j0, y]];
      const done = new Set([`${i0},${j0}`]);
      for (const [i, j, y] of todo) {
        if (Math.hypot(i - i0, j - j0) * step > 0.9) return true;
        for (const [a, b] of [
          [1, 0],
          [-1, 0],
          [0, 1],
          [0, -1],
        ]) {
          const k = `${i + a},${j + b}`;
          if (done.has(k)) continue;
          done.add(k);
          const p = spot(i + a, j + b, y);
          if (p) todo.push([i + a, j + b, p.y]);
        }
      }
      return false;
    };
    if (open(0, 0, feet.y)) return;
    const all: [number, number][] = [];
    for (let i = -18; i <= 18; i++) for (let j = -18; j <= 18; j++) all.push([i, j]);
    for (const [i, j] of all.sort((a, b) => Math.hypot(...a) - Math.hypot(...b))) {
      const p = spot(i, j, feet.y);
      if (p && open(i, j, p.y)) {
        this.lower(player, p.clone(), true);
        return;
      }
    }
  }
  private readonly seat2: Seat = {
    eye: new THREE.Vector3(),
    way: new THREE.Vector3(),
    stand: new THREE.Vector3(),
    lying: false,
    drives: true,
    exact: true,
  };
  private lower(player: Player, to: THREE.Vector3, out = false) {
    const from = player.camera.position.clone();
    const over = new THREE.Vector3(to.x, out ? to.y + 1.75 : from.y - 0.35, to.z);
    const s = this.seat2;
    s.eye.copy(from);
    s.stand.copy(to);
    s.way.set(-Math.sin(player.yaw), 0, -Math.cos(player.yaw));
    this.falls = { from, over, to: to.clone().setY(to.y + player.high), k: 0 };
    this.world.sit(s, () => {
      this.falls = null;
    });
    if (!out) this.world.sounds.play('thud', to);
  }

  // ------------------------------------------------ what a visitor can do with it

  private act: Act | null = null;
  private player: Player | null = null;
  /** Looking at the ladder itself. */
  usable(): Act | null {
    const { player } = this;
    if (!player || this.mode === HELD || this.busyHere) return null;
    const take = { label: this.mode === LIES ? 'Pick up the ladder' : 'Take the ladder', use: () => this.grab(player) };
    if (!this.stands) return take;
    if (this.busy) return { label: 'Somebody is on the ladder', use: () => {} };
    const up = this.aloft(player.feet);
    return this.way(player)
      ? {
          label: up ? 'Climb down' : 'Climb up',
          use: () => this.climb(player, up),
          also: () => (up || this.crowded ? null : take),
        }
      : up
        ? null
        : take;
  }
  /** What can be done when the visitor looks at nothing else. */
  get action() {
    return this.act;
  }
  get hint() {
    return this.note;
  }

  /** others: feet of the other visitors, to know whether somebody is still up there. */
  update(dt: number, player: Player) {
    this.player = player;
    player.slope = this.slope;
    const { feet, yaw } = player;
    this.act = null;
    if ((this.said -= dt) < 0) this.note = '';
    if (this.mine) {
      const away = feet.distanceTo(this.last) > 3 || player.seated;
      const zone = this.world.zone(new THREE.Vector3(feet.x, feet.y + 1, feet.z));
      if (away || (zone && zone !== 'shed')) {
        if (!away) {
          this.note = 'The ladder stays outside';
          this.said = 3;
        }
        this.drop();
      } else {
        this.last.copy(feet);
        this.lastYaw = yaw;
        this.hold(feet, yaw, dt);
        this.world.moved();
      }
    }
    this.look(dt, player);
    this.move(player, dt);
    this.grip();
    this.scramble(player);
    const goal = this.pose(this.value);
    if (this.k < 1 || this.mode === HELD) {
      this.k = Math.min(1, this.k + dt / 0.6);
      const k = ease(this.k);
      this.shown = {
        p: this.from.p.clone().lerp(goal.p, k),
        q: this.from.q.clone().slerp(goal.q, k),
        out: THREE.MathUtils.lerp(this.from.out, goal.out, k),
      };
      this.put();
      this.world.moved();
    }
    const mid = this.rungs(this.cfg.long / 2);
    this.light.follow(this.world.room(mid), mid, dt);
    const shed = this.world.zone(mid) === 'shed' && !this.stands;
    this.zones.splice(0, 9, ...(this.atHome && this.k === 1 && shed ? ['shed'] : ['shed', 'outside']));
    if (this.mine) {
      const spot = this.offer;
      const near =
        feet.distanceTo(
          this.home.p
            .clone()
            .setY(feet.y)
            .add(new THREE.Vector3(0, this.cfg.long / 2, 0).applyQuaternion(this.home.q)),
        ) < 2.6 && this.world.zone(new THREE.Vector3(feet.x, feet.y + 1, feet.z)) === 'shed';
      this.act = near
        ? {
            label: 'Hang the ladder back up',
            use: () => {
              this.mine = false;
              this.go([HOME]);
            },
          }
        : spot
          ? {
              label: 'Lean the ladder here',
              use: () => {
                this.mine = false;
                this.go(spot.value);
              },
            }
          : null;
    } else if (this.stands && !player.seated && this.aloft(feet)) {
      const w = this.busy ? null : this.way(player);
      if (
        w &&
        Math.hypot(w.high.x - feet.x, w.high.z - feet.z) < 1.1 &&
        Math.abs(w.high.y - feet.y) < 0.6 &&
        -Math.sin(yaw) * w.out.x - Math.cos(yaw) * w.out.z > 0.5
      )
        this.act = { label: 'Climb down', use: () => this.climb(player, true) };
    } else if (!player.seated && !player.jumping) {
      if ((this.wait -= dt) < 0) {
        this.wait = 0.15;
        this.deep = this.down(player);
      }
      const to = this.deep;
      if (to)
        this.act = {
          label: 'The ladder is gone. Climb down here',
          use: () => {
            this.deep = null;
            this.lower(player, to);
          },
        };
    } else this.deep = null;
  }
  private wait = 0;
  private deep: THREE.Vector3 | null = null;
}
