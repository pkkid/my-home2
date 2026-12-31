// Finds where a thing can be put down: a flat spot near the middle of the view that is large enough for it, with nothing else on it, and in plain
// sight. It works for anything with a footprint, on every table, counter, and shelf. An outline shows the visitor the spot beforehand.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import type { Nearby, Picker } from './picker';
import { tsl } from './tsl';
const { abs, clamp, float, fwidth, length, max, min, mix, smoothstep, uniform, uv, vec2 } = tsl;

/** The place a thing takes up, around its own origin: its middle, its width and depth, how high it is, and where its underside is. */
export interface Foot {
  x: number;
  z: number;
  wide: number;
  deep: number;
  high: number;
  low: number;
  round: boolean;
}
/** point: where the thing's origin goes. yaw: how it is turned. home: it goes back to its own place, exactly as it was. */
export interface Spot {
  point: THREE.Vector3;
  yaw: number;
  home?: boolean;
}

const DOWN = new THREE.Vector3(0, -1, 0);
const UP = new THREE.Vector3(0, 1, 0);
const HAND = 0.09;
const SOFT = 0.012;
const EDGE = 0.025;
const GAP = 0.018; // how much room the hand needs above it, how far a cushion may give way under it, what counts as past the edge, and how close together the spots are that are checked
/** Where to look around the middle of the view, the nearest first, in meters. */
const AROUND = [
  [0, 0],
  ...[0.03, 0.06, 0.1, 0.15, 0.21].flatMap((r, i) =>
    Array.from({ length: 8 }, (_, k) => [
      r * Math.cos(((k + i / 2) * Math.PI) / 4),
      r * Math.sin(((k + i / 2) * Math.PI) / 4),
    ]),
  ),
];
/** Looking just over a table means the table. */
const TIPS = [0, -0.1, -0.22, -0.38];

export function footprint(root: THREE.Object3D, meshes: THREE.Mesh[], round: boolean): Foot {
  const back = root.matrixWorld.clone().invert();
  const all = new THREE.Box3();
  const m = new THREE.Matrix4();
  for (const o of meshes) {
    o.updateWorldMatrix(true, false);
    o.geometry.computeBoundingBox();
    all.union(o.geometry.boundingBox!.clone().applyMatrix4(m.multiplyMatrices(back, o.matrixWorld)));
  }
  const size = all.getSize(new THREE.Vector3());
  const mid = all.getCenter(new THREE.Vector3());
  return { x: mid.x, z: mid.z, wide: size.x, deep: size.z, high: size.y, low: all.min.y, round };
}

/** A search that can pause after every place it looked at. */
export type Search = Generator<void, Spot | null, void>;
/** Goes on until there is an answer. */
export function finish(s: Search): Spot | null {
  for (;;) {
    const q = s.next();
    if (q.done) return q.value;
  }
}

export class Landing {
  /** bears: whether things may lie on this. Floors do not count, and neither does anything that moves. */
  constructor(
    private picker: Picker,
    private bears: (o: THREE.Object3D, p: THREE.Vector3) => boolean,
  ) {}

  /** ray: where the visitor looks. yaw: which way they face. */
  find(ray: THREE.Ray, yaw: number, foot: Foot, reach: number): Spot | null {
    return finish(this.search(ray, yaw, foot, reach));
  }

