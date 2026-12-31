// The house: its rooms with their shapes, light layers, probes, lamps, and doors, and the time of day.
// Rooms ("chunks") load one by one, nearest first, and only those that can be seen from where the visitor stands are drawn.
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import { Loading } from './loading';
import { Plan } from './plan';
import { Seen } from './view';
import { Lighting } from './lighting';
import { Day, type Fan } from './day';
import { Putting } from './putting';
import { DartRoom } from './dartroom';
import { Recital } from './recital';
import { load } from './files';
import { Warm } from './warm';
import { Atlas, ProbeVolume } from './layers';
import { ClockFace, darkens, daytime, halted, HouseClock } from './clock';
import { Ghost } from './ghost';
import { Gloss } from './gloss';
import { type Glance, Materials, type Room } from './materials';
import { type OpeningConfig, ease, Opening } from './openings';
import { Cover } from './covers';
import { Cushions } from './cushions';
import { Doorbell } from './doorbell';
import { Stink } from './stink';
import { Drapes } from './drapes';
import { Life } from './life';
import { Picker } from './picker';
import { ReflectionProbe } from './reflections';
import { FRET } from './duet';
import { switched } from './switched';
import { normal, type BathConfig, type ChunkConfig, type DoesConfig, type SceneConfig, type TvConfig } from './scene';
import { eyesOf } from './stature';
import { breathe, moved } from './still';
import { Flat } from './flat';
import { Tv } from './tv';
import { tsl } from './tsl';
import { on, START } from '../house';
import { Foley } from './foley';
import { Hearing } from './hearing';
import { Outdoors } from './outdoors';
import { Sounds } from './sound';
import { Bar } from './bar';
import { Carry, type Thing } from './carry';
import { Cook, type Shared } from './cooking';
import { burn, Fire } from './fire';
import { Hands } from './hands';
import { Arms } from './arms';
import { Landing } from './landing';
import { Contacts } from './contacts';
import type { Hold } from './limb';
import { Crowd, People, PEOPLE } from './people';
import { Desks } from './desks';
import { Breakers } from './breakers';
import { ShedLock } from './lock';
import { ChessTable } from './chess-table';
import { flow, Tap } from './water';
import { Telescope } from './telescope';
import { gild } from './crown';
import { Headset } from './headset';
import { Bed } from './bed';
import { Boards } from './boards';
import type { Closeup } from './controls';
import { Shoal } from './fish';
import { Sky } from './sky';
import { Cards } from './cards';
import { casters } from './casters';
import { Plants } from './plants';
import { Cut } from './cut';
import { Halo } from './halo';
import { Weeds } from './weeds';
import { Grass } from './grass';
import { Motor } from './motor';
import { Corn } from './corn';
import { Beds } from './beds';
import { Grime } from './grime';
import { Home } from './home';
import { Ladder } from './ladder';
import { Small } from './small';
import { type Tool } from './tools';
import type { Job } from '../../server/floors';
import { Mower } from './mower';
import { SwingSet } from './swings';
import { Wind } from './wind';
import { solid, type Seat, type Solid } from './player';
const { uniform } = tsl;

export type { SceneConfig } from './scene';

/** Something a visitor can use. reach: from how far, in meters. take: it can also be picked up. also: a second thing to do with it, with another key. */
export interface Usable {
  label: () => string;
  use: () => void;
  /** Only words. There is nothing to press. */
  note?: boolean;
  reach?: number;
  take?: Thing;
  /** Says nothing for a while, so that nothing hides the view. */
  silent?: () => boolean;
  also?: () => {
    label: string;
    use: () => void;
  } | null;
  /** Works with one free hand and without a step aside, so also while a tool is held. */
  quick?: boolean;
}
export type Finder = (at: THREE.Vector3) => Usable | null;

export interface Lever {
  lever: THREE.Object3D | null;
  rest: THREE.Quaternion;
  off: number;
  down: number;
  at: number;
  on: boolean;
  lamps: string[];
  fan: Fan | null;
}
export interface Chair {
  item: string;
  parts: THREE.Object3D[];
  rest: THREE.Vector3[];
  way: THREE.Vector3;
  t: number;
  out: boolean;
}
export interface Screen {
  cfg: TvConfig;
  tv: Tv;
  mesh: THREE.Mesh;
  /** Shows another channel. */
  next?: () => void;
}
/** What was made from the still things of a room: what stops visitors, what they can look at, and the shadows. Kept for moving furniture (src/dev/furniture.ts). */
export interface Kept {
  group: THREE.Group;
  root: THREE.Object3D;
  meshes: THREE.Mesh[];
  inner: THREE.Mesh[];
  fixed: THREE.Mesh[];
  still: THREE.Mesh[];
  firm: Solid | null;
  shades: THREE.Mesh[];
}

/** A room. state: how far it is loaded. have: the light layers that are in. late: its light changed while nobody could see it. */
export interface Chunk extends ChunkConfig {
  id: string;
  group: THREE.Group;
  state: 'away' | 'coming' | 'here';
  /** Light layers of lamps that are in. */
  lamps: Set<string>;
  have: Set<string>;
  box: THREE.Box3;
  busy: boolean;
  late: boolean;
  mirrored: ReflectionProbe[];
}

/** Whoever sits here can play the piano. */
export const BENCH = 'piano-bench';
const pause = (ms: number) => new Promise<void>(r => setTimeout(r, ms));
const at = new THREE.Vector3();
const slid = new THREE.Vector3();
const turn = new THREE.Quaternion();
const Z = new THREE.Vector3(0, 0, 1);

export class World {
  readonly loading = new Loading(this);
  readonly plan = new Plan(this);
  readonly view = new Seen(this);
  readonly light = new Lighting(this);
  readonly day = new Day(this);
  readonly putting = new Putting(this);
  readonly dartroom = new DartRoom(this);
  readonly recital = new Recital(this);

