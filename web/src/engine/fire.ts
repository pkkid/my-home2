// Gas flames: the fireplace of the family room and the fire pit on the deck. A flame has no surface, so it is drawn as a stack of see-through slices that
// always face the eye. What is in front of it and in the middle of it, such as logs and rocks, hides it as it should. Its light on the room is baked like that of a
// lamp, and flickers along with the flames.
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import type { Sounds } from './sound';
import { tsl } from './tsl';
const {
  attribute,
  cameraPosition,
  clamp,
  exp,
  float,
  Fn,
  mix,
  modelWorldMatrixInverse,
  normalize,
  own,
  positionLocal,
  pow,
  smoothstep,
  texture3D,
  uniform,
  varying,
  vec3,
  vec4,
} = tsl;

/** at: the middle of the burner, in the axes of the house. size: how wide, how deep, and how high flames can get. rows: how far apart two rows of flames are, 0 for one row. */
export interface FireConfig {
  say: string;
  at: number[];
  turn: number;
  size: number[];
  rows: number;
  tall: number;
}
const SLICES = 16;
const N = 32;
const clock = uniform(0);
/** What looks bright now, see burn(). */
export const glare = uniform(1);

/** Soft noise that repeats without a seam. Two of them, one in red and one in green. */
let cloud: THREE.Data3DTexture | null = null;
function noise() {
  if (cloud) return cloud;
  let s = 7;
  const rnd = () => {
    s = (Math.imul(s ^ (s >>> 15), 2246822519) + 0x6d2b79f5) | 0;
    return ((s ^ (s >>> 13)) >>> 0) / 2 ** 32;
  };
  const out = new Uint8Array(N ** 3 * 2);
  for (let c = 0; c < 2; c++) {
    const sum = new Float32Array(N ** 3);
    for (const [cells, much] of [
      [8, 1],
      [16, 0.45],
    ]) {
      const g = Float32Array.from({ length: cells ** 3 }, rnd);
      const at = (x: number, y: number, z: number) => g[((z % cells) * cells + (y % cells)) * cells + (x % cells)];
      const step = cells / N;
      const S = (t: number) => t * t * (3 - 2 * t);
      for (let z = 0, i = 0; z < N; z++)
        for (let y = 0; y < N; y++)
          for (let x = 0; x < N; x++, i++) {
            const [X, Y, Z] = [x * step, y * step, z * step];
            const [a, b, d] = [Math.floor(X), Math.floor(Y), Math.floor(Z)];
            const [u, v, w] = [S(X - a), S(Y - b), S(Z - d)];
            const L = (p: number, q: number, k: number) => p + (q - p) * k;
            sum[i] +=
              much *
              L(
                L(L(at(a, b, d), at(a + 1, b, d), u), L(at(a, b + 1, d), at(a + 1, b + 1, d), u), v),
                L(L(at(a, b, d + 1), at(a + 1, b, d + 1), u), L(at(a, b + 1, d + 1), at(a + 1, b + 1, d + 1), u), v),
                w,
              );
          }
    }
    let lo = 9;
    let hi = -9;
    for (const v of sum) {
      lo = Math.min(lo, v);
      hi = Math.max(hi, v);
    }
    for (let i = 0; i < sum.length; i++) out[i * 2 + c] = Math.round((255 * (sum[i] - lo)) / (hi - lo));
  }
  cloud = new THREE.Data3DTexture(out as any, N, N, N);
  cloud.format = THREE.RGFormat;
  cloud.type = THREE.UnsignedByteType;
  cloud.minFilter = cloud.magFilter = THREE.LinearFilter;
  cloud.wrapS = cloud.wrapT = cloud.wrapR = THREE.RepeatWrapping;
  cloud.unpackAlignment = 1;
  cloud.needsUpdate = true;
  return cloud;
}

