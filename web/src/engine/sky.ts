// The photographed sky behind everything, and the live sun or moon that goes with it.
import * as THREE from 'three/webgpu';
import { PEOPLE_LAYER } from './camera-layers';
import { tsl } from './tsl';
import { surfacePoint, toHouse, toThree } from './coords';
import type { Spec } from './materials';
import { LightReader, LightTexture, readLight } from './lightcodec';
import { SunShadows } from './shadows';
const {
  Fn,
  asin,
  atan,
  cos,
  dot,
  float,
  mix,
  positionWorldDirection,
  sin,
  smoothstep,
  step,
  uniform,
  vec2,
  vec3,
  vec4,
} = tsl;

export interface TimeOfDay {
  sky: string;
  yaw: number;
  scale: number;
  exposure: { in: number; out: number };
  white?: number[];
  white_out?: number[];
  /** How bright the room was for which the indoor exposure is set. */
  level?: number;
  /** How much of the color of daylight stays, instead of the usual share. */
  color?: {
    in?: number;
    out?: number;
  };
  /** How much of the sky's light is shown in the sky itself. A camera that sees the yard by moonlight makes the sky as bright as at dusk; an eye does not. The light it throws stays. */
  shown?: number[];
  /** Brightness of the stars, in the same units as the sky. */
  stars?: number;
  /** How much of the light of sky and moon is left outdoors, without a new bake. Lamps keep theirs, so they stand out more. */
  natural?: number;
  /** Color and strength of the light straight from the moon, on top of that. */
  moon?: number[];
}

interface Look {
  map: LightTexture;
  direction: THREE.Vector3;
  irradiance: THREE.Vector3;
  air: THREE.Vector3;
  yaw: number;
  scale: number;
  shown: THREE.Vector3;
  stars: number;
}

/** Stars, one at most in each small cell of the sky. A few are bright and most are faint, as real ones are. Low ones drown in the haze. */
const starry = Fn(([d]: any[]) => {
  const at = d.mul(46);
  const cell = at.floor();
  const rnd = (k: number) =>
    sin(dot(cell, vec3(127.1, 311.7, 74.7).add(k * 19.19)))
      .mul(43758.5453)
      .fract();
  const star = cell.add(vec3(rnd(1), rnd(2), rnd(3)).mul(0.6).add(0.2));
  const away = at.sub(star.normalize().mul(46)).length();
  const wide = tsl.fwidth(at.x).add(tsl.fwidth(at.y)).add(tsl.fwidth(at.z)).mul(0.5).clamp(0.03, 0.2);
  const strong = rnd(4).pow(9).mul(1.6).add(0.05);
  const here = step(0.72, rnd(5)).mul(smoothstep(0.7, 0, star.length().sub(46).abs()));
  return mix(vec3(1, 0.86, 0.72), vec3(0.8, 0.9, 1.15), rnd(6))
    .mul(strong)
    .mul(here)
    .mul(smoothstep(wide, wide.mul(0.25), away))
    .mul(smoothstep(0.03, 0.5, d.z));
});

export class Sky {
  readonly sun: any;
  readonly shadows: SunShadows;
  /** Sunlight on a surface that faces the sun. */
  readonly light: any = uniform(new THREE.Vector3());
  /** Color of far-off air, which pales the distant woods. */
  readonly air: any = uniform(new THREE.Vector3());
  readonly disc = uniform(1);
  readonly indoors: { min: any; max: any } = {
    min: uniform(new THREE.Vector3(1, 1, 1)),
    max: uniform(new THREE.Vector3()),
  };
  private looks = new Map<string, Look>();
  private a: LightReader;
  private b: LightReader;
  private yaw = uniform(new THREE.Vector2());
  private gain = [uniform(new THREE.Vector3(1, 1, 1)), uniform(new THREE.Vector3())];
  private stars = uniform(0);
  private sunDir = uniform(new THREE.Vector3(0, 0, 1));
  private sunColor = uniform(new THREE.Vector3());

  /** The light straight from the sun without a cloud, and how much of it a cloud leaves. */
  private bare = new THREE.Vector3();
  private left = 1;

