// The small sounds of living in a house: steps on whatever is under the feet, doors that catch, chairs that slide, and machines that hum close by.
import * as THREE from 'three/webgpu';
import { ROOMS } from '../house';
import { WOES } from '../needs';
import type { Hearing } from './hearing';
import { Cover } from './covers';
import type { Opening } from './openings';
import type { Picker } from './picker';
import type { Floor, SoundName, Sounds, Veil } from './sound';

/** What a floor sounds like, by its material. The first line that fits counts. */
const FLOORS: [RegExp, Floor][] = [
  [/^(rug-|mat-|carpet-|print-cat-runner|fabric-|plush-|cloth-|fleece-|knit-|leather-|velvet-)/, 'rug'],
  [/^(floor-garage|floor-concrete|floor-epoxy|concrete|metal-|enamel-|iron-)/, 'concrete'],
  [/^(tile-|floor-tile|floor-slate|granite-|marble-|quartz-|porcelain-|ceramic-)/, 'tile'],
  [/^(shingle-|roof-)/, 'roof'],
  [/^gravel-/, 'gravel'],
  [/^asphalt-/, 'asphalt'],
  [/^(paver|brick-|stone-|river-stone|fieldstone|coping-|mosaic-)/, 'paver'],
  [/^(decking-|paint-deck|poly-lumber|lumber-|timber-)/, 'deck'],
  [/^plywood-/, 'hollow'],
  [/^(ground-|soil-|wood-chips|leaf-|leaves-|petal-)/, 'grass'],
  [/^(floor-|wood-|paint-|vinyl-trim)/, 'wood'],
];
const PACE = 2.4;
const DOWN = new THREE.Vector3(0, -1, 0);
const NEAR = 15;
const vary = (much: number) => 1 + (Math.random() * 2 - 1) * much;

/** Whoever else walks around: their feet, and whether each one carries weight. */
export interface Walker {
  feet: THREE.Vector3;
  soles: { down: boolean; x: number; y: number; z: number }[];
}
export interface FoleyWorld {
  sounds: Sounds;
  picker: Picker;
  hearing: Hearing | null;
  zone: (p: THREE.Vector3) => string;
}

export class Foley {
  /** What was under the last step. For tests. */
  floor: Floor | '' = '';
  private high = 0;
  private walked = new Map<number, { down: boolean[]; since: number[]; high: number }>();
  constructor(private world: FoleyWorld) {}

  /** What the ground at a place sounds like. rose: how much higher or lower the last step was. */
  under(p: THREE.Vector3, rose = 0): Floor {
    const s = this.world.picker.aim(new THREE.Ray(new THREE.Vector3(p.x, p.y + 0.12, p.z), DOWN), 1);
    const id: string =
      ((s?.object as THREE.Mesh | undefined)?.material as THREE.Material | undefined)?.userData?.id ?? '';
    const zone = this.world.zone(new THREE.Vector3(p.x, p.y + 1, p.z));
    const kind = FLOORS.find(([fits]) => fits.test(id.replace(/^outside-/, '')))?.[1] ?? this.bare(zone);
    if (zone && /grass|gravel|paver|asphalt/.test(kind)) return this.bare(zone); // the edge of a room, where the ground under the house shows
    if (zone === 'shed' && (kind === 'wood' || kind === 'deck')) return 'hollow';
    return zone && Math.abs(rose) > 0.1 && Math.abs(rose) < 0.95 && (kind === 'wood' || /^mat-tread/.test(id))
      ? 'stairs'
      : kind; // indoors, a few treads at a time
  }
  /** What the floor of a room is made of, where nothing else says it. */
  private bare(zone: string): Floor {
    if (!zone) return 'grass';
    return ROOMS.tile.includes(zone) ? 'tile' : ROOMS.concrete.includes(zone) ? 'concrete' : 'wood';
  }
  private veil(p: THREE.Vector3): Veil | undefined {
    const v = this.world.hearing?.of(this.world.zone(new THREE.Vector3(p.x, p.y + 1, p.z)));
    return v && v.loud < 0.99 ? v : undefined;
  }

