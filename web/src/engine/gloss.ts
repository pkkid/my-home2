// Sharp reflections of what is on screen, for polished floors, lacquer, and screens. A ray is followed
// through the picture of the last frame. Where it finds nothing, the room's reflection probe is used, so
// light is swapped, never added on top.
import * as THREE from 'three/webgpu';
import { spread, wasPressed } from './edges';
import { tsl } from './tsl';
const {
  Break,
  Fn,
  If,
  Loop,
  abs,
  clamp,
  float,
  int,
  max,
  mix,
  own,
  smoothstep,
  texture,
  textureBicubicLevel,
  uniform,
  vec2,
  vec3,
  vec4,
} = tsl;

const STEPS = 34;
const REACH = 14;

export class Gloss {
  /** 0 while a probe or another camera is drawn, and on machines that skip this effect. */
  readonly on = uniform(0);
  private seen = false;
  private by = own(0); // a number of its own: the shared one can still be that of the frame before, and then every change of exposure is a flash
  private color: THREE.RenderTarget;
  private depth: THREE.RenderTarget;
  private view = uniform(new THREE.Matrix4());
  private project = uniform(new THREE.Matrix4());
  private size = uniform(new THREE.Vector2(1, 1));
  private quads: [THREE.QuadMesh, THREE.RenderTarget][] = [];
  private pass: any = null;

  constructor(readonly enabled: boolean) {
    this.color = new THREE.RenderTarget(4, 4, {
      type: THREE.HalfFloatType,
      depthBuffer: false,
      generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter,
      magFilter: THREE.LinearFilter,
    });
    this.depth = new THREE.RenderTarget(4, 4, {
      type: THREE.FloatType,
      format: THREE.RedFormat,
      depthBuffer: false,
      minFilter: THREE.NearestFilter,
      magFilter: THREE.NearestFilter,
    });
  }

  /** The picture to remember after each frame. */
  watch(scenePass: any) {
    if (!this.enabled) return;
    this.pass = scenePass;
    const draw = (node: any, to: THREE.RenderTarget) => {
      const m = new THREE.NodeMaterial();
      m.fragmentNode = node;
      m.depthTest = m.depthWrite = false;
      this.quads.push([new THREE.QuadMesh(m), to]);
    };
    // The limits also stop a broken pixel, which would otherwise spread from frame to frame. Very bright light must never come out brighter than it was: a floor that mirrors
    // its own last picture would then hold on to a flash for many frames, as a jagged white patch. So the scale ends where half floats still tell it apart.
    draw(vec4(spread(scenePass.getTextureNode().rgb, this.by, 0.005).max(0).min(60), 1), this.color);
    draw(vec4(scenePass.getViewZNode().negate(), 0, 0, 1), this.depth);
  }

  /** Keeps this frame for the next one. */
  remember(renderer: THREE.WebGPURenderer, camera: THREE.PerspectiveCamera) {
    if (!this.pass) return;
    const { width, height } = this.pass.renderTarget;
    const w = Math.max(1, width >> 1);
    const h = Math.max(1, height >> 1);
    if (this.color.width !== w || this.color.height !== h) {
      this.color.setSize(w, h);
      this.depth.setSize(w, h);
      this.size.value.set(w, h);
    }
    this.by.value = wasPressed();
    const before = renderer.getRenderTarget();
    for (const [q, to] of this.quads) {
      renderer.setRenderTarget(to);
      q.render(renderer);
    }
    renderer.setRenderTarget(before);
    this.view.value.copy(camera.matrixWorldInverse);
    this.project.value.copy(camera.projectionMatrix);
    this.seen = true;
    this.on.value = 1;
  }

  /** Runs something that must not see the last frame, such as taking a reflection probe. */
  without(work: () => void) {
    this.on.value = 0;
    work();
    this.on.value = this.seen ? 1 : 0;
  }

