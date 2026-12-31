// What settles on glass and on the kitchen counters, and wiping it off. A film is a thin sheet just in front of a surface: haze, marks of fingers, and dust on glass, crumbs and rings on stone. It is there
// only while something is dirty, so clean glass costs nothing. The cloth goes from side to side and down, and behind it the film is thinner. Nothing baked is touched.
import * as THREE from 'three/webgpu';
import { reshape } from '../engine/flat';
import { smooth, type Steps } from '../engine/hands';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
const {
  attribute,
  cameraPosition,
  clamp,
  dot,
  floor,
  fract,
  hash,
  length,
  mix,
  mx_noise_float,
  normalize,
  own,
  positionWorld,
  select,
  smoothstep,
  step,
  varying,
  vec2,
  vec3,
} = tsl;

export type Kind = 'window' | 'mirror' | 'counter' | 'tank';
const PACE = 2.7;
const ROW = 0.24;
const REACH = 0.92; // how fast the cloth goes, in meters per second, how tall a stripe is, and how far in front of the eyes the hand is at most
export const share = (x: any) => clamp(x, 0, 1),
  soft = (k: number, a: number, b: number) => {
    const t = Math.min(1, Math.max(0, (k - a) / (b - a)));
    return t * t * (3 - 2 * t);
  };
/** How much of a film shows. A little time leaves nothing that one could see. */
const look = (level: number) => soft(level, 0.12, 1.05);

/** What the shader has to know about one sheet. */
interface Coat {
  much: number;
  after: number;
  front: number;
  rows: number;
  seed: number;
  size: THREE.Vector2;
  out: THREE.Vector3;
  light: THREE.Vector3;
}
export const of = (name: string, start: any) =>
  own(start).onObjectUpdate(({ object }: any) => object.userData.coat?.[name] ?? start);

/** Things in a grid of squares, one at most in each: how much of a pixel they cover. */
export function bits(p: any, size: number, r: number, some: number, seed: number, ring = 0) {
  const at = p.div(size).add(64);
  const cell = floor(at);
  const id = cell.x.add(cell.y.mul(2048)).add(seed);
  const a = hash(id);
  const b = hash(id.add(3571));
  const c = hash(id.add(7919));
  const far = length(fract(at).sub(vec2(b, c).mul(0.5).add(0.25)).mul(size));
  const wide = a.mul(0.6).add(0.55).mul(r);
  return (
    ring
      ? smoothstep(ring, ring * 0.3, far.sub(wide).abs()).mul(mx_noise_float(p.mul(40)).mul(0.6).add(0.6))
      : smoothstep(wide, wide.mul(0.5), far)
  ).mul(step(fract(a.mul(17.3).add(c)), some));
}

