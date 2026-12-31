// Two hands that play the piano. One right hand (assets/hand-open/export_piano.py) is bent by its bones here, and mirrored for the left. Where each finger has to be comes from
// the notes, and the joints are worked out from that. Everything is counted in the axes of the piano: x to the right, y away from the player, z up from the floor, in meters.
import * as THREE from 'three/webgpu';
import { DIP, FRONT, type Key, keyAt, TOP } from './piano-keys';
import { tag } from './arms';
import handUrl from '../piano/hand.bin?url';

type V3 = [number, number, number];
/** A note as the hands need it. */
export interface Press {
  t: number;
  up: number;
  key: Key;
  finger: number;
}
/** When the hand has to be where: seconds, place of the middle finger, and how much of it is on black keys, from 0 to 1. */
export type Way = [t: number, x: number, black: number][];
interface Part {
  material: string;
  at: Float32Array;
  normal: Float32Array;
  uv: Float32Array;
  bone: Uint8Array;
  weight: Float32Array;
  index: Uint16Array;
}
interface Rig {
  joints: V3[][];
  frames: V3[][];
  parts: Part[];
}

const RAD = Math.PI / 180;
const ALONG = [0, -0.052, -0.0245, 0, 0.0235, 0.047];
const DEEP = [0, 0.004, 0.05, 0.06, 0.052, 0.034]; // where the fingers lie beside the middle one, and how far in on the white keys
const PAD = 0.0085;
const HOVER = 0.007;
const WRIST = new THREE.Vector3(-0.009, FRONT + 0.06 - 0.156, TOP + 0.068);
const TILT = -8 * RAD;
const ELBOW = new THREE.Vector3(0.27, -0.72, 0.8);
const FOREARM = 0;
const HAND = 1;
const PALM = [0, 0, 2, 3, 4, 5];
const FIRST = [0, 6, 9, 12, 15, 18]; // bones, in the order of hand-base.npz
const LOW = [[], [-32, -42, -12], [-20, -30, 6], [-16, -30, 6], [-18, -30, 6], [-24, -30, 6]];
const HIGH = [[], [46, 34, 62], [20, 78, 88], [16, 78, 88], [18, 78, 88], [26, 78, 88]];
const EASY = [[], [6, -8, 12], [0, 18, 34], [0, 22, 36], [0, 22, 36], [2, 18, 34]];
const soft = (x: number, a: number, b: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const within = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));
const m0 = new THREE.Matrix4();
const m1 = new THREE.Matrix4();
const q0 = new THREE.Quaternion();
const q1 = new THREE.Quaternion();
const v0 = new THREE.Vector3();
const v1 = new THREE.Vector3();
const Z = new THREE.Vector3(0, 0, 1);
const Y = new THREE.Vector3(0, 1, 0);

let rig: Promise<Rig> | null = null;
export const load = () =>
  (rig ??= fetch(handUrl)
    .then(r => {
      if (!r.ok) throw new Error(`${r.status}`);
      return r.arrayBuffer();
    })
    .then(b => {
      const all = new Uint8Array(b);
      const end = all.indexOf(10);
      const head = JSON.parse(new TextDecoder().decode(all.subarray(0, end)));
      let at = end + 1;
      const parts: Part[] = [];
      for (const { material, points: n, corners } of head.parts) {
        const p = Float32Array.from(new Int16Array(b, at, n * 3), v => v / 5e4);
        at += n * 6 + ((n * 6) % 4);
        const q = new Int8Array(b, at, n * 4);
        const normal = new Float32Array(n * 3);
        for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) normal[i * 3 + k] = q[i * 4 + k] / 127;
        at += n * 4;
        const uv = new Float32Array(b.slice(at, (at += n * 8)));
        for (let i = 1; i < uv.length; i += 2) uv[i] = 1 - uv[i];
        const bone = new Uint8Array(b, at, n * 4);
        at += n * 4;
        const weight = Float32Array.from(new Uint8Array(b, at, n * 4), v => v / 255);
        at += n * 4;
        const index = new Uint16Array(b.slice(at, at + corners * 2));
        at += corners * 2 + ((corners * 2) % 4);
        parts.push({ material, at: p, normal, uv, bone, weight, index });
      }
      return { joints: head.joints, frames: head.frames, parts };
    })
    .catch(e => {
      rig = null;
      throw e;
    }));

