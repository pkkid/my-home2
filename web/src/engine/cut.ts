// Where the lawn has been mown, which way the mower went, and how far the grass has grown back since. A small map of the yard remembers it until the page is reloaded.
// What stays longer is kept by the service, see web/server/lawn.ts.
import * as THREE from 'three/webgpu';
import { GRASS, MOWN as ALL, PARKED } from '../../server/lawn';
import { ends, type Kind } from '../../server/strips';
import type { Reach } from './reach';
import { tsl } from './tsl';
const {
  attribute,
  cameraPosition,
  clamp,
  dot,
  float,
  length,
  mix,
  positionGeometry,
  sin,
  smoothstep,
  varying,
  texture,
  uniform,
  vec2,
  vec3,
  vec4,
} = tsl;

const MOWN: [number, number, number] = [1.46, 1.32, 1.02]; // how much lighter mown grass is
const SEAM = 0.5; // how wide the edge of our lot is, in meters
const ENOUGH = 0.95; // of what the mower can reach: this much counts as all of it (owner)

const FADE = 4;
const AT_ONCE = 0.5; // seconds until what was missed is gone, too, once a part is done, and the same for somebody who only hears about it later

/** The number in the map for grass that is still so short, 1 just mown and 0 long. `at` turns it back and keeps the edges of new stripes sharp. */
const mark = (left: number) => (left >= 1 ? 1 : 0.75 - 0.5 * (0.5 + Math.sin(Math.asin(2 * left - 1) / -3)));
/** Pieces of what a tool cleared, as the service tells it: x, y, heading, and 1 where it came down anew, again and again. from: the last point before them. Returns the last one. */
export function pieces(
  kind: Kind,
  n: number[],
  from: number[] | null,
  left: (point: number) => number = () => 1,
): { all: Strip[]; last: number[] | null } {
  const all: Strip[] = [];
  let last = from;
  for (let i = 0; i + 3 < n.length; i += 4) {
    const p = n.slice(i, i + 4);
    const q = p[3] ? null : last;
    if (q) {
      const s = Math.sign((p[0] - q[0]) * Math.sin(p[2]) - (p[1] - q[1]) * Math.cos(p[2])) || 1;
      all.push({
        was: ends(kind.half, q[0], q[1], q[2]),
        now: ends(kind.half, p[0], p[1], p[2]),
        way: [Math.sin(p[2]) * s, -Math.cos(p[2]) * s],
        left: left(i / 4),
      });
    }
    last = p;
  }
  return { all, last };
}

/** What the map is for. dense: pixels in a meter. soil: where it needs clearing at all, as boxes of the map. Everywhere, if left out. half: numbers finer than 256 steps, for `way`. */
export interface Ground {
  /** What can be finished as one, if there are several: its number, and its box of the map. */
  parts?: Map<number, number[]>;
  kind: Kind;
  dense: number;
  enough: number;
  soil?: number[][];
  name: string;
  half?: boolean;
}
const LAWN: Ground = { kind: GRASS, dense: 27, enough: ENOUGH, name: 'cut grass' };

/** Makes grass shorter in the map, and never longer. It leaves the stripes alone. */
function rising(vertex: any) {
  const soft: any = new THREE.NodeMaterial();
  soft.side = THREE.DoubleSide;
  soft.depthTest = soft.depthWrite = false;
  soft.transparent = true;
  soft.blending = THREE.CustomBlending;
  soft.blendEquation = soft.blendEquationAlpha = THREE.MaxEquation;
  soft.blendSrc = soft.blendDst = THREE.OneFactor;
  soft.vertexNode = vertex;
  soft.fragmentNode = vec4(0, 0, varying(attribute('much', 'float')), 1);
  return soft;
}

export interface Strip {
  was: number[][];
  now: number[][];
  way: number[];
  /** How short it still is: 1 just mown, 0 long. */
  left?: number;
}