  readonly scene = new THREE.Scene();
  readonly shaders: Warm;
  readonly solids: Solid[] = [];
  readonly objects = new Map<string, THREE.Object3D>();
  readonly wind = new Wind();
  /** What gives way or stirs a little: soft seats and curtains. */
  readonly cushions = new Cushions(p => this.crowd.below(p));
  readonly drapes = new Drapes(this.wind);
  /** What happens by itself now and then. */
  life!: Life;
  /** The bell beside the front door. ringing: set by Share, tells the other visitors. */
  bell: Doorbell | null = null;
  ringing: () => void = () => {};
  readonly picker = new Picker();
  /** Window glass: one can look and point through it, but not throw. */
  readonly glazing = new Picker();
  readonly rooms = new Map<string, Room>();
  readonly gloss: Gloss;
  readonly ghost: Ghost;
  plants?: Plants;
  grass?: Grass;
  mower?: Mower;
  ladder?: Ladder;
  corn?: Corn;
  grime?: Grime;
  plots?: Beds;
  cfg!: SceneConfig;
  sky!: Sky;
  materials!: Materials;
  readonly kept = new Map<string, Kept>();
  /** Places that belong to a piece of furniture: where eyes go, where to stand up, which way to look. */
  readonly anchors: { item: string; points: THREE.Vector3[]; ways: THREE.Vector3[] }[] = [];
  uses = new Map<THREE.Object3D, Finder>();
  /** Whether the bulb of this lamp burned out. Set by a chore. */
  burnt: (lamp: string) => boolean = () => false;
  /** What is wrong with the gas of the grill or a fire, or nothing. Set by a chore. */
  dry: (what: string) => string = () => '';
  /** What a thing does without the chores. */
  usual(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    for (; o; o = o.parent) {
      const f = this.uses.get(o);
      if (f) return f(at);
    }
    return null;
  }
  /** Which way the walking keys point sideways, from -1 to 1. */
  striding = () => 0;
  /** The walker in the craft room, and where the limbs of whoever trains there are. */
  trainer: {
    at: THREE.Vector3;
    facing: number;
    limbs(): THREE.Vector3[] | null;
    plates(): { at: THREE.Vector3; tilt: number }[];
    bars(): Hold[] | null;
  } | null = null;
  /** What chores offer where the visitor looks, before anything else. The first answer counts. */
  readonly offers: ((o: THREE.Object3D | null, at: THREE.Vector3) => Usable | null)[] = [];
  /** Turns the view a part of the way toward a place. Set by the page. */
  gaze: (to: THREE.Vector3, k: number) => void = () => {};
  /** The visitor's hands, for chores. */
  get doing() {
    return this.hands_;
  }
  /** The fires, the bar, and the grill. shared: what the other visitors have to know about them, by name. */
  readonly fires = new Map<string, Fire>();
  readonly shared = new Map<string, Shared>();
  hands_!: Hands;
  bar: Bar | null = null;
  cook!: Cook;
  /** The visitor's character, and the seat they are in. */
  who = 0;
  perch: () => Seat | null = () => null;
  /** Set by the page, which moves them before the player. */
  readonly swings = new SwingSet(this);
  runs: Motor[] = [];
  readonly beds: { bed: Bed; eyes: { rest: THREE.Vector3; eye: THREE.Vector3 }[] }[] = [];

  readonly shoals: { item: string; chunk: string; at: THREE.Vector3; shoal: Shoal }[] = [];

  chunks = new Map<string, Chunk>();

  // chosen: a visitor decided, so the time of day does not

  chairs: Chair[] = [];
  hands: { object: THREE.Object3D; rest: THREE.Quaternion; hour: boolean }[] = [];
  /** The fans of the units outside. They always run, and stay out of the sun's maps, which would be drawn again in every frame for them. */
  coolers: { object: THREE.Object3D; rest: THREE.Quaternion; at: THREE.Vector3; id: string; angle: number }[] = [];
  /** What visitors can pick up, and how everything goes home. */
  readonly small = new Small(this);
  readonly home = new Home(this);
  /** Where visitors can write with chalk. */
  readonly boards = new Boards(this);
  /** What a chore does with the eyes close to it, such as the glass of an aquarium. It has the keys and the mouse meanwhile. There are several, of which one at most is busy. Setting one adds it. */
  private closeups: Closeup[] = [];
  private nearest: Closeup | null = null;
  get closeup() {
    return (this.nearest = this.closeups.find(c => c.busy) ?? this.nearest);
  }
  set closeup(c: Closeup | null) {
    if (c && !this.closeups.includes(c)) this.closeups.push(c);
    this.nearest = c;
  }
  readonly scope = new Telescope(this);
  readonly headset = new Headset(this);
  /** Which rooms have power. */
  readonly power = new Breakers(this);
  /** The lock on the shed, and the note with its code. */
  readonly lock = new ShedLock(this);
  /** For the chore, see boiler.ts. */
  boiler: { cfg: DoesConfig; find: (n: string) => THREE.Object3D } | null = null;
  readonly clock?: HouseClock;
  faces = new Map<string, ClockFace>();
  readonly openings: Opening[] = [];
  readonly taps: Tap[] = [];
  readonly sounds = new Sounds();
  foley!: Foley;
  private hearing: Hearing | null = null;
  private outdoors: Outdoors | null = null;
  private listened = 0;
  /** The visitor's own. */
  readonly arms = new Arms(this);
  readonly desks = new Desks(this);
  /** The board on the coffee table, once its room is loaded. */
  chess: ChessTable | null = null;

  carry!: Carry;
  contacts!: Contacts;
  crowd!: Crowd;

  calm = false;
  camera: THREE.Camera = new THREE.PerspectiveCamera();
  dirty = true;

  /** Settles when everything that can be loaded is in. */
  /** Set by the page: puts the visitor in a seat, says whether they sit, and whether something moving would push into them. */
  sit: (seat: Seat, left?: () => void) => void = () => {};
  seated: () => boolean = () => false;
  blocked: (s: Solid) => boolean = () => false;
  /** Whether another visitor sits there, and what happens to a seat when one of them sits down or gets up. */
  taken: (seat: string) => boolean = () => false;
  readonly holds = new Map<string, (on: boolean) => void>();