/** Turns around an axis through a point. */
const about = (to: THREE.Matrix4, p: V3, turn: THREE.Quaternion) => {
  v0.set(p[0], p[1], p[2]);
  to.makeRotationFromQuaternion(turn);
  v1.copy(v0).applyQuaternion(turn);
  return to.setPosition(v0.x - v1.x, v0.y - v1.y, v0.z - v1.z);
};

/** One hand. Everything in here is a right hand: for the left one, x is turned around on the way in and on the way out. */
export class Hand {
  readonly meshes: THREE.Mesh[] = [];
  readonly wrist = new THREE.Vector3();
  private elbow = new THREE.Vector3();
  private bones = Array.from({ length: 21 }, () => new THREE.Matrix4());
  private real = new Float32Array(21 * 4);
  private dual = new Float32Array(21 * 4);
  private joint = EASY.map(e => [...e]);
  private tips = Array.from({ length: 6 }, () => new THREE.Vector3());
  private started = false;
  private hit = 0;
  private curl: THREE.Vector3[];
  private bent: { part: Part; at: THREE.BufferAttribute; normal: THREE.BufferAttribute }[] = [];
  private sleeve!: THREE.Mesh;
  private flip: number;

  constructor(
    private rig: Rig,
    side: number,
    root: THREE.Object3D,
    dress: (id: string) => THREE.Material,
  ) {
    this.flip = side ? 1 : -1;
    this.curl = [new THREE.Vector3(), ...rig.frames.map(f => new THREE.Vector3(...f[2]))];
    for (const part of rig.parts) {
      const g = new THREE.BufferGeometry();
      const index = side ? part.index : part.index.slice();
      if (!side)
        for (let i = 0; i < index.length; i += 3) {
          const k = index[i];
          index[i] = index[i + 1];
          index[i + 1] = k;
        }
      const at = new THREE.BufferAttribute(new Float32Array(part.at.length), 3);
      const normal = new THREE.BufferAttribute(new Float32Array(part.at.length), 3);
      g.setAttribute('position', at);
      g.setAttribute('normal', normal);
      g.setAttribute('uv', new THREE.BufferAttribute(part.uv, 2));
      g.setIndex(new THREE.BufferAttribute(index, 1));
      const m = new THREE.Mesh(g, dress(part.material));
      m.frustumCulled = false;
      m.name = `playing-${side ? 'right' : 'left'}-${part.material}`;
      this.meshes.push(m);
      root.add(m);
      if (part.material.startsWith('knit')) {
        // it follows one bone, so the graphics card can move it as a whole
        const f = this.flip;
        for (let i = 0; i < part.at.length; i += 3) {
          at.array[i] = part.at[i] * f;
          at.array[i + 1] = part.at[i + 2];
          at.array[i + 2] = -part.at[i + 1];
          normal.array[i] = part.normal[i] * f;
          normal.array[i + 1] = part.normal[i + 2];
          normal.array[i + 2] = -part.normal[i + 1];
        }
        this.sleeve = m;
        m.matrixAutoUpdate = false;
        tag(m, !side);
      } else {
        at.setUsage(THREE.DynamicDrawUsage);
        normal.setUsage(THREE.DynamicDrawUsage);
        this.bent.push({ part, at, normal });
      }
    }
  }

  /** Where the hand is at a time: it leaves as late as it can and is there a little early. */
  private along(way: Way, t: number) {
    let i = 0;
    let j = way.length;
    while (i < j) {
      const k = (i + j) >> 1;
      if (way[k][0] <= t) i = k + 1;
      else j = k;
    }
    const b = way[Math.min(i, way.length - 1)];
    const a = way[Math.max(0, i - 1)];
    const gap = b[0] - a[0];
    const far = Math.abs(b[1] - a[1]);
    if (gap <= 0) return { x: b[1], black: b[2], lift: 0 };
    const last = Math.min(gap * 0.85, 0.1 + far);
    const k = soft(t, b[0] - last, b[0] - Math.min(0.045, gap * 0.2));
    return {
      x: a[1] + (b[1] - a[1]) * k,
      black: a[2] + (b[2] - a[2]) * k,
      lift: Math.sin(Math.PI * k) * Math.min(0.045, Math.max(0, far - 0.035) * 0.28),
    };
  }