  /** The visitor's own foot comes down. pace: meters a second. left: which one. */
  step(feet: THREE.Vector3, yaw: number, pace: number, left: boolean) {
    const { sounds } = this.world;
    const rose = feet.y - this.high;
    this.high = feet.y;
    if (!sounds.awake) return;
    const run = THREE.MathUtils.clamp((pace - PACE) / 1.9, 0, 1);
    const side = left ? -0.12 : 0.12;
    const p = new THREE.Vector3(feet.x + Math.cos(yaw) * side, feet.y, feet.z - Math.sin(yaw) * side);
    sounds.play(
      (this.floor = this.under(feet, rose)),
      p,
      (1 + 0.05 * run) * vary(0.05),
      (0.45 + 0.55 * Math.min(1, pace / PACE) + 0.4 * run) * vary(0.16),
    );
  }
  /** Both feet, one shortly after the other. speed: how fast the visitor came down. */
  land(feet: THREE.Vector3, yaw: number, speed: number) {
    this.high = feet.y;
    const { sounds } = this.world;
    if (!sounds.awake) return;
    const loud = THREE.MathUtils.clamp(0.55 + speed * 0.3, 0.7, 2.2);
    const kind = (this.floor = this.under(feet));
    const at = (side: number) =>
      new THREE.Vector3(feet.x + Math.cos(yaw) * side, feet.y, feet.z - Math.sin(yaw) * side);
    sounds.play(kind, at(-0.13), 0.86 * vary(0.03), loud);
    const late = at(0.13);
    setTimeout(() => sounds.play(kind, late, 0.93 * vary(0.03), loud * 0.6), 45);
  }
  /** The steps of the others, when they are close enough to be heard. */
  others(dt: number, all: Iterable<[number, Walker]>, ear: THREE.Vector3) {
    if (!this.world.sounds.awake) return;
    const here = new Set<number>();
    for (const [who, w] of all) {
      here.add(who);
      if (w.feet.distanceToSquared(ear) > NEAR * NEAR) continue;
      let k = this.walked.get(who);
      const { soles } = w;
      if (!k) this.walked.set(who, (k = { down: soles.map(s => s.down), since: soles.map(() => 0), high: w.feet.y }));
      soles.forEach((s, i) => {
        k.since[i] += dt;
        if (s.down === k.down[i]) return;
        k.down[i] = s.down;
        if (!s.down || k.since[i] < 0.22) return;
        k.since[i] = 0;
        const p = new THREE.Vector3(s.x, w.feet.y, s.z);
        const rose = w.feet.y - k.high;
        k.high = w.feet.y;
        this.world.sounds.play(this.under(p, rose), p, vary(0.06), 0.7 * vary(0.18), this.veil(p));
      });
    }
    for (const who of this.walked.keys()) if (!here.has(who)) this.walked.delete(who);
  }

