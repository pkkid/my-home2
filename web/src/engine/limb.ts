// The arms of the people in one piece, from the fingertips to the shoulder (assets/people/arm). Others see the same arm that the visitor sees as their own.
// A bone moves its points the plain way, which pinches joints. For every grip and for a bent elbow the file has the right shape as an offset, which is mixed in here.
import * as THREE from 'three/webgpu';

export type Side = 'l' | 'r';
/** Something a hand holds on to. kind: which grip. frame: the axes of the thing itself, in the world. For a left hand the thing is the mirrored one. */
export interface Hold {
  kind: string;
  frame: THREE.Matrix4;
  /** The hand may go around its bar, to where the arm comes from. */
  free?: boolean;
}
interface Offset {
  move: Int16Array;
  normal: Int8Array;
}
/** elbow: which way the lower arm goes from the wrist while the hand holds on at ease, in the axes of the hand. */
interface Grip extends Offset {
  hand: number[];
  fingers: number[];
  elbow: number[];
}
type Place = [number, number, string];
const KINDS: Record<string, any> = {
  '<u2': Uint16Array,
  '<i2': Int16Array,
  '|i1': Int8Array,
  i1: Int8Array,
  '|u1': Uint8Array,
  u1: Uint8Array,
};
const DIGITS = ['thumb', 'index', 'middle', 'ring', 'little'];
const FORE = 2;
const HAND = 6;
const FINGERS = 7; // FORE: the first of the four bones that share the turn of the hand
const { clamp } = THREE.MathUtils;
const Y = new THREE.Vector3(0, 1, 0);
const MIRROR = new THREE.Matrix4().makeScale(-1, 1, 1);
const q0 = new THREE.Quaternion();
const q1 = new THREE.Quaternion();
const v0 = new THREE.Vector3();
const v1 = new THREE.Vector3();
const m0 = new THREE.Matrix4();

