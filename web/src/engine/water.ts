// Running water: faucets, tubs, and showers that run until they are turned off, and toilets that flush.
// Every bit of water falls like a real one: where it is depends only on when it left the spout, so a stream starts at the top, and its end falls away when it is turned off.
import * as THREE from 'three/webgpu';
import { toHouse, toThree } from './coords';
import type { Room } from './materials';
import { ReflectionProbe } from './reflections';
import type { SoundName, Sounds } from './sound';
import { tsl } from './tsl';
const {
  cameraPosition,
  clamp,
  cos,
  cross,
  dot,
  float,
  fract,
  hash,
  instanceIndex,
  length,
  normalLocal,
  normalView,
  normalWorld,
  positionGeometry,
  positionViewDirection,
  positionWorld,
  select,
  sin,
  smoothstep,
  step,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
} = tsl;

export interface Lever {
  object: string;
  type: string;
  axis: number[];
  travel: number;
}
export interface WaterConfig {
  id: string;
  say: string;
  room: string;
  kind: 'stream' | 'spray' | 'flush';
  at: number[];
  way: number[];
  radius: number;
  levers: Lever[];
  lid?: string;
  surface?: string;
  item: string;
  parts: string[];
  valve: string[];
  /** Pulled up, it sends the water of a tub to the shower. */
  knob?: Lever | null;
  chunk?: string;
}
export type Reach = (ray: THREE.Ray, far: number) => { point: THREE.Vector3; distance: number } | null;

const G = 9.81;
const NEVER = 1e6;
const turn = new THREE.Quaternion();
const clock = uniform(0); // seconds since the page opened, the same for all water

/** Moves handles. amount: from 0, off, to 1, on. */
export class Levers {
  private all: {
    object: THREE.Object3D;
    rest: THREE.Quaternion;
    at: THREE.Vector3;
    axis: THREE.Vector3;
    travel: number;
    slides: boolean;
  }[];
  private k = 0;
  constructor(levers: Lever[], find: (n: string) => THREE.Object3D) {
    this.all = levers.map(l => {
      const object = find(l.object);
      const slides = l.type === 'slide';
      return {
        object,
        rest: object.quaternion.clone(),
        at: object.position.clone(),
        axis: toThree(l.axis).normalize(),
        travel: slides ? l.travel : THREE.MathUtils.degToRad(l.travel),
        slides,
      };
    });
  }
  to(goal: number, dt: number) {
    if (this.k === goal) return;
    this.k += Math.sign(goal - this.k) * Math.min(Math.abs(goal - this.k), dt / 0.3);
    const e = this.k * this.k * (3 - 2 * this.k);
    for (const l of this.all) {
      if (l.slides)
        l.object.position
          .copy(l.axis)
          .multiplyScalar(l.travel * e)
          .applyQuaternion(l.rest)
          .add(l.at);
      else l.object.quaternion.copy(l.rest).multiply(turn.setFromAxisAngle(l.axis, l.travel * e));
      l.object.updateMatrixWorld(true);
    }
  }
}

/** Clear water: mostly what it reflects, and a little white where it breaks up. */
export function wet(room: Room, white: any, seen: any = float(1)) {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const facing = clamp(dot(normalView, positionViewDirection).abs(), 0, 1);
  const shine = float(0.03)
    .add(float(0.97).mul(float(1).sub(facing).pow(4)))
    .toVar();
  const all = clamp(shine.add(white), 0.001, 1).toVar();
  const light = room.volume.irradiance(toHouse(positionWorld), toHouse(normalWorld)).div(Math.PI);
  m.colorNode = room.probe
    .radiance(float(0.08), ReflectionProbe.way(float(0.08)))
    .rgb.mul(shine)
    .add(light.mul(white).mul(0.95))
    .div(all) as any;
  m.opacityNode = all.mul(seen) as any;
  return m;
}

/** One faucet, tub spout, or shower head. */
class Jet {
  readonly group = new THREE.Group();
  on = false;
  private start: any = uniform(NEVER);
  private stop: any = uniform(NEVER);
  private quietAt = 0;

