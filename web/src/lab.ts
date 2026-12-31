// Hooks for automated checks: window.lab.
import type * as THREE from 'three/webgpu';
import type { Output } from './engine/output';
import type { Player } from './engine/player';
import type { Pupil } from './engine/pupil';
import { eyesOf, USUAL } from './engine/stature';
import type { World } from './engine/world';
import type { Lens } from './lens';

interface Parts {
  world: World;
  player: Player;
  camera: THREE.PerspectiveCamera;
  output: Output;
  pupil: Pupil;
  lens: Lens;
  /** paused: no frames by themselves. */
  run: { paused: boolean };
  draw: () => void;
  tick: (dt: number) => void;
}

const STEP = 1 / 60;
const picture = () => new Promise(r => requestAnimationFrame(r));

export function hooks({ world, player, camera, output, pupil, lens, run, draw, tick }: Parts) {
  return {
    ready: true,
    get rest() {
      return world.loading.arrived();
    },
    world,
    player,
    camera,
    output,
    pupil,
    draw,
    view: (name: string) => lens.view(name),
    /** eyes: with the exposure a visitor gets, instead of the one the path-traced pictures use. */
    async shot(name: string, time: string, lamps: string[], open = false, eyes = false) {
      run.paused = true;
      world.life.rest = true;
      if (world.grime) world.grime.shown.value = eyes ? 1 : 0;
      world.shaders.patient = true;
      document.body.classList.add('shot');
      player.grow(USUAL);
      lens.view(name);
      player.look();
      world.update(0.016, camera);
      await world.loading.visit(camera.position);
      await world.loading.prepare(time);
      world.day.setTime(time, true);
      for (const l of Object.keys(world.cfg.lamps)) world.day.setLamp(l, lamps.includes(l), true);
      world.setDoor(open);
      lens.view(name);
      player.look();
      world.update(0.016, camera);
      await world.loading.arrived();
      for (let i = 0; i < 3; i++) world.update(0.016, camera);
      world.mower?.update(9); // long enough for light that follows moving things
      world.light.settle();
      lens.exposure = world.cfg.times[time].exposure[world.cfg.cameras[name].out ? 'out' : 'in'];
      output.exposure.value = lens.exposure;
      output.moon.value = world.light.moon;
      world.light.whiteAt(camera.position, output.white.value);
      for (let i = 0; i < 4; i++) {
        draw();
        await picture();
      }
      if (!eyes) return;
      lens.exposure = world.light.exposureAt(camera.position);
      for (let i = 0; i < 5; i++) {
        await pupil.look(world.renderer, 1);
        output.exposure.value = lens.exposure * pupil.adapt(lens.exposure, 9, world.light.widest(camera.position));
        draw();
        await picture();
      }
    },
    /** Lets time pass without drawing, so a test does not depend on how fast the computer is. */
    step(seconds: number) {
      run.paused = world.shaders.patient = true;
      const { shadows } = world.sky;
      for (let t = 0; t < seconds; t += STEP) {
        shadows.idle = t + STEP < seconds;
        tick(STEP);
      }
      draw();
    },
    /** Stops the walk without touching anything else. */
    hold(on: boolean) {
      run.paused = on;
    },
    play() {
      run.paused = world.shaders.patient = false;
      player.grow(eyesOf(world.who));
      document.body.classList.remove('shot');
    },
  };
}