/** The arm of one person as it was packed. */
export class ArmShape {
  readonly tone: string;
  readonly step: number;
  readonly bent: number;
  readonly bones: string[];
  readonly points: number;
  readonly grips = new Map<string, Grip>();
  readonly elbow: Offset;
  private head: any;
  private from: number;
  /** The points that a grip moves. */
  readonly part: Uint16Array;
  constructor(private data: ArrayBuffer) {
    const n = new DataView(data).getUint32(0, true);
    const h = (this.head = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, n))));
    this.from = 4 + n;
    this.tone = h.tone;
    this.step = h.step;
    this.bent = (h.bent * Math.PI) / 180;
    this.bones = h.bones;
    this.points = h.points;
    for (const [kind, g] of Object.entries(h.grips) as [string, any][])
      this.grips.set(kind, {
        hand: g.hand,
        fingers: g.fingers,
        elbow: g.elbow,
        move: this.at(g.move),
        normal: this.at(g.normal),
      });
    this.part = this.get('part');
    this.elbow = { move: this.at(h.elbow.move), normal: this.at(h.elbow.normal) };
  }
  private at([from, size, kind]: Place) {
    return new KINDS[kind](this.data, this.from + from, size);
  }
  get(name: string): any {
    return this.at(this.head[name]);
  }

  /** Where the hand is around a thing, and which way it is turned: y to the fingers, z out of its back. */
  hand(hold: Hold, side: Side, at: THREE.Vector3, turn: THREE.Quaternion) {
    const h = this.grips.get(hold.kind)!.hand;
    m0.set(h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], h[8], h[9], h[10], h[11], 0, 0, 0, 1);
    if (side === 'l') m0.premultiply(MIRROR).multiply(MIRROR);
    m0.premultiply(hold.frame).decompose(at, turn, v0);
  }
  /** Which way an elbow points, for two bones between a shoulder and a hand: where the hand at ease wants it, but it also hangs down. axis: from one end to the other. */
  pole(kind: string, side: Side, turn: THREE.Quaternion, axis: THREE.Vector3, out: THREE.Vector3) {
    const e = this.grips.get(kind)!.elbow;
    out.set(side === 'l' ? -e[0] : e[0], e[1], e[2]).applyQuaternion(turn);
    out.y -= 0.6;
    return out.addScaledVector(axis, -out.dot(axis)).normalize();
  }
  /** Which way the lower arm goes from a hand that holds on at ease, in the axes of the thing. */
  easy(kind: string, side: Side, out = new THREE.Vector3()) {
    const { hand: h, elbow: e } = this.grips.get(kind)!;
    out.set(
      h[0] * e[0] + h[1] * e[1] + h[2] * e[2],
      h[4] * e[0] + h[5] * e[1] + h[6] * e[2],
      h[8] * e[0] + h[9] * e[1] + h[10] * e[2],
    );
    if (side === 'l') out.x *= -1;
    return out;
  }
  /** Where a thing is in the right hand that holds it. */
  thing(kind: string) {
    const h = this.grips.get(kind)!.hand;
    return new THREE.Matrix4()
      .set(h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], h[8], h[9], h[10], h[11], 0, 0, 0, 1)
      .invert();
  }
  /** The turn of one finger bone in a grip. */
  finger(kind: string, side: Side, digit: number, joint: number, out: THREE.Quaternion) {
    const f = this.grips.get(kind)!.fingers;
    const i = (digit * 3 + joint) * 4;
    const s = side === 'l' ? -1 : 1;
    return out.set(f[i], f[i + 1] * s, f[i + 2] * s, f[i + 3]);
  }

  /** Clothes were made for thinner arms. They grow by as much as the arm below them did. at: the shoulder, elbow, and wrist of the right side. */
  grow(g: THREE.BufferGeometry, mine: (i: number, side: Side) => number) {
    if (g.userData.grown) return;
    g.userData.grown = true;
    const p = g.getAttribute('position') as THREE.BufferAttribute;
    const old = this.get('drawn') as Int16Array;
    const by = this.get('grown') as Int16Array;
    const { step } = this;
    const cell = 0.02 / step;
    const boxes = new Map<number, number[]>();
    const key = (x: number, y: number, z: number) =>
      (Math.floor(x) + 512) * 1048576 + (Math.floor(y) + 512) * 1024 + Math.floor(z) + 512;
    for (let i = 0; i < old.length; i += 3) {
      const k = key(old[i] / cell, old[i + 1] / cell, old[i + 2] / cell);
      (boxes.get(k) ?? boxes.set(k, []).get(k)!).push(i);
    }
    for (let i = 0; i < p.count; i++)
      for (const side of ['l', 'r'] as const) {
        const share = mine(i, side);
        if (share < 0.02) continue;
        const s = side === 'l' ? -1 : 1;
        const x = (p.getX(i) * s) / step;
        const y = p.getY(i) / step;
        const z = p.getZ(i) / step;
        let sum = 0;
        const d = [0, 0, 0];
        for (let r = 1; r < 4 && !sum; r++)
          for (let a = -r; a <= r; a++)
            for (let b = -r; b <= r; b++)
              for (let c = -r; c <= r; c++)
                for (const j of boxes.get(key(x / cell + a, y / cell + b, z / cell + c)) ?? []) {
                  const far = ((old[j] - x) ** 2 + (old[j + 1] - y) ** 2 + (old[j + 2] - z) ** 2) * step * step;
                  const w = 1 / (far + 1e-5) ** 2;
                  sum += w;
                  d[0] += by[j] * w;
                  d[1] += by[j + 1] * w;
                  d[2] += by[j + 2] * w;
                }
        if (!sum) continue;
        const k = (step / sum) * Math.min(1, share * 1.4);
        p.setXYZ(i, p.getX(i) + d[0] * k * s, p.getY(i) + d[1] * k, p.getZ(i) + d[2] * k);
      }
    p.needsUpdate = true;
  }
}

/** One arm that can be seen. Its bones are set from outside, in whatever space it is drawn in. */
export class Limb {
  readonly skin: THREE.SkinnedMesh;
  readonly nails: THREE.SkinnedMesh;
  readonly bones: THREE.Bone[];
  private readonly rests: THREE.Quaternion;
  private readonly straight: THREE.Quaternion;
  private readonly shares = new Map<string, number>();
  private bend = 0;
  private stale = false;
  private readonly rest: { position: Float32Array; normal: Float32Array };
  private readonly along: Int16Array;

