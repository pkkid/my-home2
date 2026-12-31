// Light layers. Every light is baked alone; this adds up the ones that are on.
// The sum is written to one light map per atlas and one probe volume, so a surface costs
// the same to draw however many lights exist. Work happens only when a light changes.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
import { LightReader, type LightTexture } from './lightcodec';
const { Fn, clamp, dot, max, mix, texture, texture3D, uniform, uv, varying, vec3, vec4 } = tsl;

export type Weights = Map<string, [number, number, number]>;

const LUMA = [0.2126, 0.7152, 0.0722] as const;

/** A number as a half float, the same as DataUtils.toHalfFloat but without its checks, which cost more than the sums. */
const F = new Float32Array(1);
const U = new Uint32Array(F.buffer);
const BASE = new Uint16Array(512);
const SHIFT = new Uint8Array(512);
for (let i = 0; i < 256; i++) {
  const e = i - 127;
  let base = 0x7c00;
  let shift = 24;
  if (e < -27) base = 0;
  else if (e < -14) {
    base = 0x0400 >> (-e - 14);
    shift = -e - 1;
  } else if (e <= 15) {
    base = (e + 15) << 10;
    shift = 13;
  } else if (e === 128) shift = 13;
  BASE[i] = base;
  BASE[i | 256] = base | 0x8000;
  SHIFT[i] = SHIFT[i | 256] = shift;
}
export const half = (v: number) => {
  F[0] = v > 65504 ? 65504 : v < -65504 ? -65504 : v;
  const f = U[0];
  const e = f >>> 23;
  return BASE[e] + ((f & 0x7fffff) >> SHIFT[e]);
};

/** How much color a layer keeps: lamps all of it, daylight what its time of day, or the shades it comes through, say. */
const tinted = (layer: string, keep: (light: string) => number) =>
  layer.startsWith('day-') ? keep(layer.slice(4)) : 1;

/** The light that counts, as a text to compare. */
const same = (weights: Weights, has: (layer: string) => boolean) => {
  let t = '.';
  for (const [n, w] of weights)
    if (has(n) && Math.max(...w.map(Math.abs)) >= 1e-9) t += `${n} ${w.map(v => v.toPrecision(5))};`;
  return t;
};

export class Atlas {
  target: THREE.RenderTarget;
  private maps = new Map<string, LightTexture>();
  private quad: THREE.QuadMesh;
  private source = new LightReader();
  private gain = uniform(new THREE.Vector3());
  private color = uniform(1);
  /** How much of the color of daylight stays at a time of day. The rest turns into plain light of the same strength. */
  keep = (_time: string) => 1;

  constructor(
    public name: string,
    public size: number,
  ) {
    this.target = new THREE.RenderTarget(size, size, {
      type: THREE.HalfFloatType,
      depthBuffer: false,
      generateMipmaps: false,
    });
    this.target.texture.name = `light-${name}`;
    const m = new THREE.NodeMaterial();
    const lit = this.source.rgb.mul(this.gain).toVar();
    m.fragmentNode = Fn(() => vec4(mix(vec3(dot(lit, vec3(...LUMA))), lit, this.color), 1))();
    m.blending = THREE.CustomBlending;
    m.blendSrc = m.blendDst = THREE.OneFactor;
    m.depthTest = m.depthWrite = false;
    m.transparent = true;
    this.quad = new THREE.QuadMesh(m);
  }

  add(layer: string, map: LightTexture) {
    this.maps.set(layer, map);
    this.last = '';
  }
  has = (layer: string) => this.maps.has(layer);

  /** Darkness, so that there is a picture to draw with before any light has arrived. */
  blank(renderer: THREE.WebGPURenderer) {
    if (this.last) return;
    const old = renderer.getRenderTarget();
    renderer.setRenderTarget(this.target);
    renderer.clear();
    renderer.setRenderTarget(old);
  }

  /** What it showed last. Most rooms stay as they are when a door opens or a lamp goes on somewhere else. */
  private last = '';

