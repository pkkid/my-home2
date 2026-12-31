// Waving: one arm goes up beside the head, the open palm faces ahead, and the forearm swings a few times. It lies over whatever the rest of the body does,
// and knows only the bones every character has.
import * as THREE from 'three/webgpu';

/** What it needs of a body: places and turns of its bones as seen from its root, ahead is +Z and its left +X, and a way to turn a bone with all below it. */
export interface Limbs {
  at(bone: string): THREE.Vector3;
  turn(bone: string): THREE.Quaternion;
  swing(bone: string, by: THREE.Quaternion): void;
}
/** Seconds a wave takes, and swings of the hand in a second. */
const WAVES = 2.3;
const BEAT = 1.75;
const by = new THREE.Quaternion();
const none = new THREE.Quaternion();
const a = new THREE.Vector3();
const b = new THREE.Vector3();
const way = new THREE.Vector3();
const x = new THREE.Vector3();
const z = new THREE.Vector3();
const frame = new THREE.Matrix4();
const flat = new THREE.Quaternion();

export class Wave {
  private left = 0;
  private w = 0;
  private t = 0;
  private side: 'l' | 'r' = 'r';
  /** The arm is up, or on its way. */
  get on() {
    return this.w > 0.003;
  }
  start() {
    this.left = WAVES;
  }
  /** free: the arms have nothing else to do. full: the right hand holds something, so the left one waves. */
  pose(dt: number, free: boolean, full: boolean, body: Limbs) {
    const wanted = (this.left -= dt) > 0 && free;
    if (wanted && !this.on) {
      this.side = full ? 'l' : 'r';
      this.t = 0;
    }
    this.w = THREE.MathUtils.damp(this.w, wanted ? 1 : 0, wanted ? 9 : 7, dt);
    if (!wanted && !this.on) {
      this.w = 0;
      return;
    }
    this.t += dt;
    const { side, w } = this;
    const k = side === 'l' ? 1 : -1;
    const arm = `arm_${side}`;
    const fore = `fore_${side}`;
    const hand = `hand_${side}`;
    const s = Math.sin(this.t * BEAT * Math.PI * 2);
    const late = Math.sin(this.t * BEAT * Math.PI * 2 - 0.7);
    // The elbow a little below the shoulder, out to the side and ahead of it. The forearm stands up and does the waving, the upper arm only goes along a little.
    this.lead(body, arm, fore, way.set(k * (0.7 + 0.04 * s), -0.34, 0.44), w);
    this.lead(body, fore, hand, way.set(k * (0.16 + 0.27 * s), 1, 0.2), w);
    // The palm faces ahead. The forearm does most of that turn, as in a real arm, and the wrist the rest. The hand follows the forearm a moment later.
    way.copy(body.at(hand)).sub(body.at(fore)).normalize();
    a.copy(way);
    flat.copy(this.open(way)).multiply(by.copy(body.turn(hand)).invert());
    const twist = 2 * Math.atan2(flat.x * a.x + flat.y * a.y + flat.z * a.z, flat.w);
    const round = Math.atan2(Math.sin(twist), Math.cos(twist));
    body.swing(fore, by.setFromAxisAngle(a, round * 0.7 * w));
    way.x += k * 0.16 * late;
    way.normalize();
    flat.copy(this.open(way)).multiply(by.copy(body.turn(hand)).invert());
    if (flat.w < 0) flat.set(-flat.x, -flat.y, -flat.z, -flat.w);
    body.swing(hand, by.copy(none).slerp(flat, w));
  }
  /** Turns a bone so that the next joint lies in a direction. */
  private lead(body: Limbs, from: string, to: string, goal: THREE.Vector3, w: number) {
    b.copy(body.at(to)).sub(body.at(from)).normalize();
    flat.setFromUnitVectors(b, goal.normalize());
    body.swing(from, by.copy(none).slerp(flat, w));
  }
  /** A hand whose fingers point along y and whose back faces the body. */
  private open(y: THREE.Vector3) {
    z.set(0, 0, -1).addScaledVector(y, y.z).normalize();
    x.crossVectors(y, z);
    return new THREE.Quaternion().setFromRotationMatrix(frame.makeBasis(x, y, z));
  }
}