  constructor(cfg: WaterConfig, room: Room, reach: Reach) {
    const from = toThree(cfg.at);
    const way = toThree(cfg.way).normalize();
    const spray = cfg.kind === 'spray';
    const speed = spray ? 3.4 : cfg.radius > 0.009 ? 1.0 : 0.85;
    const v = way.clone().multiplyScalar(speed);
    const at = (t: number) =>
      from
        .clone()
        .addScaledVector(v, t)
        .add(new THREE.Vector3(0, (-G * t * t) / 2, 0));
    // Follow the water down until it meets the basin.
    let T = 0;
    let land: THREE.Vector3 | null = null;
    const first = spray ? 0.03 : 0.02;
    for (let t = first; t < 1.2 && !land; t += 0.012) {
      const a = at(t);
      const d = at(t + 0.012).sub(a);
      const far = d.length();
      const hit = reach(new THREE.Ray(a, d.clone().normalize()), far);
      if (hit) {
        land = hit.point.clone();
        T = t + (0.012 * hit.distance) / far;
      }
    }
    if (!land) {
      T = Math.sqrt((2 * 0.9) / G);
      land = at(T);
    }
    const alive = (age: any) => {
      const born = clock.sub(age);
      return step(this.start, born).mul(step(born, this.stop));
    };
    if (spray) this.spray(room, from, way, speed, cfg.radius, T, land.y, alive);
    else this.stream(room, at, v, cfg.radius, T, alive);
    this.splash(
      room,
      land,
      spray ? 0.24 : cfg.radius * 1.4,
      spray ? 130 : cfg.radius > 0.009 ? 60 : 26,
      spray ? 0.55 : 0.5,
      T,
      alive,
    );
    if (!spray) this.ripples(room, land, cfg.radius > 0.009 ? 0.15 : 0.075, T);
    this.fall = T;
    this.group.visible = false;
    this.group.traverse(o => {
      o.frustumCulled = false;
      o.castShadow = o.receiveShadow = false;
      o.renderOrder = 3;
    });
  }
  private fall: number;

  set(on: boolean) {
    if (on === this.on) return;
    this.on = on;
    if (on) {
      this.start.value = clock.value;
      this.stop.value = NEVER;
      this.group.visible = true;
    } else {
      this.stop.value = clock.value;
      this.quietAt = clock.value + this.fall + 0.6;
    }
  }
  tick() {
    if (!this.on && this.group.visible && clock.value > this.quietAt) this.group.visible = false;
  }

