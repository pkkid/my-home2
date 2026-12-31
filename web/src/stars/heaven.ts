// The night sky through the telescope. It is a picture of its own, and the house is not drawn while somebody looks at it.
// The stars are real ones (README.md), for a mid-May evening at 10 pm. The faint ones that show up only close by are made from numbers, always the same.
import * as THREE from 'three/webgpu';
import { tsl } from '../engine/tsl';
import names from './names.json';
import moonUrl from './moon.webp';
import starsUrl from './stars.bin?url';
const {
  Fn,
  attribute,
  dot,
  exp,
  float,
  floor,
  fract,
  interleavedGradientNoise,
  length,
  max,
  min,
  mix,
  normalize,
  pass,
  positionGeometry,
  pow,
  screenCoordinate,
  sin,
  smoothstep,
  sqrt,
  step,
  texture,
  uniform,
  varying,
  vec2,
  vec3,
  vec4,
} = tsl;

const RAD = Math.PI / 180;
const DOTS = 4200;
const WIDE = 40; // the widest view, in degrees
const MOON = 0.27;
const JUPITER = 0.0098;
const SATURN = 0.0043;
const RING = 0.017;
const GLOBE = 0.16; // radius in degrees. The planets and the ring are 1.6 times as large as they really look, so that there is something to see
const TILT = 0.36; // how far Saturn's rings are open
/** Moons: how many planet radii they are away, to the right and up, and their brightness. */
const MOONS = {
  jupiter: [
    [-4.6, -0.12, 5.6],
    [8.2, 0.2, 5.9],
    [-13.4, -0.36, 5.2],
    [21.5, 0.55, 6.2],
  ],
  saturn: [
    [-15.5, 2.6, 8.8],
    [6.9, -1.7, 10],
    [4.6, 1.3, 10.6],
  ],
};

const vector = (alt: number, az: number) => {
  const a = alt * RAD;
  const d = az * RAD;
  const c = Math.cos(a);
  return new THREE.Vector3(-c * Math.sin(d), -c * Math.cos(d), Math.sin(a));
}; // in house axes
/** The color of a star from its B-V number: how its light divides over red, green, and blue. */
function tint(bv: number): [number, number, number] {
  const t = 4600 * (1 / (0.92 * bv + 1.7) + 1 / (0.92 * bv + 0.62));
  const k = t / 100;
  const c = (v: number) => Math.min(1, Math.max(0.02, v / 255)) ** 2.2;
  const rgb =
    k <= 66
      ? [255, 99.47 * Math.log(k) - 161.12, k <= 19 ? 0 : 138.52 * Math.log(k - 10) - 305.04]
      : [329.7 * (k - 60) ** -0.1332, 288.12 * (k - 60) ** -0.0755, 255];
  const [r, g, b] = rgb.map(c);
  const l = 0.3 * r + 0.5 * g + 0.2 * b;
  return [r / l, g / l, b / l];
}
/** Numbers from 0 to 1 that belong to a place in the sky. */
function chance(i: number, j: number, k: number) {
  let h = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ Math.imul(k, 2147483647);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h = Math.imul(h ^ (h >>> 16), 2246822519);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
}

/** Reads stars.bin, see make.py. */
async function catalog() {
  const r = await fetch(starsUrl);
  if (!r.ok || !r.body) throw new Error(`stars: ${r.status}`);
  let b = new Uint8Array(await r.arrayBuffer());
  if (b[0] === 0x1f && b[1] === 0x8b)
    b = new Uint8Array(
      await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(),
    ); // some servers unpack it on the way
  const n = new DataView(b.buffer).getUint32(0, true);
  const at = (p: number, i: number) => b[4 + p * n + i];
  const place = new Float32Array(n * 4);
  const color = new Float32Array(n * 3);
  let h = 0;
  for (let i = 0; i < n; i++) {
    h += at(0, i) | (at(1, i) << 8) | (at(2, i) << 16);
    const d = at(3, i) | (at(4, i) << 8) | (at(5, i) << 16);
    const v = vector((h / (2 ** 24 - 1)) * 90, (d / (2 ** 24 - 1)) * 360);
    place.set([v.x, v.y, v.z, at(6, i) * 0.04 - 2], i * 4);
    color.set(tint(at(7, i) * 0.01 - 0.4), i * 3);
  }
  return { n, place, color };
}

