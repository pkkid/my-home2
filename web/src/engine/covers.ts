// Shades, blinds, and curtains. Their cloth folds up, so it cannot turn on a hinge: the asset brings every point twice, open and closed (pipeline/bl/covers.py), and
// the points move from one place to the other here. How much daylight is left in a room comes from light that was baked with everything closed, see `through` in world.ts.
import * as THREE from 'three/webgpu';
import { ease, Opening, type OpeningConfig } from './openings';
import type { Picker } from './picker';
import type { Pane } from './materials';
import { moved, touch } from './still';

/** drop: hangs from the top and folds up on its bottom rail. slide: moves along a rod. group: the light layer with all covers of the room closed. area: how much of the windows it covers, in square meters. clear: how much light its cloth lets through. way: out of the window. Without a group it hangs in front of no window, like a shower curtain. */
export interface CoverConfig {
  kind: 'drop' | 'slide';
  /** Always open: nobody can close it. */
  fixed?: boolean;
  parts: string[];
  group?: string;
  area?: number;
  clear?: number;
  way: number[];
}
interface Cloth {
  mesh: THREE.Mesh;
  from: Float32Array;
  to: Float32Array;
  nFrom: Float32Array;
  nTo: Float32Array;
  at: THREE.BufferAttribute;
  normal: THREE.BufferAttribute;
}

const SECONDS = { drop: 1.3, slide: 1.1 };
const SOFT = 0.03; // over how many meters a fold opens

export class Cover extends Opening {
  private cloths: Cloth[];
  /** How far the bottom comes down, in meters. */
  private drop = 0;
  private bottom = 0;
  /** The curtains in front of a shade. They get no daylight from behind where it hangs. */
  private veils: { pane: Pane; meshes: THREE.Mesh[] }[] = [];
  constructor(
    cfg: OpeningConfig,
    meshes: THREE.Mesh[],
    private picker: Picker,
    /** What it stirs with, see drapes.ts. */
    readonly line = 0,
  ) {
    super(cfg, () => {
      throw new Error('a cover has no hinges');
    });
    let drop = 0;
    this.cloths = meshes.map(mesh => {
      const g = (mesh.geometry = mesh.geometry.clone());
      const P = g.getAttribute('position');
      const N = g.getAttribute('normal');
      const n = P.count;
      const all = (a: any, turned: boolean) => {
        const v = new Float32Array(n * 3);
        for (let i = 0; i < n; i++) {
          const x = a.getX(i);
          const y = a.getY(i);
          const z = a.getZ(i);
          v[i * 3] = x;
          v[i * 3 + 1] = turned ? z : y;
          v[i * 3 + 2] = turned ? -y : z;
        }
        return v;
      };
      const from = all(P, false);
      const to = all(g.getAttribute('_shut'), true);
      const nFrom = all(N, false);
      const nTo = all(g.getAttribute('_shutn'), true);
      g.deleteAttribute('_shut');
      g.deleteAttribute('_shutn');
      const at = new THREE.BufferAttribute(from.slice(), 3);
      const normal = new THREE.BufferAttribute(nFrom.slice(), 3);
      at.setUsage(THREE.DynamicDrawUsage);
      normal.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('position', at);
      g.setAttribute('normal', normal);
      const box = new THREE.Box3();
      const p = new THREE.Vector3();
      for (let i = 0; i < from.length; i += 3) {
        drop = Math.max(drop, from[i + 1] - to[i + 1]);
        box.expandByPoint(p.fromArray(from, i));
        box.expandByPoint(p.fromArray(to, i));
      }
      g.boundingBox = box;
      g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
      return { mesh, from, to, nFrom, nTo, at, normal }; // room for every pose, so nothing has to be measured again
    });
    this.drop = drop;
    this.bottom = Math.min(
      ...this.cloths.map(c => {
        let low = Infinity;
        for (let i = 1; i < c.from.length; i += 3) low = Math.min(low, c.from[i]);
        return low + c.mesh.matrixWorld.elements[13];
      }),
    );
  }
  veil(pane: Pane, meshes: THREE.Mesh[]) {
    this.veils.push({ pane, meshes });
    this.place();
  }
  /** The middle of what it covers once it is closed. */
  get window() {
    const box = new THREE.Box3();
    const p = new THREE.Vector3();
    for (const { mesh, to } of this.cloths)
      for (let i = 0; i < to.length; i += 3) box.expandByPoint(p.fromArray(to, i).applyMatrix4(mesh.matrixWorld));
    return box.getCenter(p);
  }
  get meshes() {
    return this.cloths.map(c => c.mesh);
  }
  /** How much of its window is covered, from 0 to 1. */
  get shut() {
    return this.open;
  }
  get label() {
    const { cover, say } = this.cfg;
    return `${cover!.kind === 'drop' ? (this.target ? 'Raise' : 'Lower') : this.target ? 'Open' : 'Close'} the ${say}`;
  }

