// Tools that clean a surface strip by strip: the vacuum here, the pressure washer in washer.ts. A visitor takes one from its place, holds it with both feet on the ground, and puts it down
// with Q: back in its place if that is close, or else right there. There is one of each, so whoever has it has it alone. What it cleans is in grime.ts, and the numbers in web/server/floors.ts.
import * as THREE from 'three/webgpu';
import { AREAS, flat, KINDS, type Area, type Job } from '../../server/floors';
import { ends } from '../../server/strips';
import { leftward } from './arms';
import { Around } from './around';
import { toThree } from './coords';
import type { Act } from './carry';
import type { Hold } from './limb';
import { ease } from './openings';
import { solid, type Player, type Solid } from './player';
import { reshape } from './flat';
import { barred } from './grasp';
import type { SoundName } from './sound';
import { eyesOf } from './stature';
import { around as nearby, FAR, NEAR, sweep } from './sweep';
import { tsl } from './tsl';
import type { World } from './world';
const { float, length, positionGeometry, smoothstep, vec2, vec3 } = tsl;

/** Where a tool stands and what it is made of. parts: names of its objects. points: places on it, as in its asset.json, in the axes of Blender. */
export interface ToolConfig {
  kind: 'vacuum' | 'washer' | 'bin';
  item: string;
  chunk?: string;
  room: string;
  at: number[];
  turn: number;
  parts: Record<string, string[]>;
  points: Record<string, number[]>;
}
export const UP = new THREE.Vector3(0, 1, 0),
  LOST = 3,
  CLOSE = 2.2; // LOST: after so many seconds without its holder it goes home. CLOSE: this near to its place it goes back there, in meters
const m0 = new THREE.Matrix4();
const v0 = new THREE.Vector3();
const mid0 = new THREE.Vector3();

export interface Pose {
  p: THREE.Vector3;
  q: THREE.Quaternion;
}
interface Piece {
  g: THREE.Group;
  home: Pose;
  from: Pose;
  goal: Pose;
  solid: Solid;
}
export interface Holder {
  feet: THREE.Vector3;
  yaw: number;
  pitch: number;
  jumps: boolean;
  /** How high their eyes are when they stand. */
  eye: number;
}
/** A turn that puts the up of a thing along y and its front as close to z as that allows. */
export const facing = (y: THREE.Vector3, z: THREE.Vector3, out = new THREE.Quaternion()) => {
  const a = y.clone().normalize();
  const c = z.clone().addScaledVector(a, -z.dot(a)).normalize();
  return out.setFromRotationMatrix(m0.makeBasis(a.clone().cross(c), a, c));
};

/** The turn of a hand from `grip`, whose arm goes along `arm`, as far as it can while the hand is closed around `bar`. The thumb is at the near end of the bar. */
export const around = (bar: THREE.Vector3, arm: THREE.Vector3, out: THREE.Quaternion) => {
  const u = arm.clone().normalize();
  const x = bar.clone().addScaledVector(u, -bar.dot(u)).normalize();
  const n = u.clone().cross(x);
  return out.setFromRotationMatrix(
    m0.makeBasis(
      x,
      u.clone().multiplyScalar(-0.72).addScaledVector(n, 0.694),
      u.multiplyScalar(0.694).addScaledVector(n, 0.72),
    ),
  );
};

/** A hand around a bar of a tool, for the body that others see. thumb: the way the thumb points. */
export const onBar = (at: THREE.Vector3, thumb: THREE.Vector3, left = false): Hold => ({
  kind: 'rung',
  frame: barred(at, thumb, left),
  free: true,
});

