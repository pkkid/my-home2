// Light dust on the floors and pollen on the driveway and the deck, and the clean strips in both. Where they are is in web/server/floors.ts, how they look is here. All floors share two small maps of the house, see cut.ts.
import * as THREE from 'three/webgpu';
import { AREAS, ASIDE, ENOUGH, flat, JOBS, KINDS, UPSTAIRS, type Job } from '../../server/floors';
import { left, type Mown } from '../../server/strips';
import { Cut, pieces, type Strip } from './cut';
import { tsl } from './tsl';
const {
  cameraPosition,
  dot,
  float,
  floor,
  fract,
  fwidth,
  hash,
  length,
  mix,
  mx_noise_float,
  positionViewDirection,
  normalView,
  smoothstep,
  step,
  uniform,
  vec2,
  vec3,
} = tsl;

const FILM = 0.08;
const DULL = 0.2;
const SPECKS = 0.95; // how much of the color of dust lies on a floor, how much rougher it gets, and how solid its particles are. The first two are the same everywhere: more film, or patches in it, looks like mold (owner)
const DUST: [number, number, number] = [0.42, 0.4, 0.37];
const LINT: [number, number, number] = [0.62, 0.61, 0.6];
const STRIPES = 0.26; // how much lighter and darker the strips on a rug are
const POLLEN: [number, number, number] = [0.33, 0.32, 0.185];
const COVER = 0.15; // on the driveway, and how much of it that hides
const ALGAE: [number, number, number] = [0.15, 0.165, 0.1];
const FILMY = 0.34; // the greenish film on the deck, and how much of the boards it hides
const WET = 45;
const AGE = 900; // seconds until washed asphalt or decking is dry again, and in one count of the time in the map: a small number is exact enough
/** Rooms with floors that get dusty, by the zones of the scene. */
const ROOMS = new Set(AREAS.map(a => a.zone).filter(Boolean));
const MARGIN = 0.12; // the dust goes on so far under the walls

export type Soil = 'floor' | 'rug' | 'drive' | 'deck' | '';
/** What gets dirty: floors and rugs of some rooms, the driveway, and the deck. */
export const soils = (id: string, room: { name: string; indoor: boolean }): Soil =>
  id === 'asphalt-driveway' && !room.indoor
    ? 'drive'
    : id === 'decking-composite-gray' && !room.indoor
      ? 'deck'
      : !ROOMS.has(room.name)
        ? ''
        : id.startsWith('floor-')
          ? 'floor'
          : id.startsWith('rug-')
            ? 'rug'
            : '';

const share = (x: any) => x.clamp(0, 1);

export class Grime {
  /** 0 hides all dust, for those who only want to look around. */
  readonly shown: any = uniform(1);
  readonly cuts: Record<Job, Cut>;
  private time = AGE;
  private now: any = uniform(new THREE.Vector2(0, 1));
  private last: Record<Job, number[] | null> = { floors: null, drive: null, deck: null };

  constructor(private renderer: THREE.WebGPURenderer) {
    const rooms = AREAS.filter(a => a.job === 'floors');
    const soil = rooms.map(a => {
      const [x0, y0] = flat(a.box[0], a.box[1], a.floor);
      const [x1, y1] = flat(a.box[2], a.box[3], a.floor);
      return [x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN];
    });
    const make = (j: Job, dense: number, more = {}) =>
      new Cut(KINDS[j].bounds, () => true, { kind: KINDS[j], dense, enough: ENOUGH, name: `clean ${j}`, ...more });
    this.cuts = {
      floors: make('floors', 72, { soil, parts: new Map(rooms.map((a, i) => [a.label, soil[i]])) }),
      drive: make('drive', 56, { half: true }),
      deck: make('deck', 56),
    };
    for (const j of JOBS) this.cuts[j].start(renderer);
  }
  tick(dt: number) {
    this.time += dt;
    this.now.value.set(this.time % AGE, Math.floor(this.time / AGE));
    for (const j of JOBS) this.cuts[j].tick(this.renderer, dt);
  }

  /** Cleans pieces of a floor. fresh: just now, and not long ago. Returns what got clean, in square meters. */
  clear(job: Job, strips: Strip[], fresh = true) {
    if (job !== 'floors') for (const s of strips) s.way = fresh ? [this.now.value.x, this.now.value.y] : [0, 0];
    return this.cuts[job].mow(this.renderer, strips);
  }
  /** What another visitor cleaned: x, y, heading, and 1 where they came down anew, again and again. */
  hear(job: Job, n: number[]) {
    const { all, last } = pieces(KINDS[job], n, this.last[job]);
    this.last[job] = last;
    this.clear(job, all);
  }
  /** All of it anew, from the service. */
  set(job: Job, { cut, old, whole = [] }: Mown) {
    const ages = old.flatMap(([many, age]) => Array<number>(many).fill(age));
    this.last[job] = null;
    this.cuts[job].start(this.renderer);
    const { all, last } = pieces(KINDS[job], cut, null, k => left(KINDS[job], ages[k] ?? 0));
    this.last[job] = last;
    for (let i = 0; i < all.length; i += 2000) this.clear(job, all.slice(i, i + 2000), false);
    for (const [part, age] of whole) this.cuts[job].finish(part, left(KINDS[job], age), true);
  }

