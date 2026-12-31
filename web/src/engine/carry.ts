// What a visitor can pick up: one thing at a time, held low in the right hand. A can is opened and drunk, a remote works the TV of its room.
// Any thing can be put down on a table and taken again, and keeps what is left of it. What is special about a kind of thing stands in KINDS.
import * as THREE from 'three/webgpu';
import { leftward, tag } from './arms';
import { Around } from './around';
import { NEAR_LAYER } from './camera-layers';
import { toThree } from './coords';
import { footprint, type Foot } from './landing';
import type { Materials, Room } from './materials';
import { reshape } from './flat';
import { USUAL } from './stature';
import { graspOf, lower, POURS, type Grasp } from './grasp';
import {
  helpings,
  lay,
  lifted,
  loaded,
  meal,
  playing,
  serve,
  SETTLES,
  stages,
  UKULELE,
  utensils,
  type Duet,
  type Task,
} from './duet';
import { ease } from './openings';
import type { Picker } from './picker';
import type { SoundName, Sounds } from './sound';
import { moved } from './still';
import type { Spot } from './sight';
import { after, BITES, ready, SIPS, SPOONFULS } from './tableware';
import { nearest, onSide, Toss, type Box } from './toss';
import { lies, pace, throwable, tumbles, voice } from './throws';

/** How a kind of thing is held and used. at: where the hand is, seen from the eyes. lift: how much closer it comes to the mouth. turn: around the upright axis. portions: how often one can drink or bite. tossed: what is thrown for fun once it is empty, and what is said for that. hand: which hand holds it, if not one of its own name. lean: how far it tips toward the mouth.
 *  made: it is not there until somebody has made it (state 0). gone: nothing is left of it when it is used up. resets: at home it is as it was in the beginning. prop: only a cook or a bartender takes it. */
/** States of fruit: without its peel, and eaten. */
export const PEELED = 1,
  SPENT = 9;