  /** The same in small steps, for a search that must not hold up the picture. On stairs it goes through thousands of places before it gives up. */
  *search(ray: THREE.Ray, yaw: number, foot: Foot, reach: number): Search {
    const way = new THREE.Vector3();
    const side = new THREE.Vector3().crossVectors(ray.direction, UP).normalize();
    const tried: THREE.Vector3[] = [];
    for (const tip of TIPS) {
      way.copy(ray.direction).applyAxisAngle(side, tip);
      const seen = this.picker.aim(new THREE.Ray(ray.origin, way), reach);
      if (!seen || tried.some(p => p.distanceTo(seen.point) < 0.05)) continue;
      tried.push(seen.point);
      const near = this.picker.near(new THREE.Box3().setFromCenterAndSize(seen.point, new THREE.Vector3(1, 1.2, 1)));
      const ahead = new THREE.Vector3(way.x, 0, way.z).normalize();
      // The top of what the visitor looks at, or for the front of a table or a thing that stands there, what is a little higher or behind it.
      for (const [above, behind] of [
        [0.03, 0],
        [0.24, 0.03],
      ])
        for (const [dx, dz] of AROUND) {
          yield;
          const from = new THREE.Vector3(
            seen.point.x + dx + ahead.x * behind,
            seen.point.y + above,
            seen.point.z + dz + ahead.z * behind,
          );
          const top = near.aim(from, DOWN, above + 0.12);
          if (!top || top.moving || top.distance < 0.004 || !this.bears(top.object, top.point)) continue;
          for (const turn of foot.round || Math.abs(foot.wide - foot.deep) < 0.02 ? [yaw] : [yaw, yaw + Math.PI / 2]) {
            const y = this.fits(near, top.point, turn, foot);
            if (y === null) continue;
            const p = this.origin(top.point, turn, foot, y);
            if (
              this.shows(ray.origin, new THREE.Vector3(top.point.x, y, top.point.z), foot, reach) &&
              (!this.wary || this.plain(ray.origin, side, new THREE.Vector3(top.point.x, y + foot.high, top.point.z)))
            )
              return { point: p, yaw: turn };
          }
        }
    }
    return null;
  }

  /** For tools that must not get lost: a spot has to be in sight from both sides and from lower down too, not only through a gap between two boxes on a shelf. */
  wary = false;
  private plain(eye: THREE.Vector3, side: THREE.Vector3, p: THREE.Vector3) {
    const from = new THREE.Vector3();
    const way = new THREE.Vector3();
    return [
      [-0.4, 0],
      [0.4, 0],
      [0, -0.35],
    ].every(([a, b]) => {
      from.copy(eye).addScaledVector(side, a);
      from.y = Math.max(from.y + b, p.y + 0.25);
      way.copy(p).sub(from);
      const far = way.length();
      const hit = this.picker.aim(new THREE.Ray(from, way.divideScalar(far)), far);
      return !hit || hit.distance > far - 0.02;
    });
  }

  /** Whether the visitor could really reach over to it. */
  shows(eye: THREE.Vector3, p: THREE.Vector3, foot: Foot, reach: number) {
    const way = new THREE.Vector3();
    return [0.006, foot.high].some(h => {
      way.set(p.x, p.y + h, p.z).sub(eye);
      const far = way.length();
      if (far > reach + 0.15) return false;
      const hit = this.picker.aim(new THREE.Ray(eye, way.divideScalar(far)), far);
      return !hit || hit.distance > far - 0.02;
    });
  }
  private origin(p: THREE.Vector3, yaw: number, f: Foot, y: number) {
    const c = Math.cos(yaw);
    const s = Math.sin(yaw);
    return new THREE.Vector3(p.x - (f.x * c + f.z * s), y - f.low, p.z - (f.z * c - f.x * s));
  }