export class Cut {
  /** How much has been mown, in square meters. */
  mown = 0;
  /** Counts how often the whole lawn was set anew. Such a change is nobody's work. */
  told = 0;
  /** Where the mower stands: x and y of the house, and the way it faces. Grass under it is dark. */
  readonly over: any = uniform(new THREE.Vector4(1e4, 1e4, 1, 0));
  private target: THREE.RenderTarget;
  private scene = new THREE.Scene();
  private camera = new THREE.OrthographicCamera();
  private geo = new THREE.BufferGeometry();
  private room = 0;
  private fresh = true;
  private short: Uint8Array;
  private nx: number;
  private ny: number;
  private cell: number;
  private limit: number;

  /** own: the edge of our lot. The neighbors mow theirs all the time, so everything beyond it stays short, with faint stripes, and no mower changes it (owner). */
  constructor(
    readonly area: number[],
    private open: (x: number, y: number) => boolean,
    private ground = LAWN,
    own?: number[][],
  ) {
    const CELL = (this.cell = ground.kind.cell);
    this.limit = (1 - ground.kind.counts) * 255 + 0.5;
    const [x0, y0, x1, y1] = area;
    const w = Math.min(4096, Math.round((x1 - x0) * ground.dense));
    const h = Math.round((w * (y1 - y0)) / (x1 - x0));
    this.nx = Math.ceil((x1 - x0) / CELL);
    this.ny = Math.ceil((y1 - y0) / CELL);
    this.short = new Uint8Array(this.nx * this.ny);
    this.target = new THREE.RenderTarget(w, h, {
      depthBuffer: false,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      generateMipmaps: false,
      ...(ground.half ? { type: THREE.HalfFloatType } : {}),
    });
    this.target.texture.name = ground.name;
    const m: any = new THREE.NodeMaterial();
    m.side = THREE.DoubleSide;
    m.depthTest = m.depthWrite = false;
    m.blending = THREE.NoBlending;
    this.fit(1);
    m.vertexNode = vec4(
      positionGeometry.x
        .sub(x0)
        .div(x1 - x0)
        .mul(2)
        .sub(1),
      float(1).sub(
        positionGeometry.y
          .sub(y0)
          .div(y1 - y0)
          .mul(2),
      ),
      0,
      1,
    );
    m.fragmentNode = vec4(attribute('way', 'vec3').xy.mul(0.5).add(0.5), attribute('way', 'vec3').z, 1);
    this.vertex = m.vertexNode;
    const mesh = new THREE.Mesh(this.geo, m);
    mesh.frustumCulled = false;
    this.scene.add(mesh);
    if (own) this.beyond(own, m.vertexNode);
  }
  private vertex: any;
  private lot: Uint8Array | null = null;
  /** Whether the grass there is ours. */
  ours(x: number, y: number) {
    return (
      !this.lot ||
      !!this.lot[Math.floor((y - this.area[1]) / this.cell) * this.nx + Math.floor((x - this.area[0]) / this.cell)]
    );
  }
  /** Draws the neighbors' lawns into the map, again after every strip, because strips may reach over the edge. */
  private beyond(own: number[][], vertex: any) {
    const [x0, y0, x1, y1] = this.area;
    const { nx, ny, cell } = this;
    const n = own.length;
    const lot = (this.lot = new Uint8Array(nx * ny));
    for (let j = 0; j < ny; j++) {
      const y = y0 + (j + 0.5) * cell;
      const at: number[] = [];
      own.forEach((p, i) => {
        const q = own[(i + 1) % n];
        if (p[1] > y !== q[1] > y) at.push(p[0] + ((q[0] - p[0]) * (y - p[1])) / (q[1] - p[1]));
      });
      at.sort((a, b) => a - b);
      for (let k = 0; k + 1 < at.length; k += 2)
        lot.fill(
          1,
          j * nx + Math.max(0, Math.ceil((at[k] - x0) / cell - 0.5)),
          j * nx + Math.min(nx, Math.max(0, Math.ceil((at[k + 1] - x0) / cell - 0.5))),
        );
    }
    const V = (p: number[]) => new THREE.Vector2(p[0], p[1]);
    const rect = new THREE.Shape(
      [
        [x0, y0],
        [x1, y0],
        [x1, y1],
        [x0, y1],
      ].map(V),
    );
    rect.holes.push(new THREE.Path(own.map(V)));
    const flat: any = new THREE.NodeMaterial();
    flat.side = THREE.DoubleSide;
    flat.depthTest = flat.depthWrite = false;
    flat.blending = THREE.NoBlending;
    flat.vertexNode = vertex;
    const x = varying(positionGeometry.x);
    flat.fragmentNode = vec4(
      0.5,
      clamp(sin(x.mul(Math.PI / 1.05)).mul(9), -1, 1)
        .mul(0.45)
        .add(0.5),
      1,
      1,
    );
    // From the lot line on, our grass gets longer over half a meter
    const turn = Math.sign(
      own.reduce((s, p, i) => {
        const q = own[(i + 1) % n];
        return s + p[0] * q[1] - q[0] * p[1];
      }, 0),
    );
    const inward = own.map((p, i) => {
      const a = own[(i + n - 1) % n];
      const b = own[(i + 1) % n];
      const u = V(p).sub(V(a)).normalize();
      const v = V(b).sub(V(p)).normalize();
      const m = new THREE.Vector2(-u.y - v.y, u.x + v.x).multiplyScalar(turn).normalize();
      const k = Math.max(0.4, m.x * -u.y * turn + m.y * u.x * turn);
      return [p[0] + (m.x * SEAM) / k, p[1] + (m.y * SEAM) / k];
    });
    const at: number[] = [];
    const much: number[] = [];
    own.forEach((p, i) => {
      const k = (i + 1) % n;
      for (const [q, z] of [
        [p, 0.76],
        [own[k], 0.76],
        [inward[k], 0.24],
        [p, 0.76],
        [inward[k], 0.24],
        [inward[i], 0.24],
      ] as [number[], number][]) {
        at.push(q[0], q[1], 0);
        much.push(z);
      }
    });
    const seam = new THREE.BufferGeometry();
    seam.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    seam.setAttribute('much', new THREE.Float32BufferAttribute(much, 1));
    [new THREE.Mesh(new THREE.ShapeGeometry(rect), flat), new THREE.Mesh(seam, rising(vertex))].forEach((mesh, i) => {
      mesh.frustumCulled = false;
      mesh.renderOrder = i + 1;
      this.scene.add(mesh);
    });
  }
  /** Makes room for so many pieces in one go. */
  private fit(n: number) {
    if (n <= this.room) return;
    this.room = n;
    const index = new Uint32Array(n * 6);
    const a = (k: number) => {
      const q = new THREE.BufferAttribute(new Float32Array(n * 4 * k), k);
      q.setUsage(THREE.DynamicDrawUsage);
      return q;
    };
    for (let i = 0; i < n; i++)
      index.set(
        [0, 1, 2, 2, 1, 3].map(v => v + i * 4),
        i * 6,
      );
    this.geo.dispose();
    this.geo.setAttribute('position', a(3));
    this.geo.setAttribute('way', a(3));
    this.geo.setIndex(new THREE.BufferAttribute(index, 1));
  }

