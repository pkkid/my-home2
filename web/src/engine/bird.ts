// A robin that comes down to the lawn now and then, runs a few steps, listens, pecks, and flies off again. It leaves at once when somebody comes close or the mower runs.
// It is one shape without a skeleton: its few points are worked out for every frame it is there. Wings are made of single feathers that fan out and fold.
import * as THREE from 'three/webgpu';
import { surfacePoint, toHouse } from './coords';
import type { Room } from './materials';
import { tsl } from './tsl';
const { normalWorld } = tsl;

const RINGS = [
  [-0.064, 0.005, 0.007, 0.005],
  [-0.054, 0.003, 0.0145, 0.012],
  [-0.038, 0, 0.0225, 0.0215],
  [-0.018, -0.003, 0.03, 0.03],
  [0.008, -0.004, 0.0345, 0.0355],
  [0.031, -0.001, 0.0335, 0.0345],
  [0.049, 0.005, 0.0275, 0.028],
  [0.062, 0.0115, 0.0222, 0.0225],
  [0.074, 0.017, 0.0196, 0.0198],
  [0.086, 0.0195, 0.0182, 0.0183],
  [0.096, 0.0188, 0.0138, 0.0142],
  [0.104, 0.0172, 0.0072, 0.0078],
]; // along the body: how far ahead, how high, half as wide, half as high
const ROUND = 14;
const NECK = new THREE.Vector3(0, 0.006, 0.05);
const HIP = [0.0115, -0.024, -0.008];
const WRIST = 0.055;
const FOLD = -1.22; // FOLD: how a folded wing lies along the side
const C = (hex: string) => new THREE.Color(hex);
const BACK = C('#5d574f');
const HEAD = C('#2b2827');
const BREAST = C('#a04c28');
const VENT = C('#d9d3c8');
const THROAT = C('#8d857b');
const BILL = C('#d29a2c');
const TAIL = C('#2e2b2a');
const QUILL = C('#3f3b38');
const PALE = C('#847c72');
const LEG = C('#58432f');
const EYE = C('#050404');
const RIM = C('#e8e4da');
const LINING = C('#a05a34');
const smooth = THREE.MathUtils.smoothstep;
const lerp = THREE.MathUtils.lerp;
const between = (a: number, b: number) => a + Math.random() * (b - a);
const tau = Math.PI * 2;

/** A feather of the wing: where it starts and which way it points, spread and folded, in meters outward and backward. */
interface Quill {
  out: number;
  back: number;
  way: number;
  out1: number;
  back1: number;
  way1: number;
  long: number;
  wide: number;
  lift: number;
}
const QUILLS: Quill[] = [];
for (let i = 0; i < 9; i++) {
  const k = i / 8;
  QUILLS.push({
    out: lerp(0.005, 0.05, k),
    back: 0.012,
    way: lerp(1.62, 1.42, k),
    out1: lerp(-0.012, 0.009, k),
    back1: lerp(0.024, 0.012, k),
    way1: lerp(1.53, 1.56, k),
    long: lerp(0.05, 0.062, Math.sin(k * 2)),
    wide: 0.0165,
    lift: -i * 0.00035,
  });
}
for (let i = 0; i < 9; i++) {
  const k = i / 8;
  QUILLS.push({
    out: lerp(0.056, 0.083, k),
    back: lerp(0.011, 0.003, k),
    way: lerp(1.36, 0.3, k ** 0.9),
    out1: lerp(0.009, 0.015, k),
    back1: lerp(0.02, 0.034, k),
    way1: lerp(1.56, 1.6, k),
    long: lerp(0.066, 0.094, Math.sin(Math.min(1, k * 1.15) * 1.7)),
    wide: lerp(0.0155, 0.012, k),
    lift: -(i + 9) * 0.00035,
  });
}

interface Pose {
  pitch: number;
  nod: number;
  turn: number;
  tilt: number;
  fold: number;
  flap: number;
  hand: number;
  twist: number;
  fan: number;
  feet: { ahead: number; up: number }[];
  tuck: number;
}