  /** Small things lying about, one at most in every square: how much of a pixel they cover. size: of the squares, in meters. long, wide: of one thing, in meters. some: how many squares have one. */
  private bits(q: any, pixel: any, size: number, long: number, wide: number, some: number, seed: number) {
    const at = q.div(size);
    const cell = floor(at);
    const id = cell.x.add(cell.y.mul(2048)).add(seed);
    const a = hash(id);
    const b = hash(id.add(0.37e6));
    const c = hash(id.add(0.71e6));
    const turn = b.mul(6.283);
    const way = vec2(turn.cos(), turn.sin());
    const spot = fract(at).sub(vec2(a, c).mul(0.5).add(0.25)).mul(size);
    const along = dot(spot, way);
    const bow = along.mul(along).mul(c.sub(0.5).mul(1.2 / long));
    const across = dot(spot, vec2(way.y.negate(), way.x)).sub(bow);
    const r = a.mul(0.7).add(0.5);
    const w = r.mul(wide).max(pixel.mul(0.55));
    return smoothstep(w, w.mul(0.45), length(vec2(along.abs().sub(r.mul(long)).max(0), across)))
      .mul(share(r.mul(wide * 1.7).div(w)))
      .mul(step(fract(a.mul(17.3).add(c)), some)); // thinner than a pixel, it gets paler instead
  }

  /** Puts the dust on a floor. p: the place in the house. Returns its color and its roughness. */
  cover(kind: Soil, p: any, color: any, rough: any) {
    const eye = p.sub(vec3(cameraPosition.x, cameraPosition.z.negate(), cameraPosition.y));
    const far = length(eye).toVar();
    const flatly = share(dot(normalView, positionViewDirection)).oneMinus().pow(3);
    if (kind === 'drive') {
      const c = this.cuts.drive.at(p).toVar();
      const old = this.now.y.sub(c.y).mul(AGE).add(this.now.x.sub(c.x));
      const patches = mx_noise_float(p.xy.mul(0.9))
        .mul(0.3)
        .add(mx_noise_float(p.xy.mul(vec2(7, 5))).mul(0.22))
        .add(1)
        .toVar();
      const dirt = c.z.oneMinus().mul(this.shown).toVar();
      const wet = smoothstep(1, 0.35, old.div(WET).add(patches.sub(1).mul(0.6)))
        .mul(c.z)
        .mul(step(-1, old))
        .toVar();
      return {
        color: mix(color.rgb, vec3(...POLLEN), dirt.mul(patches).mul(COVER).mul(flatly.mul(0.5).add(1)).min(0.6)).mul(
          mix(1, 0.5, wet),
        ),
        rough: mix(rough.add(dirt.mul(0.08)), 0.27, wet.mul(0.8)),
      };
    }
    if (kind === 'deck') {
      const c = this.cuts.deck.at(p).toVar();
      const old = this.now.y.sub(c.y).mul(AGE).add(this.now.x.sub(c.x));
      const patches = mx_noise_float(p.xy.mul(1.3))
        .mul(0.35)
        .add(mx_noise_float(p.xy.mul(vec2(5, 11))).mul(0.25))
        .add(1)
        .toVar();
      const dirt = c.z.oneMinus().mul(this.shown).toVar();
      const wet = smoothstep(1, 0.35, old.div(WET).add(patches.sub(1).mul(0.6)))
        .mul(c.z)
        .mul(step(-1, old))
        .toVar();
      return {
        color: mix(color.rgb, vec3(...ALGAE), dirt.mul(patches).mul(FILMY).min(0.6)).mul(mix(1, 0.6, wet)),
        rough: mix(rough.add(dirt.mul(0.1)), 0.3, wet.mul(0.7)),
      };
    }
    const q = p.xy.add(vec2(step(UPSTAIRS, p.z).mul(ASIDE), 0)).toVar();
    const c = this.cuts.floors.at(q).toVar();
    const dirt = c.z.oneMinus().mul(this.shown).toVar();
    const pixel = length(fwidth(q)).mul(0.7).toVar();
    const on = q.add(20);
    const near = smoothstep(7, 3, far);
    const bits = share(
      this.bits(on, pixel, 0.021, 0.0004, 0.0009, 0.5, 11)
        .mul(0.75)
        .add(this.bits(on, pixel, 0.083, 0.006, 0.0006, 0.55, 5011))
        .add(this.bits(on, pixel, 0.29, 0.004, 0.003, 0.5, 91011).mul(0.6)),
    )
      .mul(near)
      .mul(dirt);
    let shade = mix(color.rgb, vec3(...DUST), dirt.mul(FILM).mul(flatly.mul(1.6).add(1)));
    // The pile of a rug lies the way the head went over it. Seen along that way it is lighter, and against it darker.
    if (kind === 'rug') {
      const from = eye.xy;
      const lean = dot(c.xy, from.div(length(from).max(0.01))).add(dot(c.xy, vec2(0.62, 0.78)).mul(0.45));
      shade = shade.mul(lean.mul(STRIPES).mul(this.shown).add(1));
    }
    return {
      color: mix(shade, vec3(...LINT), bits.mul(SPECKS)),
      rough: mix(rough, float(0.8), kind === 'rug' ? 0 : dirt.mul(DULL)),
    };
  }
}
