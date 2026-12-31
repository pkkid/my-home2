// The people a visitor can be. One of four stands where the visitor stands, walks as they walk, sits where they sit, and looks where they look.
// Clips come from assets/people/clips.py. Here they are blended, and then feet and hands are brought to where they belong.
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { Around } from './around';
import { PEOPLE_LAYER, PERSON_LAYER } from './camera-layers';
import type { Gloss } from './gloss';
import { Materials, type Room } from './materials';
import type { Solid } from './player';
import { fingers, type Sign } from './sign-pose';
import { Self, type Own } from './self';
import { Smudge } from './smudge';
import type { Icky } from './stink';
import { eyesOf, USUAL } from './stature';
import { touch } from './still';
import { reshape } from './flat';
import { tsl } from './tsl';
import { ArmShape, armless, armShare, hem, Limb, shoulders, type Hold, type Side } from './limb';
import { girths, thicken } from './wrists';
import { Crown, GOLD, Sparkle } from './crown';
import { Visor } from './visor';
import { Wave } from './wave';
import { barred, FREE, graspOf, lower, spun, type Grasp } from './grasp';
import type { SleeveLook } from './arms';
import { digits, touch as laid } from './digits';
import {
  FRET,
  GRIPS,
  helpings,
  loaded,
  meal,
  playing,
  serve,
  SETTLES,
  SPOONFUL,
  stages,
  utensils,
  type Duet,
  type Task,
} from './duet';
const {
  attribute,
  clamp,
  dot,
  exp,
  faceDirection,
  float,
  int,
  mix,
  normalView,
  normalViewGeometry,
  normalWorld,
  positionGeometry,
  positionLocal,
  positionView,
  positionViewDirection,
  smoothstep,
  step,
  texture,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
} = tsl;

export const PEOPLE = ['person-a', 'person-b', 'person-c', 'person-d'] as const;
export type PersonId = (typeof PEOPLE)[number];
/** One entry in the wardrobe. skin: another picture of the skin, for short sleeves. */
export interface Outfit {
  name: string;
  skin?: string;
  /** Its sleeves, for the visitor's own arms. */
  arm?: SleeveLook;
  /** Not for the closets: what it is worn for. */
  for?: 'shower';
}
/** Poses for hide and seek. They need no seat: the body comes down to the floor wherever it is. */
export const HIDING = ['tummy', 'supine', 'side', 'ball', 'wall', 'peek', 'count', 'tree'] as const;
export type Hiding = (typeof HIDING)[number];
const ALONG = new THREE.Vector3(0, 1, 0); // the fingers of a hand
export type Stance = 'stand' | 'chair' | 'drive' | 'lie' | 'swing' | 'jump' | 'climb' | Hiding;

/** What is held like a can, and goes to the mouth. Everything else is held like a remote. */
const CUPPED = /^(drink|glass|tumbler|burger|smore|bottle|mug|apple|banana|toast|pizza|nibbles|popsicle)$/;
/** Held at the places that the thing itself tells, see state() in share.ts. */
/** Small things of the house, which stay upright in the hand. */
const UPRIGHT = /^(thing|book|armful|soft|lying)$/;
const GRIPPED = /^(ladder|vacuum|washer|bin)$/;
/** What the person does right now, in Three.js axes. yaw and pitch are those of the visitor's view, as in player.ts. */
export interface PersonState {
  /** On the floor. While they sit or lie: the floor below the eyes. */
  feet: THREE.Vector3;
  yaw: number;
  pitch: number;
  /** Speed ahead and to the right, in meters a second. */
  ahead: number;
  side: number;
  pose: Stance;
  /** Height of the visitor's eyes above `feet`. Matters while sitting and lying, and tells how low somebody ducks. */
  eye: number;
  held: string;
  /** Turns true for a moment when they use something. With a drink in the hand it is a sip. */
  using: boolean;
  /** How icky they are: 0 to 3, and 4 more while their hands are clean. */
  dirt?: number;
  /** Something to touch while using, in the world. */
  reach?: THREE.Vector3 | null;
  /** Where the wrists are while they play the piano, carry the ladder, or clean with a tool, left and right, in the world. A free hand is null. */
  keys?: (THREE.Vector3 | null)[] | null;
  /** What a climber holds on to, in the world: feet left and right, wrists left and right. */
  climb?: THREE.Vector3[] | null;
  /** The foot plates they stand on, left and right: the middle of the top, in the world, and how far the toes point down. */
  plates?: { at: THREE.Vector3; tilt: number }[] | null;
  /** They hold upright bars, so their palms face each other. */
  upright?: boolean;
  /** What the hands hold on to, left and right, for arms that know the grip (limb.ts). */
  holds?: (Hold | null)[] | null;
  /** The hand works at a place in the house, in the world: where the thing in it is, or the bare hand. k: how far it has come there. */
  work?: { at: THREE.Vector3; turn: THREE.Quaternion; k: number; bare?: string } | null;
  /** They have the ukulele: which chord the left hand presses, and how far across the strings the right one is, from -1 to 1. */
  uke?: { chord: string; swing: number } | null;
  /** Rock, paper, scissors with the right hand. */
  sign?: Sign | null;
  /** They have the VR headset on. */
  vr?: boolean;
  /** The way the seat faces, as a yaw. Without it, the way they look while sitting down counts. */
  way?: number;
  /** The mower: where it is, its seat in its own axes, and how far the wheel is turned. */
  ride?: { root: THREE.Object3D; seat: THREE.Vector3; steer: number };
}

interface Clip {
  name: string;
  seconds: number;
  loop: boolean;
  n: number;
  turns: Float32Array;
  hips: Float32Array | null;
  bones: number[];
  stride: number;
  contact: { l: number[]; r: number[] } | null;
}
interface Clips {
  leg: number;
  hip: THREE.Vector3;
  all: Map<string, Clip>;
}
interface Facts {
  height: number;
  eye: number;
  hip: number;
  ankle: number;
  leg: number;
  blink: number;
  sole: number;
  hair: string;
  /** How far the lips are below and in front of the eyes, where a head has its own proportions. */
  lips?: [number, number];
}

const UP = new THREE.Vector3(0, 1, 0);
const RAD = Math.PI / 180;
const SEAT = 0.72;
const BED = 0.42;
const HIP = 0.095; // SEAT, BED: how far the eyes of a visitor are above a seat and a bed. HIP: hip joints above the seat
const GAITS = ['walk', 'hurry', 'back', 'side-left', 'side-right'] as const;
const TURNS = ['turn-left', 'turn-right'] as const;
const BASE = ['stand', ...GAITS, ...TURNS, 'jump', 'sit', 'drive', 'swing', 'lie', ...HIDING] as const;
const WHEEL = new THREE.Vector3(0, 0.93, -0.06);
const AXIS = new THREE.Vector3(0, 0.866, -0.5); // the middle of the mower's wheel, between the hands, in the mower's axes, and what it turns around
const NECK = [-0.12, -0.16]; // where the neck is, seen from the eyes of somebody who looks at the own body: ahead and up
const DUCK = 0.92;
const CURL = 0.58; // eye heights of a visitor of the usual size who ducks and is curled up, see player.ts
const { clamp: within, lerp, smoothstep: soft } = THREE.MathUtils;
const ease = (k: number) => k * k * (3 - 2 * k);
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const q0 = new THREE.Quaternion();
const q1 = new THREE.Quaternion();
const q2 = new THREE.Quaternion();
const v0 = new THREE.Vector3();
const v1 = new THREE.Vector3();
const v2 = new THREE.Vector3();
const v3 = new THREE.Vector3();
const X = new THREE.Vector3(1, 0, 0);
const SOLE = new THREE.Quaternion().setFromRotationMatrix(
  new THREE.Matrix4().makeBasis(new THREE.Vector3(-1, 0, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, 1, 0)),
);
const hides = (p: Stance): p is Hiding => (HIDING as readonly string[]).includes(p);

// ------------------------------------------------ looks

/** Skin lets light in and out again beside the place where it entered, red the farthest. So shadow edges are soft and warm. */
class SkinLight extends (THREE as any).PhysicalLightingModel {
  constructor(private skin: any) {
    super();
  }
  direct(input: any, builder: any) {
    super.direct(input, builder);
    const { lightDirection, lightColor, reflectedLight } = input;
    const facing = dot(normalView, lightDirection);
    const wide = vec3(0.34, 0.13, 0.07);
    const round = clamp(facing.add(wide).div(wide.add(1)), 0, 1);
    const more = round
      .mul(round)
      .mul(wide.add(1))
      .sub(clamp(facing, 0, 1))
      .max(0)
      .mul(this.skin); // what the wide edge adds to the plain one
    reflectedLight.directDiffuse.addAssign(lightColor.mul(more).mul(tsl.diffuseColor.rgb).div(Math.PI));
  }
}

/** Tilts the surface by bumps from pictures. Several pictures with their own places on them can be added. The skeleton leaves no tangents, so they come from the picture's own slope on the screen. */
function bumps(list: { at: any; xy: any }[], flip = false) {
  const n = (flip ? normalViewGeometry.mul(faceDirection) : normalViewGeometry).toVar();
  const a = positionView.dFdx();
  const b = positionView.dFdy();
  const aa = b.cross(n).toVar();
  const bb = n.cross(a).toVar();
  let out: any = n;
  for (const { at, xy } of list) {
    const s = at.dFdx();
    const t = at.dFdy();
    const along = aa.mul(s.x).add(bb.mul(t.x)).toVar();
    const down = aa.mul(s.y).add(bb.mul(t.y)).toVar();
    const size = along.dot(along).max(down.dot(down)).max(1e-20).inverseSqrt();
    out = out.add(along.mul(size).mul(xy.x)).sub(down.mul(size).mul(xy.y)); // pictures count down the page, bumps count up
  }
  return out.normalize();
}

const MEAN = vec3(0.573, 0.306, 0.209);
const PALE = vec3(0.6, 0.36, 0.28); // the mean of the picture of the skin (materials/skin-arm), and of a nail, in linear light

/** Everything the people share: clips, cloth, and hair. Loaded once, with the first person. */
export class People {
  readonly materials: Materials;
  private moves?: Promise<Clips>;
  private pictures = new Map<string, Promise<THREE.Texture>>();

  /** base: the folder of build/pack/people. outside: the light of the yard, for materials that need it. */
  constructor(
    readonly base: string,
    renderer: THREE.WebGPURenderer,
    outside: Room,
    private anisotropy = 8,
    gloss?: Gloss,
  ) {
    this.materials = new Materials(`${base}/materials`, outside, anisotropy, renderer, gloss);
  }

  /** What hangs in the closets, by person. The first outfit is the one everybody arrives in. */
  wardrobe() {
    return (this.hangs ??= fetch(`${this.base}/outfits/outfits.json`)
      .then(r => r.json() as Promise<Record<PersonId, Outfit[]>>)
      .catch(e => {
        this.hangs = undefined;
        throw e;
      }));
  }
  private hangs?: Promise<Record<PersonId, Outfit[]>>;
  /** Changes the clothes of somebody who is loaded. Skeleton and materials stay, so nothing flickers and no shader is built. */
  async wear(p: Person, n: number) {
    const turn = (p.turn = {});
    const before = p.wears;
    if (n === before) return;
    const [{ scene }, { skin, cloth }] = await Promise.all([
      this.open(n ? `outfits/${p.id}-${n}` : p.id),
      this.look(p.id, n),
    ]);
    const fresh = [...(await this.pair(skin)), ...(await this.pair(cloth))];
    if (p.turn !== turn) return;
    const made = new Map<string, THREE.BufferGeometry>();
    scene.traverse(o => {
      if ((o as any).isSkinnedMesh) made.set(o.name, (o as THREE.SkinnedMesh).geometry);
    });
    p.dress(made);
    p.slots.forEach((s, i) => {
      s.value = fresh[i];
    });
    p.wears = n;
    for (const m of p.meshes) touch(m.material as THREE.Material);
    const own = new RegExp(`^(skin-${p.id}|cloth-people-${p.id.at(-1)})-\\d+/`);
    for (const [key, t] of [...this.pictures]) {
      if (!own.test(key)) continue;
      const q = await t;
      if (p.turn !== turn) return;
      if (!fresh.includes(q)) {
        this.pictures.delete(key);
        q.dispose();
      }
    } // the clothes everybody arrives in stay
  }
  /** Which pictures an outfit has. */
  private async look(id: PersonId, n: number) {
    return {
      skin: (n && (await this.wardrobe())[id][n]?.skin) || `skin-${id}`,
      cloth: `cloth-people-${id.at(-1)}${n ? `-${n}` : ''}`,
    };
  }
  private pair = (name: string) => Promise.all([this.picture(name, 'color'), this.picture(name, 'surface')]);

