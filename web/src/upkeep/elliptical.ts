// The elliptical trainer in the craft room. It is one still shape in the house, so its cranks, bars, foot plates, and arms are cut out of that when somebody gets on, as with the chess pieces, and
// joined again afterwards. The bars hang between the crank and the lower ends of the arms, and where they are follows from their lengths. All measures are from assets/elliptical-gray.
import * as THREE from 'three/webgpu';
import { carryLeft } from './mirror';
import { toThree } from '../engine/coords';
import { reshape } from '../engine/flat';
import type { Seat } from '../engine/player';
import { eyesOf } from '../engine/stature';
import { moved } from '../engine/still';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { tsl } from '../engine/tsl';
import { scores } from '../scores';
import { Stride } from './stride';
const { texture, uv } = tsl;

const ITEM = 'family-elliptical';
const AXLE = [0.33, 0.33];
const PIN = 0.128;
const START = (24 * Math.PI) / 180;
const PIVOT = [-0.52, 0.925];
const FRONT = [-0.48, 0.165];
const PLATE = 0.545;
const TRACK = 0.84;
const GRIP = [0.214, -0.446, 1.46]; // y and z of the crank's axle, of where an arm hangs, and of its lower end. PLATE: how far along the bar the foot plate is. TRACK: how long a bar is while somebody trains
const RIBS = 0.0325;
const EYE = -0.19;
const PACE = 0.72;
const SETTLE = 1.1;
const X = new THREE.Vector3(1, 0, 0); // turns in a second, and seconds until it stands as it did
/** on: this visitor stands on it. now: and works, which living.ts asks. note: what the prompt says. */
export const training = {
  on: false,
  now: false,
  note: '',
  /** What mile.ts says about the distance, for a moment. */
  cheer: '',
  /** Told at every quarter of a mile: how many so far, and how long the last whole mile took. */
  passed: null as ((quarters: number, mile: number) => void) | null,
};
const LCD = [0.08, 0.042];
const WAY = new THREE.Vector3(0, 1, -0.4).normalize();
const FACE_AT = new THREE.Vector3(0, 1.095, 0.545).addScaledVector(WAY, 0.1008 + 0.0014); // the display, in the machine's own axes

interface Part {
  group: THREE.Group;
  kind: 'crank' | 'track' | 'plate' | 'arm';
  side: number;
}
interface Pose {
  a: number[];
  b: number[];
  long: number;
  way: number;
  hang: number;
}
const far = (a: number[], b: number[]) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const REST = [-1, 1].map(s => {
  const a = [FRONT[0] - s * 0.022, FRONT[1]];
  const b = [AXLE[0] + s * PIN * Math.cos(START) + 0.012, AXLE[1] + s * PIN * Math.sin(START)];
  return {
    a,
    b,
    long: far(a, b),
    way: Math.atan2(b[1] - a[1], b[0] - a[0]),
    hang: Math.atan2(a[1] - PIVOT[1], a[0] - PIVOT[0]),
  };
});

/** Where everything on one side is after the crank has turned by so much. The lower end of the arm is where two circles meet: one around its pivot, one around the pin. */
function pose(side: number, turn: number, long: number): Pose {
  const rest = REST[side > 0 ? 1 : 0];
  const q = START + turn;
  const b = [AXLE[0] + side * PIN * Math.cos(q) + 0.012, AXLE[1] + side * PIN * Math.sin(q)];
  const r = far(rest.a, PIVOT);
  const d = far(b, PIVOT);
  const along = (r * r - long * long + d * d) / (2 * d);
  const out = Math.sqrt(Math.max(0, r * r - along * along));
  const u = [(b[0] - PIVOT[0]) / d, (b[1] - PIVOT[1]) / d];
  const a = [PIVOT[0] + u[0] * along + u[1] * out, PIVOT[1] + u[1] * along - u[0] * out];
  return { a, b, long, way: Math.atan2(b[1] - a[1], b[0] - a[0]), hang: Math.atan2(a[1] - PIVOT[1], a[0] - PIVOT[0]) };
}
/** A place of the machine: across, then y and z as in Blender. */
const spot = (x: number, [y, z]: number[]) => new THREE.Vector3(x, z, -y);
const along = (p: Pose) => [p.a[0] + (p.b[0] - p.a[0]) * PLATE, p.a[1] + (p.b[1] - p.a[1]) * PLATE];