  /** Whether the hinges of the door in this doorway creak. Set by a chore. */
  creaks: (name: string) => boolean = () => false;
  /** A door that just moved. was: how far it was open before. */
  door(o: Opening, was: number) {
    if (!o.cfg.door) {
      this.thing(o, was);
      return;
    }
    if (!o.cfg.door || !o.parts.length || o.cfg.by || o.folds.length || Math.abs(o.t - was) > 0.3) return;
    const starts = (was === 0 || was === 1) && o.t !== was;
    const shut = o.t === 0 && was > 0;
    const slides = o.parts.every(p => p.slides);
    if (!starts && !shut) return;
    const box = new THREE.Box3().setFromObject(o.parts[0].object);
    const mid = box.getCenter(new THREE.Vector3());
    const play = (n: SoundName, rate: number, loud: number) => {
      this.world.sounds.play(n, mid, rate * vary(0.04), loud * vary(0.1), this.veil(mid));
    };
    if (slides) {
      if (starts)
        if (o.cfg.outdoors) play('glide', 1.1, 1);
        else play('roll', 1.05, 1);
      return;
    }
    mid.y = box.min.y + 0.95;
    const small = o.cfg.into ? 0.75 : 1;
    if (starts && was === 0) play('unlatch', o.cfg.outdoors ? 0.92 : 1.02, small);
    if (shut)
      play(
        'latch',
        (o.cfg.outdoors ? 0.86 : 1) * (o.hasty ? 0.84 : 1),
        small * (o.cfg.outdoors ? 1.3 : 1) * (o.hasty ? WOES.relaxed.bang : 1),
      );
    if (shut && o.hasty) play('thud', 0.7, 0.8);
    if (starts && this.creaks(o.name)) play('creak', was ? 0.93 : 1.04, 1);
  }
  /** Everything else that moves: shades, curtains, lids, and appliances. */
  private thing(o: Opening, was: number) {
    if (o.cfg.by || Math.abs(o.t - was) > 0.3) return;
    const starts = was === 0 || was === 1;
    const ends = o.t === o.target;
    const shut = ends && !o.t;
    if (!starts && !ends) return;
    const { say, cover } = o.cfg;
    const box = new THREE.Box3();
    if (o instanceof Cover)
      for (const m of o.meshes) box.union(m.geometry.boundingBox!.clone().applyMatrix4(m.matrixWorld));
    else box.setFromObject(o.parts[0]?.object ?? o.folds[0]?.meshes[0]);
    if (box.isEmpty()) return;
    const mid = box.getCenter(new THREE.Vector3());
    const veil = this.veil(mid);
    const play = (n: SoundName, rate: number, loud: number) =>
      this.world.sounds.play(n, mid, rate * vary(0.04), loud * vary(0.1), veil);
    if (cover) {
      // 1 is closed here
      const down = !!o.target;
      const has = (n: string) => cover.parts.some(p => p.endsWith(`/${n}`));
      if (cover.kind === 'slide') {
        if (starts) play(has('rings') ? 'rings' : 'drape', down ? 0.97 : 1.07, 1);
        return;
      }
      if (has('slats')) {
        if (starts) play(down ? 'blind-down' : 'blind-up', 1, 1);
        return;
      }
      if (starts) play('shade', down ? 0.95 : 1.08, 1);
      if (ends) {
        mid.y = down ? box.min.y : box.max.y;
        play('thud', 1.7, down ? 0.07 : 0.04);
      }
      return; // the bottom rail taps the sill
    }
    if (/umbrella/.test(say)) {
      if (starts) play(o.target ? 'umbrella-open' : 'umbrella-shut', 1, 1);
      return;
    }
    if (/fridge|freezer/.test(say)) {
      const rate = /beverage/.test(o.cfg.id) ? 1.12 : 1;
      if (starts && o.target) play('fridge-open', rate, 1);
      if (shut) play('fridge-shut', rate, 1);
      return;
    }
    if (/shower/.test(say)) {
      if (starts) play('slider', o.target ? 1.04 : 0.98, 1);
      if (ends) play('latch', 1.3, 0.3);
      return;
    }
    if (/dart/.test(say)) {
      if (starts && o.target) play('unlatch', 1.25, 0.6);
      if (shut) play('latch', 1.25, 0.5);
      return;
    }
    if (say === 'lid') {
      if (ends) play('lid', o.t ? 1.12 : 1, o.t ? 0.5 : 1);
      return;
    }
    const rate = /oven|grill/.test(say) ? 0.9 : 1.04;
    if (starts && o.target) play('hatch-open', rate, 1);
    if (shut) play('hatch-shut', rate, 1);
  }
  /** A chair starts to slide. Office chairs roll. */
  chair(item: string, at: THREE.Vector3, out: boolean) {
    const p = at.clone();
    const rolls = /gaming|office-chair|desk-chair/.test(item);
    const floor = this.under(p);
    const soft = floor === 'rug' ? 0.45 : 1;
    this.world.sounds.play(
      rolls ? 'roll' : 'scrape',
      p,
      (out ? 1.12 : 1.2) * vary(0.06),
      soft * (rolls ? 0.9 : 1),
      this.veil(p),
    );
  }
}