export abstract class Tool {
  /** This visitor has it. */
  mine = false;
  /** The character who has it, or -1. */
  holder = -1;
  protected readonly pieces: Piece[] = [];
  protected readonly light: Around;
  protected readonly home: Pose;
  protected k = 1;
  readonly zones: string[];
  private lost = 0;
  private said = 0;
  private line = '';
  protected proxy: THREE.Mesh;
  protected fresh = true;
  private last: number[] | null = null;
  private told: number[] | null = null;
  /** Counts the square meters this visitor cleaned. */
  done = 0;
  readonly meshes: THREE.Mesh[] = [];
  protected hands: THREE.Group[] = [];
  /** What it cleans, if anything. */
  abstract readonly job: Job | null;
  /** Everything it can clean. */
  get jobs(): Job[] {
    return this.job ? [this.job] : [];
  }
  abstract readonly name: string;
  /** Where somebody left it, if that is not its place: x, y, z, and the way it points. */
  protected rest: number[] | null = null;
  /** Where its holder was last while it might be there. */
  private last_: Holder | null = null;

  constructor(
    readonly cfg: ToolConfig,
    protected world: World,
    aim: number[][],
  ) {
    this.home = {
      p: toThree(cfg.at),
      q: new THREE.Quaternion().setFromAxisAngle(UP, THREE.MathUtils.degToRad(cfg.turn)),
    };
    this.zones = [world.plan.zoneAt(this.home.p.clone().setY(this.home.p.y + 0.5)) || 'outside'];
    const room = world.plan.roomAt(this.home.p.clone().setY(this.home.p.y + 0.5)) ?? world.plan.outside;
    this.light = new Around(room);
    this.light.follow(room, this.home.p.clone().setY(this.home.p.y + 0.5));
    const [lo, hi] = aim.map(p => toThree(p));
    const box = new THREE.Box3().setFromPoints([lo, hi]);
    const size = box.getSize(new THREE.Vector3());
    const c = box.getCenter(new THREE.Vector3());
    this.proxy = new THREE.Mesh(
      new THREE.BoxGeometry(size.x, size.y, size.z).translate(c.x, c.y, c.z),
      new THREE.MeshBasicMaterial(),
    );
    this.proxy.layers.disableAll();
    this.proxy.name = `${cfg.kind}-aim`;
    this.proxy.position.copy(this.home.p);
    this.proxy.quaternion.copy(this.home.q);
    world.scene.add(this.proxy);
    this.proxy.updateMatrixWorld(true);
  }
  /** Its own shapes, which are never in its way. */
  get own() {
    return this.pieces.map(p => p.solid);
  }
  protected point(name: string) {
    return toThree(this.cfg.points[name]);
  }
  /** Some of its objects that move together around a point. way: how that group is turned within the tool. */
  protected piece(objects: THREE.Object3D[], at: THREE.Vector3, way = new THREE.Quaternion()) {
    const g = new THREE.Group();
    const p = at.clone().applyQuaternion(this.home.q).add(this.home.p);
    const q = this.home.q.clone().multiply(way);
    g.position.copy(p);
    g.quaternion.copy(q);
    g.name = this.cfg.kind;
    this.world.scene.add(g);
    g.updateMatrixWorld(true);
    for (const o of objects) g.attach(o);
    const meshes: THREE.Mesh[] = [];
    g.traverse(o => {
      if ((o as THREE.Mesh).isMesh) meshes.push(o as THREE.Mesh);
    });
    this.meshes.push(...meshes);
    const copy = () => ({ p: p.clone(), q: q.clone() });
    const it: Piece = { g, home: copy(), from: copy(), goal: copy(), solid: solid(meshes, g) };
    this.pieces.push(it);
    this.world.solids.push(it.solid);
    return it;
  }
  async dress() {
    await Promise.all(
      this.meshes.map(async m => {
        m.userData.lively = true;
        if (m.userData.spot) m.userData.spot.zones = this.zones;
        m.material = await this.world.materials.get((m.material as THREE.Material).name, {
          atlas: null,
          room: this.light,
        });
      }),
    );
    this.reaches = this.pieces.map(p => p.solid.reach);
    const act: () => ReturnType<Tool['usable']> = () => this.usable();
    this.world.aimAt(this.proxy, act);
  }
  protected reaches: number[] = [];