const made = new Map<Kind, THREE.Material>();
/** One material for all sheets of a kind, so that there is only one shader. */
function film(kind: Kind) {
  const old = made.get(kind);
  if (old) return old;
  const stone = kind === 'counter';
  const m = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    side: kind === 'window' ? THREE.DoubleSide : THREE.FrontSide,
  });
  const size = of('size', new THREE.Vector2(1, 1));
  const rows = of('rows', 1);
  const much = of('much', 0);
  const after = of('after', 0);
  const front = of('front', 0);
  const at = varying(attribute('uv', 'vec2'));
  const p = at.mul(size).toVar();
  const q = p.add(vec2(of('seed', 0))).toVar();
  const eye = normalize(cameraPosition.sub(positionWorld));
  const flat = dot(eye, of('out', new THREE.Vector3(0, 0, 1)))
    .abs()
    .toVar();
  // Which way the cloth goes: from one side to the other, and back one stripe lower. Where it has been, there is less.
  const wavy = at.y
    .add(mx_noise_float(q.mul(9)).mul(0.012))
    .mul(rows)
    .clamp(0, rows.sub(0.001))
    .toVar();
  const row = floor(wavy);
  const x = select(row.mod(2).greaterThan(0.5), at.x.oneMinus(), at.x);
  const when = row.add(x).div(rows);
  const left = mix(after, much, smoothstep(front.sub(0.012), front.add(0.004), when)).toVar();
  const clouds = mx_noise_float(q.mul(2.3)).mul(0.5).add(0.55).toVar();
  const streaks = smoothstep(
    0.12,
    0.62,
    mx_noise_float(q.mul(vec2(7, 11)).add(mx_noise_float(q.mul(3)).mul(1.5))),
  ).toVar();
  let a: any;
  let c: any;
  if (stone) {
    const crumbs = share(bits(q, 0.05, 0.0034, 0.42, 11).add(bits(q, 0.021, 0.0016, 0.36, 511))).toVar();
    const rings = bits(q, 0.36, 0.041, 0.62, 91, 0.0032).toVar();
    const smear = streaks.mul(0.34).add(clouds.mul(0.16)).mul(flat.oneMinus().pow(2).mul(1.6).add(0.55)).toVar();
    const grown = smoothstep(0.15, 0.7, left);
    const k = [crumbs.mul(0.92).mul(grown), rings.mul(0.62).mul(left), smear.mul(left)];
    const sum = k[0].add(k[1]).add(k[2]).max(1e-4);
    a = share(sum).mul(step(0, at.x)).mul(step(at.x, 1)).mul(step(0, at.y)).mul(step(at.y, 1));
    c = mix(vec3(0.5, 0.36, 0.2), vec3(0.62, 0.5, 0.33), hash(floor(q.div(0.02))))
      .mul(k[0])
      .add(vec3(0.16, 0.09, 0.045).mul(k[1]))
      .add(vec3(0.6, 0.57, 0.52).mul(k[2]))
      .div(sum);
  } else {
    const rim = p.min(size.sub(p));
    const edge = smoothstep(0.09, 0, rim.x.min(rim.y));
    const dust = bits(q, 0.017, 0.0009, 0.4, 211).mul(0.5);
    const drops =
      kind === 'mirror'
        ? bits(q, 0.06, 0.0052, 0.32, 77, 0.0011)
            .mul(0.4)
            .mul(smoothstep(0.25, 0.9, at.y))
        : mx_noise_float(q.mul(vec2(26, 1.6)))
            .mul(0.5)
            .add(0.3)
            .max(0)
            .mul(0.12);
    const thin = share(clouds.mul(0.15).add(edge.mul(0.2)).add(streaks.mul(0.24)).add(dust).add(drops))
      .mul(left)
      .mul(kind === 'mirror' ? 1 : 0.7);
    a = share(thin.oneMinus().max(0.001).pow(flat.max(0.24).reciprocal()).oneMinus());
    c = vec3(0.86, 0.85, 0.82); // the flatter somebody looks at it, the more there is in the way
  }
  m.colorNode = c.mul(of('light', new THREE.Vector3())) as any;
  m.opacityNode = a as any;
  if (stone) {
    m.polygonOffset = true;
    m.polygonOffsetFactor = m.polygonOffsetUnits = -2;
  }
  made.set(kind, m);
  return m;
}