  /** A stream gets thinner as it falls faster, because the same water passes everywhere. */
  private stream(
    room: Room,
    at: (t: number) => THREE.Vector3,
    v: THREE.Vector3,
    radius: number,
    T: number,
    alive: (age: any) => any,
  ) {
    const flat = radius > 0.014 ? 0.14 : 1;
    const side = new THREE.Vector3().crossVectors(v, new THREE.Vector3(0, 1, 0));
    if (side.lengthSq() < 1e-6) side.set(1, 0, 0);
    side.normalize(); // a wide spout pours a thin sheet
    const N = 30;
    const S = 12;
    const p: number[] = [];
    const n: number[] = [];
    const q: number[] = [];
    const index: number[] = [];
    const v0 = v.length();
    for (let i = 0; i <= N; i++) {
      const t = (T * i) / N;
      const c = at(t);
      const d = v.clone().add(new THREE.Vector3(0, -G * t, 0));
      const r = Math.max(radius * Math.sqrt(v0 / d.length()), radius * 0.45);
      d.normalize();
      const a = side;
      const b = new THREE.Vector3().crossVectors(d, a).normalize();
      for (let k = 0; k <= S; k++) {
        const w = (k / S) * Math.PI * 2;
        const out = a
          .clone()
          .multiplyScalar(Math.cos(w))
          .addScaledVector(b, Math.sin(w) * flat);
        p.push(...c.clone().addScaledVector(out, r).toArray());
        n.push(...out.normalize().toArray());
        q.push(k / S, t);
        if (i < N && k < S) {
          const j = i * (S + 1) + k;
          index.push(j, j + S + 1, j + 1, j + 1, j + S + 1, j + S + 2);
        }
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(q, 2));
    g.setIndex(index);
    const born = clock.sub(uv().y);
    const turnAt = uv().x.mul(Math.PI * 2);
    const bumps = sin(turnAt.mul(2).add(born.mul(41)))
      .mul(0.5)
      .add(sin(turnAt.mul(3).sub(born.mul(67)).add(1.7)).mul(0.35))
      .add(sin(born.mul(118)).mul(0.3));
    const late = smoothstep(0.02, T, uv().y);
    const threads = varying(
      smoothstep(
        0.25,
        1.0,
        sin(turnAt.mul(3).add(born.mul(23)))
          .mul(0.5)
          .add(0.5),
      ).mul(late),
    );
    const m = wet(room, float(0.1).add(threads.mul(0.22)), alive(uv().y));
    m.positionNode = positionGeometry.add(normalLocal.mul(bumps.mul(radius * 0.22).mul(late.mul(0.8).add(0.2)))) as any;
    this.group.add(new THREE.Mesh(g, m));
  }

  /** Drops fly on their own. Each is a short bright streak along its way, because the eye cannot follow it. */
  private drops(
    room: Room,
    count: number,
    path: (seed: any) => { age: any; from: any; v: any; born: any; until?: any },
    size: number,
    streak: number,
    white: number,
    alive: (age: any) => any,
  ) {
    const g = new THREE.PlaneGeometry(1, 1);
    const m = new THREE.InstancedMesh(g, undefined as any, count);
    const one = new THREE.Matrix4();
    for (let i = 0; i < count; i++) m.setMatrixAt(i, one);
    const seed = (k: number) => hash(instanceIndex.add(k * 7919));
    const { age, from, v, born, until } = path(seed);
    const now = v.add(vec3(0, age.mul(-G), 0));
    const at = from.add(v.mul(age)).add(vec3(0, age.mul(age).mul(-G / 2), 0));
    const way = now.normalize();
    const side = cross(way, cameraPosition.sub(at)).normalize();
    const shown = alive(born).mul(until ? step(age, until) : 1);
    const mat = wet(room, float(white).mul(smoothstep(0.5, 0.1, length(uv().sub(0.5)))), varying(shown));
    mat.positionNode = at
      .add(way.mul(positionGeometry.y.mul(streak).mul(length(now))))
      .add(side.mul(positionGeometry.x.mul(size).mul(seed(5).mul(0.8).add(0.6))))
      .mul(shown.mul(2).sub(1).max(0).add(shown.oneMinus().mul(-999))) as any;
    m.material = mat;
    this.group.add(m);
  }
  private spray(
    room: Room,
    from: THREE.Vector3,
    way: THREE.Vector3,
    speed: number,
    radius: number,
    T: number,
    floor: number,
    alive: (age: any) => any,
  ) {
    const a = new THREE.Vector3().crossVectors(way, new THREE.Vector3(0.3, 1, 0.2)).normalize();
    const b = new THREE.Vector3().crossVectors(way, a);
    const A = uniform(a);
    const B = uniform(b);
    const W = uniform(way);
    const F = uniform(from);
    this.drops(
      room,
      1100,
      seed => {
        const k = floor_(seed(1).mul(60));
        const w = k.mul(2.39996);
        const r = k.add(0.5).div(60).sqrt();
        const long = float(T * 1.25);
        const age = fract(clock.div(long).add(seed(2))).mul(long);
        const off = A.mul(cos(w).mul(r)).add(B.mul(sin(w).mul(r)));
        const v = W.add(off.mul(0.17)).mul(speed).mul(seed(3).mul(0.08).add(0.96));
        const y = F.y.add(v.y.mul(age)).sub(age.mul(age).mul(G / 2));
        return {
          age,
          from: F.add(off.mul(radius * 0.85)),
          v,
          born: age.add(select(y.lessThan(floor), float(NEVER * 2), float(0))),
        };
      },
      0.0016,
      0.011,
      0.55,
      alive,
    );
  }
  private splash(
    room: Room,
    land: THREE.Vector3,
    spread: number,
    count: number,
    speed: number,
    T: number,
    alive: (age: any) => any,
  ) {
    const L = uniform(land);
    this.drops(
      room,
      count,
      seed => {
        const long = seed(1).mul(0.08).add(0.09);
        const turns = clock.div(long).add(seed(2));
        const n = floor_(turns);
        const age = fract(turns).mul(long);
        const h = (k: number) => hash(instanceIndex.add(n.mul(131)).add(k * 977));
        const w = h(1).mul(Math.PI * 2);
        const r = h(2).sqrt().mul(spread);
        const out = vec3(cos(w), 0, sin(w));
        return {
          age,
          from: L.add(out.mul(r)).add(vec3(0, 0.002, 0)),
          v: out.mul(h(3).mul(speed * 0.8)).add(
            vec3(
              0,
              h(4)
                .mul(speed * 0.8)
                .add(speed * 0.35),
              0,
            ),
          ),
          born: age.add(T),
        };
      },
      0.0022,
      0.012,
      0.6,
      alive,
    );
  }
  /** Rings that run outward from where the stream lands. */
  private ripples(room: Room, land: THREE.Vector3, radius: number, T: number) {
    const g = new THREE.CircleGeometry(radius, 40).rotateX(-Math.PI / 2);
    const r = varying(length(positionGeometry.xz).div(radius));
    const flow = clamp(clock.sub(this.start).sub(T).mul(3), 0, 1).mul(
      clamp(
        this.stop
          .add(T + 0.35)
          .sub(clock)
          .mul(3),
        0,
        1,
      ),
    );
    const rings = sin(r.mul(34).sub(clock.mul(38)))
      .mul(0.5)
      .add(0.5)
      .pow(3);
    const foam = smoothstep(0.24, 0.04, r);
    const m = wet(
      room,
      rings
        .mul(0.13)
        .add(foam.mul(0.4))
        .mul(smoothstep(1, 0.35, r)),
      flow.mul(smoothstep(1, 0.6, r)),
    );
    const o = new THREE.Mesh(g, m);
    o.position.copy(land).add(new THREE.Vector3(0, 0.0025, 0));
    this.group.add(o);
  }
}
const floor_ = (x: any) => tsl.floor(x);

/** What a visitor turns on: one or more outlets that share a handle, or a toilet. */
export class Tap {
  on = false;
  private jet: Jet | null = null;
  private levers: Levers;
  private at: THREE.Vector3;
  private flush: {
    t: number;
    mesh: THREE.Mesh | null;
    rest: THREE.Vector3;
    middle: THREE.Vector3;
    foam: THREE.Mesh | null;
    power: any;
  } | null = null;
  /** The shower this spout feeds once its knob is up, and whether another tap feeds this one. */
  feeds: Tap | null = null;
  fed = false;
  up = false;
  private knob: Levers | null;
  private rest: Jet | null = null;
  private since = NEVER;
  /** lift: opens the lid. */
  constructor(
    readonly cfg: WaterConfig,
    private room: Room,
    private scene: THREE.Object3D,
    private find: (n: string) => THREE.Object3D,
    private reach: Reach,
    private sounds: Sounds,
    private lift: () => boolean,
  ) {
    this.levers = new Levers(cfg.levers, find);
    this.knob = cfg.knob ? new Levers([cfg.knob], find) : null;
    this.at = toThree(cfg.at);
  }

