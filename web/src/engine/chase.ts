// The mower seen from outside: C on the seat puts the camera behind it, and the visitor sees themselves mow. The game goes on with the eyes on the seat, only pictures are taken from back here.
import * as THREE from 'three/webgpu';
import { PERSON_LAYER } from './camera-layers';
import type { Player } from './player';
import type { World } from './world';

const BACK = 3.7;
const UP = 0.45;
const TILT = 0.24;
const SKIN = 0.22;
const LEAST = 1.3; // how far behind the head, how far above it, how much more the view looks down, the gap to walls, and how close it may come before the visitor is back in their own head
const WIDE = 0.42;
const SIDES = [0, -0.07, 0.07, -0.15, 0.15, -0.24, 0.24, -0.33, 0.33]; // how far to the sides it looks for things that will soon be in the way, in radians
const UPRIGHT = new THREE.Vector3(0, 1, 0);
const v = new THREE.Vector3();
const ray = new THREE.Ray();
const local = new THREE.Ray();
const back = new THREE.Matrix4();

export class Chase {
  /** What the visitor wants. It stays that way when they get off and on again. */
  wanted = false;
  private k = 0;
  private far = 0;
  private readonly was = new THREE.Vector3();
  private readonly turn = new THREE.Quaternion();
  private out = false;
  constructor(
    private world: World,
    private player: Player,
    private camera: THREE.PerspectiveCamera,
    private calm: boolean,
  ) {}
  /** On the seat, with nothing else that needs the eyes there. */
  private get rides() {
    return !!this.world.mower?.riding && this.player.settled;
  }
  /** Whether the picture comes from behind. */
  get on() {
    return this.far > LEAST;
  }
  /** The key was pressed. True if it was meant for this. */
  press() {
    if (!this.world.mower?.riding) return false;
    this.wanted = !this.wanted;
    return true;
  }

  /** Once a frame, with the camera at the eyes. */
  tick(dt: number) {
    const goal = this.wanted && this.rides ? 1 : 0;
    this.k = this.calm ? goal : goal ? Math.min(1, this.k + dt / 0.7) : Math.max(0, this.k - dt / 0.5);
    if (!this.k) {
      this.far = 0;
      return;
    }
    const { way, eye } = this.view();
    const want = way.length() * this.k * this.k * (3 - 2 * this.k);
    way.normalize();
    let free = want;
    // What the camera is about to swing or drive behind counts too, the less the farther to the side, so that it comes in before a trunk is in the way and not with a jump
    for (const side of SIDES) {
      const h = this.clear(eye, side ? v.copy(way).applyAxisAngle(UPRIGHT, side) : v.copy(way), want);
      const f = Math.abs(side) / WIDE;
      free = Math.min(free, h + (want - h) * f * f);
    }
    this.far =
      this.calm || (this.k < 1 && free < this.far)
        ? free
        : this.far + (free - this.far) * (1 - Math.exp(-dt * (free < this.far ? 13 : 2.5)));
  }
  /** How far the camera can go this way before something solid. */
  private clear(eye: THREE.Vector3, way: THREE.Vector3, want: number) {
    let free = want;
    ray.set(eye, way);
    for (const s of this.world.solids) {
      if (s.object) {
        if (s === this.world.mower?.solid) continue;
        const e = s.object.matrixWorld.elements;
        if (Math.hypot(e[12] - eye.x, e[14] - eye.z) > s.reach + want + SKIN) continue;
        local.copy(ray).applyMatrix4(back.copy(s.object.matrixWorld).invert());
      } else local.copy(ray);
      const h = s.bvh.raycastFirst(local, THREE.DoubleSide, 0, want + SKIN);
      if (h) free = Math.min(free, Math.max(0, h.distance - SKIN));
    }
    return free;
  }
  /** From the eyes to where the camera goes. It turns with the look of the visitor. */
  private view() {
    const { player } = this;
    const eye = this.camera.position.clone();
    const pitch = THREE.MathUtils.clamp(player.pitch - TILT, -1.35, 0.12);
    const way = new THREE.Vector3(0, 0, BACK)
      .applyEuler(new THREE.Euler(pitch, player.yaw, 0, 'YXZ'))
      .addScaledVector(UPRIGHT, UP);
    return { eye, way, pitch };
  }
  /** Moves the camera out for a picture and back in afterwards. */
  step(out: boolean) {
    const { camera, world } = this;
    if (out === this.out || (out && !this.on)) return;
    this.out = out;
    world.arms.within = !out;
    if (!out) {
      world.arms.back();
      camera.position.copy(this.was);
      camera.quaternion.copy(this.turn);
      camera.layers.disable(PERSON_LAYER);
      camera.updateMatrixWorld();
      return;
    }
    this.was.copy(camera.position);
    this.turn.copy(camera.quaternion);
    const { way, pitch } = this.view();
    camera.position.addScaledVector(way.normalize(), this.far);
    camera.rotation.set(THREE.MathUtils.lerp(this.player.pitch, pitch, this.k), this.player.yaw, 0, 'YXZ');
    camera.layers.enable(PERSON_LAYER);
    camera.updateMatrixWorld();
  }
}
