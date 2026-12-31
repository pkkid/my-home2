// One very light breeze for everything that grows. Slow gusts travel across the yard, so
// plants answer one after another, and calm moments come between them.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
const { dot, float, mat3, modelWorldMatrix, sin, texture, uniform, vec2, vec3 } = tsl;

function gusts() {
  // Smooth tileable noise, two octaves, spread to use the whole range.
  const n = 128;
  const a = new Float32Array(n * n);
  let seed = 7;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (const [cells, amount] of [
    [5, 1],
    [11, 0.45],
  ]) {
    const g = Array.from({ length: cells * cells }, rand);
    const s = (t: number) => t * t * (3 - 2 * t);
    for (let y = 0; y < n; y++)
      for (let x = 0; x < n; x++) {
        const u = (x / n) * cells;
        const v = (y / n) * cells;
        const i = Math.floor(u);
        const j = Math.floor(v);
        const at = (p: number, q: number) => g[(p % cells) + (q % cells) * cells];
        const fu = s(u - i);
        const fv = s(v - j);
        a[y * n + x] +=
          amount *
          ((at(i, j) * (1 - fu) + at(i + 1, j) * fu) * (1 - fv) +
            (at(i, j + 1) * (1 - fu) + at(i + 1, j + 1) * fu) * fv);
      }
  }
  const lo = Math.min(...a);
  const hi = Math.max(...a);
  const t = new THREE.DataTexture(new Uint8Array(a.length * 4), n, n);
  a.forEach((v, i) => {
    (t.image.data as any).fill(Math.round(((v - lo) / (hi - lo)) * 255), i * 4, i * 4 + 4);
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

/** Numbers, or uniforms with them (plants.ts). */
export interface Sway {
  trunk?: any;
  limb?: any;
  side?: any;
  leaf?: any;
  stem?: any;
  speed?: any;
}

export class Wind {
  readonly time = uniform(0);
  readonly amount = uniform(1);
  readonly dir = uniform(new THREE.Vector2(0.86, -0.51));
  private field = gusts();

  tick(dt: number) {
    this.time.value += dt;
  }

  /** Breeze strength at a spot on the ground, 0.15 to 1. */
  strength(xz: any) {
    const s = texture(this.field, xz.sub(this.dir.mul(this.time.mul(1.5))).div(26)).level(0).r;
    return s.mul(s).mul(0.85).add(0.15).mul(this.amount);
  }

  /** How far a point on a plant moves, in world meters.
   *  root: the plant's spot. flex: limb and branch reach with their phases. sway: bend, flutter, phase of the sprig. */
  move(root: any, at: any, rise: any, flex: any, sway: any, facing: any, reach: any, cfg: Sway) {
    const t = this.time;
    const w = float(cfg.speed ?? 0.4).mul(Math.PI * 2);
    const TAU = Math.PI * 2;
    const gust = this.strength(at.xz).toVar();
    const d = vec3(this.dir.x, 0, this.dir.y);
    const side = vec3(this.dir.y.negate(), 0, this.dir.x);
    const own = dot(root.xz, vec2(3.7, 5.3));
    let m: any = vec3(0);
    if (cfg.trunk)
      m = m.add(
        d.mul(
          float(cfg.trunk)
            .mul(rise.mul(rise))
            .mul(
              gust.mul(0.7).add(
                sin(t.mul(w.mul(0.62)).add(own))
                  .mul(0.5)
                  .mul(gust),
              ),
            ),
        ),
      );
    if (cfg.limb) {
      const p = flex.y.mul(TAU).add(own);
      const k = flex.x.pow(1.3).mul(cfg.limb).mul(gust);
      m = m.add(
        d
          .mul(sin(t.mul(w).add(p)).mul(0.6).add(0.45))
          .add(side.mul(sin(t.mul(w.mul(0.73)).add(p.mul(1.9))).mul(0.45)))
          .add(vec3(0, 1, 0).mul(sin(t.mul(w.mul(1.21)).add(p.mul(2.7))).mul(0.5)))
          .mul(k),
      );
    }
    if (cfg.side) {
      const p = flex.w.mul(TAU).add(flex.y.mul(9)).add(own);
      const k = flex.z.pow(1.2).mul(cfg.side).mul(gust);
      m = m.add(
        d
          .mul(sin(t.mul(w.mul(2.13)).add(p)).mul(0.6))
          .add(side.mul(sin(t.mul(w.mul(1.77)).add(p.mul(2.3))).mul(0.5)))
          .add(vec3(0, 1, 0).mul(sin(t.mul(w.mul(2.41)).add(p.mul(1.3))).mul(0.6)))
          .mul(k),
      );
    }
    if (cfg.stem) {
      const p = flex.y.mul(TAU).add(own);
      const k = sway.x.mul(reach).mul(cfg.stem).mul(gust);
      m = m.add(
        d
          .mul(sin(t.mul(w).add(p)).mul(0.75).add(0.8))
          .add(side.mul(sin(t.mul(w.mul(1.31)).add(p.mul(2.1))).mul(0.6)))
          .mul(k),
      );
    }
    if (cfg.leaf) {
      // Leaves flutter in short spells, not all the time.
      const p = sway.z.mul(TAU).add(flex.y.mul(31)).add(flex.w.mul(17));
      const spell = sin(t.mul(0.9).add(p.mul(3.1)))
        .mul(0.5)
        .add(0.5);
      m = m.add(
        facing.mul(
          sin(t.mul(7.3).add(p))
            .add(sin(t.mul(4.1).add(p.mul(1.7))))
            .mul(sway.y)
            .mul(gust)
            .mul(spell.mul(0.8).add(0.2))
            .mul(float(cfg.leaf).mul(0.016)),
        ),
      );
    }
    return m;
  }

  /** The same for a flower or a vegetable that is part of a room's shapes, such as a pot of pansies. sway: how free the point is, flutter, and its own phase. */
  nod(at: any, facing: any, sway: any) {
    const t = this.time;
    const gust = this.strength(at.xz).toVar();
    const p = sway.z.mul(3).add(dot(at.xz, vec2(1.9, 2.7)));
    const d = vec3(this.dir.x, 0, this.dir.y);
    const side = vec3(this.dir.y.negate(), 0, this.dir.x);
    const spell = sin(t.mul(0.9).add(p.mul(3.1)))
      .mul(0.5)
      .add(0.5);
    const bend = d
      .mul(sin(t.mul(3.6).add(p)).mul(0.75).add(0.8))
      .add(side.mul(sin(t.mul(4.7).add(p.mul(2.1))).mul(0.6)))
      .mul(sway.x)
      .mul(gust)
      .mul(0.016);
    return bend.add(
      facing.mul(
        sin(t.mul(7.3).add(sway.z.mul(Math.PI * 2)))
          .add(sin(t.mul(4.1).add(p.mul(1.7))))
          .mul(sway.y)
          .mul(gust)
          .mul(spell.mul(0.8).add(0.2))
          .mul(0.004),
      ),
    );
  }

  /** A world displacement expressed in the axes of a plant that is only turned and evenly scaled. */
  toLocal(v: any) {
    const m = mat3(modelWorldMatrix);
    return m
      .transpose()
      .mul(v)
      .div(dot(m.mul(vec3(1, 0, 0)), m.mul(vec3(1, 0, 0))));
  }
}