/** One sheet: in front of one pane, one mirror, or one stretch of a counter. */
export class Film {
  /** How dirty it is, from 0 to 1. */
  level = 0;
  readonly mesh: THREE.Mesh;
  readonly out: THREE.Vector3;
  readonly size = new THREE.Vector2();
  readonly coat: Coat;
  private right = new THREE.Vector3();
  private down = new THREE.Vector3();
  private corner = new THREE.Vector3();
  /** from: what it lies on, all panes of a window together. zone: the room it is seen from. box: for counters, the part it covers, in the axes of the page. own: a film of another kind, and from where it is seen. */
  constructor(
    private world: World,
    from: THREE.Mesh | THREE.Mesh[],
    readonly kind: Kind,
    readonly zone: string,
    seed: number,
    box?: THREE.Box3,
    own?: { wears: THREE.Material; eye: THREE.Vector3 },
  ) {
    const points: THREE.Vector3[] = [];
    const v = [0, 1, 2].map(() => new THREE.Vector3());
    const n = new THREE.Vector3();
    const sum = new THREE.Vector3();
    const mid = new THREE.Vector3();
    for (const one of [from].flat()) {
      const P = one.geometry.getAttribute('position');
      const index = one.geometry.index;
      const many = index ? index.count : P.count;
      one.updateWorldMatrix(true, false);
      for (let k = 0; k < many; k += 3) {
        v.forEach((q, i) =>
          q.fromBufferAttribute(P as any, index ? index.getX(k + i) : k + i).applyMatrix4(one.matrixWorld),
        );
        n.copy(v[1]).sub(v[0]).cross(mid.copy(v[2]).sub(v[0]));
        if (
          box &&
          !(
            n.y > 1e-9 &&
            n.y > 0.99 * n.length() &&
            v.every(q => q.y > box.min.y && q.y < box.max.y) &&
            Math.max(...v.map(q => q.x)) > box.min.x &&
            Math.min(...v.map(q => q.x)) < box.max.x &&
            Math.max(...v.map(q => q.z)) > box.min.z &&
            Math.min(...v.map(q => q.z)) < box.max.z
          )
        )
          continue;
        sum.add(n);
        points.push(...v.map(q => q.clone()));
      }
    }
    const eye = world.cfg.zones[zone].eye!;
    const inside = own?.eye ?? new THREE.Vector3(eye[0], eye[2], -eye[1]);
    const out = (this.out = sum.normalize());
    const turned = !box && points.length > 0 && inside.sub(points[0]).dot(out) < 0;
    if (turned) {
      out.negate();
      for (let k = 0; k < points.length; k += 3) [points[k + 1], points[k + 2]] = [points[k + 2], points[k + 1]];
    }
    if (box) {
      this.right.set(1, 0, 0);
      this.down.set(0, 0, out.y > 0 ? 1 : -1);
    } else {
      this.right.set(out.z, 0, -out.x).normalize();
      this.down.set(0, -1, 0);
    }
    const along = points.map(q => [q.dot(this.right), q.dot(this.down)]);
    const low = [0, 1].map(i => (box ? [box.min.x, box.min.z][i] : Math.min(...along.map(q => q[i]))));
    const high = [0, 1].map(i => (box ? [box.max.x, box.max.z][i] : Math.max(...along.map(q => q[i]))));
    this.size.set(high[0] - low[0], high[1] - low[1]);
    this.corner
      .copy(this.right)
      .multiplyScalar(low[0])
      .addScaledVector(this.down, low[1])
      .addScaledVector(out, points.length ? Math.max(...points.map(q => q.dot(out))) : 0);
    const g = new THREE.BufferGeometry();
    const lift = box ? 0.0012 : 0.0025;
    g.setAttribute(
      'position',
      new THREE.Float32BufferAttribute(
        points.flatMap(q => [q.x + out.x * lift, q.y + out.y * lift, q.z + out.z * lift]),
        3,
      ),
    );
    g.setAttribute(
      'normal',
      new THREE.Float32BufferAttribute(
        points.flatMap(() => out.toArray()),
        3,
      ),
    );
    g.setAttribute(
      'uv',
      new THREE.Float32BufferAttribute(
        along.flatMap(([x, y]) => [(x - low[0]) / this.size.x, (y - low[1]) / this.size.y]),
        2,
      ),
    );
    this.coat = {
      much: 0,
      after: 0,
      front: 0,
      rows: Math.max(2, Math.ceil(this.size.y / ROW)),
      seed: (seed * 1.37) % 7,
      size: this.size,
      out,
      light: new THREE.Vector3(),
    };
    const m = (this.mesh = new THREE.Mesh(g, own?.wears ?? film(kind)));
    m.name = 'film';
    m.castShadow = m.receiveShadow = m.visible = false;
    m.renderOrder = 2;
    Object.assign(m.userData, { lively: true, coat: this.coat });
    world.kept.get(world.cfg.zones[zone].chunk ?? zone)!.group.add(m);
    m.updateMatrixWorld(true);
    world.view.include(zone, m);
    reshape();
    this.lit();
  }
  /** Whether it was found where it should be. */
  get there() {
    return this.size.x > 0.05 && this.size.y > 0.05 && this.mesh.geometry.getAttribute('position').count > 0;
  }
  /** Shows so much. */
  show(level = this.level) {
    this.level = level;
    this.coat.much = this.coat.after = look(level);
    this.coat.front = 0;
    const on = this.coat.much > 0.004;
    if (this.mesh.visible !== on) {
      this.mesh.visible = on;
      reshape();
    }
  }
  /** The light that falls on it, from both sides for glass. */
  lit() {
    const { volume } = this.world.rooms.get(this.zone)!;
    const p = this.point(0.5, 0.5).addScaledVector(this.out, 0.08);
    const sh = volume.sample(p.x, -p.z, p.y);
    const sum = [0, 0, 0];
    const ways = this.kind === 'counter' ? [1] : [1, -1];
    for (const s of ways) {
      const x = this.out.x * s;
      const y = -this.out.z * s;
      const z = this.out.y * s;
      const b = [
        0.282095,
        y * 0.488603,
        z * 0.488603,
        x * 0.488603,
        x * y * 1.092548,
        y * z * 1.092548,
        (3 * z * z - 1) * 0.315392,
        x * z * 1.092548,
        (x * x - y * y) * 0.546274,
      ];
      for (let c = 0; c < 3; c++) {
        let e = 0;
        for (let k = 0; k < 9; k++) e += sh[k * 3 + c] * b[k];
        sum[c] += Math.max(0, e) / ways.length / Math.PI;
      }
    }
    this.coat.light.set(sum[0], sum[1], sum[2]);
  }
  /** A place on it, counted from the upper left corner. */
  point(u: number, v: number) {
    return this.corner
      .clone()
      .addScaledVector(this.right, u * this.size.x)
      .addScaledVector(this.down, v * this.size.y);
  }
  /** Whether a place lies on it. */
  holds(p: THREE.Vector3) {
    const q = p.clone().sub(this.corner);
    const x = q.dot(this.right);
    const y = q.dot(this.down);
    return (
      Math.abs(q.dot(this.out)) < 0.015 && x > -0.01 && y > -0.01 && x < this.size.x + 0.01 && y < this.size.y + 0.01
    );
  }

