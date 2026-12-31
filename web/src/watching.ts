// The TV plays videos for whoever is in the room. A few seconds after they leave, it changes to landscapes.
import * as THREE from 'three/webgpu';
import { toThree } from './engine/coords';
import { touch } from './engine/controls';
import type { Output } from './engine/output';
import type { Player } from './engine/player';
import { Stream } from './engine/stream';
import type { Screen, World } from './engine/world';

const LEAVES = 2.5; // seconds after leaving the room until the landscapes come

export class Watching {
  private streams = new Map<Screen, Stream>();
  private settled = false;
  /** Whether nothing stands between the eyes and the screen. */
  private clear = false;
  private gone = 0;
  constructor(
    private world: World,
    private player: Player,
    private output: Output,
    /** Whether the TV has videos at all. Tests do without. */
    private videos: boolean,
  ) {}

  tick(dt: number, camera: THREE.PerspectiveCamera, quiet: boolean) {
    const { world, player, streams } = this;
    const { screen } = world.day;
    if (!screen) return;
    const { tv } = screen;
    const center = toThree(screen.cfg.center);
    const eye = camera.position;
    for (const [k, v] of streams) if (k !== screen) v.stop();
    const stream = streams.get(screen) ?? new Stream(screen.mesh, this.videos ? (screen.cfg.room ?? 'living') : null);
    streams.set(screen, stream);
    screen.next = stream.failed ? undefined : () => stream.next();
    const mute = quiet || world.headset.on;
    if (tv.mute !== mute) tv.mute = mute;
    if (tv.on) stream.start();
    else stream.off();
    this.gone = world.plan.roomAt(eye) === world.plan.roomAt(center) ? 0 : this.gone + dt;
    const here = this.gone < LEAVES;
    stream.hold(!here);
    if (player.settled !== this.settled) {
      this.settled = player.settled;
      this.clear = this.settled && stream.points.every(p => this.sees(eye, p));
    }
    stream.front(!touch && this.clear && stream.playing && !document.pointerLockElement);
    stream.tick(dt, camera, eye.distanceTo(center), tv.mute);
    this.output.window.value.copy(stream.box);
    tv.watch(here && (stream.playing || stream.failed), here && stream.playing);
  }

  private sees(eye: THREE.Vector3, p: THREE.Vector3) {
    const way = p.clone().sub(eye);
    const far = way.length();
    const hit = this.world.picker.aim(new THREE.Ray(eye.clone(), way.normalize()), far + 0.1);
    return !hit || hit.distance > far - 0.03;
  }
}