  /** There: from 0, in the lap, to 1, at the keys. */
  play(dt: number, t: number, way: Way, notes: Press[], from: number, there: number, calm: boolean) {
    const f = this.flip;
    const now = this.along(way, t);
    const x = now.x * f;
    const goal = v0
      .set(
        x + WRIST.x,
        WRIST.y + 0.016 * now.black,
        WRIST.z + now.lift + Math.min(0.014, 0.004 * now.black) - this.hit * 0.003,
      )
      .clone();
    if (!calm) goal.z += Math.sin(t * 1.1 + f) * 0.0012;
    goal.x += (1 - there) * 0.04;
    goal.y -= (1 - there) * 0.2;
    goal.z -= (1 - there) ** 2 * 0.2;
    this.wrist.copy(goal);
    this.elbow.copy(ELBOW).setX(within(ELBOW.x + (x - 0.2) * 0.45, 0.12, 0.62));
    const to = v1.copy(this.elbow).sub(goal).normalize();
    const yaw = Math.atan2(to.x, -to.y);
    const B = this.bones;
    const J = this.rig.joints;
    const slant = yaw * 0.45;
    const side = -WRIST.x;
    const ahead = FRONT + 0.06 - WRIST.y;
    goal.x += side - side * Math.cos(slant) + ahead * Math.sin(slant);
    goal.y += ahead - ahead * Math.cos(slant) - side * Math.sin(slant);
    this.wrist.copy(goal); // turned around the middle fingertip
    q0.setFromAxisAngle(Z, slant).multiply(q1.setFromAxisAngle(v0.set(1, 0, 0), TILT));
    const hand = B[HAND].makeRotationFromQuaternion(q0).setPosition(goal);
    v0.set(...J[FOREARM][0]).normalize();
    q1.setFromUnitVectors(v0, to);
    B[FOREARM].makeRotationFromQuaternion(q1).setPosition(goal);
    for (let i = 2; i < 6; i++) B[PALM[i]].copy(hand);

    // What each finger does now: on its way to a key, on it, or waiting over the keys
    const back = m1.copy(hand).invert().clone();
    const want = Array.from({ length: 6 }, () => ({ w: 0, d: 0, n: null as Press | null }));
    let hit = 0;
    for (let i = from; i < notes.length; i++) {
      const n = notes[i];
      if (n.t > t + 0.2) break;
      if (!n.finger || n.up < t - 0.15) continue;
      const w = soft(t, n.t - 0.16, n.t - 0.05) * (1 - soft(t, n.up, n.up + 0.13));
      const d = down(n, t);
      if (w > want[n.finger].w) want[n.finger] = { w, d, n };
      hit = Math.max(hit, d * (1 - soft(t, n.t, n.t + 0.25)));
    }
    this.hit += (hit - this.hit) * Math.min(1, dt * 18);
    for (let i = 1; i < 6; i++) {
      const { w, d, n } = want[i];
      const open = x + ALONG[i];
      const y = FRONT + DEEP[i] + 0.016 * now.black;
      const under = keyAt(open * f, y);
      const tip = v0.set(open, y, TOP + PAD + HOVER + (under ? 0.0118 : 0) + now.lift);
      if (n) {
        const k = n.key;
        v1.set(
          k.x * f + (k.black ? 0 : within(open - k.x * f, -0.005, 0.005)),
          i === 1
            ? FRONT + (k.black ? 0.058 : 0.012)
            : k.black
              ? Math.max(FRONT + 0.068, Math.min(y, FRONT + 0.1))
              : Math.min(y, k.tight ? FRONT + 0.043 : FRONT + 0.09),
          TOP + PAD + (k.black ? 0.0118 : 0) + HOVER * 1.3 * (1 - soft(t, n.t - 0.05, n.t)) - DIP * d,
        );
        tip.lerp(v1, w);
      }
      tip.x += (1 - there) * 0.04;
      tip.y -= (1 - there) * 0.2;
      tip.z -= (1 - there) ** 2 * 0.2;
      if (!this.started) this.tips[i].copy(tip);
      else this.tips[i].lerp(tip, 1 - Math.exp(-dt * (n && w > 0.6 ? 60 : 22)));
      this.reach(i, v1.copy(this.tips[i]).applyMatrix4(back), hand);
    }
    this.started = true;
    this.skin();
    this.sleeve.matrix.set(...mirrored(B[FOREARM].elements, f));
    this.sleeve.matrixWorldNeedsUpdate = true;
  }
  /** For signs with the hand (sign-hand.ts): the wrist at a place, turned, and every finger bent as told. x to the right, y away, z up. */
  pose(at: THREE.Vector3, turn: THREE.Quaternion, elbow: THREE.Vector3, fingers: readonly (readonly number[])[]) {
    const { bones: B, three } = this;
    const hand = B[HAND].makeRotationFromQuaternion(turn).setPosition(at);
    q1.setFromUnitVectors(v0.set(...this.rig.joints[FOREARM][0]).normalize(), v1.copy(elbow).sub(at).normalize());
    B[FOREARM].makeRotationFromQuaternion(q1).setPosition(at);
    for (let i = 2; i < 6; i++) B[PALM[i]].copy(hand);
    fingers.forEach((a, n) => {
      this.bend(n + 1, a as number[], three, this.here);
      for (let k = 0; k < 3; k++) this.bones[FIRST[n + 1] + k].multiplyMatrices(hand, three[k]);
    });
    this.skin();
    this.sleeve.matrix.set(...mirrored(B[FOREARM].elements, this.flip));
    this.sleeve.matrixWorldNeedsUpdate = true;
  }
  glance(t: number, way: Way) {
    const { x, black, lift } = this.along(way, t);
    this.wrist.set(x * this.flip + WRIST.x, WRIST.y + 0.016 * black, WRIST.z + lift + Math.min(0.014, 0.004 * black));
  }
  rest() {
    this.started = false;
    this.hit = 0;
  }