  /** over: darkens the sum, such as the shadow of a door. key: what it depends on. */
  compose(
    renderer: THREE.WebGPURenderer,
    weights: Weights,
    over?: { key: string; draw: (light: THREE.RenderTarget) => void },
  ) {
    const now = same(weights, this.has) + (over?.key ?? '');
    if (now === this.last) return;
    this.last = now;
    const old = renderer.getRenderTarget();
    const auto = renderer.autoClear;
    const color = renderer.getClearColor(new THREE.Color() as any).clone();
    const alpha = renderer.getClearAlpha();
    renderer.setRenderTarget(this.target);
    renderer.setClearColor(0, 0);
    renderer.autoClear = false;
    renderer.clear();
    for (const [layer, w] of weights) {
      const map = this.maps.get(layer);
      if (!map || Math.max(...w.map(Math.abs)) < 1e-9) continue;
      this.source.set(map);
      this.gain.value.set(...w);
      this.color.value = tinted(layer, this.keep);
      this.quad.render(renderer);
    }
    if (over?.key) over.draw(this.target);
    renderer.setRenderTarget(old);
    renderer.autoClear = auto;
    renderer.setClearColor(color, alpha);
  }

  /** Irradiance on a surface, from its light map UVs. */
  irradiance(picture = (t: THREE.Texture, at: any): any => texture(t, at)) {
    // Centroid keeps edge pixels from reading past the end of their piece of the map.
    const t = varying(uv(1)).setInterpolation('perspective', 'centroid');
    return picture(this.target.texture, t).rgb.max(0);
  }
}

export interface VolumeConfig {
  min: number[];
  max: number[];
  count: number[];
}

export class ProbeVolume {
  keep = (_time: string) => 1;
  /** How bright the room is on average, from all light that is on now. */
  level = 0;
  /** The yard: what stands past its last probes takes the light from there, like the houses across the street. That is right for the sky, but not for our lamps, which do not reach that far. */
  lone = false;
  private layers = new Map<string, Float32Array>();
  private data: Uint16Array;
  private sum: Float32Array;
  readonly map: THREE.Data3DTexture;
  readonly min: any = uniform(new THREE.Vector3());
  readonly max: any = uniform(new THREE.Vector3());
  /** How many probes stand along each side. Not written into the shader, or every room would need shaders of its own. */
  readonly count: any = uniform(new THREE.Vector3());

  constructor(
    public name: string,
    public cfg: VolumeConfig,
  ) {
    const [x, y, z] = cfg.count;
    this.sum = new Float32Array(x * y * z * 27);
    this.data = new Uint16Array(x * y * z * 9 * 4);
    const t = new THREE.Data3DTexture(this.data as any, x, y, z * 9);
    t.format = THREE.RGBAFormat;
    t.type = THREE.HalfFloatType;
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.needsUpdate = true;
    this.map = t;
    this.min.value.fromArray(cfg.min);
    this.max.value.fromArray(cfg.max);
    this.count.value.fromArray(cfg.count);
  }

  add(layer: string, sh: Float32Array) {
    this.layers.set(layer, sh);
    this.known.delete(layer);
    this.last = '';
  }
  private known = new Map<string, number>();
  /** How bright one light makes the room on average, at full strength. */
  mean(layer: string) {
    const sh = this.layers.get(layer);
    const old = this.known.get(layer);
    if (!sh || old !== undefined) return old ?? 0;
    let logs = 0;
    for (let p = 0; p < sh.length; p += 27)
      logs += Math.log(Math.max((sh[p] * LUMA[0] + sh[p + 1] * LUMA[1] + sh[p + 2] * LUMA[2]) * 0.282095, 1e-12));
    const v = Math.exp(logs / (sh.length / 27));
    this.known.set(layer, v);
    return v;
  }
  has = (layer: string) => this.layers.has(layer);

  private last = '';