  /** The state of the grass at a place of the house, as a node: x and y the way it was mown, z how much. */
  at(p: any) {
    const [x0, y0, x1, y1] = this.area;
    const t = texture(this.target.texture, vec2(p.x.sub(x0).div(x1 - x0), p.y.sub(y0).div(y1 - y0))).level(0);
    return vec4(t.xy.mul(2).sub(1), smoothstep(0.25, 0.75, t.z), 0).xyz;
  }

  /** The color of long and of mown grass, as a factor. Mown grass is lighter and a little yellower, because the pale lower part of the blades shows.
   *  Stripes: grass that leans away from the viewer shows its shiny side, grass that leans toward them its dark tips. A little of that stays from every side, so two stripes next to each other never look the same.
   *  Neighbors differ by a tenth or so: one sees it at the second look, not at the first (owner). */
  shine(cut: any, p: any) {
    const from = p.xy.sub(vec2(cameraPosition.x, cameraPosition.z.negate()));
    const far = length(from).max(0.01);
    const lean = dot(cut.xy, from.div(far))
      .mul(mix(0.09, 0.12, smoothstep(1, 5, far)))
      .add(dot(cut.xy, vec2(0.83, 0.56)).mul(0.055));
    return mix(vec3(1), vec3(...MOWN).mul(lean.add(1)), cut.z);
  }

