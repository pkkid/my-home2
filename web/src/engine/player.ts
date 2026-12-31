// First-person walking. The body is a floating capsule: it slides along walls and furniture,
// and the feet follow the floor, so steps up to 26 cm feel smooth in both directions. Higher things take a jump.
import * as THREE from 'three/webgpu';
import type { MeshBVH } from 'three-mesh-bvh';
import { join, search, searchLater } from './search';
import { sits } from './stature';

const EYE = 1.65;
const RADIUS = 0.2;
const STEP = 0.26;
const SPEED = 2.4;
const FAST = 4.3;
const OVER = 0.1; // OVER: the head above the eyes
const GRAVITY = 9.8;
const LEAP = 0.5;
const REACH = 0.55;
const OFF = Math.sqrt(2 * GRAVITY * LEAP); // how high the feet jump, and the highest thing they clear. Below the 0.81 m loft railing, so nobody gets over it
const DROP = 0.6;
const SLIDE = 3.4; // stepping off something higher than this is a real fall. How fast a roof that is too steep carries a visitor down
const BOW = 0.2;
const CROUCH = 0.92;
const LOW = 0.58;
const SLOW = 1.15;
const CREEP = 0.8; // ducking: how high the eyes are, how high after holding the key longer or under a table, and both speeds
/** Poses for hiding. eye: how high the eyes are. body: how far the body reaches from the eyes, ahead (or behind, if negative) and to the left, in meters. */
export const POSTURES = {
  tummy: { eye: 0.27, body: [-1.45, 0] },
  ball: { eye: 0.6, body: [0, 0] },
  side: { eye: 0.25, body: [0, -0.95] },
  supine: { eye: 0.2, body: [1.4, 0] },
  wall: { eye: 1.65, body: [0, 0] },
  peek: { eye: 1.56, body: [0, 0] },
  tree: { eye: 1.65, body: [0, 0] },
  count: { eye: 1.65, body: [0, 0] },
} as const;
export type Posture = keyof typeof POSTURES;
const ROUND: Posture[] = ['ball', 'side', 'supine', 'tummy', 'wall', 'peek', 'tree']; // X goes through these, and leaves out what has no room
const FLAT = 0.45;
const THIN = 0.12;
const WORM = 0.5;
const LEAN = 0.32; // lower than FLAT, a visitor lies and is THIN. How fast they crawl there, and how far they lean out to peek
const PRESSED = { eye: 0.115, radius: 0.05, step: 0.02, over: 0.01 }; // under a bed, whose rails leave 14 cm: the cheek almost on the floor. It comes by itself where nothing higher fits
const STRIDE = 0.78;
const RISE = 0.017;
const SWAY = 0.011; // one step, and how far the head moves with it, in meters
const BENT = 0.32; // how far somebody leans to reach something
const UP = new THREE.Vector3(0, 1, 0);

/** Where a roof is steep: which way it goes down, and whether nobody can stand there. */
export type Slope = (feet: THREE.Vector3) => { way: THREE.Vector3; slides: boolean } | null;
export interface Solid {
  bvh: MeshBVH;
  object: THREE.Object3D | null;
  reach: number;
} // reach: how far it extends from its origin

/** Somewhere to sit or lie, in Three.js axes: where the eyes go, which way they look, and where to stand afterwards. */
export interface Seat {
  /** Known to the others, so that nobody else sits down there. */
  id?: string;
  eye: THREE.Vector3;
  way: THREE.Vector3;
  stand: THREE.Vector3;
  lying: boolean;
  /** A massage chair, which shakes whoever sits in it. */
  kneads?: boolean;
  /** The walking keys steer it, so they do not end the sitting. */
  drives?: boolean;
  /** Not a seat: the visitor stands there and only bends down. */
  stands?: boolean;
  /** Where the feet are meanwhile, if that is not where they go afterwards. */
  feet?: THREE.Vector3;
  /** The eyes go exactly there, however tall somebody is. */
  exact?: boolean;
  /** It swings: takes a point along from where it is at rest, and says how far the view tips with it, for who looks this way. */
  hung?: { carry(p: THREE.Vector3): void; lean(yaw: number): number };
}

const far = (points: Float32Array) => {
  let reach = 0;
  for (let i = 0; i < points.length; i += 3)
    reach = Math.max(reach, Math.hypot(points[i], points[i + 1], points[i + 2]));
  return reach;
};
export function solid(meshes: THREE.Mesh[], relativeTo: THREE.Object3D | null): Solid {
  const { points, index } = join(meshes, relativeTo?.matrixWorld.clone().invert());
  return { bvh: search(points, index), object: relativeTo, reach: far(points) };
}
/** The same for everything that stands still in a room, built beside the picture. */
export async function solidLater(meshes: THREE.Mesh[]): Promise<Solid> {
  const { points, index } = join(meshes);
  const reach = far(points);
  return { bvh: await searchLater(points, index), object: null, reach };
}