  /** The three bones of a finger for its joint angles, before the hand itself is placed. Returns the tip. */
  private bend(i: number, a: number[], to: THREE.Matrix4[], tip: THREE.Vector3) {
    const J = this.rig.joints;
    const k = FIRST[i];
    const c = this.curl[i];
    if (i === 1) q0.setFromAxisAngle(Z, a[0] * RAD).multiply(q1.setFromAxisAngle(Y, a[1] * RAD));
    else q0.setFromAxisAngle(Z, -a[0] * RAD).multiply(q1.setFromAxisAngle(c, a[1] * RAD));
    about(to[0], J[k][0], q0);
    to[1].multiplyMatrices(to[0], about(m0, J[k + 1][0], q0.setFromAxisAngle(c, a[2] * RAD)));
    to[2].multiplyMatrices(to[1], about(m0, J[k + 2][0], q0.setFromAxisAngle(c, a[2] * (i === 1 ? 0.8 : 0.6) * RAD)));
    return tip.set(...J[k + 2][1]).applyMatrix4(to[2]);
  }
  private three = [new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()];
  private here = new THREE.Vector3();
  private there = new THREE.Vector3();
  /** Finds the angles that bring a fingertip to a place. A few steps are enough, since it was close by a moment ago. */
  private reach(i: number, goal: THREE.Vector3, hand: THREE.Matrix4) {
    const a = this.joint[i];
    const lo = LOW[i];
    const hi = HIGH[i];
    const g = goal.clone();
    const { three, here, there } = this;
    for (let turn = 0; turn < (this.started ? 4 : 24); turn++) {
      this.bend(i, a, three, here);
      const e = [g.x - here.x, g.y - here.y, g.z - here.z];
      if (Math.hypot(...e) < 0.0004) break;
      const jac: number[][] = [];
      for (let k = 0; k < 3; k++) {
        a[k] += 0.5;
        this.bend(i, a, three, there);
        a[k] -= 0.5;
        jac.push([(there.x - here.x) * 2, (there.y - here.y) * 2, (there.z - here.z) * 2]);
      }
      // Damped least squares, drawn a little toward an easy bend where several would do
      const A = [0, 1, 2].map(r =>
        [0, 1, 2].map(
          c => jac[r][0] * jac[c][0] + jac[r][1] * jac[c][1] + jac[r][2] * jac[c][2] + (r === c ? 1.2e-8 : 0),
        ),
      );
      const b = [0, 1, 2].map(
        r => jac[r][0] * e[0] + jac[r][1] * e[1] + jac[r][2] * e[2] + 2e-10 * (EASY[i][r] - a[r]),
      );
      const s = solve(A, b);
      // A joint at its end leaves the rest of the way to the others
      const stuck = [0, 1, 2].filter(k => (a[k] <= lo[k] && s[k] < 0) || (a[k] >= hi[k] && s[k] > 0));
      if (stuck.length) {
        for (const k of stuck) {
          for (let c = 0; c < 3; c++) A[k][c] = A[c][k] = 0;
          A[k][k] = 1;
          b[k] = 0;
        }
        s.splice(0, 3, ...solve(A, b));
      }
      for (let k = 0; k < 3; k++) a[k] = within(a[k] + within(s[k], -25, 25), lo[k], hi[k]);
    }
    // What is still missing comes from the palm, which spreads a little
    this.bend(i, a, three, here);
    there.copy(g).sub(here);
    const far = there.length();
    const most = i === 1 ? 0.013 : i === 5 ? 0.009 : 0.004;
    if (far > most) there.multiplyScalar(most / far);
    for (let k = 0; k < 3; k++) {
      const e = three[k].elements;
      e[12] += there.x;
      e[13] += there.y;
      e[14] += there.z;
      this.bones[FIRST[i] + k].multiplyMatrices(hand, three[k]);
    }
  }

