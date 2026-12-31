// Grips that are worked out here instead of in assets/people/arm: where the hand is on the thing, and which spots its finger pads touch. The fingers are bent until they get there, for every hand
// size anew. The skin takes its shape from the packed grip that is closest. Everything is told for a right hand. A left one holds the mirrored thing.
import * as THREE from 'three/webgpu';
import type { ArmShape } from './limb';

/** hand: the way the fingers point and the way the back of the hand faces, on the thing. at: where the spot `spot` of the hand is, which is given in its own axes for a hand of an adult. pads: thumb to little finger, where each one touches, or null for as in the grip `like`. */
export interface Touch {
  like: string;
  along: number[];
  back: number[];
  at: number[];
  spot: number[];
  pads: (number[] | null)[];
  /** Which way the lower arm goes, in the axes of the hand: straight on, if nothing else is said. */
  elbow?: number[];
}
/** Where the bones of the right fingers start, each seen from the one before, and the pads at their ends. */
export interface Digits {
  rest: THREE.Vector3[][];
  pad: THREE.Vector3[];
}
const X = new THREE.Vector3(1, 0, 0);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
const GROWN = 0.1055; // GROWN: from the wrist to the middle knuckle of the hand these numbers are for
const v = new THREE.Vector3();
const q0 = new THREE.Quaternion();

/** Finds the pad of every finger: opposite of its nail. inverse: the rest of the right hand's bones. */
export function digits(
  shape: ArmShape,
  rest: (bone: string) => THREE.Vector3,
  inverse: (bone: string) => THREE.Matrix4,
  names: readonly string[],
): Digits {
  const nails = shape.get('nail_position') as Int16Array;
  const on = shape.get('nail_bone') as Uint8Array;
  const skin = shape.get('position') as Int16Array;
  const bone = shape.get('bone') as Uint8Array;
  const share = shape.get('share') as Uint8Array;
  return {
    rest: names.map(d => [1, 2, 3].map(j => rest(`${d}${j}`).clone())),
    pad: names.map(d => {
      const k = shape.bones.indexOf(`${d}3`);
      const back = inverse(`${d}3`);
      const mid = new THREE.Vector3();
      let n = 0;
      for (let i = 0; i < on.length; i++)
        if (on[i] === k) {
          mid.add(
            v
              .set(nails[i * 3], nails[i * 3 + 1], nails[i * 3 + 2])
              .multiplyScalar(shape.step)
              .applyMatrix4(back),
          );
          n++;
        }
      mid.divideScalar(Math.max(1, n));
      const up = new THREE.Vector3(mid.x, 0, mid.z).normalize();
      let deep = 0;
      for (let i = 0; i < skin.length / 3; i++) {
        if (bone[i * 4] !== k || share[i * 4] < 128) continue;
        v.set(skin[i * 3], skin[i * 3 + 1], skin[i * 3 + 2])
          .multiplyScalar(shape.step)
          .applyMatrix4(back);
        if (Math.abs(v.y - mid.y * 0.85) < 0.005) deep = Math.max(deep, -v.dot(up));
      }
      return new THREE.Vector3(0, mid.y * 0.85, 0).addScaledVector(up, -(deep || 0.007));
    }),
  };
}

/** Where a pad is, in the axes of the hand. */
export function reach({ rest, pad }: Digits, d: number, turns: THREE.Quaternion[], out = new THREE.Vector3()) {
  out.copy(rest[d][0]);
  const q = turns[0].clone();
  out.add(v.copy(rest[d][1]).applyQuaternion(q));
  q.multiply(turns[1]);
  out.add(v.copy(rest[d][2]).applyQuaternion(q));
  q.multiply(turns[2]);
  return out.add(v.copy(pad[d]).applyQuaternion(q));
}

