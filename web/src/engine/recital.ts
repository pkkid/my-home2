// The piano and the ukulele: loaded when somebody sits down or takes one, and heard by everybody.
import { on as uses } from '../house';
import { toThree } from './coords';
import { type Piano } from './piano';
import { type Ukulele } from './ukulele';
import { type World } from './world';

export class Recital {
  constructor(readonly world: World) {}
  /** The piano, once somebody sat down at it. Until then nothing of it is loaded. */
  piano: Piano | null = null;
  ukulele: Ukulele | null = null;
  private opening: Promise<void> | null = null;
  private player = false;
  private heard: number[] | null = null;

  music(on: boolean) {
    this.player = on;
    if (this.piano) this.piano.taken = on;
    const { cfg } = this.world;
    const light = this.world.carry.light;
    const at = cfg.placed?.['piano-upright'];
    const zone = at ? this.world.plan.zoneAt(toThree([at[0], at[1], at[2] + 1])) : '';
    const home = this.world.kept.get(cfg.zones[zone]?.chunk ?? zone);
    if (!on || this.opening || !light || !uses.piano || !home) return;
    this.opening = import('./piano')
      .then(({ Piano }) =>
        Piano.open({
          scene: this.world.scene,
          meshes: home.meshes,
          placed: cfg.placed!,
          materials: this.world.materials,
          sounds: this.world.sounds,
          room: this.world.rooms.get(zone)!,
          light,
          calm: this.world.calm,
        }),
      )
      .then(p => {
        this.piano = p;
        this.world.arms.watch(p.stage);
        p.taken = this.player;
        if (this.heard && !this.world.seated()) p.hear(this.heard);
        this.heard = null;
      })
      .catch(e => {
        this.opening = null;
        console.warn('The piano did not load:', (e as Error).message);
      });
  }

  /** Another visitor plays. */
  hearMusic(v: number[]) {
    if (this.piano) this.piano.hear(v);
    else this.heard = v;
  }
}
