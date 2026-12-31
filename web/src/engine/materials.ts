// Builds browser materials from the same materials/<id>/material.json files Blender uses.
import * as THREE from 'three/webgpu';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { NEAR_LAYER, PERSON_LAYER } from './camera-layers';
import { load } from './files';
import type { Cut } from './cut';
import type { Drapes } from './drapes';
import { grows, type Beds } from './beds';
import { soils, type Grime } from './grime';
import { still, stir, touch } from './still';
import { tsl } from './tsl';
import { surfacePoint, toHouse } from './coords';
import { dimmed, pressing, spread, through } from './edges';
import { Echo } from './mirrors';
import type { Ghost } from './ghost';
import type { Gloss } from './gloss';
import { poolWater } from './pool';
import type { Sky } from './sky';
import type { Wind } from './wind';
import { type Atlas, ProbeVolume } from './layers';
import { Lender } from './lend';
import { ReflectionProbe } from './reflections';
const {
  attribute,
  modelWorldMatrix,
  positionGeometry,
  cameraPosition,
  cameraProjectionMatrix,
  cameraViewMatrix,
  screenSize,
  dFdx,
  dFdy,
  mx_noise_float,
  vec2,
  cameraWorldMatrix,
  clamp,
  dot,
  float,
  fwidth,
  length,
  mix,
  normalMap,
  normalView,
  normalWorld,
  normalWorldGeometry,
  positionViewDirection,
  positionWorld,
  reflect,
  output,
  reflector,
  roughness,
  smoothstep,
  sqrt,
  step,
  texture,
  uniform,
  uv,
  vec3,
  vec4,
} = tsl;

export interface Spec {
  id: string;
  kind?: string;
  color?: string;
  roughness?: number;
  metallic?: number;
  roughness_range?: [number, number];
  normal_strength?: number;
  translucency?: number;
  /** The color of the light that comes through, on top of the color of the cloth. */
  through?: string;
  /** How much light cloth lets through to its other side, for moving things outdoors. */
  thin?: number;
  files?: Record<string, string>;
  packed?: string[];
  small?: string[];
  milky?: number;
  laps?: {
    pitch: number;
    bottom: number;
    depth: number;
  };
  /** Rows of shingles, and their color on average, for when they are too far away to tell apart. */
  courses?: { pitch: number; average: string };
  size_m?: number[];
  /** Breaks up the repeating of large grounds. The size of a patch in meters. */
  untile?: number;
  sheen?: number;
  sheen_color?: string;
  screen_reflections?: boolean;
  /** How strongly it mirrors the room, 1 if missing. For a floor that takes up much of the picture in front of a sunny window: path traced it shows less than this. */
  shine?: number;
  sun?: { direction: number[]; irradiance: number[] };
  sky_irradiance_up?: number[];
  /** Water: how much of each color a meter of it swallows. */
  absorb_per_m?: number[];
}
/** A part of the scene with its own light probes and reflections. lo and hi are its walls, in house axes. */
export interface Room {
  name: string;
  indoor: boolean;
  volume: ProbeVolume;
  probe: ReflectionProbe;
  lo: any;
  hi: any;
  /** Where the room ends toward the outdoors: x and y of the house, far away on sides with another room behind them. */
  rim?: { lo: any; hi: any };
}
/** Where a surface is. rim: part of it looks outdoors, like a window frame, and takes the light from there. mixed: it stands between the room and another place, like a door, so each pixel picks its side. other: that place, if it is not outdoors. */
export interface Pane {
  way: THREE.Vector3;
  low: THREE.Vector3;
  high: THREE.Vector3;
  /** For a curtain with a shade behind it: which one, and in z how far down that is. No light comes through above. */
  shade: string;
  rail: THREE.Vector3;
  /** Its line in the list of what stirs, see drapes.ts. 0 hangs still. */
  line?: number;
}
export interface Place {
  /** Never mirrors the last picture: the blades of a fan would show the bright shades below them as torn white patches. */
  dull?: boolean;
  atlas: Atlas | null;
  room: Room;
  mixed?: boolean;
  /** Under 1 for a door right below a lamp: the light out there was measured a meter in front of it, where it comes from behind the door, so its direction counts less. */
  even?: number;
  other?: Room;
  /** The plane of the doorway between room and other, where the box around the room is not enough to tell them apart. way points to the other. */
  doorway?: { id: string; at: THREE.Vector3; way: THREE.Vector3 };
  lamp?: string;
  /** The water of a pool, see pool.ts. */
  pool?: boolean;
  own?: string;
  /** A material of its own that still shares its shader, for things whose color changes. */
  tag?: string;
  picture?: any;
  pane?: boolean;
  wind?: Wind;
  rim?: boolean;
  /** Part of a shade or a curtain: the way out of its window, and the corners of the hole in the wall, in house coordinates. */
  cloth?: Pane;
  /** A floor that goes on into the next room without a step or another material: reflections change softly from one room to the other there. at and way: the line between them, half: how long it is to each side, most: how much of the other room there is on that line. */
  beside?: {
    room: Room;
    at: THREE.Vector3;
    way: THREE.Vector3;
    half: number;
    most: number;
  };
  /** Another picture in place of the material's own, such as a page of music. It may change at any time. */
  sheet?: { id: string; now: () => THREE.Texture };
}