  place() {
    if (!this.cloths) return;
    const t = this.open;
    const drops = this.cfg.cover!.kind === 'drop';
    const down = t * this.drop;
    for (const { mesh, from, to, nFrom, nTo, at, normal } of this.cloths) {
      const a = at.array as Float32Array;
      const b = normal.array as Float32Array;
      for (let i = 0; i < a.length; i += 3) {
        // A shade: what is still folded rides on the bottom rail, and lets go of it where it is needed above.
        let k = t;
        const y0 = from[i + 1];
        const y1 = to[i + 1];
        if (drops) k = Math.min(1, Math.max(0, (down - (y0 - y1)) / SOFT + t));
        a[i] = from[i] + (to[i] - from[i]) * k;
        a[i + 1] = drops ? Math.max(y1, y0 - down) : y0 + (y1 - y0) * k;
        a[i + 2] = from[i + 2] + (to[i + 2] - from[i + 2]) * k;
        const x = nFrom[i] + (nTo[i] - nFrom[i]) * k;
        const y = nFrom[i + 1] + (nTo[i + 1] - nFrom[i + 1]) * k;
        const z = nFrom[i + 2] + (nTo[i + 2] - nFrom[i + 2]) * k;
        const l = Math.hypot(x, y, z) || 1;
        b[i] = x / l;
        b[i + 1] = y / l;
        b[i + 2] = z / l;
      }
      at.needsUpdate = normal.needsUpdate = true;
      moved(mesh);
      if (this.t === this.target) this.picker.refresh(mesh);
    }
    for (const { pane, meshes } of this.veils) {
      pane.rail.z = this.bottom - down;
      for (const m of meshes) touch(m.material as THREE.Material);
    }
  }
  tick(dt: number) {
    if (this.t === this.target) return false;
    this.t +=
      Math.sign(this.target - this.t) * Math.min(Math.abs(this.target - this.t), dt / SECONDS[this.cfg.cover!.kind]);
    this.place();
    return true;
  }
}

/** All covers of one room. */
export interface Shade {
  name: string;
  zone: string;
  /** How much of the light that all its covers keep out is kept out now. */
  shut: number;
}
interface Pair {
  at: THREE.Vector3;
  area: number;
  covers: Cover[];
}
const windows = new WeakMap<Cover, Pair>();
const NEAR = 0.45; // meters between a shade and the curtain in front of the same window
/** Which covers hang in front of the same window. */
function pair(all: Cover[]) {
  const found: Pair[] = [];
  for (const o of all) {
    const at = o.window;
    const area = o.cfg.cover!.area ?? 0;
    const w =
      found.find(
        q => Math.hypot(q.at.x - at.x, q.at.z - at.z) < NEAR && q.covers[0].cfg.cover!.group === o.cfg.cover!.group,
      ) ?? (found.push({ at, area: 0, covers: [] }), found[found.length - 1]);
    w.area = Math.max(w.area, area);
    w.covers.push(o);
    windows.set(o, w);
  }
}
/** The light that gets past everything in front of a window. Behind a blackout shade it does not matter what the curtain does, and a thin curtain alone keeps out little. */
const past = (w: Pair, t: (o: Cover) => number) =>
  w.covers.reduce((k, o) => k * (1 - (1 - (o.cfg.cover!.clear ?? 0)) * t(o)), 1);
export function shades(openings: Opening[], zone_of: Record<string, string> = {}): Shade[] {
  const covers = openings.filter((o): o is Cover => o instanceof Cover && !!o.cfg.cover!.group && !o.cfg.cover!.fixed);
  if (covers.some(o => !windows.has(o))) pair(covers);
  const all = new Map<string, Shade & { area: number }>();
  for (const w of new Set(covers.map(o => windows.get(o)!))) {
    const { group } = w.covers[0].cfg.cover! as Required<CoverConfig>;
    const room = w.covers[0].cfg.room;
    const s = all.get(group) ?? { name: group, zone: zone_of[room] ?? room, shut: 0, area: 0 };
    const kept = 1 - past(w, () => 1);
    s.shut += ((1 - past(w, o => ease(o.t))) / Math.max(kept, 1e-3)) * w.area;
    s.area += w.area;
    all.set(group, s);
  }
  return [...all.values()].map(({ name, zone, shut, area }) => ({ name, zone, shut: Math.min(1, shut / area) }));
}
