// What somebody leaves behind who has not washed for longer still: footprints on the floors, a faint green smell, and a few flies. All of it, for everybody together, is two small meshes, and neither
// of them is drawn while everybody is clean.
import * as THREE from 'three/webgpu';
import { WOES } from '../needs';
import type { Sounds } from './sound';
import { tsl } from './tsl';
const { attribute, cameraPosition, cameraWorldMatrix, float, max, mix, smoothstep, varying, vec3, vec4 } = tsl;

/** Somebody who may be icky. step: 0 to 3. way: where the body points, as a yaw. walks: on their own feet. */
export interface Icky {
  who: number | string;
  step: number;
  feet: THREE.Vector3;
  way: number;
  eye: number;
  tall: number;
  walks: boolean;
  soles: { side: string; down: boolean; x: number; y: number; z: number }[];
}
interface Print {
  t: number;
  dark: number;
}
interface Puff {
  t: number;
  at: THREE.Vector3;
  size: number;
  side: number;
}
interface Trace {
  down: boolean[];
  last: THREE.Vector3;
  since: number;
  flies: { at: THREE.Vector3; go: THREE.Vector3; phase: number }[];
}

const PRINTS = 90;
const PUFFS = 48;
const FLIES = 16;
const EACH = 4;
const GAP = 0.45;
const STILL = 1.3; // how many there can be, how many flies circle one person, and after how many meters or seconds the next puff comes
const GREEN = [0.34, 0.52, 0.1];
const WISP = 0.1;
const FLY = 0.011; // the color of the smell, how much of it can be seen at most, and how large a fly is, in meters
const v = new THREE.Vector3();
const CORNERS = [
  [-1, -1],
  [1, -1],
  [1, 1],
  [-1, 1],
];

/** Many small squares in one mesh. */
function squares(n: number) {
  const g = new THREE.BufferGeometry();
  const index: number[] = [];
  const corner = new Float32Array(n * 8);
  const make = (size: number) =>
    new THREE.BufferAttribute(new Float32Array(n * 4 * size), size).setUsage(THREE.DynamicDrawUsage);
  for (let i = 0; i < n; i++) {
    const k = i * 4;
    index.push(k, k + 1, k + 2, k, k + 2, k + 3);
    CORNERS.forEach(([x, y], j) => corner.set([x, y], (k + j) * 2));
  }
  const position = make(3);
  const look = make(3);
  g.setAttribute('position', position);
  g.setAttribute('look', look);
  g.setAttribute('corner', new THREE.BufferAttribute(corner, 2));
  g.setIndex(index);
  return { g, position, look };
}