const share = (x: any) => clamp(x, 0, 1);
const luminance = (c: any) => dot(c, vec3(0.2126, 0.7152, 0.0722));

/** Adds reflections only. The stock environment node would also add diffuse light, which the layers already have. */
class RadianceNode extends (THREE as any).LightingNode {
  constructor(private node: any) {
    super();
  }
  setup(builder: any) {
    builder.context.radiance.addAssign(this.node);
  }
}

class HouseMaterial extends THREE.MeshStandardNodeMaterial {
  reflection: any = null;
  setupEnvironment() {
    return this.reflection ? (new RadianceNode(this.reflection) as any) : null;
  }
}

/** A picture that is shown small from far away and sharp from close by. enough: from how many meters on the small copy looks just as good. */
interface Picture {
  now: Promise<THREE.Texture>;
  /** What it shows now. */
  shown?: THREE.Texture;
  nodes: any[];
  /** Materials that borrow it. */
  users: Set<Lender>;
  open?: () => Promise<THREE.Texture>;
  enough: number;
  small?: THREE.Texture;
  sharp?: THREE.Texture;
  bytes: number;
  busy: boolean;
  /** Distance to the visitor. */
  far: number;
}
/** One number for everything that asks for it, so that three.js keeps it in one place. */
const numbers = new WeakMap<object, Record<string, any>>();
const shared = (of: any, name: string) => {
  let n = numbers.get(of);
  if (!n) numbers.set(of, (n = {}));
  return (n[name] ??= uniform(of[name]));
};
const loaders = new WeakMap<object, KTX2Loader>(); // one for all: each brings its own workers
const BLEND = 1.2; // meters over which the reflections of one room change to those of the next, see beside
const PIXELS = 650;
const AHEAD = 1.5; // pixels a meter fills one meter away, on a full screen, and how many meters early the sharp picture is fetched

/** Whether a mirror can be seen, and where it hangs. */
export interface Glance {
  open: boolean;
  zone?: string;
  ring?: THREE.Vector3[];
  /** Told each time the mirror was drawn, and with which camera. */
  after?: (frame: any, camera: THREE.Camera) => void;
}

export class Materials {
  /** The sun, for cloth that it shines through. Set it before anything is built. */
  sky?: Sky;
  /** What stirs the curtains. Set it before anything is built. */
  drapes?: Drapes;
  /** What moves the water of the pool. Set it before anything is built. */
  wind?: Wind;
  /** Where the lawn has been mown. Set it before the ground is built. */
  cut?: Cut;
  /** Dust and pollen. Set it before anything is built. */
  grime?: Grime;
  beds?: Beds;
  private specs = new Map<string, Promise<Spec>>();
  private textures = new Map<string, Picture>();
  private cache = new Map<string, Promise<THREE.Material>>();
  /** How much window panes darken the view, so that a bright garden is not washed out from indoors. Photographers do the same. */
  readonly shade: any = uniform(0);
  /** How fogged the shower glass is, from 0 to 1. */
  readonly steam: any = uniform(0);
  readonly lampGlow = new Map<string, any>();
  readonly loader: KTX2Loader;

  constructor(
    private base: string,
    private outside: Room,
    private anisotropy: number,
    renderer: THREE.WebGPURenderer,
    private gloss?: Gloss,
    private ghost?: Ghost,
  ) {
    let l = loaders.get(renderer);
    if (!l) loaders.set(renderer, (l = new KTX2Loader().detectSupport(renderer)));
    this.loader = l;
  }

  async spec(id: string, dull = false): Promise<Spec> {
    if (dull) return { ...(await this.spec(id)), screen_reflections: false };
    if (!this.specs.has(id))
      this.specs.set(
        id,
        load(`${this.base}/${id}/material.json`).then(r => r.json()),
      );
    return this.specs.get(id)!;
  }

  /** A picture, as a node. Large ones start as a small copy, and turn sharp when the visitor comes near. */
  private async map(id: string, file: 'color' | 'surface', at: any, give: Lender | null) {
    const spec = await this.spec(id);
    const key = `${id}/${file}`;
    const small = spec.small?.includes(file);
    const { untile, size_m = [1, 1] } = spec;
    const open = (url: string) =>
      this.loader.loadAsync(`${this.base}/${url}.ktx2`).then(t => {
        t.wrapS = t.wrapT = THREE.RepeatWrapping;
        t.anisotropy = this.anisotropy;
        return t as THREE.Texture;
      });
    let m = this.textures.get(key);
    if (!m) {
      const made: Picture = (m = {
        now: open(small ? `${key}-small` : key),
        nodes: [],
        users: new Set(),
        enough: 0,
        bytes: 0,
        busy: false,
        far: Infinity,
      });
      this.textures.set(key, m);
      if (small) {
        made.open = () => open(key);
        made.now
          .then(t => {
            made.small = t;
            const { width, height } = t.image as any;
            made.enough = PIXELS / Math.min(width / size_m[0], height / size_m[1]);
          })
          .catch(() => {});
      }
    }
    const pic = m;
    pic.shown = await pic.now;
    const node = give ? give.picture(`map.${file}`, () => pic.shown!, at) : texture(pic.shown, at);
    if (give) pic.users.add(give);
    else pic.nodes.push(node);
    return untile
      ? this.scattered(
          node,
          at,
          size_m.map(v => v / untile),
        )
      : node;
  }