/** Pushes an upright capsule out of something solid. `out` is how far it had to go. */
export function shove(s: Solid, from: THREE.Vector3, to: THREE.Vector3, radius: number, out: THREE.Vector3) {
  if (s.object) {
    const e = s.object.matrixWorld.elements;
    const far = s.reach + radius + 0.1;
    if (Math.hypot(e[12] - from.x, e[14] - from.z) > far) return false;
  }
  const inv = s.object ? s.object.matrixWorld.clone().invert() : null;
  const seg = new THREE.Line3(from.clone(), to.clone());
  if (inv) seg.applyMatrix4(inv);
  const start = seg.start.clone();
  const box = new THREE.Box3().setFromPoints([seg.start, seg.end]).expandByScalar(radius);
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  let hit = false;
  s.bvh.shapecast({
    intersectsBounds: b3 => b3.intersectsBox(box),
    intersectsTriangle: (t: any) => {
      const d = t.closestPointToSegment(seg, a, b);
      if (d < radius) {
        hit = true;
        const n = b.sub(a);
        if (n.lengthSq() < 1e-12) t.getNormal(n);
        n.normalize().multiplyScalar(radius - d);
        seg.start.add(n);
        seg.end.add(n);
      }
      return false;
    },
  });
  out.copy(seg.start).sub(start);
  const far = out.length();
  if (s.object) out.transformDirection(s.object.matrixWorld).multiplyScalar(far);
  return hit;
}

export class Player {
  readonly feet = new THREE.Vector3();
  yaw = 0;
  pitch = 0;
  tip = 0;
  private nod = 0;
  /** Asleep in bed: how flat somebody lies, from 0 to 1, and how far the eyes sink for that, in meters. */
  laid = 0;
  sinks = 0;
  private tilt = 0; // tip: how far a sip leans the head back. nod: the same for a swing
  solids: Solid[] = [];
  move = new THREE.Vector2();
  fast = false;
  /** How much faster than others they hurry, in golden sneakers. */
  quick = 1;
  private velocity = new THREE.Vector3();
  private slip = new THREE.Vector3();
  /** How the ground under the feet slopes, where that matters. */
  slope: Slope | null = null;
  private eyeY = 0;
  /** Height of the eyes above the feet. Less while ducking. */
  tall = EYE;
  /** The same while standing up straight: the eyes of the character, see stature.ts. EYE is only the height that cameras and places are given for. */
  high = EYE;
  /** Becomes as tall as another character. Without room to stand up, they stay down until there is some. */
  grow(high: number) {
    if (high === this.high) return;
    const up = !this.ducking && !this.posture;
    this.high = high;
    if (this.tall > high || (up && this.fits(high))) this.tall = high;
  }
  /** How high the eyes are on the way down: everybody's in proportion, but nobody sees higher or lower while lying. */
  private part(height: number) {
    return height < FLAT ? height : (height * this.high) / EYE;
  }
  /** Whether the visitor wants to be down. They stay down longer if there is no room to stand up. */
  ducks = false;
  /** They ducked all the way down. */
  private deep = false;
  /** What is in the hands slows a visitor down: 1 is nothing. */
  load = 1;
  /** Set by woes.ts: no hurrying now, how long a step is, where 1 is usual, and whether a jump fails this time. */
  winded = false;
  short = 1;
  balks: (() => boolean) | null = null;
  /** Nothing they do moves them. The seeker counts like this. */
  frozen = false;
  private step = STEP; // how high the feet can step right now
  private up: number | null = null; // speed upward during a jump, or null on the ground
  /** For how long they still bow the head under something that only the head would meet, such as the rail over a shower door. */
  private bows = 0;
  private wedged = false; // resting on the edges of a gap that is too narrow to drop into
  private leftAt = 0; // height of the floor the jump started from
  private seat: Seat | null = null;
  private ease: { k: number; from: THREE.Vector3; yaw: number; pitch: number; done?: () => void } | null = null;
  private phase = 0;
  private sway = 0;
  private bob = 0;
  /** Told whenever a foot comes down while walking, and when the visitor lands: how fast they went, and which foot it was, or null for both. */
  trod: ((speed: number, left: boolean | null) => void) | null = null;
  private trail = new THREE.Vector3();
  private fell = 0;

  constructor(
    readonly camera: THREE.PerspectiveCamera,
    private calm: boolean,
  ) {}

  place(eye: THREE.Vector3, target: THREE.Vector3) {
    this.seat = this.ease = null;
    this.going = false;
    this.left?.();
    this.left = undefined;
    this.feet.copy(eye).y -= EYE;
    this.eyeY = this.feet.y;
    this.velocity.set(0, 0, 0);
    this.slip.set(0, 0, 0);
    this.up = null;
    this.step = STEP;
    this.upright();
    const d = target.clone().sub(eye);
    this.yaw = Math.atan2(-d.x, -d.z);
    this.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
    this.look();
  }

  /** Stands at a known spot, looking a known way. */
  arrive(feet: number[], yaw: number, pitch: number) {
    this.place(new THREE.Vector3(feet[0], feet[1] + EYE, feet[2]), this.camera.position);
    this.yaw = yaw;
    this.pitch = pitch;
    if (!this.fits(this.high) && this.fits(this.part(LOW))) {
      this.ducks = this.deep = true;
      this.tall = this.part(LOW);
    }
    this.look();
  }

  /** The pose they hide in, and which way the body points then, as a yaw. */
  posture: Posture | null = null;
  facing = 0;
  private swung: number | null = null;
  private lean = 0;
  private to: THREE.Vector3 | null = null;
  private get flat() {
    return this.tall < FLAT;
  }
  private get pressed() {
    return this.tall < 0.19;
  }
  private get radius() {
    return this.pressed ? PRESSED.radius : this.flat ? THIN : RADIUS;
  }
  private get over() {
    return this.pressed ? PRESSED.over : Math.min(OVER, EYE + OVER - this.tall);
  } // the tallest get under everything the others do
  private get least() {
    return this.pressed ? PRESSED.step : 0.1;
  }