export class Stink {
  private prints = squares(PRINTS);
  private air = squares(PUFFS + FLIES);
  private floor: THREE.Mesh;
  private cloud: THREE.Mesh;
  private marks: Print[] = Array.from({ length: PRINTS }, () => ({ t: Infinity, dark: 0 }));
  private puffs: Puff[] = Array.from({ length: PUFFS }, () => ({
    t: Infinity,
    at: new THREE.Vector3(),
    size: 1,
    side: 0,
  }));
  private next = 0;
  private nextPuff = 0;
  private known = new Map<number | string, Trace>();
  private buzzes = new Set<string>();
  private time = 0;
  private faded = 0;
  /** light: so bright that a color looks the same by day and by night, see Outline in landing.ts. indoors: whether a place is under a roof. */
  constructor(
    scene: THREE.Object3D,
    light: any,
    private sounds: Sounds,
    private indoors: (p: THREE.Vector3) => boolean,
    private calm: () => boolean,
  ) {
    const at = varying(attribute('corner', 'vec2'));
    const look = varying(attribute('look', 'vec3'));
    const m: any = new THREE.NodeMaterial();
    m.name = 'footprints';
    m.transparent = true;
    m.depthWrite = false;
    m.polygonOffset = true;
    m.polygonOffsetFactor = m.polygonOffsetUnits = -4;
    m.side = THREE.DoubleSide;
    // A sole with a narrow middle, and a heel. The inner side is a little straighter, so left and right differ
    const x = at.x.mul(look.y);
    const oval = (cx: number, cy: number, w: number, h: number) => {
      const a = x.sub(cx).div(w);
      const b = at.y.sub(cy).div(h);
      return a.mul(a).add(b.mul(b));
    };
    const shape = max(
      smoothstep(1, 0.78, oval(0.04, 0.34, 0.82, 0.6)),
      max(smoothstep(1, 0.75, oval(0.1, -0.64, 0.6, 0.33)), smoothstep(1, 0.7, oval(0.24, -0.2, 0.42, 0.5))),
    );
    const ribs = smoothstep(-0.2, 0.35, tsl.sin(at.y.mul(33)))
      .mul(0.45)
      .add(0.55);
    m.fragmentNode = vec4(0, 0, 0, shape.mul(ribs).mul(look.x));
    this.floor = this.add(scene, this.prints.g, m, 'footprints', 1);
    // look: how large, how much of it can be seen, and whether it is a fly
    const c = attribute('position', 'vec3');
    const own = attribute('look', 'vec3');
    const q = attribute('corner', 'vec2');
    const k: any = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      fog: false,
    });
    k.name = 'smell';
    k.positionNode = c
      .add(cameraWorldMatrix.element(0).xyz.mul(q.x.mul(own.x)))
      .add(cameraWorldMatrix.element(1).xyz.mul(q.y.mul(own.x)));
    const r = at.length();
    const soft = float(1).sub(r.mul(r)).max(0);
    const far = varying(c.sub(cameraPosition).length());
    const body = smoothstep(1, 0.55, at.mul(vec3(1.5, 2.2, 0).xy).length());
    const wings = smoothstep(
      1,
      0.6,
      at
        .sub(vec3(0, 0.45, 0).xy)
        .mul(vec3(1, 2, 0).xy)
        .length(),
    ).mul(0.4);
    k.colorNode = mix(vec3(...GREEN), vec3(0.012), look.z).mul(light);
    k.opacityNode = mix(
      soft.mul(soft).mul(smoothstep(0.7, 1.5, far)),
      max(body, wings).mul(smoothstep(0.3, 0.6, far)),
      look.z,
    ).mul(look.y);
    this.cloud = this.add(scene, this.air.g, k, 'smell', 4);
  }
  private add(scene: THREE.Object3D, g: THREE.BufferGeometry, m: THREE.Material, name: string, order: number) {
    const o = new THREE.Mesh(g, m);
    o.name = name;
    o.frustumCulled = o.castShadow = o.receiveShadow = o.visible = false;
    o.renderOrder = order;
    o.userData.lively = true;
    o.userData.role = 'shade';
    scene.add(o);
    return o;
  }
  /** For the rehearsal and for tests: what can be seen of it now. */
  get counts() {
    return {
      prints: this.marks.filter(m => m.t < WOES.clean.print).length,
      puffs: this.puffs.filter(p => p.t < WOES.clean.trail).length,
      flies: [...this.known.values()].reduce((n, k) => n + k.flies.length, 0),
    };
  }

  private step(p: Icky, s: Icky['soles'][number]) {
    v.set(s.x, p.feet.y + 1, s.z);
    if (!this.indoors(v)) return;
    const i = this.next++ % PRINTS;
    const long = (0.137 * p.tall) / 1.72;
    const wide = long * 0.38;
    const sin = Math.sin(p.way);
    const cos = Math.cos(p.way);
    const { position } = this.prints;
    this.marks[i] = { t: 0, dark: p.step > 2 ? 0.36 : 0.27 };
    CORNERS.forEach(([x, y], j) =>
      position.setXYZ(
        i * 4 + j,
        s.x + cos * x * wide - sin * y * long,
        p.feet.y + 0.006,
        s.z - sin * x * wide - cos * y * long,
      ),
    );
    position.needsUpdate = true;
    for (let j = 0; j < 4; j++) this.prints.look.setXYZ(i * 4 + j, 0, s.side === 'l' ? 1 : -1, 0);
    this.faded = 1;
  }

  tick(dt: number, all: Iterable<Icky>, ear: THREE.Vector3) {
    const { known, air } = this;
    const calm = this.calm();
    const here = new Set<number | string>();
    const buzz = new Set<string>();
    this.time += dt;
    let fly = 0;
    for (const p of all) {
      if (p.step < 2) continue;
      here.add(p.who);
      let k = known.get(p.who);
      if (!k) known.set(p.who, (k = { down: p.soles.map(s => s.down), last: p.feet.clone(), since: 0, flies: [] }));
      if (p.walks)
        p.soles.forEach((s, i) => {
          if (s.down && !k.down[i] && p.feet.distanceToSquared(k.last) < 1) this.step(p, s);
          k.down[i] = s.down;
        });
      k.since += dt;
      const gone = Math.hypot(p.feet.x - k.last.x, p.feet.z - k.last.z);
      if (gone > GAP || k.since > STILL) {
        const w = p.way + (Math.random() - 0.5) * 3.4;
        const r = 0.34 + 0.14 * Math.random();
        this.puffs[this.nextPuff++ % PUFFS] = {
          t: 0,
          at: new THREE.Vector3(
            p.feet.x + Math.sin(w) * r,
            p.feet.y + p.eye * (0.35 + 0.5 * Math.random()),
            p.feet.z + Math.cos(w) * r,
          ),
          size: 0.75 + Math.random() * 0.5,
          side: Math.random() * 6.3,
        };
        k.last.copy(p.feet);
        k.since = 0;
      }
      if (p.step < 3 || calm) {
        k.flies = [];
        continue;
      }
      if (!k.flies.length)
        k.flies = Array.from({ length: EACH }, (_, i) => ({
          at: p.feet.clone().add(v.set(Math.cos(i * 1.6), p.eye + 0.3, Math.sin(i * 1.6))),
          go: new THREE.Vector3(),
          phase: Math.random() * 40,
        }));
      const head = v.copy(p.feet);
      head.y += p.eye + 0.02;
      k.flies.forEach((f, i) => {
        // each one circles the head in its own way and changes its mind all the time
        if (f.at.distanceToSquared(head) > 9) f.at.copy(head).x += 0.6;
        const t = this.time + f.phase;
        const w = t * (1.5 + 0.35 * i) * (i % 2 ? 1 : -1) + Math.sin(t * 2.3);
        const r = 0.38 + 0.13 * Math.sin(t * 1.7 + i);
        goal.set(
          head.x + Math.cos(w) * r + 0.05 * Math.sin(t * 11),
          head.y + 0.1 * Math.sin(t * 2.9 + i) + 0.04 * Math.sin(t * 13),
          head.z + Math.sin(w) * r + 0.05 * Math.cos(t * 9.7),
        );
        f.at.lerp(goal, 1 - Math.exp(-7 * dt));
        if (fly < FLIES) this.put(PUFFS + fly++, f.at, FLY, 0.92, 1);
      });
      if (head.distanceToSquared(ear) < 25) {
        const id = `flies ${p.who}`;
        buzz.add(id);
        this.sounds.hold(id, 'buzz', k.flies[0].at, true);
        this.sounds.tune(
          id,
          k.flies[0].at,
          0.94 + 0.1 * Math.sin(this.time * 1.9),
          0.75 + 0.25 * Math.sin(this.time * 1.3),
        );
      }
    }
    for (const w of known.keys()) if (!here.has(w)) known.delete(w);
    for (const id of this.buzzes) if (!buzz.has(id)) this.sounds.hold(id, 'buzz', null, false);
    this.buzzes = buzz;
    for (let i = fly; i < FLIES; i++) this.put(PUFFS + i, v.set(0, -99, 0), 0, 0, 1);
    let any = fly > 0;
    this.puffs.forEach((p, i) => {
      if (p.t < WOES.clean.trail) {
        p.t += dt;
        const k = Math.min(1, p.t / WOES.clean.trail);
        const up = calm ? 0 : p.t;
        goal.copy(p.at);
        goal.y += up * 0.07;
        goal.x += calm ? 0 : Math.sin(up * 1.6 + p.side) * 0.05;
        any = true;
        this.put(i, goal, (0.17 + 0.26 * k) * p.size, WISP * Math.min(1, k * 6) * (1 - k), 0);
      } else this.put(i, p.at, 0, 0, 0);
    });
    this.cloud.visible = any;
    if (any) air.position.needsUpdate = air.look.needsUpdate = true;
    // Footprints fade slowly, so ten looks a second are plenty
    let left = false;
    for (const m of this.marks)
      if (m.t < WOES.clean.print) {
        m.t += dt;
        left = true;
      }
    this.floor.visible = left;
    if (left && (this.faded += dt) > 0.1) {
      this.faded = 0;
      const { look } = this.prints;
      this.marks.forEach((m, i) => {
        const k = Math.min(1, m.t / WOES.clean.print);
        const a = m.t === Infinity ? 0 : m.dark * (1 - k * k);
        for (let j = 0; j < 4; j++) look.setX(i * 4 + j, a);
      });
      look.needsUpdate = true;
    }
  }
  private put(i: number, at: THREE.Vector3, size: number, much: number, fly: number) {
    const { position, look } = this.air;
    for (let j = i * 4; j < i * 4 + 4; j++) {
      position.setXYZ(j, at.x, at.y, at.z);
      look.setXYZ(j, size, much, fly);
    }
  }
}
const goal = new THREE.Vector3();
