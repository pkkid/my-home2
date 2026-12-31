// The pressure washer from the shed: a visitor wheels it round the house like a hand truck and sets it down on the driveway or by the deck. Then they take its lance, the hose follows, and the fan of water clears the ground in strips. Everything a held tool has in common is in tools.ts.
import * as THREE from 'three/webgpu';
import { AREAS, deckTop, FAN, inside, SLOPE, type Job } from '../../server/floors';
import type { Act } from './carry';
import { around, blob, facing, Tool, UP, type Holder, type Pose, type ToolConfig, onBar } from './tools';
import { shove } from './player';
import { tsl } from './tsl';
import { wet } from './water';
import type { World } from './world';
const {
  cameraPosition,
  cross,
  float,
  fract,
  hash,
  instanceIndex,
  length,
  mix,
  mx_noise_float,
  positionGeometry,
  smoothstep,
  uniform,
  uv,
  varying,
  vec2,
  vec3,
} = tsl;

const CLOSE = 1.15;
const WIDE = 2.7;
const REACH = 20; // how near and how far from the feet the water lands, and how long the hose is, in meters
const LINK = 0.3;
const MOST = 72;
const THICK = 0.0062; // the hose: the length of one link, how many there are, and its radius
const FRONT = -0.35;
const DRIVE = AREAS.find(a => a.job === 'drive')!.plan!; // the hose stays in front of the house: y of the house
const DECK = AREAS.find(a => a.job === 'deck')!.plan!;
const BEHIND = 5;
const ROUND = [-2.5, 10.75, 13.5, 19.5]; // behind this y it is there for the deck. It can stand on that or on the grass around it: x and y from, x and y to
const AHEAD = 0.74;
const NEAR = 0.42;
const HAND = 0.3; // wheeling it: how far ahead of the feet its wheels are, how close they get when something is in the way, and where the hands are, in meters
const PAVED = 0.01; // the asphalt one sees lies this much higher than the ground one walks on
const TRACK = 0.16;
const BULK = 0.2; // half the way between its wheels, and how wide the body is that bumps into things

/** How high the ground under the hose is. The driveway leans to one side as well, so it is felt every half meter where the hose needs it, and never twice. SLOPE stands in where something is in the way. */
export class Ground {
  private known = new Map<number, number>();
  constructor(
    private feel: (x: number, y: number) => number,
    private grass: (x: number, y: number) => number,
  ) {}
  private corner(i: number, j: number) {
    const key = i * 1000 + j;
    const was = this.known.get(key);
    if (was !== undefined) return was;
    const y = j / 2;
    const k = Math.max(
      1,
      SLOPE.findIndex(s => y >= s[0]),
    );
    const [a, za] = SLOPE[k - 1];
    const [b, zb] = SLOPE[k];
    const about = za + (zb - za) * THREE.MathUtils.clamp((y - a) / (b - a), 0, 1.4);
    const z = this.feel(i / 2, y);
    if (Math.abs(z - about) > 0.15) return about;
    this.known.set(key, z);
    return z;
  }
  at(x: number, y: number) {
    if (y > BEHIND) return inside(DECK, x, y) ? deckTop(x) : this.grass(x, y) + 0.02;
    const i = Math.floor(x * 2);
    const j = Math.floor(y * 2);
    const u = x * 2 - i;
    const v = y * 2 - j;
    const { lerp } = THREE.MathUtils;
    return lerp(
      lerp(this.corner(i, j), this.corner(i + 1, j), u),
      lerp(this.corner(i, j + 1), this.corner(i + 1, j + 1), u),
      v,
    );
  }
}

