// What the visitor's hand does by itself for a few seconds: mixing a drink, turning a burger, putting a s'more together. Each is a list of steps, written
// as a generator that is asked once per frame how to go on. A visitor who walks away ends it.
import * as THREE from 'three/webgpu';
import type { Carry, Thing } from './carry';
import type { Sounds } from './sound';

/** Gets the seconds since the last frame at every yield. */
export type Steps = Generator<void, void, number>;
const UP = new THREE.Vector3(0, 1, 0);
const FAR = 2.3;
export const smooth = (k: number) => k * k * (3 - 2 * k),
  upright = (o: THREE.Vector3) => new THREE.Vector3(o.x, 0, o.z).normalize();

export class Hands {
  private now: { steps: Steps; at: THREE.Vector3; undo: () => void } | null = null;
  constructor(
    readonly carry: Carry,
    readonly sounds: Sounds,
    readonly scene: THREE.Object3D,
    readonly camera: () => THREE.PerspectiveCamera,
  ) {}

  /** What the visitor turns to look at while the hands are busy. */
  gaze: THREE.Vector3 | null = null;

  /** at: what it is about. undo: tidies up when the visitor leaves before it is done. */
  run(steps: Steps, at: THREE.Vector3, undo: () => void) {
    this.now = { steps, at, undo };
    this.carry.busy = true;
  }
  tick(dt: number) {
    const { now, carry } = this;
    if (!now) return;
    const left = now.at.distanceTo(this.eye) > FAR;
    if (!left && !now.steps.next(dt).done) return;
    this.now = null;
    this.gaze = null;
    carry.busy = false;
    carry.pose = null;
    if (left) {
      if (carry.held?.kind.prop) carry.put(null);
      now.undo();
    }
  }
  /** Lets some seconds pass. f gets how much of them is over, from 0 to 1. */
  *over(seconds: number, f: (k: number) => void = () => {}): Steps {
    let t = 0;
    while (t < seconds) {
      t += yield;
      f(Math.min(1, t / seconds));
    }
  }

  get eye() {
    return this.camera().getWorldPosition(new THREE.Vector3());
  }
  /** Turned the way the visitor faces, but upright. */
  get level() {
    const w = this.camera().getWorldDirection(new THREE.Vector3());
    return new THREE.Quaternion().setFromAxisAngle(UP, Math.atan2(-w.x, -w.z));
  }
  /** A place just out of view, to the lower right. */
  get below() {
    return this.eye.add(new THREE.Vector3(0.34, -0.62, -0.22).applyQuaternion(this.level));
  }
  /** Takes a thing that somebody works with. It comes into view from below, because it was fetched while nobody looked. */
  fetch(t: Thing) {
    this.carry.take(t);
    this.carry.come(this.below, this.level);
  }
  /** Puts the hand at a place. k: how far it has come there. */
  hold(at: THREE.Vector3, turn: THREE.Quaternion, k = 1, bare?: string) {
    this.carry.pose = { at, turn, k, bare };
  }
  /** Lets an empty hand reach somewhere and go away again. there: what happens when it has arrived. */
  *reach(at: THREE.Vector3, turn: THREE.Quaternion, bare: string, there: () => void, stay = 0.12): Steps {
    const from = this.below;
    const p = new THREE.Vector3();
    this.carry.come(from, turn);
    yield* this.over(0.42, k => this.hold(p.lerpVectors(from, at, smooth(k)), turn, 1, bare));
    there();
    yield* this.over(stay, () => this.hold(at, turn, 1, bare));
    yield* this.over(0.36, k => this.hold(p.lerpVectors(at, this.below, smooth(k)), turn, 1, bare));
    this.carry.pose = null;
  }
}