  private open = (file: string) =>
    new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${this.base}/${file}.glb`);

  /** Loads one person. room: whose light falls on them to begin with. */
  async load(id: PersonId, room: Room) {
    const [glb, clips, arm] = await Promise.all([this.open(id), this.clips(), this.arm(id)]);
    const p = new Person(id, glb.scene.getObjectByName(id) ?? glb.scene, clips, new Around(room));
    await Promise.all(
      p.meshes.map(async m => {
        m.material = await this.dress(id, (m.material as THREE.Material).name, p);
      }),
    );
    if (arm)
      p.limb(
        arm,
        ...(await Promise.all([
          this.bare(p, 'skin-arm', arm.tone),
          this.bare(p, 'nail-hand', arm.tone),
          this.bare(p, 'skin-arm', arm.tone, true),
          this.bare(p, 'nail-hand', arm.tone, true),
        ])),
      );
    else p.fitArms();
    return p;
  }

  /** The arms of somebody. Until everybody has new ones, the others keep those of their body. */
  private arm(id: PersonId) {
    return (this.arms[id] ??= fetch(`${this.base}/arms/${id}.bin`).then(async r =>
      r.ok && !/html/.test(r.headers.get('content-type') ?? '') ? new ArmShape(await r.arrayBuffer()) : null,
    ));
  }
  private readonly arms: Partial<Record<PersonId, Promise<ArmShape | null>>> = {};
  /** Skin or nails of the arms. One picture for everybody, brought to the tone of each face. near: for the visitor's own view, where the body keeps the light from behind off the hands. */
  private async bare(p: Person, name: string, tone: string, near = false) {
    const m = (await this.materials.get(name, {
      atlas: null,
      room: p.light,
      own: near ? `${p.id}-near` : p.id,
    })) as any;
    const c = attribute('color', 'vec4');
    const [color, surface] = await Promise.all([
      this.picture(name === 'skin-arm' && p.id !== 'person-a' ? 'skin-arm-smooth' : name, 'color'),
      this.picture(name, 'surface'),
    ]);
    const s = texture(surface, uv(0));
    const nail = name === 'nail-hand';
    const mean = nail ? PALE : MEAN;
    const tint = uniform(new THREE.Color(tone));
    m.aoNode = near ? c.a.mul(dot(normalWorld, uniform(p.shelter)).max(0).mul(0.72).oneMinus()) : c.a;
    m.colorNode = texture(color, uv(0))
      .rgb.mul(vec3(tint).div(mean))
      .mul(nail ? vec3(1) : mix(vec3(0.84, 1.0, 1.16), vec3(1), smoothstep(0.35, 0.85, c.a)));
    m.colorNode = p.smudge.over(m.colorNode, nail ? float(0.7) : float(1), true);
    m.roughnessNode = nail ? s.b.mul(0.6) : s.b.mul(0.35).add(0.35);
    m.normalNode = bumps([{ at: uv(0), xy: s.rg.sub(0.5).mul(nail ? 2 : 1.4) }]);
    if (!nail) m.setupLightingModel = () => new SkinLight(float(1));
    return m;
  }

  private clips() {
    return (this.moves ??= this.open('people-clips').then(({ scene, animations }) => {
      const root = scene.getObjectByName('people-clips') ?? scene.children[0] ?? scene;
      const facts = root.userData as { leg: number; hip: number[]; clips: Record<string, any> };
      const order: string[] = [];
      root.traverse(o => {
        if (o !== root) order.push(o.name);
      });
      const all = new Map<string, Clip>();
      for (const a of animations) {
        const f = facts.clips[a.name];
        const busy = f.stride || f.turn || !f.loop;
        const n = Math.max(2, Math.round(f.seconds * (busy ? 40 : 10)));
        const bones: number[] = [];
        const tracks: any[] = [];
        let hips: any = null;
        for (const t of a.tracks) {
          const [bone, what] = t.name.split('.');
          if (what === 'position') hips = (t as any).createInterpolant();
          else {
            bones.push(ORDER.indexOf(bone));
            tracks.push((t as any).createInterpolant());
          }
        }
        const turns = new Float32Array((n + 1) * bones.length * 4);
        const way = hips && new Float32Array((n + 1) * 3);
        for (let i = 0; i <= n; i++) {
          const t = (i / n) * f.seconds;
          tracks.forEach((k, b) => turns.set(k.evaluate(t), (i * bones.length + b) * 4));
          if (way) way.set(hips.evaluate(t), i * 3);
        }
        all.set(a.name, {
          name: a.name,
          seconds: f.seconds,
          loop: f.loop,
          n,
          turns,
          hips: way,
          bones,
          stride: f.stride ?? 0,
          contact: f.contact ?? null,
        });
      }
      return { leg: facts.leg, hip: new THREE.Vector3(facts.hip[0], facts.hip[2], -facts.hip[1]), all };
    }));
  }

  private picture(name: string, file: string) {
    const key = `${name}/${file}`;
    if (!this.pictures.has(key))
      this.pictures.set(
        key,
        this.materials.loader.loadAsync(`${this.base}/materials/${key}.ktx2`).then((t: THREE.Texture) => {
          t.wrapS = t.wrapT = THREE.RepeatWrapping;
          t.anisotropy = this.anisotropy;
          return t;
        }),
      );
    return this.pictures.get(key)!;
  }

  /** The materials take the light of the house like everything else that moves. Only the look of the surface is added here. */
  private async dress(id: PersonId, name: string, p: Person) {
    const m = (await this.materials.get(name, { atlas: null, room: p.light, own: id })) as any;
    if (name === 'skin-cornea') {
      const away = clamp(dot(normalView, positionViewDirection).abs(), 0, 1).oneMinus();
      const seen = away.pow(5).mul(0.975).add(0.025).toVar();
      m.colorNode = p.light.probe.radiance(float(0.02));
      m.opacityNode = seen;
      return m;
    }
    const c = attribute('color', 'vec4');
    m.aoNode = c.a;
    if (name === 'hair-strands') {
      const t = texture(await this.picture(name, 'strands'), uv(0));
      const tint = uniform(new THREE.Color(p.facts.hair));
      m.colorNode = tint.mul(t.r.mul(1.7).add(0.35).mul(c.g.mul(1.4).add(0.3)).mul(c.r));
      m.opacityNode = t.a;
      m.alphaTest = 0.42;
      m.alphaToCoverage = true;
      m.side = THREE.DoubleSide;
      m.transparent = false;
      m.roughnessNode = float(0.36);
      const n = bumps([{ at: uv(0), xy: vec2(t.r.sub(0.45).mul(0.5), 0) }]).toVar();
      m.normalNode = n.add(positionViewDirection.mul(float(0.22).sub(n.dot(positionViewDirection)).max(0))).normalize();
      m.reflection = m.reflection.mul(0.85);
      return m; // both sides of a lock take the light like the round head they lie on
    }
    const color = texture(await this.picture(name, 'color'), uv(0));
    const surface = texture(await this.picture(name, 'surface'), uv(0));
    p.slots.splice(name.startsWith('skin') ? 0 : p.slots.length, 0, color, surface);
    const folds = surface.rg.sub(0.5).mul(2);
    m.roughnessNode = surface.b;
    if (name.startsWith('skin')) {
      m.roughnessNode = mix(surface.b, 0.62, c.r);
      m.colorNode = color.rgb.mul(mix(vec3(0.84, 1.0, 1.16), vec3(1), smoothstep(0.35, 0.85, c.a).max(c.r)));
      m.colorNode = p.smudge.over(
        m.colorNode,
        smoothstep(p.facts.eye - 0.32, p.facts.eye - 0.2, positionGeometry.y).oneMinus(),
      );
      m.normalNode = bumps([{ at: uv(0), xy: folds }]);
      m.setupLightingModel = () => new SkinLight(c.r.oneMinus());
      return m;
    }
    const w = texture(await this.picture('cloth-people-weave', 'weave'), uv(1)).depth(int(c.r.mul(8).add(0.5)));
    const f = c.g;
    const shoe = p.gilded
      .mul(step(0.76, uv(0).x))
      .mul(step(0.67, uv(0).y))
      .toVar();
    m.normalNode = bumps(
      [
        { at: uv(0), xy: folds },
        { at: uv(1), xy: w.rg.sub(0.5).mul(2).mul(f) },
      ],
      true,
    );
    m.side = THREE.DoubleSide;
    const plain = p.smudge.over(color.rgb.mul(w.b.sub(0.5).mul(f).mul(1.6).add(1)));
    const grey = color.rgb.dot(vec3(0.3, 0.5, 0.2));
    m.colorNode = mix(plain, vec3(GOLD.r, GOLD.g, GOLD.b).mul(grey.mul(0.35).add(0.75)), shoe);
    m.metalnessNode = shoe.mul(0.85);
    m.roughnessNode = mix(surface.b, 0.3, shoe); // the shoes have a corner of the picture for themselves, so that corner can turn into gold
    m.emissiveNode = vec3(m.lightMapNode)
      .mul(shoe.oneMinus())
      .mul(color.rgb)
      .mul(clamp(dot(normalView, positionViewDirection), 0, 1).oneMinus().pow(3))
      .mul(f.mul(0.5 / Math.PI))
      .mul(c.a); // short fibers catch the light at the edge
    return m;
  }
}

/** A soft shadow on the floor, darkest below the soles. Without it people in a room without sun seem to float. */
class Ground {
  readonly mesh: THREE.Mesh;
  readonly feet = [uniform(new THREE.Vector3()), uniform(new THREE.Vector3())];
  readonly body: any = uniform(new THREE.Vector3()); // x, z, and how near
  private ways = [uniform(new THREE.Vector2(0, 1)), uniform(new THREE.Vector2(0, 1))];
  private size = uniform(1.7) as any;
  /** Trunk, thighs, shins, and lower arms of somebody on the floor: from and to as x and z, and how near they are. */
  private lines = Array.from({ length: 7 }, () => uniform(new THREE.Vector4())) as any[];
  private nears = Array.from({ length: 7 }, () => uniform(0)) as any[];
  constructor() {
    const m: any = new THREE.NodeMaterial();
    m.transparent = true;
    m.depthWrite = false;
    m.polygonOffset = true;
    m.polygonOffsetFactor = m.polygonOffsetUnits = -4;
    const at = vec2(positionLocal.x, positionLocal.y.negate()).mul(this.size);
    const spot = (f: any, w: any) => {
      const d = at.sub(f.xy);
      const l = d.dot(w);
      const s = d.x.mul(w.y).sub(d.y.mul(w.x));
      return exp(l.mul(l).div(0.0165).add(s.mul(s).div(0.0036)).negate()).mul(f.z);
    };
    const r = at.sub(this.body.xy);
    const line = (l: any, near: any, wide: number) => {
      const a = at.sub(l.xy);
      const b = l.zw.sub(l.xy);
      const d = a.sub(b.mul(a.dot(b).div(b.dot(b).add(1e-4)).clamp(0, 1)));
      return exp(
        d
          .dot(d)
          .div(wide * wide)
          .negate(),
      )
        .mul(near)
        .oneMinus();
    };
    const lying = this.lines.map((l, i) => line(l, this.nears[i], i ? 0.085 : 0.17)).reduce((a, b) => a.mul(b));
    const dark = float(1).sub(
      lying.mul(
        spot(this.feet[0], this.ways[0])
          .mul(0.62)
          .oneMinus()
          .mul(spot(this.feet[1], this.ways[1]).mul(0.62).oneMinus())
          .mul(exp(r.dot(r).div(0.085).negate()).mul(this.body.z).mul(0.34).oneMinus()),
      ),
    );
    m.fragmentNode = vec4(0, 0, 0, dark.mul(smoothstep(0.32, 0.47, at.length().div(this.size)).oneMinus()));
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m);
    this.mesh.rotation.x = -Math.PI / 2;
    this.mesh.position.y = 0.008;
    this.mesh.scale.set(1.7, 1.7, 1);
    this.mesh.renderOrder = 1;
    this.mesh.userData.role = 'shade';
  }
  /** One part of the body between two joints. */
  part(i: number, a: THREE.Vector3, b: THREE.Vector3, thick: number, much: number) {
    this.lines[i].value.set(a.x, a.z, b.x, b.z);
    this.nears[i].value = 0.6 * much * Math.exp(-Math.max(0, (a.y + b.y) / 2 - thick) * 9);
  }
  wide(m: number) {
    if (this.size.value !== m) {
      this.size.value = m;
      this.mesh.scale.set(m, m, 1);
    }
  }
  foot(i: number, x: number, z: number, near: number, way: THREE.Vector3) {
    (this.feet[i] as any).value.set(x, z, near);
    (this.ways[i] as any).value.set(way.x, way.z).normalize();
  }
}

// ------------------------------------------------ one person

const ORDER = [
  'hips',
  'spine',
  'chest',
  'upchest',
  'neck',
  'head',
  'eye_l',
  'eye_r',
  'lid_l',
  'lid_r',
  ...['l', 'r'].flatMap(s =>
    [
      'clavicle',
      'arm',
      'armtwist',
      'fore',
      'foretwist',
      'hand',
      ...['thumb', 'index', 'middle', 'ring', 'little'].flatMap(f => [1, 2, 3].map(j => f + j)),
      'thigh',
      'shin',
      'foot',
      'toe',
    ].map(b => `${b}_${s}`),
  ),
];
const DIGITS = ['thumb', 'index', 'middle', 'ring', 'little'];
const twistOf = (now: THREE.Quaternion, rest: THREE.Quaternion) => {
  const d = now.clone().multiply(q0.copy(rest).invert());
  const a = 2 * Math.atan2(d.y, d.w);
  return Math.atan2(Math.sin(a), Math.cos(a));
};
/** The body as thick lines from joint to joint: how thick, and how much longer than to the second joint. */
const BULK: [string, string, number, number][] = [
  ['neck', 'head', 0.075, 0],
  ['head', 'eye_l', 0.1, 0.1],
  ['head', 'eye_r', 0.1, 0.1],
  ['hips', 'upchest', 0.135, 0],
  ['arm_l', 'arm_r', 0.075, 0],
  ...['l', 'r'].flatMap(
    s =>
      [
        [`arm_${s}`, `fore_${s}`, 0.05, 0],
        [`fore_${s}`, `hand_${s}`, 0.045, 0.35],
        [`thigh_${s}`, `shin_${s}`, 0.075, 0],
        [`shin_${s}`, `foot_${s}`, 0.055, 0],
        [`foot_${s}`, `toe_${s}`, 0.045, 0.4],
      ] as [string, string, number, number][],
  ),
];
const EYED: readonly Stance[] = ['tummy', 'supine', 'side', 'ball'];
/** What of a lying body darkens the floor. */
const LINES: [string, string, number][] = [
  ['hips', 'head', 0.12],
  ...['l', 'r'].flatMap(
    s =>
      [
        [`thigh_${s}`, `shin_${s}`, 0.08],
        [`shin_${s}`, `foot_${s}`, 0.08],
        [`fore_${s}`, `hand_${s}`, 0.05],
      ] as [string, string, number][],
  ),
];
/** Glass and black screens show the picture of mirrored people (ghost.ts), so they cannot be drawn into it. A remote has such a window. */
const shiny = (o: THREE.Object3D) =>
  /^(screen-black|glass-clear)/.test(((o as THREE.Mesh).material as THREE.Material | undefined)?.userData?.id ?? '');
interface Foot {
  side: 'l' | 'r';
  thigh: number;
  shin: number;
  foot: number;
  toe: number;
  off: THREE.Vector3;
  turn: number;
  heel: THREE.Vector3;
  ball: THREE.Vector3;
  yaw: number;
  known: boolean;
  stepping: number;
  from: THREE.Vector3;
  turn0: number;
  down: boolean;
  at: THREE.Vector3;
  pin: THREE.Vector3;
  start: THREE.Vector3;
  land: THREE.Vector3;
  landed: boolean;
  shift: number;
  floor: number;
}

export class Person {
  /** Put this into the scene. */
  readonly root = new THREE.Group();
  /** Which outfit it is, and the pictures of skin and cloth: color and surface of each. */
  wears = 0;
  turn: object = {};
  readonly slots: any[] = [];
  readonly meshes: THREE.SkinnedMesh[] = [];
  readonly facts: Facts;
  /** Height of the floor, or of a seat, below a point in the world. Lets feet find the steps of a stair. Without it, everything is flat. */
  below: ((p: THREE.Vector3) => number | null) | null = null;
  /** Things a hand holds go in here. The origin is where the thing's own origin belongs. */
  readonly grip = new THREE.Group();
  private bones: THREE.Bone[];
  private parent: number[];
  private rest: THREE.Vector3[];
  private under: number[][] = [];
  private ix = (n: string) => this.names.get(n)!;
  private names = new Map<string, number>();
  private L: THREE.Quaternion[];
  private W: THREE.Quaternion[];
  private P: THREE.Vector3[];
  private hips = new THREE.Vector3();
  private sphere = new THREE.Sphere(new THREE.Vector3(0, 0.9, 0), 1.3);
  private ground = new Ground();
  private feet: Foot[];
  private ratio: number;
  private time = Math.random() * 20;
  private share = new Map<string, number>(BASE.map(n => [n, n === 'stand' ? 1 : 0]));
  private phase = 0.55;
  private spun = 0;
  private turning = 0;
  private uneasy = 0;
  private pose: Stance = 'stand';
  private kind = {
    ground: 1,
    jump: 0,
    chair: 0,
    drive: 0,
    swing: 0,
    lie: 0,
    climb: 0,
    ...(Object.fromEntries(HIDING.map(n => [n, 0])) as Record<Hiding, number>),
  };
  private before = { ...this.kind };
  private k = 1;
  private long = 0.2;
  private from = new THREE.Vector3();
  private fromTurn = new THREE.Quaternion();
  private since = 9;
  private air = 0;
  private landed = 9;
  private facing = 0;
  private last = new THREE.Vector3();
  private fresh = true;
  private speed = new THREE.Vector2();
  private y = 0;
  private look = new THREE.Vector2();
  private rise = 0.4;
  private drop = 0;
  private seat = 0;
  private front = 0;
  private slid = 0;
  /** 1 on a chaise, 0 on a flat bed. */
  private bed = 0;
  private checked = false;
  private hold = 0;
  private holds: 'hold-can' | 'hold-remote' = 'hold-can';
  private act = { name: '' as '' | 'sip' | 'use', t: 0, was: false };
  private blink = { next: 1, t: 9 };
  private gaze = { next: 0, x: 0, y: 0, nx: 0, ny: 0 };
  private copies: [THREE.Object3D, THREE.Object3D][] = [];

  /** The dirt on them. */
  readonly smudge: Smudge;
  /** Use People.load instead. */
  constructor(
    readonly id: PersonId,
    body: THREE.Object3D,
    private clips: Clips,
    readonly light: Around,
  ) {
    this.smudge = new Smudge(PEOPLE.indexOf(id) * 3.7);
    this.facts = body.userData as Facts;
    this.tall = this.low = eyesOf(PEOPLE.indexOf(id));
    body.traverse(o => {
      if ((o as any).isSkinnedMesh) this.meshes.push(o as THREE.SkinnedMesh);
    });
    this.root.name = id;
    this.root.add(body, this.ground.mesh);
    body.position.set(0, 0, 0);
    const { bones } = this.meshes[0].skeleton;
    this.bones = bones;
    this.parent = bones.map(b => bones.indexOf(b.parent as THREE.Bone));
    this.rest = bones.map(b => b.position.clone());
    this.rests = bones.map(b => b.quaternion.clone());
    bones.forEach((b, i) => {
      this.names.set(b.name, i);
      this.under.push([]);
    });
    if (bones.some((b, i) => b.name !== ORDER[i])) throw new Error('unknown skeleton');
    for (let i = 0; i < bones.length; i++) for (let p = i; p >= 0; p = this.parent[p]) this.under[p].push(i);
    this.L = bones.map(b => b.quaternion.clone());
    this.W = bones.map(() => new THREE.Quaternion());
    this.P = bones.map(() => new THREE.Vector3());
    this.ratio = this.facts.leg / clips.leg;
    for (const m of this.meshes) {
      m.castShadow = m.name !== 'cornea';
      m.boundingSphere = this.sphere;
      m.renderOrder = m.name === 'cornea' ? 2 : 0;
    }
    bones[this.ix('hand_r')].add(this.grip);
    this.grip.name = 'grip';
    this.feet = (['l', 'r'] as const).map(s => ({
      side: s,
      thigh: this.ix(`thigh_${s}`),
      shin: this.ix(`shin_${s}`),
      foot: this.ix(`foot_${s}`),
      toe: this.ix(`toe_${s}`),
      off: new THREE.Vector3(),
      turn: 0,
      heel: new THREE.Vector3(),
      ball: new THREE.Vector3(),
      yaw: 0,
      known: false,
      stepping: -1,
      from: new THREE.Vector3(),
      turn0: 0,
      down: true,
      at: new THREE.Vector3(),
      pin: new THREE.Vector3(),
      start: new THREE.Vector3(),
      land: new THREE.Vector3(),
      landed: false,
      shift: 0,
      floor: 0,
    }));
  }

  /** Other clothes on the same body, by the names of the meshes. */
  dress(made: Map<string, THREE.BufferGeometry>) {
    for (const m of this.meshes) {
      const g = made.get(m.name);
      if (g) {
        m.geometry.dispose();
        m.geometry = g;
      }
    }
    this.crown?.again();
    this.fitArms();
    this.touch = null;
    this.thick = null;
    this.self?.drop();
    this.self = null;
  }
  /** The arms in one piece, left and right. */
  readonly limbs2: Partial<Record<Side, Limb>> = {};
  armShape: ArmShape | null = null;
  private bareLook: THREE.Material[] = [];
  readonly hems = { l: 1, r: 1 };
  /** The way from the hands to the body, in the world. */
  readonly shelter = new THREE.Vector3(0, 0, 1);
  limb(shape: ArmShape, ...look: THREE.Material[]) {
    this.armShape = shape;
    this.bareLook = look;
    for (const s of ['l', 'r'] as const) {
      const l = (this.limbs2[s] = this.makeLimb(s));
      for (const m of l.meshes) {
        m.castShadow = true;
        this.root.add(m);
      }
    }
    this.fitArms();
    this.own(this.mine);
    void this.learn(shape);
  }
  /** Works out the grips that no model was made for, one after the other, so that no picture waits for them. */
  private async learn(shape: ArmShape) {
    if (shape.grips.has(FRET)) return;
    const { bones, boneInverses } = this.meshes[0].skeleton;
    const hand = digits(
      shape,
      n => this.rest[this.ix(`${n}_r`)],
      n => boneInverses[bones.findIndex(b => b.name === `${n}_r`)],
      DIGITS,
    );
    const rest = () => new Promise(r => setTimeout(r));
    for (const [name, t] of Object.entries(GRIPS)) {
      await rest();
      if (shape.grips.has(name)) continue;
      const { move, normal } = shape.grips.get(t.like)!;
      const { hand: at, fingers, elbow } = laid(shape, hand, t);
      shape.grips.set(name, { hand: at, fingers, elbow, move, normal });
    }
    const open = shape.grips.get('chord-open')!;
    shape.grips.set(FRET, { ...open, fingers: [...open.fingers] });
  }
  /** Another one of these arms, for the visitor's own view. */
  makeLimb(s: Side, near = false) {
    const { bones, boneInverses } = this.meshes[0].skeleton;
    return new Limb(
      this.armShape!,
      s,
      this.bareLook[near ? 2 : 0],
      this.bareLook[near ? 3 : 1],
      n => boneInverses[bones.findIndex(b => b.name === n)],
    );
  }
  /** The clothes grow with the new arms, and the old ones make way. */
  fitArms() {
    if (!this.armShape) {
      for (const m of this.meshes) thicken(m, m.geometry);
      return;
    }
    const { bones, boneInverses } = this.meshes[0].skeleton;
    const at = (n: string) =>
      new THREE.Vector3().setFromMatrixPosition(boneInverses[bones.findIndex(b => b.name === n)].clone().invert());
    this.smudge.arm(at('fore_r'), at('hand_r'));
    const joints = { l: [], r: [] } as Record<Side, THREE.Vector3[]>;
    for (const s of ['l', 'r'] as const) joints[s] = [at(`arm_${s}`), at(`fore_${s}`), at(`hand_${s}`)];
    for (const m of this.meshes)
      if (m.name === 'cloth') {
        this.armShape.grow(m.geometry, armShare(m.geometry, bones));
        for (const s of ['l', 'r'] as const) {
          this.hems[s] = hem(m.geometry, bones, s, joints[s]);
          this.limbs2[s]?.cover(this.hems[s]);
        }
      }
    for (const m of this.meshes)
      if (m.name === 'skin') {
        if (this.hems.l < 0) shoulders(this.armShape, m.geometry, bones, joints);
        else armless(m.geometry, bones);
      }
  }
  /** One arm of the visitor's own, from the shoulder to a hand that holds something: every bone in the world. pole: where the elbow points. */
  chain(
    side: Side,
    S: THREE.Vector3,
    E: THREE.Vector3,
    hand: THREE.Vector3,
    turn: THREE.Quaternion,
    pole: THREE.Vector3,
    kind: string,
  ) {
    const all = new Map<string, [THREE.Vector3, THREE.Quaternion]>();
    const way = (a: THREE.Vector3, b: THREE.Vector3) => {
      const y = b.clone().sub(a).normalize();
      const x = y.clone().cross(pole).normalize();
      return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, x.clone().cross(y)));
    };
    const up = way(S, E);
    const fore = way(E, hand);
    all.set(`arm_${side}`, [S, up]);
    all.set(`armtwist_${side}`, [S.clone().lerp(E, 0.55), up]);
    all.set(`fore_${side}`, [E, fore]);
    all.set(`hand_${side}`, [hand, turn]);
    const twist = twistOf(fore.clone().invert().multiply(turn), this.rests[this.ix(`hand_${side}`)]);
    all.set(`foretwist_${side}`, [
      E.clone().lerp(hand, 0.55),
      fore.clone().multiply(q0.setFromAxisAngle(UP, twist * 0.6)),
    ]);
    DIGITS.forEach((d, n) => {
      let p = hand;
      let q = turn;
      for (let j = 0; j < 3; j++) {
        const name = `${d}${j + 1}_${side}`;
        p = this.rest[this.ix(name)].clone().applyQuaternion(q).add(p);
        q = q.clone().multiply(this.armShape!.finger(kind, side, n, j, new THREE.Quaternion()));
        all.set(name, [p, q]);
      }
    });
    return all;
  }
  /** Lower and upper arm, in meters. */
  get lengths(): [number, number] {
    return [this.rest[this.ix('hand_r')].length(), this.rest[this.ix('fore_r')].length()];
  }
  /** Place and turn of a bone, seen from the root. */
  readonly bone = (n: string, p: THREE.Vector3, q: THREE.Quaternion) => {
    const i = this.ix(n);
    p.copy(this.P[i]);
    q.copy(this.W[i]);
  };
  private thick: Float32Array | null = null;
  /** How thick an arm is in its clothes (wrists.ts). */
  get girth() {
    return (this.thick ??= girths(this.meshes));
  }
  /** The visitor's own character is seen by mirrors and the sun only. */
  own(yes: boolean) {
    this.root.traverse(o => {
      o.layers.set(yes ? PERSON_LAYER : 0);
      if (!shiny(o)) o.layers.enable(PEOPLE_LAYER);
    });
    this.mine = yes;
  }
  private mine = false;
  private self: Self | null = null;
  private readonly ahead = new THREE.Vector2();
  /** How the visitor sees the own body. busy: arms that are drawn elsewhere, with a hand that does something. */
  /** An arm that holds something in the visitor's own view, see arms.ts. */
  readonly holding: Partial<Record<Side, Own>> = {};
  seen(on: boolean, busy: { l: boolean; r: boolean }) {
    if (!this.mine) return;
    if (!this.root.parent) return;
    this.shelter.set(-Math.sin(this.root.rotation.y), 0.15, -Math.cos(this.root.rotation.y)).normalize();
    this.self ??= new Self(this.root.parent, this.meshes, this.bones, this);
    this.self.show(
      on && this.root.visible,
      busy,
      this.nudge,
      Math.min(1, Math.max(0, this.kind.drive + this.kind.climb)),
    );
  }

  /** From the soles to the top of the head. */
  get stature() {
    return this.facts.height;
  }
  unsee() {
    this.self?.drop();
    this.self = null;
  }
  private readonly nudge = new THREE.Vector3();
  /** In a chair or on the mower the visitor's eyes are not quite where the character has them. Their own view gets the collar at the same place below the eyes everywhere, or they would look into it. */
  align(eye: THREE.Vector3, yaw: number) {
    const { kind, nudge } = this;
    const up = Math.min(
      1,
      Math.max(0, kind.ground + kind.jump + kind.chair + kind.drive + kind.swing + kind.climb) * (1 - 0.8 * this.duck),
    );
    const size = this.facts.height / 1.72;
    const c = v0.copy(this.P[this.ix('neck')]).applyQuaternion(this.root.quaternion).add(this.root.position).sub(eye);
    if (up < 0.01 || c.length() > 0.7) {
      nudge.set(0, 0, 0);
      return;
    }
    const by = NECK[0] * lerp(size, 1, 0.5);
    const over = Math.min(1, Math.abs(wrap(yaw - this.facing)) / 1.2);
    nudge.set(
      (-Math.sin(yaw) * by - c.x) * up,
      within(NECK[1] - 0.05 * over - c.y, -0.21, 0.05) * up,
      (-Math.cos(yaw) * by - c.z) * up,
    ); // the head turns around the neck, so a look over the shoulder leaves the neck behind
  }
  /** Where a shoulder is, in the world. */
  shoulder(side: 'l' | 'r', out = new THREE.Vector3()) {
    return out
      .copy(this.P[this.ix(`arm_${side}`)])
      .applyQuaternion(this.root.quaternion)
      .add(this.root.position)
      .add(this.nudge);
  }

  /** Puts a copy of a thing into the hand, or empties it. Parts that move, such as the lid of a can, keep moving like the original. */
  carry(thing: THREE.Object3D | null, kind = 'drink') {
    this.grip.clear();
    this.copies = [];
    this.grasp = null;
    this.source = thing;
    const { duo } = this;
    duo.t = -1;
    duo.k = 0;
    if (!thing) return;
    const copy = thing.clone(true);
    copy.traverse(o => {
      delete o.userData.spot;
    }); // where the real one stands is no use for this one
    this.pivot.copy((thing.userData.grip as THREE.Vector3 | undefined) ?? v0.set(0, 0, 0));
    this.grasp = this.armShape
      ? ((thing.userData.grasp as Grasp | undefined) ??
        graspOf(kind, { x: 0, z: 0, wide: 0.02, deep: 0.02, high: 0.02, low: -0.01, round: false }, this.pivot))
      : null;
    if (this.armShape) copy.position.set(0, 0, 0);
    else copy.position.copy(this.pivot).negate();
    copy.quaternion.identity();
    copy.scale.setScalar(1);
    copy.visible = true;
    this.grip.add(copy);
    const pair = (a: THREE.Object3D, b: THREE.Object3D) => {
      b.layers.set(this.mine ? PERSON_LAYER : 0);
      if (!shiny(b)) b.layers.enable(PEOPLE_LAYER);
      b.castShadow = !!(b as any).isMesh;
      if (a !== thing) this.copies.push([a, b]);
      a.children.forEach((c, i) => pair(c, b.children[i]));
    };
    pair(thing, copy);
    this.fit(kind);
  }
  /** The thing in the hand as it is in the house, and what both hands do with it: how far they are there, and how far this spoonful is, or -1. */
  private source: THREE.Object3D | null = null;
  private readonly duo = {
    k: 0,
    t: -1,
    was: false,
    kind: null as Task['kind'] | null,
    now: null as Duet | null,
    helped: false,
  };
  /** Eating from a bowl or a plate, and the ukulele. */
  private pair(dt: number, s: PersonState) {
    const { duo } = this;
    const task = this.source?.userData.duo as Task | undefined;
    const able =
      !!this.armShape?.grips.has(FRET) && !!this.grasp && !s.work && /^(stand|chair|jump|swing|lie)$/.test(s.pose);
    if (task && able && (!duo.now || duo.kind !== task.kind)) {
      duo.kind = task.kind;
      if (task.kind === 'ukulele') duo.k = 1;
    }
    if (s.using && !duo.was && task && task.kind !== 'ukulele' && able) duo.t = 0;
    duo.was = s.using;
    if (duo.t >= 0 && (duo.t += dt / SPOONFUL) >= 1) duo.t = -1;
    const on = able && !!duo.kind && (!!task || duo.t >= 0);
    duo.k = within(duo.k + (on ? dt : -dt) / SETTLES, 0, 1);
    duo.now = null;
    if (duo.k <= 0 || !duo.kind || !this.grasp) return;
    const size = this.facts.height / 1.72;
    const turn = new THREE.Quaternion().setFromAxisAngle(UP, Math.PI);
    const at = this.P[this.ix('neck')].clone().add(this.gazeAt());
    at.y += 0.16 * size * this.kind.lie;
    const eye = new THREE.Matrix4().compose(at, turn, new THREE.Vector3(1, 1, 1));
    if (duo.kind === 'ukulele') {
      duo.now = playing(size, false, s.uke?.swing ?? 0);
      this.press(s.uke?.chord ?? 'open', dt);
    } else
      duo.now = meal(
        duo.kind,
        this.grasp.foot,
        this.lips().applyMatrix4(eye.clone().invert()),
        size,
        false,
        duo.t,
        task?.full ?? 0,
      );
    duo.now.thing.premultiply(eye);
  }
  /** Where the eyes are from the neck, in somebody who stands straight. */
  private gazeAt() {
    if (!this.high) {
      const { bones, boneInverses } = this.meshes[0].skeleton;
      const at = (n: string) =>
        new THREE.Vector3().setFromMatrixPosition(boneInverses[bones.findIndex(b => b.name === n)].clone().invert());
      this.high = at('eye_l').add(at('eye_r')).multiplyScalar(0.5).sub(at('neck'));
    }
    return this.high;
  }
  private high: THREE.Vector3 | null = null;
  /** The fingers of the left hand go to another chord. */
  press(chord: string, dt: number) {
    const grips = this.armShape?.grips;
    const now = grips?.get(FRET)?.fingers;
    const to = (grips?.get(`chord-${chord}`) ?? grips?.get('chord-open'))?.fingers;
    if (!now || !to) return;
    const k = 1 - Math.exp(-22 * dt);
    for (let i = 0; i < now.length; i += 4) q0.fromArray(now, i).slerp(q1.fromArray(to, i), k).toArray(now, i);
  }
  /** Whether both hands do something with what they hold. */
  get paired() {
    return this.duo.k > 0;
  }
  private fit(kind: string) {
    const k = this.facts.height / 1.72;
    if (this.armShape) return;
    if (CUPPED.test(kind)) {
      this.grip.position.set(0.058, 0.075 * k, -0.045 * k);
      this.grip.rotation.set(0, 0, Math.PI / 2);
    } else if (UPRIGHT.test(kind)) {
      this.grip.position.set(0.03, 0.085 * k, -0.034 * k);
      this.grip.rotation.set(0, 0, Math.PI / 2);
    } else {
      this.grip.position.set(-0.012, 0.085 * k, -0.034 * k);
      this.grip.rotation.set(-Math.PI / 2, 0, 0);
    }
  }

  // ---------------------------------------------- the skeleton

  /** Works out where every bone from this one down is, seen from the root. */
  private place(from = 0) {
    for (const i of this.under[from]) {
      const p = this.parent[i];
      if (p < 0) {
        this.W[i].copy(this.L[i]);
        this.P[i].copy(this.hips);
      } else {
        this.W[i].copy(this.W[p]).multiply(this.L[i]);
        this.P[i].copy(this.rest[i]).applyQuaternion(this.W[p]).add(this.P[p]);
      }
    }
  }
  /** Turns a bone, and all below it, by a turn seen from the root. */
  private swing(i: number, by: THREE.Quaternion) {
    const p = this.parent[i];
    this.W[i].premultiply(by);
    this.L[i].copy(this.W[i]);
    if (p >= 0) this.L[i].premultiply(q2.copy(this.W[p]).invert());
    this.place(i);
  }
  private bend(n: string, x: number, y: number, z = 0) {
    const q = this.L[this.ix(n)];
    if (y) q.multiply(q0.setFromAxisAngle(UP, y));
    if (x) q.multiply(q0.setFromAxisAngle(X, x));
    if (z) q.multiply(q0.set(0, 0, Math.sin(z / 2), Math.cos(z / 2)));
  }

  /** Bends a limb so that its end comes to a place, and the joint keeps pointing the way it does. */
  private to(a: number, b: number, c: number, at: THREE.Vector3) {
    const A = v0.copy(this.P[a]);
    const way = v1.copy(this.P[c]).sub(A).normalize();
    const goal = v2.copy(at).sub(A);
    const l = A.distanceTo(this.P[b]);
    const m = this.P[b].distanceTo(this.P[c]);
    const far = within(goal.length(), Math.abs(l - m) + 0.01, (l + m) * 0.9995);
    goal.normalize();
    this.swing(a, q1.setFromUnitVectors(way, goal));
    const joint = v1.copy(this.P[b]).sub(A);
    const pole = v3.copy(joint).addScaledVector(goal, -joint.dot(goal));
    if (pole.lengthSq() < 1e-9) pole.set(0, 0, 1).addScaledVector(goal, -goal.z);
    pole.normalize();
    const t = (l * l - m * m + far * far) / (2 * far);
    const h = Math.sqrt(Math.max(0, l * l - t * t));
    pole.multiplyScalar(h).addScaledVector(goal, t).normalize();
    this.swing(a, q1.setFromUnitVectors(joint.normalize(), pole));
    const end = v2.copy(goal).multiplyScalar(far).add(this.P[a]).sub(this.P[b]).normalize();
    this.swing(b, q1.setFromUnitVectors(v1.copy(this.P[c]).sub(this.P[b]).normalize(), end));
  }

  /** Adds a share of a clip at a moment, from 0 to 1, to the pose that is being mixed. */
  private add(name: string, at: number, w: number) {
    const c = this.clips.all.get(name)!;
    const f = (c.loop ? at - Math.floor(at) : within(at, 0, 1)) * c.n;
    const i = Math.min(Math.floor(f), c.n - 1);
    const k = f - i;
    const n = c.bones.length;
    const { turns, hips } = c;
    for (let b = 0; b < n; b++) {
      const q = this.L[c.bones[b]];
      const a = (i * n + b) * 4;
      const d = a + n * 4;
      const x = turns[a] + (turns[d] - turns[a]) * k;
      const y = turns[a + 1] + (turns[d + 1] - turns[a + 1]) * k;
      const z = turns[a + 2] + (turns[d + 2] - turns[a + 2]) * k;
      const u = turns[a + 3] + (turns[d + 3] - turns[a + 3]) * k;
      const s = q.x * x + q.y * y + q.z * z + q.w * u < 0 ? -w : w;
      q.set(q.x + x * s, q.y + y * s, q.z + z * s, q.w + u * s);
    }
    if (hips)
      for (let j = 0, e = i * 3; j < 3; j++)
        this.hips.setComponent(j, this.hips.getComponent(j) + (hips[e + j] + (hips[e + 3 + j] - hips[e + j]) * k) * w);
  }
  /** Lays a clip for a few bones over the pose. */
  private over(name: string, at: number, w: number) {
    const c = this.clips.all.get(name)!;
    const f = (c.loop ? at - Math.floor(at) : within(at, 0, 1)) * c.n;
    const i = Math.min(Math.floor(f), c.n - 1);
    const n = c.bones.length;
    for (let b = 0; b < n; b++) {
      q0.fromArray(c.turns, (i * n + b) * 4).slerp(q1.fromArray(c.turns, ((i + 1) * n + b) * 4), f - i);
      this.L[c.bones[b]].slerp(q0, w);
    }
  }

  // ---------------------------------------------- every frame

  update(dt: number, s: PersonState) {
    const dirt = s.dirt ?? 0;
    this.smudge.step = dirt & 3;
    this.smudge.clean = dirt > 3;
    this.smudge.tick(dt);
    dt = Math.min(dt, 0.1);
    this.time += dt;
    if (this.fresh || (s.feet.distanceTo(this.last) > 1.5 && s.pose === this.pose)) this.appear(s);
    const seated = s.pose !== 'stand' && s.pose !== 'jump';
    if (s.pose !== this.pose) this.change(s);
    this.since += dt;
    this.k = Math.min(1, this.k + dt / this.long);
    const own = s.pose === 'stand' ? 'ground' : s.pose;
    const k = ease(this.k);
    for (const n of Object.keys(this.kind) as (keyof Person['kind'])[])
      this.kind[n] = lerp(this.before[n], n === own ? 1 : 0, k);
    this.go(dt, s, seated);
    this.mix(dt, s);
    this.turnHead(dt, s);
    this.hips.y -= this.drop;
    this.place();
    this.fold(dt, s);
    this.ground0(dt);
    this.settle(dt, s, seated);
    this.legs(dt, s, seated);
    this.pair(dt, s);
    this.arms(s);
    this.greeting.pose(
      dt,
      !hides(s.pose) && !s.climb && !s.keys && !this.duo.k && !(s.pose === 'drive' && this.hold > 0.5),
      this.hold > 0.5,
      this.limbs,
    );
    this.signs(hides(s.pose) && s.sign ? { ...s, sign: null } : s);
    this.slices(dt);
    for (const l of ['l', 'r'] as const) {
      this.wring(l);
      this.limbs2[l]?.follow(this.bone);
    }
    for (let i = 0; i < this.bones.length; i++) this.bones[i].quaternion.copy(this.L[i]);
    this.bones[0].position.copy(this.hips);
    this.sphere.center.copy(this.hips);
    for (const [a, b] of this.copies) {
      b.position.copy(a.position);
      b.quaternion.copy(a.quaternion);
      b.visible = a.visible;
      const [m, n] = [a, b] as THREE.Mesh[];
      if (n.material !== m.material) n.material = m.material;
      if (n.geometry !== m.geometry) n.geometry = m.geometry;
    }
    const { duo } = this;
    if (duo.now?.spoon && duo.kind !== 'ukulele' && duo.kind)
      for (const [a, b] of this.copies) {
        const own = utensils.get(a);
        const of = helpings.get(a);
        if (own) serve(b, own, duo.kind, duo.now.spoon, stages(duo.k).right);
        else if (of) b.visible = of.visible && loaded(duo.t);
      }
    this.last.copy(s.feet);
  }
  readonly greeting = new Wave();
  private limbs = {
    at: (n: string) => this.P[this.ix(n)],
    turn: (n: string) => this.W[this.ix(n)],
    swing: (n: string, by: THREE.Quaternion) => this.swing(this.ix(n), by),
  };
  /** Takes the light of the place it is in. */
  shine(room: Room, dt = Infinity) {
    this.light.follow(room, v0.copy(this.hips).applyMatrix4(this.root.matrixWorld), dt);
  }
  /** On the way down or up. */
  bending = false;
  /** Where the eyes are, in the world. */
  eyes(out = new THREE.Vector3()) {
    return out
      .copy(this.P[this.ix('eye_l')])
      .add(this.P[this.ix('eye_r')])
      .multiplyScalar(0.5)
      .applyQuaternion(this.root.quaternion)
      .add(this.root.position);
  }
  /** Where a ray first meets the body, in meters along it, or null. The body is a few thick lines between its joints. */
  aim(ray: THREE.Ray): number | null {
    const from = ray.origin.clone().sub(this.root.position);
    const turn = q0.copy(this.root.quaternion).invert();
    const way = ray.direction.clone().applyQuaternion(turn);
    const k = this.facts.height / 1.72;
    let best = Infinity;
    from.applyQuaternion(turn);
    if (Math.hypot(from.x - this.hips.x, from.z - this.hips.z) > 9) return null;
    for (const [a, b, r, more] of BULK) {
      // stepping from ball to ball along each line is exact enough for this
      const A = this.P[this.ix(a)];
      const B = this.P[this.ix(b)];
      const long = A.distanceTo(B);
      const n = Math.max(1, Math.ceil(long / (r * k * 0.5)));
      for (let i = 0; i <= n; i++) {
        const c = v0
          .copy(A)
          .lerp(B, (i / n) * (1 + more))
          .sub(from);
        const t = c.dot(way);
        const d = r * k;
        if (t < 0) continue;
        const off = c.lengthSq() - t * t;
        if (off < d * d) best = Math.min(best, Math.max(0, t - Math.sqrt(d * d - off)));
      }
    }
    return best === Infinity ? null : best;
  }
  /** The spots of both soles that should stand still right now, for tests. */
  get soles() {
    return this.feet.map(f => ({ side: f.side, down: f.down, x: f.pin.x, y: f.pin.y, z: f.pin.z }));
  }

  /** Stands there at once, without walking. */
  private appear(s: PersonState) {
    this.fresh = false;
    this.pose = s.pose;
    const own = s.pose === 'stand' ? 'ground' : s.pose;
    for (const n of Object.keys(this.kind) as (keyof Person['kind'])[])
      this.kind[n] = this.before[n] = n === own ? 1 : 0;
    this.k = 1;
    this.since = 0;
    this.facing = s.way ?? s.yaw;
    this.last.copy(s.feet);
    this.y = s.feet.y;
    this.speed.set(0, 0);
    this.look.set(0, 0);
    this.drop = 0;
    this.find(s);
    for (const f of this.feet) {
      f.off.set(0, 0, 0);
      f.turn = 0;
      f.known = f.landed = false;
      f.stepping = -1;
    }
  }
  /** From standing to sitting, and so on. */
  private change(s: PersonState) {
    const jump = s.pose === 'jump';
    const land = this.pose === 'jump';
    const far = !jump && !land;
    this.pose = s.pose;
    this.before = { ...this.kind };
    this.k = 0;
    this.since = 0;
    this.long = jump ? 0.1 : land ? 0.24 : 0.85;
    if (jump) this.air = 0;
    if (land) this.landed = 0;
    this.from.copy(this.root.position);
    this.fromTurn.copy(this.root.quaternion);
    for (const f of this.feet) {
      f.start.copy(f.at);
      f.stepping = -1;
      if (far) {
        f.off.set(0, 0, 0);
        f.turn = 0;
        f.known = false;
      }
    }
    this.sat = far;
    this.find(s);
    if (s.way !== undefined && s.pose !== 'stand') this.facing = s.way;
  }
  private sat = false;
  private high0 = 0;
  /** Looks for the top of the seat or bed below the eyes. */
  private find(s: PersonState) {
    if (s.pose === 'stand' || s.pose === 'jump' || s.pose === 'climb' || hides(s.pose)) return;
    const lie = s.pose === 'lie';
    this.high0 = s.eye;
    this.seat = s.eye - (lie ? BED : (SEAT * this.tall) / USUAL);
    if (!this.below || s.pose === 'drive') return;
    const yaw = s.way ?? s.yaw;
    const ahead = lie ? 0.55 : 0.05;
    const y = this.below(
      v0.set(s.feet.x - Math.sin(yaw) * ahead, s.feet.y + s.eye - 0.05, s.feet.z - Math.cos(yaw) * ahead),
    );
    if (y !== null) {
      const h = y - s.feet.y;
      if (h > s.eye - 0.95 && h < s.eye - 0.15) this.seat = h;
    }
    this.bed = 0;
    if (lie) {
      // on a chaise the body follows its bends: the hips in the low place, the knees over the peak, and the feet lower again
      const at = (d: number) =>
        this.below!(v0.set(s.feet.x - Math.sin(yaw) * d, s.feet.y + s.eye - 0.05, s.feet.z - Math.cos(yaw) * d)) ?? -9;
      const hips = at(0.34);
      const knees = at(0.78);
      const feet = at(1.2);
      if (knees > hips + 0.045 && knees > feet + 0.045 && feet > s.feet.y + 0.2) {
        this.bed = 1;
        this.seat = hips - s.feet.y;
      }
    }
    this.edge(s);
  }

  /** How far the front of a seat is ahead of the eyes. Short legs have to sit farther forward on a deep sofa, or the shins go through it. */
  private edge(s: PersonState) {
    this.front = 0;
    if (!this.below || s.pose !== 'chair') return;
    const yaw = s.way ?? s.yaw;
    const top = s.feet.y + this.seat;
    for (let d = 0.2; d < 0.75; d += 0.04) {
      const y = this.below(v0.set(s.feet.x - Math.sin(yaw) * d, top + 0.1, s.feet.z - Math.cos(yaw) * d));
      if (y === null || y < top - 0.1) {
        this.front = d;
        return;
      }
    }
  }

  /** Which way the body faces, and how it walks. */
  private go(dt: number, s: PersonState, seated: boolean) {
    const { share } = this;
    const moved = Math.hypot(s.feet.x - this.last.x, s.feet.z - this.last.z);
    const measured = dt > 0 ? moved / dt : 0;
    const told = Math.hypot(s.ahead, s.side);
    const calm = (n: number) => Math.exp(-n * dt);
    this.air += dt;
    this.landed += dt;
    // Against a wall the visitor wants to walk but does not. Feet follow what really happens.
    const goal = Math.min(told, measured * 1.3 + 0.05);
    v0.set(s.ahead, s.side, 0).multiplyScalar(told > 1e-3 ? goal / told : 0);
    this.speed.x = lerp(v0.x, this.speed.x, calm(14));
    this.speed.y = lerp(v0.y, this.speed.y, calm(14));
    const v = this.speed.length();
    const moving = v > 0.12 && !seated;
    const want = new Map<string, number>();
    let lean = 0;
    if (moving) {
      const a = Math.atan2(-this.speed.y, this.speed.x);
      const wide = Math.abs(a);
      const sideways =
        soft(wide, 55 * RAD, 75 * RAD) * (1 - soft(wide, 105 * RAD, 125 * RAD)) * (1 - soft(v, 0.8, 1.5));
      const rear = wide > (this.rear ? 100 : 118) * RAD;
      this.rear = rear; // a: where they go, seen from where they look, to the left
      lean = (rear ? wrap(a - Math.PI) : a) * (1 - sideways);
      const full = Math.min(1, Math.sqrt(v / 2.2));
      const fast = rear ? 0 : soft(v, 2.7, 4.1);
      want.set(a > 0 ? 'side-left' : 'side-right', sideways * full);
      const rest = (1 - sideways) * full;
      if (rear) want.set('back', rest);
      else {
        want.set('hurry', rest * fast);
        want.set('walk', rest * (1 - fast));
      }
      if (this.still) {
        this.still = false;
        this.phase = a > 0.4 ? 0.02 : 0.55;
      }
    } else if (!this.still) {
      this.still = true;
      this.uneasy = 0;
    }
    const worm = s.pose === 'tummy' && measured > 0.04 && told > 0.04;
    this.worm = lerp(worm ? 1 : 0, this.worm, calm(7));
    if (worm) this.wriggle += (moved / (this.clips.all.get('crawl')!.stride * this.ratio)) * (s.ahead < -0.05 ? -1 : 1);
    if (hides(s.pose) && s.way !== undefined) {
      this.facing += wrap(s.way - this.facing) * (1 - calm(12));
      this.turning = 0;
    } else if (seated) {
      if (s.way === undefined && this.since < 0.4) this.facing = s.yaw;
      this.turning = 0;
    } else if (moving) {
      this.turning = 0;
      this.facing += wrap(s.yaw + lean - this.facing) * (1 - calm(9));
    } else {
      // the head turns first. The feet follow when it gets uncomfortable
      const d = wrap(s.yaw - this.facing);
      this.uneasy = Math.abs(d) > 9 * RAD ? this.uneasy + dt : 0;
      if (!this.turning && (Math.abs(d) > 48 * RAD || this.uneasy > 1.6)) {
        this.turning = Math.sign(d);
        this.spun = d > 0 ? 0.62 : 0.12;
      }
      if (this.turning) {
        const rate = within(Math.abs(d) * 4.5, 80 * RAD, 420 * RAD) * dt;
        const by = Math.min(Math.abs(d), rate) * Math.sign(d);
        this.facing += by;
        this.spun += Math.abs(by) / (Math.PI / 2);
        want.set(by > 0 ? 'turn-left' : 'turn-right', 1);
        if (Math.abs(d) < 2 * RAD) this.turning = 0;
      }
      if (Math.abs(d) > 82 * RAD) {
        this.facing = s.yaw - Math.sign(d) * 82 * RAD;
      }
    }
    let sum = 0;
    for (const n of [...GAITS, ...TURNS]) {
      const w = lerp(want.get(n) ?? 0, share.get(n)!, calm(moving ? 11 : 9));
      share.set(n, w < 0.002 ? 0 : w);
      sum += share.get(n)!;
    }
    share.set('stand', Math.max(0, 1 - sum));
    let step = 0;
    for (const n of GAITS) step += share.get(n)! * this.clips.all.get(n)!.stride * this.ratio;
    step *= 1 - 0.35 * this.duck;
    if (step > 0) this.phase += Math.min(moved / Math.max(step, 0.45), 2.8 * dt);
  }
  private squash = 0;
  private worm = 0;
  private wriggle = 0;
  private rear = false;
  private still = true;
  private from2 = new THREE.Vector3();
  private even = 1;
  private end = new THREE.Vector3();
  private endTurn = new THREE.Quaternion();

  private mix(dt: number, s: PersonState) {
    const { kind, share, L } = this;
    const t = this.time;
    for (const q of L) q.set(0, 0, 0, 0);
    this.hips.set(0, 0, 0);
    const at = (n: string) => t / this.clips.all.get(n)!.seconds;
    if (kind.ground > 0)
      for (const n of ['stand', ...GAITS, ...TURNS]) {
        const w = share.get(n)! * kind.ground;
        if (w > 0) this.add(n, n === 'stand' ? at(n) : n.startsWith('turn') ? this.spun : this.phase, w);
      }
    if (kind.climb > 0) this.add('stand', at('stand'), kind.climb);
    if (kind.jump > 0)
      this.add(
        'jump',
        this.pose === 'jump' ? Math.min(0.72, 0.18 + this.air * 0.9) : 0.8 + this.landed * 0.75,
        kind.jump,
      );
    // The hips of a taller person travel farther. While somebody sits, they are where the seat is.
    const { hip } = this.clips;
    const { ratio } = this;
    const r = this.rest[0];
    const legs = this.rest[this.feet[0].thigh].y;
    const on = (n: string, w: number, y: number) => {
      if (w <= 0) return;
      this.add(n, at(n), w);
      this.hips.y += w * (hip.y + (y - r.y) / ratio - this.clips.all.get(n)!.hips![1]);
    };
    on('sit', kind.chair, this.seat + HIP * ratio - legs);
    on('swing', kind.swing, this.seat + HIP * ratio - legs);
    on('drive', kind.drive, (s.ride?.seat.y ?? SEAT) + HIP * ratio - legs);
    on('lie', kind.lie, this.seat + 0.122 * ratio);
    for (const n of HIDING)
      if (kind[n] > 0) {
        const crawls = n === 'tummy' ? this.worm : 0;
        this.add(n, at(n), kind[n] * (1 - crawls));
        if (crawls > 0.002) this.add('crawl', this.wriggle, kind[n] * crawls);
      }
    for (const q of L) q.normalize();
    this.hips.sub(hip).multiplyScalar(ratio).add(r);
    const flat = kind.tummy + kind.supine + kind.side ? within((0.19 - s.eye) / 0.06, 0, 1) : 0;
    this.squash = Math.abs(flat - this.squash) < 0.004 ? flat : lerp(flat, this.squash, Math.exp(-7 * dt));
    if (this.squash) {
      const w = this.squash * kind.tummy;
      this.bend('neck', 12 * RAD * w, 0);
      this.bend('head', 6 * RAD * w, 0);
    } // under a bed, the chin goes down to the floor
  }

  /** Looks where the visitor looks: first the eyes and the head, then the chest. Also blinking, and what the right hand does. */
  private turnHead(dt: number, s: PersonState) {
    const { kind, look } = this;
    const lie = kind.lie;
    const hid = HIDING.reduce((a, n) => a + kind[n], 0);
    const most = lerp(lerp(80, 48, lie), 42, hid) * RAD;
    const k = 1 - Math.exp(-14 * dt);
    const y = within(wrap(s.yaw - this.facing), -most, most);
    const x = within(-s.pitch, -58 * RAD, 55 * RAD);
    look.x += (y - look.x) * k;
    look.y += (x - look.y) * k;
    const bow =
      this.k < 1 && this.sat && !lie
        ? Math.sin(Math.PI * this.k) * 0.5 * Math.max(kind.chair, this.before.chair)
        : kind.drive * Math.max(0, 1.6 - this.facts.height) * 0.9; // sitting down and getting up, the chest goes forward
    const chest = 0.5 * (1 - lie * 0.9) * (1 - hid * 0.8);
    const t = look.x;
    const p = look.y * (1 - lie) * (1 - hid * 0.6);
    for (const n of ['spine', 'chest', 'upchest'])
      this.bend(n, p * 0.06 + (this.rise * lie) / 3 + bow / 3, (t * chest) / 3);
    const up = lie * within((Math.PI / 2 - this.rise) * 0.55 + look.y * 0.4, -8 * RAD, 46 * RAD);
    const head = t * (1 - chest);
    this.bend('neck', p * 0.24 + up * 0.5, head * 0.4);
    this.bend('head', p * 0.5 + up * 0.5 - bow * 0.6, head * 0.52);
    const { gaze, blink } = this;
    if (this.time > gaze.next) {
      gaze.next = this.time + 0.7 + Math.random() * 2.4;
      gaze.nx = (Math.random() - 0.5) * 5 * RAD;
      gaze.ny = (Math.random() - 0.5) * 3 * RAD;
    }
    const quick = 1 - Math.exp(-40 * dt);
    gaze.x += (gaze.nx - gaze.x) * quick;
    gaze.y += (gaze.ny - gaze.y) * quick;
    for (const e of ['eye_l', 'eye_r'])
      this.bend(e, within(p * 0.14 + gaze.y, -0.2, 0.2), within(head * 0.08 + gaze.x, -0.3, 0.3));
    if (this.time > blink.next) {
      blink.t = 0;
      blink.next = this.time + (Math.random() < 0.12 ? 0.32 : 2 + Math.random() * 4.2);
    }
    blink.t += dt;
    const shut = blink.t < 0.07 ? blink.t / 0.07 : blink.t < 0.1 ? 1 : Math.max(0, 1 - (blink.t - 0.1) / 0.13);
    const down = within(p * 0.16, -0.05, 0.16);
    for (const l of ['lid_l', 'lid_r']) this.bend(l, this.facts.blink * Math.max(ease(shut), down, kind.count), 0);
    // The right arm: holding, sipping, touching. It lies over whatever the rest of the body does.
    const { act } = this;
    const full = !!s.held && !GRIPPED.test(s.held);
    if (full) this.holds = CUPPED.test(s.held) ? 'hold-can' : 'hold-remote';
    this.hold = lerp(full ? 1 : 0, this.hold, Math.exp(-9 * dt));
    if (this.hold > 0.004) this.over(this.holds, this.time / 4, this.hold);
    if (s.using && !act.was && !act.name && !this.duo.k) {
      act.name = CUPPED.test(s.held) ? 'sip' : 'use';
      act.t = 0;
    }
    act.was = s.using;
    if (act.name) {
      const { seconds } = this.clips.all.get(act.name)!;
      act.t += dt / seconds;
      if (act.t >= 1) act.name = '';
      else if (!(act.name === 'use' && this.hold > 0.5))
        this.over(act.name, act.t, soft(act.t, 0, 0.14) * (1 - soft(act.t, 0.86, 1)));
    }
  }

  /** How high the eyes of a visitor with this character are. */
  private readonly tall: number;
  private low: number;
  private duck = 0;
  private curl = 0;
  private flat: { at: THREE.Vector3; way: THREE.Quaternion }[] | null = null;
  /** Ducks: the hips go down between the feet, the back leans over, and the head keeps looking ahead. Lower still, the person kneels and folds forward over the knees. The feet stay where the clips have them. */
  private fold(dt: number, s: PersonState) {
    const TALL = this.tall;
    const k0 = TALL / USUAL;
    const eye = s.pose === 'stand' && s.eye < TALL - 0.015 ? s.eye : TALL;
    this.low = this.since === 0 || dt === 0 ? eye : lerp(eye, this.low, Math.exp(-16 * dt));
    this.bending = Math.abs(this.low - eye) > 0.003 || (this.sat && this.since < this.long + 0.15);
    const on = Math.max(0, this.kind.ground);
    const duck = (this.duck = within((TALL - this.low) / (TALL - DUCK * k0), 0, 1) * on);
    const curl = (this.curl = within((DUCK * k0 - this.low) / ((DUCK - CURL) * k0), 0, 1) * on);
    if (duck < 0.004) {
      this.flat = null;
      this.duck = this.curl = 0;
      return;
    }
    const { feet, facts } = this;
    const thigh = () => (this.P[feet[0].thigh].y + this.P[feet[1].thigh].y) / 2;
    const high = thigh();
    const long = this.rest[feet[0].toe].y;
    const pitch = (8 * duck + 66 * curl) * RAD;
    const size = facts.leg / 0.84;
    this.flat = feet.map((f, i) => {
      // the feet a little wider apart, kneeling, they stand on the toes behind
      const k = i ? -1 : 1;
      const at = this.P[f.foot].clone();
      const way = this.W[f.foot].clone();
      const ball = new THREE.Vector3(0, long, -facts.ankle);
      at.x += k * (0.035 * duck + 0.02 * curl);
      at.z = lerp(at.z * (1 - 0.35 * duck), at.z * 0.4 - 0.5 * size, curl);
      at.add(v0.copy(ball).applyQuaternion(way));
      way.premultiply(q0.setFromAxisAngle(X, pitch)).premultiply(q0.setFromAxisAngle(UP, k * 10 * RAD * duck));
      at.sub(ball.applyQuaternion(way));
      this.bend(f.side === 'l' ? 'toe_l' : 'toe_r', pitch, 0);
      return { at, way };
    });
    const hip = (24 * duck + 40 * curl) * RAD;
    const back = (30 * duck + 6 * curl) * RAD;
    const up = (hip + back) * lerp(0.92, 0.6, curl);
    this.bend('hips', hip, 0);
    for (const n of ['spine', 'chest', 'upchest']) this.bend(n, back / 3, 0);
    this.bend('neck', -up * 0.42, 0);
    this.bend('head', -up * 0.58, 0);
    this.place();
    const [f, g] = feet;
    const l = this.P[f.thigh].distanceTo(this.P[f.shin]);
    const m = this.P[f.shin].distanceTo(this.P[f.foot]);
    const a = this.flat[this.flat[0].at.z < this.flat[1].at.z ? 0 : 1].at;
    const knee = 0.105 * size;
    const ahead = a.z + Math.sqrt(Math.max(0, m * m - (a.y - knee) ** 2));
    const sit = ahead - 0.31 * size;
    const kneel = knee + Math.sqrt(Math.max(0, l * l - (ahead - sit) ** 2)); // so high that the knee further back is on the floor
    const z = (this.P[f.thigh].z + this.P[g.thigh].z) / 2;
    this.hips.z += lerp(-0.22 * duck * size, sit - z, curl);
    this.hips.y += lerp(high, lerp(facts.ankle + facts.leg * 0.44, kneel, curl), duck) - thigh();
    this.place();
    feet.forEach((f, i) => {
      this.swing(f.thigh, q1.setFromAxisAngle(X, -hip - 45 * RAD * duck));
      this.swing(f.shin, q1.setFromAxisAngle(X, 90 * RAD * duck));
      this.swing(f.thigh, q1.setFromAxisAngle(UP, (i ? -1 : 1) * (10 * duck - 2 * curl) * RAD));
    }); // the knees go ahead and a little apart
    const { hold } = this;
    if (hold > 0.01) this.swing(this.ix('arm_r'), q1.setFromAxisAngle(X, -(hip + back) * hold)); // a can stays upright
  }

  private touch: { m: THREE.SkinnedMesh; at: number[] }[] | null = null;
  private down = 0;
  /** Hiding: the lowest spot of body and clothes comes to rest on the floor, whoever it is and whatever they wear. A sample of the points is enough to find it. */
  private ground0(dt: number) {
    const w = HIDING.reduce((a, n) => a + this.kind[n], 0);
    if (w < 0.004) {
      if (this.down) {
        this.down = 0;
        LINES.forEach((_, i) => this.ground.part(i, v0.set(0, 9, 0), v0, 0, 0));
      }
      this.ground.wide(1.7);
      return;
    }
    this.ground.wide(3);
    const low = this.lowest();
    this.down = this.since === 0 || !this.down ? low : lerp(low, this.down, Math.exp(-20 * dt));
    this.hips.y -= this.down * Math.min(1, w);
    this.place();
    LINES.forEach(([a, b, thick], i) => this.ground.part(i, this.P[this.ix(a)], this.P[this.ix(b)], thick, w));
  }
  private lowest() {
    const q = this.meshes[0].skeleton;
    this.touch ??= this.meshes
      .filter(m => m.name !== 'cornea')
      .map(m => {
        const n = m.geometry.attributes.position.count;
        const step = Math.max(1, Math.floor(n / 900));
        return { m, at: Array.from({ length: Math.floor(n / step) }, (_, i) => i * step) };
      });
    const all = this.bones.map((_, i) =>
      new THREE.Matrix4().compose(this.P[i], this.W[i], v0.set(1, 1, 1)).multiply(q.boneInverses[i]),
    );
    let y = Infinity;
    for (const { m, at } of this.touch) {
      const p = m.geometry.attributes.position;
      const J = m.geometry.attributes.skinIndex;
      const S = m.geometry.attributes.skinWeight;
      for (const i of at) {
        let h = 0;
        v0.fromBufferAttribute(p, i).applyMatrix4(m.bindMatrix);
        for (let k = 0; k < 4; k++) {
          const u = S.getComponent(i, k);
          if (u) {
            const e = all[J.getComponent(i, k)].elements;
            h += u * (e[1] * v0.x + e[5] * v0.y + e[9] * v0.z + e[13]);
          }
        }
        if (h < y) y = h;
      }
    }
    return y;
  }

  /** Puts the whole person where they belong. */
  private settle(dt: number, s: PersonState, seated: boolean) {
    const { root } = this;
    const step = 1 - Math.exp(-13 * dt);
    const turn = q0.setFromAxisAngle(UP, this.facing + Math.PI);
    this.y = s.pose === 'jump' || this.landed < 0.1 || seated ? s.feet.y : lerp(this.y, s.feet.y, step);
    const goal = v0.set(s.feet.x, this.y, s.feet.z);
    if (s.ride && s.pose === 'drive') {
      goal.set(s.ride.seat.x, 0, s.ride.seat.z);
      s.ride.root.localToWorld(goal);
      s.ride.root.getWorldQuaternion(turn);
    } else if (s.pose === 'climb') {
      goal.add(
        v1
          .set(Math.sin(this.facing), 0, Math.cos(this.facing))
          .multiplyScalar(((s.upright ? 0.16 : 0.3) * this.facts.height) / 1.78),
      );
      goal.y -= 0.03;
      turn.multiply(q1.setFromAxisAngle(X, s.upright ? 0.05 : 0.17));
    } // out from the rungs, and leaning along with them. On the walker they stand upright
    else if (seated && !hides(s.pose)) {
      if (Math.abs(s.eye - this.high0) > 0.004) this.find(s); // the eyes stay where the visitor's eyes are, so a mirror shows them at the right place
      const e = v1.copy(this.P[this.ix('eye_l')]).add(this.P[this.ix('eye_r')]).multiplyScalar(0.5);
      const high = e.y;
      if (s.pose === 'lie')
        this.rise = within(this.rise + within(s.eye - high, -0.2, 0.2) * Math.min(1, dt * 5) * 1.6, 0, 62 * RAD);
      e.y = 0;
      if (this.since < 1) this.checked = false;
      else if (!this.checked) {
        this.checked = true;
        this.edge(s);
      } // a chair that is pulled out has arrived by now
      const h = this.P[this.feet[0].thigh];
      const knee = h.z + h.distanceTo(this.P[this.feet[0].shin]) * 0.97 - e.z;
      const want = this.front ? within(this.front + 0.05 - knee, 0, 0.2) : 0;
      this.slid = this.since < 0.1 ? want : lerp(want, this.slid, step > 0 ? 1 - step : 1);
      e.z -= this.slid;
      goal.sub(e.applyQuaternion(turn));
    } else if (hides(s.pose)) {
      // lying and sitting on the floor, the eyes are where the visitor's are. On the feet, the body is
      if (EYED.includes(s.pose)) {
        const e = v1.copy(this.P[this.ix('eye_l')]).add(this.P[this.ix('eye_r')]).multiplyScalar(0.5);
        e.y = 0;
        goal.sub(e.applyQuaternion(turn));
      } else if (s.pose === 'wall')
        goal.sub(v1.set(Math.sin(this.facing + Math.PI), 0, Math.cos(this.facing + Math.PI)).multiplyScalar(0.05));
    } else if (this.mine) {
      // on the feet, the visitor looks out of the character's eyes, so that the own body is where it belongs when they look down
      const e = v1.copy(this.P[this.ix('eye_l')]).add(this.P[this.ix('eye_r')]).multiplyScalar(0.5);
      const k = this.since === 0 && this.k === 1 ? 1 : 1 - Math.exp(-7 * dt);
      this.ahead.x += (e.x - this.ahead.x) * k;
      this.ahead.y += (e.z - this.ahead.y) * k;
      goal.sub(v1.set(this.ahead.x, 0, this.ahead.y).applyQuaternion(turn));
    }
    this.end.copy(goal);
    this.endTurn.copy(turn);
    if (this.k < 1 && this.sat) {
      const k = ease(this.k);
      root.position.lerpVectors(this.from, goal, k);
      root.quaternion.slerpQuaternions(this.fromTurn, turn, k);
    } else {
      root.position.copy(goal);
      root.quaternion.copy(turn);
    }
    root.updateMatrixWorld(true);
  }

  /** Feet stand still while they carry weight, whatever the clips and the turns of the body do. */
  private legs(dt: number, s: PersonState, seated: boolean) {
    if (this.bed && this.kind.lie > 0)
      for (const f of this.feet) {
        this.swing(f.thigh, q1.setFromAxisAngle(X, -9 * RAD * this.kind.lie));
        this.swing(f.shin, q1.setFromAxisAngle(X, 22 * RAD * this.kind.lie));
      }
    const { root, kind, share } = this;
    const inv = q0.copy(root.quaternion).invert().clone();
    const still = Math.max(0, kind.ground);
    const { ankle } = this.facts;
    const long = this.rest[this.feet[0].toe].y;
    const facts = this.speed.length() > 0.12 && !seated;
    let best = '';
    let most = 0.12;
    let need = 0;
    for (const n of facts ? GAITS : TURNS)
      if (share.get(n)! > most) {
        best = n;
        most = share.get(n)!;
      }
    const clip = best ? this.clips.all.get(best)! : null;
    const at = facts ? this.phase : this.spun;
    const shift = this.k < 1 && this.sat;
    const moves =
      this.below && facts
        ? new THREE.Vector3(s.feet.x, 0, s.feet.z).sub(v0.set(this.from2.x, 0, this.from2.z)).setLength(0.16)
        : null;
    this.from2.copy(s.feet); // a foot on its way looks a little ahead, over the edge of the next step
    const goals = this.feet.map((f, i) => {
      const a = (this.flat?.[i].at ?? this.P[f.foot]).clone();
      const turn = (this.flat?.[i].way ?? this.W[f.foot]).clone();
      const sign = i ? -1 : 1;
      const chair = new THREE.Vector3();
      if (kind.chair > 0) {
        // under a low seat the feet stand ahead, from a high stool they hang
        const h = this.P[f.thigh];
        const l = h.distanceTo(this.P[f.shin]);
        const m = this.P[f.shin].distanceTo(a);
        const lift = Math.asin(within((m * 0.985 + ankle - h.y) / l, -0.42, 0.75));
        const knee = h.y + Math.sin(lift) * l;
        const y = Math.max(ankle, knee - m * 0.985);
        chair.set(
          lerp(h.x, a.x, 0.8),
          y,
          h.z + Math.cos(lift) * l + Math.min(0.02, (y - ankle) * -0.35) + (i ? -0.03 : 0.03),
        );
        a.lerp(chair, kind.chair);
      }
      if (kind.drive > 0) {
        v0.set(sign * 0.23, 0.36 + ankle, Math.min(0.56, this.P[f.thigh].z + this.facts.leg * 0.86));
        a.lerp(v0, kind.drive);
      }
      let on = true;
      let clear = 0;
      if (clip?.contact) {
        const [from, to] = clip.contact[f.side];
        const x = (((at - from) % 1) + 1) % 1;
        on = x < to - from;
        if (!on) clear = Math.sin((Math.PI * (x - to + from)) / (1 - to + from)) ** 0.7 * 0.052 * (1 - 0.6 * most);
      } // a foot on its way is lifted clear of the floor, also in small steps
      const w = a.applyQuaternion(root.quaternion).add(root.position);
      const way = turn.premultiply(root.quaternion);
      const heading = Math.atan2(v0.copy(UP).applyQuaternion(way).x, v0.z);
      let down = still > 0.5 && on && s.pose !== 'jump' && !shift;
      if (f.stepping >= 0) {
        f.stepping += dt / 0.3;
        if (f.stepping >= 1) f.stepping = -1;
        else down = false;
      }
      if (shift) {
        // on the way to a seat or away from it: one foot after the other
        const far = within((this.k - (i ? 0.04 : 0.42)) / 0.5, 0, 1);
        const k = ease(far);
        const high = Math.sin(Math.PI * far) ** 0.8 * 0.055;
        w.copy(this.P[f.foot]);
        if (kind.chair > 0) w.lerp(v0.copy(chair), kind.chair);
        w.applyQuaternion(this.endTurn).add(this.end);
        w.copy(v0.copy(f.start).lerp(w, k));
        w.y += high;
        w.y +=
          Math.max(
            0,
            this.y -
              Math.min(
                v0.set(0, -0.045, -ankle).applyQuaternion(way).y,
                v1.set(0, long, -ankle).applyQuaternion(way).y,
              ) -
              w.y,
          ) * Math.max(0, kind.ground + kind.chair);
        f.known = false;
        f.off.set(0, 0, 0);
        f.turn = 0;
        if (far >= 1 && ['stand', 'chair'].includes(s.pose) && kind.lie + kind.drive + kind.swing < 0.01) {
          if (f.landed) w.copy(f.land);
          else {
            f.landed = true;
            f.land.copy(w);
          }
          f.shift = i ? 0 : -1;
        } else f.landed = false;
      } else if (f.landed && (s.pose === 'stand' || s.pose === 'chair')) {
        // the foot came down a little beside its place: one small step puts it right
        f.shift += dt / (facts ? 0.12 : 0.3);
        if (facts) f.shift = Math.max(0, f.shift);
        const t = within(f.shift, 0, 1);
        v0.copy(f.land).sub(w);
        const wide = Math.hypot(v0.x, v0.z);
        w.addScaledVector(v0, 1 - ease(t));
        w.y += Math.sin(Math.PI * t) ** 0.8 * Math.min(0.045, wide * 0.6);
        f.known = false;
        if (t >= 1) f.landed = false;
      } else if (still > 0.02 && s.pose !== 'jump') {
        if (f.known && down) f.turn = within(f.turn - wrap(heading - f.yaw), -0.9, 0.9);
        else if (f.stepping >= 0) f.turn = f.turn0 * (1 - ease(f.stepping));
        else if (!down) f.turn *= Math.exp(-9 * dt);
        way.premultiply(q1.setFromAxisAngle(UP, f.turn));
        const heel = v0.set(0, -0.045, -ankle).applyQuaternion(way).add(w);
        const ball = v1.set(0, long, -ankle).applyQuaternion(way).add(w);
        const front = soft(heel.y - ball.y, -0.012, 0.012);
        if (f.known && down) {
          const x = lerp(heel.x - f.heel.x, ball.x - f.ball.x, front);
          const z = lerp(heel.z - f.heel.z, ball.z - f.ball.z, front);
          f.off.x -= x;
          f.off.z -= z;
          const far = Math.hypot(f.off.x, f.off.z);
          if (far > 0.3) {
            f.off.x *= 0.3 / far;
            f.off.z *= 0.3 / far;
          }
        } else if (f.stepping >= 0) {
          const k = 1 - ease(f.stepping);
          f.off.x = f.from.x * k;
          f.off.z = f.from.z * k;
        } else if (!down) {
          const k = Math.exp(-10 * dt);
          f.off.x *= k;
          f.off.z *= k;
        }
        const low = Math.min(heel.y, ball.y);
        const under = v2.copy(ball).lerp(heel, 0.4).add(f.off).clone();
        const ahead = moves && !down ? this.floor(under.clone().add(moves), s) : -9;
        const floor = Math.max(this.floor(under, s), ahead);
        const goal = down ? floor - low : Math.max(floor - this.y, floor - low);
        const lift = f.stepping >= 0 ? Math.sin(Math.PI * f.stepping) * 0.045 : 0;
        f.off.y = lerp(goal, f.off.y, Math.exp(-(down ? 30 : 14) * dt));
        f.off.y = Math.max(f.off.y, Math.min(f.off.y + dt * 0.8, floor - 0.001 - low));
        f.floor = floor;
        f.heel.copy(heel);
        f.ball.copy(ball);
        f.yaw = heading;
        f.known = true;
        f.pin.copy(heel).lerp(ball, front).add(f.off);
        w.addScaledVector(f.off, Math.min(1, still * 1.0));
        w.y += Math.max(lift, Math.min(clear, clear + floor - low - f.off.y)) * Math.min(1, still);
        if (!down && this.still && f.stepping < 0 && !this.turning) f.known = false;
      }
      const plate = s.plates?.[i];
      if (plate) {
        // the whole sole lies on the plate and tilts with it, whatever the size of the shoe
        const flat = new THREE.Quaternion()
          .setFromAxisAngle(X, plate.tilt)
          .multiply(SOLE)
          .premultiply(q1.setFromAxisAngle(UP, this.facing + Math.PI));
        w.lerp(
          v0
            .set(0, long * -0.45, ankle)
            .applyQuaternion(flat)
            .add(plate.at),
          kind.climb,
        );
        way.slerp(flat, kind.climb);
      } else if (s.climb) w.lerp(s.climb[i], kind.climb);
      f.down = down;
      f.at.copy(w);
      const t = w.clone().sub(root.position).applyQuaternion(inv);
      const h = this.P[f.thigh];
      const reach = (h.distanceTo(this.P[f.shin]) + this.P[f.shin].distanceTo(this.P[f.foot])) * 0.999;
      const flat = Math.hypot(t.x - h.x, t.z - h.z);
      if (down || plate)
        need = Math.max(need, h.y + this.drop - t.y - Math.sqrt(Math.max(0, reach * reach - flat * flat)));
      if (shift) f.yaw = heading;
      return { t, way: way.premultiply(inv) };
    });
    // Both feet should reach the floor. On a stair the hips come down a little for that.
    // On the walker they stay as low as the longest reach of a step, or a leg would come off its plate, or the hips would bounce.
    if (s.plates && kind.climb > 0.99)
      this.drop = Math.max(within(need + 0.004, 0, 0.3), lerp(within(need, 0, 0.3), this.drop, Math.exp(-0.5 * dt)));
    else this.drop = lerp(within(need, 0, 0.24), this.drop, Math.exp(-16 * dt));
    this.feet.forEach((f, i) => {
      this.to(f.thigh, f.shin, f.foot, goals[i].t);
      if (kind.drive > 0.01) this.spread(f, i ? -1 : 1, kind.drive);
      this.L[f.foot].copy(this.W[f.shin]).invert().multiply(goals[i].way);
      this.place(f.foot);
    });
    // Someone who stopped in the middle of a step, or was turned a little, puts the feet right, one at a time.
    if (!best && still === 1 && !seated && !this.turning && s.pose === 'stand' && this.since > 0.3) {
      const bad = this.feet.map(f => Math.hypot(f.off.x, f.off.z) + Math.abs(f.turn) * 0.16);
      const i = bad[0] > bad[1] ? 0 : 1;
      if (bad[i] > 0.035 && this.feet.every(f => f.stepping < 0)) {
        const f = this.feet[i];
        f.stepping = 0;
        f.from.copy(f.off);
        f.turn0 = f.turn;
      }
    }
    const near = this.ground.body.value as THREE.Vector3;
    this.even = lerp(
      1 - soft(Math.abs(this.feet[0].floor - this.feet[1].floor), 0.03, 0.12),
      this.even,
      Math.exp(-12 * dt),
    );
    near.set(this.hips.x, this.hips.z, this.even * still * soft(1.15, 0.2, 1.1) * (s.pose === 'jump' ? 0.6 : 1));
    this.feet.forEach((f, i) => {
      const t = goals[i].t;
      const y = t.y - ankle;
      v0.copy(UP).applyQuaternion(this.W[f.foot]);
      this.ground.foot(
        i,
        t.x + v0.x * 0.06,
        t.z + v0.z * 0.06,
        Math.exp(-Math.max(0, y) * 16) * this.even * (1 - kind.lie) * (1 - kind.drive),
        v0,
      );
    });
    this.ground.mesh.visible = kind.lie < 0.9 && kind.drive < 0.9;
  }
  /** On the mower, long legs would put the knees up into the steering wheel, so they go out to the sides of it. */
  private spread(f: Foot, side: number, w: number) {
    const hip = this.P[f.thigh].clone();
    const knee = this.P[f.shin].clone();
    const axis = this.P[f.foot].clone().sub(hip).normalize();
    const off = knee.clone().sub(hip);
    off.addScaledVector(axis, -off.dot(axis));
    const out = v0.crossVectors(axis, off).x * side;
    const far = 0.285 - knee.x * side;
    if (far <= 0 || Math.abs(out) < 0.01) return;
    this.swing(
      f.thigh,
      q1
        .setFromAxisAngle(
          axis,
          Math.sign(out) * Math.asin(within(far / Math.abs(out), 0, 0.7)) * w * soft(knee.y, 0.74, 0.84),
        )
        .clone(),
    );
  }
  /** The height a foot stands on at a place. Stairs rise little by little, so a sofa or a table ahead is not taken for one. */
  private floor(p: THREE.Vector3, s: PersonState) {
    if (!this.below) return this.y;
    const { x, z } = p;
    const ox = this.root.position.x;
    const oz = this.root.position.z;
    const d = Math.hypot(x - ox, z - oz);
    const most = 0.12 + 0.85 * d;
    const y = this.below(v3.set(x, this.y + most + 0.02, z));
    if (y === null || y < this.y - Math.max(0.3, most)) return s.feet.y;
    if (y - this.y > 0.22) {
      const half = this.below(v3.set((x + ox) / 2, this.y + most * 0.6 + 0.05, (z + oz) / 2));
      if (half === null || half - this.y < 0.28 * (y - this.y)) return s.feet.y;
    }
    return y;
  }

  private shown = 0;
  private sign: Sign = { shape: 0, open: 0, up: 0, beat: 0 };
  /** The right arm goes ahead with a fist, up and down, and opens it into the sign. */
  private signs(s: PersonState) {
    this.shown += ((s.sign?.up ?? 0) - this.shown) * 0.16;
    if (s.sign) this.sign = s.sign;
    const w = this.shown;
    if (w < 0.01) return;
    const { shape, open, beat } = this.sign;
    const rise = shape ? open : 0;
    const size = this.facts.height / 1.72;
    const arm = this.ix('arm_r');
    const h = this.ix('hand_r');
    const at = this.P[arm]
      .clone()
      .add(v2.set(0.07, -0.17 + beat * 0.15 + rise * 0.06, 0.35 - beat * 0.05).multiplyScalar(size));
    this.to(arm, this.ix('fore_r'), h, v3.copy(this.P[h]).lerp(at, w).clone());
    const flat = rise * 0.92;
    const y = new THREE.Vector3(
      0.12,
      0.05 + beat * 0.45 + rise * 0.95,
      1,
    ).normalize() /* raised, so that the other one sees the palm and the fingers */;
    const back = new THREE.Vector3(-1, 0.1, 0).lerp(v2.set(-0.12, 0.7, -0.7), flat);
    const x = y.clone().cross(back).normalize();
    const z = x.clone().cross(y);
    const way = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
    this.swing(h, new THREE.Quaternion().slerp(way.multiply(q1.copy(this.W[h]).invert()), w));
    fingers(this.sign).forEach((f, n) => {
      for (let j = 0; j < 3; j++) {
        const i = this.ix(`${DIGITS[n]}${j + 1}_r`);
        const q = n ? (j ? q1.identity() : q1.copy(this.even0(i))) : q1.copy(this.rests[i]);
        if (!j) {
          if (!n) q.multiply(q0.setFromAxisAngle(UP, -8 * RAD));
          q.multiply(q0.set(0, 0, Math.sin((-f[0] * RAD) / 2), Math.cos((f[0] * RAD) / 2)));
        }
        this.L[i].slerp(q.multiply(q0.setFromAxisAngle(X, -f[j + 1] * RAD)), w);
      }
    });
    this.place(h);
  }
  private rests: THREE.Quaternion[];
  /** Fingers start from straight, whatever the resting hand does. Only their spread stays. The same as straight() in assets/people/pose.py. */
  private even0(i: number) {
    const y = new THREE.Vector3(0, 1, 0).applyQuaternion(this.rests[i]);
    y.set(y.x * 0.12, y.y, 0).normalize();
    const z = new THREE.Vector3(0, 0, 1);
    const x = y.clone().cross(z);
    return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
  }

  /** 1 while the shoes are golden. */
  readonly gilded = uniform(0) as any;
  private crown: Crown | null = null;
  /** A golden crown, made of `gold`, and golden shoes, or neither. falls: it drops onto the head from above. */
  honor(gold: THREE.Material[] | null, falls = false) {
    if (gold && !this.crown)
      this.crown = new Crown({ bones: this.bones, meshes: this.meshes, size: this.facts.height / 1.72 }, gold, o => {
        o.layers.set(this.mine ? PERSON_LAYER : 0);
        o.layers.enable(PEOPLE_LAYER);
      });
    else if (!gold) {
      this.crown?.off();
      this.crown = null;
    }
    if (gold && falls) this.crown!.drop();
    const now = gold ? 1 : 0;
    if (this.gilded.value !== now) {
      this.gilded.value = now;
      for (const m of this.meshes) touch(m.material as THREE.Material);
    }
    reshape();
  }
  /** Returns true while the crown moves. */
  wearing(dt: number, vr: boolean) {
    this.crown?.show(!vr);
    return !!this.crown?.tick(dt);
  }
  private visor: Visor | null = null;
  /** Puts the VR headset on, with a controller in each hand, or takes it off again. things: those of the house. */
  play(things: THREE.Object3D[] | null) {
    if (!things === !this.visor) return;
    this.visor?.off();
    this.visor =
      things &&
      new Visor({ bones: this.bones, meshes: this.meshes, size: this.facts.height / 1.72 }, things, o =>
        o.layers.set(this.mine ? PERSON_LAYER : 0),
      );
  }
  /** Both arms cut through blocks that only they can see. */
  private slices(dt: number) {
    if (!this.visor) return;
    this.visor.play(dt, this.limbs, this.facts.height / 1.72, (side, at, w) => {
      const c = this.ix(`hand_${side}`);
      this.to(this.ix(`arm_${side}`), this.ix(`fore_${side}`), c, v3.copy(this.P[c]).lerp(at, w).clone());
    });
    for (const side of ['l', 'r'])
      fingers({ shape: 0, open: 0, up: 1, beat: 0 }).forEach((f, n) => {
        for (let j = 0; j < 3; j++) {
          const i = this.ix(`${DIGITS[n]}${j + 1}_${side}`);
          this.L[i].copy(this.rests[i]).multiply(q0.setFromAxisAngle(X, -f[j + 1] * (n ? 0.62 : 0.4) * RAD));
        }
      });
  }

  /** The lower arm shares the turn of the hand, so that long sleeves twist with it. */
  private wring(side: Side) {
    if (!this.armShape) return;
    const u = this.ix(`arm_${side}`);
    const m = this.ix(`armtwist_${side}`);
    const low = this.ix(`fore_${side}`);
    const d = this.rests[u].clone().invert().multiply(this.L[u]);
    const whole = within(wrap(2 * Math.atan2(d.y, d.w)), -2.2, 2.2); // at the shoulder a sleeve hardly turns with the arm, at the elbow it does. Otherwise the shirt is wrung at the armpit
    const back = (k: number) => q0.setFromAxisAngle(UP, -whole * k);
    this.L[u].multiply(back(0.75));
    this.W[u].multiply(back(0.75));
    this.L[m].premultiply(back(-0.45));
    this.W[m].copy(this.W[u]).multiply(this.L[m]);
    this.L[low].premultiply(back(-0.75));
    const f = this.ix(`fore_${side}`);
    const h = this.ix(`hand_${side}`);
    const t = this.ix(`foretwist_${side}`);
    const a = twistOf(this.L[h], this.rests[h]);
    this.L[t].copy(this.rests[t]).premultiply(q0.setFromAxisAngle(UP, a * 0.6));
    this.W[t].copy(this.W[f]).multiply(this.L[t]);
  }
  /** Lays a hand around a thing in the grip that belongs to it. w: how far it is on its way there. */
  private clasp(side: Side, hold: Hold, w: number) {
    this.grab(
      side,
      hold.kind,
      new THREE.Matrix4()
        .compose(this.root.position, this.root.quaternion, v0.set(1, 1, 1))
        .invert()
        .multiply(hold.frame),
      !!hold.free,
      w,
    );
  }
  private reachFor(side: Side, at: THREE.Vector3, turn: THREE.Quaternion, kind: string, w: number) {
    const h = this.ix(`hand_${side}`);
    const a = this.ix(`arm_${side}`);
    const f = this.ix(`fore_${side}`);
    this.to(a, f, h, this.P[h].clone().lerp(at, w));
    // The elbow turns to where the hand wants it.
    const axis = this.P[h].clone().sub(this.P[a]).normalize();
    const flat = (v: THREE.Vector3) => v.addScaledVector(axis, -v.dot(axis)).normalize();
    const now = flat(this.P[f].clone().sub(this.P[a]));
    const pole = this.armShape!.pole(kind, side, turn, axis, new THREE.Vector3());
    this.swing(
      a,
      q1.setFromAxisAngle(axis, Math.atan2(v0.crossVectors(now, pole).dot(axis), now.dot(pole)) * w).clone(),
    );
    this.swing(h, new THREE.Quaternion().slerp(turn.clone().multiply(this.W[h].clone().invert()), w));
    this.close(side, kind, w);
  }
  /** Closes the fingers. */
  private close(side: Side, kind: string, w: number) {
    const q = new THREE.Quaternion();
    DIGITS.forEach((d, n) => {
      for (let j = 0; j < 3; j++)
        this.L[this.ix(`${d}${j + 1}_${side}`)].slerp(this.armShape!.finger(kind, side, n, j, q), w);
    });
    this.place(this.ix(`hand_${side}`));
    this.limbs2[side]!.hold(kind, w);
  }
  private lifts = 0;
  private gripped: (THREE.Vector3 | null)[] | null = null;
  private plays = 0;
  private played: THREE.Vector3[] | null = null;
  private grasps = [0, 0];
  private grasped: (Hold | null)[] = [null, null];
  /** Hands on the wheel, or on the thing they use. */
  private arms(s: PersonState) {
    if (this.armShape) for (const l of ['l', 'r'] as const) this.limbs2[l]!.hold(null);
    this.others(s);
    if (!this.armShape) return;
    this.stoop(s);
    (['l', 'r'] as const).forEach((side, i) => {
      const h = s.holds?.[i];
      if (h && this.armShape!.grips.has(h.kind)) this.grasped[i] = h;
      const on = !!h && this.armShape!.grips.has(h.kind);
      this.grasps[i] += ((on ? 1 : 0) - this.grasps[i]) * 0.14;
      if (this.grasps[i] < 0.01 || !this.grasped[i]) return;
      this.clasp(side, this.grasped[i]!, this.grasps[i] > 0.99 ? 1 : this.grasps[i]);
    });
    if (s.ride && this.kind.drive > 0.01)
      (['l', 'r'] as const).forEach((side, i) => {
        // on the wheel, with the thumbs up along the rim
        const w = this.kind.drive * (i ? 1 - this.hold : 1);
        if (w < 0.01) return;
        const { ride } = s;
        const k = i ? -1 : 1;
        const spin = new THREE.Quaternion().setFromAxisAngle(
          AXIS,
          within(ride!.steer * 5 * 0.25, -0.5, 0.5) - k * 0.45,
        );
        const out = new THREE.Vector3(k * 0.165, 0, 0).applyQuaternion(spin);
        const up = AXIS.clone().normalize().cross(out).normalize();
        if (up.y < 0) up.negate();
        this.grab(
          side,
          FREE,
          barred(out.add(v0.set(WHEEL.x - ride!.seat.x, WHEEL.y, WHEEL.z - ride!.seat.z)), up, !i),
          true,
          w > 0.99 ? 1 : w,
        );
      });
    this.wield(s);
  }
  /** What is in the hand, how it is held, and which of its points the visitor's own hand turns around. */
  private grasp: Grasp | null = null;
  private readonly pivot = new THREE.Vector3();
  private working = 0;
  private task: PersonState['work'] = null;
  /** Lays a hand around something whose frame is seen from the root. Returns where the hand should be. */
  private grab(side: Side, kind: string, frame: THREE.Matrix4, free: boolean, w: number) {
    const shape = this.armShape!;
    const o = new THREE.Vector3();
    const q = new THREE.Quaternion();
    const p = new THREE.Vector3();
    const turn = new THREE.Quaternion();
    const k = side === 'l' ? 1 : -1;
    frame.decompose(o, q, v0);
    if (free)
      spun(
        q,
        shape.easy(kind, side),
        this.P[this.ix(`arm_${side}`)]
          .clone()
          .add(v0.set(k * 0.1, -0.27, -0.03).multiplyScalar(this.lengths[1] / 0.264))
          .sub(o),
      );
    shape.hand({ kind, frame: new THREE.Matrix4().compose(o, q, v0.set(1, 1, 1)) }, side, p, turn);
    this.reachFor(side, p, turn, kind, w);
    return new THREE.Matrix4().compose(p, turn, v0.set(1, 1, 1));
  }
  /** Holds what is in the hand: at ease, at work, or on its way to the mouth. Everything stays upright, and the hands go where they belong on it. */
  private wield(s: PersonState) {
    const { act, grasp: g } = this;
    const shape = this.armShape!;
    if (s.work) this.task = { ...s.work, at: s.work.at.clone(), turn: s.work.turn.clone() };
    this.working += ((s.work?.k ?? 0) - this.working) * 0.35;
    const busy = this.task && this.working > 0.01 ? this.working : 0;
    const back = busy
      ? new THREE.Matrix4().compose(this.root.position, this.root.quaternion, v1.set(1, 1, 1)).invert()
      : null;
    const there = busy
      ? back!.multiply(new THREE.Matrix4().compose(this.task!.at, this.task!.turn, v1.set(1, 1, 1)))
      : null;
    const one = (w: number) => (w > 0.99 ? 1 : w);
    if (there) this.lean(new THREE.Vector3().setFromMatrixPosition(there), busy);
    if (!g) {
      const kind = this.task?.bare;
      if (there && kind && shape.grips.has(kind) && !s.held) this.grab('r', kind, there, false, one(busy));
      return;
    }
    const full =
      one(this.hold) * (act.name === 'use' ? 1 - 0.85 * soft(act.t, 0.1, 0.42) * (1 - soft(act.t, 0.58, 0.95)) : 1);
    if (full < 0.01) return;
    const { thing: T, right, left } = this.atEase(g);
    if (there)
      mixed(T, there.multiply(new THREE.Matrix4().makeTranslation(-this.pivot.x, -this.pivot.y, -this.pivot.z)), busy);
    const { duo } = this;
    const step = duo.now ? stages(duo.k) : null;
    if (step) mixed(T, duo.now!.thing, step.thing);
    if (act.name === 'sip') mixed(T, this.mouthful(g, s.held), soft(act.t, 0.1, 0.36) * (1 - soft(act.t, 0.68, 0.94)));
    const hand = this.grab(
      'r',
      g.hand,
      T.clone().multiply(there && g.works ? lower(g, g.frame, this.tall) : right),
      g.hand === FREE,
      full,
    );
    hand.invert().multiply(T).decompose(this.grip.position, this.grip.quaternion, v0);
    if (step) {
      // the other hand comes under the bowl, then this one lets go and takes the spoon. What they hold stays with the body, not with the hand that eats
      const { right: r, left: l } = duo.now!;
      const h = this.ix('hand_r');
      if (step.left > 0.01) this.grab('l', l.hand, T.clone().multiply(l.frame), false, full * step.left);
      if (step.off > 0.01) this.grab('r', r.hand, T.clone().multiply(r.frame), false, full * step.off);
      new THREE.Matrix4()
        .compose(this.P[h], this.W[h], v1.set(1, 1, 1))
        .invert()
        .multiply(T)
        .decompose(this.grip.position, this.grip.quaternion, v0);
      return;
    }
    if (left) {
      const w = full * (g.works ? busy : 1);
      if (w > 0.01) this.grab('l', g.hand, T.clone().multiply(lower(g, left, this.tall)), g.hand === FREE, w);
    }
  }
  /** Bends toward the handles of a tool, just as far as the arms need, and turns the shoulder of a single hand toward it. */
  private stooped = 0;
  private stoop(s: PersonState) {
    const on = s.holds && !s.climb && this.kind.ground > 0.5;
    const back = new THREE.Matrix4().compose(this.root.position, this.root.quaternion, v0.set(1, 1, 1)).invert();
    const reach = (this.lengths[0] + this.lengths[1]) * 0.985;
    const goal: { a: number; at: THREE.Vector3 }[] = [];
    if (on)
      s.holds!.forEach((h, i) => {
        if (!h || !this.armShape!.grips.has(h.kind)) return;
        const at = new THREE.Vector3().setFromMatrixPosition(back.clone().multiply(h.frame));
        goal.push({
          a: this.ix(i ? 'arm_r' : 'arm_l'),
          at: at.addScaledVector(
            this.P[this.ix(i ? 'arm_r' : 'arm_l')].clone().sub(at).normalize(),
            (0.085 * this.lengths[1]) / 0.264,
          ),
        });
      });
    const one = goal.length === 1 ? (goal[0].a === this.ix('arm_r') ? 1 : -1) : 0;
    const bend = (by: number) => {
      for (const n of ['spine', 'chest', 'upchest']) {
        const k = this.ix(n);
        this.swing(k, new THREE.Quaternion().setFromAxisAngle(X, by / 3));
        if (one)
          this.swing(
            k,
            new THREE.Quaternion()
              .setFromAxisAngle(UP, one * by * 0.2)
              .multiply(q0.setFromAxisAngle(v0.set(0, 0, 1), one * by * 0.12)),
          );
      }
      this.swing(this.ix('head'), new THREE.Quaternion().setFromAxisAngle(X, -by * 0.55));
    };
    let need = 0;
    if (this.stooped > 0.002) bend(this.stooped);
    if (goal.length) need = Math.max(...goal.map(({ a, at }) => this.P[a].distanceTo(at) - reach));
    this.stooped = within(this.stooped + (on ? within(need * 1.2, -0.05, 0.05) : -0.05), 0, 0.72);
  }
  /** Leans over to a place that the arms alone do not reach, and a little into any work. */
  private lean(to: THREE.Vector3, w: number) {
    const S = this.P[this.ix('arm_r')];
    const far = to.clone().sub(S);
    const short = Math.max(0, far.length() - (this.lengths[0] + this.lengths[1]) * 0.9);
    const way = far.setY(0).normalize();
    const by = within(0.1 + short * 1.6, 0, 0.75) * w * (this.kind.ground > 0.5 ? 1 : 0.4);
    if (way.lengthSq() < 0.5) return;
    const axis = new THREE.Vector3(way.z, 0, -way.x);
    for (const n of ['spine', 'chest', 'upchest'])
      this.swing(this.ix(n), new THREE.Quaternion().setFromAxisAngle(axis, by / 3));
    this.swing(this.ix('head'), new THREE.Quaternion().setFromAxisAngle(axis, -by * 0.5));
  }
  /** Where a thing is while nobody uses it: the upper arm hangs down, and the lower arm goes where the grip wants it. Heavy things with a handle hang from a straight arm, and a broom stands on the floor. */
  private atEase(g: Grasp): { thing: THREE.Matrix4; right: THREE.Matrix4; left?: THREE.Matrix4 } {
    const shape = this.armShape!;
    const size = this.facts.height / 1.72;
    const S = this.P[this.ix('arm_r')];
    const [fore, upper] = this.lengths;
    const { kind } = this;
    const down = new THREE.Vector3(0, -1, 0)
      .lerp(v0.set(0, -1, 0).applyQuaternion(this.W[this.ix('upchest')]), kind.lie)
      .normalize();
    const hangs = g.way === 'hang';
    const two = !!g.left && !g.works;
    const spin = g.turn ?? 0;
    const thing = new THREE.Matrix4();
    const turn = hangs
      ? new THREE.Quaternion().setFromAxisAngle(UP, Math.PI / 2)
      : g.hand === 'remote'
        ? new THREE.Quaternion().setFromEuler(new THREE.Euler(0.06, Math.PI - 0.21, 0.2, 'YXZ'))
        : new THREE.Quaternion().setFromAxisAngle(UP, Math.PI + spin - (two || g.way === 'pole' ? 0 : 0.12));
    if (g.way === 'pole') {
      const y = 0.02 - g.foot.low;
      const at = Math.min(S.y - 0.3 * size - y, 0.24);
      const lay = (m: THREE.Matrix4, by: number) => m.clone().setPosition(0, at + by, 0);
      return {
        thing: thing.compose(v0.set(S.x - 0.12 * size, y, S.z + 0.27 * size), turn, v1.set(1, 1, 1)),
        right: lay(g.frame, 0),
        left: g.left,
      };
    }
    const elbow = S.clone()
      .addScaledVector(down, upper * 0.98)
      .add(v0.set(-0.13, 0, hangs ? -0.01 : two ? 0.02 : 0.1).multiplyScalar(upper));
    const o = new THREE.Vector3();
    const q = new THREE.Quaternion();
    const wrist = new THREE.Vector3();
    const q3 = new THREE.Quaternion();
    g.frame.decompose(o, q, v0);
    q.premultiply(turn);
    const away = hangs
      ? new THREE.Vector3(0.08, 1, -0.16).normalize()
      : new THREE.Vector3(-0.2, -0.3, -0.93).normalize();
    if (g.hand === FREE) spun(q, shape.easy(g.hand, 'r'), away);
    shape.hand(
      { kind: g.hand, frame: new THREE.Matrix4().compose(v0.set(0, 0, 0), q, v1.set(1, 1, 1)) },
      'r',
      wrist,
      q3,
    );
    const to = hangs || g.hand === FREE ? away : shape.easy(g.hand, 'r').applyQuaternion(q);
    if (!hangs && g.hand !== 'remote' && g.hand !== FREE) to.addScaledVector(away, 0.7).normalize();
    const at = elbow.addScaledVector(to, -fore).sub(wrist).sub(o.applyQuaternion(turn));
    thing.compose(at, turn, v1.set(1, 1, 1));
    // It does not go through the body or the legs.
    const { x, z, wide, deep, low, high } = g.foot;
    const all = new THREE.Box3();
    for (const a of [-1, 1])
      for (const b of [-1, 1])
        for (const c of [0, 1])
          all.expandByPoint(v0.set(x + (a * wide) / 2, low + c * high, z + (b * deep) / 2).applyMatrix4(thing));
    const chest = this.P[this.ix('upchest')];
    if (hangs) at.x += Math.min(0, -0.165 * size - all.max.x);
    else {
      if (two) {
        at.x += chest.x - (all.min.x + all.max.x) / 2;
        at.y -= Math.max(0, high - 0.24) * 0.4;
      }
      const over = all.max.x > -0.02 || two;
      if (over) at.z += Math.max(0, chest.z + (0.145 + 0.03 * +two) * size - all.min.z);
      if (kind.chair > 0.5) at.y += Math.max(0, this.P[this.feet[1].thigh].y + 0.1 * size - all.min.y);
    }
    return { thing: thing.compose(at, turn, v1.set(1, 1, 1)), right: g.frame, left: g.left };
  }
  /** Where the lips are. */
  private lips() {
    const head = this.ix('head');
    const size = (this.facts.height - this.facts.eye) / 0.1146;
    const up = new THREE.Vector3(0, 1, 0).applyQuaternion(this.W[head]);
    const l = this.P[this.ix('eye_l')];
    const r = this.P[this.ix('eye_r')];
    const ahead = l.clone().sub(r).cross(up).normalize();
    const lips = l
      .clone()
      .add(r)
      .multiplyScalar(0.5)
      .addScaledVector(up, -(this.facts.lips ? this.facts.lips[0] + 0.009 : 0.073 * size))
      .addScaledVector(ahead, this.facts.lips ? this.facts.lips[1] + 0.003 : 0.024);
    return lips;
  }
  /** Where a thing is while they drink or bite: its near rim at the lips, leaning back. A plate or a bowl only comes up below the chin. */
  private mouthful(g: Grasp, held: string) {
    const lips = this.lips();
    const size = (this.facts.height - this.facts.eye) / 0.1146;
    const dish = /^(plate|bowl)$/.test(held);
    const bite = /^(burger|smore|apple|toast|pizza)$/.test(held);
    const { x, z, deep, low, high } = g.foot;
    const turn = new THREE.Quaternion()
      .setFromAxisAngle(X, -(dish ? 0.12 : bite ? 0.25 : 0.8))
      .multiply(q0.setFromAxisAngle(UP, Math.PI));
    const rim = new THREE.Vector3(
      x,
      bite ? low + high / 2 : low + high - 0.002,
      z + deep * (bite ? 0.5 : 0.44),
    ).applyQuaternion(turn);
    if (dish) lips.y -= 0.07 * size;
    return new THREE.Matrix4().compose(lips.sub(rim), turn, v0.set(1, 1, 1));
  }
  private others(s: PersonState) {
    const { kind, act } = this;
    const hand = (side: string, at: THREE.Vector3, w: number) => {
      const c = this.ix(`hand_${side}`);
      this.to(this.ix(`arm_${side}`), this.ix(`fore_${side}`), c, v3.copy(this.P[c]).lerp(at, w).clone());
    };
    const rest =
      Math.max(kind.chair, kind.lie * this.bed) * (1 - soft(this.k < 1 && this.sat ? 1 - this.k : 0, 0, 0.5));
    if (rest > 0.01)
      (['l', 'r'] as const).forEach((side, i) => {
        // sitting, the hands lie on the legs
        const f = this.feet[i];
        const w = rest * (i ? (1 - this.hold) * (act.name ? 0 : 1) : 1);
        const size = this.facts.height / 1.72;
        if (w < 0.01) return;
        const at = v2.copy(this.P[f.thigh]).lerp(this.P[f.shin], i ? 0.56 : 0.64);
        at.y += 0.06 * size + 0.066;
        at.x += (i ? -1 : 1) * 0.02 * size;
        at.z -= 0.075 * size;
        hand(side, at.clone(), w);
        const h = this.ix(`hand_${side}`);
        const y = this.P[f.shin].clone().sub(this.P[f.thigh]).normalize();
        y.x += (i ? 1 : -1) * 0.22;
        y.normalize();
        const x = y.clone().cross(UP).normalize();
        const z = x.clone().cross(y);
        const flat = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
        this.swing(h, new THREE.Quaternion().slerp(flat.multiply(q1.copy(this.W[h]).invert()), w)); // the palms lie flat on the legs
      });
    if (this.duck > 0.01)
      (['l', 'r'] as const).forEach((side, i) => {
        // ducking, the hands rest on the knees. Kneeling, they are on the floor
        const f = this.feet[i];
        const k = i ? -1 : 1;
        const { curl } = this;
        const w = this.duck * (i ? (1 - this.hold) * (act.name ? 0 : 1) : 1);
        const size = this.facts.height / 1.72;
        if (w < 0.01) return;
        const at = this.P[f.shin].clone().add(v2.set(k * 0.015, 0.098, -0.075).multiplyScalar(size));
        const arm = this.ix(`arm_${side}`);
        const low = this.P[arm].clone();
        low.x += k * 0.03 * size;
        low.y = 0.08 * size;
        low.z += 0.1 * size;
        this.swing(arm, q1.setFromAxisAngle(X, -85 * RAD * curl * w));
        hand(side, at.lerp(low, curl).clone(), w);
        const h = this.ix(`hand_${side}`);
        const y = new THREE.Vector3(-k * 0.12, -0.55, 0.8).lerp(v2.set(-k * 0.2, -0.12, 1), curl).normalize();
        const up = new THREE.Vector3(0, 0.8, 0.55).lerp(v2.set(0, 1, 0.12), curl);
        const x = y.clone().cross(up).normalize();
        const z = x.clone().cross(y);
        const way = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
        this.swing(h, new THREE.Quaternion().slerp(way.multiply(q1.copy(this.W[h]).invert()), w));
      });
    this.lifts +=
      ((!(this.armShape && s.holds) && (s.climb || (s.keys && GRIPPED.test(s.held ?? ''))) ? 1 : 0) - this.lifts) *
      0.14;
    const grips = s.climb?.slice(2) ?? (GRIPPED.test(s.held ?? '') ? s.keys : null);
    if (grips) this.gripped = grips;
    const level = !!this.gripped?.[0] && !!this.gripped[1] && Math.abs(this.gripped[0].y - this.gripped[1].y) < 0.04; // side by side on the handle of the washer
    if (this.lifts > 0.01 && this.gripped)
      (['l', 'r'] as const).forEach((side, i) => {
        // both hands on the ladder
        const at = this.gripped![i];
        if (!at) return;
        const inv = q1.copy(this.root.quaternion).invert().clone();
        hand(side, at.clone().sub(this.root.position).applyQuaternion(inv), this.lifts);
        const h = this.ix(`hand_${side}`);
        const y = s.climb
          ? new THREE.Vector3((i ? 1 : -1) * 0.05, 0.35, 1).normalize()
          : new THREE.Vector3(i ? -0.15 : level ? 0.15 : -0.75, -0.75, 0.55).normalize();
        const x = y.clone().cross(UP).normalize();
        const z = x.clone().cross(y);
        const flat = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
        if (s.climb && s.upright) flat.multiply(q2.setFromAxisAngle(ALONG, (i ? 1 : -1) * 1.35));
        this.swing(h, new THREE.Quaternion().slerp(flat.multiply(q2.copy(this.W[h]).invert()), this.lifts));
      });
    this.plays += ((s.keys && !GRIPPED.test(s.held ?? '') ? 1 : 0) - this.plays) * 0.12;
    if (s.keys && !GRIPPED.test(s.held ?? '')) this.played = s.keys as THREE.Vector3[];
    if (this.plays > 0.01 && this.played && kind.chair > 0.5)
      (['l', 'r'] as const).forEach((side, i) => {
        // at the piano, the hands are at the keys, flat and pointing ahead
        const inv = q1.copy(this.root.quaternion).invert().clone();
        hand(side, this.played![i].clone().sub(this.root.position).applyQuaternion(inv), this.plays);
        const h = this.ix(`hand_${side}`);
        const y = new THREE.Vector3((i ? 1 : -1) * 0.12, -0.16, 1).normalize();
        const x = y.clone().cross(UP).normalize();
        const z = x.clone().cross(y);
        const flat = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
        this.swing(h, new THREE.Quaternion().slerp(flat.multiply(q2.copy(this.W[h]).invert()), this.plays));
      });
    if (kind.drive > 0 && s.ride && !this.armShape) {
      const spin = q1.setFromAxisAngle(AXIS, within(s.ride.steer * 5 * 0.25, -0.5, 0.5)).clone();
      const hub = new THREE.Vector3(WHEEL.x - s.ride.seat.x, WHEEL.y, WHEEL.z - s.ride.seat.z);
      (['l', 'r'] as const).forEach((side, i) => {
        const w = kind.drive * (i ? 1 - this.hold : 1);
        if (w < 0.01) return;
        const k = i ? -1 : 1;
        const rim = new THREE.Vector3(k * 0.165, 0, 0)
          .applyQuaternion(q2.setFromAxisAngle(AXIS, -k * 0.62))
          .applyQuaternion(spin)
          .add(hub);
        const palm = new THREE.Vector3(k * 0.045, 0.026, -0.047);
        hand(side, rim.add(palm), w);
      });
    }
    if (act.name === 'sip' && !this.armShape) {
      // the rim of the can comes to the lips, whatever the size of the arm and the head
      const h = this.ix('hand_r');
      const head = this.ix('head');
      const size = (this.facts.height - this.facts.eye) / 0.1146;
      const up = new THREE.Vector3(0, 1, 0).applyQuaternion(this.W[head]);
      const l = this.P[this.ix('eye_l')];
      const r = this.P[this.ix('eye_r')];
      const ahead = l.clone().sub(r).cross(up).normalize();
      const lips = l
        .clone()
        .add(r)
        .multiplyScalar(0.5)
        .addScaledVector(up, -(this.facts.lips ? this.facts.lips[0] + 0.009 : 0.073 * size))
        .addScaledVector(ahead, this.facts.lips ? this.facts.lips[1] + 0.003 : 0.024);
      const axis = new THREE.Vector3(0, 1, 0).applyQuaternion(this.grip.quaternion).applyQuaternion(this.W[h]);
      const rim = this.grip.position.clone().applyQuaternion(this.W[h]).addScaledVector(axis, 0.118).add(this.P[h]);
      const edge = ahead.clone().addScaledVector(axis, -ahead.dot(axis)).normalize();
      rim.addScaledVector(edge, -0.029);
      const held = this.W[h].clone();
      this.to(
        this.ix('arm_r'),
        this.ix('fore_r'),
        h,
        lips
          .sub(rim)
          .multiplyScalar(soft(act.t, 0.1, 0.36) * (1 - soft(act.t, 0.68, 0.94)))
          .add(this.P[h]),
      );
      if (this.facts.lips) this.swing(h, held.multiply(q1.copy(this.W[h]).invert())); // a large head needs a long way, and the can must not turn along with the arm
    }
    if (act.name === 'use' && s.reach) {
      const t = v2
        .copy(s.reach)
        .sub(this.root.position)
        .applyQuaternion(q1.copy(this.root.quaternion).invert())
        .clone();
      const from = this.P[this.ix('arm_r')];
      const l = t.distanceTo(from);
      const k = soft(act.t, 0.1, 0.42) * (1 - soft(act.t, 0.58, 0.95));
      if (l < 0.95 && t.z > 0.05) {
        t.addScaledVector(t.clone().sub(from).normalize(), (-0.17 * this.facts.height) / 1.72);
        hand('r', t, k);
      }
    }
  }
}

/** Moves a frame part of the way to another. */
function mixed(a: THREE.Matrix4, b: THREE.Matrix4, k: number) {
  const p = new THREE.Vector3();
  const q = new THREE.Quaternion();
  const P = new THREE.Vector3();
  const Q = new THREE.Quaternion();
  const one = new THREE.Vector3();
  a.decompose(p, q, one);
  b.decompose(P, Q, one);
  return a.compose(p.lerp(P, k), q.slerp(Q, k), one.set(1, 1, 1));
}

/** Everybody in the house: the visitor's own character, seen in mirrors and as a shadow, and the other visitors. */
export class Crowd {
  /** The visitor's own character. */
  me: Person | null = null;
  private wish = '';
  private readonly others = new Map<number, { id: PersonId; person: Person | null }>();
  private carried: THREE.Object3D | null = null;
  private readonly had = new Map<number, string>();
  private readonly spots = new Map<Person, THREE.Vector3>();
  private readonly ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
  private readonly local = new THREE.Ray();
  private readonly back = new THREE.Matrix4();

  /** solids: what carries feet, as in player.ts. room: whose light falls on a place. moved: called when a shadow has to be drawn again. thing: something of a kind to put into the hand of another visitor. */
  constructor(
    private people: People,
    private house: {
      scene: THREE.Object3D;
      solids: readonly Solid[];
      room(p: THREE.Vector3): Room;
      moved(): void;
      /** Less motion. */
      calm(): boolean;
      /** The metal of a crown, in the light of its wearer. */
      gold(light: Room, who: string): Promise<THREE.Material[]>;
      /** The VR headset and its two controllers, once their room is there. */
      headset?(): THREE.Object3D[] | null;
      thing(kind: string, who: number): THREE.Object3D | null;
      /** How far a soft seat gives way at a place. */
      sag?(p: THREE.Vector3, y: number): number;
    },
  ) {}

  /** Which outfit everybody wears, by the number of the character. Also of those who are not here: it stays on until the house is empty. */
  readonly wears = PEOPLE.map(() => 0);
  /** Who has done a whole mile, by the number of the character. Their gold: one for the band and one for the sign. */
  private crowned = new Set<number>();
  private falling = new Set<number>();
  private golds = new Map<Person, THREE.Material[] | 'soon'>();
  private sparkle: Sparkle | null = null;
  /** Gives crowns to these characters and takes all others. fresh: who has just earned one, so that it drops onto the head. */
  crown(who: number[], fresh = -1) {
    this.crowned = new Set(who);
    if (fresh >= 0) this.falling.add(fresh);
  }
  private honor(p: Person, dt: number, s: PersonState) {
    const who = PEOPLE.indexOf(p.id);
    const on = this.crowned.has(who);
    const had = this.golds.get(p);
    if (!on) {
      if (had) {
        this.golds.delete(p);
        p.honor(null);
        this.house.moved();
      }
      this.falling.delete(who);
      return;
    }
    if (!had) {
      this.golds.set(p, 'soon');
      this.house.gold(p.light, p.id).then(
        g => {
          if (this.golds.get(p) === 'soon') this.golds.set(p, g);
        },
        e => console.error(e),
      );
      return;
    }
    if (had === 'soon') return;
    if (p.gilded.value === 0 || this.falling.has(who)) {
      p.honor(had, this.falling.delete(who) && !this.house.calm());
      this.house.moved();
    }
    if (p.wearing(dt, !!s.vr)) this.house.moved();
    if (s.pose === 'stand' && !s.climb && !this.house.calm() && Math.hypot(s.ahead, s.side) > 3.2) {
      if (!this.sparkle) {
        this.sparkle = new Sparkle(this.house.scene);
        reshape();
      }
      this.sparkle.trail(p, s.feet, Math.hypot(s.ahead, s.side) * dt);
    }
  }
  /** Somebody changed clothes. */
  change(who: number, n: number) {
    if (!Number.isInteger(n) || n < 0 || n > 19 || this.wears[who] === undefined || this.wears[who] === n) return;
    this.wears[who] = n;
    for (const p of [this.me, ...[...this.others.values()].map(o => o.person)])
      if (p?.id === PEOPLE[who]) void this.clothe(p);
  }
  private async clothe(p: Person) {
    try {
      await this.people.wear(p, this.wears[PEOPLE.indexOf(p.id)]);
      this.house.moved();
    } catch (e) {
      console.error(e);
    }
  }
  /** The names of the outfits of a character. */
  outfits(who: number) {
    return this.people.wardrobe().then(all => all[PEOPLE[who]] ?? []);
  }

  /** Chooses the visitor's own character, or none. */
  async be(id: PersonId | null) {
    if (this.wish === (id ?? '')) return;
    this.wish = id ?? '';
    if (this.me) {
      this.drop(this.me);
      this.me = null;
    }
    if (!id) return;
    const p = await this.enter(id);
    if (this.wish !== id) {
      this.drop(p);
      return;
    }
    p.own(true);
    this.me = p;
    this.carried = null;
  }
  private async enter(id: PersonId) {
    const p = await this.people.load(id, this.house.room(new THREE.Vector3()));
    await this.clothe(p);
    p.own(false);
    p.below = q => this.below(q);
    p.root.visible = false;
    this.house.scene.add(p.root);
    return p;
  }
  private drop(p: Person) {
    this.golds.delete(p);
    p.honor(null);
    p.unsee();
    for (const l of Object.values(p.limbs2)) l.drop();
    p.root.removeFromParent();
    this.spots.delete(p);
    for (const m of p.meshes) {
      m.geometry.dispose();
      m.skeleton.dispose();
    }
    this.house.moved();
  }

  /** me: what this visitor does. held: the real thing in their hand. others: the same for everybody else, by the number of their character. */
  update(
    dt: number,
    me: PersonState | null,
    held: THREE.Object3D | null,
    others: ReadonlyMap<number, PersonState> = new Map(),
  ) {
    this.sparkle?.tick(dt);
    if (this.me && me) {
      if (held !== this.carried) {
        this.carried = held;
        this.me.carry(held, me.held || 'drink');
      }
      this.move(this.me, dt, me);
    }
    for (const [who, o] of this.others)
      if (!others.has(who)) {
        if (o.person) this.drop(o.person);
        this.others.delete(who);
        this.had.delete(who);
      }
    for (const [who, s] of others) {
      const o = this.others.get(who);
      if (!o) {
        const id = PEOPLE[who];
        const fresh = { id, person: null as Person | null };
        if (!id) continue;
        this.others.set(who, fresh);
        this.enter(id).then(
          p => {
            if (this.others.get(who) === fresh) fresh.person = p;
            else this.drop(p);
          },
          e => console.error(e),
        );
        continue;
      }
      if (!o.person) continue;
      if ((this.had.get(who) ?? '') !== s.held) {
        this.had.set(who, s.held);
        o.person.carry(s.held ? this.house.thing(s.held, who) : null, s.held || 'drink');
      }
      if (s.vr !== undefined) {
        const set = s.vr ? this.house.headset?.() : null;
        if (!s.vr || set) o.person.play(set ?? null);
      }
      this.move(o.person, dt, s);
    }
  }
  /** Somebody waves: another visitor, or this one. */
  greet(who?: number) {
    (who === undefined ? this.me : this.others.get(who)?.person)?.greeting.start();
  }
  /** The other visitors, for whoever listens to their steps. */
  everybody() {
    return [...(this.me ? [this.me] : []), ...[...this.others.values()].flatMap(o => o.person ?? [])].map(p => ({
      root: p.root,
      tall: p.stature,
    }));
  }
  *guests() {
    for (const [who, { person: p }] of this.others)
      if (p)
        yield [who, { feet: this.spots.get(p) ?? p.root.position, soles: p.soles }] as [
          number,
          { feet: THREE.Vector3; soles: Person['soles'] },
        ];
  }
  /** Everybody who is so icky that others notice, and what they do. */
  *icky(): Iterable<Icky> {
    for (const [who, p] of [['me', this.me], ...[...this.others].map(([w, o]) => [w, o.person])] as [
      number | string,
      Person | null,
    ][]) {
      const s = p && this.states.get(p);
      if (s && p.smudge.step > 1 && p.root.visible && s.pose !== 'drive' && s.pose !== 'climb')
        yield {
          who,
          step: p.smudge.step,
          feet: s.feet,
          way: p.root.rotation.y,
          eye: s.eye,
          tall: p.stature,
          walks: s.pose === 'stand',
          soles: p.soles,
        };
    }
  }
  private readonly states = new WeakMap<Person, PersonState>();
  /** The nearest other visitor along a ray. */
  aim(ray: THREE.Ray, far: number, only: (who: number) => boolean) {
    let best: { who: number; distance: number } | null = null;
    for (const [who, o] of this.others) {
      const d = o.person && only(who) ? o.person.aim(ray) : null;
      if (d !== null && d < (best?.distance ?? far)) best = { who, distance: d };
    }
    return best;
  }
  private move(p: Person, dt: number, s: PersonState) {
    p.root.visible = true;
    this.states.set(p, s);
    this.honor(p, dt, s);
    p.update(dt, s);
    p.shine(
      this.house.room(
        v0
          .copy(s.feet)
          .setY(s.feet.y + 1)
          .clone(),
      ),
      dt,
    );
    let at = this.spots.get(p);
    if (!at) this.spots.set(p, (at = new THREE.Vector3(Infinity, 0, 0)));
    if (at.distanceToSquared(s.feet) > 1e-6 || s.using || p.bending || p.paired || p.greeting.on) {
      at.copy(s.feet);
      this.house.moved();
    }
  }
  /** The highest thing below a place that can carry a foot or a sitting person, or null. */
  below(p: THREE.Vector3) {
    const { ray, local, back } = this;
    ray.origin.copy(p);
    let y = -Infinity;
    for (const s of this.house.solids) {
      if (!s.object) {
        const h = s.bvh.raycastFirst(ray, THREE.DoubleSide);
        if (h) y = Math.max(y, h.point.y);
        continue;
      }
      const m = s.object.matrixWorld;
      const e = m.elements;
      if (Math.hypot(e[12] - p.x, e[14] - p.z) > s.reach) continue;
      const h = s.bvh.raycastFirst(local.copy(ray).applyMatrix4(back.copy(m).invert()), THREE.DoubleSide);
      if (h) y = Math.max(y, h.point.applyMatrix4(m).y);
    }
    return y > p.y - 2.5 ? y - (this.house.sag?.(p, y) ?? 0) : null;
  }
}