/** Its shape. */
class Shape {
  readonly geometry = new THREE.BufferGeometry();
  private n = 0;
  private at: Float32Array;
  private rest: number[] = [];
  private color: number[] = [];
  private index: number[] = [];
  private position: THREE.BufferAttribute;
  private wings: { start: number; side: number }[] = [];
  private tail = 0;
  private head = 0;
  constructor() {
    // The body, from the tail to the bill
    for (const [k, [z, y, w, h]] of RINGS.entries())
      for (let i = 0; i < ROUND; i++) {
        const a = (i / ROUND) * tau;
        const s = Math.sin(a);
        const c = Math.cos(a);
        const low = -c;
        const c0 = BACK.clone().lerp(HEAD, smooth(z, 0.045, 0.07));
        const front = BREAST.clone().lerp(VENT, 1 - smooth(z, -0.036, -0.012));
        if (z > 0.06) front.copy(HEAD).lerp(THROAT, smooth(low, 0.75, 1) * 0.8);
        this.put(s * w, y + c * h, z, c0.lerp(front, smooth(low, -0.15 - (k % 2) * 0.06, 0.12)));
        if (k) {
          const p = (k - 1) * ROUND;
          const q = k * ROUND;
          const j = (i + 1) % ROUND;
          this.index.push(p + i, q + i, q + j, p + i, q + j, p + j);
        }
      }
    this.head = this.n;
    const last = this.n - ROUND;
    const bill = [
      [0.107, 0.0168, 0.0043, 0.0045],
      [0.116, 0.0161, 0.0026, 0.0028],
      [0.1265, 0.0132, 0.0004, 0.0005],
    ];
    for (const [k, [z, y, w, h]] of bill.entries())
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * tau;
        this.put(
          Math.sin(a) * w,
          y + Math.cos(a) * h,
          z,
          BILL.clone().multiplyScalar(k === 2 ? 0.6 : Math.abs(Math.cos(a)) < 0.1 ? 0.65 : 1),
        );
        if (k) this.quad(this.head + (k - 1) * 8, this.head + k * 8, i, 8);
      }
    const tip = this.put(0, 0.0168, 0.1062, HEAD);
    for (let i = 0; i < ROUND; i++) this.index.push(last + i, tip, last + ((i + 1) % ROUND));
    for (const side of [1, -1])
      for (const [r, out, c] of [
        [0.0044, 0.0148, RIM],
        [0.0036, 0.0158, EYE],
      ] as const) {
        // a dark eye in a broken white ring
        const o = this.n;
        const x = out * side;
        for (let k = 0; k < 4; k++)
          for (let i = 0; i < 8; i++) {
            const a = (i / 8) * tau;
            const b = ((k / 3) * Math.PI) / 2;
            this.put(
              x + side * Math.sin(b) * r * 0.75,
              0.0232 + Math.sin(a) * Math.cos(b) * r,
              0.0905 + Math.cos(a) * Math.cos(b) * r,
              c === RIM && Math.abs(Math.cos(a)) > 0.8 ? HEAD : c,
            );
            if (k) this.quad(o + (k - 1) * 8, o + k * 8, i, 8, side > 0);
          }
      }
    // The tail: twelve feathers, the outer ones with a pale corner
    this.tail = this.n;
    for (let i = 0; i < 12; i++)
      this.feather((v, u) => {
        const c = TAIL.clone().lerp(PALE, 0.12 * Math.abs(u));
        return i % 11 === 0 && v > 0.85 ? RIM.clone() : c;
      });
    for (const side of [1, -1]) {
      this.wings.push({ start: this.n, side });
      for (let i = 0; i < QUILLS.length; i++)
        this.feather((v, u) => QUILL.clone().lerp(PALE, u > 0.5 ? 0.75 : v > 0.9 ? 0.3 : 0.05));
      for (const under of [false, true]) {
        const o = this.n;
        for (let i = 0; i < 9; i++)
          for (let k = 0; k < 5; k++) {
            this.put(
              0,
              0,
              0,
              under
                ? LINING.clone().lerp(QUILL, k / 5)
                : BACK.clone()
                    .lerp(QUILL, (i % 2) * 0.15 + (k === 4 ? 0.1 : 0))
                    .lerp(PALE, k === 3 ? 0.18 : 0),
            );
            if (i && k)
              this.index.push(
                o + (i - 1) * 5 + k - 1,
                o + i * 5 + k - 1,
                o + i * 5 + k,
                o + (i - 1) * 5 + k - 1,
                o + i * 5 + k,
                o + (i - 1) * 5 + k,
              );
          }
      }
    }
    // Legs: thigh, shank, and four toes

