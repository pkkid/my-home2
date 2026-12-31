// What grows in our lawn when nobody mows it: dandelions, first yellow and later white puffs, and tiny violets low in the grass. Every plant has its fixed place, worked out from the
// position alone, and shows as much as the grass around it has grown. So a mown strip has none, and nothing about them needs to be kept or told to anybody.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import { touch } from './controls';
import { EARLY, HIGH, LOW } from '../../server/lawn';
import type { Cut } from './cut';
import type { Grass } from './grass';
import type { Room } from './materials';
import { foliage } from './plants';
import type { Sky } from './sky';
import { tsl } from './tsl';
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
  smoothstep,
  varying,
  vec2,
  vec3,
  vec4,
} = tsl;

const FAR = touch ? 9 : 15;
const SWAY: Sway = { stem: 0.4, speed: 0.75 }; // meters around the visitor
/** Parts of a plant. LEAF stays on the ground, STEM reaches up to the head, YELLOW is the flower, PUFF comes after it, LOW ones are the violets. */
const LEAF = 0;
const STEM = 1;
const YELLOW = 2;
const PUFF = 3;
const LOW_ONE = 4;

const hash = (x: number, y: number, k: number) => {
  let h = Math.imul((x * 374761393 + y * 668265263 + k * 1274126177) | 0, 1103515245);
  h = Math.imul(h ^ (h >>> 15), 2246822519);
  h = Math.imul(h ^ (h >>> 13), 3266489917);
  return ((h ^ (h >>> 16)) >>> 0) / 2 ** 32;
};
/** Soft hills and valleys from 0 to 1, for patches. */
const patchy = (x: number, y: number, k: number) => {
  const i = Math.floor(x);
  const j = Math.floor(y);
  const s = (t: number) => t * t * (3 - 2 * t);
  const u = s(x - i);
  const v = s(y - j);
  const a = (p: number, q: number) => hash(i + p, j + q, k);
  return (a(0, 0) * (1 - u) + a(1, 0) * u) * (1 - v) + (a(0, 1) * (1 - u) + a(1, 1) * u) * v;
};

/** Triangles of one plant. at: the point of the part, up: its height as a share of the stem. */
class Build {
  P: number[] = [];
  N: number[] = [];
  C: number[] = [];
  T: number[] = [];
  private seed: number;
  constructor(seed: number) {
    this.seed = seed;
  }
  rnd = () => (this.seed = (this.seed * 48271) % 2147483647) / 2147483647;
  /** tag: which part, and how high up the stem it sits. */
  tri(part: number, up: number, color: string, p: number[][], n: number[] | null = null, shades = [1, 1, 1]) {
    const [a, b, c] = p.map(q => new THREE.Vector3(...q));
    const m = n ? new THREE.Vector3(...n) : b.clone().sub(a).cross(c.clone().sub(a));
    if (!n && m.z < 0) m.negate();
    m.normalize();
    const k = new THREE.Color(color);
    [a, b, c].forEach((q, i) => {
      this.P.push(q.x, q.y, q.z);
      this.N.push(m.x, m.y, m.z);
      this.C.push(k.r * shades[i], k.g * shades[i], k.b * shades[i]);
      this.T.push(part, up);
    });
  }
  get geometry() {
    const g = new THREE.InstancedBufferGeometry();
    const f = (a: number[], k: number) => new THREE.BufferAttribute(new Float32Array(a), k);
    g.setAttribute('position', f(this.P, 3));
    g.setAttribute('normal', f(this.N, 3));
    g.setAttribute('color', f(this.C, 3));
    g.setAttribute('part', f(this.T, 2));
    return g;
  }
}

