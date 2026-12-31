// Builds the blockout from build/blockout: plain shapes, moving parts, seats, and what the visitor can point at.
import * as THREE from 'three/webgpu';
import { MeshBVH } from 'three-mesh-bvh';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { toThree } from '../engine/coords';
import { solid, type Player, type Seat, type Solid } from '../engine/player';

type Box = [string, number, number, number, number, number, number, number, number];
type Part = [number, number, number, number, number, number, string];
export interface Room {
  id: string;
  name: string;
  size: string[] | null;
  z: number;
  floor: number[][];
}
export interface Item {
  id: string;
  label: string;
  room: string;
  at: number[];
  turn: number;
  size: number[];
  parts: Part[];
  solid: boolean;
  seats: { eye: number[]; way: number[]; stand: number[]; lying: boolean }[];
  pull: number[] | null;
  on?: string;
  darts?: boolean;
}
interface MoverData {
  id: string;
  label: string;
  room: string;
  at: number[];
  turn: number;
  parts: Part[];
  start: number;
  axis: 'x' | 'z' | null;
  angle: number;
  slide: number[] | null;
  solid: boolean;
  item?: string;
}
export interface Data {
  meshes: { kind: string; room: string; first: number; count: number }[];
  boxes: Box[];
  items: Item[];
  movers: MoverData[];
  rooms: Room[];
  trees: { at: number[]; trunk: number; height: number; crown: number; kind: string; clear: number; label: string }[];
  labels: { text: string; at: number[]; room: string; size: number[] }[];
  edge: number[][];
  places: { id: string; name: string; floor: string; at: number[]; look: number[] }[];
  tour: { to: string; path: [number, number, string][] }[];
  switches: { id: string; room: string; at: number[]; size: number[]; fan: boolean }[];
  fans: { room: string; at: number[] }[];
  doors: { id: string; center: number[]; turn: number; width: number; rooms: string[]; movers: string[] }[];
}

/** Shades of gray, slightly tinted so wood, fabric, metal, and plants can be told apart. */
const TONES: Record<string, number> = {
  wall: 0xe4e2dd,
  ceiling: 0xf1f0ed,
  floor: 0xb9b3a9,
  stairs: 0xb9b3a9,
  outside: 0xdcdad5,
  roof: 0x7d7d80,
  brick: 0xb59c92,
  stone: 0xb7b4ad,
  trim: 0xf4f3f0,
  heater: 0xf2f1ee,
  door: 0xece9e3,
  blue: 0x8c9fae,
  iron: 0x4c4c4e,
  metal: 0x5a5a5e,
  wood: 0xb39c82,
  soft: 0x9aa1aa,
  seat: 0xc9a56b,
  dark: 0x5f6064,
  steel: 0xa9adb1,
  white: 0xeeedea,
  cloth: 0xa8adb9,
  tan: 0xcdb08a,
  pot: 0xa88f7d,
  leaf: 0x8ba47c,
  green: 0x7e9584,
  red: 0xb9807a,
  can: 0x8fc06a,
  ring: 0x5f6064,
  mirror: 0xc3d3db,
  lamp: 0xffe9b8,
  switch: 0xffb84d,
  art: 0xcdb9a3,
  glass: 0xbfd6e0,
  water: 0x9cc0cc,
  asphalt: 0x8d8d8f,
  lawn: 0xa3b38d,
  beside: 0xa3b38d,
  woods: 0x8f9a78,
  mulch: 0x9b8876,
  chips: 0xb8a588,
  gravel: 0xb8a588,
  pavers: 0xc2ab92,
  concrete: 0xc9c5bd,
  block: 0xd8d4c8,
  deck: 0xb4b4b4,
  shed: 0xc2c4c4,
  far: 0xc6c8c9,
  trunk: 0x8f8071,
  crown: 0x97ac83,
};
const CLEAR = new Set(['glass', 'water']);
const cube = (() => {
  const g = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0);
  return { p: g.getAttribute('position').array, n: g.getAttribute('normal').array, i: g.index!.array };
})();
const CORNERS = [
  [-0.5, 0, -0.5],
  [0.5, 0, -0.5],
  [0.5, 0, 0.5],
  [-0.5, 0, 0.5],
  [-0.5, 1, -0.5],
  [0.5, 1, -0.5],
  [0.5, 1, 0.5],
  [-0.5, 1, 0.5],
];
const EDGES = [0, 1, 1, 2, 2, 3, 3, 0, 4, 5, 5, 6, 6, 7, 7, 4, 0, 4, 1, 5, 2, 6, 3, 7];