  /** inverse: the skeleton of the person at rest, by name. */
  constructor(
    readonly shape: ArmShape,
    readonly side: Side,
    skin: THREE.Material,
    nails: THREE.Material,
    inverse: (bone: string) => THREE.Matrix4,
  ) {
    const s = side === 'l' ? -1 : 1;
    const { step } = shape;
    const flip = (a: ArrayLike<number>, k: number) => {
      const o = new Float32Array(a.length);
      for (let i = 0; i < a.length; i += 3) {
        o[i] = a[i] * k * s;
        o[i + 1] = a[i + 1] * k;
        o[i + 2] = a[i + 2] * k;
      }
      return o;
    };
    const wind = (a: Uint16Array) => {
      const o = a.slice();
      if (s < 0)
        for (let i = 0; i < o.length; i += 3) {
          const t = o[i];
          o[i] = o[i + 1];
          o[i + 1] = t;
        }
      return o;
    };
    const from = shape.bones.map(b => inverse(`${b.startsWith('fore') ? 'fore' : b}_${side}`));
    this.bones = from.map((_, i) => {
      const b = new THREE.Bone();
      b.name = `${shape.bones[i]}_${side}`;
      b.matrixAutoUpdate = b.matrixWorldAutoUpdate = false;
      return b;
    });
    const skeleton = new THREE.Skeleton(
      this.bones,
      from.map(m => m.clone()),
    );
    this.rest = { position: flip(shape.get('position'), step), normal: flip(shape.get('normal'), 1 / 127) };
    this.along = shape.get('along');
    const turn = (i: number) =>
      new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().extractRotation(from[i].clone().invert()));
    this.rests = turn(FORE).invert().multiply(turn(HAND));
    this.straight = turn(0).invert().multiply(turn(FORE));
    const make = (
      position: Float32Array,
      normal: Float32Array,
      uv: Uint16Array,
      index: Uint16Array,
      bone: Uint8Array,
      share: Uint8Array,
      m: THREE.Material,
      name: string,
    ) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(position, 3).setUsage(THREE.DynamicDrawUsage));
      g.setAttribute('normal', new THREE.BufferAttribute(normal, 3).setUsage(THREE.DynamicDrawUsage));
      g.setAttribute('uv', new THREE.BufferAttribute(uv, 2, true));
      g.setAttribute('skinIndex', new THREE.BufferAttribute(bone, 4));
      g.setAttribute('skinWeight', new THREE.BufferAttribute(share, 4, true));
      g.setAttribute(
        'color',
        new THREE.BufferAttribute(
          new Float32Array((position.length / 3) * 4).map((_, i) => (i % 4 === 3 ? 1 : 0)),
          4,
        ),
      );
      g.setIndex(new THREE.BufferAttribute(index, 1));
      const o = new THREE.SkinnedMesh(g, m);
      o.name = name;
      o.bindMode = THREE.DetachedBindMode;
      o.bind(skeleton, new THREE.Matrix4());
      o.frustumCulled = false;
      o.receiveShadow = true;
      o.userData.lively = true;
      g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 9);
      o.boundingSphere = g.boundingSphere;
      return o;
    };
    this.skin = make(
      this.rest.position.slice(),
      this.rest.normal.slice(),
      shape.get('uv'),
      wind(shape.get('index')),
      shape.get('bone').slice(),
      shape.get('share').slice(),
      skin,
      `limb-${side}`,
    );
    const one = shape.get('nail_bone') as Uint8Array;
    const bone = new Uint8Array(one.length * 4);
    const share = new Uint8Array(one.length * 4);
    one.forEach((b, i) => {
      bone[i * 4] = b;
      share[i * 4] = 255;
    });
    this.nails = make(
      flip(shape.get('nail_position'), step),
      flip(shape.get('nail_normal'), 1 / 127),
      shape.get('nail_uv'),
      wind(shape.get('nail_index')),
      bone,
      share,
      nails,
      `limb-nails-${side}`,
    );
  }

  private uncut: Float32Array | null = null;
  /** Under a sleeve the skin is thinner than it is, from 1 cm inside its edge. Skin and cloth do not turn quite alike when the wrist bends or twists far, and skin would come through the cuff. */
  private thin(hem: number) {
    const { along, rest } = this;
    const p = rest.position;
    const was = (this.uncut ??= p.slice());
    const sums = new Map<number, number[]>();
    const slot = (i: number) => Math.round(along[i] / 40);
    p.set(was);
    if (hem < 1.2) {
      this.stale = true;
      return;
    }
    for (let i = 0; i < along.length; i++) {
      if (along[i] > 2000) continue;
      const c = sums.get(slot(i)) ?? sums.set(slot(i), [0, 0, 0, 0]).get(slot(i))!;
      for (let k = 0; k < 3; k++) c[k] += was[i * 3 + k];
      c[3]++;
    }
    for (let i = 0; i < along.length; i++) {
      const k = 0.26 * (1 - THREE.MathUtils.smoothstep(along[i] / 1000, hem - 0.1, hem - 0.03));
      const low = Math.floor(along[i] / 40);
      const f = along[i] / 40 - low;
      const a = sums.get(low);
      const b = sums.get(low + 1) ?? a;
      if (!a || !b || k < 0.004) continue;
      for (let j = 0; j < 3; j++) p[i * 3 + j] += ((a[j] / a[3]) * (1 - f) + (b[j] / b[3]) * f - was[i * 3 + j]) * k;
    }
    this.stale = true;
  }
  get meshes() {
    return [this.skin, this.nails];
  }
  /** Skin that lies deep in a sleeve is not drawn, in a long one only its last 3 cm are, and just inside its edge it is darker. hem: where the sleeve ends, 0 at the shoulder, 1 at the elbow, 2 at the wrist. */
  cover(hem: number) {
    const { along } = this;
    const index = this.skin.geometry.index!;
    const long = hem > 1.6;
    const until = (hem - (long ? 0.11 : 0.36)) * 1000;
    this.thin(hem);
    let n = 0;
    for (; n < index.count; n += 3)
      if (Math.min(along[index.getX(n)], along[index.getX(n + 1)], along[index.getX(n + 2)]) < until) break;
    this.skin.geometry.setDrawRange(0, n);

    const c = this.skin.geometry.getAttribute('color') as THREE.BufferAttribute;
    for (let i = 0; i < c.count; i++)
      c.setW(i, 0.35 + 0.65 * THREE.MathUtils.smoothstep(along[i] / 1000, hem - (long ? 0.11 : 0.3), hem - 0.02));
    c.needsUpdate = true;
  }
  /** Mixes the shape of a grip in, from 0 to 1. The others make way. */
  hold(kind: string | null, k = 1) {
    for (const [n] of this.shape.grips) {
      const w = n === kind ? k : 0;
      if (Math.abs((this.shares.get(n) ?? 0) - w) > 0.004 || (w === 0 && this.shares.get(n))) {
        this.shares.set(n, w);
        this.stale = true;
      }
    }
  }

  /** How thick the arm is without the hand. Close to the eyes a real one looks too thick, so games make it thinner there. */
  slim = 1;
  /** Puts the bones where they belong. at gives place and turn of a bone of the person; to is applied to all of them at the end. */
  follow(at: (bone: string, p: THREE.Vector3, q: THREE.Quaternion) => void, to?: THREE.Matrix4) {
    const { bones, side } = this;
    const set = (i: number, p: THREE.Vector3, q: THREE.Quaternion) => {
      const thin = i < HAND ? 1 - (1 - this.slim) * (i < FORE ? 1 : [1, 1, 0.75, 0.35][i - FORE]) : 1;
      const m = bones[i].matrixWorld.compose(p, q, v0.set(thin, 1, thin));
      if (to) m.premultiply(to);
    };
    const p = v1;
    const q = new THREE.Quaternion();
    at(`arm_${side}`, p, q);
    set(0, p, q);
    const upper = q.clone();
    at(`armtwist_${side}`, p, q);
    set(1, p, q);
    at(`hand_${side}`, p, q);
    set(HAND, p, q);
    const hand = q.clone();
    at(`fore_${side}`, p, q);
    const fore = q.clone();
    // How far the hand is turned around the lower arm, compared with a hanging one. Radius and ulna share that, a little more with every step toward the wrist.
    const twist = turned(fore, hand, this.rests);
    for (let k = 0; k < 4; k++) set(FORE + k, p, q.copy(fore).multiply(q0.setFromAxisAngle(Y, (twist * k) / 3)));
    for (let i = FINGERS; i < bones.length; i++) {
      at(bones[i].name, p, q);
      set(i, p, q);
    }
    const bend = clamp(
      (v0.copy(Y).applyQuaternion(upper).angleTo(v1.copy(Y).applyQuaternion(fore)) -
        v0.copy(Y).angleTo(v1.copy(Y).applyQuaternion(this.straight))) /
        this.shape.bent,
      0,
      1.25,
    );
    if (Math.abs(bend - this.bend) > 0.012) {
      this.bend = bend;
      this.stale = true;
    }
    if (this.stale) this.reshape();
  }
  private reshape() {
    this.stale = false;
    const { rest, shape, bend } = this;
    const s = this.side === 'l' ? -1 : 1;
    const g = this.skin.geometry;
    const p = g.getAttribute('position') as THREE.BufferAttribute;
    const n = g.getAttribute('normal') as THREE.BufferAttribute;
    const P = p.array as Float32Array;
    const N = n.array as Float32Array;
    P.set(rest.position);
    N.set(rest.normal);
    const add = (o: Offset, w: number) => {
      if (w < 0.004) return;
      const a = w * shape.step;
      const b = w / 127;
      for (let i = 0; i < P.length; i += 3) {
        P[i] += o.move[i] * a * s;
        P[i + 1] += o.move[i + 1] * a;
        P[i + 2] += o.move[i + 2] * a;
        N[i] += o.normal[i] * b * s - rest.normal[i] * w;
        N[i + 1] += o.normal[i + 1] * b - rest.normal[i + 1] * w;
        N[i + 2] += o.normal[i + 2] * b - rest.normal[i + 2] * w;
      }
    };
    const some = (o: Offset, w: number) => {
      if (w < 0.004) return;
      const a = w * shape.step;
      const b = w / 127;
      const { part } = shape;
      for (let k = 0, j = 0; k < part.length; k++, j += 3) {
        const i = part[k] * 3;
        P[i] += o.move[j] * a * s;
        P[i + 1] += o.move[j + 1] * a;
        P[i + 2] += o.move[j + 2] * a;
        N[i] += o.normal[j] * b * s - rest.normal[i] * w;
        N[i + 1] += o.normal[j + 1] * b - rest.normal[i + 1] * w;
        N[i + 2] += o.normal[j + 2] * b - rest.normal[i + 2] * w;
      }
    };
    add(shape.elbow, bend);
    for (const [kind, w] of this.shares) some(shape.grips.get(kind)!, w);
    p.needsUpdate = n.needsUpdate = true;
  }
  drop() {
    for (const m of this.meshes) {
      m.removeFromParent();
      m.geometry.dispose();
    }
    this.skin.skeleton.dispose();
  }
}
/** The angle of a hand around its lower arm. rest: the hand seen from the arm while it hangs. */
export function turned(fore: THREE.Quaternion, hand: THREE.Quaternion, rest: THREE.Quaternion) {
  q1.copy(fore).invert().multiply(hand).multiply(q0.copy(rest).invert());
  const a = 2 * Math.atan2(q1.y, q1.w);
  return Math.atan2(Math.sin(a), Math.cos(a));
}
export { DIGITS };