    for (let s = 0; s < 2; s++)
      for (let t = 0; t < 6; t++) {
        const o = this.n;
        for (let k = 0; k < 2; k++)
          for (let i = 0; i < 5; i++) {
            this.put(0, 0, 0, t ? LEG : k ? LEG.clone().lerp(VENT, 0.2) : VENT.clone().lerp(BREAST, 0.4));
            if (k) this.quad(o, o + 5, i, 5);
          }
      }
    this.at = new Float32Array(this.rest);
    this.position = new THREE.BufferAttribute(this.at, 3);
    this.position.setUsage(THREE.DynamicDrawUsage);
    this.geometry.setAttribute('position', this.position);
    this.geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(this.color), 3));
    this.geometry.setIndex(this.index);
    this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 0.3);
    this.pose({
      pitch: 0.5,
      nod: 0,
      turn: 0,
      tilt: 0,
      fold: 1,
      flap: 0,
      hand: 0,
      twist: 0,
      fan: 0,
      feet: [
        { ahead: 0, up: 0 },
        { ahead: 0, up: 0 },
      ],
      tuck: 0,
    });
  }
  private put(x: number, y: number, z: number, c: THREE.Color) {
    this.rest.push(x, y, z);
    this.color.push(c.r, c.g, c.b);
    return this.n++;
  }
  private quad(p: number, q: number, i: number, n: number, turned = false) {
    const j = (i + 1) % n;
    if (turned) this.index.push(p + i, q + j, q + i, p + i, p + j, q + j);
    else this.index.push(p + i, q + i, q + j, p + i, q + j, p + j);
  }
  /** Five steps long and three points wide. */
  private feather(color: (along: number, across: number) => THREE.Color) {
    const o = this.n;
    for (let k = 0; k < 5; k++)
      for (let i = 0; i < 3; i++) {
        this.put(0, 0, 0, color(k / 4, i - 1));
        if (k && i)
          this.index.push(
            o + (k - 1) * 3 + i - 1,
            o + k * 3 + i - 1,
            o + k * 3 + i,
            o + (k - 1) * 3 + i - 1,
            o + k * 3 + i,
            o + (k - 1) * 3 + i,
          );
      }
  }

  /** Brings every point to where it is in this pose. The origin is the ground under the middle of the body, the front +z. */
  pose(p: Pose) {
    const { at, rest } = this;
    const sp = Math.sin(p.pitch);
    const cp = Math.cos(p.pitch);
    const high = lerp(0.088, 0, p.tuck);
    let n = 0;
    const set = (i: number, x: number, y: number, z: number) => {
      at[i * 3] = x;
      at[i * 3 + 1] = high + y * cp + z * sp;
      at[i * 3 + 2] = z * cp - y * sp;
    }; // the body leans back around its middle
    // Body and head: the neck bends softly between them
    const turn = new THREE.Quaternion().setFromEuler(new THREE.Euler(p.nod, p.turn, p.tilt, 'YXZ'));
    const v = new THREE.Vector3();
    for (; n < this.tail; n++) {
      const x = rest[n * 3];
      const y = rest[n * 3 + 1];
      const z = rest[n * 3 + 2];
      const w = smooth(z, 0.036, 0.072);
      v.set(x, y, z).sub(NECK).applyQuaternion(turn).add(NECK);
      set(n, lerp(x, v.x, w), lerp(y, v.y, w), lerp(z, v.z, w));
    }
    for (let i = 0; i < 12; i++) {
      const s = (i - 5.5) / 5.5;
      const a = s * lerp(0.05, 0.5, p.fan);
      for (let k = 0; k < 5; k++)
        for (let q = -1; q < 2; q++, n++) {
          const l = (k / 4) * lerp(0.088, 0.083, Math.abs(s));
          const w = q * [0.003, 0.0055, 0.0068, 0.007, 0.0045][k];
          set(
            n,
            s * 0.004 + Math.sin(a) * l + Math.cos(a) * w,
            0.008 - Math.abs(s) * 0.0025 - k * 0.0006,
            -0.052 - Math.cos(a) * l + Math.sin(a) * w,
          );
        }
    }
    for (const { side } of this.wings) {
      // out and back lie in the wing, up stands on it. The hand bends at the wrist, and a folded wing lies along the round side of the body.
      const { fold } = p;
      const a1 = lerp(p.flap, FOLD, fold);
      const a2 = a1 + p.hand * (1 - fold);
      const root = [lerp(0.021, 0.0245, fold), lerp(0.017, 0.0165, fold), lerp(0.036, 0.04, fold)];
      const bend = (out: number, back: number, up: number) => {
        const arm = Math.min(out, WRIST);
        const hand = Math.max(0, out - WRIST);
        const h =
          up +
          back * p.twist * (1 - fold) * (0.4 + out * 6) -
          fold * 9 * (out - 0.004) ** 2 -
          fold * 1.6 * Math.max(0, back - 0.03) ** 2 * 3;
        const x = arm * Math.cos(a1) + hand * Math.cos(a2) - h * Math.sin(a1);
        const y = arm * Math.sin(a1) + hand * Math.sin(a2) + h * Math.cos(a1);
        set(n++, side * (root[0] + x), root[1] + y, root[2] - back);
      };
      for (const q of QUILLS) {
        const out = lerp(q.out, q.out1, fold);
        const back = lerp(q.back, q.back1, fold);
        const way = lerp(q.way, q.way1, fold);
        const c = Math.cos(way);
        const s = Math.sin(way);
        for (let k = 0; k < 5; k++)
          for (let i = -1; i < 2; i++) {
            const l = (k / 4) * q.long;
            const w = i * q.wide * [0.25, 0.42, 0.5, 0.46, 0.2][k];
            bend(
              out + c * l + s * w,
              back + s * l - c * w,
              q.lift + (i ? 0 : 0.0006) + fold * 0.001 - (1 - fold) * l * l * 0.8,
            );
          }
      }
      for (const under of [0, 1])
        for (let i = 0; i < 9; i++)
          for (let k = 0; k < 5; k++) {
            // small feathers over the arm: rounded in front, thin behind
            const u = i / 8;
            const w = k / 4;
            const out = lerp(-0.004, 0.09, u);
            const front = -0.004 - Math.sin(u * 3) * 0.006 + u * 0.004;
            const deep = lerp(0.036, 0.012, u ** 1.5);
            const thick = 0.004 * Math.sin(Math.PI * Math.min(1, w * 0.8 + 0.08)) * (1 - u * 0.6) * (under ? -0.4 : 1);
            const f = u * Math.PI;
            const out1 = -0.002 + (w - 0.5) * 0.03 * Math.sin(Math.min(Math.PI - 0.25, f + 0.35));
            const back1 = lerp(-0.008, 0.046, u);
            bend(
              lerp(out, out1, fold),
              lerp(front + w * deep, back1, fold),
              lerp(thick + 0.0008 * (under ? -7 : 1), under ? -0.004 : 0.0045 - (2 * w - 1) ** 2 * 0.002, fold),
            );
          }
    }
    // The feet stay on the ground, so the legs reach from the body to them
    for (const [s, foot] of p.feet.entries()) {
      const side = s ? -1 : 1;
      const hy = high + HIP[1] * cp + HIP[2] * sp;
      const hz = HIP[2] * cp - HIP[1] * sp;
      const tuck = p.tuck;
      const fx = side * lerp(0.016, 0.009, tuck);
      const fy = lerp(foot.up, hy - 0.006, tuck);
      const fz = lerp(foot.ahead + 0.006, hz - 0.034, tuck);
      const kx = side * 0.014;
      const ky = lerp(lerp(hy, fy, 0.5), hy - 0.006, tuck);
      const kz = lerp(lerp(hz, fz, 0.5) - 0.016, hz - 0.012, tuck);
      const tube = (a: number[], b: number[], r0: number, r1: number) => {
        for (const [c, r] of [
          [a, r0],
          [b, r1],
        ] as const)
          for (let i = 0; i < 5; i++, n++) {
            const t = (i / 5) * tau;
            at[n * 3] = c[0] + Math.sin(t) * r;
            at[n * 3 + 1] = c[1] + (Math.abs(b[1] - a[1]) < 0.008 ? Math.cos(t) * r : 0);
            at[n * 3 + 2] = c[2] + (Math.abs(b[1] - a[1]) < 0.008 ? 0 : Math.cos(t) * r);
          }
      };
      tube([side * HIP[0], hy + 0.004, hz], [kx, ky, kz], 0.0075, 0.0022);
      tube([kx, ky, kz], [fx, fy + 0.002, fz], 0.0016, 0.0013);
      for (const [a, l] of [
        [0, 0.021],
        [0.55, 0.017],
        [-0.55, 0.017],
        [Math.PI, 0.013],
      ])
        tube(
          [fx, fy + 0.002, fz],
          [
            fx + Math.sin(a) * l * (1 - tuck * 0.6),
            fy - tuck * 0.004 + 0.0005,
            fz + Math.cos(a) * l * (1 - tuck * 0.6),
          ],
          0.0012,
          0.0006,
        );
    }
    this.position.needsUpdate = true;
    this.geometry.computeVertexNormals();
  }
}

