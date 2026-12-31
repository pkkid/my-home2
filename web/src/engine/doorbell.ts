// The button beside the front door. Whoever rings is heard by everybody in the house, wherever they are, through rooms and doors.
import * as THREE from 'three/webgpu';
import type { Heard } from './hearing';
import type { Sounds } from './sound';
import { moved } from './still';

const DEEP = 0.0022;
const AGAIN = 1.5;
const CHIME = new THREE.Vector3(1.1, 2.3, -3.2); // how far the button goes in, seconds between two rings, and where the chime hangs in the foyer
/** A bell is made to be heard: this much of it arrives even behind two closed doors. */
const LEAST = { loud: 0.3, clear: 0.28 };

export class Doorbell {
  private rest: THREE.Vector3;
  private t = 9;
  private meshes: THREE.Mesh[] = [];
  /** told: lets the others know. from: what arrives here from the foyer. */
  constructor(
    private push: THREE.Object3D,
    private sounds: Sounds,
    private from: () => Heard | null,
    private told: () => void,
  ) {
    this.rest = push.position.clone();
    push.traverse(o => {
      if ((o as THREE.Mesh).isMesh) this.meshes.push(o as THREE.Mesh);
    });
    push.getWorldPosition(this.target.position).add(new THREE.Vector3(0.012, 0, 0.0155));
    this.target.updateMatrixWorld(true);
  }
  /** What a visitor aims at, never drawn: a little larger than the plate and as proud as the door frame beside it, which hides the button from right in front of the doors. */
  readonly target = new THREE.Mesh(new THREE.BoxGeometry(0.115, 0.13, 0.05));
  /** This visitor presses it. */
  press() {
    if (this.t < AGAIN) return;
    this.t = 0;
    this.sounds.play('click', this.push.getWorldPosition(new THREE.Vector3()), 0.75, 0.5);
    this.chime();
    this.told();
  }
  /** Another visitor did. */
  hear() {
    this.t = 0;
    this.chime();
  }
  private chime() {
    const v = this.from();
    this.sounds.play(
      'chime',
      CHIME,
      1,
      1,
      v ? { loud: Math.max(LEAST.loud, v.loud), clear: Math.max(LEAST.clear, v.clear) } : LEAST,
    );
  }
  /** Moves the button in and out again. */
  tick(dt: number) {
    if (this.t > 2) return;
    const was = this.in;
    this.t += dt;
    if (this.in === was) return;
    this.push.position.copy(this.rest);
    this.push.position.z -= DEEP * this.in;
    this.push.updateMatrixWorld(true);
    for (const m of this.meshes) moved(m);
  }
  private get in() {
    const { t } = this;
    return t < 0.05 ? t / 0.05 : t < 0.28 ? 1 : Math.max(0, 1 - (t - 0.28) / 0.12);
  }
}