/** Water from the nozzle: a thin fan, drops that jump off the ground, and a little mist. */
class Spray {
  readonly group = new THREE.Group();
  private from: any = uniform(new THREE.Vector3());
  private to: any = uniform(new THREE.Vector3());
  private side: any = uniform(new THREE.Vector3());
  private away: any = uniform(new THREE.Vector3());
  private power: any = uniform(0);
  private time: any = uniform(0);
  constructor({ plan: { outside }, sky }: World) {
    const { from, to, side, away, power, time } = this;
    const sun = vec3(sky.light)
      .mul(sky.shadows.quick(vec3(sky.shadows.uDir), 0.05))
      .mul(0.24 / Math.PI);
    const lit = (m: any, white: any) => {
      m.colorNode = m.colorNode.add(sun.mul(white));
      return m;
    };
    const u = uv().x.mul(2).sub(1);
    const v = uv().y.oneMinus();
    const threads = mx_noise_float(vec2(u.mul(17), v.mul(3).sub(time.mul(26))))
      .mul(0.5)
      .add(0.5);
    const body = threads
      .mul(threads)
      .mul(0.5)
      .add(0.14)
      .mul(mix(1, 0.62, v))
      .toVar();
    const sheet = lit(
      wet(outside, body, power.mul(smoothstep(1, 0.86, u.abs())).mul(smoothstep(0, 0.04, v))),
      body.min(1),
    );
    sheet.positionNode = mix(from, to, v).add(side.mul(u).mul(v.mul(0.985).add(0.015)));
    this.group.add(new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 16, 6), sheet));
    const cloud = (
      n: number,
      make: (seed: (k: number) => any, corner: any) => { at: any; white: any; soft: any; seen: any },
    ) => {
      const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), undefined as any, n);
      const one = new THREE.Matrix4();
      for (let i = 0; i < n; i++) m.setMatrixAt(i, one);
      const { at, white, soft, seen } = make(k => hash(instanceIndex.add(k * 7919)), positionGeometry);
      const mat = lit(wet(outside, white, varying(seen).mul(soft)), white);
      mat.positionNode = at;
      m.material = mat;
      this.group.add(m);
    };
    const born = (seed: any, last: any) => fract(time.div(last).add(seed));
    cloud(320, (seed, c) => {
      const last = seed(1).mul(0.24).add(0.14);
      const t = born(seed(2), last).mul(last);
      const a = seed(3).mul(2).sub(1);
      const speed = away
        .mul(seed(4).mul(2.1).add(0.1))
        .add(side.mul(a.mul(2.2)))
        .add(vec3(seed(6).sub(0.5), seed(5).mul(seed(5)).mul(2.3).add(0.35), seed(7).sub(0.5)));
      const at = to
        .add(side.mul(a))
        .add(speed.mul(t))
        .add(vec3(0, t.mul(t).mul(-4.9), 0));
      const way = speed.add(vec3(0, t.mul(-9.8), 0));
      const wide = cross(way, cameraPosition.sub(at)).normalize();
      return {
        at: at.add(way.mul(c.y.mul(0.011))).add(wide.mul(c.x.mul(seed(8).mul(0.004).add(0.0022)))),
        white: float(0.6),
        soft: smoothstep(0.5, 0.1, length(uv().sub(0.5))),
        seen: power,
      };
    });
    cloud(34, (seed, c) => {
      const last = seed(1).mul(0.5).add(0.45);
      const k = born(seed(2), last);
      const a = seed(3).mul(2).sub(1);
      const at = to
        .add(side.mul(a))
        .add(away.mul(k.mul(0.42).add(0.02)))
        .add(
          vec3(
            seed(6).sub(0.5).mul(k).mul(0.3),
            k.mul(seed(5).mul(0.22).add(0.05)).add(0.03),
            seed(7).sub(0.5).mul(k).mul(0.3),
          ),
        );
      const eye = cameraPosition.sub(at).normalize();
      const wide = cross(vec3(0, 1, 0), eye).normalize();
      const high = cross(eye, wide);
      const size = k.mul(0.3).add(0.09);
      return {
        at: at.add(wide.mul(c.x.mul(size))).add(high.mul(c.y.mul(size))),
        white: float(0.9),
        soft: smoothstep(0.5, 0, length(uv().sub(0.5))).mul(0.1),
        seen: power.mul(k.oneMinus()).mul(smoothstep(0, 0.12, k)),
      };
    });
    this.group.traverse(o => {
      o.frustumCulled = false;
      o.castShadow = o.receiveShadow = false;
      o.renderOrder = 4;
    });
    this.group.visible = false;
  }
  tick(dt: number, on: boolean, from: THREE.Vector3, to: THREE.Vector3, side: THREE.Vector3) {
    this.power.value = THREE.MathUtils.clamp(this.power.value + (on ? dt / 0.09 : -dt / 0.12), 0, 1);
    this.group.visible = this.power.value > 0;
    if (!this.group.visible) return;
    this.time.value = (this.time.value + dt) % 600;
    this.from.value.copy(from);
    this.to.value.copy(to);
    this.side.value.copy(side);
    this.away.value.copy(to).sub(from).setY(0).normalize();
  }
}