export interface Kind {
  at: THREE.Vector3;
  lift: THREE.Vector3;
  turn: number;
  round: boolean;
  touch: SoundName;
  opens?: { say: string; sounds: [SoundName, number][] };
  portions?: { count: number; say: string; empty: string; sound: SoundName };
  tossed?: string;
  hand?: string;
  lean?: number;
  made?: boolean;
  gone?: boolean;
  /** What its state is once it is eaten. It is not there again until the whole house is as in the beginning. */
  spent?: number;
  resets?: boolean;
  prop?: boolean;
  /** Dishes: whether there is something in it now, what it is once that is gone, and how narrow its contents get toward the bottom. */
  ready?: (state: number) => boolean;
  after?: (state: number) => number;
  narrow?: number;
  /** Away from home it lies on its back. */
  flat?: boolean;
  /** Held at both sides. */
  both?: boolean;
  /** It stays in the hand on the ladder. */
  climbs?: boolean;
  /** Thrown at any time: like a ball, or like a flying ring. */
  flies?: 'ball' | 'disc';
}
const PROP = {
  at: new THREE.Vector3(0.2, -0.25, -0.46),
  lift: new THREE.Vector3(),
  turn: 0,
  round: true,
  prop: true,
  resets: true,
} as const;
const PAIL = {
  at: new THREE.Vector3(0.27, -0.2, -0.56),
  lift: new THREE.Vector3(),
  turn: 0.15,
  round: false,
  touch: 'clink',
  hand: 'rung',
  climbs: true,
} as const;
const KINDS = {
  drink: {
    at: new THREE.Vector3(0.2, -0.265, -0.46),
    lift: new THREE.Vector3(0.012, -0.165, -0.2),
    turn: 0.25,
    round: true,
    touch: 'clink',
    opens: {
      say: 'Open the can',
      sounds: [
        ['crack', 0],
        ['fizz', 90],
      ],
    },
    portions: { count: 10, say: 'Take a sip', empty: 'The can is empty', sound: 'sip' },
    tossed: 'Throw the empty can',
    climbs: true,
  },
  remote: {
    at: new THREE.Vector3(0.185, -0.18, -0.42),
    lift: new THREE.Vector3(),
    turn: 0.12,
    round: false,
    touch: 'click',
  },
  glass: {
    at: new THREE.Vector3(0.2, -0.265, -0.46),
    lift: new THREE.Vector3(0.012, -0.185, -0.2),
    turn: 0.25,
    round: true,
    touch: 'clink',
    portions: { count: 10, say: 'Take a sip', empty: 'The glass is empty', sound: 'sip' },
    hand: 'drink',
  },
  // What a burger is made of, and the tray that holds all three.
  pack: {
    at: new THREE.Vector3(0.2, -0.2, -0.5),
    lift: new THREE.Vector3(),
    turn: 0.1,
    round: false,
    touch: 'thud',
    hand: 'edge',
  },
  tray: {
    at: new THREE.Vector3(0.23, -0.3, -0.5),
    lift: new THREE.Vector3(),
    turn: 0,
    round: false,
    touch: 'thud',
    hand: 'edge',
  },
  burger: {
    at: new THREE.Vector3(0.15, -0.23, -0.42),
    lift: new THREE.Vector3(0.02, -0.12, -0.23),
    turn: 0.2,
    round: true,
    touch: 'thud',
    portions: { count: 5, say: 'Take a bite', empty: '', sound: 'bite' },
    hand: 'burger',
    lean: 0.3,
    made: true,
    gone: true,
  },
  apple: {
    at: new THREE.Vector3(0.18, -0.235, -0.44),
    lift: new THREE.Vector3(0.012, -0.112, -0.17),
    turn: 0.2,
    round: true,
    touch: 'thud',
    portions: { count: 5, say: 'Take a bite', empty: '', sound: 'bite' },
    hand: 'drink',
    lean: 0.2,
    spent: SPENT,
    gone: true,
  },
  banana: {
    at: new THREE.Vector3(0.18, -0.235, -0.44),
    lift: new THREE.Vector3(0.012, -0.2, -0.2),
    turn: 0.2,
    round: true,
    touch: 'thud',
    portions: { count: 5, say: 'Take a bite', empty: '', sound: 'bite' },
    hand: 'stick',
    lean: 0.35,
    spent: SPENT,
    gone: true,
  },
  smore: {
    at: new THREE.Vector3(0.17, -0.18, -0.42),
    lift: new THREE.Vector3(0.045, -0.085, -0.22),
    turn: 0.2,
    round: false,
    touch: 'thud',
    portions: { count: 4, say: 'Take a bite', empty: '', sound: 'bite' },
    hand: 'edge',
    lean: 0.2,
    made: true,
    gone: true,
  },
  skewer: {
    at: new THREE.Vector3(0.21, -0.2, -0.4),
    lift: new THREE.Vector3(),
    turn: 0.18,
    round: false,
    touch: 'click',
    hand: 'dart',
    resets: true,
  },
  // For chores.
  can: {
    at: new THREE.Vector3(0.26, -0.13, -0.6),
    lift: new THREE.Vector3(),
    turn: 0.12,
    round: false,
    touch: 'clink',
    hand: 'rung',
  },
  tin: { ...PROP, touch: 'clink', hand: 'drink' },
  plate: {
    at: new THREE.Vector3(0.25, -0.17, -0.52),
    lift: new THREE.Vector3(0.09, -0.15, -0.38),
    turn: 0,
    round: true,
    touch: 'clink',
    hand: 'edge',
    portions: { count: BITES, say: 'Take a bite', empty: '', sound: 'bite' },
    lean: 0.14,
    ready,
    after,
  },
  bowl: {
    at: new THREE.Vector3(0.21, -0.17, -0.46),
    lift: new THREE.Vector3(0.05, -0.13, -0.33),
    turn: 0,
    round: true,
    touch: 'clink',
    hand: 'edge',
    portions: { count: SPOONFULS, say: 'Eat a spoonful', empty: '', sound: 'bite' },
    lean: 0.16,
    ready,
    after,
    narrow: 0.55,
  },
  tumbler: {
    at: new THREE.Vector3(0.2, -0.265, -0.46),
    lift: new THREE.Vector3(0.012, -0.18, -0.2),
    turn: 0.25,
    round: true,
    touch: 'clink',
    hand: 'drink',
    portions: { count: SIPS, say: 'Take a sip', empty: '', sound: 'sip' },
    ready,
    after,
    narrow: 0.91,
  },
  // For the boiler.
  wrench: {
    at: new THREE.Vector3(0.2, -0.2, -0.42),
    lift: new THREE.Vector3(),
    turn: 0.5,
    round: false,
    touch: 'clink',
    hand: 'dart',
  },
  brush: {
    at: new THREE.Vector3(0.22, -0.16, -0.46),
    lift: new THREE.Vector3(),
    turn: 0.2,
    round: true,
    touch: 'click',
    hand: 'dart',
  },
  pan: {
    at: new THREE.Vector3(0.17, -0.2, -0.38),
    lift: new THREE.Vector3(),
    turn: 0.15,
    round: true,
    touch: 'clatter',
    hand: 'remote',
  },
  load: {
    at: new THREE.Vector3(0.15, -0.3, -0.5),
    lift: new THREE.Vector3(),
    turn: 0,
    round: false,
    touch: 'thud',
    hand: 'edge',
  },
  linen: { ...PROP, at: new THREE.Vector3(0.15, -0.3, -0.5), touch: 'thud', hand: 'edge' },
  // Breakfast.
  box: {
    at: new THREE.Vector3(0.2, -0.2, -0.56),
    lift: new THREE.Vector3(),
    turn: 0.15,
    round: false,
    touch: 'thud',
    hand: 'edge',
  },
  carton: {
    at: new THREE.Vector3(0.19, -0.2, -0.5),
    lift: new THREE.Vector3(),
    turn: 0.15,
    round: false,
    touch: 'thud',
    hand: 'edge',
  },
  spoon: {
    at: new THREE.Vector3(0.19, -0.18, -0.4),
    lift: new THREE.Vector3(),
    turn: 0.18,
    round: false,
    touch: 'click',
    hand: 'dart',
  },
  // Small things of the house, see small.ts. Where they are in front of the visitor follows from their size.
  thing: {
    at: new THREE.Vector3(0.23, -0.23, -0.52),
    lift: new THREE.Vector3(),
    turn: 0.12,
    round: false,
    touch: 'click',
    hand: 'edge',
  },
  book: {
    at: new THREE.Vector3(0.24, -0.22, -0.5),
    lift: new THREE.Vector3(),
    turn: 0.1,
    round: false,
    touch: 'thud',
    hand: 'edge',
  },
  armful: {
    at: new THREE.Vector3(0.2, -0.36, -0.6),
    lift: new THREE.Vector3(),
    turn: 0,
    round: false,
    touch: 'thud',
    hand: 'edge',
    both: true,
  },
  soft: {
    at: new THREE.Vector3(0.2, -0.42, -0.6),
    lift: new THREE.Vector3(),
    turn: 0,
    round: false,
    touch: 'thud',
    hand: 'edge',
    both: true,
    flat: true,
  },
  lying: {
    at: new THREE.Vector3(0.24, -0.22, -0.5),
    lift: new THREE.Vector3(),
    turn: 0.1,
    round: false,
    touch: 'click',
    hand: 'edge',
    flat: true,
  },
  bottle: { ...PROP, touch: 'clink', hand: 'drink' },
  tool: { ...PROP, touch: 'click', hand: 'dart' },
  patty: { ...PROP, touch: 'thud' },
  // For the chores outdoors, see web/src/yard.
  pail: { ...PAIL, resets: true },
  trowel: { ...PROP, touch: 'click', hand: 'dart', made: true },
  ball: {
    at: new THREE.Vector3(0.21, -0.2, -0.46),
    lift: new THREE.Vector3(),
    turn: 0,
    round: true,
    touch: 'thud',
    hand: 'burger',
    tossed: 'Throw it',
    flies: 'ball',
    climbs: true,
  },
  ring: {
    at: new THREE.Vector3(0.27, -0.2, -0.5),
    lift: new THREE.Vector3(),
    turn: 0.1,
    round: true,
    touch: 'thud',
    hand: 'edge',
    tossed: 'Throw it',
    flies: 'disc',
    climbs: true,
  },
  propane: { ...PAIL, at: new THREE.Vector3(0.29, -0.27, -0.58), climbs: false, made: true, resets: true },
  basket: { ...PAIL, touch: 'thud', climbs: false },
  bucket: { ...PAIL, resets: true, climbs: false },
  // For the chores in web/src/upkeep.
  scraper: {
    at: new THREE.Vector3(0.21, -0.19, -0.44),
    lift: new THREE.Vector3(),
    turn: 0.25,
    round: false,
    touch: 'click',
    hand: 'dart',
  },
  broom: {
    at: new THREE.Vector3(0.25, -0.24, -0.58),
    lift: new THREE.Vector3(),
    turn: 0.2,
    round: false,
    touch: 'click',
    hand: 'rung',
  },
  // Snacks from the kitchen appliances and the freezer, see web/src/upkeep/snacks.ts, and the nozzle of the garden hose.
  toast: {
    at: new THREE.Vector3(0.17, -0.19, -0.42),
    lift: new THREE.Vector3(0.03, -0.085, -0.2),
    turn: 0.25,
    round: false,
    touch: 'thud',
    portions: { count: 4, say: 'Take a bite', empty: '', sound: 'bite' },
    hand: 'edge',
    lean: 0.2,
    made: true,
    gone: true,
    flat: true,
  },
  pizza: {
    at: new THREE.Vector3(0.2, -0.2, -0.45),
    lift: new THREE.Vector3(0.07, -0.1, -0.25),
    turn: 0.2,
    round: true,
    touch: 'thud',
    portions: { count: 4, say: 'Eat a slice', empty: '', sound: 'bite' },
    hand: 'edge',
    lean: 0.12,
    made: true,
    gone: true,
  },
  nibbles: {
    at: new THREE.Vector3(0.19, -0.23, -0.46),
    lift: new THREE.Vector3(0.03, -0.13, -0.2),
    turn: 0.2,
    round: false,
    touch: 'rug',
    portions: { count: 6, say: 'Eat some', empty: '', sound: 'bite' },
    hand: 'edge',
    lean: 0.12,
    made: true,
    gone: true,
  },
  popsicle: {
    at: new THREE.Vector3(0.18, -0.235, -0.44),
    lift: new THREE.Vector3(0.012, -0.2, -0.2),
    turn: 0.2,
    round: false,
    touch: 'click',
    portions: { count: 5, say: 'Take a bite', empty: '', sound: 'bite' },
    hand: 'stick',
    lean: 0.35,
    spent: SPENT,
    gone: true,
    flat: true,
  },
  nozzle: {
    at: new THREE.Vector3(0.2, -0.2, -0.46),
    lift: new THREE.Vector3(),
    turn: 0,
    round: false,
    touch: 'clink',
    hand: 'drink',
    resets: true,
  },
  bulb: {
    at: new THREE.Vector3(0.19, -0.2, -0.42),
    lift: new THREE.Vector3(),
    turn: 0,
    round: true,
    touch: 'clink',
    hand: 'burger',
    resets: true,
  },
  oil: {
    at: new THREE.Vector3(0.2, -0.24, -0.45),
    lift: new THREE.Vector3(),
    turn: 0.5,
    round: true,
    touch: 'clink',
    hand: 'drink',
  },
  mail: {
    at: new THREE.Vector3(0.2, -0.225, -0.46),
    lift: new THREE.Vector3(),
    turn: 0.12,
    round: false,
    touch: 'rug',
    hand: 'edge',
    made: true,
    resets: true,
  },
  crate: {
    at: new THREE.Vector3(0.215, -0.36, -0.6),
    lift: new THREE.Vector3(),
    turn: 0,
    round: false,
    touch: 'thud',
    hand: 'edge',
    both: true,
    resets: true,
  },
  cushions: {
    at: new THREE.Vector3(0.265, -0.41, -0.64),
    lift: new THREE.Vector3(),
    turn: 0,
    round: false,
    touch: 'thud',
    hand: 'edge',
    both: true,
    made: true,
    resets: true,
  },
  mug: {
    at: new THREE.Vector3(0.2, -0.265, -0.46),
    lift: new THREE.Vector3(0.012, -0.165, -0.2),
    turn: 0.25,
    round: true,
    touch: 'clink',
    hand: 'drink',
    portions: {
      count: 8,
      say: 'Take a sip',
      empty: 'The mug is empty. It goes back to the coffee maker',
      sound: 'sip',
    },
    made: true,
    resets: true,
    narrow: 0.97,
  },
} satisfies Record<string, Kind>;
export type KindName = keyof typeof KINDS;
/** also: a second thing to do, with another key. */
export interface Act {
  label: string;
  use: () => void;
  also?: () => Act | null;
}
export interface CarryConfig {
  item: string;
  kind: KindName;
  say: string;
  room: string;
  at: number[];
  turn: number;
  height: number;
  parts: string[];
  opens?: { object: string; axis: number[]; travel: number }[];
  chunk?: string;
  /** Which parts are there in which state, and after how many portions. */
  show?: Record<string, { state?: number[]; used?: number[] }>;
  /** Where the hand holds it, from its own origin, in the axes of the house. */
  grip?: number[];
  /** Places for other things on it: x, y, z, and turn. */
  slots?: number[][];
  /** The moving part it stands on, such as a fridge door, and what has to be open before anybody sees it at home. */
  on?: string;
  behind?: string;
  /** How it leans at home, as a quaternion in the axes of Blender. Elsewhere it stands straight. */
  lean?: number[];
  /** Its home when the house was built, if furniture was moved since. */
  built?: Pick<CarryConfig, 'at' | 'turn' | 'lean'>;
}
/** used: how many portions are gone. holder: the character of another visitor who has it in the hand, or -1. put: where it lies when it is not at home. state: what else there is to know about it, such as 1 for a can that lies on its side. drift: where it flies to in the hands of another visitor. */
export interface Thing {
  cfg: CarryConfig;
  kind: Kind;
  foot: Foot;
  /** The same when it lies on its back, away from home. */
  lies: Foot | null;
  /** For small things of the house: takes the light of a room. */
  wear?: (room: Room) => void;
  root: THREE.Group;
  home: { parent: THREE.Object3D; at: THREE.Vector3; turn: THREE.Quaternion };
  meshes: THREE.Mesh[];
  light: Around | null;
  open: number;
  opening: boolean;
  used: number;
  holder: number;
  /** How hands hold it. */
  grasp: Grasp;
  put: number[] | null;
  state: number;
  drift: { to: THREE.Vector3; age: number } | null;
  grip: THREE.Vector3;
  /** The tray it stands on, and where on it. */
  on: Thing | null;
  slot: number;
  parts: {
    object: THREE.Object3D;
    name: string;
    rest: THREE.Vector3;
    rule?: { state?: number[]; used?: number[] };
  }[];
  /** How full a glass is while it is being filled, from 0 to 1. */
  level: number;
  /** The one part that is being filled now. The others stay as they are. */
  rising: string;
  /** What hides it while it is at home, and whether it does so now. */
  behind: string;
  hid: boolean;
  lids: { object: THREE.Object3D; rest: THREE.Quaternion; axis: THREE.Vector3; travel: number }[];
}
/** Where a thing goes: into the house (point and turn), or onto something that moves, such as the mower. rides: it goes along with that. */
export interface Place {
  point: THREE.Vector3;
  yaw: number;
  parent: THREE.Object3D;
  rides?: boolean;
  /** What becomes of its state. */
  state?: number;
}
/** How a thing is told to the other visitors: where it is, and how much of it is gone. */
const HOME = 0;
const LIES = 1;
const HAND = 2;
const RIDES = 3;
const FLIES = 4;
const TRAY = 5;
export const NEAR = 0.34; // held things are drawn small and close to the eye, which looks the same and keeps them out of walls
const q = new THREE.Quaternion();
const e = new THREE.Euler();
const UP = new THREE.Vector3(0, 1, 0);

