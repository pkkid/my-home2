// Sees what the visitor does, and lets it count for their needs and for the chores. The activities themselves know nothing of it. The numbers are in needs.ts.
import { UNPARKED } from '../server/chores';
import { PARKED } from '../server/lawn';
import type { Chores } from './chores';
import type { Player } from './engine/player';
import type { World } from './engine/world';
import { bathing } from './housework/washing';
import { training } from './upkeep/elliptical';
import { reading } from './upkeep/reader';
import { needs, slumber, type Moment, type Pastime } from './needs';

const EVERY = 0.5; // seconds between two looks
const BITES: Record<string, Moment> = {
  drink: 'sip',
  glass: 'sip',
  tumbler: 'sip',
  bowl: 'spoonful',
  plate: 'dinner',
  burger: 'burger',
  smore: 'smore',
  mug: 'coffee',
  apple: 'fruit',
  banana: 'fruit',
  toast: 'toast',
  pizza: 'pizza',
  nibbles: 'fries',
  popsicle: 'popsicle',
};
const ACRE = 700; // square meters of lawn, until the page has measured it

export class Living {
  private since = 0;
  private mown: number | null = null;
  private told = -1;
  private areas: { id: string; name: string; zone: string; x: number; y: number; z: number }[];
  private at = '';
  private outside = false;
  constructor(
    private world: World,
    private player: Player,
    private chores: Chores,
  ) {
    const { cfg, carry } = world;
    const places = cfg.places ?? [];
    this.areas = places.map(p => {
      const id = p.camera.replace(/^go-/, '');
      const [x, y, z] = cfg.cameras[p.camera].eye;
      return { id, name: p.name, zone: cfg.zone_of?.[id] ?? id, x, y, z };
    });
    if (carry)
      carry.eaten = t => {
        const what = /^berry-/.test(t.cfg.item)
          ? 'sparkling'
          : /^popcorn-/.test(t.cfg.item)
            ? 'popcorn'
            : BITES[t.cfg.kind];
        if (what) needs.did(what);
      };
    chores.measure('lawn', () => {
      const { cut } = world.materials;
      const share = cut?.share ?? null;
      return share !== null && share >= 1 && !cut!.finished(PARKED) ? UNPARKED : share;
    });
  }

  /** The name of a place, from the `places` of the house. */
  name(place: string) {
    return place === 'yard'
      ? 'Yard'
      : place === 'house'
        ? 'Indoors'
        : (this.areas.find(a => a.id === place)?.name ?? '');
  }
  /** Whether the visitor is there. */
  here(place: string) {
    return place === 'yard' ? this.outside : place === this.at;
  }

  /** played: seconds of this visit. Nothing counts on the first screen or after Esc. */
  tick(dt: number, played: boolean) {
    this.chores.tick(dt);
    if (!played || (this.since += dt) < EVERY) return;
    const { world } = this;
    const p = this.player.camera.position;
    const zone = world.plan.zoneAt(p) || 'outside';
    const spot = this.areas
      .filter(a => a.zone === zone)
      .map(a => ({ a, far: Math.hypot(a.x - p.x, a.y + p.z, (a.z - p.y) * 3) }))
      .sort((a, b) => a.far - b.far)[0];
    this.outside = zone === 'outside';
    this.at = spot?.a.id ?? zone;
    needs.pass(this.since, this.doing(zone), world.day.timeName === 'night');
    this.since = 0;
    this.mow();
  }
  private doing(zone: string) {
    const { world, player } = this;
    const out: Pastime[] = [];
    const p = player.camera.position;
    const seat = player.settled && !world.mower?.riding && !world.ladder?.busyHere ? player.seatNow : null;
    if (seat && !seat.stands) out.push(slumber.now ? 'sleep' : 'sit');
    if (world.headset.on) {
      if (world.headset.playing) out.push('party');
    } else if (world.desks.busy) {
      if (world.desks.busy.pc?.playing) out.push('pc');
    } else if (world.chess?.busy || /\b(tiles|letters|rails)\b/.test(document.body.className)) out.push('chess');
    else if (world.recital.piano?.mine && world.recital.piano.playing) out.push('piano');
    else if (world.recital.ukulele?.busy) out.push('ukulele');
    else if (world.dartroom.darts?.state === 'out') out.push('darts');
    else if (world.corn?.on && world.corn.side >= 0) out.push('cornhole');
    else if (
      world.day.screens.some(
        ({ tv, cfg }) =>
          tv.on &&
          (world.plan.zoneAt(p.clone().set(cfg.center[0], cfg.center[2], -cfg.center[1])) || 'outside') === zone,
      )
    )
      out.push('tv');
    if (training.now) out.push('training');
    if (reading.now) out.push('reading');
    if (bathing.now) {
      out.push(bathing.now.kind);
      if (bathing.soap > 0) out.push('washing');
    }
    return out;
  }
  /** Only whoever sits on the mower mows. New grass is hard work, wherever it is. Grass that was set anew by the service is nobody's work. */
  private mow() {
    const {
      mower,
      materials: { cut },
    } = this.world;
    if (!cut) return;
    const riding = !!mower?.riding;
    const same = cut.told === this.told;
    if (riding && same && this.mown !== null && cut.mown > this.mown)
      this.chores.work('lawn', (cut.mown - this.mown) / (cut.size || ACRE));
    this.mown = riding ? cut.mown : null;
    this.told = cut.told;
  }
}