/** What it has to know about the yard. Places are x and y of the house, heights in meters. */
export interface Yard {
  scene: THREE.Scene;
  outside: Room;
  trunks: number[][];
  open(x: number, y: number): boolean;
  height(x: number, y: number): number;
  /** Whether nothing stands between two places. */
  free(a: THREE.Vector3, b: THREE.Vector3): boolean;
}
/** Somebody it is afraid of, and from how far. */
export interface Scare {
  at: THREE.Vector3;
  far: number;
}

type State = 'away' | 'coming' | 'look' | 'run' | 'hop' | 'peck' | 'leaving';
const DEEP = 0.018;
const V = THREE.Vector3; // DEEP: how far above the ground the grass carries it

export class Bird {
  readonly mesh: THREE.Mesh;
  state: State = 'away';
  private shape = new Shape();
  private left = between(25, 70);
  private t = 0;
  private yaw = 0;
  private stay = 0;
  private pose: Pose = {
    pitch: 0.5,
    nod: 0,
    turn: 0,
    tilt: 0,
    fold: 1,
    flap: 0,
    hand: 0,
    twist: 0,
    fan: 0,
    feet: [
      { ahead: 0, up: 0 },
      { ahead: 0, up: 0 },
    ],
    tuck: 0,
  };
  private gaze = { nod: 0, turn: 0, tilt: 0 };
  private path = [new V(), new V(), new V(), new V()];
  private take = 1;
  private beat = 0;
  private from = new V();
  private to = new V();
  private step = 0;
  private strikes = 0;
  private speed = 0;
  private still = new V();
  constructor(private yard: Yard) {
    const m = new THREE.MeshStandardNodeMaterial({
      roughness: 0.78,
      metalness: 0,
      side: THREE.DoubleSide,
      vertexColors: true,
    });
    m.name = 'bird';
    m.lightMapNode = yard.outside.volume.irradiance(toHouse(surfacePoint), toHouse(normalWorld));
    this.mesh = new THREE.Mesh(this.shape.geometry, m);
    this.mesh.name = 'bird';
    this.mesh.visible = false;
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.userData.lively = true;
    yard.scene.add(this.mesh);
  }
  get here() {
    return this.state !== 'away';
  }
  private ground(x: number, z: number) {
    return this.yard.height(x, -z) + DEEP;
  }
  private clear(x: number, z: number, r = 0.5) {
    const { yard } = this;
    if (!yard.open(x, -z)) return false;
    for (let i = 0; i < 8; i++)
      if (!yard.open(x + Math.cos((i * Math.PI) / 4) * r, -z + Math.sin((i * Math.PI) / 4) * r)) return false;
    return true;
  }

