// Small things that happen by themselves now and then. All of them are rare, and none of them runs for visitors who asked for less motion.
import * as THREE from 'three/webgpu';
import { Bird, type Scare } from './bird';
import { Car } from './car';
import { Clouds } from './clouds';
import { touch } from './controls';
import { Fireflies } from './fireflies';
import type { Room } from './materials';
import { on } from '../house';
import type { World } from './world';

export class Life {
  /** Nothing happens any more. Also for tests that compare pictures. */
  rest = false;
  readonly clouds: Clouds;
  /** Not on phones. */
  readonly bird: Bird | null = null;
  /** Not on phones either. */
  car: Car | null = null;
  /** The garbage truck in the lane beside the house: the car waits behind it. See web/src/yard/truck.ts. */
  slow: THREE.Vector3 | null = null;
  private flies: Fireflies | null = null;
  constructor(
    private world: World,
    outside: Room,
    about: { free(a: THREE.Vector3, b: THREE.Vector3): boolean },
  ) {
    this.clouds = new Clouds(world.sky);
    const { scene, cfg } = world;
    if (!cfg.lawn || !cfg.stops) return;
    this.dusk = () => {
      this.flies = new Fireflies(scene, cfg.stops!.edge, (x, y) => world.grass!.height(x, y), touch ? 6 : 13);
    };
    if (touch) return;
    this.bird = new Bird({
      scene,
      outside,
      trunks: (cfg.plants ?? [])
        .filter(p => /^(maple-(?!weeping)|oak-|hemlock-|spruce-norway)/.test(p.plant))
        .map(p => [...p.position, 0.2]),
      open: (x, y) => !!world.grass?.open(x, y),
      height: (x, y) => world.grass?.height(x, y) ?? 0,
      free: about.free,
    });
  }
  /** How bright everything is under a passing cloud. */
  get overcast() {
    return this.clouds.overcast;
  }
  /** Everybody the bird is afraid of. It lets somebody who ducks come closer. */
  private scares(eye: THREE.Vector3): Scare[] {
    const { mower, crowd } = this.world;
    const all: Scare[] = [{ at: eye, far: this.low(eye) ? 2.8 : 4.6 }];
    for (const [, g] of crowd.guests()) all.push({ at: g.feet, far: 4.6 });
    if (mower && (mower.riding || mower.driven)) all.push({ at: mower.at, far: 13 });
    return all;
  }
  private low(eye: THREE.Vector3) {
    const { grass } = this.world;
    return !!grass && grass.open(eye.x, -eye.z) && eye.y - grass.height(eye.x, -eye.z) < 1.35;
  }
  /** Once the shape of the ground is known. */
  dusk = () => {};
  /** Once the outside is loaded: finds the car. A phone never shows it. */
  street() {
    const { world } = this;
    const { picker, objects } = world;
    const down = new THREE.Vector3(0, -1, 0);
    if (touch) {
      for (const [n, o] of objects) if (n.startsWith('passing-car/')) o.visible = false;
      return;
    }
    if (!on.car || !objects.has('passing-car/car-body')) return;
    this.car = new Car({
      scene: world.scene,
      objects,
      sounds: world.sounds,
      ground: (x, y) => picker.aim(new THREE.Ray(new THREE.Vector3(x, 1.5, -y), down), 4)?.point.y ?? null,
      moved: () => {
        if (!world.day.night && this.car!.at.distanceTo(world.eyes.position) < 45) world.sky.shadows.touch();
      },
    });
  }
  /** Whoever the car has to stop for. */
  walkers(eye: THREE.Vector3) {
    const { mower, crowd } = this.world;
    const all = [eye];
    for (const [, g] of crowd.guests()) all.push(g.feet);
    if (mower) all.push(mower.at);
    return all;
  }
  tick(dt: number, eye: THREE.Vector3) {
    const { world } = this;
    const dark = world.day.night;
    const open = !this.rest && !world.day.changing;
    this.clouds.tick(dt, open && !dark);
    this.bird?.tick(dt, open && !dark && !!world.grass, eye, this.scares(eye));
    this.flies?.tick(dt, this.rest ? 0 : world.light.moon);
    if (this.car) {
      if (this.rest) this.car.away();
      else {
        const all = this.walkers(eye);
        if (this.slow && this.car.close) all.push(this.slow);
        this.car.tick(dt, open && !this.slow, world.light.moon, all);
      }
    }
  }
}