export class Carry {
  /** What each remote does now, if anything. */
  readonly works = new Map<string, () => Act | null>();
  readonly things: Thing[] = [];
  held: Thing | null = null;
  /** What to say while a kind of thing is held and nothing else is in reach. */
  readonly hints = new Map<string, (t: Thing) => string>();
  /** Called when a thing was taken or put down. */
  laid: (t: Thing) => void = () => {};
  /** The hand that throws darts. The dart game moves it. */
  readonly fist = new THREE.Group();
  /** The hand that holds on to the ladder. */
  readonly climber = new THREE.Group();
  private hands = new Map<string, THREE.Object3D>();
  private skin: Around | null = null;
  /** What holds the hand and the thing in it. */
  readonly grip = new THREE.Group();
  private raise = 0;
  private from = new THREE.Vector3();
  private turn0 = new THREE.Quaternion(); // raise: 0 while it comes from where it stood, 1 in the hand
  /** Set by the house. zones: the rooms a thing belongs to, at a place or in the hand. parent: what holds things at a place. stirs: shadows have to be drawn again. */
  zones: (p: THREE.Vector3 | null, rides: boolean) => string[] = () => [];
  parent: (p: THREE.Vector3, rides: boolean) => THREE.Object3D | null = () => null;
  stirs: () => void = () => {};
  /** What stops a thrown thing though one can point through it. */
  glazing: Picker | null = null;
  private toss: { t: Thing; flight: Toss } | null = null;
  /** How far the arm is drawn back for a throw, from 0 to 1, or -1. */
  wind = -1;
  /** Where the eyes of whoever threw last were, and which way they faced. */
  readonly threw = { eye: new THREE.Vector3(), yaw: 0 };
  /** Something that this visitor threw lies still, or fell out of the world. Set by the house, which brings it back if nobody could get to it. */
  rested: (t: Thing, lost: boolean) => void = () => {};
  private view: THREE.PerspectiveCamera | null = null;
  /** Set while a drink is mixed or something is cooked: where the hand is in the house, and how far it has come there from its usual place. bare: an empty hand of this name, or none. */
  pose: { at: THREE.Vector3; turn: THREE.Quaternion; k: number; bare?: string } | null = null;
  /** While the hands are busy, nothing else can be done with them. */
  busy = false;
  private sip = -1;
  private walked = 0;
  private last = new THREE.Vector3();
  private yaw = 0;
  private lag = 0;

  constructor(
    scene: THREE.Scene,
    private materials: Materials,
    private picker: Picker,
    private sounds: Sounds,
    private room: (p: THREE.Vector3) => Room,
    private calm: () => boolean,
  ) {
    this.grip.name = 'grip';
    this.fist.visible = this.climber.visible = false;
    scene.add(this.grip, this.fist, this.climber);
  }

  /** The material of the hands' skin. */
  skinned() {
    let m: THREE.Material | null = null;
    for (const h of this.hands.values())
      h.traverse(o => {
        if (o.userData.material === 'skin-hand') m = (o as THREE.Mesh).material as THREE.Material;
      });
    return m as THREE.Material | null;
  }
  /** The light on the visitor's hands. */
  get light() {
    return this.skin;
  }
  /** Gathers the parts of one thing, so that it can be moved as a whole. */
  add(cfg: CarryConfig, find: (n: string) => THREE.Object3D, group: THREE.Group) {
    const root = new THREE.Group();
    root.name = cfg.item;
    root.position.copy(toThree(cfg.at));
    root.quaternion.copy(upright(cfg));
    group.add(root);
    root.updateMatrixWorld(true);
    const parts = cfg.parts.map(find);
    const meshes: THREE.Mesh[] = [];
    for (const o of parts) if (!parts.includes(o.parent!)) root.attach(o);
    root.traverse(o => {
      if ((o as any).isMesh) meshes.push(o as THREE.Mesh);
    });
    const lids = (cfg.opens ?? []).map(p => {
      const object = find(p.object);
      return {
        object,
        rest: object.quaternion.clone(),
        axis: toThree(p.axis).normalize(),
        travel: THREE.MathUtils.degToRad(p.travel),
      };
    });
    const kind: Kind = { ...KINDS[cfg.kind] };
    const grip = toThree(cfg.grip ?? [0, 0, 0]);
    const looks = parts.map(object => ({
      object,
      name: (object.userData.part ?? '') as string,
      rest: object.position.clone(),
      rule: cfg.show?.[cfg.parts[parts.indexOf(object)]],
    }));
    const t: Thing = {
      cfg,
      kind,
      grasp: null!,
      lies: null,
      foot: footprint(
        root,
        meshes.filter(m => !looks.some(l => l.rule?.state && !l.rule.state.includes(0) && under(m, l.object))),
        kind.round,
      ),
      root,
      meshes,
      lids,
      home: { parent: group, at: root.position.clone(), turn: root.quaternion.clone() },
      light: null,
      open: 0,
      opening: false,
      used: 0,
      holder: -1,
      put: null,
      state: 0,
      drift: null,
      grip,
      on: null,
      slot: 0,
      parts: looks,
      level: 1,
      rising: '',
      behind: cfg.behind ?? '',
      hid: false,
    };
    root.userData.grip = grip;
    if (cfg.on) {
      const part = find(cfg.on);
      part.updateWorldMatrix(true, false);
      part.attach(root);
      root.updateMatrixWorld(true);
      t.home = { parent: part, at: root.position.clone(), turn: root.quaternion.clone() };
    } // doors are closed while a room is put together
    if (!t.foot.high || !Number.isFinite(t.foot.high)) t.foot = footprint(root, meshes, kind.round);
    if (SMALL.has(cfg.kind)) fit(t);
    else if (kind.flat) {
      const { foot: f } = t;
      t.lies = {
        x: f.x,
        z: -(f.low + f.high / 2),
        wide: f.wide,
        deep: f.high,
        high: f.deep,
        low: f.z - f.deep / 2,
        round: false,
      };
    }
    t.grasp = root.userData.grasp = graspOf(cfg.kind, t.foot, t.grip, cfg.item);
    this.things.push(t);
    this.picker.add(root, [], [...meshes]);
    if (cfg.kind === 'bowl' || cfg.kind === 'plate') {
      const more = lay(root, cfg.kind, looks);
      meshes.push(...more);
      if (more.length) reshape();
    }
    this.look(t);
    return t;
  }

