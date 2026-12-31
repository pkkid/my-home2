// Where the head of the vacuum can get to. The vacuum in the hand and the count of what is left to clean (clean.ts) both ask here, so floor that nobody can reach never counts.
// The head is flat and slides under furniture that is high enough. The tube then comes down lower, as far as somebody standing can hold it, and it must not cut through anything either.
import * as THREE from 'three/webgpu';
import type { Solid } from './player';

/** How far ahead of the feet the head goes, and how far to the right. */
export const NEAR = 0.74,
  FAR = 1.2,
  SIDE = 0.07;
const HALF = 0.1;
const LOW = 0.035;
const HIGH = 0.1;
const NECK = 0.058; // the head: half its width, and from what height to what height it needs room. It rolls over rugs
const FIRST = 0.3;
const STEP = 0.05;
const STEEP = 0.86;
const FLATTEST = 0.92;
const ABOVE = 0.035;
const HAND = 0.05; // where its way begins, the usual and the lowest lean of the tube as a share of its length, half its thickness, and how far ahead of the feet the hand stays
const m0 = new THREE.Matrix4();
const box = new THREE.Box3();
const local = new THREE.Box3();
const ray0 = new THREE.Ray();
const ray1 = new THREE.Ray();
const UP = new THREE.Vector3(0, 1, 0);
const sizes = new WeakMap<object, THREE.Box3>();
const bounds = (s: Solid) => {
  let b = sizes.get(s.bvh);
  if (!b) sizes.set(s.bvh, (b = s.bvh.getBoundingBox(new THREE.Box3())));
  return b;
};

/** Only what is near enough to matter, for many questions about the same place. */
export const around = (solids: Solid[], at: THREE.Box3, skip: Solid[] = []) =>
  solids.filter(s => {
    if (s.reach < 0 || skip.includes(s)) return false;
    if (!s.object) return bounds(s).intersectsBox(at);
    const e = s.object.matrixWorld.elements;
    return (
      Math.hypot(
        e[12] - Math.min(at.max.x, Math.max(at.min.x, e[12])),
        e[14] - Math.min(at.max.z, Math.max(at.min.z, e[14])),
      ) < s.reach
    );
  });

/** Whether nothing is in an upright box around x and z. low, high: from y on. */
export function free(solids: Solid[], x: number, y: number, z: number, half: number, low: number, high: number) {
  box.min.set(x - half, y + low, z - half);
  box.max.set(x + half, y + high, z + half);
  return !solids.some(s => {
    if (!s.object) return s.bvh.intersectsBox(box, m0.identity());
    const e = s.object.matrixWorld.elements;
    return (
      Math.hypot(e[12] - x, e[14] - z) < s.reach + half * 1.5 &&
      s.bvh.intersectsBox(local.copy(box), m0.copy(s.object.matrixWorld).invert())
    );
  });
}
export const headFits = (solids: Solid[], x: number, y: number, z: number) => free(solids, x, y, z, HALF, LOW, HIGH);
const open = (solids: Solid[], from: THREE.Vector3, way: THREE.Vector3, far: number) => {
  ray0.origin.copy(from);
  ray0.direction.copy(way);
  return !solids.some(s => {
    const h = s.bvh.raycastFirst(
      s.object ? ray1.copy(ray0).applyMatrix4(m0.copy(s.object.matrixWorld).invert()) : ray0,
      THREE.DoubleSide,
      0,
      far,
    );
    return !!h && h.distance < far;
  });
};

/** A spot on the way of the head: `out` ahead of the feet when it is all the way there, d on the way. */
const along = (feet: THREE.Vector3, yaw: number, d: number, out: number, to = new THREE.Vector3()) => {
  const s = Math.sin(yaw);
  const c = Math.cos(yaw);
  const side = (SIDE * d) / out;
  return to.set(feet.x - s * d + c * side, feet.y, feet.z - c * d - s * side);
};
/** How the tube goes up from the head to the hand, or null if something is always in its way. long: from the joint at the head to the hand. */
export function lean(
  solids: Solid[],
  feet: THREE.Vector3,
  yaw: number,
  out: number,
  head: THREE.Vector3,
  long: number,
): THREE.Vector3 | null {
  const s = Math.sin(yaw);
  const c = Math.cos(yaw);
  const near = 0.2 + 0.32 * THREE.MathUtils.clamp((out - NEAR) / (FAR - NEAR), 0, 1);
  const flat = new THREE.Vector3(feet.x - s * near + c * 0.2 - head.x, 0, feet.z - c * near - s * 0.2 - head.z);
  const usual = Math.min(STEEP, flat.length() / long);
  const most = Math.min(FLATTEST, (out - HAND) / long);
  flat.normalize();
  const from = new THREE.Vector3();
  const way = new THREE.Vector3();
  for (const level of [usual, 0.8, 0.86, 0.89, most]) {
    if (level < usual || level > Math.max(usual, most)) continue;
    way
      .copy(flat)
      .multiplyScalar(level)
      .addScaledVector(UP, Math.sqrt(1 - level * level));
    from.copy(flat).multiplyScalar(-way.y).addScaledVector(UP, level).multiplyScalar(ABOVE).add(head);
    from.y += NECK;
    if (open(solids, from, way, long - 0.04)) return way;
  }
  return null;
}
/** Whether the head has a clear way to `out` ahead of the feet. fits: remembers or finds out whether it fits somewhere. */
export function way(feet: THREE.Vector3, yaw: number, out: number, fits: (x: number, z: number) => boolean) {
  const p = new THREE.Vector3();
  for (let d = FIRST; ; d += STEP) {
    along(feet, yaw, Math.min(d, out), out, p);
    if (!fits(p.x, p.z)) return false;
    if (d >= out) return true;
  }
}

/** How far the head gets when somebody pushes it so far out, and how the tube leans then. */
export function sweep(
  solids: Solid[],
  feet: THREE.Vector3,
  yaw: number,
  out: number,
  long: number,
): { out: number; lean: THREE.Vector3 | null; at: THREE.Vector3 } {
  let got = 0;
  const p = new THREE.Vector3();
  for (let d = FIRST; ; d += STEP) {
    const e = Math.min(d, out);
    along(feet, yaw, e, out, p);
    if (!headFits(solids, p.x, p.y, p.z)) break;
    got = e;
    if (d >= out) break;
  }
  for (let d = got; d >= FIRST; d -= STEP) {
    along(feet, yaw, d, out, p);
    const l = lean(solids, feet, yaw, d, p, long);
    if (l) return { out: d, lean: l, at: p };
  }
  return { out: 0.2, lean: null, at: along(feet, yaw, 0.2, out, p) };
}