  /** The height at which it would lie here, or null if there is no room. */
  private fits(near: Nearby, p: THREE.Vector3, yaw: number, f: Foot): number | null {
    const c = Math.cos(yaw);
    const s = Math.sin(yaw);
    const at = (x: number, z: number, y: number) => new THREE.Vector3(p.x + x * c + z * s, y, p.z + z * c - x * s);
    const above = near.aim(new THREE.Vector3(p.x, p.y + 0.003, p.z), UP, f.high + HAND);
    if (above) return null;
    const start = p.y + f.high + 0.05;
    const w = f.wide / 2 - 0.002;
    const d = f.deep / 2 - 0.002;
    const nx = THREE.MathUtils.clamp(Math.ceil(f.wide / GAP), 2, 8);
    const nz = THREE.MathUtils.clamp(Math.ceil(f.deep / GAP), 2, 8);
    const high: { x: number; z: number; y: number }[] = [];
    let top = p.y;
    // The corners first, because they are what usually sticks out.
    const spots: number[][] = [];
    for (let i = 0; i <= nx; i++)
      for (let k = 0; k <= nz; k++) {
        const x = (i / nx) * 2 - 1;
        const z = (k / nz) * 2 - 1;
        if (!f.round || x * x + z * z <= 1.01) spots.push([x, z]);
      }
    spots.sort((a, b) => Math.hypot(b[0], b[1]) - Math.hypot(a[0], a[1]));
    let past = 0;
    for (const [x, z] of spots) {
      const h = near.aim(at(x * w, z * d, start), DOWN, start - p.y + EDGE + SOFT);
      if (!h || h.point.y < p.y - EDGE) {
        if (++past > spots.length * 0.25) return null;
        continue;
      }
      if (h.point.y > p.y + EDGE || h.moving) return null;
      top = Math.max(top, h.point.y);
      high.push({ x, z, y: h.point.y });
    }
    // It lies on the highest points. They have to be on all sides of its middle, or it would tip over. Gaps between boards are fine, a corner in the air is not.
    const firm = high.filter(q => q.y > top - SOFT);
    const corners = [
      [1, 1],
      [1, -1],
      [-1, 1],
      [-1, -1],
    ];
    if (
      corners.filter(([a, b]) =>
        firm.some(q => q.x * a >= 0 && q.z * b >= 0 && Math.max(Math.abs(q.x), Math.abs(q.z)) > 0.4),
      ).length < 4
    )
      return null;
    if (past && corners.some(([a, b]) => !high.some(q => q.x * a > 0.55 && q.z * b > 0.55))) return null;
    // Nothing may reach in from the side, such as the thin stem of a lamp between two of the points above.
    for (const h of [0.006, f.high * 0.6])
      for (const k of [-0.8, 0, 0.8]) {
        const a = at(-w, k * d, top + h);
        const b = at(w, k * d, top + h);
        const e = at(k * w, -d, top + h);
        const g = at(k * w, d, top + h);
        for (const [q, r] of [
          [a, b],
          [e, g],
        ]) {
          const far = q.distanceTo(r);
          if (near.aim(q, r.clone().sub(q).divideScalar(far), far)) return null;
        }
      }
    return top + 0.0005;
  }
}

/** A faint line on the table around the place where the thing in the hand would land. */
export class Outline {
  readonly mesh: THREE.Mesh;
  private size: any = uniform(new THREE.Vector2(1, 1));
  private round: any = uniform(0);
  /** So bright that it shows the same by day and by night. */
  readonly light: any = uniform(1);
  private shown: any = uniform(0);
  private on = false;
  constructor() {
    const m: any = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -8,
    });
    const p = uv().sub(0.5).mul(this.size);
    const half = this.size.mul(0.5).sub(RIM);
    const corner = mix(min(half.x, half.y).mul(0.3), min(half.x, half.y), this.round);
    const q = abs(p).sub(half).add(corner);
    const far = length(max(q, vec2(0)))
      .add(min(max(q.x, q.y), float(0)))
      .sub(corner);
    const soft = max(fwidth(far), 0.0004);
    const line = float(1).sub(smoothstep(0, soft.add(0.0012), abs(far).sub(0.0008)));
    const dark = float(1).sub(smoothstep(0.001, RIM * 0.9, abs(far)));
    m.colorNode = tsl
      .vec3(1, 0.96, 0.88)
      .mul(this.light)
      .mul(clamp(line.add(smoothstep(0, -0.001, far).mul(0.4)), 0, 1));
    m.opacityNode = max(max(line.mul(0.85), dark.mul(0.28)), smoothstep(0, -0.001, far).mul(0.1)).mul(this.shown);
    m.name = 'outline';
    m.fog = false;
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), m);
    this.mesh.name = 'outline';
    this.mesh.layers.set(NEAR_LAYER);
    this.mesh.renderOrder = 5;
    this.mesh.visible = false;
  }
  show(spot: Spot | null, f?: Foot) {
    this.on = !!spot;
    if (!spot || !f) return;
    const c = Math.cos(spot.yaw);
    const s = Math.sin(spot.yaw);
    const { mesh } = this;
    const w = f.wide + 2 * RIM + 0.008;
    const d = f.deep + 2 * RIM + 0.008;
    this.size.value.set(w, d);
    this.round.value = f.round ? 1 : 0;
    mesh.position.set(
      spot.point.x + f.x * c + f.z * s,
      spot.point.y + f.low + 0.0015,
      spot.point.z + f.z * c - f.x * s,
    );
    mesh.rotation.y = spot.yaw;
    mesh.scale.set(w, 1, d);
  }
  tick(dt: number) {
    this.shown.value = THREE.MathUtils.damp(this.shown.value, this.on ? 1 : 0, 14, dt);
    this.mesh.visible = this.shown.value > 0.01;
  }
}
const RIM = 0.012;