  constructor(renderer: THREE.WebGPURenderer, scene: THREE.Scene, quality: { shadow: number; soft: boolean }) {
    this.shadows = new SunShadows(renderer, quality.shadow, quality.soft);
    this.sun = new THREE.DirectionalLight(0xffffff, 1);
    // Slivers seen edge-on are shaded just past their own edge, where the sun may shine. Leave them out indoors
    // and nearby. Far lawn is always seen edge-on, so it keeps its sun.
    const at0 = toHouse(surfacePoint);
    const lo = step(this.indoors.min, at0);
    const hi = step(at0, this.indoors.max);
    const indoors = lo.x.mul(lo.y).mul(lo.z).mul(hi.x).mul(hi.y).mul(hi.z);
    const edge = smoothstep(0.02, 0.14, tsl.normalViewGeometry.dot(tsl.positionViewDirection)).max(
      smoothstep(4, 7, tsl.positionView.z.negate()).mul(indoors.oneMinus()),
    );
    this.sun.colorNode = this.light.mul(this.shadows.visibility()).mul(edge);
    this.sun.layers.enable(PEOPLE_LAYER);
    scene.add(this.sun, this.sun.target);
    const at = (yaw: any) =>
      Fn(() => {
        const d = toHouse(positionWorldDirection).toVar();
        const c = cos(yaw.negate());
        const s = sin(yaw.negate());
        const x = d.x.mul(c).sub(d.y.mul(s));
        const y = d.x.mul(s).add(d.y.mul(c));
        return vec2(
          atan(y.negate(), x)
            .div(Math.PI * 2)
            .add(0.5)
            .fract(),
          float(0.5).sub(asin(d.z.clamp(-1, 1)).div(Math.PI)),
        );
      })();
    this.a = new LightReader(at(this.yaw.x));
    this.b = new LightReader(at(this.yaw.y));
    scene.backgroundNode = Fn(() => {
      const d = toHouse(positionWorldDirection);
      const sky = this.a.rgb.mul(this.gain[0]).add(this.b.rgb.mul(this.gain[1])).add(starry(d).mul(this.stars));
      const c = dot(d, this.sunDir);
      const edge = smoothstep(float(Math.cos(0.005)), float(Math.cos(0.0044)), c);
      return vec4(sky.add(vec3(this.sunColor).mul(edge).mul(this.disc)), 1);
    })() as any;
  }

  async load(base: string, name: string, t: TimeOfDay, spec: Spec) {
    const map = new LightTexture(await readLight(`${base}/${t.sky}/sky.light`));
    for (const x of [map.light, map.chroma]) x.wrapS = THREE.RepeatWrapping;
    const yaw = THREE.MathUtils.degToRad(t.yaw);
    const [x, y, z] = spec.sun!.direction;
    const scale = t.scale * (t.natural ?? 1);
    const v = (a: number[] = [1, 1, 1]) => new THREE.Vector3(...(a as [number, number, number]));
    const straight = v(spec.sun!.irradiance).multiply(v(t.moon)).multiplyScalar(scale);
    this.looks.set(name, {
      map,
      yaw,
      scale,
      shown: v(t.shown),
      stars: t.stars ?? 0,
      irradiance: straight,
      air: v(spec.sky_irradiance_up!)
        .multiplyScalar(scale / Math.PI)
        .addScaledVector(straight, 0.018),
      direction: new THREE.Vector3(x * Math.cos(yaw) - y * Math.sin(yaw), x * Math.sin(yaw) + y * Math.cos(yaw), z),
    });
  }

  /** Shows the sky part way between two times. k: how far the sun went. m: how much of the light is of the new time. */
  set(from: string, to: string, k: number, m = k) {
    const a = this.looks.get(from)!;
    const b = this.looks.get(to)!;
    this.a.set(a.map);
    this.b.set(b.map);
    this.yaw.value.set(a.yaw, b.yaw);
    this.gain[0].value.copy(a.shown).multiplyScalar(a.scale * (1 - m));
    this.gain[1].value.copy(b.shown).multiplyScalar(b.scale * m);
    this.stars.value = a.stars * (1 - k) ** 3 + b.stars * k ** 3;
    const d = a.direction.clone().lerp(b.direction, k);
    d.z = Math.max(d.z, 0.05);
    d.normalize();
    const e = a.irradiance.clone().lerp(b.irradiance, m);
    this.air.value.copy(a.air).multiply(a.shown).lerp(b.air.clone().multiply(b.shown), m);
    this.sunDir.value.copy(d);
    this.sun.position.copy(toThree(d.toArray()));
    this.bare.copy(e);
    this.veil(this.left);
    this.shadows.aim(d.toArray(), k > 0 && k < 1);
  }
  /** A cloud passes. left: how much of the sun is left. */
  veil(left: number) {
    this.left = left;
    this.light.value.copy(this.bare).multiplyScalar(left);
    this.sunColor.value.copy(this.light.value).multiplyScalar(1 / (Math.PI * 0.00463 ** 2));
  }
}