  /** Large grounds: the same picture lies at another offset in every patch, and the patches melt into each other where the pictures agree, so no repeating shows. */
  private scattered(map: any, at: any, [x, y]: number[]) {
    const where = mx_noise_float(at.mul(vec2(x, y)))
      .mul(0.5)
      .add(0.5)
      .mul(8)
      .toVar();
    const k = where.floor().toVar();
    const dx = dFdx(at).toVar();
    const dy = dFdy(at).toVar();
    const spot = (i: any) => at.add(vec2(i.mul(3).sin(), i.mul(7).sin()).mul(0.5));
    const a = map.sample(spot(k)).grad(dx, dy).toVar();
    const b = map
      .sample(spot(k.add(1)))
      .grad(dx, dy)
      .toVar();
    return mix(a, b, smoothstep(0.2, 0.8, where.sub(k).sub(a.rgb.sub(b.rgb).dot(vec3(0.1)))));
  }

  /** Says how far away the nearest thing of each material is. Pictures nobody mentions are far away. */
  distances(of: Map<string, number>) {
    for (const [key, m] of this.textures) m.far = of.get(key.slice(0, key.lastIndexOf('/'))) ?? Infinity;
  }
  /** The distance from which on a material needs no sharp picture, with some room to walk. */
  reach(id: string) {
    let far = 0;
    for (const f of ['color', 'surface']) {
      const m = this.textures.get(`${id}/${f}`);
      if (m?.open) far = Math.max(far, m.enough + AHEAD);
    }
    return far;
  }
  /** Whether something close by still shows its small copy. */
  get blurred() {
    return [...this.textures.values()].some(m => m.busy || this.wants(m));
  }
  private wants(m: Picture) {
    return !!m.open && !m.busy && !m.sharp && m.far < m.enough + AHEAD;
  }
  private swap(m: Picture, t: THREE.Texture) {
    m.now = Promise.resolve(t);
    m.shown = t;
    for (const n of m.nodes) n.value = t;
    if (m.nodes.length) stir();
    for (const g of m.users) if (g.material) touch(g.material);
  }

  /** Fetches the sharp picture that is missed most, or returns null if none is. room: bytes of graphics memory for all of them together. */
  sharpen(room: number): Promise<void> | null {
    let best: Picture | null = null;
    for (const m of this.textures.values())
      if (this.wants(m) && (!best || m.far / m.enough < best.far / best.enough)) best = m;
    if (!best) return null;
    const m = best;
    m.busy = true;
    return m.open!()
      .then(t => {
        const { width, height } = t.image as any;
        m.sharp = t;
        m.bytes = width * height * ((t as any).isCompressedTexture ? 4 / 3 : 16 / 3);
        this.swap(m, t);
        // What was left behind goes back to its small copy when memory runs short, the farthest first.
        let used = 0;
        const left: Picture[] = [];
        for (const q of this.textures.values()) {
          used += q.bytes;
          if (q.sharp && q.far > q.enough + AHEAD * 2) left.push(q);
        }
        for (const q of left.sort((a, b) => b.far - a.far)) {
          if (used <= room) break;
          used -= q.bytes;
          const old = q.sharp!;
          q.sharp = undefined;
          q.bytes = 0;
          this.swap(q, q.small!);
          old.dispose();
        }
      })
      .finally(() => {
        m.busy = false;
      });
  }
  /** Graphics memory of all sharp pictures, in bytes. */
  get heavy() {
    let n = 0;
    for (const m of this.textures.values()) n += m.bytes;
    return n;
  }

  /** Picks indoor or outdoor surroundings per pixel, so both sides of a door are lit correctly. */
  private bySide(room: Room, point: any, inside: any, outside: any) {
    const lo = step(room.lo, point);
    const hi = step(point, room.hi);
    return mix(outside, inside, lo.x.mul(lo.y).mul(lo.z).mul(hi.x).mul(hi.y).mul(hi.z));
  }