  /** Dual quaternions, which do not pinch joints like plain blending does (the same as skin() in handpose.py). */
  private skin() {
    const { real: R, dual: D, flip } = this;
    q1.setFromRotationMatrix(this.bones[HAND]).normalize();
    for (let i = 0; i < 21; i++) {
      const e = this.bones[i].elements;
      q0.setFromRotationMatrix(this.bones[i]).normalize();
      if (q0.dot(q1) < 0) q0.set(-q0.x, -q0.y, -q0.z, -q0.w);
      const { x, y, z, w } = q0;
      const a = e[12];
      const b = e[13];
      const c = e[14];
      const o = i * 4;
      R[o] = x;
      R[o + 1] = y;
      R[o + 2] = z;
      R[o + 3] = w;
      D[o] = 0.5 * (a * w + b * z - c * y);
      D[o + 1] = 0.5 * (b * w + c * x - a * z);
      D[o + 2] = 0.5 * (c * w + a * y - b * x);
      D[o + 3] = -0.5 * (a * x + b * y + c * z);
    }
    for (const { part: p, at, normal } of this.bent) {
      const P = at.array as Float32Array;
      const N = normal.array as Float32Array;
      const { at: q, normal: n, bone, weight } = p;
      for (let i = 0, k = 0; i < q.length; i += 3, k += 4) {
        let x = 0;
        let y = 0;
        let z = 0;
        let w = 0;
        let a = 0;
        let b = 0;
        let c = 0;
        let d = 0;
        for (let j = k; j < k + 4; j++) {
          const s = weight[j];
          if (!s) break;
          const o = bone[j] * 4;
          x += s * R[o];
          y += s * R[o + 1];
          z += s * R[o + 2];
          w += s * R[o + 3];
          a += s * D[o];
          b += s * D[o + 1];
          c += s * D[o + 2];
          d += s * D[o + 3];
        }
        const l = 1 / (x * x + y * y + z * z + w * w);
        const X = q[i];
        const Yy = q[i + 1];
        const Zz = q[i + 2];
        const u = n[i];
        const v = n[i + 1];
        const t = n[i + 2];
        const r00 = 1 - 2 * l * (y * y + z * z);
        const r01 = 2 * l * (x * y - z * w);
        const r02 = 2 * l * (x * z + y * w);
        const r10 = 2 * l * (x * y + z * w);
        const r11 = 1 - 2 * l * (x * x + z * z);
        const r12 = 2 * l * (y * z - x * w);
        const r20 = 2 * l * (x * z - y * w);
        const r21 = 2 * l * (y * z + x * w);
        const r22 = 1 - 2 * l * (x * x + y * y);
        P[i] = (r00 * X + r01 * Yy + r02 * Zz + 2 * l * (w * a - d * x - b * z + c * y)) * flip;
        P[i + 1] = r20 * X + r21 * Yy + r22 * Zz + 2 * l * (w * c - d * z - a * y + b * x);
        P[i + 2] = -(r10 * X + r11 * Yy + r12 * Zz + 2 * l * (w * b - d * y - c * x + a * z));
        N[i] = (r00 * u + r01 * v + r02 * t) * flip;
        N[i + 1] = r20 * u + r21 * v + r22 * t;
        N[i + 2] = -(r10 * u + r11 * v + r12 * t);
      }
      at.needsUpdate = normal.needsUpdate = true;
    }
  }
  /** Where a fingertip is, in the piano's axes. For tests. */
  tip(i: number) {
    v0.set(...this.rig.joints[FIRST[i] + 2][1]).applyMatrix4(this.bones[FIRST[i] + 2]);
    return [v0.x * this.flip, v0.y, v0.z];
  }
  /** How far the tips are from where they should be, for tests. */
  misses(t: number, notes: Press[]) {
    const out: number[] = [];
    for (const n of notes)
      if (n.finger && t > n.t + 0.03 && t < n.up - 0.03) {
        v0.set(...this.rig.joints[FIRST[n.finger] + 2][1]).applyMatrix4(this.bones[FIRST[n.finger] + 2]);
        out.push(Math.abs(v0.x - n.key.x * this.flip));
      }
    return out;
  }
}