  /** Shows what belongs to its state, and how much of it is left. */
  look(t: Thing) {
    const { state, used, kind } = t;
    const n = kind.portions?.count ?? 1;
    const left = kind.portions ? Math.max(0, 1 - used / n) * t.level : 1;
    t.root.visible =
      !(kind.made && !state) && (t.holder < 0 || t === this.held) && !(t.on && !t.on.root.visible) && !t.hid;
    t.root.userData.duo = UKULELE.test(t.cfg.item)
      ? ({ kind: 'ukulele', full: 1 } satisfies Task)
      : (t.cfg.kind === 'bowl' || t.cfg.kind === 'plate') && kind.ready?.(state)
        ? ({ kind: t.cfg.kind, full: 1 - used / n } satisfies Task)
        : undefined;
    for (const { object: o, name, rest, rule } of t.parts) {
      const was = o.visible;
      if (rule) o.visible = (!rule.state || rule.state.includes(state)) && (!rule.used || rule.used.includes(used));
      if (kind.narrow && /^(drink-|cereal-|milk$)/.test(name)) {
        const full = Math.max(0, 1 - used / n) * (!t.rising || t.rising === name ? t.level : 1);
        const wide = kind.narrow + (1 - kind.narrow) * full;
        o.scale.set(wide, Math.max(0.02, full), wide);
        o.visible = o.visible && full > 0.001;
      } else if (name === 'drink') {
        o.position.y = rest.y - t.cfg.height * 0.8 * (1 - left);
        o.visible = left > 0;
      } // unseen in a can, but it can be seen from above
      else if (/^drink-/.test(name)) {
        o.scale.y = Math.max(0.02, left);
        o.visible = o.visible && left > 0.001;
      } else if (/^bottom-/.test(name)) o.visible = o.visible && left > 0.2;
      else if (/^ice-/.test(name))
        o.position.y = Math.max(rest.y - 0.1 * (1 - left), 0.027 + 0.026 * (Number(name.slice(4)) - 1)); // ice swims, until it lies on the bottom
      if (o.visible !== was) for (const c of o.children) if (!helpings.has(c)) c.visible = o.visible; // one of several materials is a mesh of its own
    }
  }
  /** A thing and what stands on it. */
  private load(t: Thing) {
    return t.cfg.slots ? [t, ...this.things.filter(o => o.on === t)] : [t];
  }
  /** Where a thing would go on the tray, or -1. Every thing has its own place there. */
  private slot(tray: Thing, t: Thing) {
    const k = this.things.filter(o => o.cfg.kind === t.cfg.kind).indexOf(t);
    return k < (tray.cfg.slots?.length ?? 0) && !this.things.some(o => o.on === tray && o.slot === k) ? k : -1;
  }
  /** What can be done with this thing because of what the hand holds: food goes on the tray, whichever of the two is held. */
  offer(t: Thing): { label: () => string; use: () => void } | null {
    const { held } = this;
    const tray = held?.cfg.slots ? held : t.cfg.slots ? t : t.on;
    const food = tray === held ? t : held;
    if (!held || !tray || !food || food.cfg.kind !== 'pack' || food.on || this.slot(tray, food) < 0) return null;
    return {
      label: () => `Put the ${food.cfg.say} on the tray`,
      use: () => {
        if (food === held) {
          this.held = null;
          this.sip = -1;
        }
        this.board(food, tray, this.slot(tray, food));
        this.sounds.play('thud', this.where(food), 1.3, 0.5);
      },
    };
  }
  private where(t: Thing) {
    return t.root.getWorldPosition(new THREE.Vector3());
  }
  /** Puts a thing on the tray. */
  private board(t: Thing, tray: Thing, slot: number) {
    const [x, y, z, turn] = tray.cfg.slots![slot];
    this.lay(t, { point: toThree([x, y, z]), yaw: THREE.MathUtils.degToRad(turn), parent: tray.root });
    t.on = tray;
    t.slot = slot;
    t.put = [TRAY, slot];
    this.look(t);
    this.laid(t);
    if (tray === this.held) {
      this.picker.skip.add(t.root);
      this.near(t);
      this.settle(t, null);
    }
  }
  private near(t: Thing) {
    for (const m of t.meshes) {
      m.layers.set(NEAR_LAYER);
      m.castShadow = false;
      if (t.wear) this.rest(m, false);
    }
  }
  /** Small things are drawn like furniture while nobody holds them. */
  private rest(m: THREE.Mesh, on: boolean) {
    m.userData.lively = !on;
    const s = m.userData.spot as Spot | undefined;
    if (s) {
      s.pad = on ? 0 : 0.12;
      if (on) {
        s.box.copy(m.geometry.boundingBox!).applyMatrix4(m.matrixWorld);
        s.size = s.box.getSize(new THREE.Vector3()).length() / 2;
      }
    }
    moved(m);
    reshape();
  }