  // ------------------------------------------------ who has it

  get held() {
    return this.mine || this.holder >= 0;
  }
  news() {
    return this.held ? [1, this.mine ? this.world.who : this.holder, +this.works] : this.rest ? [2, ...this.rest] : [0];
  }
  /** Whether it is switched on. */
  works = false;
  /** Of two who take it at once, the lower number keeps it. */
  hear(v: number[]) {
    if (this.mine) {
      if (!v[0] || v[1] > this.world.who) return;
      this.let();
    }
    const was = this.holder;
    const lay = this.rest?.join();
    this.holder = v[0] === 1 ? v[1] : -1;
    this.rest = v[0] === 2 ? v.slice(1, 5) : null;
    this.works = v[0] === 1 && !!v[2];
    this.lost = 0;
    if (was !== this.holder || lay !== this.rest?.join()) this.glide();
  }
  protected glide() {
    for (const p of this.pieces) {
      p.from.p.copy(p.g.position);
      p.from.q.copy(p.g.quaternion);
    }
    this.k = 0;
    this.fresh = true;
    for (const [i, p] of this.pieces.entries())
      p.solid.reach = this.held || (this.rest && !this.stands) ? -1e9 : this.reaches[i];
    if (this.held) this.world.picker.skip.add(this.proxy);
    else this.world.picker.skip.delete(this.proxy);
    reshape();
  }
  usable() {
    if (this.held || this.world.tools.some(t => t.mine) || !this.world.fairly()) return null;
    const why = this.barred;
    return {
      label: () => why ?? `Take the ${this.name}`,
      use: () => {
        if (!why) this.take();
      },
    };
  }
  /** Why nobody can take it right now. */
  protected get barred(): string | null {
    return null;
  }
  take() {
    this.world.empty();
    this.mine = true;
    this.rest = null;
    this.holder = -1;
    this.works = this.begins;
    this.done = 0;
    this.glide();
    this.world.sounds.play('thud', this.home.p, 1.5, 0.35);
  }
  protected begins = false;
  /** How fast its holder walks: 1 is as without it. */
  get load() {
    return 0.62;
  }
  protected say(text: string) {
    this.line = text;
    this.said = 2.5;
  }
  private let() {
    this.mine = false;
    this.works = false;
    for (const h of this.hands) h.visible = false;
  }
  /** Back to its place. */
  /** Whether somebody left it somewhere. */
  get away() {
    return !!this.rest && !this.held;
  }
  homeward() {
    if (this.mine) return;
    if (!this.held && !this.rest) return;
    this.rest = null;
    this.let();
    this.holder = -1;
    this.glide();
  }
  /** Its holder needs both hands, or went where it cannot go: it stays behind, close to its place in it. why: what to say about it. */
  drop(why = '') {
    if (!this.held) return;
    const own = this.mine;
    this.rest = own && this.last_ && !this.near ? this.spot(this.last_) : null;
    this.let();
    this.holder = -1;
    this.glide();
    if (why && own) {
      this.line = why;
      this.said = 3.5;
    }
  }
  /** Its holder wants to put it down. */
  quit() {
    if (!this.mine) return;
    if (!this.near && !(this.last_ && this.spot(this.last_))) {
      this.say(`There is no room for the ${this.name} here`);
      return;
    }
    this.drop();
  }
  /** Whether its place is right here. */
  get near() {
    const h = this.last_;
    const { world } = this;
    return (
      !!h &&
      Math.hypot(h.feet.x - this.home.p.x, h.feet.z - this.home.p.z) < CLOSE &&
      Math.abs(h.feet.y - this.home.p.y) < 0.6 &&
      (world.plan.zoneAt(v0.copy(h.feet).setY(h.feet.y + 1)) || 'outside') ===
        (world.plan.zoneAt(v0.copy(this.home.p).setY(this.home.p.y + 0.5)) || 'outside')
    );
  }
  /** Whether it stands upright where somebody left it, so that nobody can walk through it. */
  protected readonly stands: boolean = false;
  /** Where it goes when its holder puts it down here, or null if there is no room. */
  protected abstract spot(h: Holder): number[] | null;
  /** Puts the goal of every piece where it was left. */
  protected abstract lie(at: number[]): void;
  get hint() {
    return this.line;
  }
  /** What E does while it is held. */
  get action(): Act | null {
    return null;
  }

