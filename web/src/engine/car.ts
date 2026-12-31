// A small family car that comes by on the street every few minutes. It has no driver to be seen, and it stops for anybody on the road.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import type { Sounds } from './sound';
import { tsl } from './tsl';
const { cameraPosition, cameraWorldMatrix, float, positionLocal, smoothstep, uniform, uv, varying, vec3, vec4 } = tsl;

const FIRST = [60, 140];
const WAIT = [150, 330];
const END = 124;
const PACE = 9.4;
const RADIUS = 0.318; // seconds, how far the street goes to both sides, meters a second, and the wheels
export const MID = -20.1,
  LANES = [-18.4, -21.8],
  WIDE = 3.5; // the road in house coordinates: its middle, the lane that leads left and the one that leads right, and half its width
const HEAD = [0.7, 0.66, 2.0];
const TAIL = [0.72, 0.83, -1.98];
const between = ([a, b]: number[]) => a + Math.random() * (b - a);
const soft = (k: number, a: number, b: number) => THREE.MathUtils.smoothstep(k, a, b);
/** How far the street has turned away from a straight line. It bends at both ends, see assets/street-road/build.py. */
export const bend = (x: number) => 0.0065 * Math.max(0, x - 50) ** 2 - 0.0065 * Math.max(0, -45 - x) ** 2;

export interface Street {
  scene: THREE.Scene;
  objects: ReadonlyMap<string, THREE.Object3D>;
  sounds: Sounds;
  /** The height of the road, or null. */
  ground(x: number, y: number): number | null;
  moved(): void;
}

export class Car {
  readonly root = new THREE.Group();
  /** On its way. */
  here = false;
  speed = 0;
  private left = between(FIRST);
  private x = 0;
  private way = -1;
  private roll = 0;
  private lean = 0;
  private wheels: { object: THREE.Object3D; rest: THREE.Quaternion }[] = [];
  private meshes: THREE.Mesh[] = [];
  private high = new Map<number, number>();
  private night = uniform(0);
  private brake = uniform(0);
  private lights: THREE.Mesh[] = [];
  constructor(private street: Street) {
    const { scene, objects } = street;
    const parts = [...objects]
      .filter(([n]) => n.startsWith('passing-car/'))
      .map(([, o]) => o)
      .filter((o, _, all) => !all.includes(o.parent!));
    const body = objects.get('passing-car/car-body');
    if (!body) return;
    // The parts stand where the layout parks the car. The group starts there, too, so that every part keeps its place in it.
    const wheels = parts.filter(o => /wheel/.test(o.userData.name ?? o.name));
    const at = wheels
      .reduce((s, o) => s.add(o.getWorldPosition(new THREE.Vector3())), new THREE.Vector3())
      .divideScalar(wheels.length || 1);
    const front = wheels
      .filter(o => /front/.test(o.userData.name ?? o.name))
      .reduce((s, o) => s.add(o.getWorldPosition(new THREE.Vector3())), new THREE.Vector3())
      .divideScalar(2)
      .sub(at);
    this.root.name = 'passing-car';
    this.root.position.set(at.x, at.y - RADIUS, at.z);
    this.root.rotation.y = Math.atan2(front.x, front.z);
    scene.add(this.root);
    this.root.updateMatrixWorld(true);
    for (const o of parts) this.root.attach(o);
    this.wheels = wheels.map(object => ({ object, rest: object.quaternion.clone() }));
    this.root.traverse(o => {
      if ((o as THREE.Mesh).isMesh) {
        const m = o as THREE.Mesh;
        this.meshes.push(m);
        delete m.userData.spot;
        m.userData.lively = true;
        m.castShadow = m.receiveShadow = true;
      }
    });
    this.shine();
    this.show(false);
  }
  get at() {
    return this.root.position;
  }
  /** Whether it is in the lane beside the house. */
  get close() {
    return this.here && this.way < 0;
  }
  private show(on: boolean) {
    this.here = on;
    for (const m of [...this.meshes, ...this.lights]) m.visible = on;
  }

  private shine() {
    shine(
      (m, name) => this.keep(m, name),
      {
        shade: [2.3, 4.9, 0],
        front: 2,
        heads: [
          [-HEAD[0], HEAD[1], HEAD[2]],
          [HEAD[0], HEAD[1], HEAD[2]],
        ],
        tails: [
          [-TAIL[0], TAIL[1], TAIL[2]],
          [TAIL[0], TAIL[1], TAIL[2]],
        ],
      },
      this.night,
      this.brake,
    );
  }
  private keep(m: THREE.Mesh, name: string) {
    m.name = name;
    m.layers.set(NEAR_LAYER);
    m.castShadow = m.receiveShadow = false;
    m.userData.lively = true;
    m.renderOrder = 2;
    this.lights.push(m);
    this.root.add(m);
  }