/** Collects shapes into one geometry. Every point remembers which thing it belongs to. */
class Pile {
  p: number[] = [];
  n: number[] = [];
  c: number[] = [];
  i: number[] = [];
  who: number[] = [];
  lines: number[] = [];
  private color = new THREE.Color();
  private v = new THREE.Vector3();
  private r = new THREE.Matrix3();
  private tint(tone: string) {
    return this.color.set(TONES[tone] ?? 0xcccccc);
  }
  box(tone: string, m: THREE.Matrix4, who = -1, edges = true) {
    const base = this.p.length / 3;
    const c = this.tint(tone);
    const { v, r } = this;
    r.getNormalMatrix(m);
    for (let k = 0; k < cube.p.length; k += 3) {
      v.set(cube.p[k], cube.p[k + 1], cube.p[k + 2]).applyMatrix4(m);
      this.p.push(v.x, v.y, v.z);
      v.set(cube.n[k], cube.n[k + 1], cube.n[k + 2])
        .applyMatrix3(r)
        .normalize();
      this.n.push(v.x, v.y, v.z);
      this.c.push(c.r, c.g, c.b);
      this.who.push(who);
    }
    for (const k of cube.i) this.i.push(base + k);
    if (edges)
      for (const k of EDGES) {
        v.fromArray(CORNERS[k]).applyMatrix4(m);
        this.lines.push(v.x, v.y, v.z);
      }
  }
  shape(tone: string, g: THREE.BufferGeometry, m: THREE.Matrix4, who = -1) {
    const f = g.index ? g.toNonIndexed() : g.clone();
    f.applyMatrix4(m);
    f.computeVertexNormals();
    const base = this.p.length / 3;
    const c = this.tint(tone);
    const p = f.getAttribute('position').array;
    const n = f.getAttribute('normal').array;
    for (let k = 0; k < p.length; k++) {
      this.p.push(p[k]);
      this.n.push(n[k]);
    }
    for (let k = 0; k < p.length / 3; k++) {
      this.c.push(c.r, c.g, c.b);
      this.i.push(base + k);
      this.who.push(who);
    }
  }
  geometry() {
    const g = new THREE.BufferGeometry();
    for (const [k, a] of [
      ['position', this.p],
      ['normal', this.n],
      ['color', this.c],
    ] as const)
      g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(a), 3));
    g.setIndex(this.i);
    return g;
  }
  wires() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.lines), 3));
    return g;
  }
}

const UP = new THREE.Vector3(0, 1, 0);
const rad = THREE.MathUtils.degToRad;
/** The place of a box: its middle on the plan, its underside, its size, all in house axes. */
const boxAt = (x: number, y: number, z: number, w: number, d: number, h: number, turn = 0) =>
  new THREE.Matrix4().compose(
    new THREE.Vector3(x, z, -y),
    new THREE.Quaternion().setFromAxisAngle(UP, rad(turn)),
    new THREE.Vector3(w, h, d),
  );