  /** X: the next pose there is room for. */
  hide() {
    if (this.seat || this.ease || this.frozen || this.up !== null) return;
    const n = this.posture ? ROUND.indexOf(this.posture) + 1 : 0;
    for (let i = 0; i < ROUND.length; i++) if (this.strike(ROUND[(n + i) % ROUND.length])) return;
  }
  /** Holding C: lower, and it stays like that. */
  lower() {
    if (this.ducks && !this.posture) this.deep = true;
  }
  /** Holding it longer: down on the tummy. */
  lie() {
    if (this.seat || this.ease || this.frozen || this.up !== null || this.posture === 'tummy') return;
    this.strike('tummy');
  }
  /** The seeker turns to the nearest wall and counts there. */
  count(on: boolean) {
    if (!on) {
      if (this.posture === 'count') this.rise();
      return;
    }
    if (this.posture !== 'count' && !this.seat && !this.ease && this.up === null) this.strike('count');
  }
  /** Out of a pose: up on the feet, or as far as there is room. */
  private rise() {
    if (!this.fits(this.part(LOW))) {
      if (this.posture !== 'tummy') this.strike('tummy');
      return false;
    }
    this.posture = null;
    this.swung = null;
    this.to = null;
    this.ducks = !this.fits(this.high);
    this.deep = false;
    return true;
  }

  /** Takes a pose, if there is room for it. */
  private strike(p: Posture) {
    const { body } = POSTURES[p];
    const eye = this.part(POSTURES[p].eye);
    if (!this.fits(eye) && !(this.flat && eye < FLAT && this.fits(PRESSED.eye))) return false;
    let way = this.yaw;
    let to: THREE.Vector3 | null = null;
    if (p === 'wall' || p === 'peek' || p === 'count') {
      const w = this.near(p === 'wall' ? 0.9 : p === 'peek' ? 0.8 : 1.2, p === 'peek');
      if (!w && p !== 'count') return false;
      if (w) {
        const at = w.at.addScaledVector(w.out, p === 'wall' ? 0.21 : p === 'peek' ? 0.37 : 0.42).setY(this.feet.y);
        if (this.fits(eye, at.clone().sub(this.feet))) {
          way = Math.atan2(-w.out.x, -w.out.z) + (p === 'wall' ? 0 : Math.PI);
          to = at;
        } else if (p !== 'count') return false;
      } // the seeker counts on the spot if something stands at the wall
    } else if (body[0] || body[1]) {
      let k = 0;
      while (k < 16 && !this.clear(p, way)) {
        k++;
        way = this.yaw + ((k % 2 ? 1 : -1) * Math.ceil(k / 2) * Math.PI) / 8;
      }
      if (k === 16) return false;
    }
    this.posture = p;
    this.facing = way;
    this.to = to;
    this.ducks = this.deep = false;
    this.velocity.set(0, 0, 0);
    this.swung = way;
    if (p === 'supine') this.pitch = Math.max(this.pitch, 0.5);
    return true;
  }
  /** Whether the whole length of a lying body fits this way: nothing solid in it, no wall in between, and the same floor below. */
  private clear(p: Posture, way: number) {
    const [ahead, left] = POSTURES[p].body;
    const s = Math.sin(way);
    const c = Math.cos(way);
    const end = new THREE.Vector3(-s * ahead - c * left, 0, -c * ahead + s * left);
    const far = end.length();
    end.divideScalar(far || 1);
    const from = this.feet.clone().setY(this.feet.y + 0.07);
    const ray = new THREE.Ray(from, end);
    const down = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
    for (const o of this.solids) {
      if (
        o.object &&
        Math.hypot(o.object.matrixWorld.elements[12] - from.x, o.object.matrixWorld.elements[14] - from.z) >
          o.reach + far
      )
        continue;
      const h = o.object ? null : o.bvh.raycastFirst(ray, THREE.DoubleSide);
      if (h && h.distance < far) return false;
    }
    const at = this.feet.clone();
    const tall = this.tall;
    const step = this.step;
    const fix = new THREE.Vector3();
    this.tall = PRESSED.eye;
    this.step = PRESSED.step;
    let ok = true;
    for (let d = 0.3; ok && d <= far; d += 0.23) {
      this.feet.copy(at).addScaledVector(end, d);
      down.origin.copy(this.feet).y += 0.13;
      let y = -Infinity;
      for (const o of this.solids)
        if (!o.object) {
          const h = o.bvh.raycastFirst(down, THREE.DoubleSide);
          if (h) y = Math.max(y, h.point.y);
        }
      ok = Math.abs(y - at.y) < 0.12 && !this.solids.some(o => this.push(o, fix));
    }
    this.feet.copy(at);
    this.tall = tall;
    this.step = step;
    return ok;
  }
  /** The nearest wall that reaches from the knees over the head. corner: only one straight ahead that ends to the left, to look round. */
  private near(far: number, corner: boolean) {
    const ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3());
    const hit = (way: number, h: number, side = 0) => {
      ray.origin.set(this.feet.x - Math.cos(way) * side, this.feet.y + h, this.feet.z + Math.sin(way) * side);
      ray.direction.set(-Math.sin(way), 0, -Math.cos(way));
      let best: { d: number; at: THREE.Vector3; out: THREE.Vector3 } | null = null;
      for (const o of this.solids) {
        if (o.object) continue;
        const q = o.bvh.raycastFirst(ray, THREE.DoubleSide);
        if (q && q.distance < far + 0.3 && (!best || q.distance < best.d)) {
          const n = q.face!.normal.clone().setY(0).normalize();
          if (n.dot(ray.direction) > 0) n.negate();
          best = { d: q.distance, at: q.point.clone(), out: n };
        }
      }
      return best;
    };
    let best: ReturnType<typeof hit> = null;
    for (let k = 0; k < (corner ? 5 : 24); k++) {
      const way = this.yaw + (corner ? (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 0.2 : (k * Math.PI) / 12);
      const q = hit(way, 1.2);
      if (!q || q.d > far || q.d > (best?.d ?? 9)) continue;
      if (
        ![0.5, 1.7].every(h => {
          const r = hit(way, h);
          return r && Math.abs(r.d - q.d) < 0.12;
        })
      )
        continue;
      if (corner) {
        const face = Math.atan2(q.out.x, q.out.z);
        const a = hit(face, 1.4, 0.5);
        const b = hit(face, 1.4, -0.12);
        if ((a && a.d < far + 0.25) || !b) continue;
        let edge = 0;
        while (edge < 0.5 && hit(face, 1.4, edge)) edge += 0.04;
        q.at.x -= Math.cos(face) * (edge - 0.06);
        q.at.z += Math.sin(face) * (edge - 0.06);
      }
      best = q;
    }
    return best;
  }