export class Elliptical implements Work {
  private root = new THREE.Group();
  private parts: Part[] = [];
  private cut: { mesh: THREE.Mesh; whole: THREE.BufferAttribute; rest: THREE.BufferAttribute }[] = [];
  private out = false;
  private turn = 0;
  private k = 0;
  private seat: Seat | null = null;
  private hands: THREE.Group[] = [];
  private beat = 0;
  private here = false;
  private readonly stride = new Stride();
  private foot = 0;
  private goal = 0;
  private rattle = 0;
  private canvas: THREE.CanvasTexture | null = null;
  private shown = '';
  constructor(private world: World) {
    const at = world.cfg.placed?.[ITEM];
    if (!at) return;
    this.here = true;
    this.root.name = 'elliptical';
    this.root.position.copy(toThree(at));
    this.root.rotation.y = THREE.MathUtils.degToRad(at[3]);
    this.root.updateMatrixWorld(true);
    world.offers.push((_, p) => this.offer(p));
    const way = new THREE.Vector3(0, 0, 1).applyQuaternion(this.root.quaternion);
    world.trainer = {
      at: this.root.localToWorld(spot(0, [-0.03, 0.3])),
      facing: Math.atan2(-way.x, -way.z),
      limbs: () => this.limbs(),
      plates: () => this.plates(),
      bars: () =>
        this.out
          ? this.sides()
              .map((p, i) => ({
                kind: 'foam',
                frame: new THREE.Matrix4().compose(
                  this.grasp(p, i, new THREE.Vector3()),
                  TURN.clone(),
                  new THREE.Vector3(1, 1, 1),
                ),
              }))
              .reverse()
          : null,
    };
  }

  private offer(p: THREE.Vector3): Usable | null {
    const { world } = this;
    const { carry } = world;
    if (carry.busy || !world.fairly() || world.seated() || world.taken(ITEM)) return null;
    const q = this.root.worldToLocal(p.clone());
    if (Math.abs(q.x) > 0.27 || q.y < 0.02 || q.y > 1.62 || Math.abs(q.z) > 0.68 || !world.kept.has('family-room'))
      return null;
    return {
      label: () => {
        const best = scores.lists.mile?.[0];
        return best
          ? `Work out. Fastest mile: ${best[0]}, ${Math.floor(best[1] / 60)}:${String(best[1] % 60).padStart(2, '0')}`
          : 'Work out';
      },
      reach: 2.2,
      use: () => this.mount(),
    };
  }
  private mount() {
    const { world, root } = this;
    if (world.carry.held) world.putting.aside();
    if (!this.parts.length) this.split();
    const eye = world.doing.eye;
    const high = eyesOf(world.who);
    const feet = spot(0, [-0.03, 0.3]);
    const clear = new THREE.Vector3(eye.x, root.position.y, eye.z);
    this.seat = {
      id: ITEM,
      eye: root.localToWorld(spot(0, [EYE, 0.3 + high])),
      way: new THREE.Vector3(0, 0, 1).applyQuaternion(root.quaternion),
      stand: clear,
      feet: root.localToWorld(feet),
      lying: false,
      stands: true,
      drives: true,
    };
    training.on = true;
    this.stride.start();
    this.foot = 0;
    this.goal = START + this.turn;
    void this.screen();
    world.sit(this.seat, () => {});
  }