const ARM = /^(arm|armtwist|fore|foretwist|hand|thumb\d|index\d|middle\d|ring\d|little\d)_([lr])$/;
/** How much of a point belongs to an arm, for a shape on the skeleton of the people. */
export function armShare(g: THREE.BufferGeometry, bones: readonly THREE.Bone[]) {
  const J = g.getAttribute('skinIndex');
  const W = g.getAttribute('skinWeight');
  const kind = bones.map(b => ARM.exec(b.name)?.[2] ?? '');
  return (i: number, side: Side) => {
    let n = 0;
    for (let k = 0; k < 4; k++) if (kind[J.getComponent(i, k)] === side) n += W.getComponent(i, k);
    return n;
  };
}
/** Takes the old arms out of the skin of a body. */
export function armless(g: THREE.BufferGeometry, bones: readonly THREE.Bone[]) {
  if (g.userData.armless || !g.index) return;
  g.userData.armless = true;
  const share = armShare(g, bones);
  const i = g.index;
  const keep: number[] = [];
  for (let k = 0; k < i.count; k += 3) {
    const c = [0, 1, 2].map(j => i.getX(k + j));
    if (c.every(v => Math.max(share(v, 'l'), share(v, 'r')) > 0.5)) continue;
    keep.push(...c);
  }
  g.setIndex(keep);
}
/** A bare shoulder. The skin of the body goes on over the start of the arm and down below it a hand's breadth further on, so nobody sees where one ends. */
export function shoulders(
  shape: ArmShape,
  g: THREE.BufferGeometry,
  bones: readonly THREE.Bone[],
  joints: Record<Side, THREE.Vector3[]>,
) {
  if (g.userData.armless || !g.index) return;
  g.userData.armless = true;
  const share = armShare(g, bones);
  const i = g.index;
  const p = g.getAttribute('position') as THREE.BufferAttribute;
  const n = g.getAttribute('normal');
  const keep: number[] = [];
  const low = new Float32Array(p.count);
  const v = new THREE.Vector3();
  shape.grow(g, share);
  for (const side of ['l', 'r'] as const) {
    const [S, E] = joints[side];
    const a = E.clone().sub(S);
    const l = a.lengthSq();
    for (let k = 0; k < p.count; k++) {
      if (share(k, side) < 0.5) continue;
      const t = v.fromBufferAttribute(p, k).sub(S).dot(a) / l;
      low[k] = t;
      const by = 0.0008 - 0.006 * THREE.MathUtils.smoothstep(t, 0.27, 0.42);
      p.setXYZ(k, p.getX(k) + n.getX(k) * by, p.getY(k) + n.getY(k) * by, p.getZ(k) + n.getZ(k) * by);
    }
  }
  for (let k = 0; k < i.count; k += 3) {
    const c = [0, 1, 2].map(j => i.getX(k + j));
    if (c.every(q => low[q] < 0.47)) keep.push(...c);
  }
  p.needsUpdate = true;
  g.setIndex(keep);
}
/** Which points hang together with one that `root` picks. A watch is no part of a shirt. */
function piece(g: THREE.BufferGeometry, root: (i: number) => boolean) {
  const p = g.getAttribute('position');
  const up = Array.from({ length: p.count }, (_, i) => i);
  const top = (i: number) => {
    while (up[i] !== i) i = up[i] = up[up[i]];
    return i;
  };
  const same = new Map<string, number>();
  const index = g.index!;
  for (let i = 0; i < p.count; i++) {
    const k = `${Math.round(p.getX(i) * 2e4)},${Math.round(p.getY(i) * 2e4)},${Math.round(p.getZ(i) * 2e4)}`;
    const o = same.get(k);
    if (o === undefined) same.set(k, i);
    else up[top(i)] = top(o);
  }
  for (let k = 0; k < index.count; k += 3) {
    const a = top(index.getX(k));
    up[top(index.getX(k + 1))] = a;
    up[top(index.getX(k + 2))] = a;
  }
  const good = new Set<number>();
  for (let i = 0; i < p.count; i++) if (root(i)) good.add(top(i));
  return (i: number) => good.has(top(i));
}
/** Where the sleeve of a side ends: 0 at the shoulder, 1 at the elbow, 2 at the wrist. joints: those three places. */
export function hem(g: THREE.BufferGeometry, bones: readonly THREE.Bone[], side: Side, [S, E, H]: THREE.Vector3[]) {
  const share = armShare(g, bones);
  const p = g.getAttribute('position');
  const a = E.clone().sub(S);
  const b = H.clone().sub(E);
  const all: number[] = [];
  const v = new THREE.Vector3();
  const worn = piece(g, i => share(i, side) < 0.1);
  for (let i = 0; i < p.count; i++) {
    if (share(i, side) < 0.6 || !worn(i)) continue;
    v.fromBufferAttribute(p as THREE.BufferAttribute, i);
    const low = v.clone().sub(E).dot(b) / b.lengthSq();
    const up = v.clone().sub(S).dot(a) / a.lengthSq();
    all.push(low > 0 ? 1 + low : Math.min(1, up));
  }
  if (all.length < 40) return -0.6; // no sleeve at all, so the whole arm shows
  all.sort((x, y) => x - y);
  return all[Math.floor(all.length * 0.985)];
}