  private upright() {
    this.posture = null;
    this.swung = null;
    this.to = null;
    this.lean = 0;
    this.ducks = this.deep = false;
    this.tall = this.high;
  }
  /** Down, or from any height up again, as soon as there is room. Returns whether they go down now. */
  duck() {
    if (this.seat || this.ease || this.frozen || this.up !== null) return false;
    this.deep = false;
    if (this.posture) {
      if (this.rise()) this.ducks = false;
      return false;
    }
    return (this.ducks = !this.ducks);
  }
  get ducking() {
    return this.ducks || this.tall < this.high;
  }
  /** Down, or in a pose. */
  get hides() {
    return this.ducks || !!this.posture;
  }

  /** Space gets a visitor who ducks up on their feet. */
  jump() {
    if (this.frozen) return;
    if (this.posture) {
      this.rise();
      return;
    }
    if (this.ducking) {
      this.ducks = this.deep = false;
      return;
    }
    if (this.seat || this.ease || this.up !== null || (!this.wedged && this.feet.y - this.floor() > 0.03)) return;
    if (this.balks?.()) return;
    this.up = OFF;
    this.leftAt = this.feet.y;
  }
  get jumping() {
    return this.up !== null;
  }

  halt() {
    this.velocity.set(0, 0, 0);
    this.move.set(0, 0);
  }

  turn(dx: number, dy: number) {
    this.yaw -= dx;
    this.pitch = THREE.MathUtils.clamp(this.pitch - dy, -1.45, 1.45);
  }

  look() {
    this.camera.position.set(
      this.feet.x + Math.cos(this.yaw) * this.sway,
      this.eyeY + this.tall + this.bob,
      this.feet.z - Math.sin(this.yaw) * this.sway,
    );
    if (this.lean) {
      this.camera.position.x -= Math.cos(this.facing) * this.lean;
      this.camera.position.z += Math.sin(this.facing) * this.lean;
    }
    this.camera.position.add(this.shifted.copy(this.bent));
    this.camera.rotation.set(
      THREE.MathUtils.lerp(this.pitch + this.tip + this.nod, Math.max(this.pitch, 1.15), this.tilt),
      this.yaw,
      0,
      'YXZ',
    );
  }

  /** Turns the eyes to something, gently, while the hands are busy with it. */
  watch(p: THREE.Vector3 | null, dt: number) {
    if (!p) return;
    const c = this.camera.position;
    const x = p.x - c.x;
    const z = p.z - c.z;
    const far = Math.hypot(x, z);
    if (far < 0.05) return;
    const k = 1 - Math.exp(-dt * 5);
    const yaw = Math.atan2(-x, -z);
    this.yaw += Math.atan2(Math.sin(yaw - this.yaw), Math.cos(yaw - this.yaw)) * k;
    this.pitch += (Math.max(-1.3, Math.atan2(p.y - c.y, far)) - this.pitch) * k;
  }

  /** Sits or lies down. Any wish to walk ends it, and `left` is called once the visitor stands clear. */
  sit(seat: Seat, left?: () => void) {
    this.kneaded = 0;
    this.going = false;
    this.upright();
    const old = this.seat ? this.left : this.ease?.done;
    this.seat = seat;
    this.left = left;
    old?.();
    this.velocity.set(0, 0, 0);
    this.up = null;
    this.step = STEP;
    this.sway = this.bob = 0;
    this.ease = { k: 0, from: this.camera.position.clone(), yaw: this.yaw, pitch: this.pitch };
    const to = Math.atan2(-seat.way.x, -seat.way.z);
    this.yaw += Math.atan2(Math.sin(to - this.yaw), Math.cos(to - this.yaw));
    this.pitch = seat.lying ? 0.12 : -0.05;
  }
  get seated() {
    return !!this.seat;
  }
  get seatNow() {
    return this.seat;
  }
  /** How high the eyes are in this seat. */
  get perch() {
    const { seat: s } = this;
    return s ? s.eye.y - this.sinks * this.laid + (s.lying || s.stands || s.exact ? 0 : sits(this.high)) : 0;
  }
  /** Speed over the ground: ahead, and to the right. */
  get pace() {
    const { x, z } = this.velocity;
    const s = Math.sin(this.yaw);
    const c = Math.cos(this.yaw);
    return { ahead: -x * s - z * c, side: x * c - z * s };
  }
  /** Sitting still, the eyes where they stay. */
  get settled() {
    return !!this.seat && !this.ease;
  }
  private left?: () => void;
  /** Gets up. Whoever has the hands on something takes them away first: `lets` starts that, and says whether they are still there. */
  leave() {
    if (!this.settled) return;
    this.going = !!this.lets?.();
    if (!this.going) this.stand();
  }
  lets: (() => boolean) | null = null;
  private going = false;

