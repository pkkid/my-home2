// How the headset gets from its shelf onto the visitor's head, and the controllers into their hands. Used by the lab page now, and by the house later.
import * as THREE from 'three/webgpu';
const ease = (x: number) => {
  x = Math.min(1, Math.max(0, x));
  return x * x * (3 - 2 * x);
};
/** How long it takes, in seconds. */
export const WEAR = 1.7;
export interface Lying {
  at: THREE.Vector3;
  turn: THREE.Quaternion;
}
/** k: from 0, on the shelf, to 1, on the head. eyes: the camera. mid: from the asset's origin to the middle of the visor. Returns how dark it is inside by then. */
export function wearing(
  k: number,
  thing: THREE.Object3D,
  from: Lying,
  eyes: THREE.Object3D,
  mid = new THREE.Vector3(0, 0.055, 0.07),
) {
  const lift = ease(k / 0.55);
  const on = ease((k - 0.5) / 0.42);
  const face = eyes.quaternion;
  const front = new THREE.Vector3(0, -0.03 * (1 - on) - 0.012, -0.44 + 0.415 * on)
    .applyQuaternion(face)
    .add(eyes.position);
  const turn = from.turn
    .clone()
    .slerp(
      face.clone().multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI)),
      ease((k - 0.08) / 0.46),
    ); // the visor looks away from the visitor
  const start = mid.clone().applyQuaternion(from.turn).add(from.at);
  const at = start.clone().lerp(front, lift);
  at.addScaledVector(
    new THREE.Vector3(0, 0, 1).applyQuaternion(from.turn),
    0.16 * Math.sin(Math.PI * Math.min(1, lift * 1.15)) ** 2 * (1 - on),
  );
  thing.quaternion.copy(turn);
  thing.position.copy(at.sub(mid.clone().applyQuaternion(turn)));
  return ease((k - 0.74) / 0.18);
}
/** side: -1 for the left hand. The controllers leave the shelf a little later and end up low in the view. */
export function gripping(k: number, thing: THREE.Object3D, from: Lying, eyes: THREE.Object3D, side: number) {
  const g = ease((k - 0.12) / 0.5);
  const to = new THREE.Vector3(side * 0.17, -0.2, -0.36).applyQuaternion(eyes.quaternion).add(eyes.position);
  const turn = eyes.quaternion
    .clone()
    .multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.5, side * 0.12, side * -0.2)));
  thing.position.copy(from.at).lerp(to, g);
  thing.position.y += 0.05 * Math.sin(Math.PI * g);
  thing.quaternion.copy(from.turn).slerp(turn, g);
}