export interface Thing {
  name: string;
  size?: number[];
  item?: Item;
  fan?: Fan;
}
export interface Fan {
  group: THREE.Group;
  on: boolean;
  speed: number;
}
export interface Mover {
  id: string;
  label: string;
  group: THREE.Group;
  solid: Solid;
  t: number;
  target: number;
  set: (t: number) => void;
  speed: number;
  item?: string;
}
export interface Aimed {
  name: string;
  size?: number[];
  item?: string;
  action?: string;
  use?: () => void;
  far?: boolean;
  note?: string;
  lean?: boolean;
} // far: works beyond arm's reach

export class House {
  readonly scene = new THREE.Scene();
  readonly solids: Solid[] = [];
  readonly movers = new Map<string, Mover>();
  readonly things: Thing[] = [];
  readonly fans = new Map<string, Fan>(); // by room
  readonly sun = new THREE.DirectionalLight(0xfff4e4, 2.1);
  private pick!: MeshBVH;
  private pickWho!: number[];
  private moving: { mesh: THREE.Mesh; mover?: Mover; item?: Item; thing: Thing }[] = [];
  private chairs = new Map<string, Mover>();
  private lineMat = new THREE.LineBasicMaterial({ color: 0x2b2c2e, transparent: true, opacity: 0.42 });
  private mat = new THREE.MeshLambertMaterial({
    vertexColors: true,
    side: THREE.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: 1,
    polygonOffsetUnits: 1,
  });
  private clear = new THREE.MeshLambertMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.28,
    depthWrite: false,
    side: THREE.DoubleSide,
  });

  constructor(
    readonly data: Data,
    shell: Float32Array,
    private player: Player,
  ) {
    const { scene } = this;
    const still = new Pile();
    const clear = new Pile();
    const walls = new Pile();
    const hidden = new Pile(); // walls: what bodies hit but nobody points at by name
    scene.background = new THREE.Color(0xd5dde3);
    scene.fog = new THREE.Fog(0xd5dde3, 45, 120);
    // House and ground
    const shells = new THREE.BufferGeometry();
    const sp: number[] = [];
    const sc: number[] = [];
    const cut: number[] = [];
    const color = new THREE.Color();
    for (const m of data.meshes) {
      const tone = m.kind;
      const p: number[] = [];
      for (let k = m.first; k < m.first + m.count; k++) p.push(shell[k * 3], shell[k * 3 + 2], -shell[k * 3 + 1]);
      if (tone === 'none' || tone === 'glass') {
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(p), 3));
        (tone === 'none' ? hidden : clear).shape(tone, g, new THREE.Matrix4());
        continue;
      }
      color.set(TONES[tone] ?? 0xff00ff);
      for (let k = 0; k < p.length; k += 3) sc.push(color.r, color.g, color.b);
      for (const v of p) sp.push(v);
      if (
        !['lawn', 'beside', 'woods', 'mulch', 'chips', 'asphalt', 'far'].includes(tone) &&
        !(tone === 'stone' && m.count > 3000)
      )
        for (const v of p) cut.push(v);
    }
    shells.setAttribute('position', new THREE.BufferAttribute(new Float32Array(sp), 3));
    shells.setAttribute('color', new THREE.BufferAttribute(new Float32Array(sc), 3));
    shells.computeVertexNormals();
    const outline = new THREE.BufferGeometry();
    outline.setAttribute('position', new THREE.BufferAttribute(new Float32Array(cut), 3));
    this.show(shells, this.mat);
    scene.add(new THREE.LineSegments(new THREE.EdgesGeometry(outline, 28), this.lineMat));

    for (const [tone, x, y, z, w, d, h, turn, hard] of data.boxes) {
      const m = boxAt(x, y, z, w, d, h, turn);
      if (tone === 'none') {
        hidden.box(tone, m);
        continue;
      }
      const who =
        tone === 'lamp'
          ? this.thing({ name: 'Light' })
          : tone === 'heater'
            ? this.thing({ name: 'Baseboard heater' })
            : -1;
      (CLEAR.has(tone) ? clear : still).box(
        tone,
        m,
        who,
        w * h > 0.004 && !(tone === 'iron' && w < 0.03) && !(tone === 'trim' && w < 0.04),
      );
      if (hard) walls.box(tone, m, -1, false);
    }

    // Ceiling fans, and the wall switches. A plate with a fan lever turns the fan of its room.
    for (const f of data.fans) {
      const blades = new Pile();
      const group = new THREE.Group();
      for (let k = 0; k < 5; k++) {
        const a = rad(18 + 72 * k);
        blades.box('dark', boxAt(0.36 * Math.cos(a), 0.36 * Math.sin(a), 0, 0.58, 0.13, 0.015, 18 + 72 * k));
      }
      group.add(new THREE.Mesh(blades.geometry(), this.mat), new THREE.LineSegments(blades.wires(), this.lineMat));
      group.position.copy(toThree(f.at));
      scene.add(group);
      this.fans.set(f.room, { group, on: false, speed: 0 });
    }
    for (const s of data.switches)
      still.box(
        'switch',
        boxAt(s.at[0], s.at[1], s.at[2], s.size[0], s.size[1], s.size[2]),
        this.thing({ name: 'Light switch', fan: s.fan ? this.fans.get(s.room) : undefined }),
      );

    // Furniture
    for (const it of data.items) {
      const who = this.thing({ name: it.label, size: it.size, item: it });
      if (it.pull) {
        this.chair(it);
        continue;
      }
      const base = boxAt(it.at[0], it.at[1], it.at[2], 1, 1, 1, it.turn);
      for (const [x, y, z, w, d, h, tone] of it.parts) {
        const m = base.clone().multiply(boxAt(x, y, z, w, d, h));
        if (tone === 'ring')
          still.shape(
            tone,
            new THREE.TorusGeometry(w / 2 - 0.025, 0.022, 6, 28).translate(0, h / 2, 0),
            base.clone().multiply(boxAt(x, y, z, 1, 1, 1)),
            who,
          );
        else (CLEAR.has(tone) ? clear : still).box(tone, m, who, w * h + d * h + w * d > 0.004);
        if (it.solid) walls.box(tone, m, -1, false);
      }
    }
    // Trees and shrubs
    const ball = new THREE.IcosahedronGeometry(0.5, 2);
    const cone = new THREE.ConeGeometry(0.5, 1, 9);
    const stem = new THREE.CylinderGeometry(0.4, 0.5, 1, 7).translate(0, 0.5, 0);
    {
      const p = ball.getAttribute('position');
      const v = new THREE.Vector3();
      for (let k = 0; k < p.count; k++) {
        v.fromBufferAttribute(p, k);
        v.multiplyScalar(0.9 + 0.1 * Math.sin(v.x * 9 + 1) * Math.sin(v.y * 8) * Math.cos(v.z * 10));
        p.setXYZ(k, v.x, v.y, v.z);
      }
    }
    for (const t of data.trees) {
      const at = toThree(t.at);
      const who = this.thing({ name: t.label });
      const top = t.height - t.clear;
      const m = (y: number, w: number, h: number) =>
        new THREE.Matrix4().compose(
          new THREE.Vector3(at.x, at.y + y, at.z),
          new THREE.Quaternion().setFromAxisAngle(UP, at.x * 7),
          new THREE.Vector3(w, h, w),
        );
      still.shape('trunk', stem, m(-0.1, t.trunk, Math.max(0.05, t.clear) + top * 0.4), who);
      still.shape('crown', t.kind === 'cone' ? cone : ball, m(t.clear + top / 2, t.crown, top), who);
      const big = t.height > 4;
      walls.shape('trunk', stem, m(-0.1, big ? t.trunk * 1.1 : t.crown * 0.6, big ? 3 : t.height * 0.8));
    }
    // An invisible fence keeps visitors on the property.
    for (let k = 1; k < data.edge.length; k++) {
      const [a, b] = [data.edge[k - 1], data.edge[k]];
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
      hidden.box(
        'none',
        boxAt(
          (a[0] + b[0]) / 2,
          (a[1] + b[1]) / 2,
          -6,
          L,
          0.1,
          12,
          THREE.MathUtils.radToDeg(Math.atan2(b[1] - a[1], b[0] - a[0])),
        ),
        -1,
        false,
      );
    }

    const g = still.geometry();
    this.show(g, this.mat);
    scene.add(new THREE.LineSegments(still.wires(), this.lineMat));
    const cg = clear.geometry();
    const cm = new THREE.Mesh(cg, this.clear);
    cm.renderOrder = 2;
    scene.add(cm);
    scene.add(new THREE.LineSegments(clear.wires(), this.lineMat));
    const only = (q: THREE.BufferGeometry) => {
      const e = new THREE.BufferGeometry();
      e.setAttribute('position', q.getAttribute('position'));
      e.setIndex(q.index ?? [...Array(q.getAttribute('position').count).keys()]);
      return e;
    };
    this.solids.push(
      solid(
        [shells, walls.geometry(), hidden.geometry()].map(q => new THREE.Mesh(only(q))),
        null,
      ),
    );
    this.pickWho = [...Array(sp.length / 3).fill(-1), ...still.who];
    this.pick = new MeshBVH(mergeGeometries([only(shells), only(g)])!);

    for (const m of data.movers) this.opener(m);

    scene.add(new THREE.HemisphereLight(0xffffff, 0xd6d1c8, 2.65));
    const side = new THREE.DirectionalLight(0xffffff, 0.55);
    side.position.set(-3, 1, 7);
    scene.add(side);
    const { sun } = this;
    sun.position.set(-24, 28, 9);
    sun.target.position.set(0, 0, -4);
    sun.castShadow = true;
    sun.shadow.mapSize.set(4096, 4096);
    const c = sun.shadow.camera;
    c.left = c.bottom = -26;
    c.right = c.top = 26;
    c.near = 1;
    c.far = 90;
    sun.shadow.bias = -0.0004;
    sun.shadow.normalBias = 0.03;
    sun.shadow.autoUpdate = false;
    sun.shadow.needsUpdate = true;
    scene.add(sun, sun.target);
  }

  private thing(t: Thing) {
    return this.things.push(t) - 1;
  }
  private show(g: THREE.BufferGeometry, m: THREE.Material) {
    const o = new THREE.Mesh(g, m);
    o.castShadow = o.receiveShadow = true;
    this.scene.add(o);
    return o;
  }

  /** A group of boxes that moves on its own. */
  private loose(parts: Part[], at: number[], turn: number, thing: Thing) {
    const group = new THREE.Group();
    const pile = new Pile();
    const clear = new Pile();
    const hard = new Pile();
    group.position.copy(toThree(at));
    group.rotation.y = rad(turn);
    for (const [x, y, z, w, d, h, tone] of parts) {
      const m = boxAt(x, y, z, w, d, h);
      (CLEAR.has(tone) ? clear : pile).box(tone, m);
      hard.box(tone, m);
    }
    for (const [p, mat] of [
      [pile, this.mat],
      [clear, this.clear],
    ] as const)
      if (p.p.length) {
        const o = new THREE.Mesh(p.geometry(), mat);
        o.castShadow = o.receiveShadow = mat === this.mat;
        o.renderOrder = mat === this.mat ? 0 : 2;
        group.add(o, new THREE.LineSegments(p.wires(), this.lineMat));
      }
    const body = new THREE.Mesh(hard.geometry());
    body.visible = false;
    group.add(body);
    this.scene.add(group);
    group.updateMatrixWorld(true);
    const s = solid([body], group);
    this.solids.push(s);
    body.geometry.computeBoundingSphere();
    return { group, solid: s, body, entry: { mesh: body, thing } as (typeof this.moving)[number] };
  }

  private opener(m: MoverData) {
    const {
      group,
      solid: s,
      entry,
    } = this.loose(m.parts, m.at, m.turn, { name: m.label[0].toUpperCase() + m.label.slice(1) });
    const home = group.position.clone();
    const slide = m.slide && toThree(m.slide);
    const set = (t: number) => {
      const k = t * t * (3 - 2 * t);
      if (slide) group.position.copy(home).addScaledVector(slide, k);
      else if (m.axis === 'z') group.rotation.y = rad(m.turn + m.angle * k);
      else group.rotation.set(rad(m.angle * k), rad(m.turn), 0, 'YXZ');
      group.updateMatrixWorld(true);
      this.sun.shadow.needsUpdate = true;
    };
    const mover: Mover = {
      id: m.id,
      label: m.label,
      group,
      solid: s,
      t: m.start,
      target: m.start,
      set,
      speed: slide ? 1.2 : 1.35,
      item: m.item,
    };
    set(m.start);
    this.movers.set(m.id, mover);
    entry.mover = mover;
    this.moving.push(entry);
  }

  private chair(it: Item) {
    const { group, solid: s, entry } = this.loose(it.parts, it.at, it.turn, { name: it.label, size: it.size });
    const home = group.position.clone();
    const out = toThree(it.pull!);
    const set = (t: number) => {
      group.position.copy(home).addScaledVector(out, t * t * (3 - 2 * t));
      group.updateMatrixWorld(true);
      this.sun.shadow.needsUpdate = true;
    };
    const mover: Mover = { id: it.id, label: it.label, group, solid: s, t: 0, target: 0, set, speed: 1.6 };
    this.chairs.set(it.id, mover);
    entry.item = it;
    this.moving.push(entry);
  }

  update(dt: number) {
    for (const f of this.fans.values())
      if (f.on || f.speed > 0.02) {
        f.speed += ((f.on ? 5.2 : 0) - f.speed) * (1 - Math.exp(-dt * (f.on ? 1 : 0.6)));
        f.group.rotation.y += f.speed * dt;
      } // 50 turns a minute, and it coasts to a stop
    for (const set of [this.movers, this.chairs])
      for (const m of set.values()) {
        if (m.t === m.target) continue;
        const before = m.t;
        const free = this.player.seated || !this.player.touches(m.solid, -0.01);
        m.t = THREE.MathUtils.clamp(m.t + Math.sign(m.target - m.t) * m.speed * dt, 0, 1);
        m.set(m.t);
        if (free && !this.player.seated && this.player.touches(m.solid, -0.01)) {
          m.t = before;
          m.set(before);
        } // it waits until the visitor steps back
      }
  }

  sit(it: Item, near?: THREE.Vector3) {
    const seats = it.seats.map(
      s => ({ eye: toThree(s.eye), way: toThree(s.way), stand: toThree(s.stand), lying: s.lying }) as Seat,
    );
    const seat = near ? seats.reduce((a, b) => (a.eye.distanceTo(near) < b.eye.distanceTo(near) ? a : b)) : seats[0];
    const c = this.chairs.get(it.id);
    if (c) c.target = 1;
    this.player.sit(seat, () => {
      if (c) c.target = 0;
    });
  }

  private act(thing: Thing, item: Item | undefined, mover: Mover | undefined, point: THREE.Vector3): Aimed {
    if (thing.fan) {
      const f = thing.fan;
      return {
        name: thing.name,
        action: `Turn ${f.on ? 'off' : 'on'} the ceiling fan`,
        use: () => {
          f.on = !f.on;
        },
      };
    }
    if (mover)
      return {
        name: thing.name,
        action: `${mover.target ? 'Close' : 'Open'} ${mover.label}`,
        use: () => {
          const to = 1 - mover.target;
          for (const m of this.movers.values())
            if (m === mover || (m.item && m.item === mover.item && m.label === mover.label)) m.target = to;
        },
      }; // the two doors of one cabinet go together
    // A fridge or oven opens wherever you point at it, and a pillow belongs to its sofa or bed.
    if (thing.item) {
      const own = [...this.movers.values()].filter(m => m.item === thing.item!.id);
      if (own.length) {
        const far = (m: Mover) => m.solid.bvh.closestPointToPoint(m.group.worldToLocal(point.clone()))!.distance;
        return {
          ...this.act(
            thing,
            undefined,
            own.reduce((a, b) => (far(a) <= far(b) ? a : b)),
            point,
          ),
          size: thing.size,
        };
      }
    }
    if (thing.item && !item?.seats.length && /pillow|sham|throw|duvet/i.test(thing.name)) {
      const d = (i: Item) => Math.hypot(i.at[0] - thing.item!.at[0], i.at[1] - thing.item!.at[1]);
      const under = this.data.items
        .filter(i => i.seats.length && i.room === thing.item!.room && !i.pull)
        .sort((a, b) => d(a) - d(b))[0];
      if (under && d(under) < 1.4) item = under;
    }
    if (item?.seats.length && !this.player.seated)
      return {
        name: item.label,
        size: item.size,
        action: `${item.seats[0].lying ? 'Lie down on' : 'Sit on'} ${item.label.toLowerCase()}`,
        use: () => this.sit(item, point),
      };
    return { name: thing.name, size: thing.size };
  }

  /** What is in the middle of the view, up to `far` meters away. */
  aim(ray: THREE.Ray, far: number): (Aimed & { distance: number }) | null {
    const still = this.pick.raycastFirst(ray, THREE.DoubleSide);
    let best = still && still.distance < far ? still.distance : far;
    let found: (Aimed & { distance: number }) | null = null;
    if (still && still.distance < far) {
      const who = this.pickWho[still.face!.a];
      if (who >= 0) {
        const t = this.things[who];
        found = { ...this.act(t, t.item, undefined, still.point), item: t.item?.id, distance: best };
      }
    }
    const inv = new THREE.Matrix4();
    const local = new THREE.Ray();
    for (const m of this.moving) {
      const s = (m.mover ?? this.chairs.get(m.item!.id)!).solid;
      const at = m.mesh.matrixWorld.elements;
      if (Math.hypot(at[12] - ray.origin.x, at[13] - ray.origin.y, at[14] - ray.origin.z) > s.reach + best) continue;
      const h = s.bvh.raycastFirst(
        local.copy(ray).applyMatrix4(inv.copy(m.mesh.matrixWorld).invert()),
        THREE.DoubleSide,
      );
      if (h && h.distance < best) {
        best = h.distance;
        found = {
          ...this.act(m.thing, m.item, m.mover, h.point.applyMatrix4(m.mesh.matrixWorld)),
          item: m.mover?.id ?? m.item?.id,
          distance: best,
        };
      }
    }
    return found;
  }

  /** True if nothing solid is between the two points. */
  sees(a: THREE.Vector3, b: THREE.Vector3) {
    const d = b.clone().sub(a);
    const L = d.length();
    const h = this.pick.raycastFirst(new THREE.Ray(a, d.normalize()), THREE.DoubleSide);
    return !h || h.distance > L;
  }

  /** The room around a point in house axes. */
  room(x: number, y: number, z: number) {
    for (const r of this.data.rooms) {
      if (z < r.z - 0.5 || z > r.z + (r.id === 'stairs' ? 1.9 : 1.2)) continue;
      let inside = false;
      const f = r.floor;
      for (let i = 0, j = f.length - 1; i < f.length; j = i++)
        if (f[i][1] > y !== f[j][1] > y && x < ((f[j][0] - f[i][0]) * (y - f[i][1])) / (f[j][1] - f[i][1]) + f[i][0])
          inside = !inside;
      if (inside) return r;
    }
    return null;
  }
}