/** The hand on the thing, and the turns of all finger bones. off: how far each pad stays away from its spot, for checks. */
export function touch(shape: Pick<ArmShape, 'grips'>, hands: Digits, t: Touch) {
  const size = hands.rest[2][0].length() / GROWN;
  const y = new THREE.Vector3(...(t.along as [number, number, number])).normalize();
  const z = new THREE.Vector3(...(t.back as [number, number, number]));
  z.addScaledVector(y, -z.dot(y)).normalize();
  const x = y.clone().cross(z);
  const m = new THREE.Matrix4().makeBasis(x, y, z);
  const at = new THREE.Vector3(...(t.at as [number, number, number])).sub(
    v.set(t.spot[0], t.spot[1], t.spot[2]).multiplyScalar(size).applyMatrix4(m),
  );
  m.setPosition(at);
  const back = m.clone().invert();
  const like = shape.grips.get(t.like)!;
  const fingers = like.fingers.slice();
  const off: number[] = [];
  t.pads.forEach((to, d) => {
    if (!to) {
      off.push(0);
      return;
    }
    const goal = new THREE.Vector3(...(to as [number, number, number])).applyMatrix4(back);
    const base = [0, 1, 2].map(j => new THREE.Quaternion().fromArray(like.fingers, (d * 3 + j) * 4));
    const out = bend(hands, d, base, goal);
    out.forEach((q, j) => q.toArray(fingers, (d * 3 + j) * 4));
    off.push(reach(hands, d, out).distanceTo(goal));
  });
  const e = m.elements;
  return {
    hand: [e[0], e[4], e[8], e[12], e[1], e[5], e[9], e[13], e[2], e[6], e[10], e[14]],
    fingers,
    elbow: t.elbow ?? [0, -1, 0],
    off,
  };
}

/** Bends one finger until its pad is at the goal, as close to how it was as possible, and never backward. */
function bend(hands: Digits, d: number, base: THREE.Quaternion[], goal: THREE.Vector3) {
  const thumb = d === 0;
  const flex = base.map(q => {
    v.copy(Y).applyQuaternion(q);
    return Math.atan2(-v.z, v.y);
  });
  const at: number[] = [];
  const p = new THREE.Vector3();
  const turns = (a: number[]) =>
    thumb
      ? [
          base[0]
            .clone()
            .premultiply(q0.setFromAxisAngle(X, a[0]))
            .premultiply(q0.setFromAxisAngle(Z, a[1]))
            .multiply(q0.setFromAxisAngle(Y, a[2])),
          base[1].clone().multiply(q0.setFromAxisAngle(X, a[3])),
          base[2].clone().multiply(q0.setFromAxisAngle(X, a[4])),
        ]
      : [
          base[0].clone().premultiply(q0.setFromAxisAngle(Z, a[1])).multiply(q0.setFromAxisAngle(X, -a[0])),
          base[1].clone().multiply(q0.setFromAxisAngle(X, -a[2])),
          base[2].clone().multiply(q0.setFromAxisAngle(X, -a[2] * 0.6)),
        ];
  const past = (x: number, lo: number, hi: number) => Math.max(0, lo - x, x - hi) ** 2;
  const cost = (a: number[]) => {
    let c = reach(hands, d, turns(a), p).distanceToSquared(goal) * 1e4;
    if (thumb)
      c +=
        0.004 * (a[0] ** 2 + a[1] ** 2 + a[2] ** 2) +
        0.002 * (a[3] ** 2 + a[4] ** 2) +
        2 *
          (past(a[0], -0.9, 0.9) +
            past(a[1], -0.9, 0.9) +
            past(a[2], -0.7, 0.7) +
            past(a[3], -0.9, 0.7) +
            past(a[4], -1, 0.6));
    else
      c +=
        0.002 * a[0] ** 2 +
        0.02 * a[1] ** 2 +
        0.002 * a[2] ** 2 +
        2 *
          (past(flex[0] + a[0], -0.35, 1.5) +
            past(a[1], -0.3, 0.3) +
            past(flex[1] + a[2], 0.05, 1.75) +
            past(flex[2] + a[2] * 0.6, 0.02, 1.2));
    return c;
  };
  let best = Infinity;
  let won = at;
  for (const start of thumb
    ? [
        [0, 0, 0, 0, 0],
        [0, 0.4, 0, -0.3, -0.3],
        [-0.4, -0.4, 0, 0, 0],
      ]
    : [
        [0, 0, 0],
        [0.7, 0, 0.6],
        [-0.5, 0, 0.7],
        [0.4, 0, -0.4],
      ]) {
    // it may get stuck on the way, so it tries more than once
    const at = start;
    const step = at.map(() => 0.25);
    let now = cost(at);
    for (let round = 0; round < 60; round++) {
      let any = false;
      for (let i = 0; i < at.length; i++)
        for (const s of [1, -1]) {
          const was = at[i];
          at[i] = was + s * step[i];
          const c = cost(at);
          if (c < now - 1e-9) {
            now = c;
            step[i] *= 1.4;
            any = true;
            break;
          }
          at[i] = was;
        }
      if (!any) {
        for (let i = 0; i < step.length; i++) step[i] *= 0.5;
        if (step[0] < 0.002) break;
      }
    }
    if (now < best) {
      best = now;
      won = at;
    }
  }
  return turns(won);
}