function dandelion() {
  const b = new Build(17);
  const { rnd } = b;
  for (let i = 0; i < 6; i++) {
    // toothed leaves, flat around the root
    const a = i * 1.047 + rnd() * 0.5;
    const l = 0.09 + rnd() * 0.05;
    const [c, s] = [Math.cos(a), Math.sin(a)];
    const at = (u: number, v: number, z: number) => [c * u * l - s * v * l, s * u * l + c * v * l, z];
    const rise = (u: number) => 0.004 + 0.05 * u * (1.25 - u);
    let last: number[][] | null = null;
    for (const [u, w] of [
      [0, 0.03],
      [0.35, 0.1],
      [0.4, 0.05],
      [0.68, 0.15],
      [0.74, 0.08],
      [0.9, 0.12],
      [1, 0],
    ]) {
      const row = [at(u, -w, rise(u)), at(u, w, rise(u))];
      if (last) {
        b.tri(LEAF, 0, '#4f7a2c', [last[0], row[0], last[1]], null, [0.85, 1, 0.85]);
        b.tri(LEAF, 0, '#5a8733', [last[1], row[0], row[1]], null, [0.85, 1, 1]);
      }
      last = row;
    }
  }
  for (let k = 0; k < 3; k++)
    for (let j = 0; j < 3; j++) {
      const a = k * 2.094;
      const d = a + 2.094;
      const r = 0.0018;
      const q = (t: number, u: number) => [Math.cos(t) * r, Math.sin(t) * r, u];
      const n = [Math.cos(a + 1.05), Math.sin(a + 1.05), 0.2];
      b.tri(STEM, 0, '#8f9a58', [q(a, j / 3), q(d, j / 3), q(d, (j + 1) / 3)], n);
      b.tri(STEM, 0, '#8f9a58', [q(a, j / 3), q(d, (j + 1) / 3), q(a, (j + 1) / 3)], n);
    }
  // The flower: rings of narrow petals, the inner ones steeper and darker
  for (const [ring, n, r, z, color] of [
    [0, 14, 0.021, 0.002, '#f7cf17'],
    [1, 11, 0.0165, 0.0065, '#f9c80e'],
    [2, 7, 0.0095, 0.0098, '#eda806'],
  ] as [number, number, number, number, string][])
    for (let i = 0; i < n; i++) {
      const a = ((i + ring * 0.5) / n) * 6.2832 + rnd() * 0.12;
      const w = 0.27 + ring * 0.13;
      const R = r * (0.9 + rnd() * 0.2);
      const dir = [Math.cos(a) * 0.45, Math.sin(a) * 0.45, 0.9];
      b.tri(
        YELLOW,
        1,
        color,
        [
          [0, 0, 0.001 + ring * 0.0022],
          [Math.cos(a - w) * R, Math.sin(a - w) * R, z],
          [Math.cos(a + w) * R, Math.sin(a + w) * R, z],
        ],
        dir,
        [0.8, 1.05, 1],
      );
    }
  for (let i = 0; i < 6; i++) {
    const a = i * 1.047;
    const d = a + 1.047;
    b.tri(
      YELLOW,
      1,
      '#6f8a3c',
      [
        [0, 0, -0.009],
        [Math.cos(a) * 0.007, Math.sin(a) * 0.007, 0.001],
        [Math.cos(d) * 0.007, Math.sin(d) * 0.007, 0.001],
      ],
      [Math.cos(a), Math.sin(a), -0.3],
    );
  }
  // The puff: a ball of tiny white umbrellas, each on its thread, around a brown middle
  const M = 0.021;
  const many = 58;
  for (let i = 0; i < many; i++) {
    const z = 1 - ((i + 0.5) / many) * 1.86;
    const t = i * 2.39996;
    const r = Math.sqrt(1 - z * z);
    const n = new THREE.Vector3(r * Math.cos(t), r * Math.sin(t), z);
    const u = new THREE.Vector3(-n.y, n.x, 0.01).normalize();
    const v = n.clone().cross(u);
    const q = n.clone().multiplyScalar(M * (0.93 + rnd() * 0.12));
    const turn = rnd() * 2.1;
    const tip = (k: number, s = 0.0068) =>
      q
        .clone()
        .addScaledVector(u, Math.cos(turn + k * 2.094) * s)
        .addScaledVector(v, Math.sin(turn + k * 2.094) * s)
        .toArray();
    b.tri(PUFF, 1, '#f4f4ef', [tip(0), tip(1), tip(2)], n.toArray());
    if (i % 4 === 1)
      b.tri(
        PUFF,
        1,
        '#cfcdc2',
        [
          q.toArray(),
          n.clone().multiplyScalar(0.003).addScaledVector(u, 0.0004).toArray(),
          n.clone().multiplyScalar(0.003).addScaledVector(u, -0.0004).toArray(),
        ],
        n.toArray(),
      );
  }
  for (let i = 0; i < 8; i++) {
    const a = (i >> 1) * 1.571;
    const d = a + 1.571;
    const z = i % 2 ? 0.0036 : -0.0036;
    const o = 0.0034;
    b.tri(
      PUFF,
      1,
      '#7a6242',
      [
        [0, 0, z],
        [Math.cos(a) * o, Math.sin(a) * o, 0],
        [Math.cos(d) * o, Math.sin(d) * o, 0],
      ],
      [Math.cos(a + 0.8), Math.sin(a + 0.8), i % 2 ? 0.7 : -0.7],
    );
  }
  return b.geometry;
}