  /** open: it is day, and nobody minds. eye: where the visitor looks from. */
  tick(dt: number, open: boolean, eye: THREE.Vector3, scares: Scare[]) {
    if (!open) {
      if (this.here) this.vanish();
      return;
    }
    if (this.state === 'away') {
      if ((this.left -= dt) < 0) {
        this.left = 4;
        this.come(eye, scares);
      }
      return;
    }
    const { mesh, pose } = this;
    const p = mesh.position;
    this.t += dt;
    if (this.state === 'coming' || this.state === 'leaving') this.fly(dt);
    else {
      this.stay -= dt;
      const near = scares.find(s => Math.hypot(s.at.x - p.x, s.at.z - p.z) < s.far);
      if (near || (this.stay < 0 && this.state === 'look')) {
        if (this.leave(near?.at ?? null)) {
          this.fly(0);
          this.shape.pose(pose);
          return;
        }
        this.stay = 3;
      }
      this.act(dt);
    }
    if (this.here) {
      this.shape.pose(pose);
      mesh.rotation.y = this.yaw;
    }
  }
  private vanish() {
    this.state = 'away';
    this.mesh.visible = false;
    this.left = between(50, 150);
  }

  /** Comes down from a tree to a place on the grass that can be seen from here. */
  come(eye: THREE.Vector3, scares: Scare[] = [], spot?: THREE.Vector3) {
    for (let k = 0; k < 24; k++) {
      const a = Math.random() * tau;
      const d = between(6.5, 17);
      const x = spot?.x ?? eye.x + Math.cos(a) * d;
      const z = spot?.z ?? eye.z + Math.sin(a) * d;
      if (!this.clear(x, z)) continue;
      const at = new V(x, this.ground(x, z), z);
      if (scares.some(s => Math.hypot(s.at.x - x, s.at.z - z) < s.far + 1.5)) continue;
      if (!spot && !this.yard.free(eye, at.clone().setY(at.y + 0.15))) continue;
      const tree = this.tree(at, null);
      if (!tree) continue;
      const d2 = tree.distanceTo(at);
      const flat = tree.clone().sub(at).setY(0).normalize();
      this.path = [
        tree,
        tree
          .clone()
          .lerp(at, 0.4)
          .setY(lerp(tree.y, at.y, 0.45)),
        at
          .clone()
          .addScaledVector(flat, Math.min(3, d2 * 0.25))
          .setY(at.y + 0.5),
        at,
      ];
      this.state = 'coming';
      this.t = 0;
      this.take = d2 / 6.2;
      this.stay = between(35, 95);
      this.beat = 0;
      this.fly(0);
      this.shape.pose(this.pose);
      this.mesh.visible = true;
      return true;
    }
    return false;
  }
  /** A tree crown it can fly to in the open. shy: somebody to fly away from. */
  private tree(at: THREE.Vector3, shy: THREE.Vector3 | null) {
    const all = this.yard.trunks
      .map(([x, y, ground, r]) => ({ at: new V(x, Math.max(ground, at.y - 0.5) + between(5, 7.5), -y), r }))
      .filter(t => {
        const d = Math.hypot(t.at.x - at.x, t.at.z - at.z);
        return (
          t.r > 0.1 &&
          d > 8 &&
          d < 34 &&
          (!shy ||
            (t.at.x - at.x) * (shy.x - at.x) + (t.at.z - at.z) * (shy.z - at.z) <
              0.2 * d * Math.hypot(shy.x - at.x, shy.z - at.z))
        );
      })
      .sort(() => Math.random() - 0.5);
    const up = at.clone().setY(at.y + 0.6);
    return all.slice(0, 12).find(t => this.yard.free(up, t.at))?.at ?? null;
  }
  private leave(shy: THREE.Vector3 | null) {
    const p = this.mesh.position.clone();
    const tree = this.tree(p, shy) ?? this.tree(p, null);
    if (!tree) return false;
    const way = tree.clone().sub(p);
    const far = way.length();
    way.setY(0).normalize();
    this.path = [
      p,
      p
        .clone()
        .addScaledVector(way, far * 0.18)
        .setY(p.y + 0.9),
      p
        .clone()
        .lerp(tree, 0.6)
        .setY(lerp(p.y, tree.y, 0.62)),
      tree,
    ];
    this.state = 'leaving';
    this.t = 0;
    this.take = far / (shy ? 7.6 : 6.4);
    this.beat = 0;
    return true;
  }
  private fly(dt: number) {
    const { pose, path, mesh } = this;
    const leaving = this.state === 'leaving';
    const k = Math.min(1, this.t / this.take);
    const q = leaving ? k ** 1.25 : 1 - (1 - k) ** 1.35;
    const at = (u: number) => {
      const w = 1 - u;
      return new V()
        .addScaledVector(path[0], w ** 3)
        .addScaledVector(path[1], 3 * w * w * u)
        .addScaledVector(path[2], 3 * w * u * u)
        .addScaledVector(path[3], u ** 3);
    };
    const here = at(q);
    const way = at(Math.min(1, q + 0.02)).sub(at(Math.max(0, q - 0.02)));
    const goal = Math.atan2(way.x, way.z);
    const start = smooth(this.t, 0, 0.22);
    const left = this.take - this.t;
    const land = leaving ? 0 : 1 - smooth(left, 0.05, 0.55);
    const down = leaving ? 1 - start : 1 - smooth(left, 0, 0.1);
    mesh.position.copy(here);
    mesh.position.y += (1 - down) * 0.05;
    const off = Math.atan2(Math.sin(goal - this.yaw), Math.cos(goal - this.yaw));
    this.yaw += dt ? off * Math.min(1, dt * 14) : leaving ? 0 : off;
    mesh.rotation.set(0, this.yaw, 0);
    // A few beats and a short rest with the wings closed, as small birds fly. Never while it starts or lands.
    const busy = land > 0 || (leaving && this.t < 1.1);
    const rest = !busy && this.beat % 9 > 7.4;
    this.beat += dt * (busy ? 11.5 : 9.2);
    const b = this.beat * tau;
    const up = Math.cos(b);
    const rising = Math.max(0, -Math.sin(b + 0.3) * -1);
    const climb = Math.atan2(way.y, Math.hypot(way.x, way.z));
    pose.pitch = lerp(lerp(climb * 0.7 + 0.1, 0.95, land), 0.5, leaving ? 1 - start : 0);
    pose.nod = pose.pitch * 0.8;
    pose.turn = pose.tilt = 0;
    pose.fold = THREE.MathUtils.damp(pose.fold, rest ? 0.85 : down > 0.6 ? down : 0.3 * rising, dt ? 26 : 0, dt);
    pose.flap = 0.18 + up * lerp(0.75, 0.95, land);
    pose.hand = -Math.sin(b) * 0.4 - 0.1;
    pose.twist = Math.sin(b) * 0.35;
    pose.fan = Math.max(land, leaving ? 1 - smooth(this.t, 0.2, 0.9) : 0.12);
    pose.tuck = leaving ? start : smooth(left, 0.05, 0.45);
    for (const f of pose.feet) f.ahead = f.up = 0;
    if (k < 1) return;
    if (leaving) {
      this.vanish();
      return;
    }
    this.state = 'look';
    this.t = 0;
    this.left = between(1.2, 2.5);
    this.from.copy(path[3]);
  }