  // ------------------------------------------------ in the hands

  /** Puts the goal of every piece where it is in the hands of this visitor. */
  protected abstract hold(h: Holder, dt: number): void;
  /** Whether it may be here. Otherwise what to say when it goes back. */
  protected abstract stays(zone: string, h: Holder): string | null;
  protected abstract after(dt: number, h: Holder | null): void;
  /** Where the wrists of its holder are, left and right. A free hand is null. */
  abstract grasps(): (THREE.Vector3 | null)[];
  /** The bars that its holder has in the hands, left and right. */
  abstract bars(): (Hold | null)[];

  update(dt: number, player: Player) {
    if ((this.said -= dt) < 0) this.line = '';
    const { world } = this;
    let h: Holder | null = null;
    if (this.mine) {
      const why =
        player.seated || !world.fairly()
          ? ''
          : this.stays(
              world.plan.zoneAt(player.feet.clone().setY(player.feet.y + 1)),
              (h = {
                feet: player.feet,
                yaw: player.yaw,
                pitch: player.pitch,
                jumps: player.jumping,
                eye: player.high,
              }),
            );
      if (why !== null) {
        this.drop(why);
        h = null;
      } else if (!player.jumping)
        this.last_ = { feet: player.feet.clone(), yaw: player.yaw, pitch: 0, jumps: false, eye: player.high };
    } else if (this.holder >= 0) {
      const s = world.dartroom.spot(this.holder);
      if (s?.held === this.cfg.kind) {
        this.lost = 0;
        h = { feet: s.at, yaw: s.yaw, pitch: s.pitch, jumps: false, eye: eyesOf(this.holder) };
      } else if ((this.lost += dt) > LOST) this.homeward();
    }
    if (h) {
      this.hold(h, dt);
      if (this.pieces[0].g.position.distanceTo(this.pieces[0].goal.p) > 3) this.k = 1;
    } else if (!this.held && this.rest) this.lie(this.rest);
    else if (!this.held)
      for (const p of this.pieces) {
        p.goal.p.copy(p.home.p);
        p.goal.q.copy(p.home.q);
      }
    if (h || this.k < 1) {
      this.k = Math.min(1, this.k + dt / 0.6);
      const e = ease(this.k);
      for (const p of this.pieces) {
        p.g.position.lerpVectors(p.from.p, p.goal.p, e);
        p.g.quaternion.slerpQuaternions(p.from.q, p.goal.q, e);
        p.g.updateMatrixWorld(true);
      }
      const mid = this.pieces[0].g.position;
      mid0.copy(mid).setY(mid.y + 0.35);
      const here = world.plan.zoneAt(mid0) || 'outside';
      this.zones.splice(0, 9, here, ...(here !== world.where ? [world.where] : []));
      world.sky.shadows.touch();
    }
    // Also at rest: the light around it changes with the time of day, the lamps, and the doors.
    mid0.copy(this.pieces[0].g.position);
    mid0.y += 0.35;
    this.light.follow(world.plan.roomAt(mid0) ?? world.plan.outside, mid0, h || this.k < 1 ? dt : Infinity);
    this.after(dt, h);
    this.place(dt);
  }
  /** The visitor's own hands. */
  private place(dt: number) {
    const on = this.mine && this.k > 0.5;
    if (on && !this.hands.length) this.hands = this.make();
    for (const h of this.hands) h.visible = on;
    if (on) this.world.carry.glow(this.hands[0].position, dt);
  }
  protected make(): THREE.Group[] {
    return [];
  }
  /** A hand that closes around a bar: the one that climbs the ladder. The bar runs along its x. `around` turns it. */
  protected grip(left = false) {
    const all = this.world.carry.climber.children;
    const from = all[0]?.name === 'left-hand' ? all[1].children : all;
    const inner = new THREE.Group();
    const g = new THREE.Group();
    for (const o of from) inner.add(o.clone(true));
    inner.updateMatrixWorld(true);
    const flip = new THREE.Matrix4().makeScale(-1, 1, 1);
    inner.traverse(o => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const q = m.geometry.clone().applyMatrix4(m.matrixWorld);
      if (left) {
        leftward(q.applyMatrix4(flip));
        const i = q.index!;
        for (let k = 0; k < i.count; k += 3) {
          const a = i.getX(k);
          i.setX(k, i.getX(k + 1));
          i.setX(k + 1, a);
        }
      }
      const mine = new THREE.Mesh(q, m.material);
      mine.layers.mask = m.layers.mask;
      mine.castShadow = m.castShadow;
      mine.receiveShadow = m.receiveShadow;
      mine.userData.lively = true;
      mine.frustumCulled = false;
      g.add(mine);
    });
    this.world.scene.add(g);
    this.world.arms.watch(g);
    return g;
  }
  /** How far it is to the next solid thing. */
  protected ray(from: THREE.Vector3, way: THREE.Vector3, far: number, still = false) {
    const ray = new THREE.Ray(from, way);
    const local = new THREE.Ray();
    let best = far;
    const { own } = this;
    for (const s of this.world.solids) {
      if (own.includes(s) || (still && s.object) || s.reach < 0) continue;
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

  // ------------------------------------------------ cleaning

  /** The tool is here now and cleans: x and y of the map, and the way it points. Everybody else is told a point now and then. */
  protected clean(x: number, y: number, h: number, stride: number) {
    const now = [x, y, h];
    const { grime } = this.world;
    if (!grime || !this.job) return;
    const { half, jump } = KINDS[this.job];
    const q = this.last;
    if (this.fresh || !q || Math.hypot(x - q[0], y - q[1]) > jump * 0.8) {
      this.last = now;
      this.fresh = false;
      this.tell(now, 1);
      return;
    }
    const dx = x - q[0];
    const dy = y - q[1];
    const far = Math.hypot(dx, dy);
    if (far < 0.012) return;
    const s = Math.sign(dx * Math.sin(h) - dy * Math.cos(h)) || 1;
    const got = grime.clear(this.job, [
      { was: ends(half, q[0], q[1], q[2]), now: ends(half, x, y, h), way: [Math.sin(h) * s, -Math.cos(h) * s] },
    ]);
    if (this.mine) this.done += got;
    this.last = now;
    const t = this.told!;
    if (Math.hypot(x - t[0], y - t[1]) > stride || Math.abs(Math.atan2(Math.sin(h - t[2]), Math.cos(h - t[2]))) > 0.3)
      this.tell(now, 0);
  }
  private tell(p: number[], fresh: number) {
    this.told = p;
    this.world.strips(this.job!, [
      Math.round(p[0] * 100) / 100,
      Math.round(p[1] * 100) / 100,
      Math.round(p[2] * 1000) / 1000,
      fresh,
    ]);
  }
  /** It was lifted, so the next strip starts where it comes down. */
  protected lift() {
    if (this.fresh) return;
    if (this.last && this.told && this.last !== this.told) this.tell(this.last, 0);
    this.fresh = true;
  }
  protected areaAt(x: number, y: number, z: number, edge = 0.15): Area | undefined {
    return AREAS.find(
      a =>
        a.job === this.job &&
        Math.abs(z - a.floor) < 0.3 &&
        x > a.box[0] - edge &&
        x < a.box[2] + edge &&
        y > a.box[1] - edge &&
        y < a.box[3] + edge,
    );
  }
  protected loop(id: string, name: SoundName, at: THREE.Vector3, on: boolean, rate: number, loud: number) {
    const { sounds } = this.world;
    sounds.hold(id, name, at, on);
    if (on) sounds.tune(id, at, rate, loud);
  }
}

/** A soft dark patch under something that slides over the floor. */
export function blob(x: number, z: number, dark: number) {
  const m: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  m.colorNode = vec3(0);
  m.opacityNode = float(dark).mul(smoothstep(1, 0.35, length(positionGeometry.xz.div(vec2(x / 2, z / 2)))));
  m.polygonOffset = true;
  m.polygonOffsetFactor = -2;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(x, z).rotateX(-Math.PI / 2), m);
  o.renderOrder = 1;
  o.name = 'tool-shadow';
  o.visible = false;
  return o;
}