  /** Ends a ride where it is, without a pause: the eyes are already where they belong. */
  release() {
    const s = this.seat;
    if (!s) return;
    this.seat = this.ease = null;
    this.feet.copy(s.stand);
    this.eyeY = this.camera.position.y - this.high;
    this.velocity.set(0, 0, 0);
    this.up = null;
    const done = this.left;
    this.left = undefined;
    done?.();
  }

  private stand() {
    const s = this.seat!;
    this.seat = null;
    this.feet.copy(s.stand);
    this.eyeY = s.stand.y;
    this.ease = { k: 0, from: this.camera.position.clone(), yaw: this.yaw, pitch: this.pitch, done: this.left };
    this.left = undefined;
  }

  /** Moves the eyes between standing and sitting. Returns true while the feet have to wait. */
  private settle(dt: number) {
    if (this.seat && !this.ease && (this.going || (!this.seat.drives && this.move.lengthSq() > 0.02))) this.leave();
    const to = this.calm ? 0 : (this.seat?.hung?.lean(this.yaw) ?? 0);
    this.nod =
      this.seat && !this.ease ? to : Math.abs(this.nod - to) < 1e-3 ? to : THREE.MathUtils.damp(this.nod, to, 6, dt);
    if (!this.seat) this.laid = 0;
    this.tilt = Math.abs(this.tilt - this.laid) < 1e-3 ? this.laid : THREE.MathUtils.damp(this.tilt, this.laid, 9, dt);
    if (!this.seat && !this.ease) return false;
    const e = this.ease;
    this.look();
    if (this.seat) {
      this.camera.position.copy(this.seat.eye).setY(this.perch);
      this.seat.hung?.carry(this.camera.position);
      this.camera.position.add(this.shifted);
    }
    if (e) {
      e.k = Math.min(1, e.k + dt / (this.calm ? 0.01 : 0.85));
      const k = e.k * e.k * (3 - 2 * e.k);
      this.camera.position.lerpVectors(e.from, this.camera.position.clone(), k);
      if (this.seat)
        this.camera.rotation.set(e.pitch + (this.pitch - e.pitch) * k, e.yaw + (this.yaw - e.yaw) * k, 0, 'YXZ');
      if (e.k === 1) {
        this.ease = null;
        e.done?.();
      }
    }
    if (this.seat?.kneads && !e && !this.calm) this.knead(dt);
    return true;
  }
  /** Strong rollers: the whole picture shakes. Two rates that never quite meet make it uneven, and it swells and moves between the back and the sides, so that it never feels like a loop. */
  private knead(dt: number) {
    const t = (this.kneaded += dt);
    const s = (hz: number, shift = 0) => Math.sin(t * hz * 2 * Math.PI + shift);
    const much = (0.8 + 0.2 * s(0.41)) * (0.85 + 0.15 * s(0.13, 1)) * Math.min(1, t / 1.2);
    const side = 0.5 + 0.5 * s(0.19, 2);
    const a = s(13.7);
    const b = s(16.3, 1);
    const { position: p, rotation: r } = this.camera;
    p.y += much * (a * 0.0045 + b * 0.003);
    r.x += much * (1 - side * 0.5) * (b * 0.0075 + a * 0.0035);
    r.y += much * s(11.9, 2) * 0.003;
    r.z += much * (0.35 + 0.65 * side) * a * 0.009;
  }
  private kneaded = 0;

  /** How much closer a hand needs the body to what it works at, or null while it does not. Set before every frame. */
  strain: THREE.Vector3 | null = null;
  private bent = new THREE.Vector3();
  /** Leans toward the work of the hands, and steps closer where that is not enough, so that no arm has to reach farther than it can. */
  private reach(dt: number) {
    const { strain, bent } = this;
    if (!strain) {
      if (bent.lengthSq()) bent.multiplyScalar(bent.length() < 0.002 ? 0 : Math.exp(-6 * dt));
      return;
    }
    bent.addScaledVector(strain, Math.min(1, dt * 7));
    if (strain.lengthSq() < 1e-6) bent.multiplyScalar(Math.exp(-0.5 * dt));
    bent.y = THREE.MathUtils.clamp(bent.y, -0.12, 0.06);
    bent.clampLength(0, BENT);
    const far = bent.length();
    if (far < 0.02) return;
    const ray = new THREE.Ray(this.camera.position.clone().sub(this.shifted), bent.clone().divideScalar(far));
    for (const s of this.solids)
      if (!s.object) {
        const h = s.bvh.raycastFirst(ray, THREE.DoubleSide, 0, far + 0.12);
        if (h) bent.setLength(Math.min(bent.length(), Math.max(0, h.distance - 0.12)));
      }
  }
  private shifted = new THREE.Vector3();