/** A handful of violets that grow together. */
function violets() {
  const b = new Build(5);
  const { rnd } = b;
  for (let f = 0; f < 9; f++) {
    const a = rnd() * 6.28;
    const d = Math.sqrt(rnd()) * 0.13;
    const [x, y] = [Math.cos(a) * d, Math.sin(a) * d];
    const high = 0.75 + rnd() * 0.3;
    const way = rnd() * 6.28;
    const tone = ['#8446b4', '#9254c6', '#a068d2'][f % 3];
    const [c, s] = [Math.cos(way), Math.sin(way)];
    const big = 0.0115 + rnd() * 0.003;
    b.tri(
      LOW_ONE,
      high,
      '#5b7f35',
      [
        [x - 0.0007, y, 0],
        [x + 0.0007, y, 0],
        [x, y, high],
      ],
      [0, -0.7, 0.7],
    );
    // Five petals, tipped toward the side: two up, two aside, a wide one below
    for (const [t, w, l] of [
      [0.45, 0.42, 1],
      [-0.45, 0.42, 1],
      [1.65, 0.4, 0.95],
      [-1.65, 0.4, 0.95],
      [3.14, 0.55, 1.15],
    ]) {
      const p = (g: number, r: number) => {
        const u = Math.sin(g) * r * big;
        const v = Math.cos(g) * r * big;
        return [x + s * u + c * v * 0.75, y - c * u + s * v * 0.75, high + v * 0.6];
      };
      const n = [-c * 0.5, -s * 0.5, 0.85];
      b.tri(LOW_ONE, high, tone, [p(0, 0), p(t - w, l * 0.85), p(t, l)], n, [1.5, 1, 1]);
      b.tri(LOW_ONE, high, tone, [p(0, 0), p(t, l), p(t + w, l * 0.85)], n, [1.5, 1, 1]);
    }
    b.tri(
      LOW_ONE,
      high,
      '#f0d050',
      [
        [x - 0.0014, y - 0.0014, high + 0.001],
        [x + 0.0014, y - 0.0014, high + 0.001],
        [x, y + 0.0018, high + 0.0016],
      ],
      [0, 0, 1],
    );
  }
  for (let i = 0; i < 9; i++) {
    const a = i * 0.7;
    const d = 0.03 + rnd() * 0.09;
    const [x, y, r] = [Math.cos(a) * d, Math.sin(a) * d, 0.012 + rnd() * 0.007];
    const h = 0.35 + rnd() * 0.2;
    for (let k = 0; k < 5; k++) {
      const g = (o: number) => [x + Math.cos(a + o * 1.13 + 0.4) * r, y + Math.sin(a + o * 1.13 + 0.4) * r, h + 0.004];
      b.tri(LOW_ONE, h, '#3f6b2a', [[x, y, h], g(k), g(k + 1)], [0.1, 0, 1], [0.8, 1, 1]);
    }
  } // round leaves
  return b.geometry;
}

interface Kind {
  geo: THREE.InstancedBufferGeometry;
  mesh: THREE.Mesh;
  at: THREE.InstancedBufferAttribute;
  spots: Float32Array;
}

export class Weeds {
  readonly group = new THREE.Group();
  private kinds: Kind[] = [];

