// Real blades of grass around the visitor, over a lawn texture rendered from the same blades.
// Far from the visitor the blades shrink away into the texture, so there is no visible edge.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import { type Cut } from './cut';
import { EARLY, HIGH, LOW } from '../../server/lawn';
import { tsl } from './tsl';
import { foliage } from './plants';
import type { Room } from './materials';
import type { Sky } from './sky';
import type { Sway, Wind } from './wind';
const {
  Fn,
  attribute,
  cameraPosition,
  clamp,
  faceDirection,
  float,
  length,
  mix,
  normalize,
  select,
  sin,
  smoothstep,
  texture,
  varying,
  vec2,
  vec3,
  vec4,
} = tsl;

export interface LawnConfig {
  area: number[];
  size: number[];
  grass: { height: number; width: number; color: string; fresh: string; dry: string; sway: Sway };
}

/** How far mown blades lie over, as a share of their height. */
const LEAN = 0.2;
/** Where two stripes meet, the blades mix over this width, in meters. */
const FRAY = 0.1;

const SEED = new THREE.Color('#b59d68');
const RINGS = [
  { to: 3.2, blades: 5000, segments: 3 },
  { to: 7.5, blades: 1750, segments: 2 },
  { to: 16, blades: 520, segments: 1 },
];

/** Grass is trimmed a little shorter beside paving, beds, and steps, so that no blade hangs over them. The second number of the map says so: 1 at an edge, 2 where the grass is long. */
function neat(grid: Uint16Array, nx: number, ny: number) {
  const out = grid.slice();
  const open = (q: number) => THREE.DataUtils.fromHalfFloat(grid[q * 2 + 1]) > 0.5;
  const WIDE = 4;
  const far = new Uint8Array(nx * ny);
  for (let q = 0; q < far.length; q++) far[q] = open(q) ? WIDE : 0;
  for (let j = 0; j < ny; j++)
    for (let i = 0; i < nx; i++) {
      const q = j * nx + i;
      if (i) far[q] = Math.min(far[q], far[q - 1] + 1);
      if (j) far[q] = Math.min(far[q], far[q - nx] + 1);
    }
  for (let j = ny - 1; j >= 0; j--)
    for (let i = nx - 1; i >= 0; i--) {
      const q = j * nx + i;
      if (i < nx - 1) far[q] = Math.min(far[q], far[q + 1] + 1);
      if (j < ny - 1) far[q] = Math.min(far[q], far[q + nx] + 1);
    }
  const as = Array.from({ length: WIDE + 1 }, (_, k) => THREE.DataUtils.toHalfFloat(k ? 1 + (k - 1) / (WIDE - 1) : 0));
  for (let q = 0; q < far.length; q++) out[q * 2 + 1] = as[far[q]];
  return out;
}

export class Grass {
  readonly group = new THREE.Group();
  triangles = 0;
  private rings: {
    mesh: THREE.Mesh;
    geo: THREE.InstancedBufferGeometry;
    cells: THREE.InstancedBufferAttribute;
    from: number;
    to: number;
    tris: number;
  }[] = [];
  private frustum = new THREE.Frustum();
  private box = new THREE.Box3();
  private m = new THREE.Matrix4();
  private mask: Float32Array;