  /** True if the body would touch this object where it stands now. */
  touches(s: Solid, margin = 0.02) {
    return this.push(s, new THREE.Vector3(), RADIUS + margin);
  }

  private push(s: Solid, out: THREE.Vector3, radius = this.radius) {
    const { x, y, z } = this.feet;
    return shove(
      s,
      new THREE.Vector3(x, y + this.step + radius, z),
      new THREE.Vector3(x, y + Math.max(this.step + radius, this.tall + this.over - radius), z),
      radius,
      out,
    );
  }

  /** Whether a visitor could stand here. Gives the height of the floor. */
  room(p: THREE.Vector3): number | null {
    const at = this.feet.clone();
    const step = this.step;
    const up = this.up;
    const tall = this.tall;
    const fix = new THREE.Vector3();
    this.feet.copy(p);
    this.tall = this.high;
    this.step = STEP;
    this.up = 0;
    const y = this.floor();
    this.up = up;
    let ok = Math.abs(y - p.y) < 0.4;
    if (ok) {
      this.feet.y = y;
      ok = !this.solids.some(s => this.push(s, fix, RADIUS - 0.01));
    }
    this.feet.copy(at);
    this.step = step;
    this.tall = tall;
    return ok ? y : null;
  }

  /** Whether a body of this height fits here, perhaps after a small shift away from an edge. ahead: somewhere else than where it is. */
  private fits(tall: number, ahead?: THREE.Vector3) {
    const at = this.feet.clone();
    const was = this.tall;
    const step = this.step;
    const fix = new THREE.Vector3();
    this.tall = tall;
    this.step = this.flat ? this.least : Math.max(step, 0.1);
    if (ahead) this.feet.add(ahead);
    const from = this.feet.clone();
    let any = true;
    for (let k = 0; k < 5 && any; k++) {
      any = false;
      for (const s of this.solids)
        if (this.push(s, fix, k < 4 ? this.radius : this.radius - 0.02)) {
          fix.y = 0;
          this.feet.add(fix);
          any = true;
        }
    }
    const ok = !any && this.feet.distanceTo(from) < 0.15 && !this.crosses(from) && this.roof() > this.feet.y;
    this.feet.copy(at);
    this.tall = was;
    this.step = step;
    return ok;
  }

  /** Brings the eyes to where they belong while ducking and getting up. On the way they are lower than while walking, but not as low as when curled up. */
  private crouch(dt: number, want: THREE.Vector3) {
    if (this.posture) {
      let to: number = this.part(POSTURES[this.posture].eye);
      if (
        to < FLAT &&
        (!this.fits(to) ||
          (want.lengthSq() > 0.01 &&
            !this.fits(to, want.clone().setLength(0.22)) &&
            this.fits(PRESSED.eye, want.clone().setLength(0.22))))
      )
        to = PRESSED.eye;
      this.tall = this.calm || Math.abs(this.tall - to) < 0.004 ? to : THREE.MathUtils.damp(this.tall, to, 6, dt);
      return;
    }
    if (this.bows > 0) this.bows -= dt;
    else if (!this.ducking) return;
    const moves = want.lengthSq() > 0.01;
    let to = this.high;
    const LOW_ = this.part(LOW);
    const CROUCH_ = this.part(CROUCH);
    if (this.ducks) {
      to = this.deep ? LOW_ : CROUCH_;
      if (moves && to > LOW_) {
        const ahead = want.clone().setLength(0.25);
        if (!this.fits(CROUCH_, ahead) && this.fits(LOW_, ahead)) to = LOW_;
      }
    } // lower by itself under a table, but not for a wall, and back to the chosen height behind it
    if (this.bows > 0 && !this.ducks) to = this.high - BOW;
    if (to > this.tall && !this.fits(to))
      to = to > CROUCH_ && this.tall < CROUCH_ && this.fits(CROUCH_) ? CROUCH_ : this.tall;
    this.tall =
      this.calm || Math.abs(this.tall - to) < 0.004 ? to : THREE.MathUtils.damp(this.tall, to, this.deep ? 7 : 10, dt);
  }

  private floor() {
    const from = this.feet.y + this.step + 0.02;
    const ray = new THREE.Ray(new THREE.Vector3(this.feet.x, from, this.feet.z), new THREE.Vector3(0, -1, 0));
    let y = -Infinity;
    for (const s of this.solids)
      if (!s.object) {
        const h = s.bvh.raycastFirst(ray, THREE.DoubleSide);
        if (h) y = Math.max(y, h.point.y);
      }
    if (this.up === null && this.feet.y - y < 0.15) return y;
    const inv = new THREE.Matrix4();
    const local = new THREE.Ray(); // after a jump, chairs and other things that move carry the visitor too
    for (const s of this.solids)
      if (s.object) {
        const m = s.object.matrixWorld;
        const e = m.elements;
        if (Math.hypot(e[12] - this.feet.x, e[14] - this.feet.z) > s.reach) continue;
        const h = s.bvh.raycastFirst(local.copy(ray).applyMatrix4(inv.copy(m).invert()), THREE.DoubleSide);
        if (h) y = Math.max(y, h.point.applyMatrix4(m).y);
      }
    return y;
  }

  /** How high the feet can step at this height. A jump reaches no higher than REACH above where it began. */
  private stride(y: number, roof = Infinity) {
    return THREE.MathUtils.clamp(
      Math.min(roof, this.up === null ? Infinity : this.leftAt + REACH) - y,
      0.02,
      this.flat ? this.least : STEP,
    );
  }