  private height(x: number, lane: number) {
    const k = Math.round(x / 4) * 1000 + lane;
    let h = this.high.get(k);
    if (h === undefined) {
      const X = Math.round(x / 4) * 4;
      const t = (LANES[lane] - MID) / WIDE;
      h = this.street.ground(X, LANES[lane] + bend(X)) ?? -0.965 + 0.075 * (1 - t * t);
      this.high.set(k, h);
    }
    return h;
  }
  private smooth(x: number, lane: number) {
    const a = Math.floor(x / 4) * 4;
    const k = (x - a) / 4;
    return THREE.MathUtils.lerp(this.height(a, lane), this.height(a + 4, lane), k);
  }

  /** Lets it come now, unless somebody is on the road. */
  come(people: THREE.Vector3[], way = Math.random() < 0.5 ? -1 : 1) {
    if (!this.meshes.length || people.some(p => this.near(p) < WIDE + 0.8)) return false;
    this.way = way;
    this.x = -way * END;
    this.speed = PACE;
    this.lean = 0;
    this.show(true);
    this.place(0);
    return true;
  }
  /** How far somebody is from the middle of the road. */
  private near(p: THREE.Vector3) {
    return Math.abs(-p.z - MID - bend(p.x));
  }

  /** open: nothing speaks against it. people: everybody on foot, and the mower. dark: how much it is night, from 0 to 1. */
  tick(dt: number, open: boolean, dark: number, people: THREE.Vector3[]) {
    if (!this.here) {
      if (open && (this.left -= dt) < 0 && !this.come(people)) this.left = 20;
      return;
    }
    // The road ahead is free, or it rolls to a stop well before whoever stands there, and waits.
    let room = Infinity;
    for (const p of people) {
      const ahead = (p.x - this.x) * this.way;
      if (ahead > -2.5 && this.near(p) < WIDE + 0.4) room = Math.min(room, ahead - 6.5);
    }
    const goal = Math.min(PACE, Math.sqrt(Math.max(0, 2 * 2.6 * room)));
    const was = this.speed;
    this.speed = goal < was ? Math.max(goal, was - 7 * dt) : Math.min(goal, was + 1.7 * dt);
    const slows = (was - this.speed) / Math.max(dt, 1e-4);
    this.brake.value = THREE.MathUtils.damp(this.brake.value, slows > 0.4 || this.speed < 0.05 ? 1 : 0, 14, dt);
    this.lean = THREE.MathUtils.damp(this.lean, THREE.MathUtils.clamp(slows, -2, 5) * 0.004, 5, dt);
    this.night.value = dark;
    this.x += this.way * this.speed * dt;
    if (this.x * this.way > END) {
      this.away();
      return;
    }
    if (this.speed > 0.01) this.place(this.speed * dt);
    this.hum();
  }
  away() {
    if (!this.here) return;
    this.show(false);
    this.left = between(WAIT);
    this.street.sounds.hold('car', 'car', this.at, false);
    this.street.moved();
  }
  private place(step: number) {
    const { root, x, way } = this;
    const lane = way < 0 ? 0 : 1;
    const y = (q: number) => LANES[lane] + bend(q);
    const h = this.smooth(x - 1.3, lane);
    const k = this.smooth(x + 1.3, lane);
    const slope = (y(x + 1.3) - y(x - 1.3)) / 2.6;
    root.position.set(x, (h + k) / 2, -y(x));
    root.rotation.set(-Math.atan2((k - h) * way, 2.6) + this.lean, Math.atan2(way, -slope * way), 0, 'YXZ');
    this.roll = (this.roll + step / RADIUS) % (Math.PI * 2);
    for (const w of this.wheels) w.object.quaternion.setFromAxisAngle(X, this.roll).multiply(w.rest);
    root.updateMatrixWorld(true);
    this.street.moved();
  }
  /** Tires on asphalt and a quiet engine. It swells and fades with the distance by itself, and at both ends of the street it is not there yet or any more. */
  private hum() {
    const { sounds } = this.street;
    const { at } = this;
    sounds.hold('car', 'car', at, sounds.awake);
    sounds.tune(
      'car',
      at,
      0.62 + (0.4 * this.speed) / PACE,
      (0.14 + 0.86 * (this.speed / PACE) ** 1.5) * soft(END - Math.abs(this.x), 0, 30),
    );
  }
}
/** Lamps that glow for whoever they shine at. aimed: they shine to the front or the back, as their place says. Otherwise all around. */
export const halo =
  (keep: (m: THREE.Mesh, name: string) => void) =>
  (name: string, spots: number[][], color: number[], size: number, strong: any, aims = true) => {
    const at: number[] = [];
    const corner: number[] = [];
    const index: number[] = [];
    for (const [i, [x, y, z]] of spots.entries()) {
      for (const [u, v] of [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, 1],
      ]) {
        at.push(x, y, z);
        corner.push(u, v);
      }
      const k = i * 4;
      index.push(k, k + 1, k + 2, k, k + 2, k + 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(corner, 2));
    g.setIndex(index);
    g.computeBoundingSphere();
    g.boundingSphere!.radius += size;
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      fog: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    });
    const local = (v: any) => tsl.modelWorldMatrixInverse.mul(vec4(v, 0)).xyz;
    m.name = name;
    m.positionNode = positionLocal
      .add(local(cameraWorldMatrix.element(0).xyz).mul(uv().x.mul(size)))
      .add(local(cameraWorldMatrix.element(1).xyz).mul(uv().y.mul(size))) as any;
    const seen = varying(
      tsl.modelWorldMatrixInverse
        .mul(vec4(cameraPosition, 1))
        .xyz.sub(positionLocal)
        .normalize()
        .z.mul(Math.sign(spots[0][2])),
    );
    const aimed = aims ? smoothstep(-0.15, 0.95, seen).mul(0.97).add(0.03) : float(1); // a lamp is bright for whoever it shines at, and dull from the side
    const r = varying(uv()).length();
    const rim = float(1).sub(r.mul(r)).max(0);
    m.outputNode = vec4(
      vec3(color[0], color[1], color[2])
        .mul(
          rim
            .pow(5)
            .mul(0.12)
            .add(smoothstep(0.26, 0.04, r)),
        )
        .mul(strong)
        .mul(aimed),
      1,
    );
    const mesh = new THREE.Mesh(g, m);
    keep(mesh, name);
    return mesh;
  };