  /** Color found along a ray in the world, and how far to trust it. */
  trace(from: any, way: any, rough: any) {
    const { color, depth, view, project, size, on } = this;
    return Fn(() => {
      const found = vec4(0).toVar();
      If(on.greaterThan(0.5), () => {
        const a = view.mul(vec4(from, 1)).xyz.toVar();
        const d = view.mul(vec4(way, 0)).xyz.normalize().toVar();
        // Stop before the ray passes the eye.
        const far = d.z
          .greaterThan(0.0001)
          .select(a.z.negate().sub(0.06).div(d.z.max(0.0001)), float(REACH))
          .clamp(0.01, REACH);
        const b = a.add(d.mul(far));
        const spot = (p: any) => {
          const c = project.mul(vec4(p, 1));
          return vec3(c.x.div(c.w).mul(0.5).add(0.5), c.y.div(c.w).mul(-0.5).add(0.5), float(1).div(p.z.negate()));
        }; // place on screen, and one over depth
        const s = spot(a).toVar();
        const e = spot(b).toVar();
        const run = e.sub(s).toVar();
        // The part of the ray that leaves the picture is not worth steps.
        const out = max(abs(run.xy), 1e-5);
        const room = run.xy.greaterThan(0).select(vec2(1).sub(s.xy), s.xy).div(out);
        const k = clamp(room.x.min(room.y), 0, 1).toVar();
        run.mulAssign(k);
        // On a duller surface, passing behind something counts as meeting it. A few wrong colors blur away there, but holes would show as torn edges.
        const dull = smoothstep(0.12, 0.22, rough).toVar();
        const last = float(0).toVar();
        const hit = float(-1).toVar();
        const there = (t: any) => texture(depth.texture, s.xy.add(run.xy.mul(t))).level(0).r;
        const mine = (t: any) => float(1).div(s.z.add(run.z.mul(t)));
        Loop({ start: int(1), end: int(STEPS), type: 'int', condition: '<=' }, ({ i }: any) => {
          const t = float(i).div(STEPS).toVar();
          t.assign(t.mul(t).mul(0.5).add(t.mul(0.5))); // short steps first, where contact shows
          const behind = mine(t).sub(there(t)).toVar();
          const thick = mine(t).sub(mine(last)).abs().add(0.12);
          If(behind.greaterThan(0.012).and(behind.lessThan(thick.add(0.25).add(dull.mul(6)))), () => {
            hit.assign(t);
            Break();
          });
          last.assign(t);
        });
        If(hit.greaterThan(0), () => {
          const lo = last.toVar();
          const hi = hit.toVar();
          Loop({ start: int(0), end: int(5), type: 'int', condition: '<' }, () => {
            const m = lo.add(hi).mul(0.5).toVar();
            If(mine(m).sub(there(m)).greaterThan(0.004), () => {
              hi.assign(m);
            }).Else(() => {
              lo.assign(m);
            });
          });
          const at = s.xy.add(run.xy.mul(hi)).toVar();
          const z = mine(hi).toVar();
          const gap = abs(z.sub(there(hi)));
          const length = z.sub(a.z.negate()).abs().max(0.02).div(abs(d.z).max(0.05)).min(far);
          // A rough surface sees a wider patch, the more so the farther away it is.
          const wide = rough
            .mul(rough)
            .mul(length)
            .mul(1.6)
            .div(z)
            .mul(project.element(int(1)).y)
            .mul(size.y)
            .mul(0.5);
          const level = clamp(max(wide, 1).log2(), 0, 6);
          const rim = mix(0.07, 0.24, dull);
          const edge = smoothstep(0, rim, at.x)
            .mul(smoothstep(0, rim, float(1).sub(at.x)))
            .mul(smoothstep(0, rim, at.y))
            .mul(smoothstep(0, rim, float(1).sub(at.y)));
          const sure = edge
            .mul(float(1).sub(smoothstep(dull.mul(6).add(0.08), dull.mul(6).add(0.3), gap)))
            .mul(float(1).sub(smoothstep(0.55, 0.95, d.z)))
            .mul(float(1).sub(dull.mul(smoothstep(0.35, 1.5, length)))); // a dull surface only mirrors what is close to it; farther things blur into the room's glow
          found.assign(vec4(textureBicubicLevel(texture(color.texture, at), level).rgb, sure));
        });
      });
      return found;
    })();
  }
}