  /** True if the body does not fit between the things around it at this height. */
  private tight(y: number) {
    const at = this.feet.clone();
    const step = this.step;
    const fix = new THREE.Vector3();
    this.feet.y = y;
    this.step = this.stride(y);
    let any = true;
    for (let k = 0; k < 4 && any; k++) {
      any = false;
      for (const s of this.solids)
        if (!s.object && this.push(s, fix, k < 3 ? this.radius : this.radius - 0.02)) {
          fix.y = 0;
          this.feet.add(fix);
          any = true;
        }
    }
    this.feet.copy(at);
    this.step = step;
    return any;
  }

  /** A height inside the body to look up and down from. */
  private get middle() {
    return Math.min(1.2, this.tall - 0.05);
  }

  /** True if the middle of the body is inside something. */
  private buried() {
    const ray = new THREE.Ray(
      new THREE.Vector3(this.feet.x, this.feet.y + this.middle, this.feet.z),
      new THREE.Vector3(0, -1, 0),
    );
    const far = this.middle - this.step - 0.02;
    return this.solids.some(s => {
      if (s.object) return false;
      const h = s.bvh.raycastFirst(ray, THREE.DoubleSide);
      return !!h && h.distance < far;
    });
  }

  /** True if getting here from `old` led through a wall or a pane. Two things pushing at once can squeeze a body that far. */
  private crosses(old: THREE.Vector3, body = false) {
    const way = new THREE.Vector3(this.feet.x - old.x, 0, this.feet.z - old.z);
    const far = way.length();
    if (far < 0.1) return false;
    way.divideScalar(far);
    return [this.step + 0.05, Math.min(1, this.tall - 0.05), body ? this.tall - BOW : this.tall].some(h => {
      const ray = new THREE.Ray(new THREE.Vector3(old.x, old.y + h, old.z), way);
      return this.solids.some(s => {
        if (s.object) return false;
        const q = s.bvh.raycastFirst(ray, THREE.DoubleSide);
        return !!q && q.distance < far;
      });
    });
  }

  /** The highest the feet can be here with the head still under the ceiling. */
  private roof() {
    const ray = new THREE.Ray(
      new THREE.Vector3(this.feet.x, this.feet.y + this.middle, this.feet.z),
      new THREE.Vector3(0, 1, 0),
    );
    let y = Infinity;
    const inv = new THREE.Matrix4();
    const local = new THREE.Ray(); // an open garage door hangs under the ceiling
    for (const s of this.solids) {
      const m = s.object?.matrixWorld;
      if (m && Math.hypot(m.elements[12] - ray.origin.x, m.elements[14] - ray.origin.z) > s.reach) continue;
      const h = s.bvh.raycastFirst(m ? local.copy(ray).applyMatrix4(inv.copy(m).invert()) : ray, THREE.DoubleSide);
      if (h) y = Math.min(y, m ? h.point.applyMatrix4(m).y : h.point.y);
    }
    return y - this.tall - this.over;
  }

  /** While they hide: the view turns to where the body points, a step ends every pose but crawling, and a crawling body follows its head. */
  private pose(dt: number, want: THREE.Vector3) {
    const p = this.posture;
    if (p && p !== 'tummy' && want.lengthSq() > 0.02) this.rise();
    const out = this.posture === 'peek' ? LEAN : 0;
    this.lean = this.calm || Math.abs(this.lean - out) < 0.003 ? out : THREE.MathUtils.damp(this.lean, out, 7, dt);
    if (!this.posture) return;
    const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
    if (this.swung !== null) {
      const d = wrap(this.swung - this.yaw);
      const by = this.calm ? d : d * (1 - Math.exp(-8 * dt));
      this.yaw += by;
      if (Math.abs(d) < 0.02) this.swung = null;
    }
    if (this.to) {
      const d = this.to.clone().sub(this.feet).setY(0);
      if (d.length() < 0.006) this.to = null;
      else this.feet.addScaledVector(d, this.calm ? 1 : 1 - Math.exp(-9 * dt));
    }
    if (this.posture === 'tummy' && want.lengthSq() > 0.02) {
      this.swung = null;
      const d = wrap(this.yaw - this.facing);
      const way = this.facing + THREE.MathUtils.clamp(d, -1.6 * dt, 1.6 * dt);
      if (this.clear('tummy', way) || !this.clear('tummy', this.facing)) this.facing = way;
    }
  }

