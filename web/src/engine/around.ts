// The light around something that goes from room to room, such as a can in the hand: whatever the rooms' light probes say about the place it is in now.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
import type { ProbeVolume } from './layers';
import type { Room } from './materials';
import { ReflectionProbe } from './reflections';
const { max, pmremTexture, uniform, vec3 } = tsl;

let count = 0;

export class Around implements Room {
  readonly name = `around-${count++}`;
  readonly indoor = true;
  readonly lo: any = uniform(new THREE.Vector3(-1e4, -1e4, -1e4));
  readonly hi: any = uniform(new THREE.Vector3(1e4, 1e4, 1e4));
  private sh = Array.from({ length: 9 }, () => uniform(new THREE.Vector3()));
  private now = new Float32Array(27);
  private pictures: any[] = [];
  private from: ReflectionProbe;
  readonly volume = {
    irradiance: (_: any, n: any) => {
      const c = (i: number): any => this.sh[i];
      const { x, y, z } = n;
      return max(
        vec3(0),
        c(0)
          .mul(0.282095)
          .add(c(1).mul(y.mul(0.488603)))
          .add(c(2).mul(z.mul(0.488603)))
          .add(c(3).mul(x.mul(0.488603)))
          .add(c(4).mul(x.mul(y).mul(1.092548)))
          .add(c(5).mul(y.mul(z).mul(1.092548)))
          .add(c(6).mul(z.mul(z).mul(3).sub(1).mul(0.315392)))
          .add(c(7).mul(x.mul(z).mul(1.092548)))
          .add(c(8).mul(x.mul(x).sub(y.mul(y)).mul(0.546274))),
      );
    },
  } as unknown as ProbeVolume;
  readonly probe = {
    radiance: (rough: any, way: any = ReflectionProbe.way(rough)) => {
      const n = pmremTexture(this.from.texture, way, rough);
      this.pictures.push(n);
      return n;
    },
  } as unknown as ReflectionProbe;

  constructor(room: Room) {
    this.from = room.probe;
  }

  /** Takes the light of this place in this room. dt: how long ago the last time was, so that it changes softly on the way through a door. */
  follow(room: Room, p: THREE.Vector3, dt = Infinity) {
    const next = room.volume.sample(p.x, -p.z, p.y);
    const k = 1 - Math.exp(-dt * 7);
    for (let i = 0; i < 27; i++) this.now[i] += (next[i] - this.now[i]) * k;
    for (let i = 0; i < 9; i++) this.sh[i].value.fromArray(this.now, i * 3);
    if (this.from !== room.probe || this.pictures.some(n => n.value !== room.probe.texture)) {
      this.from = room.probe;
      for (const n of this.pictures) n.value = room.probe.texture;
    }
  }
}
