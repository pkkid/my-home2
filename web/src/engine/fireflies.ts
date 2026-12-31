// A few fireflies at the edge of the woods at night. Each one drifts slowly around its own spot and lights up now and then, like the real ones: a slow glow while it rises a little.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from './camera-layers';
import { tsl } from './tsl';
const {
  attribute,
  cameraPosition,
  cameraProjectionMatrix,
  cameraWorldMatrix,
  float,
  fract,
  screenSize,
  sin,
  smoothstep,
  uniform,
  varying,
  vec3,
} = tsl;

const GLOW = new THREE.Color(0.54, 1, 0);
const BRIGHT = 0.00055;
const HALO = 0.06; // GLOW: yellowish green, without any blue, because the picture takes color out of what is bright. BRIGHT: in units of the night, where a lamp is thousands of times brighter. Much more, and the middle turns white (owner). HALO: how far the glow reaches, in meters

export class Fireflies {
  readonly mesh: THREE.Mesh;
  private time = uniform(0);
  private much = uniform(0);
  /** edge: where the yard ends, as x and y of the house. */
  constructor(scene: THREE.Scene, edge: number[][], ground: (x: number, y: number) => number, count: number) {
    const back = edge.filter(([x, y]) => y > 20 && Math.abs(x) < 24);
    const p: number[] = [];
    const q: number[] = [];
    const index: number[] = [];
    let seed = 7;
    const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
    for (let i = 0; i < count; i++) {
      const [x, y] = back[Math.floor(((i + rnd() * 0.8) / count) * back.length)] ?? [0, 26];
      const at = [x + (rnd() - 0.5) * 3, y - 5.6 + rnd() * 5];
      const high = ground(at[0], at[1]) + 0.5 + rnd() ** 1.5 * 1.5;
      for (const [u, v] of [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, 1],
      ]) {
        p.push(at[0], high, -at[1]);
        q.push(u, v, i);
      }
      const k = i * 4;
      index.push(k, k + 1, k + 2, k, k + 2, k + 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('fly', new THREE.Float32BufferAttribute(q, 3));
    g.setIndex(index);
    g.computeBoundingSphere();
    g.boundingSphere!.radius += 2;
    const fly = attribute('fly', 'vec3');
    const own = (k: number) => fract(sin(fly.z.mul(12.9898).add(k * 78.233)).mul(43758.5453));
    const t = this.time;
    const home = attribute('position', 'vec3');
    const slow = own(1).mul(0.05).add(0.09);
    const far = own(2).mul(0.7).add(0.5);
    const turn = own(3).mul(6.283); // every 5 to 11 seconds a glow of a second and a half
    const beat = fract(t.div(own(4).mul(6).add(5)).add(own(5)));
    const since = beat.mul(own(4).mul(6).add(5)).toVar();
    const light = smoothstep(0, 0.45, since)
      .mul(smoothstep(1.6, 0.6, since))
      .toVar();
    const spot = home
      .add(
        vec3(
          sin(t.mul(slow).mul(3.1).add(turn)).mul(far),
          sin(t.mul(slow).mul(4.3).add(turn.mul(2)))
            .mul(0.22)
            .add(smoothstep(0, 1.6, since).mul(0.16)),
          sin(t.mul(slow).mul(2.3).add(turn.mul(3))).mul(far),
        ),
      )
      .toVar();
    // From far away it stays a point of a few pixels and gets fainter instead
    const away = spot.sub(cameraPosition).length();
    const pixel = away.mul(2).div(cameraProjectionMatrix.element(1).y.mul(screenSize.y));
    const wide = pixel.mul(3.2).max(HALO).toVar();
    const right = cameraWorldMatrix.element(0).xyz;
    const up = cameraWorldMatrix.element(1).xyz;
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      fog: false,
    });
    m.name = 'fireflies';
    m.positionNode = spot.add(right.mul(fly.x.mul(wide))).add(up.mul(fly.y.mul(wide))) as any;
    const at = varying(fly.xy);
    const strong = varying(light.mul(float(HALO).div(wide).pow(1.3)));
    const r = at.length();
    const soft = float(1).sub(r.mul(r)).max(0);
    const shine = soft
      .pow(4)
      .mul(0.6)
      .add(smoothstep(0.34, 0.08, r)); // nothing at the rim, so no square ever shows
    m.colorNode = vec3(GLOW.r, GLOW.g, GLOW.b).mul(shine).mul(strong).mul(this.much).mul(BRIGHT) as any;
    this.mesh = new THREE.Mesh(g, m);
    this.mesh.name = 'fireflies';
    this.mesh.layers.set(NEAR_LAYER);
    this.mesh.castShadow = this.mesh.receiveShadow = false;
    this.mesh.visible = false;
    this.mesh.userData.lively = true;
    scene.add(this.mesh);
  }
  /** much: how much it is night, from 0 to 1. */
  tick(dt: number, much: number) {
    this.much.value = much * much;
    const on = much > 0.02;
    if (this.mesh.visible !== on) this.mesh.visible = on;
    if (on) this.time.value = (this.time.value + dt) % 36000;
  }
}