  /** The hands, one for every kind of thing, with the origin where the thing's own origin goes. */
  async show(root: THREE.Object3D) {
    this.skin = new Around(this.room(this.last));
    const jobs: Promise<void>[] = [];
    root.traverse(o => {
      if ((o as any).isMesh) {
        o.layers.set(NEAR_LAYER);
        jobs.push(this.dress(o as THREE.Mesh, this.skin!));
      }
    });
    await Promise.all(jobs);
    root.traverse(o => {
      if (o.userData.material !== 'knit-sleeve-gray') return;
      let kind = '';
      for (let p: THREE.Object3D | null = o; p && !kind; p = p.parent)
        kind = /^hand-([a-z]+)/.exec(p.userData.item ?? p.userData.name ?? p.name)?.[1] ?? '';
      tag(o as THREE.Mesh, false, kind);
    });
    const of = (kind: string) =>
      [...root.children].filter(o => (o.userData.item ?? o.userData.name ?? o.name).startsWith(`hand-${kind}`));
    for (const kind of new Set([
      'open',
      ...Object.entries(KINDS as Record<string, Kind>)
        .filter(([, k]) => k !== KINDS.patty)
        .map(([n, k]) => k.hand ?? n),
    ])) {
      const all = new THREE.Group();
      const own = of(kind);
      if (own.length) all.add(...own);
      all.visible = false;
      this.hands.set(kind, all);
      this.grip.add(all);
    }
    for (const [name, like] of [
      ['stick', 'rung'],
      ['foam', 'rung'],
      ['side', 'edge'],
      ['card', 'edge'],
      ['lift', 'edge'],
      ['snack', 'edge'],
      ['cup', 'edge'],
      ['palm', 'edge'],
      ['pencil', 'dart'],
      ['strum', 'drink'],
      ['fret', 'drink'],
    ]) {
      // these have no model of their own: the arm in one piece is drawn (limb.ts), and the model only says where it goes
      const all = this.copy(like);
      all.traverse(o => {
        const m = o as THREE.Mesh;
        if (!m.isMesh || !m.geometry.userData.sleeve) return;
        m.geometry = m.geometry.clone();
        tag(m, false, name);
      });
      all.visible = false;
      this.hands.set(name, all);
      this.grip.add(all);
    }
    this.fist.add(...(of('dart').length ? of('dart') : [...this.hands.get('dart')!.children].map(o => o.clone())));
    this.climber.add(
      ...(of('rung').length ? of('rung') : [...(this.hands.get('rung')?.children ?? [])].map(o => o.clone())),
    );
    root.visible = false;
  }
  /** The left hand, for what is held at both sides: the right one in a mirror. */
  private readonly lefts = new Map<string, THREE.Group>();
  private mirrored(name: string) {
    const had = this.lefts.get(name);
    if (had) return had;
    const from = this.hands.get(name)!;
    const g = new THREE.Group();
    const flip = new THREE.Matrix4().makeScale(-1, 1, 1);
    from.updateWorldMatrix(true, true);
    const back = from.matrixWorld.clone().invert();
    from.traverse(o => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      const q = leftward(m.geometry.clone().applyMatrix4(m.matrixWorld).applyMatrix4(back).applyMatrix4(flip));
      const i = q.index!;
      for (let k = 0; k < i.count; k += 3) {
        const a = i.getX(k);
        i.setX(k, i.getX(k + 1));
        i.setX(k + 1, a);
      }
      const one = new THREE.Mesh(q, m.material);
      one.layers.mask = m.layers.mask;
      one.castShadow = m.castShadow;
      one.receiveShadow = m.receiveShadow;
      one.userData.lively = true;
      one.frustumCulled = false;
      g.add(one);
    });
    this.lefts.set(name, g);
    this.grip.add(g);
    return g;
  }
  /** Puts a hand where it belongs on the thing. */
  private fitted(h: THREE.Object3D, t: Thing | null, frame?: THREE.Matrix4) {
    if (!t || !frame) {
      h.position.set(0, 0, 0);
      h.quaternion.identity();
      return;
    }
    frame.decompose(h.position, h.quaternion, this.probe);
    h.position.sub(t.grip);
  }
  /** Another hand like the one for this kind of thing, for a game. */
  copy(kind: string) {
    const g = new THREE.Group();
    g.add(...(this.hands.get(kind)?.children ?? []).map(o => o.clone()));
    return g;
  }
  /** The hands that games hold take their light from here. */
  glow(p: THREE.Vector3, dt: number) {
    this.skin?.follow(this.room(p), p, dt);
  }
  private async dress(m: THREE.Mesh, light: Around) {
    m.userData.material ??= (m.material as THREE.Material).userData.id ?? (m.material as THREE.Material).name;
    m.material = await this.materials.get(m.userData.material, { atlas: null, room: light });
  }

  take(t: Thing) {
    if (this.held) this.aside();
    if (this.toss?.t === t) this.toss = null;
    this.held = t;
    t.put = null;
    t.on = null;
    t.holder = -1;
    if (loose(t)) t.state = 0;
    t.drift = null;
    this.raise = 0;
    this.wind = -1;
    this.sip = -1;
    this.settled = UKULELE.test(t.cfg.item) ? 1 : 0;
    for (const o of this.load(t)) this.picker.skip.add(o.root);
    t.root.updateWorldMatrix(true, false);
    this.from.copy(t.grip).applyMatrix4(t.root.matrixWorld);
    t.root.getWorldQuaternion(this.turn0);
    this.shine(t, this.from);
    this.grip.add(t.root);
    for (const o of this.load(t)) {
      this.near(o);
      if (o !== t) this.shine(o, this.from);
      this.settle(o, null);
    }
    this.look(t);
    this.sounds.play(t.kind.touch, this.from);
    this.laid(t);
  }

  /** Lays what is in the hand down close by. Set by the house. */
  aside: () => void = () => this.put(null);
  /** Puts it down here, or back where it came from. */
  put(at: Place | null) {
    const t = this.held;
    if (!t) return;
    this.held = null;
    this.sip = this.wind = -1;
    this.lay(t, at);
    this.sounds.play(t.kind.touch, t.root.getWorldPosition(new THREE.Vector3()));
  }

  /** Where a thing stands from now on. */
  private lay(t: Thing, at: Place | null, stowed = false) {
    t.root.userData.stowed = stowed;
    for (const { object } of t.parts) {
      const own = utensils.get(object);
      if (own && (t.cfg.kind === 'bowl' || t.cfg.kind === 'plate')) serve(object, own, t.cfg.kind, own, 0);
    }
    for (const m of t.meshes) if (helpings.has(m)) m.visible = false;
    (at?.parent ?? t.home.parent).add(t.root);
    t.root.scale.setScalar(1);
    t.root.visible = true;
    t.holder = -1;
    t.drift = null;
    t.on = null;
    if (loose(t)) t.state = at?.state ?? 0;
    if (!at && (t.kind.resets || (t.cfg.kind === 'glass' && t.used >= t.kind.portions!.count))) {
      t.state = 0;
      t.used = 0;
    } // somebody washes it
    if (at) {
      t.root.position.copy(at.point);
      if (t.state && t.kind.tossed) onSide(at.yaw, t.root.quaternion);
      else {
        t.root.quaternion.setFromAxisAngle(UP, at.yaw);
        if (t.lies) t.root.quaternion.multiply(BACK);
        else if (t.state && !t.kind.tossed && loose(t)) t.root.quaternion.multiply(t.state === 1 ? BACK : SIDE);
      }
    } else {
      t.root.position.copy(t.home.at);
      t.root.quaternion.copy(t.home.turn);
    }
    t.put = at ? (at.rides ? [RIDES] : [LIES, at.point.x, at.point.y, at.point.z, at.yaw]) : null;
    t.root.updateMatrixWorld(true);
    for (const o of this.load(t)) {
      for (const m of o.meshes) {
        m.layers.set(0);
        m.castShadow = m.userData.role !== 'glass';
        if (o.wear) this.rest(m, true);
      }
      this.picker.skip.delete(o.root);
      this.look(o);
      const p = this.where(o);
      this.shine(o, p);
      this.settle(o, p, !!at?.rides);
      this.laid(o);
    }
    this.shut();
  }
  /** The light of the place it is in. */
  private shine(t: Thing, p: THREE.Vector3) {
    if (t.wear) {
      t.wear(this.room(p));
      return;
    }
    if (!t.light) {
      t.light = new Around(this.room(p));
      for (const m of t.meshes) void this.dress(m, t.light);
    }
    t.light.follow(this.room(p), p);
  }
  /** What is drawn depends on the room a thing is in, so that has to be known anew whenever it is somewhere else. */
  private settle(t: Thing, p: THREE.Vector3 | null, rides = false) {
    const zones = this.zones(p, rides);
    for (const m of t.meshes) {
      const s = m.userData.spot as Spot | undefined;
      if (s) s.zones = zones;
    }
    this.stirs();
  }

  // ------------------------------------------------ the other visitors

  /** What the others have to know about a thing. me: this visitor's character. */
  news(t: Thing, me: number) {
    return [...(t === this.held ? [HAND, me] : t.holder >= 0 ? [HAND, t.holder] : (t.put ?? [HOME])), ...Array(5)]
      .slice(0, 5)
      .map(v => v ?? 0)
      .concat(t.used, t.opening ? 1 : 0, t.state);
  }
  /** Another visitor took it, put it down, or drank from it. me: this visitor's character, because the lower number keeps what two took at once. */
  hear(t: Thing, v: number[], me: number) {
    const [what, x, y, z, yaw, used, open, state = 0] = v;
    const flew = !!t.drift;
    if (this.toss?.t === t) this.toss = null;
    if (t === this.held) {
      if (this.busy || what !== HAND || x > me) return;
      this.held = null;
      this.sip = -1;
    }
    if (what === FLIES) {
      const p = new THREE.Vector3(x, y, z);
      if (!t.drift) {
        this.lay(t, {
          point: t.holder >= 0 || !t.put ? p : t.root.position.clone(),
          yaw,
          parent: this.parent(p, false) ?? t.home.parent,
        });
        this.stirred(t);
        this.picker.skip.add(t.root);
        t.drift = { to: p, age: 0 };
      }
      t.put = [FLIES, x, y, z, yaw];
      t.drift.to.copy(p);
      t.drift.age = 0;
    } else if (what === HAND) {
      this.lay(t, null);
      t.holder = x;
      for (const o of this.load(t)) {
        this.look(o);
        this.laid(o);
      }
    } else if (what === TRAY) {
      const tray = this.things.find(o => o.cfg.slots);
      if (tray) this.board(t, tray, x);
    } else {
      const p = new THREE.Vector3(x, y, z);
      const parent = what === HOME ? null : this.parent(p, what === RIDES);
      this.lay(
        t,
        parent
          ? {
              point: what === RIDES ? this.cup : p,
              yaw: what === RIDES ? 0 : yaw,
              parent,
              rides: what === RIDES,
              state,
            }
          : null,
      );
      if (what === LIES && (flew || (state && t.kind.tossed))) {
        const { name, rate, loud } = this.voice(t);
        this.sounds.play(name, p, rate * 1.1, loud * 0.35);
      }
    }
    if (open) t.opening = true;
    if (!loose(t)) t.state = state;
    t.used = used;
    t.level = 1;
    this.look(t);
    this.laid(t);
  }
  /** Where the cup holder of the mower is. */
  cup = new THREE.Vector3();
  /** Whether the thing in the hand can be thrown by holding Q. */
  get throwable() {
    const t = this.held;
    return (
      !!t &&
      !this.busy &&
      !this.pose &&
      this.sip < 0 &&
      throwable(t.cfg.kind, t.cfg.item, !t.opening && !t.open, t.used >= (t.kind.portions?.count ?? 1))
    );
  }
  /** Throws what is in the hand. power: from 0 to 1. */
  hurl(power: number) {
    if (this.throwable) this.throw(this.held!, power);
    this.wind = -1;
  }
  private voices = new Map<string, ReturnType<typeof voice>>();
  private voice(t: Thing) {
    const { item, kind, say } = t.cfg;
    let v = this.voices.get(item);
    if (v) return v;
    const much = new Map<string, number>();
    for (const m of t.meshes) {
      const id = m.userData.material ?? '';
      much.set(id, (much.get(id) ?? 0) + spread(m.geometry));
    }
    this.voices.set(item, (v = voice(kind, say, [...much].sort((a, b) => b[1] - a[1])[0]?.[0] ?? '')));
    return v;
  }
  /** Throws it where the visitor looks. power: from 0 to 1, or how it is usually thrown. */
  private throw(t: Thing, power?: number) {
    const cam = this.view;
    if (!cam) return;
    const eye = cam.getWorldPosition(new THREE.Vector3());
    const way = cam.getWorldDirection(new THREE.Vector3());
    const from = cam.localToWorld(new THREE.Vector3(0.18, -0.12, -0.4));
    const out = from.clone().sub(eye);
    const far = out.length();
    const { flies } = t.kind;
    const shape = flies || t.kind.tossed ? undefined : boxed(t, t.cfg.kind === 'soft' || !!this.voice(t).limp);
    const sizes = [t.foot.wide, t.foot.high, t.foot.deep].sort((a, b) => a - b);
    const { high } = t.foot;
    const r = shape ? Math.max(0.012, (sizes[0] + Math.min(sizes[1], 0.2)) / 4) : t.foot.wide / 2;
    const { name, rate, loud } = this.voice(t);
    this.wind = -1;
    this.threw.eye.copy(eye);
    this.threw.yaw = Math.atan2(-way.x, -way.z);
    out.divideScalar(far);
    const line = new THREE.Ray(eye, out);
    const wall = nearest(this.picker.aim(line, far + r), this.glazing?.aim(line, far + r));
    if (wall) from.copy(eye).addScaledVector(out, Math.max(0, wall.distance - r * 1.5));
    this.held = null;
    this.sip = -1;
    t.holder = -1;
    const parent = this.parent(from, false) ?? t.home.parent;
    this.lay(t, { point: from, yaw: 0, parent });
    this.stirred(t);
    this.picker.skip.add(t.root);
    for (const m of t.meshes) m.castShadow = false;
    const by = power === undefined ? null : pace(t.cfg.kind, power);
    const v = way.multiplyScalar(by ? by.v : flies ? (flies === 'ball' ? 13 : 11) : 6.2);
    v.y += by ? by.up : flies ? (flies === 'ball' ? 2.2 : 0.7) : 1.7;
    if (power !== undefined) this.sounds.play('swish', from, 1.25 - 0.3 * power, 0.25 + 0.5 * power);
    const flight = new Toss(
      from.clone(),
      v,
      r,
      high,
      this.picker,
      (hard, soft) => {
        this.sounds.play(
          soft ? 'thud' : name,
          flight.at,
          (soft ? 1.5 : rate) + Math.random() * 0.2,
          (soft ? 0.35 : loud) * (0.15 + 0.85 * hard),
        );
      },
      flies,
      this.roof,
      shape,
      this.glazing,
    );
    this.toss = { t, flight };
    this.fly(0);
  }
  /** Which way the roof at a point falls, for balls. Set with the ladder. */
  roof: (p: THREE.Vector3) => THREE.Vector3 | null = () => null;
  /** Lets a ball go that was laid down where it cannot stay. */
  release(t: Thing) {
    const from = t.root.getWorldPosition(new THREE.Vector3());
    from.y += t.foot.low + t.foot.high / 2 + 0.01;
    this.stirred(t);
    this.picker.skip.add(t.root);
    this.toss = {
      t,
      flight: new Toss(
        from,
        new THREE.Vector3(0, 0.3, 0.01),
        t.foot.wide / 2,
        t.foot.high,
        this.picker,
        () => {},
        'ball',
        this.roof,
      ),
    };
    this.fly(0);
  }
  /** It is in the air. Small things of the house count as still from the moment they are laid down, and would be drawn where they were let go until they land. */
  private stirred(t: Thing) {
    for (const o of this.load(t)) if (o.wear) for (const m of o.meshes) this.rest(m, false);
  }
  /** Moves what flies. */
  private fly(dt: number) {
    for (const t of this.things)
      if (t.drift) {
        t.drift.age += dt;
        t.root.position.lerp(t.drift.to, 1 - Math.exp(-14 * dt));
        t.root.quaternion.multiply(q.setFromEuler(e.set(9 * dt, 0, 4 * dt)));
        if (t.drift.age > 3) this.home(t);
      }
    if (!this.toss) return;
    const { t, flight } = this.toss;
    flight.tick(dt);
    const p = this.probe
      .set(-t.foot.x, -t.foot.low - t.foot.high / 2, -t.foot.z)
      .applyQuaternion(flight.turn)
      .add(flight.at);
    if (flight.lost) {
      this.toss = null;
      this.lay(t, null);
      this.rested(t, true);
      return;
    }
    if (flight.done) {
      this.toss = null;
      const at = p.clone();
      this.lay(t, {
        point: at,
        yaw: flight.yaw,
        parent: this.parent(at, false) ?? t.home.parent,
        state: t.kind.flies ? 0 : t.kind.tossed ? 1 : t.kind.flies ? 0 : t.kind.tossed ? 1 : (flight.pose?.state ?? 0),
      });
      if (t.kind.flies === 'ball') {
        t.root.quaternion.copy(flight.turn);
        t.root.position.copy(p);
        t.root.updateMatrixWorld(true);
      }
      this.rested(t, false);
      return;
    }
    t.root.position.copy(p);
    t.root.quaternion.copy(flight.turn);
    t.put = [FLIES, p.x, p.y, p.z, 0];
    const zones = this.zones(flight.at, false);
    for (const m of t.meshes) {
      const s = m.userData.spot as Spot | undefined;
      if (s) s.zones = zones;
    }
  }
  /** Something that lies around goes somewhere else, where one can get to it. */
  move(t: Thing, at: Place) {
    if (t === this.held || t.holder >= 0) return;
    this.lay(t, at);
    this.sounds.play(t.kind.touch, this.where(t), 1, 0.7);
  }
  /** How it lies now, around its own origin. */
  resting(t: Thing): Foot {
    return t.lies && t.put?.[0] === LIES
      ? t.lies
      : t.state && !t.kind.tossed && loose(t)
        ? toppled(t.foot, t.state)
        : t.foot;
  }
  /** Puts it into something that moves, such as a rack. The others are told that it is at home, and its state tells the rest. */
  stow(t: Thing, parent: THREE.Object3D, point: THREE.Vector3, turn: THREE.Quaternion) {
    if (t === this.held) {
      this.held = null;
      this.sip = -1;
    }
    this.lay(t, { point, yaw: 0, parent }, true);
    t.root.quaternion.copy(turn);
    t.put = null;
    t.root.updateMatrixWorld(true);
    this.picker.skip.add(t.root);
  }
  /** As in the beginning: full, closed, and clean. */
  renew(t: Thing) {
    t.used = t.state = t.open = 0;
    t.opening = false;
    t.level = 1;
    t.rising = '';
    for (const l of t.lids) l.object.quaternion.copy(l.rest);
    this.look(t);
  }
  get flying() {
    return !!this.toss;
  }
  /** It goes back to its place, because whoever had it is gone. */
  home(t: Thing) {
    if (t !== this.held) this.lay(t, null);
  }

  // ------------------------------------------------ using it

  /** What pressing "use" does with the thing in the hand, when nothing else is in reach. */
  get action(): Act | null {
    const t = this.held;
    if (!t || this.busy) return null;
    const works = this.works.get(t.cfg.item)?.();
    if (works) return works;
    const { opens, portions } = t.kind;
    if (t.kind.ready && !t.kind.ready(t.state)) return null;
    if (this.raise < 1 || this.sip >= 0 || (this.dish && this.settled < 1)) return null;
    if (opens && !t.opening)
      return {
        label: opens.say,
        use: () => {
          t.opening = true;
          for (const [n, after] of opens.sounds) setTimeout(() => this.sounds.play(n, this.spot()), after);
        },
      };
    if (t.kind.tossed && (t.kind.flies || (portions && t.used >= portions.count)))
      return { label: t.kind.tossed, use: () => this.throw(t) };
    return portions && t.used < portions.count && (!opens || t.open === 1)
      ? {
          label: portions.say,
          use: () => {
            this.sip = 0;
            setTimeout(() => this.sounds.play(portions.sound, this.spot()), 620);
          },
        }
      : null;
  }
  get sipping() {
    return this.sip >= 0;
  }
  /** What to say about a thing that is used up. */
  get empty() {
    const hint = this.held && this.hints.get(this.held.cfg.kind)?.(this.held);
    if (hint) return hint;
    const p = this.held?.kind.portions;
    return p && this.held!.used >= p.count ? p.empty : '';
  }
  /** How high the eyes of the visitor are. */
  eyes = () => USUAL;
  private spot() {
    return this.grip.getWorldPosition(new THREE.Vector3());
  }

  /** Whether this visitor's arms know how to hold something with both hands. Set by the house. */
  able = () => false;
  /** How far both hands are on their way to where they eat or play, and where that is. */
  private settled = 0;
  private duo: Duet | null = null;
  private dish: 'bowl' | 'plate' | null = null;
  /** How far across the strings the hand is that plays, from -1 to 1. */
  swing = 0;
  /** Both hands are busy with what they hold. */
  get paired() {
    return this.settled > 0.5 && !!this.held;
  }
  /** Eating from a bowl or a plate, and the ukulele. pitch: how far the visitor looks up or down. */
  private pair(dt: number, t: Thing | null, pitch: number) {
    this.duo = null;
    if (!t) {
      this.settled = 0;
      this.dish = null;
      return;
    }
    const task = t.root.userData.duo as Task | undefined;
    const able = this.able() && !this.pose;
    if (task && task.kind !== 'ukulele') this.dish = task.kind;
    const on = able && (!!task || (this.sip >= 0 && !!this.dish));
    this.settled = THREE.MathUtils.clamp(this.settled + (on ? dt : -dt) / SETTLES, 0, 1);
    if (!able && !this.settled) return;
    if (!this.settled) {
      this.dish = null;
      return;
    }
    const size = this.eyes() / USUAL;
    const tilt = pitch * 0.6;
    const { dish } = this;
    if (task?.kind === 'ukulele') this.duo = playing(size, true, this.swing, tilt);
    else if (dish)
      this.duo = meal(
        dish,
        t.foot,
        LIPS.clone().multiplyScalar(size).applyAxisAngle(SIDEWAYS, pitch),
        size,
        true,
        this.sip,
        task?.full ?? 0,
        tilt,
      );
    if (!dish || !this.duo?.spoon) return;
    const { right } = stages(this.settled);
    for (const { object } of t.parts) {
      const own = utensils.get(object);
      if (own) serve(object, own, dish, this.duo.spoon, right);
    }
    for (const m of t.meshes) {
      const of = helpings.get(m);
      if (of) m.visible = of.visible && loaded(this.sip);
    }
  }
  /** The left hand comes from below, the right one lets go and takes the spoon. */
  private both(t: Thing, duo: Duet, shown: string | undefined) {
    const s = stages(this.settled);
    const down = this.probe.set(0, -0.4, 0).applyQuaternion(q.copy(this.grip.quaternion).invert()).clone();
    const put = (h: THREE.Object3D | undefined, frame: THREE.Matrix4, away: number) => {
      if (!h) return;
      this.fitted(h, t, frame);
      h.position.addScaledVector(down, away);
    };
    const taken = s.off >= 1;
    const name = taken ? duo.right.hand : shown;
    for (const [k, h] of this.hands) h.visible = k === name;
    put(this.hands.get(name ?? ''), taken ? duo.right.frame : t.grasp.frame, taken ? 1 - s.right : s.off);
    const left = this.mirrored(duo.left.hand);
    put(left, duo.left.frame, 1 - s.left);
    for (const h of this.lefts.values()) h.visible = h === left;
  }

  /** Moves the hand along with the visitor. Returns how far a sip tips the view back, in radians. */
  update(dt: number, camera: THREE.PerspectiveCamera) {
    const { last } = this;
    const step = Math.hypot(camera.position.x - last.x, camera.position.z - last.z);
    if (step < 0.5) this.walked += step;
    last.copy(camera.position);
    this.view = camera;
    this.fly(dt);
    e.setFromQuaternion(camera.quaternion, 'YXZ');
    const spun = Math.atan2(Math.sin(e.y - this.yaw), Math.cos(e.y - this.yaw));
    const pitch = e.x;
    this.yaw = e.y;
    this.lag = THREE.MathUtils.damp(this.lag + THREE.MathUtils.clamp(spun, -0.3, 0.3) * 0.09, 0, 9, dt);
    const here = this.room(last);
    for (const t of this.things) {
      if (t.light && t !== this.held) {
        t.root.getWorldPosition(this.probe);
        t.light.follow(this.room(this.probe), this.probe, dt);
      }
      if (t.opening && t.open < 1) {
        t.open = Math.min(1, t.open + dt / 0.55);
        t.lids.forEach((l, i) => {
          const k = i
            ? ease(THREE.MathUtils.clamp(t.open * 2 - 0.5, 0, 1))
            : Math.sin(Math.PI * Math.min(1, t.open * 1.1)) * 0.6 + ease(t.open) * 0.12;
          l.object.quaternion.copy(l.rest).multiply(q.setFromAxisAngle(l.axis, l.travel * k));
        });
      }
    }
    const t = this.held;
    const { pose } = this;
    const shown = t ? t.grasp.hand : pose?.bare;
    const lefty = t?.grasp.left && (!t.grasp.works || pose) ? shown : '';
    for (const [k, h] of this.hands) {
      h.visible = shown === k;
      if (h.visible) this.fitted(h, t, t && pose ? lower(t.grasp, t.grasp.frame, this.eyes()) : t?.grasp.frame);
    }
    if (lefty) this.fitted(this.mirrored(lefty), t, lower(t!.grasp, t!.grasp.left!, this.eyes()));
    for (const [k, h] of this.lefts) h.visible = k === lefty;
    if (this.fist.visible || this.climber.visible) this.skin?.follow(here, last, dt);
    this.pair(dt, t, pitch);
    if (t && this.duo) this.both(t, this.duo, shown);
    if (!t && !pose?.bare) return 0;
    this.raise = Math.min(1, this.raise + dt / 0.32);
    let tip = 0;
    let lift = 0;
    const kind: Kind = t?.kind ?? PROP_HAND;
    const gone = (t?.used ?? 0) / (kind.portions?.count ?? 1);
    const lean = kind.lean ?? 1;
    if (t && this.sip >= 0) {
      const before = this.sip;
      this.sip += dt / 1.9;
      const k = this.sip;
      lift = ease(THREE.MathUtils.clamp(k / 0.32, 0, 1)) * (1 - ease(THREE.MathUtils.clamp((k - 0.68) / 0.32, 0, 1)));
      if (k >= 0.5 && before < 0.5) this.eat(t);
      tip = lift * (0.1 + 0.05 * gone) * lean;
      if (this.duo) {
        lift = 0;
        tip = lifted(k) * 0.035;
      }
      if (k >= 1) {
        this.sip = -1;
        if (kind.gone && t.used >= (kind.portions?.count ?? 1)) {
          this.held = null;
          t.state = kind.spent ?? 0;
          t.used = 0;
          this.lay(t, null);
          return 0;
        }
      }
    }
    const p = kind;
    const bob = this.calm() ? 0 : (this.walked / 0.78) * Math.PI;
    const at = p.at.clone().lerp(p.lift, lift);
    at.x += Math.sin(bob) * 0.006 + this.lag;
    at.y -= Math.abs(Math.sin(bob)) * 0.005;
    if (this.shake) {
      const t = (this.trembled += dt);
      at.x += this.shake * (Math.sin(t * 47) * 0.6 + Math.sin(t * 61 + 1) * 0.4);
      at.y += this.shake * (Math.sin(t * 53 + 2) * 0.6 + Math.sin(t * 71) * 0.4);
    }
    const wide = Math.tan(THREE.MathUtils.degToRad(32.5)) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    at.z *= wide;
    if (this.wind >= 0) {
      const k = ease(this.wind);
      at.x += 0.05 * k;
      at.y += 0.11 * k;
      at.z += 0.13 * k;
      tip -= 0.02 * k;
    }
    // The can stays upright while the visitor looks up and down, and leans to the mouth for a sip, further the emptier it is.
    q.setFromEuler(e.set(-pitch * 0.75 + lift * (0.95 + 0.5 * gone) * lean, kind.turn, 0.04 * (1 - lift), 'XYZ'));
    camera.updateMatrixWorld();
    this.grip.position.copy(at).multiplyScalar(NEAR).applyMatrix4(camera.matrixWorld);
    this.grip.quaternion.copy(camera.quaternion).multiply(q);
    this.grip.scale.setScalar(NEAR);
    if (this.duo && t) {
      // before the body, wherever the visitor looks, and only turning with it
      const body = new THREE.Matrix4().makeRotationY(this.yaw);
      const swayed = new THREE.Vector3(Math.sin(bob) * 0.005 + this.lag, -Math.abs(Math.sin(bob)) * 0.004, 0);
      const m = body.multiply(this.duo.thing.clone()).multiply(new THREE.Matrix4().makeTranslation(t.grip));
      const to = new THREE.Vector3();
      const turn = new THREE.Quaternion();
      m.decompose(to, turn, this.probe);
      to.add(swayed.applyAxisAngle(UP, this.yaw)).multiplyScalar(NEAR).add(camera.position);
      const { thing } = stages(this.settled);
      this.grip.position.lerp(to, thing);
      this.grip.quaternion.slerp(turn, thing);
    }
    const k = ease(this.raise);
    if (k < 1) {
      this.probe.copy(this.from);
      this.grip.position.lerpVectors(this.probe, this.grip.position.clone(), k);
      this.grip.quaternion.slerpQuaternions(this.turn0, this.grip.quaternion.clone(), k);
      this.grip.scale.setScalar(THREE.MathUtils.lerp(1, NEAR, k));
    }
    // Over a glass or a fire the hand is at a real place in the house, drawn small and close like everything in it.
    if (pose) {
      this.probe.copy(pose.at).sub(last).multiplyScalar(NEAR).add(last);
      this.grip.position.lerp(this.probe, pose.k);
      this.grip.quaternion.slerp(pose.turn, pose.k);
    }
    if (t) {
      t.root.position.copy(t.grip).negate();
      t.root.quaternion.identity();
    }
    this.grip.updateMatrixWorld(true);
    const eye = camera.localToWorld(p.at.clone());
    t?.wear?.(here);
    if (t) for (const o of this.load(t)) o.light?.follow(here, eye, dt);
    this.skin?.follow(here, eye, dt);
    return tip;
  }
  private probe = new THREE.Vector3();
  /** How far the hand trembles, in meters (woes.ts). */
  shake = 0;
  private trembled = 0;
  /** Every portion leaves a little less. */
  private eat(t: Thing) {
    t.used++;
    this.eaten(t);
    const { after, portions } = t.kind;
    if (after && t.used >= portions!.count) {
      t.state = after(t.state);
      t.used = 0;
      this.emptied(t);
    }
    this.look(t);
  }
  /** Nothing is left in a glass or a bowl, which is dirty now. */
  emptied: (t: Thing) => void = () => {};
  /** Whether a thing is where it belongs. */
  athome(t: Thing) {
    return t !== this.held && t.holder < 0 && !t.put && !t.on && !t.root.userData.stowed;
  }
  /** Whether a thing is missing from its place for now. A chore or a game adds its own to the rule that is there, and then calls shut(). */
  absent: (t: Thing) => boolean = () => false;
  /** Hides what stands behind closed doors. shown: whether something is open. */
  shut(shown = this.shown) {
    let any = false;
    this.shown = shown;
    for (const t of this.things) {
      const hid = this.athome(t) && (this.absent(t) || (!!t.behind && !shown(t.behind)));
      if (hid === t.hid) continue;
      t.hid = hid;
      if (hid) this.picker.skip.add(t.root);
      else if (t !== this.held) this.picker.skip.delete(t.root);
      if (!t.root.userData.stowed) this.look(t);
      any = true;
    }
    if (any) this.stirs();
  }
  private shown: (id: string) => boolean = () => true;
  /** The visitor took a sip or a bite of this. */
  eaten: (t: Thing) => void = () => {};
  /** Where a thing comes from, when it does not come from where it stood. */
  come(from: THREE.Vector3, turn: THREE.Quaternion) {
    this.from.copy(from);
    this.turn0.copy(turn);
    this.raise = 0;
  }
  /** Something on the hand itself, such as foam. Its place is seen from the wrist. */
  wear(o: THREE.Object3D) {
    o.traverse(q => q.layers.set(NEAR_LAYER));
    this.grip.add(o);
  }
  /** Dresses a shape that is made here in the light of the place it is at. */
  async lit(m: THREE.Mesh, material: string, p: THREE.Vector3, light = new Around(this.room(p))) {
    light.follow(this.room(p), p);
    m.userData.material = material;
    await this.dress(m, light);
  }
}
/** The names of the kinds that small.ts cuts out of their rooms. */
const SMALL = new Set(['thing', 'book', 'armful', 'soft', 'lying']);
const BACK = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);
const SIDE = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI / 2);
/** Its state says how it lies after a throw, and is over once somebody takes it. */
const loose = (t: Thing) => !t.kind.made && (!!t.kind.tossed || tumbles(t.cfg.kind, t.cfg.item)); // the state of what somebody made says what it is, not how it lies
/** The place it takes up when it lies like that, around its own origin. */
const toppled = (f: Foot, how: number): Foot => {
  const mid = f.low + f.high / 2;
  return how === 1
    ? { x: f.x, z: -mid, wide: f.wide, deep: f.high, high: f.deep, low: f.z - f.deep / 2, round: false }
    : how === 2
      ? { x: -mid, z: f.z, wide: f.high, deep: f.deep, high: f.wide, low: f.x - f.wide / 2, round: false }
      : f;
};
/** What it is like for the flight. */
const boxed = (t: Thing, soft: boolean): Box => ({
  soft,
  poses: (t.lies ? [1] : lies(t.foot.wide, t.foot.high, t.foot.deep)).map(how => {
    const { wide, high, deep } = toppled(t.foot, how);
    return {
      state: t.lies ? 0 : how,
      half: [wide / 2, high / 2, deep / 2],
      tip: how === 1 ? BACK : how === 2 ? SIDE : new THREE.Quaternion(),
    };
  }),
});
/** How large a shape is, roughly. */
const spread = (g: THREE.BufferGeometry) => {
  const p = g.getAttribute('position');
  const i = g.index;
  const n = (i?.count ?? p.count) / 3;
  const step = Math.max(1, Math.floor(n / 300));
  const v = [0, 1, 2].map(() => new THREE.Vector3());
  const one = new THREE.Triangle(...(v as [THREE.Vector3, THREE.Vector3, THREE.Vector3]));
  let all = 0;
  for (let k = 0; k < n; k += step) {
    v.forEach((q, c) => q.fromBufferAttribute(p as THREE.BufferAttribute, i ? i.getX(k * 3 + c) : k * 3 + c));
    all += one.getArea() * step;
  }
  return all;
};
/** How a thing is turned at home. */
export const upright = (cfg: Pick<CarryConfig, 'turn' | 'lean'>) =>
  cfg.lean
    ? new THREE.Quaternion(cfg.lean[1], cfg.lean[3], -cfg.lean[2], cfg.lean[0])
    : new THREE.Quaternion().setFromAxisAngle(UP, THREE.MathUtils.degToRad(cfg.turn));