  constructor(
    own: number[][],
    grass: Grass,
    private cut: Cut,
    sky: Sky,
    room: Room,
    wind: Wind,
    share: number,
  ) {
    const X = own.map(p => p[0]);
    const Y = own.map(p => p[1]);
    const few = touch ? 0.3 : 0.55 + 0.45 * share;
    // Mostly in patches, a few everywhere, never at the very edge of the lawn
    const spots = (cell: number, k: number, size: number, many: number) => {
      const out: number[] = [];
      for (let i = Math.floor(Math.min(...X) / cell); i * cell < Math.max(...X); i++)
        for (let j = Math.floor(Math.min(...Y) / cell); j * cell < Math.max(...Y); j++) {
          const q = patchy((i * cell) / size, (j * cell) / size, k);
          const chance = many * few * (0.06 + 1.5 * Math.max(0, q - 0.42));
          if (hash(i, j, k + 1) > chance) continue;
          const x = (i + hash(i, j, k + 2)) * cell;
          const y = (j + hash(i, j, k + 3)) * cell;
          if (
            cut.ours(x, y) &&
            [
              [0, 0],
              [0.1, 0],
              [-0.1, 0],
              [0, 0.1],
              [0, -0.1],
            ].every(([u, v]) => grass.open(x + u, y + v))
          )
            out.push(x, y, grass.height(x, y), hash(i, j, k + 4));
        }
      return new Float32Array(out);
    };
    const look = this.look(cut, sky, room, wind);
    for (const [name, geo, all] of [
      ['dandelions', dandelion(), spots(0.36, 11, 3.4, 0.9)],
      ['violets', violets(), spots(0.45, 41, 2.6, 0.8)],
    ] as [string, THREE.InstancedBufferGeometry, Float32Array][]) {
      const at = new THREE.InstancedBufferAttribute(new Float32Array(all.length), 4);
      at.setUsage(THREE.DynamicDrawUsage);
      geo.setAttribute('spot', at);
      geo.instanceCount = 0;
      const mesh = new THREE.Mesh(geo, look);
      mesh.name = name;
      mesh.frustumCulled = false;
      mesh.layers.set(NEAR_LAYER);
      mesh.userData.role = 'plant';
      this.group.add(mesh);
      this.kinds.push({ geo, mesh, at, spots: all });
    }
  }