/** The stack of slices. The corners are worked out for every eye, so mirrors see the same fire from their side. */
function flames(cfg: FireConfig, power: any, gust: any) {
  const [w, d, h] = cfg.size;
  const p: number[] = [];
  const q: number[] = [];
  const index: number[] = [];
  for (let i = 0; i < SLICES; i++) {
    for (const [x, y] of [
      [-1, -1],
      [1, -1],
      [1, 1],
      [-1, 1],
    ]) {
      p.push((x * w) / 2, ((y + 1) * h) / 2, 0);
      q.push(x, y, (i + 0.5) / SLICES);
    }
    const k = i * 4;
    index.push(k, k + 1, k + 2, k, k + 2, k + 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('slice', new THREE.Float32BufferAttribute(q, 3));
  g.setIndex(index);
  const r = Math.hypot(w, d, h) / 2;
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, h / 2, 0), r);
  g.boundingBox = new THREE.Box3(new THREE.Vector3(-w / 2, 0, -d / 2), new THREE.Vector3(w / 2, h, d / 2));
  const half = own(new THREE.Vector3(w / 2, h / 2, d / 2));
  const rows = own(cfg.rows);
  const tall = own(cfg.tall);
  const cloud = noise();
  const n = (at: any) => texture3D(cloud, at).level(0).rg;
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const slice = attribute('slice', 'vec3');
  const eye = modelWorldMatrixInverse.mul(vec4(cameraPosition, 1)).xyz.sub(vec3(0, half.y, 0));
  const away = normalize(eye).negate();
  const side = normalize(vec3(away.z.negate(), 0, away.x).add(vec3(1e-5, 0, 0)));
  const up = side.cross(away);
  const reach = (a: any) => a.abs().dot(half);
  m.positionNode = vec3(0, half.y, 0)
    .add(side.mul(slice.x).mul(reach(side)))
    .add(up.mul(slice.y).mul(reach(up)))
    .add(away.mul(float(1).sub(slice.z.mul(2))).mul(reach(away))) as any; // the farthest slice first
  const at = varying(positionLocal);
  const thick = varying(reach(away)).mul(2 / SLICES);
  const t = clock;
  const ray = varying(away).normalize();
  const HALVES = [-0.33, 0, 0.33];
  const look = Fn(() => {
    // How the flames bend is looked up once per slice. How thick they are is added up in three places along the line of sight, or the slices would show.
    const y = at.y.max(0);
    const k = y.div(half.y.mul(2));
    const slow = n(vec3(at.x.mul(1.35), y.mul(1.1).sub(t.mul(0.42)), at.z.mul(1.3).add(t.mul(0.061)))).toVar();
    const quick = n(
      vec3(at.x.mul(2.7).add(0.37), y.mul(1.7).sub(t.mul(0.95)), at.z.mul(2.3).sub(t.mul(0.113))),
    ).toVar();
    const sway = k.mul(half.y).mul(0.8).toVar();
    const bend = vec3(
      slow.r.sub(0.5).mul(sway).add(quick.r.sub(0.5).mul(sway).mul(0.5)),
      0,
      slow.g.sub(0.5).mul(sway).mul(0.8).add(quick.g.sub(0.5).mul(sway).mul(0.4)),
    ).toVar();
    const torn = quick.g.mul(0.75).add(slow.r.mul(0.6)).sub(0.68).toVar();
    const sum = float(0).toVar();
    const warm = float(0).toVar();
    for (const part of HALVES)
      for (const [side, seed] of [
        [-0.5, 0.13],
        [0.5, 0.71],
      ]) {
        // Each row is a line of tongues. How high they are changes along the line and with time, each at its own pace.
        const q = at
          .add(ray.mul(thick.mul(part)))
          .add(bend)
          .toVar();
        const off = rows.mul(side);
        const a = n(vec3(q.x.mul(1.9).add(seed), t.mul(0.163).add(seed), off.mul(3).add(0.2))).r;
        const b = n(vec3(q.x.mul(4.4).sub(seed), t.mul(0.43), off.mul(2).add(0.7))).r;
        const ends = smoothstep(1, 0.72, q.x.abs().div(half.x)).toVar();
        const high = half.y
          .mul(2)
          .mul(tall)
          .mul(float(0.14).add(pow(a, 1.7).mul(0.8)).add(b.sub(0.45).mul(0.5)))
          .mul(gust)
          .max(0.02)
          .mul(ends.mul(0.8).add(0.2))
          .toVar();
        const up = q.y.max(0).div(high).toVar();
        const wide = float(0.011)
          .add(high.mul(0.085))
          .mul(up.mul(1.4).add(0.6).min(1.1))
          .mul(float(1).sub(up.mul(0.62)).max(0.3));
        const far = q.z.sub(off).div(wide);
        const across = exp(far.mul(far).negate());
        const shape = smoothstep(
          0,
          0.6,
          float(1)
            .sub(up)
            .add(torn.mul(up.clamp(0, 1)).mul(1.5)),
        ).mul(smoothstep(1.45, 0.85, up));
        const d = shape.mul(across).mul(ends).toVar();
        sum.addAssign(d);
        warm.addAssign(d.mul(float(1).sub(up.mul(0.62)).clamp(0, 1)).mul(across.mul(0.6).add(0.4)));
      }
    // Blue and hardly there where the gas comes out, yellow in the middle, orange where the flame gets thin.
    const heat = warm.div(sum.max(1e-4)).clamp(0, 1).toVar();
    const blue = smoothstep(0.045, 0.006, y).toVar();
    const dense = sum.mul(1 / HALVES.length).toVar();
    const hot = mix(vec3(0.85, 0.125, 0.006), vec3(1.0, 0.55, 0.085), heat.mul(heat)).mul(heat.mul(1.5).add(0.4));
    const color = mix(hot, vec3(0.035, 0.12, 0.62).mul(0.7), blue.mul(0.92));
    const clear = mix(float(24), float(7), blue)
      .mul(dense)
      .mul(smoothstep(0.002, 0.02, y));
    return vec4(
      color.mul(power).mul(glare),
      clamp(
        float(1)
          .sub(exp(clear.mul(thick).negate()))
          .mul(clamp(power, 0, 1)),
        0,
        0.93,
      ),
    );
  })();
  m.colorNode = (look as any).rgb;
  m.opacityNode = (look as any).a;
  const mesh = new THREE.Mesh(g, m);
  mesh.castShadow = mesh.receiveShadow = false;
  mesh.userData.lively = true;
  return mesh;
}