  update(dt: number) {
    this.reach(dt);
    if (this.settle(dt)) return;
    const want = new THREE.Vector3(this.move.x, 0, -this.move.y);
    if (this.frozen) want.set(0, 0, 0);
    else if (want.lengthSq() > 1) want.normalize();
    want.applyAxisAngle(UP, this.yaw);
    this.pose(dt, want);
    this.crouch(dt, want);
    const pressed = 1 - THREE.MathUtils.smoothstep(this.tall, this.part(LOW), this.part(CROUCH));
    const near = Math.hypot(this.bent.x, this.bent.z) - 0.12;
    const step =
      near > 0 && this.strain && !this.move.lengthSq() && !this.frozen && !this.posture
        ? this.bent
            .clone()
            .setY(0)
            .setLength(Math.min(0.6, near * 5))
        : null;
    want.multiplyScalar(
      this.posture === 'tummy'
        ? WORM
        : this.ducking
          ? SLOW + (CREEP - SLOW) * pressed
          : (this.fast && !this.winded ? FAST * this.quick : SPEED) * this.load,
    );
    if (step) want.add(step);
    const steep = this.up === null ? this.slope?.(this.feet) : null;
    if (steep) {
      want.multiplyScalar(steep.slides ? 0.4 : 0.62);
      if (steep.slides) {
        want.addScaledVector(steep.way, Math.max(0, -want.dot(steep.way)));
        this.slip.addScaledVector(steep.way, dt * 5.5).clampLength(0, SLIDE);
      }
    }
    if (!steep?.slides && this.up === null) this.slip.multiplyScalar(Math.exp(-dt * 7));
    this.velocity.lerp(want, 1 - Math.exp(-dt * 9));
    const steps = Math.max(
      1,
      Math.ceil(
        (Math.max(this.velocity.length() + this.slip.length(), Math.abs(this.up ?? 0)) * dt) / (this.radius * 0.4),
      ),
    );
    const fix = new THREE.Vector3();
    for (let i = 0; i < steps; i++) {
      const roof = this.up === null ? Infinity : this.roof();
      this.step = this.stride(this.feet.y, roof);
      const old = this.feet.clone();
      const sunk = this.up !== null && this.buried();
      this.feet.addScaledVector(this.velocity, dt / steps).addScaledVector(this.slip, dt / steps);
      for (let k = 0; k < 3; k++) {
        let any = false;
        for (const s of this.solids)
          if (this.push(s, fix)) {
            fix.y = 0;
            this.feet.add(fix);
            any = true;
          }
        if (!any) break;
      }
      const back = () => {
        this.feet.x = old.x;
        this.feet.z = old.z;
      };
      const hits = this.crosses(old);
      if (hits && !this.ducking && this.up === null && !this.crosses(old, true)) this.bows = 0.5;
      if (hits || (this.up !== null && !sunk && this.buried())) back();
      else if (
        this.posture === 'tummy' &&
        this.velocity.lengthSq() > 0.01 &&
        !this.clear('tummy', this.facing) &&
        this.velocity.x * -Math.sin(this.facing) + this.velocity.z * -Math.cos(this.facing) < 0
      )
        back(); // the feet do not go through a wall behind
      let y = this.floor();
      if (this.up === null && y > this.feet.y + 0.03 && y > this.roof() + 0.08) {
        back();
        y = this.floor();
      } // no room to stand up there
      if (this.up !== null && y > this.roof() + 0.08) {
        back();
        y = this.floor();
      } // nor do they jump onto a table under a low ceiling
      const low = this.up === null ? Infinity : Math.max(y, this.roof());
      if (this.feet.y > low) {
        this.feet.y = low;
        this.eyeY = Math.min(this.eyeY, low);
        this.up = Math.min(this.up!, 0);
      } // ducks under a door frame in the middle of a jump
      if (this.up !== null) {
        const was = this.feet.y;
        this.up -= (GRAVITY * dt) / steps;
        let to = was + (this.up * dt) / steps;
        if (this.up > 0 && to > roof) {
          to = Math.max(was, roof);
          this.up = 0;
        }
        if (y === -Infinity) {
          this.up = null;
          continue;
        }
        if (to <= y) {
          to = y;
          if (this.up <= 0) {
            this.fell = -this.up;
            this.eyeY -= Math.min(0.32, Math.max(0, -this.up - 3.5) * 0.09);
            this.up = null;
          }
        } /* after a deep fall the knees give way */
        this.wedged = to < was && this.tight(to);
        if (this.wedged) {
          to = was;
          this.up = null;
        }
        this.feet.y = to;
        if (this.up !== null) this.eyeY += to - was; // the eyes go with the body, and settle softly at the landing
      } else if (y > -Infinity && this.feet.y - y > DROP && !this.tight(this.feet.y - 0.02)) {
        this.up = 0;
        this.leftAt = this.feet.y;
      } // off the edge of a roof
      else if (y > -Infinity) {
        const to = y > this.feet.y ? y : Math.max(y, this.feet.y - (6 * dt) / steps);
        this.wedged = this.feet.y - y > 0.3 && this.tight(to);
        if (!this.wedged) this.feet.y = to;
      }
    }
    this.eyeY += (this.feet.y - this.eyeY) * (1 - Math.exp(-dt * 14));
    const pace = this.up === null ? Math.hypot(this.velocity.x, this.velocity.z) : 0;
    const run = Math.max(1, pace / SPEED);
    const much = Math.min(1, pace / (SPEED * 0.6));
    const before = this.phase;
    this.phase = (before + ((pace * dt) / (STRIDE * this.short * Math.sqrt(run))) * Math.PI) % (2 * Math.PI);
    if (this.fell) {
      if (this.fell > 0.8) this.trod?.(this.fell, null);
      this.fell = 0;
      this.trail.copy(this.feet);
    } else if (Math.floor(before / Math.PI) !== Math.floor(this.phase / Math.PI) && pace > 0.5) {
      if (Math.hypot(this.feet.x - this.trail.x, this.feet.z - this.trail.z) > 0.2)
        this.trod?.(pace, this.phase < Math.PI);
      this.trail.copy(this.feet);
    } // against a wall nobody steps, however hard they push. The foot is down when the head is lowest
    if (!this.calm) {
      // the head dips with every step and leans over the foot that carries the weight
      this.bob = -(0.5 + 0.5 * Math.cos(this.phase * 2)) * RISE * much;
      this.sway = Math.cos(this.phase) * SWAY * much;
    }
    this.look();
  }
}