/** Where the hands are on a small thing, and how far it is from the eyes: at its right side, a little above its underside, and lower the taller it is. */
function fit(t: Thing) {
  if (POURS.test(t.cfg.item) && t.kind.both) {
    t.kind.at = KINDS.can.at.clone();
    t.kind.both = false;
    t.grip.set(HANDLE[0], HANDLE[1], 0);
    return;
  }
  const { foot: f, kind } = t;
  const tall = f.high;
  const low = Math.min(0.012, tall / 2);
  t.grip.set(f.x + f.wide / 2 - 0.012, f.low + low, f.z);
  if (kind.flat)
    t.lies = {
      x: f.x,
      z: -(f.low + tall / 2),
      wide: f.wide,
      deep: tall,
      high: f.deep,
      low: f.z - f.deep / 2,
      round: false,
    };
  kind.at = kind.both
    ? new THREE.Vector3(
        f.wide / 2 + 0.02,
        -0.27 - Math.min(0.28, tall * 0.38) - (kind.flat ? 0.13 : 0),
        -0.42 - Math.min(0.3, f.deep / 2),
      )
    : new THREE.Vector3(
        Math.min(0.27, 0.17 + f.wide / 2),
        -0.2 - Math.min(0.12, tall * 0.4),
        -0.45 - Math.min(0.15, f.deep / 2),
      );
}
const HANDLE = [-0.064, 0.268]; // of the big watering can: along its length, and up
/** Where the own mouth is from between the eyes. */
const LIPS = new THREE.Vector3(0, -0.075, -0.03);
const SIDEWAYS = new THREE.Vector3(1, 0, 0);
const PROP_HAND: Kind = { ...PROP, touch: 'click' };
const under = (o: THREE.Object3D | null, top: THREE.Object3D) => {
  for (; o; o = o.parent) if (o === top) return true;
  return false;
};