const hash = Fn(([p]: any[]) => fract(sin(dot(p, vec2(127.1, 311.7))).mul(43758.5453)));
const noise = Fn(([p]: any[]) => {
  const i = floor(p);
  const f = fract(p);
  const k = f.mul(f).mul(float(3).sub(f.mul(2)));
  return mix(
    mix(hash(i), hash(i.add(vec2(1, 0))), k.x),
    mix(hash(i.add(vec2(0, 1))), hash(i.add(vec2(1, 1))), k.x),
    k.y,
  );
});

export class Heaven {
  /** Where the middle of the view is, and how much of the sky it shows from top to bottom, in degrees. The direction counts from north by east. */
  alt = 40;
  az = 133;
  fov = WIDE;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera();
  private pipeline: any;
  private time = 0;
  private seen = '';
  private ahead = uniform(new THREE.Vector3());
  private right = uniform(new THREE.Vector3());
  private up = uniform(new THREE.Vector3());
  private half = uniform(new THREE.Vector2());
  private pixel = uniform(new THREE.Vector2());
  private grain = uniform(1);
  private zero = uniform(2);
  private clock = uniform(0);
  private near = uniform(0);
  private spread = uniform(1);
  private moon = uniform(new THREE.Vector3());
  private spots = {
    moon: uniform(new THREE.Vector3()),
    jupiter: uniform(new THREE.Vector3()),
    saturn: uniform(new THREE.Vector3()),
    ring: uniform(new THREE.Vector3()),
    globe: uniform(new THREE.Vector3()),
  };
  private dots = {
    place: new THREE.InstancedBufferAttribute(new Float32Array(DOTS * 4), 4),
    color: new THREE.InstancedBufferAttribute(new Float32Array(DOTS * 3), 3),
    geo: null as unknown as THREE.InstancedBufferGeometry,
  };
  private trees!: THREE.Mesh;
  private swarm: { v: THREE.Vector3; mag: number; color: [number, number, number] }[] = [];
  private known: { name: string; v: THREE.Vector3; near: number; wide: number }[] = [];

  /** moonAt: its height and direction in the sky of the house. */
  static async open(renderer: THREE.WebGPURenderer, moonAt: [number, number], calm: boolean) {
    const [stars, moon] = await Promise.all([catalog(), new THREE.TextureLoader().loadAsync(moonUrl)]);
    moon.colorSpace = THREE.SRGBColorSpace;
    moon.anisotropy = 4;
    moon.generateMipmaps = true;
    moon.minFilter = THREE.LinearMipmapLinearFilter;
    return new Heaven(renderer, moonAt, calm, stars, moon);
  }

  private constructor(
    private renderer: THREE.WebGPURenderer,
    private moonAt: [number, number],
    private calm: boolean,
    stars: { n: number; place: Float32Array; color: Float32Array },
    moon: THREE.Texture,
  ) {
    const { jupiter, saturn, globe, ring } = names.things as Record<string, number[]>;
    for (const [n, alt, az, near, wide] of names.shapes as [string, number, number, number, number][])
      this.known.push({ name: n, v: vector(alt, az), near, wide });
    for (const [n, alt, az] of names.stars as [string, number, number][])
      this.known.push({ name: n, v: vector(alt, az), near: 0.045, wide: 0 });
    for (const [n, at, r] of [
      ['The Moon', moonAt, MOON],
      ['Jupiter and its moons', jupiter, 0],
      ['Saturn', saturn, 0],
      ['The Ring Nebula', ring, 0],
      ['The Hercules Cluster', globe, 0.1],
    ] as [string, number[], number][])
      this.known.push({ name: n, v: vector(at[0], at[1]), near: 0.06, wide: r - 1 }); // under 0: large by itself
    this.moon.value.copy(vector(...moonAt));
    this.gather(vector(globe[0], globe[1]));
    this.quad(this.sky(moon), 0);
    this.trees = this.quad(this.treetops(), 2);
    this.scene.add(
      this.points(
        new THREE.InstancedBufferAttribute(stars.place, 4),
        new THREE.InstancedBufferAttribute(stars.color, 3),
        stars.n,
      ),
    );
    for (const a of [this.dots.place, this.dots.color]) a.setUsage(THREE.DynamicDrawUsage);
    const some = this.points(this.dots.place, this.dots.color, 0);
    this.dots.geo = some.geometry as THREE.InstancedBufferGeometry;
    this.scene.add(some);
    this.pipeline = new (THREE as any).RenderPipeline(renderer);
    this.pipeline.outputColorTransform = false;
    const color = (pass as any)(this.scene, this.camera, { samples: 0 }).getTextureNode();
    this.pipeline.outputNode = Fn(() => {
      const c = float(1).sub(exp(color.rgb.max(0).negate()));
      const out = mix(
        c.mul(12.92),
        pow(c.max(1e-5), vec3(1 / 2.4))
          .mul(1.055)
          .sub(0.055),
        step(0.0031308, c),
      );
      return vec4(out.add(interleavedGradientNoise(screenCoordinate.xy).sub(0.5).div(200)), 1);
    })();
  }