/** A hose that lies on the ground. Its end is pulled along, every link follows the one before it, and the reel gives as much as is needed. */
export class Hose {
  readonly mesh: THREE.Mesh;
  private p: THREE.Vector2[] = [];
  private at: THREE.BufferAttribute;
  private way: THREE.BufferAttribute;
  private static readonly RINGS = MOST * 3 + 24;
  private static readonly SIDES = 6;
  private tail = new THREE.Vector3();
  /** Where the hose leaves the reel, the machine itself, and which way the hose goes from there. */
  readonly reel = new THREE.Vector3();
  readonly unit = new THREE.Vector3();
  private out = new THREE.Vector2(0, -1);
  constructor(private ground: Ground) {
    const { RINGS, SIDES } = Hose;
    const g = new THREE.BufferGeometry();
    const index: number[] = [];
    const uvs: number[] = [];
    const make = (k: number) => {
      const a = new THREE.BufferAttribute(new Float32Array(RINGS * SIDES * k), k);
      a.setUsage(THREE.DynamicDrawUsage);
      return a;
    };
    this.at = make(3);
    this.way = make(3);
    for (let i = 0; i < RINGS; i++)
      for (let k = 0; k < SIDES; k++) {
        uvs.push(k / SIDES, i * 0.1);
        if (i < RINGS - 1) {
          const a = i * SIDES + k;
          const b = i * SIDES + ((k + 1) % SIDES);
          index.push(a, b, a + SIDES, b, b + SIDES, a + SIDES);
        }
      }
    g.setAttribute('position', this.at);
    g.setAttribute('normal', this.way);
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.setIndex(index);
    this.mesh = new THREE.Mesh(g);
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.visible = false;
    this.mesh.name = 'hose';
    this.mesh.userData.lively = true;
  }
  /** How long the way back is, along the hose. */
  get long() {
    return this.p.length * LINK;
  }
  /** The end of the lance and the feet of whoever holds it. */
  pull(tail: THREE.Vector3, feet: THREE.Vector3, yaw: number) {
    this.tail.copy(tail);
    const end = new THREE.Vector2(
      feet.x + Math.sin(yaw) * 0.35 + Math.cos(yaw) * 0.3,
      -feet.z - Math.cos(yaw) * 0.35 + Math.sin(yaw) * 0.3,
    );
    const p = this.p;
    const reel = new THREE.Vector2(this.reel.x, -this.reel.z);
    const anew = !p.length || p[p.length - 1].distanceTo(end) > 2.5;
    const to = (anew ? end : p[Math.min(4, p.length - 1)]).clone().sub(reel).normalize();
    if (anew) this.out.copy(to);
    else if (to.lengthSq() && this.out.lerp(to, 0.08).lengthSq() > 1e-4) this.out.normalize();
    const start = reel.addScaledVector(this.out, 0.35);
    if (anew) {
      p.length = 0;
      this.lay(start, end);
    }
    p[p.length - 1].copy(end);
    for (let i = p.length - 2; i >= 0; i--) {
      const d = p[i].distanceTo(p[i + 1]);
      if (d <= LINK) break;
      p[i].lerp(p[i + 1], 1 - LINK / d);
    }
    // It gives when the first link is pulled away, and what lies in loops goes back once it is much too long.
    for (let d = start.distanceTo(p[0]); d > LINK && p.length < MOST; d = start.distanceTo(p[0]))
      p.unshift(p[0].clone().lerp(start, LINK / d));
    const need = start.distanceTo(end);
    while (p.length > 3 && this.long > need * 1.35 + 2.5) p.shift();
    if (start.distanceTo(p[0]) > LINK * 1.02) this.follow(start);
    for (const q of p.slice(0, -1)) {
      const x = q.x - this.unit.x;
      const y = q.y + this.unit.z;
      const d = Math.hypot(x, y);
      if (d < 0.27 && d > 1e-3) q.set(this.unit.x + (x / d) * 0.27, -this.unit.z + (y / d) * 0.27);
    } // never through the machine
  }
  /** After a link went back into the reel, the others close the gap. */
  private follow(start: THREE.Vector2) {
    let to = start;
    for (const q of this.p.slice(0, -1)) {
      const d = q.distanceTo(to);
      if (d <= LINK) break;
      q.lerp(to, Math.min(1, (1 - LINK / d) * 0.25));
      to = q;
    }
  }
  private lay(a: THREE.Vector2, b: THREE.Vector2) {
    const n = Math.max(1, Math.ceil(a.distanceTo(b) / LINK));
    for (let k = 0; k <= n; k++) this.p.push(a.clone().lerp(b, k / n));
    if (this.p.length > MOST) this.p.splice(0, this.p.length - MOST);
  }
  away() {
    this.p.length = 0;
    this.mesh.visible = false;
  }
  /** share: how much of it is out, while it goes back into the reel. */
  draw(share = 1) {
    if (!this.p.length) {
      this.mesh.visible = false;
      return;
    }
    this.mesh.visible = true;
    const { RINGS, SIDES } = Hose;
    const on = this.p.slice(0, Math.max(2, Math.ceil(this.p.length * share)));
    const lie = (q: THREE.Vector2) => new THREE.Vector3(q.x, this.ground.at(q.x, q.y) + THICK + 0.004, -q.y);
    const knots = [
      this.reel.clone(),
      new THREE.Vector3(this.reel.x + this.out.x * 0.2, this.reel.y - 0.12, this.reel.z - this.out.y * 0.2),
      ...on.map(lie),
    ];
    if (share === 1) {
      const end = knots[knots.length - 1];
      knots.push(
        new THREE.Vector3().lerpVectors(end, this.tail, 0.35).setY(end.y + (this.tail.y - end.y) * 0.2),
        new THREE.Vector3().lerpVectors(end, this.tail, 0.8).setY(end.y + (this.tail.y - end.y) * 0.66),
        this.tail.clone(),
      );
    }
    const n = knots.length;
    const p = new THREE.Vector3();
    const d = new THREE.Vector3();
    const x = new THREE.Vector3();
    const y = new THREE.Vector3();
    const q = new THREE.Vector3();
    const point = (t: number, out: THREE.Vector3) => {
      const i = Math.min(n - 2, Math.floor(t));
      const f = t - i;
      const a = knots[Math.max(0, i - 1)];
      const b = knots[i];
      const c = knots[i + 1];
      const e = knots[Math.min(n - 1, i + 2)];
      const f2 = f * f;
      const f3 = f2 * f;
      return out
        .set(0, 0, 0)
        .addScaledVector(a, (-f3 + 2 * f2 - f) / 2)
        .addScaledVector(b, (3 * f3 - 5 * f2 + 2) / 2)
        .addScaledVector(c, (-3 * f3 + 4 * f2 + f) / 2)
        .addScaledVector(e, (f3 - f2) / 2);
    };
    for (let i = 0; i < RINGS; i++) {
      const t = Math.min(n - 1.0001, (i / (RINGS - 1)) * (n - 1));
      point(t, p);
      point(Math.min(n - 1.0001, t + 0.05), q);
      point(Math.max(0, t - 0.05), d);
      for (const v of [p, q, d]) v.y = Math.max(v.y, this.ground.at(v.x, -v.z) + THICK + 0.002); // a bend must not dip into the floor
      d.subVectors(q, d).normalize();
      x.crossVectors(d, UP);
      if (x.lengthSq() < 0.01) x.set(1, 0, 0);
      x.normalize();
      y.crossVectors(x, d);
      for (let k = 0; k < SIDES; k++) {
        const a = (k / SIDES) * Math.PI * 2;
        const c = Math.cos(a);
        const s = Math.sin(a);
        const j = i * SIDES + k;
        const nx = x.x * c + y.x * s;
        const ny = x.y * c + y.y * s;
        const nz = x.z * c + y.z * s;
        this.at.setXYZ(j, p.x + nx * THICK, p.y + ny * THICK, p.z + nz * THICK);
        this.way.setXYZ(j, nx, ny, nz);
      }
    }
    this.at.needsUpdate = this.way.needsUpdate = true;
  }
}