  /** On the ground: it stands and listens, then runs, hops, or pecks. */
  private act(dt: number) {
    const { pose, mesh, gaze } = this;
    const p = mesh.position;
    const ease = (n: number) => 1 - Math.exp(-n * dt);
    pose.fold = lerp(pose.fold, 1, ease(16));
    pose.flap = lerp(pose.flap, 0, ease(16));
    pose.fan = lerp(pose.fan, 0, ease(9));
    pose.tuck = lerp(pose.tuck, 0, ease(20));
    let lean = 0.55;
    let bow = 0;
    if (this.state === 'look') {
      if (Math.random() < dt * 1.1) {
        gaze.turn = between(-0.9, 0.9);
        gaze.tilt = Math.random() < 0.35 ? between(-0.5, 0.5) : 0;
        gaze.nod = between(-0.1, 0.2);
      } // quick turns of the head, then still
      for (const f of pose.feet) {
        f.ahead = lerp(f.ahead, 0, ease(12));
        f.up = lerp(f.up, 0, ease(16));
      }
      if (this.t > this.left) this.next();
    } else if (this.state === 'run' || this.state === 'hop') {
      const hop = this.state === 'hop';
      const far = this.from.distanceTo(this.to);
      const k = Math.min(1, (this.t * this.speed) / far);
      const q = hop ? k : k * k * (3 - 2 * k) * 0.35 + k * 0.65;
      p.lerpVectors(this.from, this.to, q);
      p.y = this.ground(p.x, p.z);
      gaze.turn = gaze.tilt = 0;
      gaze.nod = 0;
      lean = hop ? 0.45 : 0.28;
      const way = Math.atan2(this.to.x - this.from.x, this.to.z - this.from.z);
      const off = Math.atan2(Math.sin(way - this.yaw), Math.cos(way - this.yaw));
      this.yaw += off * ease(18);
      this.step += dt * (hop ? 1 / 0.24 : this.speed / 0.075);
      if (hop) {
        const h = this.step % 1;
        const air = Math.sin(Math.PI * Math.min(1, h / 0.8));
        p.y += Math.max(0, air) * 0.035;
        for (const f of pose.feet) {
          f.ahead = lerp(-0.012, 0.012, h);
          f.up = Math.max(0, air) * 0.006;
        }
      } else
        for (const [i, f] of pose.feet.entries()) {
          const h = (this.step / 2 + i / 2) % 1;
          f.ahead = h < 0.5 ? lerp(0.022, -0.022, h * 2) : lerp(-0.022, 0.022, h * 2 - 1);
          f.up = h < 0.5 ? 0 : Math.sin((h * 2 - 1) * Math.PI) * 0.013;
        }
      if (k === 1) this.stand();
    } else {
      // peck: down and up again, two or three times
      const k = this.t / 0.42;
      bow = Math.sin(Math.PI * Math.min(1, (k % 1) * 1.15)) ** 1.5;
      gaze.turn = gaze.tilt = 0;
      if (k >= this.strikes) this.stand();
    }
    pose.pitch = lerp(pose.pitch, lerp(lean, -0.62, bow), ease(bow ? 40 : 11));
    const nod = pose.pitch + gaze.nod + bow * 0.75;
    pose.nod = lerp(pose.nod, nod, ease(24));
    pose.turn = lerp(pose.turn, gaze.turn, ease(22));
    pose.tilt = lerp(pose.tilt, gaze.tilt, ease(18));
    mesh.rotation.y = this.yaw;
    if (this.state === 'look' || this.state === 'peck') p.y += (this.ground(p.x, p.z) - p.y) * ease(12);
    this.still.copy(p);
  }
  private stand() {
    this.state = 'look';
    this.t = 0;
    this.left = between(0.9, 3.6);
  }
  private next() {
    const p = this.mesh.position;
    const r = Math.random();
    this.t = 0;
    if (r < 0.36) {
      this.state = 'peck';
      this.strikes = 1 + Math.floor(Math.random() * 3);
      return;
    }
    const hop = r < 0.55;
    for (let k = 0; k < 10; k++) {
      const a = this.yaw + between(-1, 1) * (1 + k * 0.25);
      const d = hop ? between(0.2, 0.5) : between(0.5, 1.7);
      const x = p.x + Math.sin(a) * d;
      const z = p.z + Math.cos(a) * d;
      if (!this.clear(x, z, 0.25) || !this.yard.free(p.clone().setY(p.y + 0.1), new V(x, this.ground(x, z) + 0.1, z)))
        continue;
      this.from.copy(p).setY(this.ground(p.x, p.z));
      this.to.set(x, this.ground(x, z), z);
      this.speed = hop ? 0.55 : between(0.9, 1.25);
      this.step = 0;
      this.state = hop ? 'hop' : 'run';
      return;
    }
    this.stand();
  }
}