  label() {
    if (this.up && this.feeds) return `Turn off the ${this.feeds.cfg.say}`;
    return this.cfg.kind === 'flush' ? 'Flush the toilet' : `Turn ${this.on ? 'off' : 'on'} the ${this.cfg.say}`;
  }
  get flushing() {
    return !!this.flush;
  }
  /** Whether water comes out here. A tub that feeds its shower is on, but dry. */
  get running() {
    return this.on && !this.up;
  }
  get steam() {
    return this.on && !this.fed && this.cfg.kind === 'spray';
  } // behind a curtain there is no glass to fog
  use() {
    if (this.cfg.kind === 'flush') {
      if (!this.flush) this.start();
      return;
    }
    this.on = !this.on;
    if (!this.on) {
      if (this.feeds?.on) this.feeds.use();
      this.rest?.set(false);
      this.up = false;
      this.since = NEVER;
    }
    this.pour(this.on);
  }
  private pour(on: boolean) {
    this.jet ??= this.made(this.cfg);
    this.jet.set(on);
    this.sounds.hold(
      this.cfg.id,
      (this.cfg.kind === 'spray' ? 'shower' : this.cfg.radius > 0.009 ? 'tub' : 'faucet') as SoundName,
      this.at,
      on,
      { loud: 1, clear: 1 },
    );
  }
  private made(cfg: WaterConfig) {
    const j = new Jet(cfg, this.room, this.reach);
    this.scene.add(j.group);
    return j;
  }
  /** The knob on the spout: up for the shower, down for the tub. Without water it falls down by itself. */
  pull() {
    if (!this.on || !this.feeds) return;
    this.up = !this.up;
    this.since = 0;
    this.sounds.play('click', this.at, this.up ? 0.8 : 0.7, 0.8);
    if (!this.up && this.feeds.on) this.feeds.use();
  }
  /** What the knob does takes a moment: the stream thins to a trickle, and the water has to rise to the shower first. */
  private divert(dt: number) {
    if (this.since === NEVER) return;
    const before = this.since;
    const now = (this.since += dt);
    const at = (t: number) => before < t && now >= t;
    if (!this.up) {
      if (at(0.12)) {
        this.rest?.set(false);
        this.pour(true);
        this.since = NEVER;
      }
      return;
    }
    if (at(0.2)) {
      this.pour(false);
      this.rest ??= this.made({ ...this.cfg, radius: 0.0016 });
      this.rest.set(true);
    }
    if (at(0.65) && !this.feeds!.on) this.feeds!.use();
    if (at(3.2)) {
      this.rest?.set(false);
      this.since = NEVER;
    }
  }
  private start() {
    const wait = this.lift() ? -0.75 : 0;
    const top = this.cfg.surface ? this.find(this.cfg.surface) : null;
    let mesh: THREE.Mesh | null = null;
    top?.traverse(o => {
      if ((o as any).isMesh) mesh ??= o as THREE.Mesh;
    });
    const power = uniform(0);
    let foam: THREE.Mesh | null = null;
    let middle = new THREE.Vector3();
    if (mesh) {
      const m = mesh as THREE.Mesh;
      m.geometry.computeBoundingBox();
      const b = m.geometry.boundingBox!;
      const size = b.getSize(new THREE.Vector3());
      b.getCenter(middle);
      const p = positionGeometry.xz;
      const r = varying(length(p).mul(2));
      const w = varying(vec2(p.x, p.y));
      const angle = tsl.atan(w.y, w.x);
      const arms = sin(angle.mul(3).add(r.mul(9)).add(clock.mul(15)))
        .mul(0.5)
        .add(0.5);
      const fleck = sin(angle.mul(11).sub(r.mul(23)).add(clock.mul(21)))
        .mul(0.5)
        .add(0.5);
      foam = new THREE.Mesh(
        new THREE.CircleGeometry(0.5, 48).rotateX(-Math.PI / 2),
        wet(
          this.room,
          arms
            .mul(0.45)
            .add(arms.mul(fleck).mul(0.35))
            .add(smoothstep(0.35, 0, r).mul(0.5))
            .mul(smoothstep(1, 0.75, r)),
          power,
        ),
      );
      foam.position.copy(middle).add(new THREE.Vector3(0, size.y / 2 + 0.002, 0));
      foam.scale.set(size.x, 1, size.z);
      foam.renderOrder = 4;
      m.add(foam);
    }
    this.flush = {
      t: wait,
      mesh,
      rest: (mesh as THREE.Mesh | null)?.position.clone() ?? new THREE.Vector3(),
      middle,
      foam,
      power,
    };
  }
  tick(dt: number) {
    this.jet?.tick();
    this.rest?.tick();
    this.divert(dt);
    this.knob?.to(this.up ? 1 : 0, dt);
    const f = this.flush;
    if (!f) {
      if (!this.fed) this.levers.to(this.on ? 1 : 0, dt);
      return;
    }
    const before = f.t;
    f.t += dt;
    const { t } = f;
    if (before < 0.1 && t >= 0.1) this.sounds.play('flush', this.at);
    this.levers.to(t > 0 && t < 0.65 ? 1 : 0, dt);
    // In time with the recording: the rush begins, the bowl empties with a gurgle at 4.4, and the tank is full again at 7.9.
    const fall = THREE.MathUtils.smoothstep(t, 1.2, 4.4);
    const rise = THREE.MathUtils.smoothstep(t, 4.9, 7.9);
    const k = 1 - fall * (1 - rise);
    f.power.value = THREE.MathUtils.smoothstep(t, 0.3, 1.5) * (1 - THREE.MathUtils.smoothstep(t, 4.1, 4.9));
    if (f.mesh) {
      const s = 0.42 + 0.58 * k;
      f.mesh.scale.set(s, 1, s);
      f.mesh.position.copy(f.rest).add(new THREE.Vector3(f.middle.x * (1 - s), -0.075 * (1 - k), f.middle.z * (1 - s)));
    }
    if (t > 8) {
      if (f.mesh) {
        f.mesh.scale.setScalar(1);
        f.mesh.position.copy(f.rest);
        if (f.foam) {
          f.mesh.remove(f.foam);
          f.foam.geometry.dispose();
        }
      }
      this.flush = null;
    }
  }
}
export function flow(dt: number) {
  clock.value += dt;
}
