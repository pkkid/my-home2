// About twenty seconds of fireworks over the woods behind the backyard. Every page shows the same ones at the same time. All sparks are one drawing: each knows where and when it starts and which way
// it flies, and the graphics card works out the rest. A spark is a short streak along its way, or it would look like a dot.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import type { Sounds } from './sound';
import { tsl } from './tsl';
const {
  attribute,
  cameraPosition,
  cameraProjectionMatrix,
  exp,
  float,
  fract,
  max,
  min,
  mix,
  screenSize,
  sin,
  smoothstep,
  uniform,
  varying,
  vec3,
} = tsl;

/** Seconds. */
export const SHOW = 21;
const SHELLS = 27;
const SPARKS = 150;
const RISE = 1.25;
const BRIGHT = 0.0062;
const DRAG = 1.55;
const PULL = 3.4; // how many go up and how many sparks each has, seconds on the way up, how bright (in units of the night, see fireflies.ts), and how the air holds the sparks and how they sink
const COLORS = [
  [1, 0.07, 0.03],
  [1, 0.42, 0.05],
  [0.06, 0.2, 1],
  [0.08, 1, 0.12],
  [1, 0.72, 0.4],
  [0.6, 0.08, 1],
  [1, 0.1, 0.3],
  [0.04, 0.75, 0.8],
];
const LIFT = 0;
const SPARK = 1;
const FLASH = 2;
interface Shell {
  at: THREE.Vector3;
  t: number;
  crackles: boolean;
  big: number;
}