  constructor(
    readonly renderer: THREE.WebGPURenderer,
    readonly base: string,
    readonly quality: {
      shadow: number;
      probe: number;
      soft: boolean;
      grass: number;
      plants: number;
      gloss?: boolean;
      textures: number;
    },
  ) {
    this.gloss = new Gloss(!!quality.gloss);
    this.ghost = new Ghost(!!quality.gloss, quality.probe > 200 ? 1 : 0.7);
    this.shaders = new Warm(renderer, this.scene);
  }

  /** The camera where a visit begins. */
  get start() {
    const { start, cameras } = this.cfg;
    return [start, START].find(n => n && cameras[n]) ?? Object.keys(cameras)[0];
  }

  // ------------------------------------------------ loading

  /** Loads the whole house as it looks at the first time of day, so that nobody ever sees a room without its walls. Sharper pictures, the other times
   *  of day, and the lamps that are off come later, in the background. */
  async load(id: string, draw: () => void, progress: (share: number) => void) {
    this.loading.dir = `${this.base}/${id}`;
    const cfg = (this.cfg = switched(normal(await (await load(`${this.loading.dir}/scene.json`)).json())));
    const passes = !!cfg.clock && !!cfg.times[daytime()] && !halted();
    const start = passes ? daytime() : Object.keys(cfg.times)[0];
    this.sky = new Sky(this.renderer, this.scene, this.quality);
    this.sky.shadows.live = false;
    this.view.watch(cfg);
    this.layers();
    this.zones();
    this.makings();
    this.handling();
    this.gather();
    if (cfg.clock) (this as any).clock = new HouseClock(cfg.clock);
    this.listening();
    for (const [n, l] of Object.entries(cfg.lamps))
      this.day.lamps.set(n, { on: false, level: 0, color: tint(l.color), chosen: false });
    this.parts();
    this.day.time = { from: start, to: start, k: 1, next: '' };
    this.clock?.set(start, 0);
    if (passes) {
      this.clock!.join();
      this.day.greets = darkens();
    }

    const eye = toThree(cfg.cameras[this.start].eye);
    const house = [...this.chunks.values()];
    this.view.zone = this.plan.zoneAt(eye) || this.plan.outside.name;
    this.camera.position.copy(eye);
    this.day.suit(start, true);
    const jobs: Promise<unknown>[] = [
      this.loading.air(start),
      ...house.flatMap(c => [...this.loading.fetch(c), this.loading.glow(c, this.loading.unlit(c, false))]),
    ];
    jobs.push(...this.growing());
    let done = 0;
    for (const j of jobs) j.then(() => progress(++done / jobs.length));
    let here = false;
    const rest = Promise.all(jobs).finally(() => {
      here = true;
    });
    // What has arrived is drawn once right away, unseen, so that shaders are built while the rest is still on its way.
    await Promise.race([rest, this.loading.air(start)]);
    this.light.refresh();
    for (const a of this.light.atlases.values()) a.blank(this.renderer);
    while (!here) {
      this.loading.once(draw);
      await Promise.race([rest, pause(120)]);
    }
    await rest;
    this.hang();
    this.loading.ready.add(start);
    this.day.suit(start, true);
    this.view.look(eye, true);
    this.light.refresh();
    this.loading.background();
    void this.plants?.sharpen();
  }

  /** The stores for baked light, and how much of the color of daylight each one keeps. */
  private layers() {
    const { cfg } = this;
    for (const [n, v] of Object.entries(cfg.probes)) {
      const p = new ProbeVolume(n, v);
      p.lone = cfg.zones[n] ? !cfg.zones[n].indoor : false;
      this.light.volumes.set(n, p);
    }
    for (const [n, s] of Object.entries(cfg.atlases)) this.light.atlases.set(n, new Atlas(n, s));
    const colors = (where: 'in' | 'out') => (light: string) => {
      const [time, more = ''] = light.split('+');
      return (
        cfg.covers?.[more]?.color ??
        cfg.times[time]?.color?.[where] ??
        (where === 'in' ? cfg.daylight_color : cfg.daylight_color_out) ??
        1
      );
    };
    for (const [n, z] of Object.entries(cfg.zones))
      if (z.indoor)
        for (const l of [this.light.volumes.get(n), this.light.atlases.get(n)]) if (l) l.keep = colors('in');
    for (const c of Object.values(cfg.chunks))
      for (const z of c.zones)
        if (!cfg.zones[z].indoor)
          for (const l of [
            this.light.volumes.get(z),
            this.light.volumes.get(`${z}-open`),
            ...c.atlases.filter(a => !cfg.zones[a]?.indoor).map(a => this.light.atlases.get(a)),
          ])
            if (l) l.keep = colors('out');
    for (const [n, a] of this.light.atlases) if (n.endsWith('-in')) a.keep = colors('in');
  }

  /** Every room with its light and its reflections. */
  private zones() {
    const { cfg } = this;
    const all = new THREE.Box3();
    const probes = new Map<string, ReflectionProbe>();
    for (const [n, z] of Object.entries(cfg.zones))
      if (!z.mirror) {
        const [lo, hi] = this.plan.walls(n);
        const box = new THREE.Box3().setFromPoints([toThree(lo), toThree(hi)]);
        if (z.indoor) all.union(box);
        probes.set(
          n,
          new ReflectionProbe(
            this.renderer,
            n,
            toThree(z.eye),
            z.indoor ? box : null,
            this.quality.probe * (z.indoor || this.quality.probe < 256 ? 1 : 2),
            z.slope,
          ),
        );
      }
    for (const [n, z] of Object.entries(cfg.zones)) {
      const [lo, hi] = this.plan.walls(n);
      this.rooms.set(n, {
        name: n,
        indoor: !!z.indoor,
        volume: this.light.volumes.get(n)!,
        probe: probes.get(z.mirror ?? n) ?? [...probes.values()][0],
        lo: uniform(new THREE.Vector3(...(lo as [number, number, number]))),
        hi: uniform(new THREE.Vector3(...(hi as [number, number, number]))),
        rim: z.indoor && !z.closet ? this.plan.rim(n) : undefined,
      });
    }
    this.sky.indoors.min.value.set(all.min.x, -all.max.z, all.min.y);
    this.sky.indoors.max.value.set(all.max.x, -all.min.z, all.max.y);
    for (const p of probes.values()) p.update(this.renderer, this.scene);
  }