  /** Cuts the moving parts out of the joined shapes of the room. A part is what hangs together, and where its middle lies says what it is. */
  private split() {
    const { world, root } = this;
    const kept = world.kept.get('family-room')!;
    const back = root.matrixWorld.clone().invert();
    const v = new THREE.Vector3();
    const n = new THREE.Matrix3();
    kept.group.add(root);
    root.updateMatrixWorld(true);
    const group = (kind: Part['kind'], side: number) => {
      const had = this.parts.find(p => p.kind === kind && p.side === side);
      if (had) return had;
      const one: Part = { group: new THREE.Group(), kind, side };
      root.add(one.group);
      this.parts.push(one);
      return one;
    };
    const what = (b: THREE.Box3): [Part['kind'], number] | null => {
      const c = b.getCenter(new THREE.Vector3());
      const x = Math.abs(c.x);
      const s = Math.sign(c.x);
      const y = -c.z;
      const z = c.y;
      if (z < 0.1 || x < 0.0625) return null;
      const rest = REST[s > 0 ? 1 : 0];
      const h = -Math.sin(rest.way) * (y - rest.a[0]) + Math.cos(rest.way) * (z - rest.a[1]);
      if (y < -0.35 && x > 0.18) return ['arm', s];
      if (y < -0.35) return null;
      if (x < 0.135 && far([y, z], AXLE) < 0.2) return ['crank', 0];
      return x > 0.135 && x < 0.2 && z < 0.5
        ? [Math.abs(h) > 0.014 && y < 0.2 && y > -0.3 ? 'plate' : 'track', s]
        : null;
    };
    for (const mesh of [...kept.meshes, ...kept.shades]) {
      const g = mesh.geometry;
      const index = g.index;
      if (!index || mesh.userData.role === 'blocker') continue;
      const ix = index.array;
      const m = back.clone().multiply(mesh.matrixWorld);
      const pos = g.getAttribute('position');
      const names = new Map<string, number>();
      const up: number[] = [];
      const boxes: THREE.Box3[] = [];
      const mine: number[] = [];
      const ids: number[] = [];
      const root_ = (i: number) => {
        while (up[i] !== i) i = up[i] = up[up[i]];
        return i;
      };
      const known = new Map<number, number>();
      const id = (i: number) => {
        let k = known.get(i);
        if (k !== undefined) return k;
        v.fromBufferAttribute(pos as THREE.BufferAttribute, i).applyMatrix4(m);
        if (Math.abs(v.x) > 0.262 || v.y < 0.004 || v.y > 1.62 || Math.abs(v.z) > 0.68) k = -1;
        else {
          const key = `${Math.round(v.x * 5e3)},${Math.round(v.y * 5e3)},${Math.round(v.z * 5e3)}`;
          k = names.get(key);
          if (k === undefined) {
            k = up.length;
            names.set(key, k);
            up.push(k);
            boxes.push(new THREE.Box3(v.clone(), v.clone()));
          }
        }
        known.set(i, k);
        return k;
      };
      for (let i = 0; i < ix.length; i += 3) {
        const a = id(ix[i]);
        if (a < 0) continue;
        const b = id(ix[i + 1]);
        const c = id(ix[i + 2]);
        if (b < 0 || c < 0) continue;
        mine.push(i);
        ids.push(a);
        up[root_(b)] = root_(a);
        up[root_(c)] = root_(a);
      }
      if (!mine.length) continue;
      boxes.forEach((b, i) => {
        const r = root_(i);
        if (r !== i) boxes[r].union(b);
      });
      const sorted = new Map<Part, number[]>();
      const taken = new Set<number>();
      mine.forEach((i, k) => {
        const w = what(boxes[root_(ids[k])]);
        if (!w) return;
        taken.add(i);
        const p = group(...w);
        let l = sorted.get(p);
        if (!l) sorted.set(p, (l = []));
        l.push(ix[i], ix[i + 1], ix[i + 2]);
      });
      if (!taken.size) continue;
      const rest: number[] = [];
      for (let i = 0; i < ix.length; i += 3) if (!taken.has(i)) rest.push(ix[i], ix[i + 1], ix[i + 2]);
      this.cut.push({
        mesh,
        whole: index,
        rest: new THREE.BufferAttribute(new (ix.constructor as any)(rest.length ? rest : [0, 0, 0]), 1),
      });
      if (kept.shades.includes(mesh)) continue;
      for (const [part, list] of sorted) {
        const r = REST[part.side > 0 ? 1 : 0];
        const mid =
          part.kind === 'crank'
            ? spot(0, AXLE)
            : part.kind === 'arm'
              ? spot(0, PIVOT)
              : part.kind === 'track'
                ? spot(0, r.a)
                : spot(0, along(r));
        const flat = part.kind === 'track' || part.kind === 'plate' ? -r.way : 0;
        const to = new THREE.Matrix4()
          .makeRotationX(flat)
          .multiply(new THREE.Matrix4().makeTranslation(-mid.x, -mid.y, -mid.z))
          .multiply(m);
        n.getNormalMatrix(to);
        const seen = new Map<number, number>();
        const index2 = list.map(q => {
          let k = seen.get(q);
          if (k === undefined) seen.set(q, (k = seen.size));
          return k;
        });
        const small = new THREE.BufferGeometry();
        for (const [name, a] of Object.entries(g.attributes) as [string, THREE.BufferAttribute][]) {
          const size = a.itemSize;
          const data = new Float32Array(seen.size * size);
          let k = 0;
          for (const q of seen.keys()) {
            if (name === 'position' || name === 'normal') {
              v.fromBufferAttribute(a, q);
              if (name === 'position') v.applyMatrix4(to);
              else v.applyMatrix3(n).normalize();
              v.toArray(data, k);
            } else for (let c = 0; c < size; c++) data[k + c] = a.getComponent(q, c);
            k += size;
          }
          small.setAttribute(name, new THREE.BufferAttribute(data, size));
        }
        small.setIndex(
          seen.size > 65535 ? new THREE.Uint32BufferAttribute(index2, 1) : new THREE.Uint16BufferAttribute(index2, 1),
        );
        small.computeBoundingBox();
        small.computeBoundingSphere();
        const one = new THREE.Mesh(small, mesh.material);
        one.name = `elliptical-${part.kind}`;
        one.userData = {
          ...mesh.userData,
          name: one.name,
          lively: true,
          spot: undefined,
          spans: undefined,
          cuts: undefined,
        };
        one.castShadow = one.receiveShadow = true;
        one.renderOrder = mesh.renderOrder;
        one.visible = false;
        part.group.add(one);
        one.updateMatrixWorld(true);
        world.view.include('family-room', one);
        if (one.userData.spot) one.userData.spot.pad = 0.35;
      }
    }
    this.place();
  }
  private apart(on: boolean) {
    if (on === this.out) return;
    this.out = on;
    for (const { mesh, whole, rest } of this.cut) {
      mesh.geometry.setIndex(on ? rest : whole);
      moved(mesh);
    }
    for (const p of this.parts) for (const m of p.group.children) m.visible = on;
    this.world.sky.shadows.touch();
    reshape();
  }
  private sides(): Pose[] {
    const e = this.k * this.k * (3 - 2 * this.k);
    return [-1, 1].map((s, i) => pose(s, this.turn, THREE.MathUtils.lerp(REST[i].long, TRACK, e)));
  }
  private place() {
    const now = this.sides();
    for (const { group: g, kind, side } of this.parts) {
      const p = now[side > 0 ? 1 : 0];
      const r = REST[side > 0 ? 1 : 0];
      if (kind === 'crank') {
        g.position.copy(spot(0, AXLE));
        g.rotation.x = this.turn;
      } else if (kind === 'arm') {
        g.position.copy(spot(0, PIVOT));
        g.rotation.x = p.hang - r.hang;
      } else if (kind === 'track') {
        g.position.copy(spot(0, p.a));
        g.rotation.x = p.way;
        g.scale.z = p.long / r.long;
      } else {
        g.position.copy(spot(0, along(p)));
        g.rotation.x = p.way;
      }
    }
    this.root.updateMatrixWorld(true);
    return now;
  }