export class Fireworks {
  readonly mesh: THREE.Mesh;
  private shells: Shell[] = [];
  private time: any = uniform(0);
  private much: any = uniform(0);
  private t = -1;
  private said: { t: number; act: () => void }[] = [];
  constructor(
    scene: THREE.Scene,
    private sounds: Sounds,
    few: boolean,
  ) {
    let seed = 41;
    const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
    const from = (a: number, b: number) => a + rnd() * (b - a);
    const home: number[] = [];
    const way: number[] = [];
    const own: number[] = [];
    const tint: number[] = [];
    const index: number[] = [];
    const add = (
      p: THREE.Vector3,
      v: THREE.Vector3,
      t: number,
      kind: number,
      life: number,
      color: number[],
      twinkle: number,
    ) => {
      const k = home.length / 3;
      for (const [u, s] of [
        [0, -1],
        [1, -1],
        [1, 1],
        [0, 1],
      ]) {
        home.push(p.x, p.y, p.z);
        way.push(v.x, v.y, v.z, t);
        own.push(u, s, kind, life);
        tint.push(...color, twinkle);
      }
      index.push(k, k + 1, k + 2, k, k + 2, k + 3);
    };
    for (let i = 0; i < SHELLS; i++) {
      const last = i >= SHELLS - 8;
      const t = last ? 16 + (i - SHELLS + 8) * 0.27 : 0.2 + i * 0.8 + from(-0.12, 0.18);
      const big = last ? from(0.95, 1.3) : from(0.72, 1.12);
      const at = new THREE.Vector3(from(-20, 20), from(33, 45) + (last ? 3 : 0), -from(47, 60));
      const color = COLORS[Math.floor(rnd() * COLORS.length)];
      const second = rnd() < 0.4 ? COLORS[Math.floor(rnd() * COLORS.length)] : color;
      const kind = Math.floor(rnd() * 4);
      const burst = t + RISE;
      this.shells.push({ at, t, crackles: kind === 2, big });
      const foot = at.clone().add(new THREE.Vector3(from(-3, 3), -32, 0));
      add(foot, at.clone().sub(foot), t, LIFT, RISE, [1, 0.7, 0.36], 0);
      add(at, new THREE.Vector3(), burst, FLASH, 0.5, color, 0);
      const n = few ? 56 : SPARKS;
      const tilt = new THREE.Quaternion().setFromEuler(new THREE.Euler(from(0.5, 1.2), from(0, 6), 0));
      for (let k = 0; k < n; k++) {
        const ring = kind === 1 && k % 3 === 0;
        const y = 1 - (2 * (k + 0.5)) / n;
        const a = k * 2.39996;
        const w = Math.sqrt(1 - y * y);
        const v = ring
          ? new THREE.Vector3(Math.cos(k), 0, Math.sin(k)).applyQuaternion(tilt).multiplyScalar(1.45)
          : new THREE.Vector3(Math.cos(a) * w, y, Math.sin(a) * w);
        const willow = kind === 3;
        add(
          at,
          v.multiplyScalar((willow ? 11 : kind === 2 ? 14 : 17) * big * from(0.86, 1.06)),
          burst,
          SPARK,
          (willow ? 3.1 : 2.1) * from(0.8, 1.1),
          willow ? [1, 0.72, 0.34] : ring || k % 5 === 0 ? second : color,
          kind === 2 ? 1 : willow ? 0.45 : 0.12,
        );
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(home, 3));
    g.setAttribute('way', new THREE.Float32BufferAttribute(way, 4));
    g.setAttribute('own', new THREE.Float32BufferAttribute(own, 4));
    g.setAttribute('tint', new THREE.Float32BufferAttribute(tint, 4));
    g.setIndex(index);
    const p0 = attribute('position', 'vec3');
    const w4 = attribute('way', 'vec4');
    const o4 = attribute('own', 'vec4');
    const c4 = attribute('tint', 'vec4');
    const age = this.time.sub(w4.w).toVar();
    const kind = o4.z;
    const life = o4.w;
    const lift = smoothstep(0.5, 0.4, kind);
    const flash = smoothstep(1.4, 1.6, kind);
    const spot = (t: any) => {
      const s = t.max(0);
      const up = s.div(life).min(1);
      const high = up.mul(up.mul(-0.62).add(1.62));
      const out = float(1)
        .sub(exp(s.mul(-DRAG)))
        .div(DRAG);
      return p0.add(
        mix(
          w4.xyz.mul(out).add(
            vec3(
              0,
              s
                .mul(s)
                .mul(-PULL / 2)
                .mul(float(1).sub(flash)),
              0,
            ),
          ),
          w4.xyz.mul(vec3(high, high, high)),
          lift,
        ),
      );
    };
    // The streak reaches from where the spark is to where it was a moment ago. Its width is never less than a pixel and a half
    const head = spot(age);
    const tail = spot(age.sub(mix(float(0.13), float(0.2), lift)));
    const here = mix(tail, head, o4.x);
    const away = here.sub(cameraPosition);
    const far = away.length();
    const pixel = far.mul(2).div(cameraProjectionMatrix.element(1).y.mul(screenSize.y));
    const along = head
      .sub(tail)
      .add(vec3(0, 1e-3, 0))
      .normalize();
    const aside = along.cross(away.div(far)).normalize();
    const right = vec3(away.z.negate(), 0, away.x).normalize();
    const up = right.cross(away.div(far)).normalize();
    const wide = max(float(0.13), pixel.mul(1.6));
    const line = here.add(aside.mul(o4.y.mul(wide))).add(along.mul(o4.x.sub(0.5).mul(wide).mul(1.6)));
    const glow = p0.add(right.mul(o4.x.mul(2).sub(1).mul(15))).add(up.mul(o4.y.mul(15)));
    const on = smoothstep(0, 0.14, age)
      .mul(smoothstep(life, life.mul(0.45), age))
      .toVar();
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      fog: false,
      side: THREE.DoubleSide,
    });
    m.name = 'fireworks';
    m.positionNode = mix(line, glow, flash).mul(
      smoothstep(-0.001, 0, age).mul(smoothstep(0, -0.001, age.sub(life))),
    ) as any;
    const shimmer = fract(sin(w4.x.mul(12.98).add(w4.y.mul(78.2)).add(w4.z.mul(37.7))).mul(43758.5));
    const beat = sin(age.mul(41).add(shimmer.mul(6.283)))
      .mul(0.5)
      .add(0.5);
    const strong = varying(
      on
        .mul(mix(float(1), beat.mul(beat).mul(1.7), c4.w.mul(smoothstep(0.3, 1, age))))
        .mul(mix(mix(float(1), float(0.35), lift), float(0.07), flash)),
    );
    const tone = varying(mix(c4.xyz, vec3(1, 0.95, 0.85), smoothstep(0.3, 0, age).mul(0.7)));
    const at = varying(vec3(o4.x, o4.y, flash));
    const across = float(1).sub(at.y.mul(at.y)).max(0);
    const body = across
      .mul(across)
      .mul(at.x.mul(at.x).mul(0.85).add(0.15))
      .mul(smoothstep(1, 0.93, at.x));
    const rr = min(float(1), vec3(at.x.mul(2).sub(1), at.y, 0).length());
    const round = float(1).sub(rr).pow(2.4);
    m.colorNode = tone
      .mul(mix(body, round, at.z))
      .mul(strong)
      .mul(this.much)
      .mul(BRIGHT) as any;
    this.mesh = new THREE.Mesh(g, m);
    this.mesh.name = 'fireworks';
    this.mesh.layers.set(NEAR_LAYER);
    this.mesh.castShadow = this.mesh.receiveShadow = this.mesh.frustumCulled = this.mesh.visible = false;
    this.mesh.renderOrder = 2;
    this.mesh.userData.lively = true;
    scene.add(this.mesh);
  }
  get on() {
    return this.t >= 0;
  }
  start() {
    this.t = 0;
    this.time.value = 0;
    this.said = this.shells
      .flatMap(s => [
        { t: s.t, act: () => this.sound('lift', s, 0.8, 0.7) },
        { t: s.t + RISE, act: () => this.sound('burst', s, 1.15 - 0.25 * s.big, s.big) },
        ...(s.crackles ? [{ t: s.t + RISE + 0.75, act: () => this.sound('crackling', s, 1, 1) }] : []),
      ])
      .sort((a, b) => a.t - b.t);
  }
  private sound(name: 'lift' | 'burst' | 'crackling', s: Shell, rate: number, loud: number) {
    this.sounds.play(name, name === 'lift' ? s.at.clone().setY(4) : s.at, rate, loud);
  }
  /** night: how much it is night, from 0 to 1. Its sound takes a moment to get here. */
  tick(dt: number, night: number) {
    if (this.t < 0) return;
    this.t += dt;
    this.time.value = this.t;
    this.much.value = night * night;
    this.mesh.visible = this.t < SHOW + 1 && night > 0.02;
    while (this.said.length && this.t >= this.said[0].t + 0.16) this.said.shift()!.act();
    if (this.t > SHOW + 1) {
      this.t = -1;
      this.mesh.visible = false;
    }
  }
}