  constructor(
    private cfg: LawnConfig,
    grid: ArrayBuffer,
    sky: Sky,
    room: Room,
    wind: Wind,
    share = 1,
    cut?: Cut,
  ) {
    const half = new Uint16Array(grid);
    const [nx, ny] = cfg.size;
    const map = new THREE.DataTexture(neat(half, nx, ny), nx, ny, THREE.RGFormat, THREE.HalfFloatType);
    map.minFilter = map.magFilter = THREE.LinearFilter;
    map.needsUpdate = true;
    this.mask = Float32Array.from(half, v => THREE.DataUtils.fromHalfFloat(v));
    const [x0, y0, x1, y1] = cfg.area;
    let from = 0;
    for (const r of RINGS) {
      const n = Math.round(r.blades * share);
      const geo = this.patch(n, r.segments);
      const cells = new THREE.InstancedBufferAttribute(new Float32Array(1400 * 3), 3);
      cells.setUsage(THREE.DynamicDrawUsage);
      geo.setAttribute('cell', cells);
      geo.instanceCount = 0;
      const next = RINGS[RINGS.indexOf(r) + 1];
      const end = next ? next.blades / r.blades : 0;
      const last = r.to;
      const first = from;
      const mat: any = new THREE.NodeMaterial();
      mat.side = THREE.DoubleSide;
      mat.name = 'grass';
      const dim = tsl.varyingProperty('vec4', 'vMown');
      const cell = attribute('cell', 'vec3');
      const root = attribute('root', 'vec4');
      const shape = attribute('position', 'vec3');
      const nrm = attribute('normal', 'vec3');
      const tint = attribute('color', 'vec4');
      // Each square is turned by quarter turns so its pattern never lines up with its neighbors.
      const spin = (v: any) => {
        const k = cell.z;
        return select(
          k.lessThan(0.5),
          v,
          select(
            k.lessThan(1.5),
            vec2(v.y.negate(), v.x),
            select(k.lessThan(2.5), v.negate(), vec2(v.y, v.x.negate())),
          ),
        );
      };
      mat.positionNode = Fn(() => {
        const at = cell.xy
          .add(0.5)
          .add(spin(root.xy.sub(0.5)))
          .toVar(); // house x and y
        const land = texture(map, vec2(at.x.sub(x0).div(x1 - x0), at.y.sub(y0).div(y1 - y0)))
          .level(0)
          .toVar();
        const d = length(at.sub(vec2(cameraPosition.x, cameraPosition.z.negate()))).toVar();
        const keep = mix(1, end, smoothstep(first + (last - first) * 0.35, last, d));
        const size = smoothstep(0, 0.12, keep.sub(root.z))
          .mul(smoothstep(0.6, 0.95, land.g))
          .toVar();
        if (cut) size.mulAssign(mix(1, float(1).sub(cut.at(at).z), root.w.floor())); // the few stalks with seeds fall to the mower for good
        const bend = shape.z.div(cfg.grass.height);
        const mown = cut ? cut.at(at.add(root.wx.fract().sub(0.5).mul(FRAY))).toVar() : null;
        const o = spin(shape.xy).toVar();
        const tall = mix(0.55, 1, clamp(land.g.sub(1), 0, 1)).toVar();
        // Mown blades are shorter, all the same height, and lie over a little the way the mower went.
        if (cut && mown) {
          const t = float(1).sub(mown.z).toVar();
          const H = cfg.grass.height;
          const uneven = sin(at.x.mul(1.7).add(sin(at.y.mul(1.3)).mul(1.6)))
            .mul(sin(at.y.mul(2.1).add(at.x.mul(0.6))))
            .mul(0.2)
            .add(root.w.fract().sub(0.5).mul(0.5))
            .mul(t)
            .add(1);
          // Long grass grows unevenly, and its tips hang over. Where nothing was ever mown it stands as high as it gets.
          tall.assign(
            mix(tall, 1, mown.z)
              .mul(
                t
                  .mul(t.mul(-EARLY).add(1 + EARLY))
                  .mul((HIGH - LOW) / H)
                  .add(LOW / H),
              )
              .mul(uneven)
              .mul(t.mul(bend.clamp(0, 1).pow(2)).mul(-0.28).add(1)),
          );
          o.assign(
            o
              .mul(mix(t.mul(bend.clamp(0, 1)).mul(1.5).add(t.mul(0.45)).add(1), 0.8, mown.z))
              .add(mown.xy.mul(shape.z.mul(mown.z).mul(LEAN))),
          );
          dim.assign(vec4(cut.shine(mown, at), cut.shade(at)));
        } else dim.assign(vec4(1, 1, 1, 1));
        const world = vec3(
          at.x.add(o.x.mul(size)),
          land.r.add(shape.z.mul(size).mul(tall)).sub(0.004),
          at.y.add(o.y.mul(size)).negate(),
        ).toVar();
        const root3 = vec3(at.x, land.r, at.y.negate());
        return world.add(
          wind
            .move(
              root3,
              root3,
              float(0),
              vec4(0, root.w.fract(), 0, 0),
              vec4(bend.pow(1.6), 0, 0, 0),
              vec3(0),
              float(cfg.grass.height),
              cfg.grass.sway,
            )
            .mul(size)
            .mul(tall.max(1)),
        );
      })();
      const turned = spin(nrm.xy);
      const n3 = varying(vec3(turned.x, nrm.z, turned.y.negate()));
      const up = varying(tint.w);
      const c = varying(tint.xyz);
      mat.fragmentNode = foliage(sky, room, {
        color: c.mul(mix(0.3, 0.74, clamp(up, 0, 1))).mul(dim.xyz),
        normal: normalize(mix(normalize(n3).mul(faceDirection), vec3(0, 1, 0), 0.5)),
        open: mix(0.4, 1, clamp(up, 0, 1)).mul(dim.w),
        thick: float(0.1),
        gloss: 0.35,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.frustumCulled = false;
      mesh.layers.set(NEAR_LAYER);
      mesh.userData.role = 'plant';
      this.group.add(mesh);
      this.rings.push({ mesh, geo, cells, from, to: r.to, tris: geo.index!.count / 3 });
      from = r.to;
    }
  }

  /** One square meter of blades, shaped like the ones in pipeline/bl/lawn.py. */
  private patch(n: number, segments: number) {
    const g = this.cfg.grass;
    let seed = 11 + segments;
    const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
    const normal = () => Math.sqrt(-2 * Math.log(rnd() + 1e-9)) * Math.cos(6.2832 * rnd());
    const clip = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
    const [base, fresh, dry] = [g.color, g.fresh, g.dry].map(h => new THREE.Color(h));
    const wider = [0, 2.1, 1.45, 1][segments];
    const P: number[] = [];
    const N: number[] = [];
    const R: number[] = [];
    const C: number[] = [];
    const I: number[] = [];
    for (let i = 0; i < n; i++) {
      const x = rnd();
      const y = rnd();
      const a = rnd() * 6.2832;
      const seeds = segments > 1 && i % 83 === 7;
      const lean = (Math.abs(normal()) * 0.42 + 0.12) * (seeds ? 0.6 : 1);
      const h = g.height * clip(1 + 0.17 * normal(), 0.45, 1.4) * (seeds ? 1.5 : 1.05);
      const w = g.width * clip(1 + 0.2 * normal(), 0.6, 1.5) * wider; // seeds: a thin stalk with a pale head
      const dx = Math.cos(a);
      const dy = Math.sin(a);
      const up = Math.sqrt(1 - Math.min(0.9, lean * 0.8) ** 2);
      const pick = rnd();
      const tone = Math.exp(0.13 * normal());
      const c = pick < 0.7 ? base : pick < 0.94 ? fresh : dry;
      const phase = rnd() * 0.999 + (seeds ? 1 : 0);
      const o = P.length / 3;
      const put = (u: number, s: number) => {
        const off = lean * h * u ** 1.7;
        const half = ((s * w) / 2) * (seeds ? (u > 0.4 ? 1.15 : 0.45) : 1 - 0.25 * u);
        P.push(dx * off - dy * half, dy * off + dx * half, h * u * up);
        const nx = -dx * (0.75 - 0.3 * u) - dy * s * 0.3;
        const ny = -dy * (0.75 - 0.3 * u) + dx * s * 0.3;
        const nz = 0.55 + lean * u;
        const l = Math.hypot(nx, ny, nz);
        N.push(nx / l, ny / l, nz / l);
        R.push(x, y, i / n, phase);
        const k = tone * (u < 0.1 ? 0.8 : u > 0.9 ? 1.12 : 1);
        const q = seeds && u > 0.4 ? SEED : c;
        C.push(q.r * k, q.g * k, q.b * k, u);
      };
      for (let s = 0; s < segments; s++) {
        const u = (s / segments) * 0.95;
        put(u, -1);
        put(u, 1);
      }
      put(1, 0);
      for (let s = 0; s < segments - 1; s++) {
        const q = o + s * 2;
        I.push(q, q + 3, q + 1, q, q + 2, q + 3);
      }
      const q = o + (segments - 1) * 2;
      I.push(q, q + 2, q + 1);
    }
    const geo = new THREE.InstancedBufferGeometry();
    const f = (a: number[], k: number) => new THREE.BufferAttribute(new Float32Array(a), k);
    geo.setAttribute('position', f(P, 3));
    geo.setAttribute('normal', f(N, 3));
    geo.setAttribute('root', f(R, 4));
    geo.setAttribute('color', f(C, 4));
    geo.setIndex(I);
    return geo;
  }

  private lawnIn(ix: number, iy: number) {
    const [x0, y0, x1, y1] = this.cfg.area;
    const [nx, ny] = this.cfg.size;
    let z = NaN;
    for (let b = 0; b <= 4; b++)
      for (let a = 0; a <= 4; a++) {
        const i = Math.floor(((ix + a / 4 - x0) / (x1 - x0)) * nx);
        const j = Math.floor(((iy + b / 4 - y0) / (y1 - y0)) * ny);
        if (i >= 0 && j >= 0 && i < nx && j < ny && this.mask[(j * nx + i) * 2 + 1] > 0.5)
          z = this.mask[(j * nx + i) * 2];
      }
    return z;
  }
  /** Whether grass grows here. */
  open(x: number, y: number) {
    const [x0, y0, x1, y1] = this.cfg.area;
    const [nx, ny] = this.cfg.size;
    const i = Math.floor(((x - x0) / (x1 - x0)) * nx);
    const j = Math.floor(((y - y0) / (y1 - y0)) * ny);
    return i >= 0 && j >= 0 && i < nx && j < ny && this.mask[(j * nx + i) * 2 + 1] > 0.5;
  }
  /** The height of the ground there. */
  height(x: number, y: number) {
    const [x0, y0, x1, y1] = this.cfg.area;
    const [nx, ny] = this.cfg.size;
    const i = Math.min(nx - 1, Math.max(0, Math.floor(((x - x0) / (x1 - x0)) * nx)));
    const j = Math.min(ny - 1, Math.max(0, Math.floor(((y - y0) / (y1 - y0)) * ny)));
    return this.mask[(j * nx + i) * 2];
  }
  private known = new Map<number, number>();

  /** Lists the squares of lawn that are near enough and in view. */
  update(camera: THREE.PerspectiveCamera) {
    camera.updateMatrixWorld();
    this.m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    this.frustum.setFromProjectionMatrix(this.m, camera.coordinateSystem);
    const ex = camera.position.x;
    const ey = -camera.position.z;
    const R = RINGS[RINGS.length - 1].to + 1;
    const counts = this.rings.map(() => 0);
    for (let ix = Math.floor(ex - R); ix <= ex + R; ix++)
      for (let iy = Math.floor(ey - R); iy <= ey + R; iy++) {
        const key = (ix + 5000) * 10000 + iy + 5000;
        let z = this.known.get(key);
        if (z === undefined) this.known.set(key, (z = this.lawnIn(ix, iy)));
        if (Number.isNaN(z)) continue;
        this.box.min.set(ix - 0.1, z - 0.1, -iy - 1.1);
        this.box.max.set(ix + 1.1, z + 0.35, -iy + 0.1);
        if (!this.frustum.intersectsBox(this.box)) continue;
        const d = Math.hypot(ix + 0.5 - ex, iy + 0.5 - ey);
        this.rings.forEach((r, k) => {
          // A square belongs to the ring its center is in, so rings meet without gaps or doubles.
          if (d >= r.from && d < r.to && counts[k] < 1400) {
            const h = Math.abs(Math.sin(ix * 12.9898 + iy * 78.233) * 43758.5453) % 1;
            r.cells.setXYZ(counts[k]++, ix, iy, Math.floor(h * 4));
          }
        });
      }
    this.triangles = 0;
    this.rings.forEach((r, k) => {
      r.geo.instanceCount = counts[k];
      r.mesh.visible = counts[k] > 0;
      r.cells.needsUpdate = true;
      this.triangles += counts[k] * r.tris;
    });
  }
}