  /** One pass with the cloth. left: how much of it stays. */
  *wipe(cloth: Cloth, left: number, done: () => void): Steps {
    const { world, coat, out } = this;
    const hands = world.doing;
    const { rows } = coat;
    const seconds = Math.min(3.2, Math.max(0.9, (rows * this.size.x) / PACE));
    const eye = hands.eye;
    const now = new THREE.Vector3();
    const goal = new THREE.Vector3();
    const turn = new THREE.Quaternion();
    const wall = this.kind !== 'counter';
    // The palm lies flat on it, and the fingers point up on glass or away from the visitor on a counter.
    const palm = out.clone().negate();
    const ahead = wall
      ? new THREE.Vector3(0, 1, 0)
      : out
          .clone()
          .cross(new THREE.Vector3().subVectors(this.point(0.5, 0.5), eye).cross(out))
          .normalize();
    const side = ahead.clone().cross(palm.clone().negate()).normalize();
    const base = new THREE.Quaternion().setFromRotationMatrix(
      new THREE.Matrix4().makeBasis(side, palm.clone().negate(), ahead.clone().negate()),
    );
    const spot = (k: number) => {
      const r = Math.min(rows - 1e-3, k * rows);
      const row = Math.floor(r);
      const x = r - row;
      return goal.copy(this.point(row % 2 ? 1 - x : x, (row + 0.5) / rows)).addScaledVector(out, 0.02);
    };
    const hold = (p: THREE.Vector3, k: number, tilt = 0) => {
      const way = p.clone().sub(eye);
      const far = way.length();
      hands.hold(
        eye
          .clone()
          .addScaledVector(way, Math.min(1, REACH / far))
          .lerp(hands.below, 1 - k),
        turn.copy(base).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), tilt)),
        1,
        'open',
      );
    };
    cloth.show(true, this.point(0.5, 0.5).addScaledVector(out, 0.2));
    hands.carry.come(hands.below, base);
    now.copy(spot(0));
    if (wall) world.sounds.play('squirt', now, 1.5, 0.7);
    coat.after = look(left);
    let rubbed = -1;
    yield* hands.over(0.35, k => hold(now, smooth(k)));
    yield* hands.over(seconds, k => {
      const was = now.clone();
      now.lerp(spot(k), 0.45);
      coat.front = Math.min(1, k + 0.02);
      hold(now, 1, THREE.MathUtils.clamp((now.x - was.x + now.z - was.z) * 2.5, -0.3, 0.3));
      const row = Math.floor(k * rows);
      if (row !== rubbed && k < 0.97) {
        rubbed = row;
        world.sounds.play('lather', now, wall ? 1.7 + 0.12 * (row % 2) : 1.2, wall ? 0.5 : 0.35);
      }
    });
    this.show(left);
    done();
    yield* hands.over(0.3, k => hold(now, 1 - smooth(k)));
    cloth.show(false);
    hands.carry.pose = null;
  }
}

