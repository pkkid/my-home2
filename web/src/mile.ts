// A whole mile on the walker in the craft room: small cheers on the way, and then a fanfare, paper bits, a golden crown, and golden shoes that hurry. The service remembers who wears one
// (web/server/mile.ts), so everybody sees it, also whoever comes in later. Without it, this page does.
import { Miles, type MileTold } from '../server/mile';
import type { Player } from './engine/player';
import type { Together } from './engine/together';
import type { World } from './engine/world';
import { placeOf, type Row } from '../server/ranks';
import { party } from './party';
import { scores } from './scores';
import { training } from './upkeep/elliptical';

const LINE = "And you're still in the same room. Nice hat, though.";
const AGAIN = 'The room has not moved either.';
const CHEERS = ['', 'A quarter of a mile', 'Half a mile', 'Three quarters of a mile'];
const SHOWN = 6;
const QUICK = 1.25;
const STILL = 40;
const AGAIN_IN = 5; // SHOWN: seconds a cheer stays. QUICK: golden shoes. STILL: how often the service hears that somebody trains. AGAIN_IN: seconds until a mile it did not take is told once more
const REST = 1.2;
const READ = 9; // seconds without a step until somebody is asked for a name, and how long the list stays after it
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

export class Mile {
  /** The list of the fastest: the best mile that still needs a name, how long nobody stepped, which line is new, and how long the list still shows. */
  private best = 0;
  private idle = 0;
  private fresh = -1;
  private read = 0;
  private card = document.createElement('div');
  private written = '';
  private told: MileTold | null = null;
  private shared = false;
  private own = new Miles();
  private time = 0;
  private was = false;
  private heard = 0;
  private left = 0;
  private due = 0;
  private wait = 0;
  constructor(
    private world: World,
    private player: Player,
    private link: Together | null,
  ) {
    training.passed = (quarters, mile) => this.passed(quarters, mile);
    this.card.id = 'miles';
    this.card.hidden = true;
    document.body.append(this.card);
  }

  private get me() {
    return this.link && this.link.who >= 0 ? this.link.who : this.world.who;
  }
  private ask(...m: unknown[]) {
    if (this.link?.on) {
      this.link.ask('mile', ...m);
      return;
    }
    if (this.own.ask(this.me, '', m, this.time * 1000)) this.hear(this.own.told(), true);
  }

  private passed(quarters: number, mile: number) {
    const { sounds } = this.world;
    const ear = this.player.camera.position;
    this.left = SHOWN;
    if (quarters % 4) {
      training.cheer = `${CHEERS[quarters % 4]}${quarters > 4 ? ' more' : ''}`;
      sounds.play('cheer', ear, 1.12, 0.2 + 0.1 * (quarters % 4));
      return;
    }
    const seconds = Math.round(mile);
    this.due = seconds;
    this.wait = AGAIN_IN;
    this.ask('done', seconds);
    const place = scores.link ? this.place(seconds) : -1;
    training.cheer = `A mile in ${clock(seconds)}${place < 0 ? '' : `. That is place ${place + 1}. Stop to write your name`}`;
    if (place >= 0) this.best = this.best ? Math.min(this.best, seconds) : seconds;
  }
  private place(seconds: number) {
    return placeOf(scores.lists.mile ?? [], seconds, true);
  }
  /** Asks for the name once the runner stands still, because the letters of a name are steps, too. Then, and whenever somebody stands on the walker without stepping, there is the list. */
  private list(dt: number) {
    const { on } = training;
    const still = this.world.striding() === 0 && this.player.move.y === 0 && !training.now;
    this.idle = still ? this.idle + dt : 0;
    this.read -= dt;
    if (!scores.link) {
      this.best = 0;
      this.read = 0;
    }
    if (this.best && this.idle > REST && !scores.asks && this.world.fairly()) {
      const seconds = this.best;
      const place = this.place(seconds);
      this.best = 0;
      if (place >= 0)
        scores.ask('mile', seconds, `A mile in ${clock(seconds)}. That is place ${place + 1}!`, p => {
          this.fresh = p;
          this.read = READ;
          training.cheer = '';
        });
    }
    const rows: Row[] = scores.lists.mile ?? [];
    const shows = !!rows.length && !!scores.link && !scores.asks && (this.read > 0 || (on && this.idle > REST));
    if (!shows) {
      this.card.hidden = true;
      return;
    }
    if (this.read <= 0) this.fresh = -1;
    const key = JSON.stringify([rows, this.fresh]);
    if (key !== this.written) {
      this.written = key;
      this.card.innerHTML = '<b>The fastest mile</b><ol></ol>';
      this.card.lastElementChild!.append(
        ...rows.map(([name, s], i) => {
          const li = document.createElement('li');
          const a = document.createElement('span');
          const b = document.createElement('span');
          a.textContent = name;
          b.textContent = clock(s);
          li.append(a, b);
          if (i === this.fresh) li.className = 'me';
          return li;
        }),
      );
    }
    this.card.hidden = false;
  }
  /** News from the service, or from this page alone. The first news only say how things are. */
  hear(told: MileTold | null, alone = false) {
    const was = alone ? (this.told ?? { worn: [], last: -1, count: 0 }) : this.shared ? this.told : null;
    const { world, me } = this;
    this.shared = !alone;
    this.told = told;
    const worn = told?.worn ?? [];
    const fresh = told && was && told.count > was.count ? told.last : -1;
    const first = fresh >= 0 && !was!.worn.some(w => w[0] === fresh);
    world.crowd.crown(
      worn.map(w => w[0]),
      first ? fresh : -1,
    );
    if (fresh < 0) return;
    if (fresh === me) {
      this.due = 0;
      world.sounds.play('fanfare', this.player.camera.position);
      party(first ? 'A whole mile' : 'Another mile', first ? LINE : AGAIN);
    } else if (world.trainer) world.sounds.play('fanfare', world.trainer.at.clone().setY(world.trainer.at.y + 1.4));
  }
  /** The service is gone. The own crown stays, and those of the others go with them. */
  lost() {
    const mine = this.told?.worn.find(w => w[0] === this.me);
    this.own.load({ all: mine ? [{ who: mine[0], key: '', since: 0, best: mine[1] }] : [], count: 0 });
    this.told = null;
    this.heard = 0;
    this.hear(this.own.told(), true);
  }

  tick(dt: number) {
    this.time += dt;
    if (this.left > 0 && (this.left -= dt) <= 0) training.cheer = '';
    const { on } = training;
    if (on && !this.was) this.heard = 0;
    this.was = on;
    if (on && training.now && (this.heard -= dt) <= 0) {
      this.heard = STILL;
      this.ask('go');
      if (!this.best && !scores.asks) scores.start('mile');
    }
    if (this.due && (this.wait -= dt) <= 0) {
      this.wait = AGAIN_IN;
      this.ask('done', this.due);
    }
    this.player.quick = this.told?.worn.some(w => w[0] === this.me) ? QUICK : 1;
    this.list(dt);
  }
}