  /** How much of the sky the mower hides from the ground below it: 1 in the open. */
  shade(p: any) {
    const d = p.xy.sub(this.over.xy);
    const along = dot(d, this.over.zw).abs();
    const side = dot(d, vec2(this.over.w.negate(), this.over.z)).abs();
    return mix(0.22, 1, clamp(smoothstep(0.55, 1.15, along).add(smoothstep(0.3, 0.72, side)), 0, 1));
  }

  private draw(renderer: THREE.WebGPURenderer, what = this.scene) {
    const old = renderer.getRenderTarget();
    const auto = renderer.autoClear;
    renderer.setRenderTarget(this.target);
    renderer.autoClear = false;
    renderer.render(what, this.camera);
    renderer.setRenderTarget(old);
    renderer.autoClear = auto;
  }

  /** Mows pieces of lawn, each from where the blades were to where they are now. Every point is x and y of the house. Returns how much grass fell, in square meters of long grass. */
  mow(renderer: THREE.WebGPURenderer, pieces: Strip[]) {
    if (!pieces.length) return 0;
    this.fit(pieces.length);
    const at = this.geo.getAttribute('position') as THREE.BufferAttribute;
    const ways = this.geo.getAttribute('way') as THREE.BufferAttribute;
    pieces.forEach(({ was, now, way, left = 1 }, k) =>
      [...was, ...now].forEach((p, i) => {
        at.setXYZ(k * 4 + i, p[0], p[1], 0);
        ways.setXYZ(k * 4 + i, way[0], way[1], mark(left));
      }),
    );
    at.needsUpdate = ways.needsUpdate = true;
    this.geo.setDrawRange(0, pieces.length * 6);
    const many = pieces.length * 6;
    if (this.fresh) {
      this.start(renderer);
      this.geo.setDrawRange(0, many);
    }
    this.draw(renderer);
    let fell = 0;
    const [x0, y0] = this.area;
    const CELL = this.cell;
    for (const {
      was: [a, b],
      now: [c, d],
      left = 1,
    } of pieces) {
      const short = Math.max(1, Math.round(left * 255));
      const wide = Math.hypot(d[0] - c[0], d[1] - c[1]);
      const long = Math.max(Math.hypot(c[0] - a[0], c[1] - a[1]), Math.hypot(d[0] - b[0], d[1] - b[1]));
      const n = Math.ceil((wide / CELL) * 1.5);
      const m = Math.ceil((long / CELL) * 1.5);
      for (let i = 0; i <= n; i++)
        for (let j = 0; j <= m; j++) {
          const u = i / n;
          const v = m ? j / m : 1;
          const mid = (k: number) => (a[k] + (b[k] - a[k]) * u) * (1 - v) + (c[k] + (d[k] - c[k]) * u) * v;
          const x = mid(0);
          const y = mid(1);
          const q = Math.floor((y - y0) / CELL) * this.nx + Math.floor((x - x0) / CELL);
          const old = this.short[q];
          if (old === short || old === undefined || !this.ours(x, y) || !this.open(x, y)) continue;
          this.short[q] = short;
          fell += (CELL * CELL * Math.max(0, short - old)) / 255;
          if (!old) this.mown += CELL * CELL;
          const of = this.parts?.[q];
          if (of) this.got[of] += +this.enough(short) - +this.enough(old);
        }
    }
    return fell;
  }
  /** Parts that somebody finished: how short all of it is since, how far the rest has faded, from 0 to 1, and how many rows of it are written down. */
  private whole = new Map<number, { left: number; k: number; seconds: number; row: number }>();
  private quads: THREE.BufferGeometry | null = null;
  private over2 = new THREE.Scene();
  private wait = 0;
  /** All that counts of a part is done, so the places that were missed fade away, too. left: how short it still is. soon: nobody watches it. */
  finish(part: number, left = 1, soon = false) {
    const parks = !this.ground.parts && part === PARKED;
    if (!this.ground.parts && part === ALL && !this.finished(ALL)) this.whole.delete(PARKED);
    this.whole.set(part, { left, k: parks ? 1 : 0, seconds: soon ? AT_ONCE : FADE, row: 0 });
    this.wait = 0;
  }
  /** Whether a part was finished and still counts as done. */
  finished(part: number) {
    const w = this.whole.get(part);
    return !!w && this.enough(Math.round(w.left * 255));
  }
  /** Lets the rest of finished parts fade, for everybody the same. */
  tick(renderer: THREE.WebGPURenderer, dt: number) {
    const now = [...this.whole].filter(([, w]) => w.k < 1);
    if (!now.length) return;
    for (const [, w] of now) w.k = Math.min(1, w.k + dt / w.seconds);
    if ((this.wait -= dt) > 0 && now.every(([, w]) => w.k < 1)) return;
    this.wait = 0.05;
    if (this.fresh) this.start(renderer, true);
    const { area, cell, nx, ny } = this;
    const at: number[] = [];
    const much: number[] = [];
    for (const [part, w] of now) {
      const [x0, y0, x1, y1] = this.ground.parts?.get(part) ?? area;
      const z = mark(w.left * w.k * w.k * (3 - 2 * w.k));
      for (const [x, y] of [
        [x0, y0],
        [x1, y0],
        [x0, y1],
        [x0, y1],
        [x1, y0],
        [x1, y1],
      ]) {
        at.push(x, y, 0);
        much.push(z);
      }
      // The raster follows row by row, because asking what is lawn takes a moment.
      const col = (x: number) => Math.min(nx, Math.max(0, Math.floor((x - area[0]) / cell)));
      const row = (y: number) => Math.min(ny, Math.max(0, Math.floor((y - area[1]) / cell)));
      const first = row(y0);
      const last = Math.ceil((row(y1) - first) * w.k);
      const short = Math.max(1, Math.round(w.left * 255));
      for (; w.row < last; w.row++)
        for (let i = col(x0), j = first + w.row; i < col(x1); i++) {
          const q = j * nx + i;
          const old = this.short[q];
          const x = area[0] + (i + 0.5) * cell;
          const y = area[1] + (j + 0.5) * cell;
          if (old >= short || !this.ours(x, y) || !this.open(x, y)) continue;
          this.short[q] = short;
          const of = this.parts?.[q];
          if (of) this.got[of] += +this.enough(short) - +this.enough(old);
        }
    }
    if (!this.quads) {
      const m = rising(this.vertex);
      this.quads = new THREE.BufferGeometry();
      const o = new THREE.Mesh(this.quads, m);
      o.frustumCulled = false;
      this.over2.add(o);
    }
    this.quads.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    this.quads.setAttribute('much', new THREE.Float32BufferAttribute(much, 1));
    this.draw(renderer, this.over2);
  }
  private parts: Uint8Array | null = null;
  private all: number[] = [];
  private got: number[] = [];
  /** Whether this still counts as mown. */
  private enough(short: number) {
    return short > this.limit;
  }
  /** Whether it is known what counts. */
  get known() {
    return !!this.parts;
  }
  private marks: Uint8Array | null = null;
  /** Finds out for so many milliseconds which part of the lawn counts. What is already mown there counts too. */
  count(reach: Reach, ms: number) {
    this.marks ??= new Uint8Array(this.short.length);
    if (reach.mark(this.marks, this.nx, this.area, this.cell, this.open, ms)) {
      this.counts(this.marks);
      this.marks = null;
    }
  }
  /** The same for several parts at once: a number from 1 on for every cell that counts, row by row. */
  counts(ours: Uint8Array) {
    this.parts = ours;
    this.all = [];
    this.got = [];
    for (let q = 0; q < ours.length; q++)
      if (ours[q]) {
        const of = ours[q];
        this.all[of] = (this.all[of] ?? 0) + 1;
        this.got[of] = (this.got[of] ?? 0) + +this.enough(this.short[q]);
      }
  }
  get raster() {
    return { nx: this.nx, ny: this.ny, cell: this.cell };
  }
  /** How much of the lawn is done, from 0 to 1, or null before that is known. */
  get share() {
    return this.part(1);
  }
  part(of: number) {
    return this.all[of]
      ? this.finished(of)
        ? 1
        : Math.min(1, this.got[of] / this.all[of] / this.ground.enough)
      : null;
  }
  /** Some of the places of a part that are not done yet, scattered, and always the same ones: x and y of the map. */
  missing(of: number, most: number) {
    const all: number[] = [];
    const any = (q: number, k: number) => (q * k) % 1;
    if (this.parts)
      for (let q = 0; q < this.parts.length; q++) if (this.parts[q] === of && !this.enough(this.short[q])) all.push(q);
    return all
      .filter(q => any(q, 0.6180339) < most / all.length)
      .slice(0, most)
      .map(q => [
        this.area[0] + ((q % this.nx) + any(q, 0.7548777)) * this.cell,
        this.area[1] + (Math.floor(q / this.nx) + any(q, 0.5698403)) * this.cell,
      ]);
  }
  /** How much there is to mow, in square meters. */
  get size() {
    return (this.all[1] ?? 0) * this.cell ** 2;
  }
  /** Whether the grass here counts as mown. */
  isShort(x: number, y: number) {
    return (
      !this.ours(x, y) ||
      this.enough(
        this.short[Math.floor((y - this.area[1]) / this.cell) * this.nx + Math.floor((x - this.area[0]) / this.cell)] ??
          0,
      )
    );
  }

