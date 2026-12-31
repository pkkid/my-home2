// Turns scene light into screen color with a lookup table made by Blender itself, so a
// browser frame and a Cycles render of the same view can be compared directly.
import * as THREE from 'three/webgpu';
import { smaa } from 'three/addons/tsl/display/SMAANode.js';
import { spread, squeezed } from './edges';
import { tsl } from './tsl';
const {
  Fn,
  clamp,
  float,
  interleavedGradientNoise,
  log2,
  max,
  mix,
  pass,
  screenCoordinate,
  rtt,
  screenUV,
  smoothstep,
  step,
  texture3D,
  uniform,
  vec3,
  vec4,
} = tsl;

/** How edges are smoothed. best: also a look at the finished picture (SMAA), which calms leaves and thin lines. fast: without it, for phones and slow machines. */
export type Edges = 'best' | 'fast';

export class Output {
  readonly pipeline: any;
  readonly exposure = uniform(1);
  /** The camera's white balance: what each color is multiplied with. */
  readonly white = uniform(new THREE.Vector3(1, 1, 1));
  /** Part of the view, from 0 to 1, where see-through pixels show the page behind: the video on the TV. Left, top, right, bottom. */
  readonly window = uniform(new THREE.Vector4(1, 1, 0, 0));
  /** 1 at night, when eyes see little color, and 0 by day. */
  readonly moon = uniform(1);
  readonly scenePass: any;

  private readonly tone: any;
  private look: Edges = 'fast';
  private smooth: any = null;

  constructor(
    renderer: THREE.WebGPURenderer,
    scene: THREE.Scene,
    camera: THREE.Camera,
    lut: ArrayBuffer,
    samples = 4,
    edges: Edges = 'best',
  ) {
    const head = new Float32Array(lut, 0, 4);
    const n = head[0];
    const lo = head[1];
    const hi = head[2];
    const table: any = new THREE.Data3DTexture(new Uint8Array(lut, 16) as any, n, n, n);
    table.format = THREE.RGBAFormat;
    table.type = THREE.UnsignedByteType;
    table.minFilter = table.magFilter = THREE.LinearFilter;
    table.unpackAlignment = 1;
    table.needsUpdate = true;
    this.scenePass = (pass as any)(scene, camera, { samples });
    this.pipeline = new (THREE as any).RenderPipeline(renderer);
    this.pipeline.outputColorTransform = false;
    const color = this.scenePass.getTextureNode();
    this.tone = Fn(() => {
      // Eyes see little color by moonlight. What a lamp lights keeps its own.
      const seen: any = spread(color.rgb);
      const light = seen.dot(vec3(0.2126, 0.7152, 0.0722)).max(1e-9);
      const dim = smoothstep(-12, -14, log2(light)).mul(0.6).mul(this.moon);
      const c: any = max(
        mix(seen, light.mul(vec3(0.86, 0.98, 1.22)), dim)
          .mul(this.white)
          .mul(this.exposure),
        vec3(2 ** lo),
      );
      const t: any = clamp(
        log2(c as any)
          .sub(lo)
          .div(hi - lo),
        0,
        1,
      );
      const rgb = texture3D(table, t.mul((n - 1) / n).add(0.5 / n)).level(0).rgb;
      const w: any = this.window;
      const at: any = screenUV;
      const inside = step(w.x, at.x).mul(step(w.y, at.y)).mul(step(at.x, w.z)).mul(step(at.y, w.w));
      return vec4(rgb, float(1).sub(color.a.oneMinus().clamp(0, 1).mul(inside)));
    })();
    this.edges = edges;
  }
  get edges() {
    return this.look;
  }
  /** Can be changed at any time. */
  set edges(to: Edges) {
    this.look = to;
    if (to === 'best' && !this.smooth) {
      this.smooth = smaa(rtt(this.tone, null, null, { type: THREE.HalfFloatType, depthBuffer: false }) as any);
      for (const t of [this.smooth._renderTargetEdges, this.smooth._renderTargetWeights])
        t.texture.type = THREE.UnsignedByteType; // half the memory, and enough for them
    }
    const done: any = to === 'best' ? this.smooth : this.tone;
    this.pipeline.outputNode = Fn(() => {
      const c = vec4(done).toVar();
      const grain = interleavedGradientNoise(screenCoordinate.xy).sub(0.5).div(255);
      return vec4(c.rgb.add(grain), c.a);
    })();
    this.pipeline.needsUpdate = true; // the grain comes last, or skies show bands
  }
  render() {
    squeezed(this.exposure.value, () => this.pipeline.render());
  }
}