  /** Materials and what lives in the yard. */
  private makings() {
    const { cfg } = this;
    this.materials = new Materials(
      `${this.base}/materials`,
      this.plan.outside,
      Math.min(16, (this.renderer as any).getMaxAnisotropy?.() ?? 8),
      this.renderer,
      this.gloss,
      this.ghost,
    );
    this.materials.sky = this.sky;
    this.materials.wind = this.wind;
    this.materials.drapes = this.drapes;
    this.life = new Life(this, this.plan.outside, {
      free: (a, b) => {
        const way = b.clone().sub(a);
        const far = way.length();
        return !this.picker.aim(new THREE.Ray(a, way.normalize()), far);
      },
    });
    this.life.rest = this.calm;
    this.stink = new Stink(
      this.scene,
      this.putting.outline.light,
      this.sounds,
      p => !!this.plan.zoneAt(p),
      () => this.calm,
    );
    if (cfg.lawn)
      this.materials.cut = new Cut(cfg.lawn.area, (x, y) => !!this.grass?.open(x, y), undefined, cfg.stops?.own);
    if (cfg.lawn && on.chores) this.grime = this.materials.grime = new Grime(this.renderer);
    if (cfg.lawn && on.chores) this.plots = this.materials.beds = new Beds();
    if (cfg.stops) this.solids.push(barrier(cfg.stops));
  }

  /** What visitors carry, cook, and put down. */
  private handling() {
    const { cfg } = this;
    this.carry = new Carry(
      this.scene,
      this.materials,
      this.picker,
      this.sounds,
      p => this.plan.roomAt(p) ?? this.plan.outside,
      () => this.calm,
    );
    this.carry.aside = () => this.putting.aside();
    this.carry.glazing = this.glazing;
    this.contacts = new Contacts(cfg.pictures ?? {});
    this.carry.laid = t => this.putting.ground(t);
    this.carry.rested = (t, lost) => {
      this.putting.stray = { t, search: this.putting.retrieve(t, lost) };
    };
    this.carry.zones = (p, rides) =>
      rides ? this.plan.garage : p ? [this.plan.zoneAt(p) || this.plan.outside.name] : this.putting.hand;
    this.carry.stirs = () => this.sky.shadows.touch();
    this.carry.parent = (p, rides) => {
      if (!rides) return this.putting.holder(p);
      if (this.mower) this.carry.cup.copy(this.mower.cup);
      return this.mower?.root ?? null;
    };
    this.carry.eyes = () => eyesOf(this.who);
    this.carry.able = () => !!this.crowd.me?.armShape?.grips.has(FRET);
    this.arms.working = () => !!this.carry.pose && this.carry.pose.k > 0.2;
    this.arms.watch(this.carry.grip, this.carry.fist, this.carry.climber);
    this.hands_ = new Hands(this.carry, this.sounds, this.scene, () => this.camera as THREE.PerspectiveCamera);
    this.cook = new Cook(this.hands_, {
      seat: () => this.perch()?.id ?? '',
      fire: n => this.fires.get(n),
      lit: n => !!this.day.lamps.get(n)?.on,
      dry: n => this.dry(n),
      light: (n, on) => this.day.choose(n, on),
      shared: this.shared,
      garden: this.plan.outside,
      open: id => this.openings.find(o => o.cfg.id.startsWith(`${id}/`)),
    });
    this.putting.landing = new Landing(this.picker, (o, p) => this.putting.bears(o, p));
    this.scene.add(this.putting.outline.mesh);
  }

  /** The people in the house, and what they wear. */
  private gather() {
    const { solids, swings } = this;
    this.crowd = new Crowd(
      new People(
        `${this.base}/people`,
        this.renderer,
        this.plan.outside,
        Math.min(16, (this.renderer as any).getMaxAnisotropy?.() ?? 8),
        this.gloss,
      ),
      {
        scene: this.scene,
        get solids() {
          return swings.rests.length ? [...solids, ...swings.rests] : solids;
        },
        room: p => this.plan.roomAt(p) ?? this.plan.outside,
        moved: () => {
          if (!this.sky.shadows.live) this.sky.shadows.touch();
        },
        sag: this.cushions.sag,
        calm: () => this.calm,
        gold: async (light, who) => {
          const [band, plate] = await Promise.all(
            ['', '-sign'].map(s =>
              this.materials.get('metal-brass-polished', { atlas: null, room: light, own: `crown-${who}${s}` }),
            ),
          );
          return gild(band, plate);
        },
        headset: () => this.headset.set,
        thing: (kind, who) => {
          if (kind === 'dart') return this.dartroom.dartboard?.darts[0] ?? null;
          if (kind === 'bag') return this.corn?.sample(who) ?? null;
          const all = this.carry.things.filter(t => t.cfg.kind === kind && t !== this.carry.held);
          return (all.find(t => t.holder === who) ?? all[0])?.root ?? null;
        },
      },
    );
    PEOPLE.forEach((_, i) => {
      this.shared.set(`wear:${i}`, {
        start: '0',
        news: () => [this.crowd.wears[i]],
        hear: ([n]) => {
          this.crowd.change(i, n);
        },
      });
    }); // clothes from the closets
  }