const SWIVEL = 0.95;
const RISE = 0.045;
const FOLLOW = 13; // how much the head turns, and from what height on it is lifted

export class Vacuum extends Tool {
  readonly job = 'floors' as const;
  readonly name = 'vacuum';
  protected begins = true;
  private head: Piece;
  private body: Piece;
  private at = new THREE.Vector3();
  private yaw = 0;
  private high = 0;
  private neck: THREE.Vector3;
  private bar: THREE.Vector3;
  /** From the joint at the head to the hand. */
  readonly long: number;
  private pace = 0;
  private shade = blob(0.36, 0.24, 0.5);
  private grab = new THREE.Vector3();
  private back = new THREE.Vector3();
  private elbow = new THREE.Vector3();
  private known = false;
  private low = new THREE.Vector3();
  private tilt = new THREE.Vector3(0, 1, 0);
  private span = new THREE.Box3();
  constructor(cfg: ToolConfig, find: (n: string) => THREE.Object3D, world: World) {
    super(cfg, world, [
      [-0.15, -0.12, 0],
      [0.15, 0.19, 1.12],
    ]);
    this.neck = this.point('neck');
    this.head = this.piece(cfg.parts.head.map(find), new THREE.Vector3());
    this.body = this.piece(cfg.parts.body.map(find), this.neck);
    this.long = this.point('grip').distanceTo(this.neck);
    this.bar = this.point('bar').normalize();
    world.scene.add(this.shade);
  }
  protected stays(zone: string) {
    return !zone || zone === 'garage' || zone === 'shed' || zone === 'outside' ? 'The vacuum stays indoors' : null;
  }