  private look(cut: Cut, sky: Sky, room: Room, wind: Wind) {
    const m: any = new THREE.NodeMaterial();
    m.side = THREE.DoubleSide;
    m.name = 'weeds';
    const spot = attribute('spot', 'vec4');
    const part = attribute('part', 'vec2');
    const p = attribute('position', 'vec3');
    const n = attribute('normal', 'vec3');
    const a = spot.w.mul(6.2832);
    const turn = (v: any) => vec2(v.x.mul(a.cos()).sub(v.y.mul(a.sin())), v.x.mul(a.sin()).add(v.y.mul(a.cos())));
    const is = (k: number) => smoothstep(0.6, 0.4, part.x.sub(k).abs());
    m.positionNode = Fn(() => {
      const t = float(1).sub(cut.at(spot.xy).z).toVar();
      const own = spot.w;
      const two = spot.w.mul(37).fract();
      const three = spot.w.mul(91).fract(); // how far the grass here has grown: 1 after two weeks
      // the foot of a violet stays on the ground, see z
      const from = mix(0.26, 0.72, own.mul(23).fract()).toVar();
      const turns = from.add(mix(0.16, 0.85, two)).toVar();
      const old = smoothstep(turns, turns.add(0.05), t).toVar();
      const grass = t
        .mul(t.mul(-EARLY).add(1 + EARLY))
        .mul(HIGH - LOW)
        .add(LOW)
        .toVar();
      const stem = grass
        .mul(mix(0.85, 1.12, three))
        .add(0.015)
        .mul(old.mul(0.2).add(1))
        .mul(smoothstep(from.sub(0.06), from.add(0.03), t))
        .toVar();
      const rose = smoothstep(0.12, 0.45, t).mul(mix(0.7, 1.2, two));
      const head = smoothstep(from.sub(0.01), from.add(0.05), t).toVar();
      const low = smoothstep(from.mul(0.75).sub(0.03), from.mul(0.75).add(0.08), t);
      const rise = grass.mul(mix(0.8, 0.98, three));
      const size = is(LEAF)
        .mul(rose)
        .add(is(STEM).mul(smoothstep(0, 0.01, stem)))
        .add(
          is(YELLOW)
            .mul(head)
            .mul(old.oneMinus())
            .mul(mix(0.85, 1.15, two)),
        )
        .add(
          is(PUFF)
            .mul(old)
            .mul(mix(0.85, 1.15, two)),
        )
        .add(is(LOW_ONE).mul(low))
        .toVar();
      const far = length(spot.xy.sub(vec2(cameraPosition.x, cameraPosition.z.negate())));
      size.mulAssign(smoothstep(FAR, FAR * 0.78, far));
      // Far away a small head would flicker, so it gets a little larger there
      const wide = size.mul(
        smoothstep(4, FAR, far)
          .mul(is(YELLOW).add(is(PUFF)))
          .mul(0.6)
          .add(1),
      );
      const up = is(STEM).mul(p.z).add(is(YELLOW)).add(is(PUFF)).toVar();
      const lean = turn(vec2(two.sub(0.5), three.sub(0.5)))
        .mul(stem)
        .mul(0.5)
        .mul(up.mul(up));
      const xy = turn(p.xy).mul(wide).add(lean).toVar();
      const z = is(STEM)
        .mul(p.z)
        .mul(stem)
        .mul(size)
        .add(is(LEAF).mul(p.z).mul(size).mul(t.mul(1.4).add(0.6)))
        .add(
          is(YELLOW)
            .add(is(PUFF))
            .mul(stem.add(p.z.mul(wide))),
        )
        .add(
          is(LOW_ONE)
            .mul(
              part.y
                .mul(rise)
                .add(p.z.sub(part.y))
                .mul(smoothstep(0.02, 0.05, p.z)),
            )
            .mul(size),
        );
      const at = vec3(spot.x.add(xy.x), spot.z.add(z).sub(0.004), spot.y.add(xy.y).negate());
      const root = vec3(spot.x, spot.z, spot.y.negate());
      return at.add(
        wind
          .move(
            root,
            root,
            float(0),
            vec4(0, own, 0, 0),
            vec4(up.add(is(LOW_ONE).mul(part.y).mul(0.7)).pow(1.6), 0, 0, 0),
            vec3(0),
            stem.max(0.04),
            SWAY,
          )
          .mul(size),
      );
    })();
    const t2 = turn(n.xy);
    const n3 = varying(vec3(t2.x, n.z, t2.y.negate()));
    const c = varying(attribute('color', 'vec3'));
    const light = varying(is(PUFF).add(is(YELLOW)).add(is(STEM).mul(p.z)).add(is(LOW_ONE).mul(0.6)));
    m.fragmentNode = foliage(sky, room, {
      color: c.mul(mix(0.62, 0.95, clamp(light, 0, 1))),
      normal: normalize(mix(normalize(n3).mul(faceDirection), vec3(0, 1, 0), 0.4)),
      open: mix(0.45, 1, clamp(light, 0, 1)),
      thick: float(0.35),
      gloss: 0.3,
    });
    return m;
  }

  /** Lists the plants near the visitor that are in view. Where the grass still counts as mown, none has grown back yet. */
  update(camera: THREE.PerspectiveCamera) {
    const { x, z } = camera.position;
    const e = camera.matrixWorld.elements;
    const [fx, fz] = [-e[8], -e[10]];
    const l = Math.hypot(fx, fz);
    const wide = l > 0.5; // looking down, everything around counts
    for (const { geo, mesh, at, spots } of this.kinds) {
      const out = at.array as Float32Array;
      let n = 0;
      for (let i = 0; i < spots.length; i += 4) {
        const dx = spots[i] - x;
        const dz = -spots[i + 1] - z;
        if (dx * dx + dz * dz > FAR * FAR || (wide && dx * fx + dz * fz < -1.5 * l)) continue;
        if (this.cut.isShort(spots[i], spots[i + 1])) continue;
        out.set(spots.subarray(i, i + 4), n * 4);
        n++;
      }
      geo.instanceCount = n;
      mesh.visible = n > 0;
      at.clearUpdateRanges();
      at.addUpdateRange(0, n * 4);
      at.needsUpdate = true;
    }
  }
  get triangles() {
    return this.kinds.reduce((s, k) => s + (k.geo.instanceCount * k.geo.getAttribute('position').count) / 3, 0);
  }
}