  /** Sound, and the doorways it comes through. */
  private listening() {
    const { cfg } = this;
    if (cfg.gaps) {
      const zone = (p: THREE.Vector3) => this.plan.zoneAt(p) || 'outside';
      this.hearing = new Hearing(cfg.gaps, g =>
        this.openings.some(o => o.name === g.id)
          ? this.plan.gap(g.id)
          : g.door
            ? this.plan.gap(g.door)
            : +(g.a !== 'outside' && g.b !== 'outside'),
      );
      this.outdoors = new Outdoors(this.sounds, cfg.stops?.trunks ?? [], p => !!this.plan.zoneAt(p));
      this.sounds.veil = p => this.hearing!.of(zone(p));
    }
    this.foley = new Foley({
      sounds: this.sounds,
      picker: this.picker,
      hearing: this.hearing,
      zone: p => this.plan.zoneAt(p),
    });
  }

  /** The parts of the house, all still empty. */
  private parts() {
    const { cfg } = this;
    for (const [n, c] of Object.entries(cfg.chunks)) {
      const group = new THREE.Group();
      group.name = n;
      group.visible = false;
      this.scene.add(group);
      this.chunks.set(n, {
        ...c,
        id: n,
        group,
        state: 'away',
        lamps: new Set(),
        have: new Set(),
        box: c.zones.reduce((b, z) => {
          const [lo, hi] = this.plan.walls(z);
          return b.union(new THREE.Box3().setFromPoints([toThree(lo), toThree(hi)]));
        }, new THREE.Box3()),
        busy: false,
        late: true,
        mirrored: [...new Set(c.zones.map(z => this.rooms.get(z)!.probe))],
      });
    }
  }

  /** Plants, woods, and the lawn. Gives back what has to be loaded for them. */
  private growing(): Promise<unknown>[] {
    const { cfg } = this;
    const jobs: Promise<unknown>[] = [];
    const { outside } = this.plan;
    const open = this.light.volumes.get(`${outside.name}-open`);
    const garden: Room = open ? { ...outside, volume: open } : outside; // plants work out their own shade, so their light is that of a yard without plants
    if (cfg.plants?.length) {
      this.plants = new Plants(
        `${this.base}/plants`,
        this.sky,
        garden,
        this.wind,
        id => this.materials.get(id, { atlas: null, room: outside, own: 'bark' }),
        this.materials.loader,
        this.quality.plants,
      );
      this.scene.add(this.plants.group);
      for (const p of cfg.plants) jobs.push(this.plants.add(p));
    }
    for (const woods of cfg.woods ? [cfg.woods].flat() : [])
      jobs.push(
        Cards.load(`${this.base}/plants`, woods, this.materials.loader, this.sky, garden, this.wind).then(c => {
          this.scene.add(c.group);
        }),
      );
    if (cfg.plants?.length || cfg.woods) this.sky.shadows.live = !this.calm;
    if (cfg.lawn)
      jobs.push(
        this.loading.get('lawn.f16').then(b => {
          this.grass = new Grass(cfg.lawn!, b, this.sky, outside, this.wind, this.quality.grass, this.materials.cut);
          this.scene.add(this.grass.group);
          this.materials.cut?.ready(this.renderer);
          if (!on.chores) this.materials.cut?.tidy(this.renderer); // nobody has to mow, so it always is
          if (cfg.stops?.own && on.chores) {
            this.weeds = new Weeds(
              cfg.stops.own,
              this.grass,
              this.materials.cut!,
              this.sky,
              outside,
              this.wind,
              this.quality.grass,
            );
            this.scene.add(this.weeds.group);
          }
          this.life.dusk();
        }),
      );
    return jobs;
  }

