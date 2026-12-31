// The soft dark patches under loose things. What can be picked up or pushed leaves no shadow in the light maps, so it brings its own: a small picture made by
// pipeline/bl/contacts.py, lying flat under it. All patches of a room are one shape, so they cost one draw, and only their corners change when something is moved.
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import { still, moved } from './still';
import { tsl } from './tsl';
const { texture, uv, vec3 } = tsl;

/** at: where it lies. u, v: its two sides. box: what the picture covers, reach: how far the surface goes, both as u0, v0, u1, v1. */
export interface ContactConfig {
  item: string;
  zone: string;
  at: number[];
  u: number[];
  v: number[];
  box: number[];
  reach: number[];
  picture: string;
  within?: string;
  chunk?: string;
}
interface Patch {
  cfg: ContactConfig;
  mesh: THREE.Mesh;
  first: number;
  /** Where it was built, how it was moved since, and how far a chair is pulled out. */
  at: THREE.Vector3;
  u: THREE.Vector3;
  v: THREE.Vector3;
  moved: THREE.Matrix4;
  slid: THREE.Vector3;
  gone: boolean;
  reach: number[];
}

const SIZE = 48;
const WIDE = 24;
const NEAR = 0.7;
const p = new THREE.Vector3(); // NEAR: how far chairs and the like may go before the patches of a room count as being elsewhere

export class Contacts {
  private tiles = new Map<string, number>();
  private rows = 1;
  private material: THREE.Material;
  private patches = new Map<string, Patch>();

  constructor(pictures: Record<string, string>) {
    const all = Object.entries(pictures);
    this.rows = Math.max(1, Math.ceil(all.length / WIDE));
    const w = WIDE * SIZE;
    const data = new Uint8Array(w * this.rows * SIZE);
    all.forEach(([name, text], n) => {
      this.tiles.set(name, n);
      const tile = atob(text);
      const x = (n % WIDE) * SIZE;
      const y = Math.floor(n / WIDE) * SIZE;
      for (let j = 0; j < SIZE; j++)
        for (let i = 0; i < SIZE; i++) data[(y + j) * w + x + i] = tile.charCodeAt(j * SIZE + i);
    });
    const t = new THREE.DataTexture(data, w, this.rows * SIZE, THREE.RedFormat);
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.needsUpdate = true;
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
    m.colorNode = vec3(0);
    m.opacityNode = texture(t, uv()).r;
    this.material = still(m);
  }

  /** The patches of one room, a shape for each part of it. locate: tells the house where a shape is. */
  add(list: ContactConfig[], apart: Set<string>, locate: (m: THREE.Mesh, c: ContactConfig) => void) {
    const groups = new Map<string, ContactConfig[]>();
    const out: { mesh: THREE.Mesh; cfg: ContactConfig }[] = [];
    for (const c of list) {
      const k = [c.zone, apart.has(c.item) ? 'held' : c.within].join('|');
      groups.set(k, [...(groups.get(k) ?? []), c]);
    }
    for (const [name, some] of groups) {
      const g = new THREE.BufferGeometry();
      const n = some.length;
      const index = new Uint16Array(n * 6);
      const mesh = new THREE.Mesh(g, this.material);
      mesh.name = `contacts ${name}`;
      mesh.renderOrder = -1;
      mesh.matrixAutoUpdate = false;
      for (const [k, size] of [
        ['position', 3],
        ['uv', 2],
      ] as const)
        g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(n * 4 * size), size));
      for (let i = 0; i < n; i++)
        index.set(
          [0, 1, 2, 0, 2, 3].map(q => q + i * 4),
          i * 6,
        );
      g.setIndex(new THREE.BufferAttribute(index, 1));
      some.forEach((cfg, first) => {
        const q: Patch = {
          cfg,
          mesh,
          first,
          at: toThree(cfg.at),
          u: toThree(cfg.u),
          v: toThree(cfg.v),
          moved: new THREE.Matrix4(),
          slid: new THREE.Vector3(),
          gone: false,
          reach: cfg.reach,
        };
        this.patches.set(cfg.item, q);
        this.write(q);
      });
      this.measure(mesh);
      locate(mesh, some[0]);
      out.push({ mesh, cfg: some[0] });
    }
    return out;
  }
  /** A little more room than needed, so that a chair that slides out changes nothing. */
  private measure(m: THREE.Mesh) {
    const g = m.geometry;
    const box = new THREE.Box3()
      .setFromBufferAttribute(g.getAttribute('position') as THREE.BufferAttribute)
      .expandByScalar(NEAR);
    g.computeBoundingBox = () => {
      g.boundingBox = box.clone();
    };
    g.computeBoundingBox();
    g.boundingSphere = box.getBoundingSphere(new THREE.Sphere());
  }

  private write(q: Patch) {
    const { box, reach, picture } = { ...q.cfg, reach: q.reach };
    const at = q.mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
    const to = q.mesh.geometry.getAttribute('uv') as THREE.BufferAttribute;
    const n = this.tiles.get(picture) ?? 0;
    const tx = n % WIDE;
    const ty = Math.floor(n / WIDE);
    [
      [0, 1],
      [2, 1],
      [2, 3],
      [0, 3],
    ].forEach(([i, j], k) => {
      const u = reach[i];
      const v = reach[j];
      const a = (u - box[0]) / (box[2] - box[0]);
      const b = (v - box[1]) / (box[3] - box[1]);
      if (q.gone) p.copy(q.at);
      else p.copy(q.at).addScaledVector(q.u, u).addScaledVector(q.v, v);
      p.add(q.slid).applyMatrix4(q.moved);
      at.setXYZ(q.first * 4 + k, p.x, p.y, p.z);
      to.setXY(q.first * 4 + k, (tx + a) / WIDE, (ty + b) / this.rows);
    });
    at.needsUpdate = to.needsUpdate = true;
    moved(q.mesh);
  }

  /** A chair is pulled out this far. */
  slide(item: string, by: THREE.Vector3) {
    const q = this.patches.get(item);
    if (q) {
      q.slid.copy(by);
      this.write(q);
    }
  }
  /** The thing was moved like this from where it was built. Null: somebody holds it. Returns the shape it belongs to.
   *  far: how far the surface goes from a spot on it in some direction, at most so far. */
  move(
    item: string,
    by: THREE.Matrix4 | null,
    far?: (from: THREE.Vector3, way: THREE.Vector3, most: number) => number,
  ) {
    const q = this.patches.get(item);
    if (!q) return null;
    q.gone = !by;
    if (by) q.moved.copy(by);
    q.reach = q.cfg.reach;
    if (by && far) {
      const { box } = q.cfg;
      const from = q.at.clone().applyMatrix4(by);
      const go = (v: THREE.Vector3, most: number) =>
        Math.sign(most) *
        far(
          from,
          v
            .clone()
            .transformDirection(by)
            .multiplyScalar(Math.sign(most) || 1),
          Math.abs(most),
        );
      q.reach = [go(q.u, box[0]), go(q.v, box[1]), go(q.u, box[2]), go(q.v, box[3])];
    }
    this.write(q);
    if (by) this.measure(q.mesh);
    return q.mesh;
  }
}