/** The cloth under the hand. */
export class Cloth {
  private mesh: THREE.Mesh | null = null;
  constructor(private world: World) {}
  show(on: boolean, at?: THREE.Vector3) {
    if (!this.mesh) {
      if (!on) return;
      this.mesh = new THREE.Mesh(folded(), new THREE.MeshBasicNodeMaterial({ visible: false }));
      this.mesh.name = 'cloth';
      this.mesh.castShadow = this.mesh.receiveShadow = this.mesh.frustumCulled = false;
      this.mesh.userData.lively = true;
      this.world.carry.wear(this.mesh);
    }
    if (on && at) void this.world.carry.lit(this.mesh, 'fabric-cotton-blue-dot', at);
    this.mesh.visible = on;
  }
}
/** A cloth folded once and pressed flat by the hand, with soft waves along its edge. Its middle lies under the palm. */
function folded() {
  const N = 18;
  const M = 14;
  const W = 0.17;
  const D = 0.15;
  const p: number[] = [];
  const uv: number[] = [];
  const index: number[] = [];
  for (const side of [1, 0])
    for (let j = 0; j <= M; j++)
      for (let i = 0; i <= N; i++) {
        const u = (i / N) * 2 - 1;
        const v = (j / M) * 2 - 1;
        const r = Math.min(1, Math.max(Math.abs(u), Math.abs(v))) ** 3;
        const wave = Math.sin(u * 7 + v * 2) * 0.004 + Math.sin(v * 9 - u * 3) * 0.003;
        p.push(
          ((u * W) / 2) * (1 - 0.06 * v * v) + 0.004 * Math.sin(v * 6),
          -0.012 + side * 0.007 * (1 - r * 0.6) + wave * r,
          ((v * D) / 2) * (1 - 0.08 * u * u) + 0.004 * Math.sin(u * 5) - 0.055,
        );
        uv.push((u * W) / 2 / 0.3, (v * D) / 2 / 0.3);
      }
  const row = N + 1;
  const all = row * (M + 1);
  for (let s = 0; s < 2; s++)
    for (let j = 0; j < M; j++)
      for (let i = 0; i < N; i++) {
        const a = s * all + j * row + i;
        const b = a + 1;
        const c = a + row;
        const d = c + 1;
        index.push(...(s ? [a, b, c, b, d, c] : [a, c, b, b, c, d]));
      }
  const edge = [
    ...Array.from({ length: N + 1 }, (_, i) => i),
    ...Array.from({ length: M }, (_, j) => (j + 1) * row + N),
    ...Array.from({ length: N }, (_, i) => M * row + N - 1 - i),
    ...Array.from({ length: M }, (_, j) => (M - 1 - j) * row),
  ];
  for (let k = 0; k + 1 < edge.length; k++) {
    const a = edge[k];
    const b = edge[k + 1];
    index.push(a, b, a + all, b, b + all, a + all);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}