  private quad(color: any, order: number, clear = order > 0) {
    const m: any = new THREE.NodeMaterial();
    m.vertexNode = vec4(positionGeometry.xy, 0.5, 1);
    m.fragmentNode = color;
    m.depthTest = m.depthWrite = false;
    m.transparent = clear;
    const o = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m);
    o.frustumCulled = false;
    o.renderOrder = order;
    this.scene.add(o);
    return o;
  }
  /** Place in the picture, where 1 is the tangent of 45 degrees from the middle. */
  private get at() {
    return varying(positionGeometry.xy.mul(this.half));
  }

  private sky(moon: THREE.Texture) {
    const { ahead, right, up, spots, near, grain } = this;
    return Fn(() => {
      const p: any = this.at.toVar();
      const d: any = normalize(ahead.add(right.mul(p.x)).add(up.mul(p.y))).toVar();
      const low = exp(d.z.max(0).mul(-5));
      const c: any = mix(vec3(0.0021, 0.0032, 0.0072), vec3(0.0098, 0.0115, 0.016), low)
        .mul(mix(1, 0.55, near))
        .toVar();
      const far = length(d.sub(this.moon));
      const warm = vec3(1, 0.93, 0.8);
      c.addAssign(
        warm.mul(
          float(0.00004)
            .div(far.mul(far).add(0.0009))
            .add(exp(far.mul(-7)).mul(0.006)),
        ),
      ); // its glow in the air
      const edge = (r: any, size: any) => smoothstep(size, size.negate(), r.sub(1));
      const spot = (s: any) => p.sub(s.xy).div(s.z);
      const soft = (s: any) => grain.div(s.z).max(0.004);
      {
        // the moon, a little tilted, as it is on its way down
        const q = spot(spots.moon).toVar();
        const t = vec2(q.x.mul(0.97).sub(q.y.mul(0.24)), q.x.mul(0.24).add(q.y.mul(0.97)));
        const map = texture(moon, t.div(2.02).add(0.5)).rgb;
        const r = length(q);
        c.assign(mix(c, pow(map, vec3(1.25)).mul(warm).mul(3.4), edge(r, soft(spots.moon))));
        c.addAssign(warm.mul(exp(r.sub(1).max(0).mul(-5)).mul(0.035)).mul(step(1, r)));
      }
      {
        // Jupiter: bands that are a little ragged, and the red spot
        const q = spot(spots.jupiter).mul(vec2(1, 1.069)).toVar();
        const r = length(q);
        const z = sqrt(max(0, float(1).sub(r.mul(r))));
        const lat = q.y.add(
          noise(vec2(q.x.mul(7).add(3), q.y.mul(16)))
            .sub(0.5)
            .mul(0.05),
        );
        const band = (m: number, w: number) => exp(lat.sub(m).div(w).pow(2).negate());
        const belts = band(0.2, 0.085)
          .add(band(-0.2, 0.1).mul(0.95))
          .add(band(0.47, 0.05).mul(0.4))
          .add(band(-0.5, 0.06).mul(0.45))
          .add(smoothstep(0.6, 0.95, lat.abs()).mul(0.55))
          .clamp(0, 1);
        const red = exp(q.sub(vec2(0.34, -0.33)).mul(vec2(5.2, 9.5)).pow(vec2(2)).dot(vec2(1)).negate());
        const face = mix(
          mix(vec3(1, 0.92, 0.78), vec3(0.52, 0.3, 0.17), belts.mul(0.8)),
          vec3(0.75, 0.28, 0.14),
          red.mul(0.75),
        ).mul(z.mul(0.65).add(0.35));
        c.assign(mix(c, face.mul(1.35), edge(r, soft(spots.jupiter))));
      }
      {
        // Saturn: half of the rings behind it, half in front
        const s = spot(spots.saturn);
        const q = vec2(s.x.mul(0.985).add(s.y.mul(0.17)), s.y.mul(0.985).sub(s.x.mul(0.17))).toVar();
        const w = soft(spots.saturn);
        const r = length(q.mul(vec2(1, 1.1)));
        const z = sqrt(max(0, float(1).sub(r.mul(r))));
        const e = length(vec2(q.x, q.y.div(TILT)));
        const v = w.mul(1.6);
        const on = (a: number, b: number) =>
          smoothstep(float(a).sub(v), v.add(a), e).mul(smoothstep(v.add(b), float(b).sub(v), e));
        const rings = on(1.52, 1.95).mul(0.95).add(on(2.03, 2.27).mul(0.62)).add(on(1.24, 1.52).mul(0.16)).clamp(0, 1);
        const ball = edge(r, w);
        const stripes = noise(vec2(q.y.mul(9), 2))
          .mul(0.16)
          .add(0.88);
        const face = vec3(0.95, 0.78, 0.5).mul(z.mul(0.6).add(0.4)).mul(stripes).mul(1.15);
        const shade = float(1).sub(
          smoothstep(1.12, 0.95, length(q.sub(vec2(0.16, 0.1))))
            .mul(step(0, q.y))
            .mul(0.85),
        );
        c.assign(mix(c, vec3(0.92, 0.82, 0.64).mul(1.1), rings.mul(shade)));
        c.assign(mix(c, face, ball.mul(float(1).sub(rings.mul(step(q.y, 0))))));
      }
      {
        // the Ring Nebula: gas that a dying star blew off
        const s = spot(spots.ring);
        const q = vec2(s.x.mul(0.86).add(s.y.mul(0.5)), s.y.mul(0.86).sub(s.x.mul(0.5)).mul(1.36)).toVar();
        const wisps = noise(q.mul(3.1).add(7))
          .mul(0.6)
          .add(noise(q.mul(7.3)).mul(0.4));
        const r = length(q).mul(wisps.mul(0.16).add(0.92));
        const wall = exp(r.sub(0.72).div(0.2).pow(2).negate());
        const hole = smoothstep(0.85, 0.2, r);
        const gas = vec3(0.16, 0.42, 0.45)
          .mul(hole.mul(0.62))
          .add(mix(vec3(0.24, 0.62, 0.5), vec3(0.95, 0.3, 0.17), smoothstep(0.62, 0.98, r)).mul(wall))
          .add(vec3(0.5, 0.09, 0.07).mul(exp(r.sub(0.9).abs().mul(-5)).mul(0.22)));
        c.addAssign(
          gas
            .mul(wisps.mul(0.7).add(0.5))
            .mul(0.62)
            .mul(smoothstep(1.7, 1.25, r)),
        );
      }
      const r = length(spot(spots.globe));
      c.addAssign(
        vec3(0.95, 0.88, 0.76)
          .mul(float(0.075).div(r.mul(r).mul(26).add(1)))
          .mul(smoothstep(1.5, 0.4, r)),
      ); // the stars of the cluster that nobody can tell apart
      return vec4(c, 1);
    })();
  }

  /** Dark treetops along the horizon. */
  private treetops() {
    const { ahead, right, up, grain } = this;
    return Fn(() => {
      const p: any = this.at;
      const d: any = normalize(ahead.add(right.mul(p.x)).add(up.mul(p.y))).toVar();
      const way = tsl.atan(d.x, d.y);
      const h = d.z;
      const crowns = noise(vec2(way.mul(9), 1))
        .mul(0.055)
        .add(noise(vec2(way.mul(31), 4)).mul(0.03))
        .add(noise(vec2(way.mul(120), h.mul(120))).mul(0.014))
        .add(noise(vec2(way.mul(420), h.mul(420))).mul(0.006))
        .add(noise(vec2(way.mul(1500), h.mul(1500))).mul(0.003))
        .add(0.03);
      return vec4(
        vec3(0.0011, 0.0014, 0.0015),
        smoothstep(grain.mul(-1.5).sub(0.0008), grain.mul(1.5).add(0.0008), crowns.sub(h)),
      );
    })();
  }

  /** Points of light. place: direction and magnitude. Bright ones are not larger, but the eye and the lens make them look so. */
  private points(place: THREE.InstancedBufferAttribute, color: THREE.InstancedBufferAttribute, count: number) {
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute(
      'position',
      new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3),
    );
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('place', place);
    g.setAttribute('tone', color);
    g.instanceCount = count;
    const { ahead, right, up, half, pixel, zero, clock, spread } = this;
    const m: any = new THREE.NodeMaterial();
    const look = tsl.varyingProperty('vec4', 'vLook');
    const size = tsl.varyingProperty('float', 'vSize');
    m.vertexNode = Fn(() => {
      const s: any = attribute('place', 'vec4');
      const d = s.xyz;
      const z = dot(d, ahead);
      const x = vec2(dot(d, right), dot(d, up)).div(z.max(0.05)).div(half);
      const h = d.z.max(0.02);
      const air = float(1)
        .div(h.add(exp(h.mul(-11)).mul(0.025)))
        .sub(1)
        .toVar(); // how much more air the light passes than from straight above
      const phase = fract(dot(d, vec3(913.7, 417.3, 671.9))).mul(40);
      const shiver = sin(clock.mul(7.3).add(phase))
        .mul(sin(clock.mul(4.1).add(phase.mul(1.7))))
        .mul(air.mul(0.09).add(0.07).min(0.4));
      const flux = pow(10, s.w.sub(zero).mul(-0.4)).mul(shiver.add(1)).toVar();
      size.assign(tsl.log2(flux.add(1)).mul(3).add(3.4).min(30));
      look.assign(vec4(attribute('tone', 'vec3').mul(exp(vec3(0.09, 0.15, 0.27).mul(air).negate())), flux));
      const shown = step(0.05, z).mul(step(0.004, flux));
      return vec4(x.add(positionGeometry.xy.mul(size.mul(spread)).mul(pixel)), 0.5, 1)
        .mul(vec4(shown, shown, 1, 1))
        .add(vec4(shown.oneMinus().mul(3), 0, 0, 0));
    })();
    const q = varying(positionGeometry.xy);
    m.fragmentNode = Fn(() => {
      const r = length(q).mul(size).toVar();
      const flux = look.w;
      const fade = float(1).sub(length(q)).clamp(0, 1).pow(2);
      const core = min(flux, 26).mul(
        exp(
          r
            .mul(r)
            .mul(-0.62)
            .div(tsl.log2(flux.add(1)).mul(0.5).add(1)),
        ),
      );
      const halo = min(flux, 90).mul(0.018).div(r.mul(r).mul(0.09).add(1)).mul(fade);
      return vec4(look.xyz.mul(core.add(halo)), 1);
    })();
    m.depthTest = m.depthWrite = false;
    m.transparent = true;
    m.blending = THREE.CustomBlending;
    m.blendEquation = THREE.AddEquation;
    m.blendSrc = m.blendDst = THREE.OneFactor;
    m.blendSrcAlpha = THREE.ZeroFactor;
    m.blendDstAlpha = THREE.OneFactor;
    const o = new THREE.Mesh(g, m);
    o.frustumCulled = false;
    o.renderOrder = 1;
    return o;
  }

  /** The stars of the cluster: crowded in the middle, a few hundred thousand years of light away from each other in truth. */
  private gather(mid: THREE.Vector3) {
    const side = new THREE.Vector3(0, 0, 1).cross(mid).normalize();
    const up = mid.clone().cross(side);
    for (let i = 0; i < 1500; i++) {
      const a = chance(i, 1, 77) * 7;
      const u = chance(i, 2, 77);
      const r = (GLOBE * RAD * 0.2 * Math.sqrt(u)) / Math.sqrt(1.035 - u);
      const bright = chance(i, 3, 77);
      this.swarm.push({
        v: mid
          .clone()
          .addScaledVector(side, Math.cos(a) * r)
          .addScaledVector(up, Math.sin(a) * r)
          .normalize(),
        mag: 11.7 + 2.9 * bright ** 0.45,
        color: tint(chance(i, 4, 77) < 0.3 ? 1.2 : 0.5 + 0.3 * chance(i, 5, 77)),
      });
    }
  }

  /** Everything that is too faint for the whole sky: what lies in the view, up to a few thousand points. */
  private fill(f: THREE.Vector3, r: THREE.Vector3, u: THREE.Vector3, wide: number) {
    let n = 0;
    const place = this.dots.place.array as Float32Array;
    const color = this.dots.color.array as Float32Array;
    const put = (v: THREE.Vector3, mag: number, c: [number, number, number]) => {
      if (n >= DOTS) return;
      place.set([v.x, v.y, v.z, mag], n * 4);
      color.set(c, n * 3);
      n++;
    };
    const v = new THREE.Vector3();
    const cos = Math.cos(wide * RAD);
    const { jupiter, saturn, globe } = names.things as Record<string, number[]>;
    const px = this.fov / innerHeight;
    for (const [at, size, mag, tone, moons] of [
      [jupiter, JUPITER, -2.2, 0.75, MOONS.jupiter],
      [saturn, SATURN, 0.4, 0.95, MOONS.saturn],
    ] as const) {
      const mid = vector(at[0], at[1]);
      if (mid.dot(f) < cos) continue;
      const grown = THREE.MathUtils.smoothstep(size / px, 0.7, 4);
      const k = size * RAD;
      if (grown < 1) put(mid, mag - 2.5 * Math.log10(Math.max(1e-4, 1 - grown)), tint(tone)); // a point until it is large enough to be a disk
      if (this.fov < 6)
        for (const [x, y, m] of moons)
          put(
            v
              .copy(mid)
              .addScaledVector(r, x * k)
              .addScaledVector(u, y * k)
              .normalize(),
            m + 2.2,
            tint(0.8),
          );
    }
    if (this.fov < 9 && vector(globe[0], globe[1]).dot(f) > Math.cos((wide + GLOBE) * RAD))
      for (const s of this.swarm) put(s.v, s.mag, s.color);
    for (const [cell, from, to, most, layer] of [
      [0.3, 8.6, 10.8, 14, 1],
      [0.11, 10.8, 13.2, 5, 2],
    ]) {
      if (this.fov > most) continue;
      const lo = Math.floor((this.alt - wide) / cell);
      const hi = Math.floor((this.alt + wide) / cell);
      for (let j = lo; j <= hi; j++) {
        const alt = (j + 0.5) * cell;
        if (alt < 2 || alt > 89.8) continue;
        const around = Math.max(1, Math.round((360 * Math.cos(alt * RAD)) / cell));
        const step = 360 / around;
        const reach = Math.min(180, wide / Math.max(0.02, Math.cos(alt * RAD)));
        for (let i = Math.floor((this.az - reach) / step); i <= (this.az + reach) / step; i++) {
          const q = ((i % around) + around) % around;
          const seed = layer * 7919 + j;
          if (chance(q, seed, 0) > 0.82) continue;
          v.copy(vector((j + chance(q, seed, 1)) * cell, (q + chance(q, seed, 2)) * step));
          if (v.dot(f) < cos) continue;
          put(v, from + (to - from) * chance(q, seed, 3) ** 0.5, tint(0.15 + 1.3 * chance(q, seed, 4)));
        }
      }
    }
    this.dots.geo.instanceCount = n;
    for (const a of [this.dots.place, this.dots.color]) {
      a.clearUpdateRanges();
      a.addUpdateRange(0, n * a.itemSize);
      a.needsUpdate = true;
    }
  }

  /** What is in the middle of the view, if it has a name. */
  get name() {
    const f = vector(this.alt, this.az);
    let best = '';
    let far = Infinity;
    for (const { name, v, near, wide } of this.known) {
      const d = v.angleTo(f) / RAD;
      const limit = wide > 0 ? near : near * Math.min(this.fov, 14) + Math.max(0, wide + 1);
      if (d > limit || (wide > 0 && (this.fov > wide || this.fov < near * 0.9))) continue;
      const k = wide > 0 ? 1 + d / near : d / limit;
      if (k < far) {
        far = k;
        best = name;
      }
    }
    return best; // single things come before whole constellations
  }

  /** Whether this is in the middle of the view, also if something else with a name is closer. close: the view must not show more than that. */
  aims(name: string, close = WIDE) {
    const k = this.known.find(k => k.name === name);
    if (!k || this.fov > Math.min(close, k.wide > 0 ? k.wide : WIDE) + 0.01) return false;
    return (
      k.v.angleTo(vector(this.alt, this.az)) / RAD <
      (k.wide > 0 ? Math.min(k.near, this.fov * 0.3) : 0.09 * Math.min(this.fov, 25) + Math.max(0, k.wide + 1))
    );
  }
  /** Which way it is from the middle: an angle on the screen, from the right counterclockwise, and how far, both in degrees. */
  toward(name: string) {
    const k = this.known.find(k => k.name === name);
    if (!k) return null;
    const f = vector(this.alt, this.az);
    const r = new THREE.Vector3(-Math.cos(this.az * RAD), Math.sin(this.az * RAD), 0);
    const u = r.clone().cross(f);
    return { angle: Math.atan2(k.v.dot(u), k.v.dot(r)) / RAD, off: k.v.angleTo(f) / RAD };
  }
  /** The lines between the stars of the figures, as heights and directions. */
  get figures() {
    return names.lines as unknown as Record<string, [number, number][][]>;
  }
  /** Where a spot of the sky is on the screen, in pixels, or null if it is far outside. */
  onScreen([alt, az]: [number, number]): [number, number] | null {
    const v = vector(alt, az);
    const f = vector(this.alt, this.az);
    const z = v.dot(f);
    if (z < 0.5) return null;
    const r = new THREE.Vector3(-Math.cos(this.az * RAD), Math.sin(this.az * RAD), 0);
    const k = innerHeight / 2 / Math.tan((this.fov / 2) * RAD) / z;
    return [innerWidth / 2 + v.dot(r) * k, innerHeight / 2 - v.dot(r.cross(f)) * k];
  }

  draw(dt: number) {
    const { renderer } = this;
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    const t = Math.tan((this.fov / 2) * RAD);
    const f = vector(this.alt, this.az);
    const r = new THREE.Vector3(-Math.cos(this.az * RAD), Math.sin(this.az * RAD), 0);
    const u = r.clone().cross(f);
    this.time += this.calm ? 0 : dt;
    this.ahead.value.copy(f);
    this.right.value.copy(r);
    this.up.value.copy(u);
    this.half.value.set((t * size.x) / size.y, t);
    this.pixel.value.set(2 / size.x, 2 / size.y);
    this.grain.value = (2 * t) / size.y;
    this.clock.value = this.time;
    this.near.value = THREE.MathUtils.smoothstep(Math.log(WIDE / this.fov), 0, 4);
    this.zero.value = 3.3 + Math.min(3.6 * Math.log10(45 / this.fov), 7.1);
    this.spread.value = Math.max(1, size.y / 1000); // closer shows fainter stars, as a real eyepiece does
    const spot = (s: any, at: number[], radius: number) => {
      const v = vector(at[0], at[1]);
      const z = v.dot(f);
      if (z < 0.2) s.value.set(1e3, 1e3, 1e-2);
      else s.value.set(v.dot(r) / z, v.dot(u) / z, radius * RAD);
    };
    const { jupiter, saturn, ring, globe } = names.things as Record<string, number[]>;
    spot(this.spots.moon, this.moonAt, MOON);
    spot(this.spots.jupiter, jupiter, JUPITER);
    spot(this.spots.saturn, saturn, SATURN);
    spot(this.spots.ring, ring, RING);
    spot(this.spots.globe, globe, GLOBE);
    this.trees.visible = this.alt - this.fov / 2 < 9;
    const now = [this.alt, this.az, this.fov, size.y].join();
    if (now !== this.seen) {
      this.seen = now;
      this.fill(f, r, u, this.fov * 0.52);
    }
    this.pipeline.render();
  }
}
