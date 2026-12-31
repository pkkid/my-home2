// Search trees: what the visitor bumps into and what they look at. Large ones are built by a helper, see search.worker.ts.
import * as THREE from 'three/webgpu';
import { MeshBVH } from 'three-mesh-bvh';

/** All meshes as one shape. who tells which mesh a point came from, and starts where the points of each mesh begin. to: the axes of the result, those of the house if missing. */
export function join(meshes: THREE.Mesh[], to?: THREE.Matrix4 | 'own') {
  let n = 0;
  let k = 0;
  for (const m of meshes) {
    const g = m.geometry;
    const c = g.getAttribute('position').count;
    n += c;
    k += g.index?.count ?? c;
  }
  const points = new Float32Array(n * 3);
  const who = new Uint16Array(n);
  const index = new Uint32Array(k);
  const starts = new Uint32Array(meshes.length);
  const v = new THREE.Vector3();
  const way = new THREE.Matrix4();
  let at = 0;
  let i = 0;
  meshes.forEach((m, w) => {
    starts[w] = at;
    const g = m.geometry;
    const q = g.getAttribute('position') as THREE.BufferAttribute;
    if (to !== 'own') {
      way.copy(m.matrixWorld);
      if (to) way.premultiply(to);
    }
    for (let j = 0; j < q.count; j++) {
      v.fromBufferAttribute(q, j);
      if (to !== 'own') v.applyMatrix4(way);
      v.toArray(points, (at + j) * 3);
      who[at + j] = w;
    }
    if (g.index) {
      const a = g.index.array;
      for (let j = 0; j < a.length; j++) index[i++] = a[j] + at;
    } else for (let j = 0; j < q.count; j++) index[i++] = at + j;
    at += q.count;
  });
  return { points, index, who, starts };
}
const shape = (points: Float32Array, index: Uint32Array) => {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(points, 3));
  g.setIndex(new THREE.BufferAttribute(index, 1));
  return g;
};
/** At once. For small things. */
export const search = (points: Float32Array, index: Uint32Array) => new MeshBVH(shape(points, index), { maxDepth: 80 });

let helper: Worker | null = null;
let id = 0;
const open = new Map<number, (bvh: MeshBVH | null) => void>();
/** The same, built by the helper. */
export async function searchLater(points: Float32Array, index: Uint32Array): Promise<MeshBVH> {
  if (index.length < 30000 || typeof Worker === 'undefined') return search(points, index);
  if (!helper) {
    helper = new Worker(new URL('./search.worker.ts', import.meta.url), { type: 'module' });
    helper.onmessage = ({ data: d }) => {
      const done = open.get(d.id)!;
      open.delete(d.id);
      done(
        MeshBVH.deserialize(
          { version: 1, roots: d.roots, index: d.index, indirectBuffer: null } as any,
          shape(d.points, d.index),
        ),
      );
    };
    helper.onerror = e => {
      console.warn('search helper', e.message);
      for (const f of open.values()) f(null);
      open.clear();
    };
  }
  const n = id++;
  const bvh = await new Promise<MeshBVH | null>(done => {
    open.set(n, done);
    helper!.postMessage({ id: n, points, index });
  }); // sent as copies, so nothing is lost if the helper fails
  return bvh ?? search(points, index);
}