  /** Tells every curtain which fan and which doors to the yard are in its room. */
  private hang() {
    this.life.street();
    const push = this.objects.get('doorbell/doorbell-push');
    if (push) {
      this.bell = new Doorbell(
        push,
        this.sounds,
        () => this.hearing && this.hearing.of(this.cfg.zone_of?.foyer ?? 'foyer'),
        () => this.ringing(),
      );
      const it: Usable = { quick: true, label: () => 'Ring the doorbell', use: () => this.bell!.press() };
      for (const [n, o] of this.objects) if (n.startsWith('doorbell/')) this.uses.set(o, () => it);
      this.uses.set(this.bell.target, () => it);
      this.picker.add(this.bell.target, [], [this.bell.target]);
    }
    const zone = (o: OpeningConfig) => this.cfg.zone_of?.[o.room] ?? o.room;
    const middle = (o: THREE.Object3D) => new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3());
    for (const o of this.openings)
      if (o instanceof Cover && o.line) {
        const fan = [...this.day.fans.values()]
          .map(f => ({ of: f, at: middle(f.object) }))
          .find(f => this.plan.zoneAt(f.at) === zone(o.cfg));
        this.drapes.add(
          o,
          o.line,
          fan
            ? {
                at: fan.at,
                get speed() {
                  return fan.of.speed;
                },
              }
            : null,
          this.openings
            .filter(d => d.cfg.outdoors && zone(d.cfg) === zone(o.cfg))
            .map(d => ({ open: () => d.open, at: middle(d.parts[0].object) })),
        );
      }
  }

  /** The joined shadows of still things. */
  shade(meshes: THREE.Mesh[]) {
    return casters(meshes, this.quality.shadow < 2048, this.small.spans);
  }

  /** The vacuum and the pressure washer, once their rooms are loaded, and the one this visitor holds. */
  readonly tools: Tool[] = [];
  get tool() {
    return this.tools.find(t => t.mine) ?? null;
  }
  /** Something else that a visitor can take, by a mesh that is easy to aim at. */
  /** What can be done with a part of the house. */
  useOf(o: THREE.Object3D, what: Finder) {
    this.uses.set(o, what);
  }
  aimAt(aim: THREE.Mesh, what: () => Usable | null) {
    this.picker.add(aim, [], [aim]);
    this.uses.set(aim, what);
  }
  /** Both hands are free again. climbs: what can be held on the ladder may stay. */
  empty(climbs = false) {
    if (this.carry.held && !(climbs && this.carry.held.kind.climbs)) this.putting.aside();
    this.dartroom.putDartsBack();
  }
  /** Whether chores may be done now. Set by the page. */
  fairly: () => boolean = () => true;
  /** Tells the others what was cleaned. Set by Share. */
  strips: (job: Job, n: number[]) => void = () => {};
  /** Tells them that a part of it, or the lawn, is done. */
  finished: (job: Job | 'lawn', part: number) => void = () => {};
  /** The zone the visitor is in. */
  get where() {
    return this.view.zone;
  }

  private weeds?: Weeds;
  halos = new Map<string, Halo>();

  /** What a visitor can do with the thing they are looking at. */
  fromSeat(): Usable | null {
    return this.cook?.toast() ?? this.swings.action ?? this.perched();
  }
  /** Set by woes.ts: whether this visitor slams doors now, and what else can be done from a seat. */
  slams: () => boolean = () => false;
  perched: () => Usable | null = () => null;
  private stink: Stink | null = null;
  /** For tests. */
  get smells() {
    return this.stink?.counts;
  }
  /** Takes the hands away from what they do at this seat: from the keys of the piano, or the skewer from the fire. Returns whether they are still on their way. */
  lift() {
    return (this.recital.piano?.mine && this.recital.piano.lift()) || !!this.cook?.lift();
  }
  /** vertex: which point of it was hit. Without it, small things do not count. */
  /** The blankets of the kids' beds are part of their room's still shapes. Aiming at them still means the bed. */
  readonly blankets: { box: THREE.Box3; sit: Finder }[] = [];
  private onCovers(at: THREE.Vector3): Usable | null {
    const b = this.seated() ? null : this.blankets.find(b => b.box.containsPoint(at));
    const q = b?.sit(at);
    return q ? { ...q, reach: 2.2 } : null;
  }
  /** The seats of some furniture: where the eyes are, and which way one looks. */
  seatsOf(items: RegExp) {
    return this.anchors
      .filter(a => items.test(a.item))
      .flatMap(a => a.ways.map((way, k) => ({ way, eye: a.points[k * 2] })));
  }
  usable(o: THREE.Object3D | null, at: THREE.Vector3, vertex = -1): Usable | null {
    if (this.tool) {
      for (; o; o = o.parent) {
        const u = this.uses.get(o)?.(at);
        if (u) return u.quick ? { ...u, take: undefined, also: undefined } : null;
      }
      return null;
    }
    if (/^(toast|pizza|nibbles)$/.test(this.carry.held?.cfg.kind ?? ''))
      for (let q = o; q; q = q.parent)
        if (
          this.openings.some(
            w => /^kitchen-(microwave|toaster-oven|air-fryer)\//.test(w.cfg.id) && w.parts.some(p => p.object === q),
          )
        )
          return null; // a snack fresh from there: E eats it
    for (const f of this.offers) {
      const q = f(o, at);
      if (q) return q;
    }
    if (o && vertex >= 0) {
      const q = this.small.offer(o, vertex, at, (o, at) => this.usable(o, at));
      if (q) return q;
    }
    for (; o; o = o.parent) {
      const f = this.uses.get(o);
      if (f) return f(at);
    }
    return this.onCovers(at) ?? this.chess?.offer(at) ?? this.scope.offer(at);
  }

  get eyes() {
    return this.camera;
  }
  get still_() {
    return this.calm;
  }
  /** Holds plants still, for visitors who asked for less motion. */
  still() {
    this.calm = this.cushions.rest = this.drapes.rest = true;
    if (this.life) this.life.rest = true;
    this.wind.amount.value = 0;
    if (this.sky) this.sky.shadows.live = false;
  }

  /** Opens or closes the doors to the outside, or everything whose name fits. */
  setDoor(open: boolean, which?: RegExp) {
    for (const o of this.openings)
      if (which ? which.test(o.cfg.id) : o.cfg.outdoors) {
        o.target = o.t = open ? 1 : 0;
        o.place();
        this.dirty = true;
      }
    this.sky.shadows.touch();
    this.view.hide();
  }

  /** Something was moved by hand: light, shadows, and what stands behind doors have to catch up. */
  stir() {
    this.dirty = true;
    this.sky.shadows.touch();
    this.view.hide();
  }

  // the outer walls always keep the sun out

  // ------------------------------------------------ every frame

  private waiting = false;
  /** After every frame: what was left out of the sun's maps throws its shadow once it can be drawn. */
  after() {
    if (!this.shaders.missed || this.waiting) return;
    this.waiting = true;
    this.shaders.then(() => {
      this.waiting = false;
      this.sky.shadows.touch();
    });
  }
  update(dt: number, camera: THREE.PerspectiveCamera) {
    const eye = camera.position;
    this.light.lag = THREE.MathUtils.lerp(this.light.lag, dt, 0.15);
    this.camera = camera;
    this.view.look(eye);
    this.putting.hand[0] = this.view.zone;
    this.putting.outline.tick(dt);
    if ((this.loading.since += dt) > 0.3) {
      this.loading.since = 0;
      this.loading.survey();
    }
    this.view.cover(eye);
    this.view.drawn++;
    this.view.spare = 1;
    camera.updateMatrixWorld();
    this.view.echoes.tick();
    this.view.glances(camera, dt);
    this.wind.tick(dt);
    this.plants?.update(eye);
    this.grass?.update(camera);
    this.weeds?.update(camera);
    this.day.tick(dt);
    this.cooling(dt, eye);
    this.sliding(dt);
    this.life.tick(dt, eye);
    this.stink?.tick(dt, this.crowd.icky(), eye);
    this.bell?.tick(dt);
    this.drapes.tick(dt);
    if (this.cushions.tick(dt)) this.sky.shadows.touch();
    for (const s of this.shoals)
      if (
        (!this.calm || s.shoal.food.length) &&
        this.view.seen.has(this.chunks.get(s.chunk)!) &&
        s.at.distanceTo(eye) < 7
      )
        s.shoal.tick(dt);
    this.mowing();
    for (const { bed, eyes } of this.beds)
      if (bed.tick(dt)) {
        bed.meshes.forEach(moved);
        this.sky.shadows.touch();
        for (const s of eyes) bed.carry(s.rest, s.eye);
      }
    this.dartroom.tick(dt, camera);
    this.recital.piano?.tick(dt, eye);
    this.recital.ukulele?.tick(dt, eye);
    this.putting.fetches();
    burn(dt, this.putting.outline.light.value);
    this.burning(dt, eye);
    this.hands_.tick(dt);
    this.cook.tick(dt);
    flow(dt);
    for (const t of this.taps) t.tick(dt);
    this.sounds.hear(camera);
    this.listen(dt, eye);
    this.materials.steam.value = THREE.MathUtils.damp(
      this.materials.steam.value,
      this.taps.some(t => t.steam) ? 1 : 0,
      0.09,
      dt,
    );
    this.clocks(dt);
    const on = this.day.screens.find(s => s.tv.on);
    if (on && on.tv.tick(dt, eye.distanceTo(toThree(on.cfg.center))) && !this.dirty) this.light.refresh(true);
    this.power.tick(dt);
    this.lock.tick(dt);
    this.desks.tick(dt);
    this.chess?.tick(dt, eye);
    this.boards.tick(dt);
    this.corn?.tick(dt, eye);
    this.swinging(dt);
    this.materials.shade.value = THREE.MathUtils.damp(this.materials.shade.value, this.light.dimming(), 3.2, dt);
    this.view.lightOf();
    for (const { mesh } of this.view.mirrors) {
      const g = (mesh.material as THREE.Material).userData.eyes as Glance;
      if (g.open || g.zone === this.view.zone) g.ring = ring(mesh, g.ring);
    }
    this.place();
    this.sky.shadows.inside = !!this.cfg.zones[this.view.zone]?.indoor;
    this.relight(camera);
  }

  /** The fans of the outdoor units. */
  private cooling(dt: number, eye: THREE.Vector3) {
    for (const f of this.coolers) {
      const far = f.at.distanceTo(eye);
      const runs = this.power.has('outside');
      this.sounds.hold(f.id, 'hum', f.at, runs && !!this.sounds.awake && far < 14);
      if (far > 40 || !runs) continue;
      f.angle = (f.angle + dt * (this.calm ? 0.8 : 27)) % (Math.PI * 2);
      f.object.quaternion.copy(f.rest).multiply(turn.setFromAxisAngle(Z, f.angle));
    }
  }

  /** Chairs on their way out from a table, or back. */
  private sliding(dt: number) {
    for (const c of this.chairs) {
      const goal = c.out ? 1 : 0;
      if (c.t !== goal) {
        if (c.t === 1 - goal) this.foley.chair(c.item, c.parts[0].getWorldPosition(new THREE.Vector3()), c.out);
        c.t += Math.sign(goal - c.t) * Math.min(Math.abs(goal - c.t), dt / 0.7);
        c.parts.forEach((o, i) => {
          o.position.copy(c.rest[i]).addScaledVector(c.way, ease(c.t));
          o.updateMatrixWorld(true);
        });
        this.contacts.slide(c.item, slid.copy(c.way).multiplyScalar(ease(c.t)));
        this.sky.shadows.touch();
      }
    }
  }

  /** Where the mower stands, for the light on it and the sun's shadows. */
  private mowing() {
    if (this.mower) {
      const p = this.mower.at;
      const home = this.view.shedded;
      this.plan.garage.splice(
        0,
        9,
        ...(home ? ['shed'] : ['shed', 'outside', ...(this.plan.beside('garage', p) ? ['garage'] : [])]),
      );
    }
    const drives = !!this.mower?.stirs;
    if (drives) this.sky.shadows.touch();
    this.sky.shadows.follows = drives && this.mower!.riding ? this.mower!.at : null;
  }

  /** Fires. Their light flickers on everything around them. */
  private burning(dt: number, eye: THREE.Vector3) {
    for (const [n, f] of this.fires) {
      const l = this.day.lamps.get(n)!;
      const far = f.middle.distanceTo(eye);
      if (
        f.tick(
          dt,
          l.on,
          far < 16 &&
            [...this.view.seen].some(c =>
              c.zones.includes(this.cfg.zone_of?.[this.cfg.lamps[n].room ?? ''] ?? this.cfg.lamps[n].room ?? ''),
            ),
          this.calm,
        ) &&
        !this.dirty
      )
        this.light.refresh(true);
    }
  }

  /** The hands and digits of all clocks. */
  private clocks(dt: number) {
    if (this.clock) {
      this.clock.tick(dt);
      for (const h of this.hands)
        h.object.quaternion
          .copy(h.rest)
          .multiply(turn.setFromAxisAngle(Z, -(h.hour ? this.clock.hour : this.clock.minute)));
      for (const [k, f] of this.faces)
        if (!k.endsWith('true'))
          f.show(k.startsWith('lcd') || this.power.shows(k.split('|')[1]) ? this.clock.digits : '', this.clock.half);
    }
  }

  /** Everything that opens. */
  private swinging(dt: number) {
    let swung = false;
    for (const o of this.openings) {
      const was = o.t;
      if ((o.cfg.by && !this.power.has(o.cfg.room)) || !o.tick(dt, this.blocked)) continue;
      this.foley.door(o, was);
      if (!o.folds.length) {
        swung = true;
        continue;
      }
      this.sky.shadows.touch();
      for (const f of o.folds)
        for (const m of f.meshes) {
          moved(m);
          if (o.t === o.target) this.picker.refresh(m);
        }
    }
    for (const m of this.runs) m.tick(dt, this.power.has('garage'));
    if (swung) {
      this.dirty = true;
      this.sky.shadows.touch();
      this.view.hide();
    }
  }

  /** One large job in a frame is enough: shadows, light, or a reflection. */
  private relight(camera: THREE.PerspectiveCamera) {
    const eye = camera.position;
    if (this.sky.shadows.update(this.scene, camera, this.shaders.patient)) this.light.pause++;
    else this.light.pause = 0;
    if (this.sky.shadows.idle) {
      /* a test skips time */
    } else if (this.dirty) {
      const was = this.light.mixed < 1 ? this.light.exposureAt(eye) : 0;
      this.light.refresh();
      if (was) this.light.shift *= this.light.exposureAt(eye) / was;
    } else if (
      this.light.lagging() &&
      !(this.day.slow && this.day.time.k < 1 && ++this.day.turn_ % 2 && this.light.capture())
    )
      this.light.brighten(this.shaders.patient);
    else if (!this.light.pause || this.light.pause > 2) {
      this.light.pause = 0;
      this.light.capture();
    }
  }

  /** What can be heard from here. A few times a second is enough. */
  private listen(dt: number, eye: THREE.Vector3) {
    const { hearing, sounds, foley } = this;
    if (!hearing || !sounds.awake) return;
    foley.others(dt, this.crowd.guests(), eye);
    if ((this.listened += dt) < 0.2) return;
    const since = this.listened;
    this.listened = 0;
    for (const o of this.openings)
      if (o instanceof Cover && !o.cfg.cover!.group)
        for (const t of this.taps)
          if (t.on && t.cfg.room === o.cfg.room) {
            const b = this.cfg.baths?.find(b => b.room === t.cfg.room);
            const k = b && bathes(b, eye) ? 0 : o.shut;
            sounds.cover(t.cfg.id, { loud: 1 - 0.25 * k, clear: 1 - 0.35 * k });
          } // a drawn shower curtain keeps some of the sound
    hearing.listen(eye, this.plan.zoneAt(eye) || 'outside');
    sounds.cover();
    this.outdoors!.tick(
      since,
      eye,
      hearing.of('outside'),
      this.cfg.times[this.day.timeName].stars ? 'night' : this.day.timeName === 'early' ? 'early' : 'day',
      this.calm,
    );
    const near = (id: string, name: 'filter' | 'fridge', at: THREE.Vector3, zone: string) => {
      const v = hearing.of(zone);
      const far = Math.max(at.distanceTo(eye), v.far);
      sounds.hold(id, name, at, this.power.has(zone) && far < (sounds.holds(id) ? 3.4 : 3) && v.loud > 0.5);
    }; // machines that only show up close, and not through a floor
    for (const s of this.shoals) near(`${s.item} filter`, 'filter', s.at, this.plan.zoneAt(s.at));
    for (const [n, f] of this.fridges) near(n, 'fridge', at.set(f[0], f[2] + 0.4, -f[1]), this.plan.zoneAt(at));
  }

  /** Everything that hums like a fridge, by its name. */
  private get fridges() {
    return (this.humming ??= Object.entries(this.cfg.placed ?? {}).filter(([n]) =>
      /(^|-)(fridge|freezer)(-\d+)?$/.test(n),
    ));
  }
  private humming?: [string, number[]][];

  /** The people in windows and black screens, right before the picture. */
  mirrored(camera: THREE.PerspectiveCamera) {
    this.ghost.draw(this.renderer, this.scene, camera, this.crowd?.everybody() ?? []);
  }
  /** Works out where everything is. Once before a picture is enough for all its passes, so three does not do it by itself. */
  place() {
    this.arms.place(this.camera);
    breathe();
    this.scene.matrixWorldAutoUpdate = false;
    (this.flat ??= new Flat(this.scene, this.renderer, () => this.view.whole)).place();
  }
  private flat?: Flat;
}