  protected hold({ feet, yaw, pitch, jumps, eye }: Holder, dt: number) {
    const ahead = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));
    const look = eye / Math.tan(Math.max(0.35, -pitch));
    const k = THREE.MathUtils.clamp((look - 0.72) / 1.3, 0, 1);
    // Looking further ahead pushes it away, and looking down at the feet pulls it back. Walls and furniture stop it, unless it fits below them, see sweep.ts.
    const box = this.span.setFromCenterAndSize(feet, v0.set(3, 1.6, 3));
    box.translate(v0.set(0, 0.85, 0));
    const { at: to, lean: tube } = sweep(
      nearby(this.world.solids, box, this.own),
      feet,
      yaw,
      NEAR + (FAR - NEAR) * k,
      this.long,
    );
    const jump = !this.known || this.at.distanceTo(to) > 1.5;
    const before = this.at.clone();
    if (jump) {
      this.at.copy(to);
      this.yaw = yaw;
      this.known = true;
      this.fresh = true;
      before.copy(to);
    } else {
      const f = 1 - Math.exp(-dt * FOLLOW);
      this.at.x += (to.x - this.at.x) * f;
      this.at.z += (to.z - this.at.z) * f;
    }
    const over = tube ? 0.1 : 0.4;
    const down = this.ray(v0.set(this.at.x, feet.y + over, this.at.z), new THREE.Vector3(0, -1, 0), over + 0.5);
    const ground = down < over + 0.5 ? feet.y + over - down : feet.y;
    const up = jumps || Math.abs(ground - feet.y) > RISE;
    const y = up ? Math.max(ground, feet.y) + 0.05 : ground;
    this.high = jump ? y : THREE.MathUtils.damp(this.high, y, up ? 14 : 22, dt);
    this.at.y = this.high;
    // The head turns into the way it goes, as far as its joint allows. Going backward it keeps pointing ahead.
    const dx = this.at.x - before.x;
    const dz = this.at.z - before.z;
    const speed = Math.hypot(dx, dz) / Math.max(dt, 1e-4);
    this.pace += (speed - this.pace) * (1 - Math.exp(-dt * 8));
    let goal = yaw;
    if (speed > 0.12) {
      const m = Math.atan2(-dx, -dz);
      const off = (v: number) => Math.atan2(Math.sin(v), Math.cos(v));
      const one = off(m - yaw);
      const two = off(m + Math.PI - yaw);
      const turn = Math.abs(one) < Math.abs(two) ? one : two;
      goal = yaw + THREE.MathUtils.clamp(turn, -SWIVEL, SWIVEL) * Math.min(1, speed / 0.6);
    }
    this.yaw +=
      Math.atan2(Math.sin(goal - this.yaw), Math.cos(goal - this.yaw)) * (1 - Math.exp(-dt * (speed > 0.12 ? 8 : 3)));
    this.head.goal.p.copy(this.at);
    this.head.goal.q.setFromAxisAngle(UP, this.yaw + Math.PI);
    const neck = this.neck.clone().applyQuaternion(this.head.goal.q).add(this.at);
    // The tube follows, a little later when it has to come down for something low. Its hand end is where the hand is.
    const upward = tube ?? v0.copy(ahead).multiplyScalar(-0.3).setY(1).normalize();
    if (jump) this.tilt.copy(upward);
    else this.tilt.lerp(upward, 1 - Math.exp(-dt * 16)).normalize();
    this.body.goal.p.copy(neck);
    facing(this.tilt, ahead, this.body.goal.q);
    if (this.k === 1 && this.works) {
      const h = this.yaw + Math.PI;
      const x = this.at.x;
      const y = -this.at.z;
      const spot = !up && this.high - ground < 0.02 && this.areaAt(x, y, ground);
      if (spot) {
        const [u, v] = flat(x, y, this.at.y);
        this.clean(u, v, h, 0.09);
      } else this.lift();
    } else this.lift();
    this.low.set(this.at.x, ground + 0.004, this.at.z);
  }
  /** Flat on the floor, its head away from the visitor: ahead of them if there is room, or else on another side. */
  protected spot({ feet, yaw }: Holder) {
    const { world } = this;
    const from = new THREE.Vector3();
    const down = new THREE.Vector3(0, -1, 0);
    for (const by of [0, 0.5, -0.5, 1, -1, 1.55, -1.55, 2.1, -2.1, Math.PI]) {
      const a = yaw + by;
      const way = new THREE.Vector3(-Math.sin(a), 0, -Math.cos(a));
      const side = new THREE.Vector3(-way.z, 0, way.x);
      if (
        [0.08, 0.22].some(y =>
          [-0.14, 0, 0.14].some(
            x =>
              this.ray(
                from
                  .copy(feet)
                  .addScaledVector(side, x)
                  .setY(feet.y + y),
                way,
                1.85,
              ) < 1.8,
          ),
        )
      )
        continue;
      if (
        [0.45, 1, 1.6].every(d => {
          from.copy(feet).addScaledVector(way, d);
          const ok = !world.putting.passage(from);
          return ok && Math.abs(this.ray(from.setY(feet.y + 0.3), down, 0.6) - 0.3) < 0.03;
        })
      ) {
        const p = feet.clone().addScaledVector(way, 1.6);
        return [p.x, feet.y, p.z, a].map(v => Math.round(v * 1000) / 1000);
      }
    }
    return null;
  }
  /** How far the tube comes up from the floor, so that nothing of it is below. */
  private slant = -1;
  protected lie([x, y, z, yaw]: number[]) {
    const { head, body, proxy } = this;
    const way = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));
    head.goal.p.set(x, y, z);
    head.goal.q.setFromAxisAngle(UP, yaw + Math.PI);
    const neck = this.neck.clone().applyQuaternion(head.goal.q).add(head.goal.p);
    const turn = (s: number) =>
      facing(way.clone().multiplyScalar(-Math.cos(s)).addScaledVector(UP, Math.sin(s)), UP, body.goal.q);
    body.goal.p.copy(neck);
    if (this.slant < 0) {
      const p: THREE.Vector3[] = [];
      const back = body.g.matrixWorld.clone().invert();
      const v = new THREE.Vector3();
      body.g.traverse(o => {
        const m = o as THREE.Mesh;
        const a = m.isMesh && m.geometry.getAttribute('position');
        if (a)
          for (let i = 0; i < a.count; i += 3)
            p.push(
              v
                .fromBufferAttribute(a as THREE.BufferAttribute, i)
                .applyMatrix4(m.matrixWorld)
                .applyMatrix4(back)
                .clone(),
            );
      });
      for (this.slant = 0; this.slant < 0.5; this.slant += 0.02) {
        turn(this.slant);
        if (p.every(q => v.copy(q).applyQuaternion(body.goal.q).y + neck.y > y + 0.002)) break;
      }
    }
    turn(this.slant);
    if (this.k === 1 && proxy.position.distanceToSquared(neck) > 1e-6) {
      proxy.position.copy(neck);
      proxy.quaternion.copy(body.goal.q);
      proxy.updateMatrixWorld(true);
    }
  }
  protected after(_dt: number, h: Holder | null) {
    if (!h) this.known = false;
    if (!this.rest && !this.held && this.proxy.position.distanceToSquared(this.home.p) > 1e-6) {
      this.proxy.position.copy(this.home.p);
      this.proxy.quaternion.copy(this.home.q);
      this.proxy.updateMatrixWorld(true);
    }
    const { g } = this.body;
    const bar = this.bar.clone().applyQuaternion(g.quaternion);
    this.grab.copy(this.point('grip').sub(this.neck)).applyQuaternion(g.quaternion).add(g.position);
    if (h)
      this.elbow.set(
        h.feet.x + Math.sin(h.yaw) * 0.12 + Math.cos(h.yaw) * 0.32,
        h.feet.y + 1.0,
        h.feet.z + Math.cos(h.yaw) * 0.12 - Math.sin(h.yaw) * 0.32,
      );
    const arm = this.elbow.clone().sub(this.grab).normalize();
    // The forearm points at the elbow. The wrist bends halfway toward the handle.
    this.back.copy(arm).addScaledVector(bar, -arm.dot(bar)).normalize().add(arm).normalize();
    this.shade.visible = !!h;
    if (h) {
      this.shade.position.copy(this.low);
      this.shade.rotation.y = this.head.goal.q ? this.yaw : 0;
    }
    if (this.hands.length) {
      this.hands[0].position.copy(this.grab);
      around(bar, this.back, this.hands[0].quaternion);
    }
    this.loop(
      'vacuum',
      'vacuum',
      this.head.g.position,
      this.works && this.held && this.k > 0.7,
      0.97 + Math.min(0.06, this.pace * 0.05),
      0.75 + Math.min(0.25, this.pace * 0.3),
    );
  }
  protected make() {
    return [this.grip()];
  }
  grasps() {
    return [null, this.grab.clone().addScaledVector(this.back, 0.07)];
  }
  bars() {
    return [null, onBar(this.grab, this.bar.clone().negate().applyQuaternion(this.body.g.quaternion))];
  }
}
