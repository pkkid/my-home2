// The timed run on the mower, as this visitor sees it: F on the seat, 90 seconds from the first grass, and in the corner the time and the ground so far. The service keeps the best runs of
// everybody who is here (web/server/race.ts). Without it they are kept in this page. Nobody hears or reads anything of it, unless they sit on the mower or stand near it when a run ends.
import { MOST, Races, type RaceTold, RUN, Swath } from '../server/race';
import { PEOPLE } from './entrance';
import type { Player } from './engine/player';
import type { Together } from './engine/together';
import type { World } from './engine/world';

const NOTE = 7;
const SHOWN = 9;
const NEAR = 20;
const FEET = 10.7639; // seconds a note and the list stay, how near a watcher stands, in meters, and square feet in a square meter
const feet = (m2: number) => (Math.round((m2 * FEET) / 10) * 10).toLocaleString('en-US');
const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

export class Race {
  private phase: 'off' | 'ready' | 'runs' = 'off';
  private left = 0;
  private ground: Swath | null = null;
  private told: RaceTold | null = null;
  private own = new Races();
  private time = 0;
  private text = '';
  private noted = 0;
  private shown = 0;
  private beeps = 0;
  constructor(
    private world: World,
    private player: Player,
    private link: Together | null,
  ) {}

  private get me() {
    return this.link && this.link.who >= 0 ? this.link.who : this.world.who;
  }
  private get best() {
    return this.told?.runs[0]?.[1] ?? 0;
  }
  /** While somebody is at it, the mower goes at full speed by itself, so that a phone without a Shift key is as fast. */
  get on() {
    return this.phase !== 'off';
  }
  private ask(...m: unknown[]) {
    if (this.link?.on) {
      this.link.ask('race', ...m);
      return;
    }
    if (this.own.ask(this.me, '', m, this.time * 1000, { here: [this.me], at: () => null })) this.hear(this.own.told());
  }

  /** News from the service. */
  hear(told: RaceTold | null) {
    const was = this.told;
    this.told = told;
    if (!told?.last || !was || told.count <= was.count) return;
    const [who, area] = told.last;
    const { mower } = this.world;
    if (who !== this.me) {
      if (mower && this.player.feet.distanceTo(mower.at) < NEAR) this.shown = SHOWN;
      return;
    }
    const mine = told.runs.find(r => r[0] === who)![1];
    const old = was?.runs.find(r => r[0] === who)?.[1];
    const first = told.runs[0][0] === who;
    this.say(
      `${feet(area)} square feet. ${area < mine ? `Your best is ${feet(mine)}` : told.runs.length > 1 && first ? 'Nobody here did better' : old === undefined ? 'That is the one to beat' : 'Your best so far'}`,
    );
  }
  /** The service is gone. The own best goes on in this page. */
  lost() {
    const mine = this.told?.runs.filter(r => r[0] === this.me) ?? [];
    this.told = mine.length ? { who: -1, runs: mine, last: null, count: 1 } : null;
    this.own.load(this.told && { ...this.told, at: 0 });
    this.stop();
  }
  private say(text: string) {
    this.text = text;
    this.noted = NOTE;
  }
  private stop() {
    if (this.phase === 'runs') this.ask('stop');
    this.phase = 'off';
    this.ground = null;
  }

  /** What F does on the seat. */
  get offer() {
    const { mower, grass } = this.world;
    if (!mower?.riding || !grass || !this.player.settled || this.phase === 'runs' || !this.world.fairly()) return null;
    return this.phase === 'ready'
      ? {
          label: 'Never mind',
          use: () => {
            this.phase = 'off';
          },
        }
      : {
          label: this.told?.runs.some(r => r[0] === this.me) ? 'Another timed run' : 'Timed run, 90 seconds',
          use: () => {
            this.phase = 'ready';
            this.noted = 0;
          },
        };
  }
  /** A small line below what can be done. */
  get note() {
    return this.phase === 'ready'
      ? 'Mow as much ground as you can. The clock starts with the first grass'
      : this.phase === 'off' && this.noted > 0 && this.world.mower?.riding
        ? this.text
        : '';
  }

  tick(dt: number) {
    const { world } = this;
    const { mower, grass } = world;
    const { cut } = world.materials;
    this.time += dt;
    this.noted -= dt;
    this.shown -= dt;
    if (this.phase === 'off' || !mower) return;
    if (!mower.riding || !world.fairly()) {
      if (this.phase === 'runs') this.say('The run is over');
      this.stop();
      return;
    }
    const cuts = mower.cuts;
    if (this.phase === 'ready') {
      if (!cuts || !mower.moving) return;
      this.phase = 'runs';
      this.left = RUN / 1000;
      this.beeps = 3;
      this.ground = new Swath((x, y) => !!grass?.open(x, y) && (!cut || cut.ours(x, y)));
      this.ask('go');
      world.sounds.play('click', this.player.camera.position, 1.4, 0.6);
    }
    if (cuts) this.ground!.add(...cuts);
    else this.ground!.lift();
    this.left -= dt;
    if (this.left <= this.beeps && this.left > 0) {
      this.beeps--;
      world.sounds.play('click', this.player.camera.position, 1.1, 0.6);
    }
    if (this.left > 0) return;
    const area = Math.min(MOST, this.ground!.area);
    this.phase = 'off';
    this.ground = null;
    world.sounds.play('ready', this.player.camera.position);
    this.ask('done', area);
  }

  /** What the corner says. mown: how much of the lawn is, or nothing. */
  corner(mown: string) {
    const rows = this.told?.runs ?? [];
    const near = this.shown > 0 && !this.world.tool;
    const list =
      rows.length && (mown || near)
        ? `<span class="runs">${rows.map(([who, area]) => `<span${who === this.me ? ' class="me"' : ''}><img src="data/people/${PEOPLE[who]}.webp" alt="Character ${who + 1}">${feet(area)}</span>`).join('')}</span>`
        : '';
    if (this.phase !== 'runs') return mown + list;
    const area = this.ground!.area;
    const ahead = area - this.best * (1 - this.left / (RUN / 1000));
    const rest = Math.max(0, Math.ceil(this.left));
    return `<b>${clock(rest)}</b> ${feet(area)} sq ft${this.best ? ` <i>${ahead < 0 ? '−' : '+'}${feet(Math.abs(ahead))}</i>` : ''}<small>${mown}</small>${list}`;
  }
}