  /** Reflections were photographed from one spot, which does not see what a sofa hides from the floor behind it.
   *  The light grid knows how much light reaches this place from the side the ray goes to, so the picture is scaled to
   *  that. Dull surfaces, which reflect everything at once, use the light on them alone. */
  private reflect(room: Room, light: any, spot: any, sharp = false, black = false) {
    const way = ReflectionProbe.way(roughness).toVar();
    const here = luminance(room.volume.irradiance(spot, toHouse(way))).div(Math.PI);
    const there = luminance(room.probe.radiance(float(1), way).rgb);
    // A surface that is almost black beside so much light stands behind a wall, like the garage side of a door frame that belongs to the foyer.
    const hid = smoothstep(0.004, 0.04, luminance(light).div(here.mul(Math.PI).add(1e-9)));
    const fit = clamp(here.div(there.add(1e-7)), 0, room.indoor ? 1.6 : 1.1).mul(hid);
    let shine: any = room.probe.radiance(roughness, way).mul(mix(1, fit, smoothstep(0.05, 0.25, roughness)));
    if (sharp && this.gloss?.enabled) {
      const smooth = mix(cameraViewMatrix.mul(vec4(normalWorldGeometry, 0)).xyz, normalView, 0.1).normalize();
      const way = cameraWorldMatrix.mul(
        vec4(reflect(positionViewDirection.negate(), smooth), 0),
      ).xyz /* tiny bumps would tear the picture apart */;
      const seen = this.gloss.trace(positionWorld.add(normalWorldGeometry.mul(0.006)), way, roughness).toVar();
      // A dull floor never mirrors a window as a hard bright shard (owner: white splotches). The room's probe already holds its glow, so what is found there may only be a little brighter than that.
      shine = mix(shine, seen.rgb.min(shine.mul(1.25).add(smoothstep(0.24, 0.14, roughness).mul(1e3))), seen.a);
    }
    if (black && this.ghost) shine = this.ghost.over(shine);
    return mix(shine, light.div(Math.PI), smoothstep(0.4, 0.75, roughness)).mul(
      smoothstep(0.0, 0.1, dot(normalView, positionViewDirection)),
    ); // slivers seen edge-on would sparkle
  }

  /** The soft dark line under each overlapping board. The light map is too coarse to hold it. */
  private laps(l: { pitch: number; bottom: number; depth: number }, z: any, up: any) {
    const at = z.sub(l.bottom).div(l.pitch);
    const below = float(1).sub(at.fract()).mul(l.pitch);
    const mean = (l.depth * (1 - l.depth / (2 * l.pitch))) / (2 * l.pitch);
    const shade = float(1)
      .sub(float(0.5).mul(float(1).sub(below.div(sqrt(below.mul(below).add(l.depth ** 2))))))
      .div(1 - mean);
    // Far away a board is thinner than a pixel, and the average is all that can be seen.
    return mix(
      mix(shade, 1, smoothstep(0.2, 0.6, fwidth(at))),
      mix(0.45, 0.95, smoothstep(0.004, 0.014, length(fwidth(positionWorld)))),
      smoothstep(0.4, 0.8, up.abs()),
    );
  }

  /** Pass own for things that cannot share, such as mirrors, which each reflect from their own place. */
  async get(id: string, at: Place): Promise<THREE.Material> {
    const key = [
      id,
      at.atlas?.name ?? 'moving',
      at.room.name,
      at.mixed ? `mixed-${at.other?.name ?? ''}-${at.doorway?.id ?? ''}-${at.even ?? 1}` : '',
      at.lamp ?? '',
      at.own ?? '',
      at.pane ? 'pane' : '',
      at.rim ? 'rim' : '',
      at.wind ? 'wind' : '',
      at.cloth
        ? `cloth ${[at.cloth.way, at.cloth.low, at.cloth.high].flatMap(v => v.toArray()).map(v => v.toFixed(2))} ${at.cloth.shade}`
        : '',
      at.sheet?.id ?? '',
      at.beside ? `beside-${at.beside.room.name}` : '',
      at.tag ?? '',
      at.dull ? 'dull' : '',
      at.pool ? 'pool' : '',
    ].join('|');
    if (!this.cache.has(key))
      this.cache.set(
        key,
        this.build(id, at).then(m => {
          m.userData.id = id;
          return m.userData.reflector ? m : still(m);
        }),
      );
    return this.cache.get(key)!;
  }

  private bulbs = new Map<string, THREE.Material[]>();
  /** How brightly the bulbs, shades, and screens of a lamp glow. */
  glow(lamp: string, r: number, g: number, b: number) {
    const v = this.lampGlow.get(lamp)?.value;
    if (!v || (v.x === r && v.y === g && v.z === b)) return;
    v.set(r, g, b);
    for (const m of this.bulbs.get(lamp) ?? []) touch(m);
  }
  /** The first material of every kind, whose shader the others borrow. */
  private firsts = new Map<string, THREE.Material>();

  private async build(id: string, at: Place): Promise<THREE.Material> {
    const s = await this.spec(id, at.dull);
    const has = s.packed ?? [];
    const { room, other, picture, lamp } = at;
    if (at.pool && this.sky && this.wind) {
      const m = poolWater(s, room, this.sky, this.wind);
      m.userData.over.userData.id = `${id}-surface`;
      still(m.userData.over);
      return m;
    }
    const metal = (s.metallic ?? 0) >= 0.5;
    const lawn = id === 'ground-lawn' && !!this.cut;
    const shower = id.startsWith('glass-shower');
    if (at.own || picture || s.kind === 'mirror' || !(room.volume instanceof ProbeVolume))
      return this.compose(id, at, null);
    const give = new Lender();
    const m = await this.compose(id, at, give);
    const made = give.settle(
      m,
      [
        s.kind,
        metal,
        has.includes('color'),
        has.includes('surface'),
        !!s.files?.roughness,
        !!s.files?.normal,
        !!at.atlas && !metal,
        !!at.rim && !!room.rim,
        !!at.mixed,
        !!other,
        !!at.doorway,
        !!at.pane,
        !!at.wind,
        !!at.cloth,
        !!s.sheen,
        !!s.screen_reflections,
        s.shine !== undefined,
        /^screen-black/.test(id),
        room.indoor,
        other?.indoor,
        !!room.probe.box,
        !!at.beside,
        !!at.beside?.room.probe.box,
        at.beside?.room.indoor,
        !!other?.probe.box,
        !!this.outside.probe.box,
        this.grime && at.atlas ? soils(id, room) : '',
        this.beds && !room.indoor ? grows(id, !!at.wind) : '',
        s.untile || s.laps || s.courses || s.milky !== undefined || s.thin || lawn || shower ? id : '',
      ].join(),
      this.firsts,
    );
    if (lamp) this.bulbs.set(lamp, [...(this.bulbs.get(lamp) ?? []), made]);
    return made;
  }