/** Invisible walls from a list of corners. */
export function walls(rings: number[][][], low: number, high: number) {
  const p: number[] = [];
  for (const r of rings)
    r.forEach((a, i) => {
      const b = r[(i + 1) % r.length];
      for (const [q, z] of [
        [a, low],
        [b, low],
        [b, high],
        [a, low],
        [b, high],
        [a, high],
      ] as [number[], number][])
        p.push(q[0], q[1], z);
    });
  return p;
}
/** Whether a place is in a tub or under a shower. */
export const bathes = ({ low, high }: BathConfig, p: THREE.Vector3) =>
  p.x > low[0] && p.x < high[0] && -p.z > low[1] && -p.z < high[1] && p.y > low[2] && p.y < high[2];
export function plain(points: number[]) {
  const g = new THREE.BufferGeometry();
  const v: number[] = [];
  for (let i = 0; i < points.length; i += 3) v.push(points[i], points[i + 2], -points[i + 1]);
  g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  return solid([new THREE.Mesh(g)], null);
}
/** What stops visitors although nothing shows: the edge of the grounds and tree trunks. Steps up to the deck carry them. */
function barrier(s: NonNullable<SceneConfig['stops']>) {
  const round = (x: number, y: number, r: number) =>
    Array.from({ length: 8 }, (_, i) => [x + r * Math.cos((i * Math.PI) / 4), y + r * Math.sin((i * Math.PI) / 4)]);
  return plain([
    ...walls([s.edge], -5, 9),
    ...s.trunks.flatMap(([x, y, z, r]) => walls([round(x, y, r)], z - 0.4, z + 2.4)),
    ...s.steps,
  ]);
}

// the nearer room first

/** The corners of a flat upright thing in the world. */
export function ring(mesh: THREE.Mesh, to = [0, 1, 2, 3].map(() => new THREE.Vector3())) {
  const { min, max } = mesh.geometry.boundingBox!;
  const flat = max.x - min.x < max.z - min.z;
  to.forEach((p, i) => {
    const right = i === 1 || i === 2;
    p.set(
      flat ? (min.x + max.x) / 2 : right ? max.x : min.x,
      i > 1 ? max.y : min.y,
      flat ? (right ? max.z : min.z) : (min.z + max.z) / 2,
    );
    mesh.localToWorld(p);
  });
  return to;
}

/** Lamp color at a brightness of one, matching pipeline/bl/lights.py. */
function tint(hex: string) {
  const c = new THREE.Color(hex);
  const l = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
  return c.multiplyScalar(1 / l);
}