export class Fire {
  readonly mesh: THREE.Mesh;
  readonly middle: THREE.Vector3;
  /** How bright its light is now, around 1. */
  flicker = 1;
  private power = own(0);
  private gust = own(1);
  private level = 0;
  private seed = Math.random() * 90;
  private since = 0;
  private told = 1;
  private lit = false;

  constructor(
    readonly lamp: string,
    readonly cfg: FireConfig,
    private sounds: Sounds,
  ) {
    this.mesh = flames(cfg, this.power, this.gust);
    this.mesh.name = `flames ${lamp}`;
    this.mesh.position.copy(toThree(cfg.at));
    this.mesh.rotation.y = THREE.MathUtils.degToRad(cfg.turn);
    this.mesh.visible = false;
    this.mesh.updateMatrixWorld(true);
    this.middle = this.mesh.position.clone().add(new THREE.Vector3(0, cfg.size[2] * 0.3, 0));
  }
  /** Lets time pass. on: whether it burns. seen: whether anybody can see its light. Returns true when the light in the room has to follow. */
  tick(dt: number, on: boolean, seen: boolean, calm: boolean) {
    if (on !== this.lit) {
      this.lit = on;
      if (on) this.sounds.play('ignite', this.middle);
      this.sounds.hold(`${this.lamp} fire`, 'crackle', this.middle, on);
      this.sounds.hold(`${this.lamp} gas`, 'gas', this.middle, on);
    }
    this.level +=
      Math.sign((on ? 1 : 0) - this.level) * Math.min(Math.abs((on ? 1 : 0) - this.level), dt / (on ? 0.7 : 0.25));
    const show = this.level > 0;
    if (show !== this.mesh.visible) this.mesh.visible = show;
    if (!show) {
      this.flicker = 1;
      return false;
    }
    // Slow swells, quicker ripples, and now and then a dip. The periods have nothing in common, so it never repeats.
    const t = (this.seed += dt * (calm ? 0.35 : 1));
    const wave =
      0.5 * Math.sin(t * 2.13 + 1.7 * Math.sin(t * 0.61)) +
      0.32 * Math.sin(t * 5.37 + 2.1 * Math.sin(t * 1.37)) +
      0.22 * Math.sin(t * 11.9 + 3 * Math.sin(t * 2.31));
    const dip = Math.max(0, Math.sin(t * 0.83) * Math.sin(t * 2.77 + 1) - 0.72) * 1.1;
    const much = calm ? 0.35 : 1;
    this.gust.value = (1 + (0.085 * wave - 0.35 * dip) * much) * (0.25 + 0.75 * this.level);
    this.power.value = this.level * BRIGHT;
    this.flicker = 1 + (0.115 * wave - 0.42 * dip) * much;
    if (!seen || (this.since += dt) < 1 / 15 || Math.abs(this.flicker - this.told) < 0.012) return false;
    this.since = 0;
    this.told = this.flicker;
    return true;
  }
}
const BRIGHT = 1.6;
/** Lets the flames move. Once per frame for all fires. bright: what looks bright now. An eye gets used to a dark room, but a flame never gets blinding or dull. */
export const burn = (dt: number, bright = 1) => {
  clock.value = (clock.value + dt) % 3600;
  glare.value = bright;
};