  /** All of it mown, in straight stripes from the house to the woods. */
  tidy(renderer: THREE.WebGPURenderer) {
    const [x0, y0, x1, y1] = this.area;
    const wide = this.ground.kind.half * 1.9;
    const all: Strip[] = [];
    for (let x = x0, k = 1; x < x1; x += wide, k = -k)
      all.push({
        was: [
          [x, y0],
          [x + wide, y0],
        ],
        now: [
          [x, y1],
          [x + wide, y1],
        ],
        way: [0, k],
      });
    this.start(renderer);
    this.mow(renderer, all);
  }

  /** The map before anybody mows: the neighbors' lawns are short from the start. */
  ready(renderer: THREE.WebGPURenderer) {
    if (this.fresh) this.start(renderer);
  }
  /** Nothing is mown yet. The map starts out without a direction. */
  start(renderer: THREE.WebGPURenderer, keep = false) {
    if (!keep) this.whole.clear();
    this.short.fill(0);
    this.mown = 0;
    this.got = this.got.map(() => 0);
    this.told++;
    const old = renderer.getRenderTarget();
    const color = renderer.getClearColor(new THREE.Color() as any);
    const alpha = renderer.getClearAlpha();
    renderer.setRenderTarget(this.target);
    renderer.setClearColor(new THREE.Color().setRGB(0.5, 0.5, this.ground.soil ? 1 : 0), 1);
    renderer.clear();
    renderer.setRenderTarget(old);
    renderer.setClearColor(color, alpha);
    this.fresh = false;
    if (this.ground.soil) {
      this.mow(
        renderer,
        this.ground.soil.map(([x0, y0, x1, y1]) => ({
          was: [
            [x0, y0],
            [x1, y0],
          ],
          now: [
            [x0, y1],
            [x1, y1],
          ],
          way: [0, 0],
          left: 0,
        })),
      );
      this.short.fill(0);
      this.mown = 0;
    }
    if (this.lot) {
      this.geo.setDrawRange(0, 0);
      this.draw(renderer);
    }
  }
}
