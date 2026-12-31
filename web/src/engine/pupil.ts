// Eyes getting used to dim corners and bright windows. A tiny copy of the frame is read back a few times a second,
// and the exposure moves part of the way toward the brightness a comfortable picture has.
import * as THREE from 'three/webgpu';
import { spread } from './edges';
import { tsl } from './tsl';
const { Fn, dot, float, interleavedGradientNoise, log2, max, screenCoordinate, screenUV, vec2, vec3, vec4 } = tsl;

const W = 32;
const H = 18;
const LOW = -18;
const RANGE = 26;
/** Average brightness a picture should have, how much of the way the eye goes, and the limits. */
const KEY = 0.14;
const PART = 0.55;
const LEAST = 0.55;
const MOST = 2;
const EVERY = 0.2;

export class Pupil {
  /** What to multiply the set exposure with. */
  gain = 1;
  /** Average brightness of the last frame, before exposure. 0 until the first one is read. */
  light = 0;
  private small = new THREE.RenderTarget(W, H, { depthBuffer: false });
  private quad: THREE.QuadMesh;
  private wait = 0;
  private busy = false;

  constructor(scenePass: any) {
    const picture = scenePass.getTextureNode();
    const m = new THREE.NodeMaterial();
    m.depthTest = m.depthWrite = false;
    m.fragmentNode = Fn(() => {
      const sum = float(0).toVar();
      const turn = interleavedGradientNoise(screenCoordinate.xy);
      for (let i = 0; i < 12; i++) {
        const at = vec2(((i % 4) + 0.5) / 4 - 0.5, (Math.floor(i / 4) + 0.5) / 3 - 0.5)
          .add(vec2(turn.sub(0.5).mul(0.2), 0))
          .div(vec2(W, H));
        sum.addAssign(
          log2(max(dot(spread(picture.sample(screenUV.add(at)).rgb), vec3(0.2126, 0.7152, 0.0722)), 2 ** LOW)),
        );
      }
      return vec4(vec3(sum.div(12).sub(LOW).div(RANGE).clamp(0, 1)), 1);
    })();
    this.quad = new THREE.QuadMesh(m);
  }

  /** After a frame was drawn. */
  look(renderer: THREE.WebGPURenderer, dt: number): Promise<void> | undefined {
    this.wait -= dt;
    if (this.busy || this.wait > 0) return;
    this.wait = EVERY;
    this.busy = true;
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(this.small);
    this.quad.render(renderer);
    renderer.setRenderTarget(before);
    return renderer
      .readRenderTargetPixelsAsync(this.small, 0, 0, W, H)
      .then(p => {
        this.light = average(p as Uint8Array);
      })
      .catch(() => {})
      .finally(() => {
        this.busy = false;
      });
  }

  /** The gain for a set exposure. It opens slower than it closes, like an eye. */
  adapt(exposure: number, dt: number, most = MOST) {
    if (!this.light) return this.gain;
    const goal = THREE.MathUtils.clamp((KEY / (this.light * exposure)) ** PART, LEAST, most);
    return (this.gain = Math.exp(
      THREE.MathUtils.damp(Math.log(this.gain), Math.log(goal), goal > this.gain ? 1.1 : 2.4, dt),
    ));
  }
}

/** The middle of the picture counts more, and the brightest and darkest parts, such as windows and a black screen, not at all. */
function average(p: Uint8Array) {
  const stride = p.length >= W * H * 4 ? Math.floor(p.length / H) : 0;
  const cells: [number, number][] = [];
  if (!stride) return 0;
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const u = (x + 0.5) / W - 0.5;
      const v = (y + 0.5) / H - 0.5;
      cells.push([(p[y * stride + x * 4] / 255) * RANGE + LOW, Math.exp(-(u * u + v * v) * 3.5)]);
    }
  cells.sort((a, b) => a[0] - b[0]);
  let all = 0;
  for (const c of cells) all += c[1];
  let run = 0;
  let sum = 0;
  let used = 0;
  for (const [l, w] of cells) {
    if (run > all * 0.12 && run < all * 0.85) {
      sum += l * w;
      used += w;
    }
    run += w;
  }
  return used ? 2 ** (sum / used) : 0;
}