export class Washer extends Tool {
  job: Job = 'drive';
  get jobs(): Job[] {
    return ['drive', 'deck'];
  }
  readonly name = 'pressure washer';
  private lance;
  private unit;
  private spray: Spray;
  private ground = new Ground(
    (x, y) => 0.4 + PAVED - this.ray(new THREE.Vector3(x, 0.4, -y), new THREE.Vector3(0, -1, 0), 2),
    (x, y) => this.world.grass?.height(x, y) ?? -0.3,
  );
  private hose = new Hose(this.ground);
  private grab = new THREE.Vector3();
  private front = new THREE.Vector3();
  private to = new THREE.Vector3();
  private was = new THREE.Vector3();
  private from = new THREE.Vector3();
  private side = new THREE.Vector3(1, 0, 0);
  private turn = 0;
  private known = false;
  private hits = false;
  private local: Record<string, THREE.Vector3> = {};
  private yaw = 0;
  /** Where the machine stands while its holder washes: x, y, z of the house, and the way its front points. Null while they wheel it along. */
  private stood: number[] | null = null;
  /** While it is wheeled: under the middle of its wheels, which way it goes, how far it leans, and how the ground slopes to the side and ahead. */
  private at = new THREE.Vector3();
  private head = 0;
  private lean = 0;
  private roll = 0;
  private rise = 0;
  private rolls = false;
  private good = new THREE.Vector3();
  private clip: Pose;
  private shade = blob(0.5, 0.42, 0.55);
  private patched = true;
  private wrists: THREE.Vector3[] = [];

  constructor(cfg: ToolConfig, find: (n: string) => THREE.Object3D, world: World) {
    super(cfg, world, [
      [-0.19, -0.18, 0],
      [0.24, 0.17, 1.08],
    ]);
    const at = this.point('grip');
    const way = this.point('nozzle').sub(this.point('fore')).normalize();
    const turn = facing(new THREE.Vector3(0, 0, -1), way);
    this.lance = this.piece(cfg.parts.lance.map(find), at, turn);
    this.unit = this.piece(cfg.parts.unit.map(find), new THREE.Vector3());
    this.clip = { p: at, q: turn };
    const back = turn.clone().invert();
    for (const n of ['nozzle', 'fore', 'tail']) this.local[n] = this.point(n).sub(at).applyQuaternion(back);
    this.local.bar = this.point('bar').normalize().applyQuaternion(back);
    for (const n of ['axle', 'handle', 'reel']) this.local[n] = this.point(n);
    this.spray = new Spray(world);
    world.scene.add(this.hose.mesh, this.spray.group, this.shade);
  }
  async dress() {
    await super.dress();
    this.hose.mesh.material = await this.world.materials.get('rubber-black', {
      atlas: null,
      room: this.world.plan.outside,
    });
  }

  // ------------------------------------------------ who has it, and where it stands

