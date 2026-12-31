// Everything goes home: after the main breaker, or when a thing lay around for so long that the service sent it back. What the start of everything looks like is known here and nowhere else.
// So whatever has a state only needs a line in world.shared, with that start. See "Things that stay as they were left" in docs/chores.md.
import { DARK, RESET } from '../../server/left';
import type { World } from './world';

export class Home {
  /** Told when the breaker was used, before anything moves: by whom, and for how many milliseconds the house is dark and quiet. */
  readonly told: ((by: number, dark: number) => void)[] = [];
  /** Told how many seconds are missing until it can be used again. */
  readonly refused: ((seconds: number) => void)[] = [];
  /** Set by Share: asks the service. Without it, or when this returns false, only this page is reset. */
  ask: () => boolean = () => false;
  /** Whether every chore is done, so that all of them start over with it. Then it works at any time. */
  chores: () => boolean = () => false;
  private last = -Infinity;
  constructor(private world: World) {}

  /** Somebody held the main breaker. */
  reset() {
    if (this.ask()) return;
    const now = performance.now();
    const wait = this.chores() ? 0 : this.last + RESET - now;
    if (wait > 0) {
      this.wait(Math.ceil(wait / 1000));
      return;
    }
    this.last = now;
    const { world } = this;
    this.now(
      world.who,
      DARK,
      n =>
        (!!world.carry.held && n === `thing:${world.carry.held.cfg.item}`) ||
        (!!world.tool && n === `tool:${world.tool.cfg.kind}`) ||
        n.startsWith('wear:') ||
        (n === 'mower' && !!world.mower?.riding) ||
        (n === 'ladder' && !!(world.ladder?.mine || world.ladder?.busyHere)) ||
        (n.startsWith('darts') && world.dartroom.darts?.state === 'out'),
    );
  }
  wait(seconds: number) {
    for (const f of this.refused) f(seconds);
  }
  /** Everything goes home, except what stays. */
  now(by: number, dark: number, stays: (name: string) => boolean) {
    for (const f of this.told) f(by, dark);
    const { world } = this;
    const all = [
      ...world.openings.map(o => o.cfg.id),
      ...world.shared.keys(),
      ...world.carry.things.filter(t => !t.kind.prop).map(t => `thing:${t.cfg.item}`),
      'mower',
      'ladder',
    ];
    for (const n of all) if (!stays(n)) this.send(n);
  }
  /** One of them goes home, by the name under which the others know it. */
  send(name: string) {
    const { world } = this;
    const q = world.shared.get(name);
    if (q) {
      q.hear(q.start.split(',').map(Number));
      return;
    }
    if (name.startsWith('thing:')) {
      const t = world.carry.things.find(t => t.cfg.item === name.slice(6));
      if (t) {
        world.carry.home(t);
        if (t !== world.carry.held) world.carry.renew(t);
      }
      return;
    }
    if (name === 'mower') {
      world.mower?.park();
      return;
    }
    if (name === 'ladder') {
      if (world.ladder && !world.ladder.mine) world.ladder.hear([0], world.who);
      return;
    }
    const o = world.openings.find(o => o.cfg.id === name);
    if (o) o.target = o.cfg.start;
  }
}
