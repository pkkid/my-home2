// The visitor's eyes: how much of the room is in view, and how bright it looks.
import * as THREE from 'three/webgpu';
import { toThree } from './engine/coords';
import type { Output } from './engine/output';
import type { Player } from './engine/player';
import type { Pupil } from './engine/pupil';
import type { World } from './engine/world';

/** How much is in view, in degrees from top to bottom. More on a phone held upright, or it would be a narrow slit. */
const WIDE = 65;
const UPRIGHT = 82;
const LEANS = 42 / 65;

export class Lens {
  usual = WIDE;
  exposure: number;
  private leaned = false;
  private magnified = false;
  private balance = new THREE.Vector3();
  constructor(
    private world: World,
    private player: Player,
    private camera: THREE.PerspectiveCamera,
    private output: Output,
    private pupil: Pupil,
  ) {
    this.exposure = 1;
  }

  /** The window has another size. */
  fit() {
    const { camera } = this;
    camera.aspect = innerWidth / innerHeight;
    const was = this.usual;
    this.usual = camera.aspect < 1 ? UPRIGHT : WIDE;
    if (camera.fov === was) camera.fov = this.usual;
    camera.updateProjectionMatrix();
  }

  /** Looks from one of the cameras of the house. */
  view(name: string) {
    const c = this.world.cfg.cameras[name];
    this.set(c.fov === WIDE ? this.usual : c.fov);
    this.player.place(toThree(c.eye), toThree(c.target));
  }

  private set(fov: number) {
    this.camera.fov = fov;
    this.camera.updateProjectionMatrix();
  }

  /** scope: the view through the telescope. close: with the eyes close to something. leans: aiming at the darts. */
  zoom(dt: number, scope: number | null, close: number | null, leans: boolean) {
    const { camera, usual } = this;
    const wide = leans ? usual * LEANS : usual;
    if (scope !== null) {
      this.magnified = true;
      this.set(scope);
    } else if (this.magnified) {
      this.magnified = false;
      this.set(usual);
    } else if (close !== null) {
      this.leaned = true;
      this.set(close);
    } else if (camera.fov !== wide && (leans || this.leaned)) {
      this.set(Math.abs(camera.fov - wide) < 0.05 ? wide : THREE.MathUtils.damp(camera.fov, wide, 6, dt));
      this.leaned = camera.fov !== usual;
    }
  }

  /** Right away, for the first look. */
  open() {
    this.exposure = this.world.light.exposureAt(this.camera.position);
    this.output.white.value.copy(this.world.light.whiteAt(this.camera.position));
  }

  adapt(dt: number) {
    const { world, output, pupil } = this;
    const eye = this.camera.position;
    const goal = world.light.exposureAt(eye) * world.life.overcast;
    const shift = world.light.shifted();
    this.exposure *= shift;
    pupil.light /= shift;
    this.exposure = world.scope.blind
      ? goal
      : Math.exp(THREE.MathUtils.damp(Math.log(this.exposure), Math.log(goal), 3.2, dt));
    output.exposure.value =
      this.exposure * pupil.adapt(this.exposure, dt, world.light.widest(eye)) * (world.chess?.glow ?? 1);
    world.putting.outline.light.value = 0.75 / output.exposure.value;
    world.desks.suit(output.exposure.value, output.white.value);
    if (world.ladder) world.ladder.bright.value = world.putting.outline.light.value;
    output.white.value.lerp(world.light.whiteAt(eye, this.balance), 1 - Math.exp(-3.2 * dt));
    output.moon.value = world.light.moon;
  }
}