  compose(renderer: THREE.WebGPURenderer, weights: Weights) {
    const now = same(weights, this.has);
    if (now === this.last) return;
    this.last = now;
    // Runs in every frame while a door moves, so it is written for speed.
    const { sum, data } = this;
    const n = sum.length / 27;
    const [nx, ny] = this.cfg.count;
    const [a, b, c] = LUMA;
    sum.fill(0);
    for (const [layer, w] of weights) {
      const sh = this.layers.get(layer);
      const [wr, wg, wb] = w;
      if (!sh || Math.max(Math.abs(wr), Math.abs(wg), Math.abs(wb)) <= 1e-9) continue;
      const rim = this.lone && layer.startsWith('lamp-');
      const keep = tinted(layer, this.keep);
      const rest = 1 - keep;
      for (let p = 0; p < n; p++) {
        if (rim) {
          const x = p % nx;
          const y = Math.floor(p / nx) % ny;
          if (!x || !y || x === nx - 1 || y === ny - 1) continue;
        }
        const from = p * 27;
        const to = from + 27;
        if (!rest)
          for (let i = from; i < to; i += 3) {
            sum[i] += sh[i] * wr;
            sum[i + 1] += sh[i + 1] * wg;
            sum[i + 2] += sh[i + 2] * wb;
          }
        else
          for (let i = from; i < to; i += 3) {
            const r = sh[i] * wr;
            const g = sh[i + 1] * wg;
            const u = sh[i + 2] * wb;
            const gray = (r * a + g * b + u * c) * rest;
            sum[i] += r * keep + gray;
            sum[i + 1] += g * keep + gray;
            sum[i + 2] += u * keep + gray;
          }
      }
    }
    let logs = 0;
    for (let p = 0; p < n; p++) {
      const from = p * 27;
      logs += Math.log(Math.max((sum[from] * a + sum[from + 1] * b + sum[from + 2] * c) * 0.282095, 1e-12));
      for (let c = 0; c < 9; c++) {
        const at = (c * n + p) * 4;
        const i = from + c * 3;
        data[at] = half(sum[i]);
        data[at + 1] = half(sum[i + 1]);
        data[at + 2] = half(sum[i + 2]);
      }
    }
    this.level = Math.exp(logs / n);
    this.map.needsUpdate = true;
    renderer.initTexture(this.map); // things that stand still do not look whether their pictures changed
  }

  /** The light at one place, in house axes, as nine colors. */
  sample(x: number, y: number, z: number, out = new Float32Array(27)) {
    const { min, max, count } = this.cfg;
    const at = [x, y, z].map((v, k) => THREE.MathUtils.clamp((v - min[k]) / (max[k] - min[k]), 0, 1) * (count[k] - 1));
    const lo = at.map((v, k) => Math.min(Math.floor(v), Math.max(0, count[k] - 2)));
    out.fill(0);
    for (let c = 0; c < 8; c++) {
      const q = [c & 1, (c >> 1) & 1, c >> 2].map((d, k) => Math.min(lo[k] + d, count[k] - 1));
      const w = [c & 1, (c >> 1) & 1, c >> 2].reduce((s, d, k) => s * (d ? at[k] - lo[k] : 1 - at[k] + lo[k]), 1);
      if (!w) continue;
      const from = (q[2] * count[1] * count[0] + q[1] * count[0] + q[0]) * 27;
      for (let i = 0; i < 27; i++) out[i] += this.sum[from + i] * w;
    }
    return out;
  }

  /** Irradiance at a point (house axes) for a normal (house axes). even: 1 as it is, less makes it depend less on the direction. */
  irradiance(p: any, n: any, even?: any) {
    return irradiance(this, p, n, even);
  }
}

/** Light at a point from a grid of probes. map: the picture that holds it, or a node with it. */
export function irradiance(
  { map, min, max: high, count }: { map: any; min: any; max: any; count: any },
  p: any,
  n: any,
  even: any = null,
) {
  const { x: cx, y: cy, z: cz } = count;
  return Fn(() => {
    const t: any = clamp(p.sub(min).div(high.sub(min)), 0, 1).toVar();
    const u = t.x.mul(cx.sub(1)).add(0.5).div(cx);
    const v = t.y.mul(cy.sub(1)).add(0.5).div(cy);
    const w = t.z.mul(cz.sub(1)).add(0.5).toVar();
    const c = (i: number) => {
      const at = vec3(u as any, v as any, w.add(cz.mul(i)).div(cz.mul(9)) as any);
      return (map.isNode ? map.sample(at) : texture3D(map, at)).level(0).rgb;
    };
    const { x, y, z } = n;
    const bent = (v: any, twice = false) => (even ? v.mul(twice ? even.mul(even) : even) : v);
    return max(
      vec3(0),
      c(0)
        .mul(0.282095)
        .add(
          bent(
            c(1)
              .mul(y.mul(0.488603))
              .add(c(2).mul(z.mul(0.488603)))
              .add(c(3).mul(x.mul(0.488603))),
          ),
        )
        .add(
          bent(
            c(4)
              .mul(x.mul(y).mul(1.092548))
              .add(c(5).mul(y.mul(z).mul(1.092548)))
              .add(c(6).mul(z.mul(z).mul(3).sub(1).mul(0.315392)))
              .add(c(7).mul(x.mul(z).mul(1.092548)))
              .add(c(8).mul(x.mul(x).sub(y.mul(y)).mul(0.546274))),
            true,
          ),
        ),
    );
  })();
}
