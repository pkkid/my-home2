// The visitor's own right hand while it plays rock, paper, scissors. It is the hand that plays the piano (pianist.ts), bent into the signs. Loaded with the first game.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import type { Carry } from './carry';
import { Hand, load } from './pianist';
import { fingers, type Sign } from './sign-pose';

const ROLL = [78, 10, 6];
const AXIS = new THREE.Vector3(0, 1, 0);
const SIDE = new THREE.Vector3(1, 0, 0);
const ELBOW = new THREE.Vector3(0.3, -0.02, -0.52); // how far the hand is turned with the thumb up, for each sign, in degrees
const RISE = [0.2, 0.95, 1.12];
const SLANT = [0.28, 0.2, 0.04];
const THUMB = [
  [45, -25, 40],
  [-2, 2, 3],
  [50, -32, 45],
]; // how far it points up, and to the left, in radians, and the joints of its thumb, which is not the same as that of the characters
export class SignHand {
  readonly root = new THREE.Group();
  private hand: Hand;
  private up = 0;
  private last: Sign = { shape: 0, open: 0, up: 0, beat: 0 };
  private constructor(
    rig: Awaited<ReturnType<typeof load>>,
    private carry: Carry,
    dress: (id: string) => THREE.Material,
  ) {
    this.hand = new Hand(rig, 1, this.root, dress);
    this.root.name = 'sign-hand';
    this.root.visible = false;
    this.root.traverse(o => {
      if (!(o as THREE.Mesh).geometry?.userData.sleeve) o.layers.set(NEAR_LAYER);
    });
  }
  static async make(carry: Carry) {
    const rig = await load();
    const all = new Map<string, THREE.Material>();
    carry.copy('edge').traverse(o => {
      if ((o as THREE.Mesh).isMesh) all.set(o.userData.material, (o as THREE.Mesh).material as THREE.Material);
    });
    return new SignHand(rig, carry, id => {
      const m = all.get(id);
      if (!m) throw new Error(`no ${id} on the hand`);
      return m;
    });
  }
  tick(dt: number, s: Sign | null, eyes: THREE.Camera) {
    this.up += ((s ? 1 : 0) - this.up) * (1 - Math.exp(-dt * 11));
    if (s) this.last = s;
    const { root, up, last } = this;
    root.visible = up > 0.02;
    if (!root.visible) return;
    root.position.setFromMatrixPosition(eyes.matrixWorld);
    root.quaternion.setFromRotationMatrix(eyes.matrixWorld);
    const { shape, open, beat } = last;
    const to = (l: number[]) => l[0] + (l[shape] - l[0]) * open;
    const roll = THREE.MathUtils.degToRad(to(ROLL));
    const turn = new THREE.Quaternion()
      .setFromAxisAngle(SIDE, to(RISE) + beat * 0.5)
      .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), to(SLANT)))
      .multiply(new THREE.Quaternion().setFromAxisAngle(AXIS, roll));
    const at = new THREE.Vector3(0.12, 0.4 - beat * 0.02, -0.17 + beat * 0.1 - (1 - up) * 0.34);
    this.hand.pose(at, turn, ELBOW, [
      THUMB[0].map((a, k) => a + (THUMB[shape][k] - a) * open),
      ...fingers(last).slice(1),
    ]);
    this.carry.glow(root.position, dt);
    root.updateMatrixWorld(true);
  }
}