  news() {
    return this.held && this.stood ? [...super.news(), 1, ...this.stood] : super.news();
  }
  hear(v: number[]) {
    const was = this.stood?.join();
    super.hear(v);
    if (this.mine) return;
    this.stood = v[0] === 1 && v[3] ? v.slice(4, 8) : null;
    if (this.stood?.join() !== was) this.glide();
    if (!this.held) this.whisk();
  }
  /** Both doors of the shed open for it. */
  take() {
    super.take();
    this.stood = null;
    this.rolls = false;
    for (const o of this.world.openings) if (o.name === 'shed-doors') o.target = 1;
  }
  drop(why = '') {
    if (!this.held) return;
    super.drop(why);
    this.stood = null;
    this.known = this.rolls = false;
    if (!this.rest) this.whisk();
  }
  homeward() {
    super.homeward();
    this.stood = null;
    this.known = this.rolls = false;
    this.whisk();
  }
  protected readonly stands = true;
  /** It stays where it is, upright. */
  protected spot() {
    const { x, y, z } = this.at;
    const s = this.stood;
    return s
      ? [s[0], s[2], -s[1], s[3]]
      : !this.rolls || this.world.putting.passage(this.at)
        ? null
        : [x, y, z, this.head].map(v => Math.round(v * 1000) / 1000);
  }
  protected lie([x, y, z, head]: number[]) {
    this.stood = [x, -z, y, head];
    this.stand();
    this.stood = null;
    const { p, q } = this.unit.goal;
    this.lance.goal.p.copy(this.clip.p).applyQuaternion(q).add(p);
    this.lance.goal.q.copy(q).multiply(this.clip.q);
  }
  /** Far from the shed it does not fly there through the house: it is simply back. */
  private whisk() {
    if (this.unit.g.position.distanceTo(this.unit.home.p) < 4) return;
    for (const p of this.pieces) {
      p.from.p.copy(p.home.p);
      p.from.q.copy(p.home.q);
    }
    this.k = 0.999;
    this.hose.away();
  }
  get load() {
    return this.stood ? 0.62 : 0.85;
  }
  get hint() {
    return (
      super.hint ||
      (this.mine && !this.stood && !this.ready ? 'Wheel it over to the deck, or round the house to the driveway' : '')
    );
  }
  /** Whether it is on the driveway, and clear of the garage doors, or on the deck or close to it. */
  private get ready() {
    const { x, y, z } = this.at;
    if (-z > BEHIND)
      return (
        this.rolls &&
        x > ROUND[0] &&
        -z > (x > 6.76 ? 7.4 : ROUND[1]) &&
        x < ROUND[2] &&
        -z < ROUND[3] &&
        Math.abs(y - this.ground.at(x, -z)) < 0.12 &&
        !this.world.putting.passage(this.at)
      );
    return this.rolls && z > 0.6 && inside(DRIVE, x, -z) && Math.abs(y - this.ground.at(x, -z)) < 0.15;
  }
  get action(): Act | null {
    if (this.stood)
      return {
        label: this.works ? 'Turn the water off' : 'Turn the water on',
        use: () => {
          this.works = !this.works;
          this.world.sounds.play('click', this.grab);
        },
      };
    return this.ready
      ? {
          label: 'Set it up here',
          use: () => {
            const { x, y, z } = this.at;
            this.stood = [x, -z, y, this.head].map(v => Math.round(v * 1000) / 1000);
            this.known = false;
            this.glide();
            this.world.sounds.play('thud', this.at, 1.2, 0.4);
          },
        }
      : null;
  }
  usable() {
    return this.mine && this.stood
      ? {
          quick: true,
          label: () => 'Move the pressure washer',
          use: () => {
            this.stood = null;
            this.works = this.rolls = false;
            this.glide();
          },
        }
      : super.usable();
  }
  /** Walking never loses it: at a door or the end of the hose, the visitor simply gets no farther. Only a jump to another place does. */
  protected stays(zone: string, { feet }: Holder) {
    if (this.stood) {
      const [x, y] = this.stood;
      const dx = feet.x - x;
      const dz = feet.z + y;
      const far = Math.hypot(dx, dz);
      const limit = y > BEHIND ? -(feet.x > 6.7 ? 7.2 : 10.45) : -FRONT;
      const front = Math.max(0, y > BEHIND ? feet.z - limit : limit - feet.z);
      if (far > REACH + 2 || front > 1.5) return '';
      if (far <= REACH && !front) return null;
      if (far > REACH) {
        feet.x = x + (dx / far) * REACH;
        feet.z = -y + (dz / far) * REACH;
      }
      if (front) feet.z = limit;
      this.say('The hose is not that long');
      return null;
    }
    if (feet.y < 1 && (!zone || /^(outside|shed|garage)$/.test(zone))) {
      this.good.copy(feet);
      return null;
    }
    if (this.rolls && this.good.distanceTo(feet) < 1) {
      feet.copy(this.good);
      this.say('The pressure washer stays outside');
      return null;
    }
    return 'The pressure washer stays outside';
  }

  // ------------------------------------------------ in the hands