/** The dark patch under something that drives, and what its lamps throw at night. shade: how wide and long, and where its middle is. front: where the light on the road begins. Everything counts from its middle, with its front to +z. */
export function shine(
  keep: (m: THREE.Mesh, name: string) => void,
  about: { shade: number[]; front: number; heads: number[][]; tails: number[][] },
  night: any,
  brake: any,
) {
  const flat = (name: string, w: number, l: number, z: number, color: any, dark: boolean) => {
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      fog: false,
      blending: dark ? THREE.NormalBlending : THREE.AdditiveBlending,
    });
    m.name = name;
    m.polygonOffset = true;
    m.polygonOffsetFactor = m.polygonOffsetUnits = -4;
    m.outputNode = color;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, l).rotateX(-Math.PI / 2).translate(0, 0.012, z), m);
    keep(mesh, name);
    return mesh;
  };
  const p = uv().mul(2).sub(1);
  const edge = (a: any, k: number) => smoothstep(1, k, a.abs());
  flat(
    'car-shade',
    about.shade[0],
    about.shade[1],
    about.shade[2],
    vec4(0, 0, 0, edge(p.x, 0.55).mul(edge(p.y, 0.72)).mul(0.52)),
    true,
  );
  // On the road ahead: two cones that run into each other and fade away with distance. In a plane turned like this, the top of the picture is behind.
  const far = uv().y.oneMinus();
  const side = uv().x.sub(0.5).mul(7);
  const cone = (s: number) => {
    const w = far.mul(1.5).add(0.5);
    const q = side.sub(s).div(w);
    return q.mul(q).negate().exp().div(w);
  };
  flat(
    'car-beam',
    7,
    15,
    about.front + 7.5,
    vec4(
      vec3(1, 0.93, 0.8)
        .mul(cone(-0.62).add(cone(0.62)))
        .mul(smoothstep(0, 0.1, far))
        .mul(far.oneMinus().pow(1.6))
        .mul(night)
        .mul(0.00042),
      1,
    ),
    false,
  );
  const glow = halo(keep);
  glow('car-headlights', about.heads, [1, 0.92, 0.78], 0.34, night.mul(0.03));
  glow(
    'car-taillights',
    about.tails,
    [1, 0.035, 0.012],
    0.2,
    night.mul(0.006).add(brake.mul(night.mul(-0.58).add(0.6))),
  );
}
const X = new THREE.Vector3(1, 0, 0);