  tick(dt: number, eye: { x: number; y: number; z: number }) {
    if (!this.here) return;
    const { world, seat, stride } = this;
    const on = !!seat && world.perch() === seat;
    if (seat && !on) {
      this.seat = null;
      training.on = training.now = false;
      training.note = '';
    }
    const other = world.taken(ITEM);
    const goes = on || other;
    if (goes && !this.parts.length && world.kept.has('family-room')) this.split();
    if (!this.parts.length || (!goes && !this.out)) return;
    this.apart(true);
    const calm = world.calm;
    if (goes) {
      this.k = Math.min(1, this.k + dt / SETTLE);
      if (on) this.work(dt);
      else this.turn -= dt * PACE * (calm ? 0.6 : 1) * 2 * Math.PI * this.k;
    } else {
      // It runs on to where it always stands, slower and slower.
      this.k = Math.max(0, this.k - dt / SETTLE);
      const left = ((this.turn % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
      this.turn = left < 0.02 ? 0 : left - Math.min(left, dt * Math.max(0.5, left * 2.6));
      if (!this.turn && !this.k) {
        this.place();
        this.apart(false);
        this.show([]);
        world.sounds.hold(ITEM, 'whirr', this.root.position, false);
        return;
      }
    }
    const now = this.place();
    world.sky.shadows.touch();
    const at = this.root.position;
    const near = Math.hypot(eye.x - at.x, eye.z - at.z) < 9;
    const pace = on ? stride.speed : PACE;
    const runs = goes && near && pace > 0.04;
    world.sounds.hold(ITEM, 'whirr', at, runs);
    if (runs)
      world.sounds.tune(ITEM, at, 0.75 + 0.7 * pace + 0.12 * Math.sin(this.turn * 2), Math.min(0.95, 0.3 + pace * 0.8));
    const beat = Math.floor(this.turn / Math.PI);
    if (beat !== this.beat) {
      this.beat = beat;
      if (goes && near) world.sounds.play('swish', at, 0.62 + 0.06 * Math.random(), 0.7);
    }
    if (on) {
      const feet = now.map(p => along(p)[1]);
      const up = Math.max(...feet) - along(REST[1])[1];
      seat.eye.copy(
        this.root.localToWorld(
          spot(calm ? 0 : 0.012 * Math.sin(this.turn), [
            EYE,
            0.3 + eyesOf(world.who) + (calm ? 0 : 0.35 * up - 0.02 + stride.struggle * 0.006 * Math.sin(this.rattle)),
          ]),
        ),
      );
    }
    this.show(on ? now : []);
    if (on) world.carry.glow(this.root.localToWorld(spot(0, [-0.4, 1.4])), dt);
  }
  /** One picture of the visitor's work: steps in turn drive the wheel, and the pedals follow the feet. */
  private work(dt: number) {
    const { stride } = this;
    const x = this.world.striding();
    const side = Math.abs(x) > 0.3 ? Math.sign(x) : 0;
    if (side && side !== this.foot && stride.step(side)) this.goal = (-side * Math.PI) / 2;
    if (side || !x) this.foot = side;
    if (stride.tick(dt)) training.passed?.(stride.quarters, stride.mile);
    const go = stride.speed * 2 * Math.PI;
    const off = Math.atan2(Math.sin(this.goal - START - this.turn), Math.cos(this.goal - START - this.turn));
    const pull = THREE.MathUtils.clamp(-off * 0.6, -0.35, 0.35);
    this.goal -= go * dt;
    this.turn -= go * dt * this.k * (1 + pull) * (1 - stride.struggle * 0.35 * (0.5 + 0.5 * Math.sin(this.rattle))); // the wheel gives a little, so that a foot is at the top when its key is pressed
    this.rattle += dt * 38;
    training.now = stride.speed > 0.15;
    const { mph, miles, time } = stride;
    training.note = [
      stride.say || training.cheer || (time < 6 ? 'Step in turn with <kbd>A</kbd><kbd>D</kbd>' : ''),
      `${mph.toFixed(1)} mph, ${miles.toFixed(2)} miles`,
    ]
      .filter(Boolean)
      .join(' &nbsp; ');
    this.draw(
      mph.toFixed(1),
      miles.toFixed(2),
      `${Math.floor(time / 60)}:${String(Math.floor(time) % 60).padStart(2, '0')}`,
    );
  }
  /** Lights up the display. */
  private async screen() {
    if (this.canvas) return;
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 268;
    c.getContext('2d', { willReadFrequently: true });
    const t = (this.canvas = new THREE.CanvasTexture(c));
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    this.draw('0.0', '0.00', '0:00');
    const { world, root } = this;
    const m = (await world.materials.get('screen-lcd-gray', {
      atlas: null,
      room: world.rooms.get('family-room')!,
      own: ITEM,
    })) as any;
    m.colorNode = texture(t, uv()).rgb;
    m.polygonOffset = true;
    m.polygonOffsetFactor = m.polygonOffsetUnits = -4;
    const f = new THREE.Mesh(new THREE.PlaneGeometry(...(LCD as [number, number])), m);
    const z = WAY;
    const x = new THREE.Vector3(-1, 0, 0);
    const y = new THREE.Vector3().crossVectors(z, x);
    f.name = 'elliptical-display';
    f.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
    f.position.copy(FACE_AT).addScaledVector(y, -0.025);
    f.userData.lively = true;
    root.add(f);
    f.updateMatrixWorld(true);
    reshape();
  }
  private draw(mph: string, miles: string, time: string) {
    const key = `${mph} ${miles} ${time}`;
    const t = this.canvas;
    if (!t || key === this.shown) return;
    this.shown = key;
    const g = (t.image as HTMLCanvasElement).getContext('2d')!;
    g.fillStyle = '#9aa58f';
    g.fillRect(0, 0, 512, 268);
    g.fillStyle = '#1b211b';
    g.textBaseline = 'alphabetic';
    const put = (text: string, unit: string, x: number, y: number, size: number, end: number) => {
      g.textAlign = 'right';
      g.font = `700 ${size}px "Courier New", monospace`;
      g.fillText(text, x, y);
      g.textAlign = 'left';
      g.font = '700 38px Arial, sans-serif';
      g.fillText(unit, x + 12, y, end);
    };
    put(mph, 'MPH', 330, 132, 160, 150);
    put(miles, 'MI', 200, 240, 84, 60);
    put(time, '', 490, 240, 84, 10);
    t.needsUpdate = true;
  }
  /** Where feet and hands of whoever trains are, in the world: ankles left and right, then wrists. */
  private limbs() {
    const now = this.sides();
    const at = (side: number, foot: boolean) => {
      const p = now[side > 0 ? 1 : 0];
      if (foot) {
        const [y, z] = along(p);
        return this.root.localToWorld(spot(side * 0.168, [y + 0.05, z + 0.115]));
      }
      return this.root.localToWorld(
        spot(side * (GRIP[0] + 0.022), [GRIP[1], GRIP[2]])
          .sub(spot(0, PIVOT))
          .applyAxisAngle(X, p.hang - REST[side > 0 ? 1 : 0].hang)
          .add(spot(0, PIVOT))
          .add(spot(0, [0.07, -0.03])),
      );
    };
    return this.out ? [at(1, true), at(-1, true), at(1, false), at(-1, false)] : null;
  }
  /** The top of both foot plates, for the left and the right foot. The ribs on it are 3 cm above the middle of the bar. */
  private plates() {
    const now = this.sides();
    return [1, -1].map(side => {
      const p = now[side > 0 ? 1 : 0];
      const [y, z] = along(p);
      return {
        at: this.root.localToWorld(spot(side * 0.158, [y - Math.sin(p.way) * RIBS, z + Math.cos(p.way) * RIBS])),
        tilt: p.way,
      };
    });
  }
  /** The visitor's own hands on the two moving grips. */
  private show(now: Pose[]) {
    if (now.length && !this.hands.length) {
      this.hands = carryLeft(this.world.carry.copy('foam'));
      for (const h of this.hands) {
        this.world.scene.add(h);
        this.world.arms.watch(h);
      }
      reshape();
    }
    this.hands.forEach((h, i) => {
      const on = !!now.length && !(i && this.world.carry.held);
      if (h.visible !== on) {
        h.visible = on;
        reshape();
      }
    });
    if (!now.length || !this.hands.length) return;
    now.forEach((p, i) => {
      const h = this.hands[1 - i];
      this.grasp(p, i, h.position);
      h.quaternion.copy(TURN);
      h.updateMatrixWorld(true);
    });
  }
  /** Where a hand holds a moving grip, in the world. Its turn goes into TURN. i: 0 for -X of the machine, which is the right hand of whoever stands on it. */
  private grasp(p: Pose, i: number, at: THREE.Vector3) {
    const side = i ? 1 : -1;
    const turn = p.hang - REST[i].hang;
    TURN.copy(this.root.quaternion)
      .multiply(FACE)
      .multiply(Q.setFromAxisAngle(X, -turn + 0.45))
      .multiply(Q.setFromAxisAngle(UP, -side * IN))
      .multiply(side > 0 ? THUMB_LEFT : THUMB);
    return at.copy(
      this.root.localToWorld(
        spot(side * GRIP[0], [GRIP[1], GRIP[2]])
          .sub(spot(0, PIVOT))
          .applyAxisAngle(X, turn)
          .add(spot(0, PIVOT)),
      ),
    );
  }
}
/** From the machine, whose front is at +Z, to the visitor, who looks to -Z. */
const TURN = new THREE.Quaternion();
const FACE = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
const Q = new THREE.Quaternion();
const THUMB = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -Math.PI / 2);
const THUMB_LEFT = THUMB.clone().invert();
const UP = new THREE.Vector3(0, 1, 0);
const IN = 0.95; // IN: how far the palms are turned toward each other
