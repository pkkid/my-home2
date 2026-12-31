// The motor of a garage door: it hums while the door runs, and remembers when the door last started, because the light on it stays on for a while.
import * as THREE from 'three/webgpu';
import type { Opening } from './openings';
import type { Sounds } from './sound';

export class Motor {
  /** Seconds since the door started to move, in either direction. */
  since = Infinity;
  private goal: number;
  private at = new THREE.Vector3();
  constructor(
    readonly door: Opening,
    private sounds: Sounds,
  ) {
    this.goal = door.target;
    new THREE.Box3().setFromObject(door.parts[0].object).getCenter(this.at);
  }
  get name() {
    return this.door.name;
  }

  tick(dt: number, power = true) {
    const { door, sounds, at } = this;
    const id = `motor ${door.cfg.id}`;
    this.since += dt;
    if (door.target !== this.goal) {
      this.goal = door.target;
      this.since = 0;
    }
    sounds.hold(id, 'opener', at, power && door.moving);
    if (power && door.moving) sounds.tune(id, at, door.target ? 0.96 : 1.04);
  }
}
