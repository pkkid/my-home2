// How much of our lawn is mown: a number in the corner for whoever is on the mower, and a small party when it is done and the mower is back in the shed. What the neighbor says about it is in praise.ts.
import { MOWN, PARKED } from '../server/lawn';
import { chores } from './chores';
import { calm } from './engine/controls';
import { Reach } from './engine/reach';
import type { World } from './engine/world';
import { confetti, stage } from './party';
import type { Race } from './race';

export class Lawn {
  private corner = document.createElement('div');
  private reach: Reach | null = null;
  private last: number | null = null;
  private told = 0;
  private said = '';
  private home = 0;
  /** This visitor mowed the last of it. */
  private mine = false;
  constructor(
    private world: World,
    /** The timed run, which shares the corner. */
    private race: Race,
  ) {
    this.corner.id = 'mown';
    this.corner.hidden = true;
    document.body.append(this.corner);
  }
  tick(dt: number) {
    const { world } = this;
    const { mower } = world;
    const { cut } = world.materials;
    cut?.tick(world.renderer, dt);
    if (!mower || !cut || !world.grass || !world.cfg.stops?.own) return;
    if (!cut.known) {
      // the search goes on beside the walk, and faster once somebody is on the mower, so that it is over before the first stripe is
      if (!this.reach) {
        this.reach = new Reach(
          [...world.solids, ...mower.fences],
          world.cfg.stops.own,
          world.cfg.stops.out ?? [-8, 15],
        );
      }
      const ms = mower.riding || mower.driven ? 2.5 : 0.7;
      if (this.reach.done || this.reach.tick(ms)) cut.count(this.reach, ms);
    }
    if (cut.told !== this.told) {
      this.told = cut.told;
      this.last = null;
    } // whoever finds the lawn already mown did not mow it
    const share = cut.share;
    const text =
      mower.riding && share !== null
        ? share < 1
          ? `${Math.floor(share * 100)}% mown`
          : cut.finished(PARKED)
            ? '100% mown'
            : '100% mown<small>Now put the mower back in the shed</small>'
        : '';
    this.show(this.race.corner(text));
    if (share === null) return;
    if (this.last !== null && this.last < 1 && share >= 1 && mower.riding) {
      this.mine = true;
      world.sounds.play('chime', mower.at, 1.2, 0.5);
      if (!world.view.shedded) stage.show('The lawn is mown', 'Now put the mower back in the shed.');
    }
    if (share >= 1 && mower.riding && !cut.finished(MOWN)) {
      cut.finish(MOWN);
      world.finished('lawn', MOWN);
    }
    this.last = share; // the few blades that are left get short, too, for everybody
    // It is home, and nobody sits on it any more. Whoever drove it says so, and if nobody did, it went home by itself.
    if (!cut.finished(MOWN) || cut.finished(PARKED) || !world.view.shedded || mower.riding || mower.driven) {
      this.home = 0;
      return;
    }
    if ((this.home += dt) < (this.mine ? 0.4 : 3 + world.who)) return;
    cut.finish(PARKED);
    world.finished('lawn', PARKED);
    if (this.mine) {
      this.mine = false;
      chores.work('lawn', 1e-6);
      this.party();
    }
  }
  private show(text: string) {
    if (text !== this.said) {
      this.said = text;
      this.corner.hidden = !text;
      if (text) this.corner.innerHTML = text;
    }
  }
  private party() {
    const { world } = this;
    world.sounds.play('cheer', world.mower!.at.clone().setY(world.mower!.at.y + 1.5));
    chores.look();
    if (!calm) confetti();
  }
}