/** A movement in the piano's axes, for shapes that are already in those of three.js: x, z, -y, and x turned around for the left hand. In rows. */
function mirrored(
  e: ArrayLike<number>,
  f: number,
): [
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
  number,
] {
  return [
    e[0],
    e[8] * f,
    -e[4] * f,
    e[12] * f,
    e[2] * f,
    e[10],
    -e[6],
    e[14],
    -e[1] * f,
    -e[9],
    e[5],
    -e[13],
    0,
    0,
    0,
    1,
  ];
}
function solve(A: number[][], b: number[]) {
  const [[a, d, g], [e, h, k], [l, m, n]] = A;
  const D = a * (h * n - k * m) - d * (e * n - k * l) + g * (e * m - h * l) || 1e-30;
  return [
    (b[0] * (h * n - k * m) - d * (b[1] * n - k * b[2]) + g * (b[1] * m - h * b[2])) / D,
    (a * (b[1] * n - k * b[2]) - b[0] * (e * n - k * l) + g * (e * b[2] - b[1] * l)) / D,
    (a * (h * b[2] - b[1] * m) - d * (e * b[2] - b[1] * l) + b[0] * (e * m - h * l)) / D,
  ];
}
/** How far down a key is at a time, from 0 to 1. */
export const down = (n: Press, t: number) => soft(t, n.t - 0.035, n.t + 0.02) * (1 - soft(t, n.up, n.up + 0.09));

export class Pianist {
  readonly root = new THREE.Group();
  private hands!: Hand[];
  static async make(dress: (id: string) => Promise<THREE.Material>) {
    const rig = await load();
    const p = new Pianist();
    const of = new Map(await Promise.all(rig.parts.map(async q => [q.material, await dress(q.material)] as const)));
    p.root.name = 'pianist';
    p.root.visible = false;
    p.hands = [0, 1].map(side => new Hand(rig, side, p.root, id => of.get(id)!));
    return p;
  }
  get meshes() {
    return this.hands.flatMap(h => h.meshes);
  }
  play(dt: number, t: number, ways: Way[], notes: Press[][], from: number[], there: number, calm: boolean) {
    this.root.visible = there > 0;
    if (there > 0) this.hands.forEach((h, i) => h.play(dt, t, ways[i], notes[i], from[i], there, calm));
    else for (const h of this.hands) h.rest();
  }
  /** Where the wrists are, in the piano's axes, left and right. */
  wrist(side: number, to: THREE.Vector3) {
    const { x, y, z } = this.hands[side].wrist;
    return to.set(side ? x : -x, y, z);
  }
  /** Moves the wrists only, for a player whose own hands are seen. */
  glance(t: number, ways: Way[]) {
    this.hands.forEach((h, i) => h.glance(t, ways[i]));
  }
  misses(t: number, notes: Press[][]) {
    return this.hands.flatMap((h, i) => h.misses(t, notes[i]));
  }
}