  /** give: what differs from others of its kind goes through it. Without it the material keeps its shader to itself. */
  private async compose(
    id: string,
    { dull, atlas, room, mixed, even = 1, other, doorway, lamp, picture, pane, wind, rim, cloth, sheet, beside }: Place,
    give: Lender | null,
  ) {
    const s = await this.spec(id, dull);
    const own = (name: string, v: any) => (give ? give.number(name, () => v) : tsl.own(v));
    const given = (name: string, of: any, k: string) => (give ? give.number(name, () => of[k]) : shared(of, k));
    const soil = this.grime && atlas ? soils(id, room) : '';
    let yard = this.outside;
    if (give) {
      room = give.room('room', room);
      other = other && give.room('other', other);
      yard = give.room('yard', yard);
    }
    if ((s.metallic ?? 0) >= 0.5) atlas = null; // a light map holds diffuse light only, and metal has none: it would be black
    const has = s.packed ?? [];
    const bumpy = !!s.files?.normal;
    const outside = other ?? yard;
    const pick = (point: any, of: (r: Room) => any) =>
      !mixed
        ? of(room)
        : doorway
          ? mix(
              of(room),
              of(outside),
              step(
                0,
                dot(point.sub(toHouse(given('door.at', doorway, 'at'))), toHouse(given('door.way', doorway, 'way'))),
              ),
            )
          : this.bySide(room, point, of(room), of(outside));

    if (s.kind === 'mirror') {
      const m = new THREE.MeshBasicNodeMaterial();
      const r = (reflector as any)({ resolutionScale: 1, bounces: false, samples: 4 });
      const drawn = uniform(0);
      const base = r.reflector;
      const from = base.getVirtualCamera.bind(base);
      base.getVirtualCamera = (c: THREE.Camera) => {
        const v = from(c);
        v.layers.disable(NEAR_LAYER);
        v.layers.enable(PERSON_LAYER);
        v.userData.mirror = eyes;
        return v;
      };
      // A mirror nobody can see keeps its last picture. World decides (glances).
      const before = base.updateBefore.bind(base);
      const eyes: Glance = { open: false };
      base.updateBefore = (f: any) => {
        if (!eyes.open) return false;
        const now = pressing();
        const got = before(f);
        drawn.value = now;
        if (got !== false) eyes.after?.(f, base.getVirtualCamera(f.camera));
        return got;
      };
      m.userData.eyes = eyes;
      const echo = (m.userData.echo = new Echo(base, before, eyes));
      m.colorNode = echo
        .color(
          spread(r.rgb, drawn),
          pick(toHouse(surfacePoint.add(positionViewDirection.transformDirection(cameraWorldMatrix).mul(0.25))), q =>
            q.probe.radiance(float(0)),
          ).rgb,
        )
        .mul(own('color', new THREE.Color(s.color)));
      m.userData.reflector = r;
      return m;
    }
    if (s.kind === 'glass') {
      const m = new THREE.MeshBasicNodeMaterial({ transparent: true, side: THREE.DoubleSide, depthWrite: false });
      (m as any).isGlass = true;
      const facing = clamp(dot(normalView, positionViewDirection).abs(), 0, 1);
      const p = toHouse(surfacePoint.add(positionViewDirection.transformDirection(cameraWorldMatrix).mul(0.25)));
      // Two sides of a pane mirror. Glass over a picture gets less: the shine of the room knows nothing of what stands in the way.
      const hazy = id.startsWith('glass-shower'); // a panel with two faces of its own
      const shine = float(0.04)
        .add(float(0.96).mul(float(1).sub(facing).pow(5)))
        .mul(own('shine', hazy ? 1 : id === 'glass-clear' && !pane ? 0.5 : 1.9));
      const all = pane
        ? float(1)
            .sub(float(1).sub(shine).mul(float(1).sub(this.shade)))
            .toVar()
        : shine;
      const all_ = pick(p, r => r.probe.radiance(float(0))).rgb;
      const seen = this.ghost && s.milky === undefined && !hazy ? this.ghost.over(all_) : all_;
      m.colorNode = pane ? seen.mul(shine.div(all)) : seen;
      m.opacityNode = all;
      if (s.milky !== undefined) {
        // stained and hazy glass: what stands behind it is a blur in its color, so the light from there is enough
        const tint = has.includes('color')
          ? (await this.map(id, 'color', uv(0), give)).rgb
          : own('color', new THREE.Color(s.color ?? '#ffffff'));
        const away = positionViewDirection.negate().transformDirection(cameraWorldMatrix);
        const behind = toHouse(surfacePoint.add(away.mul(0.25)));
        const sharp = pick(behind, r => r.probe.radiance(float(0.35), away)).rgb;
        const soft = pick(behind, r => r.volume.irradiance(behind, toHouse(away.negate())))
          .div(Math.PI)
          .add(pick(p, r => r.volume.irradiance(p, toHouse(away.negate()))).div(Math.PI))
          .mul(0.5);
        const cover = id.startsWith('glass-stain') ? 1 : hazy ? s.milky : 0.72 + 0.28 * (1 - s.milky);
        const both = float(1)
          .sub(
            float(1)
              .sub(all)
              .mul(1 - cover),
          )
          .toVar();
        if (s.milky < 0.3 && !hazy) {
          // clear enough to see through: it multiplies the picture behind it with its color. The storm pane beside it has the reflections
          // The eye gets used to a green yard or a warm lamp behind it and still sees the glass in its own color.
          const hue = sharp.add(soft.mul(0.03));
          const even = mix(vec3(1), vec3(luminance(hue)).div(hue.max(1e-4)).clamp(0.4, 2.5), 0.85);
          m.colorNode = through(tint.mul(even).mul(mix(vec3(1), soft.div(sharp.max(1e-4)).min(1), s.milky)), soft);
          (m as any).isTint = true;
          m.blending = THREE.CustomBlending;
          m.blendSrc = THREE.DstColorFactor;
          m.blendDst = THREE.ZeroFactor;
          m.blendSrcAlpha = THREE.ZeroFactor;
          m.blendDstAlpha = THREE.OneFactor;
          m.opacityNode = float(1);
          return m;
        }
        m.colorNode = tint
          .mul(id.startsWith('glass-stain') ? soft : hazy ? soft.mul(0.6) : mix(sharp, soft, s.milky))
          .mul(id.startsWith('glass-stain') ? dimmed(soft) : 1)
          .mul(cover)
          .mul(float(1).sub(all))
          .add((m.colorNode as any).rgb.mul(all))
          .div(both);
        m.opacityNode = both;
        if (!id.startsWith('glass-shower')) return m;
      }
      if (id.startsWith('glass-shower')) {
        // a running shower fogs it a little, more toward the top
        const fog = this.steam.mul(smoothstep(-0.3, 1.0, share(p.z.sub(room.lo.z).div(2.4)))).mul(0.42);
        const haze = pick(p, r =>
          r.volume.irradiance(p, toHouse(positionViewDirection.transformDirection(cameraWorldMatrix))),
        )
          .div(Math.PI)
          .mul(0.9);
        const had: any = m.opacityNode;
        const both = float(1)
          .sub(float(1).sub(had).mul(float(1).sub(fog)))
          .toVar();
        m.colorNode = (m.colorNode as any).rgb.mul(had).mul(float(1).sub(fog)).add(haze.mul(fog)).div(both.max(0.001));
        m.opacityNode = both;
      }
      return m;
    }

    const m = new HouseMaterial();
    const black = /^screen-black/.test(id);
    m.name = id;
    m.shadowSide = THREE.DoubleSide;
    m.color.set(s.color ?? '#ffffff');
    m.roughness = s.roughness ?? 0.5;
    m.metalness = s.metallic ?? 0;
    if (has.includes('color'))
      m.colorNode = (
        sheet && give ? give.picture('map.color', sheet.now, uv(0)) : await this.map(id, 'color', uv(0), give)
      ).mul(own('color', m.color)) as any;
    if (id === 'ground-lawn' && this.cut) {
      const at = toHouse(surfacePoint);
      m.colorNode = (m.colorNode as any).mul(this.cut.shine(this.cut.at(at).toVar(), at));
    } // stripes, far beyond the last blades
    if (has.includes('surface')) {
      // red and green: bump direction, blue: roughness
      const t = await this.map(id, 'surface', uv(0), give);
      const [lo, hi] = s.roughness_range ?? [0, 1];
      if (s.files?.roughness) m.roughnessNode = t.b.mul(own('rough.more', hi - lo)).add(own('rough.least', lo));
      if (bumpy) {
        const xy = t.rg.mul(2).sub(1);
        m.normalNode = normalMap(
          vec3(
            t.rg,
            sqrt(clamp(float(1).sub(dot(xy, xy)), 0, 1))
              .mul(0.5)
              .add(0.5),
          ) as any,
          own('bumps', s.normal_strength ?? 1) as any,
        );
      }
    }

    if (soil) {
      const { color, rough } = this.grime!.cover(
        soil,
        toHouse(surfacePoint).toVar(),
        m.colorNode ?? own('color', m.color),
        m.roughnessNode ?? own('rough', m.roughness),
      );
      m.colorNode = color;
      m.roughnessNode = rough;
    }

    let rows: { near: any; edge: any; slope: any } | undefined;
    if (s.courses) {
      // The lower edges of shingles look another way than the roof. From the street a row is thinner than a pixel, and they would flicker, so there they count as part of the slope.
      const w = normalWorldGeometry;
      const level = vec3(w.x, 0, w.z).normalize().toVar();
      const edge = smoothstep(0.65, 0.45, w.y).toVar();
      const slope = mix(w.add(level.mul(0.05)), vec3(0, 0.944, 0).add(level.mul(0.33)), edge)
        .normalize()
        .toVar();
      const away = cameraPosition.sub(positionWorld).toVar();
      const seen = slope.dot(away).max(0).mul(s.courses.pitch).toVar();
      const high = seen.div(dot(away, away)).mul(cameraProjectionMatrix.element(1).y).mul(screenSize.y).mul(0.5);
      const front = away.dot(level).max(0).mul(0.0075);
      const dark = front.div(seen.max(1e-5)).min(1).toVar();
      const near = smoothstep(2.5, 7, high)
        .max(smoothstep(0.8, 1, dark))
        .toVar();
      rows = { near, edge, slope: toHouse(slope) }; // dark: how much of what is seen is edge, 7.5 mm below every row. The flatter the view the more, and in the end nothing else
      m.colorNode = mix(new THREE.Color(s.courses.average), m.colorNode as any, near.max(edge.oneMinus())) as any;
      m.outputNode = vec4(output.rgb.mul(mix(dark.mul(0.85).oneMinus(), 1, near)), output.a);
      m.normalNode = mix(cameraViewMatrix.mul(vec4(slope, 0)).xyz, m.normalNode ?? normalView, near).normalize() as any;
    }
    const p = toHouse(surfacePoint);
    const n = toHouse(normalWorld);
    const g = toHouse(normalWorldGeometry);
    const out = toHouse(surfacePoint.add(normalWorldGeometry.mul(0.1)));
    // A visible point shares the air between it and the viewer, so that air decides indoors or outdoors.
    // Rounded edges seen as a sliver point anywhere, also through the wall, so their own direction counts for little: they would shine with the light of the yard.
    const eye = cameraPosition.sub(surfacePoint).normalize().toVar();
    const faces = smoothstep(0.1, 0.4, dot(normalWorldGeometry, eye)).toVar();
    const air = toHouse(surfacePoint.add(eye.mul(0.12)).add(normalWorldGeometry.mul(faces.mul(0.2)))); // a garage door hangs behind its wall, and its outside still belongs to the outdoors
    if (atlas) {
      let e: any = (
        give ? atlas.irradiance((t, uv) => give.picture('light', () => t, uv)) : atlas.irradiance()
      ).toVar();
      const { rim: end } = room;
      if (rim && end) {
        // the outside of windows and garage doors belongs to the outdoors, but is baked with the room
        const least = give ? end.lo : shared(end, 'lo');
        const most = give ? end.hi : shared(end, 'hi');
        const within = (at: any) => {
          const lo = step(least, at);
          const hi = step(at, most);
          return lo.x.mul(lo.y).mul(hi.x).mul(hi.y);
        };
        const inside = within(air.xy.add(g.xy.mul(faces.mul(0.3))))
          .max(within(toHouse(cameraPosition).xy))
          .toVar();
        const far = yard;
        e = mix(far.volume.irradiance(out, n), e, inside).toVar();
        m.reflection = mix(this.reflect(far, e, out), this.reflect(room, e, out, s.screen_reflections, black), inside);
      } else if (beside) {
        const next = give ? give.room('beside', beside.room) : beside.room;
        const way = own('beside.way', beside.way);
        const off = positionWorld.sub(own('beside.at', beside.at));
        const along = off.dot(way);
        const across = length(off.sub(way.mul(along)).mul(vec3(1, 0, 1)));
        const much = smoothstep(-BLEND, 0, along)
          .mul(smoothstep(BLEND * 0.6, 0, across.sub(own('beside.half', beside.half))))
          .mul(own('beside.most', beside.most));
        m.reflection = mix(this.reflect(room, e, out, s.screen_reflections, black), this.reflect(next, e, out), much);
      } else m.reflection = this.reflect(room, e, out, s.screen_reflections, black);
      if (bumpy) {
        // The light map knows only the flat surface. Probes supply how light changes across the bumps.
        const ratio = luminance(room.volume.irradiance(out, n))
          .add(1e-6)
          .div(luminance(room.volume.irradiance(out, g)).add(1e-6));
        e = e.mul(clamp(ratio, 0.5, 1.7));
      }
      if (id === 'ground-lawn' && this.cut) e = e.mul(this.cut.shade(p));
      if (rows) e = mix(room.volume.irradiance(out, rows.slope), e, rows.near.max(rows.edge.oneMinus()));
      if (s.laps) {
        const at = toHouse(positionWorld);
        e = e.mul(this.laps(s.laps, p.z, dFdx(at).cross(dFdy(at)).normalize().z));
      } // the true way of the surface: the undersides of the laps carry the normal of the wall
      m.lightMapNode = e;
    } else if (cloth && this.sky) {
      // Whoever sees this side of a shade is on this side of the window, and what comes through it is the light on the other side. Folds point anywhere, so their own direction does not say which side it is.
      const way = given('cloth.way', cloth, 'way');
      const into = step(0, dot(eye, way)).toVar();
      const side = way.mul(into.mul(2).sub(1)).toVar();
      const glow = Math.min(s.translucency ?? 0, 0.95);
      const sun = this.sky;
      const back = normalWorld.negate().sub(side.mul(0.35)).normalize().toVar();
      const e = mix(room.volume.irradiance(out, n), yard.volume.irradiance(out, n), into).toVar();
      const far = toHouse(surfacePoint.sub(side.mul(0.25))).toVar();
      const light = mix(yard.volume.irradiance(far, toHouse(back)), room.volume.irradiance(far, toHouse(back)), into);
      // Only the hole in the wall lets light onto the back of a curtain. The glass, its bars, and the depth of the wall take their share, about as in path-traced pictures.
      const spot = toHouse(surfacePoint);
      const [low, high] = [given('cloth.low', cloth, 'low'), given('cloth.high', cloth, 'high')];
      const hole = smoothstep(low.sub(0.14), low.add(0.1), spot).mul(
        smoothstep(high.sub(0.1), high.add(0.14), spot).oneMinus(),
      );
      const rail = given('cloth.rail', cloth, 'rail').z;
      const behind = mix(
        hole.x
          .mul(hole.y)
          .mul(hole.z)
          .mul(smoothstep(rail.sub(0.12), rail.add(0.04), spot.z).oneMinus())
          .mul(0.6),
        1,
        into,
      );
      const beam = vec3(sun.light)
        .mul(dot(back, sun.shadows.uDir).max(0))
        .mul(sun.shadows.quick(vec3(sun.shadows.uDir), 0.05)); // the cloth itself must not shade its own back
      m.lightMapNode = e.add(
        light
          .mul(behind)
          .add(beam)
          .mul(own('cloth.through', new THREE.Color(s.through ?? '#ffffff').multiplyScalar(glow / (1 - glow)))),
      );
      m.reflection = this.reflect(room, e, out)
        .mul(into.oneMinus())
        .add(this.reflect(yard, e, out).mul(into));
      const plain: any = m.colorNode ?? own('color', m.color);
      m.colorNode = plain.rgb.mul(own('cloth.here', 1 - glow)) as any; // what goes through does not come back
    } else {
      const e = pick(air, r => r.volume.irradiance(out, n, mixed && r !== room ? own('even', even) : null)).toVar();
      m.lightMapNode = e;
      m.reflection = pick(air, r => this.reflect(r, e, out, s.screen_reflections, black));
    }
    if (s.shine !== undefined && m.reflection) m.reflection = m.reflection.mul(own('shine', s.shine));
    const bed = this.beds && !room.indoor ? grows(id, !!wind) : '';
    if (bed) m.colorNode = this.beds!.color(bed, m.colorNode ?? own('color', m.color)) as any;
    if (wind)
      m.positionNode = positionGeometry.add(
        wind.toLocal(
          ((moves: any) => (bed === 'leaf' ? moves.add(this.beds!.hang(attribute('_sway', 'vec3'))) : moves))(
            wind.nod(
              modelWorldMatrix.mul(vec4(positionGeometry, 1)).xyz,
              normalWorldGeometry,
              attribute('_sway', 'vec3'),
            ),
          ),
        ),
      ) as any;
    if (cloth && this.drapes)
      m.positionNode = this.drapes.move(
        give ? give.number('cloth.line', () => cloth.line ?? 0) : tsl.own(cloth.line ?? 0),
        given('cloth.way', cloth, 'way'),
      ) as any;
    // Velvet and fuzzy cloth: fine hairs catch the light where the surface turns away.
    if (s.sheen)
      m.emissiveNode = vec3(m.lightMapNode as any)
        .mul(own('sheen.color', new THREE.Color(s.sheen_color ?? '#ffffff')))
        .mul(
          float(1)
            .sub(clamp(dot(normalView, positionViewDirection), 0, 1))
            .pow(3)
            .mul(own('sheen', s.sheen / Math.PI)),
        ) as any;
    if (s.thin && this.sky) {
      // cloth that the sun shines through, seen from its dark side. The light is taken from just above the cloth, or it would lie in its own shadow
      const L = this.sky.shadows.uDir;
      const sun = this.sky.light
        .mul(clamp(dot(normalWorldGeometry, L).negate(), 0, 1))
        .mul(this.sky.shadows.visibility(L, 0.07));
      m.emissiveNode = sun
        .add(
          (atlas ? room : yard).volume.irradiance(toHouse(surfacePoint.sub(normalWorldGeometry.mul(0.1))), n.negate()),
        )
        .mul(m.colorNode as any)
        .mul(own('thin', s.thin / Math.PI))
        .add((m.emissiveNode as any) ?? 0) as any;
    }
    if (s.kind === 'emissive' || picture) {
      // bulbs, and screens, which glow with a picture
      const glow = (lamp && this.lampGlow.get(lamp)) || uniform(new THREE.Vector3());
      m.emissiveNode = (picture ? picture.mul(glow) : give ? give.number('glow', () => glow.value) : glow) as any;
      if (lamp) this.lampGlow.set(lamp, glow);
    }
    return m;
  }
}