  protected hold(h: Holder, dt: number) {
    if (this.stood) {
      this.stand();
      this.wash(h, dt);
    } else this.wheel(h, dt);
    if (!this.stood) {
      const { p, q } = this.unit.goal;
      this.lance.goal.p.copy(this.clip.p).applyQuaternion(q).add(p);
      this.lance.goal.q.copy(q).multiply(this.clip.q);
    }
  }
  /** Upright on the driveway, as steep as that is. */
  private stand() {
    const [x, y, z, head] = this.stood!;
    this.job = y > BEHIND ? 'deck' : 'drive';
    const s = Math.sin(head);
    const c = Math.cos(head);
    const slope = (a: number, b: number) =>
      Math.atan((this.ground.at(x + a, y - b) - this.ground.at(x - a, y + b)) / Math.hypot(a, b) / 2);
    const { p, q } = this.unit.goal;
    this.head = head;
    this.at.set(x, z, -y);
    this.rise = slope(s * 0.2, c * 0.2);
    this.roll = slope(c * 0.2, -s * 0.2);
    this.lean = 0;
    this.rolls = false;
    this.pose(p, q);
  }
  private pose(p: THREE.Vector3, q: THREE.Quaternion) {
    const { axle } = this.local;
    q.setFromEuler(new THREE.Euler(-this.lean - (this.stood ? this.rise : 0), this.head, this.roll, 'YZX'));
    p.copy(this.at);
    p.y += axle.y;
    p.sub(axle.clone().applyQuaternion(q));
    this.shade.position.copy(this.at).setY(this.at.y + 0.005);
    this.shade.quaternion.setFromEuler(new THREE.Euler(-this.rise, this.head, this.roll, 'YZX'));
  }
  /** Ahead of the visitor on its two wheels, leaning toward them. Whatever is in its way first stands it up, and then stops the visitor. */
  private wheel({ feet, yaw }: Holder, dt: number) {
    this.job = -feet.z > BEHIND ? 'deck' : 'drive';
    const near = (a: number, b: number) => Math.atan2(Math.sin(b - a), Math.cos(b - a));
    const anew = !this.rolls || Math.hypot(this.at.x - feet.x, this.at.z - feet.z) > 2.5;
    this.yaw = yaw;
    if (anew) {
      this.head = yaw + Math.PI;
      this.at.y = feet.y;
      this.lean = this.roll = this.rise = 0;
      this.rolls = true;
    } else this.head += near(this.head, yaw + Math.PI) * (1 - Math.exp(-dt * 11));
    const way = new THREE.Vector3(Math.sin(this.head), 0, Math.cos(this.head));
    const across = new THREE.Vector3(way.z, 0, -way.x);
    const from = new THREE.Vector3();
    const a = new THREE.Vector3();
    const b = new THREE.Vector3();
    const push = new THREE.Vector3();
    let far = AHEAD;
    for (const y of [0.3, 0.6])
      far = Math.min(far, this.ray(from.copy(feet).setY(feet.y + y), way, AHEAD + BULK) - BULK);
    const spot = feet.clone().addScaledVector(way, Math.max(NEAR, far));
    const base = Math.max(this.at.y, feet.y - 0.1);
    const solids = this.world.solids.filter(s => s.reach > 0);
    for (let i = 0; i < 3; i++) {
      a.set(spot.x, base + 0.16 + BULK, spot.z);
      b.copy(a).setY(base + 0.65);
      let hit = false;
      for (const s of solids)
        if (shove(s, a, b, BULK, push)) {
          hit = true;
          push.y = 0;
          spot.add(push);
          a.add(push);
          b.add(push);
        }
      if (!hit) break;
    }
    // Closer than its handle allows, it holds the visitor back. Never far in one moment, so nobody is caught between it and a wall.
    const off = spot.clone().sub(feet).setY(0);
    const d = off.dot(way);
    const less = NEAR - Math.min(d, far);
    if (this.mine && less > 0) feet.addScaledVector(way, -Math.min(less, 0.1));
    this.at.x = spot.x;
    this.at.z = spot.z;
    const down = (x: number, z: number) => {
      const g = feet.y + 0.5 - this.ray(from.set(x, feet.y + 0.5, z), new THREE.Vector3(0, -1, 0), 1.2);
      return g > feet.y - 0.69 ? g : feet.y;
    };
    const l = down(spot.x + across.x * TRACK, spot.z + across.z * TRACK);
    const r = down(spot.x - across.x * TRACK, spot.z - across.z * TRACK);
    const next = down(spot.x + way.x * 0.14, spot.z + way.z * 0.14);
    const mid = (l + r) / 2 + (inside(DRIVE, spot.x, -spot.z) ? PAVED : 0);
    const k = 1 - Math.exp(-dt * 18);
    const limit = (v: number) => THREE.MathUtils.clamp(v, -0.25, 0.25);
    this.at.y = anew ? mid : this.at.y + (mid - this.at.y) * k;
    this.roll += (limit(Math.atan((l - r) / 2 / TRACK)) - this.roll) * k;
    this.rise += (limit(Math.atan((next - (l + r) / 2) / 0.14)) - this.rise) * k;
    const { axle, handle } = this.local;
    const long = handle.y - axle.y;
    const to = Math.asin(THREE.MathUtils.clamp((Math.min(AHEAD, Math.max(d, NEAR)) - HAND - 0.026) / long, 0, 0.9));
    this.lean += (to - this.lean) * (1 - Math.exp(-dt * 10));
    this.pose(this.unit.goal.p, this.unit.goal.q);
    this.lift();
  }
  /** The lance in both hands, washing. */
  private wash({ feet, yaw, pitch, eye }: Holder, dt: number) {
    const s = Math.sin(yaw);
    const c = Math.cos(yaw);
    const ahead = new THREE.Vector3(-s, 0, -c);
    const right = new THREE.Vector3(c, 0, -s);
    const far = THREE.MathUtils.clamp(eye / Math.tan(Math.max(0.3, -pitch)), CLOSE, WIDE);
    this.yaw = yaw;
    const aim = feet.clone().addScaledVector(ahead, far).addScaledVector(right, 0.1);
    const down = this.ray(aim.clone().setY(feet.y + 1.2), new THREE.Vector3(0, -1, 0), 2.6);
    aim.y = feet.y + 1.2 - down;
    const hand = feet.clone().addScaledVector(ahead, 0.15).addScaledVector(right, 0.19);
    hand.y += 0.22 + 0.48 * eye;
    const way = aim.clone().sub(hand).normalize();
    this.lance.goal.p.copy(hand);
    this.lance.goal.q.copy(facing(UP, ahead));
    facing(UP.clone().addScaledVector(way, -way.y), way, this.lance.goal.q);
    // Whatever stands between the nozzle and the ground gets wet instead of it.
    const nozzle = this.local.nozzle.clone().applyQuaternion(this.lance.goal.q).add(hand);
    const length = nozzle.distanceTo(aim);
    const open = this.ray(nozzle, way, length + 0.05);
    this.hits = open < length - 0.12;
    const to = nozzle.clone().addScaledVector(way, Math.min(open, length));
    const fresh = !this.known || this.to.distanceTo(to) > 1.5;
    if (fresh) {
      this.to.copy(to);
      this.turn = yaw;
      this.known = true;
      this.fresh = true;
    }
    this.was.copy(this.to);
    this.to.lerp(to, 1 - Math.exp(-dt * 22));
    // The nozzle turns, so that the fan always lies across the way it goes.
    const dx = this.to.x - this.was.x;
    const dz = this.to.z - this.was.z;
    const speed = Math.hypot(dx, dz) / Math.max(dt, 1e-4);
    if (speed > 0.12) {
      const m = Math.atan2(-dx, -dz);
      const off = (v: number) => Math.atan2(Math.sin(v), Math.cos(v));
      const one = off(m - this.turn);
      const two = off(m + Math.PI - this.turn);
      this.turn += (Math.abs(one) < Math.abs(two) ? one : two) * (1 - Math.exp(-dt * 9));
    }
    this.side.set(Math.cos(this.turn), 0, -Math.sin(this.turn)).multiplyScalar(FAN);
    const [x, y, z] = [this.to.x, -this.to.z, this.to.y];
    if (
      this.k === 1 &&
      this.works &&
      !this.hits &&
      Math.abs(z - this.ground.at(x, y)) < 0.12 &&
      this.areaAt(x, y, 0, 0.4) &&
      (this.job === 'deck' || y < -0.05)
    )
      this.clean(x, y, this.turn + Math.PI, 0.12);
    else this.lift();
    this.front.copy(ahead);
  }
  protected areaAt(x: number, y: number, _z: number, edge: number) {
    return super.areaAt(x, y, this.job === 'deck' ? 0 : -0.5, edge);
  }
  /** Whether the water gets to this spot of the deck from anywhere, past the furniture. */
  wets(x: number, y: number) {
    const z = deckTop(x);
    const top = z + 1.2;
    const p = new THREE.Vector3(x, top, -y);
    const way = new THREE.Vector3(0, -1, 0);
    if (Math.abs(top - this.ray(p, way, 1.5) - z) > 0.05) return false;
    p.y = z + 0.03;
    for (let k = 0; k < 8; k++) {
      const a = (k * Math.PI) / 4;
      if (this.ray(p, way.set(Math.cos(a) * 1.5, 0.8, Math.sin(a) * 1.5).normalize(), 1.4) >= 1.4) return true;
    }
    return false;
  }
  protected after(dt: number, h: Holder | null) {
    const { g } = this.lance;
    const out = (n: string) => this.local[n].clone().applyQuaternion(g.quaternion).add(g.position);
    const unit = this.unit.g;
    const home = !this.held && !this.rest && this.k === 1;
    this.grab.copy(g.position);
    this.from.copy(out('nozzle'));
    const on = !!h && !!this.stood && this.works && this.k === 1;
    this.spray.tick(dt, on, this.from, this.to, this.side);
    // Where it stands, it is as solid as in the shed, and can be taken along again.
    if (this.held) {
      const stands = !!this.stood && this.k === 1;
      this.unit.solid.reach = stands ? this.reaches[1] : -1e9;
      if (stands && this.mine) {
        this.proxy.position.copy(unit.position);
        this.proxy.quaternion.copy(unit.quaternion);
        this.proxy.updateMatrixWorld(true);
        this.world.picker.skip.delete(this.proxy);
      }
    } else if (this.rest) {
      if (this.k === 1 && this.proxy.position.distanceToSquared(unit.position) > 1e-6) {
        this.proxy.position.copy(unit.position);
        this.proxy.quaternion.copy(unit.quaternion);
        this.proxy.updateMatrixWorld(true);
      }
    } else if (this.proxy.position.distanceToSquared(this.home.p) > 1e-6) {
      this.proxy.position.copy(this.home.p);
      this.proxy.quaternion.copy(this.home.q);
      this.proxy.updateMatrixWorld(true);
    }
    this.shade.visible = (this.held && !!h) || !!this.rest;
    if (home !== this.patched) {
      this.patched = home;
      this.world.contacts.move(this.cfg.item, home ? new THREE.Matrix4() : null);
    }
    this.hose.reel.copy(this.local.reel).applyQuaternion(unit.quaternion).add(unit.position);
    this.hose.unit.copy(unit.position);
    if (h && this.stood) {
      this.hose.pull(out('tail'), h.feet, h.yaw);
      this.hose.draw();
    } else if (this.k < 1) this.hose.draw(1 - this.k);
    else {
      if (!this.stood) this.known = false;
      if (this.hose.mesh.visible) this.hose.away();
    }
    if (h && !this.stood) this.push(h);
    if (this.hands.length && this.stood) {
      const bar = this.local.bar.clone().applyQuaternion(g.quaternion);
      const back = new THREE.Vector3(
        Math.cos(this.yaw) * 0.45 + Math.sin(this.yaw),
        0.35,
        Math.cos(this.yaw) - Math.sin(this.yaw) * 0.45,
      );
      back.addScaledVector(bar, -back.dot(bar)).normalize();
      this.hands[0].position.copy(this.grab);
      around(bar, back, this.hands[0].quaternion);
      const tube = new THREE.Vector3(0, 0, 1).applyQuaternion(g.quaternion);
      const side = new THREE.Vector3(
        Math.sin(this.yaw) * 0.7 - Math.cos(this.yaw),
        0.35,
        Math.cos(this.yaw) * 0.7 + Math.sin(this.yaw),
      ); /* the left arm comes across from its shoulder */
      side.addScaledVector(tube, -side.dot(tube)).normalize();
      this.hands[1].position.copy(out('fore'));
      around(tube, side, this.hands[1].quaternion);
    }
    this.loop('jet', 'jet', on ? this.to : this.from, on, this.hits ? 1.12 : 1, 1);
    this.loop('pump', 'pump', unit.position, !!h && !!this.stood && this.works, on ? 1 : 0.9, 1);
  }
  /** Both hands on the handle, side by side. */
  private push({ feet, yaw }: Holder) {
    const { g } = this.unit;
    const right = new THREE.Vector3(-1, 0, 0).applyQuaternion(g.quaternion);
    const mid = this.local.handle.clone().applyQuaternion(g.quaternion).add(g.position);
    this.grab.copy(mid);
    this.wrists = [-1, 1].map(k => {
      const at = mid.clone().addScaledVector(right, k * 0.053);
      const elbow = feet
        .clone()
        .add(
          new THREE.Vector3(
            Math.cos(yaw) * k * 0.27 + Math.sin(yaw) * 0.14,
            1.0,
            -Math.sin(yaw) * k * 0.27 + Math.cos(yaw) * 0.14,
          ),
        );
      const arm = elbow.sub(at).normalize();
      const hand = this.hands[k > 0 ? 0 : 1];
      if (hand) {
        hand.position.copy(at);
        around(right, arm, hand.quaternion);
      }
      return at.addScaledVector(arm, 0.07);
    });
  }
  protected make() {
    return [this.grip(), this.grip(true)];
  }
  grasps() {
    if (!this.stood && this.wrists.length) return this.wrists;
    const { g } = this.lance;
    const back = this.front.clone().multiplyScalar(-1);
    return [
      this.local.fore
        .clone()
        .applyQuaternion(g.quaternion)
        .add(g.position)
        .addScaledVector(back, 0.05)
        .add(new THREE.Vector3(0, -0.05, 0)),
      this.grab.clone().addScaledVector(back, 0.07),
    ];
  }
  bars() {
    const { g } = this.lance;
    const { g: u } = this.unit;
    if (!this.stood) {
      const right = new THREE.Vector3(-1, 0, 0).applyQuaternion(u.quaternion);
      const mid = this.local.handle.clone().applyQuaternion(u.quaternion).add(u.position);
      return [
        onBar(mid.clone().addScaledVector(right, -0.053), right, true),
        onBar(mid.clone().addScaledVector(right, 0.053), right.clone().negate()),
      ];
    }
    return [
      onBar(
        this.local.fore.clone().applyQuaternion(g.quaternion).add(g.position),
        new THREE.Vector3(0, 0, 1).applyQuaternion(g.quaternion),
        true,
      ),
      onBar(this.grab, this.local.bar.clone().negate().applyQuaternion(g.quaternion)),
    ];
  }
}
