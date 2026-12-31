// What the sun sees of a room: everything that never moves, joined into a few plain shapes. The sun's maps are drawn several
// times a second, and a thousand small things cost a thousand times the work of one.
import * as THREE from 'three/webgpu';
import { SHADE_LAYER, SHADE_LAYERS, STILL_LAYER } from './camera-layers';
import type { Spot } from './sight';

const CELL = 4;
const SPECK = 0.006;
const WALL = 1.6;
/** How close together points may be in the versions for the sun's sharpest map, the second, the third, and the widest, in meters. About half a pixel of that map, so that no shape shadows itself. 0: every point. */
const DETAIL = [0, 0.004, 0.015, 0.035];
const SMALL_MAPS = [0.004, 0.009, 0.03, 0.07];
const dark = new THREE.MeshBasicNodeMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
(dark as any).shadowSide = THREE.DoubleSide;

/** The same shape for the wide maps, where nobody can see details: points closer together than so many meters become one, and triangles that vanish are left out. */
function rough(at: Float32Array, index: Uint32Array, low: THREE.Vector3, step: number, spans: Span[]) {
  let size = 1024;
  while (size < (at.length / 3) * 2) size *= 2;
  const slots = new Int32Array(size).fill(-1);
  const n = at.length / 3;
  const cells = new Int32Array(n * 3);
  const one = new Uint32Array(n);
  for (let i = 0; i < n; i++) {
    const x = (cells[i * 3] = Math.floor((at[i * 3] - low.x) / step));
    const y = (cells[i * 3 + 1] = Math.floor((at[i * 3 + 1] - low.y) / step));
    const z = (cells[i * 3 + 2] = Math.floor((at[i * 3 + 2] - low.z) / step));
    let h = (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)) & (size - 1);
    for (; ; h = (h + 1) & (size - 1)) {
      const j = slots[h];
      if (j < 0) {
        slots[h] = one[i] = i;
        break;
      }
      if (cells[j * 3] === x && cells[j * 3 + 1] === y && cells[j * 3 + 2] === z) {
        one[i] = j;
        break;
      }
    }
  }
  const to = spans.length ? new Uint32Array(index.length / 3 + 1) : null;
  let k = 0;
  let m = 0;
  const out = new Uint32Array(index.length);
  for (let i = 0; i < index.length; i += 3) {
    if (to) to[i / 3] = k;
    const a = one[index[i]];
    const b = one[index[i + 1]];
    const c = one[index[i + 2]];
    if (a !== b && b !== c && a !== c) {
      out[k++] = a;
      out[k++] = b;
      out[k++] = c;
    }
  }
  const name = new Int32Array(n).fill(-1);
  const points = new Float32Array(Math.min(n, k) * 3);
  for (let i = 0; i < k; i++) {
    const p = out[i];
    if (name[p] < 0) {
      name[p] = m;
      points.set(at.subarray(p * 3, p * 3 + 3), m++ * 3);
    }
    out[i] = name[p];
  }
  if (to) to[index.length / 3] = k;
  return {
    at: points.slice(0, m * 3),
    index: out.slice(0, k),
    spans: spans.map(s => ({ ...s, from: to![s.from / 3], to: to![s.to / 3] })),
  };
}

/** The triangles of something that can be taken away later, as a part of the list of corners. was: what stood there, while it is away. */
interface Span {
  item: string;
  from: number;
  to: number;
  was?: ArrayLike<number> | null;
}

/** Joins the shadows of still things, by room and by place. They stop throwing their own. of: what can be taken out of a mesh. */
export function casters(meshes: THREE.Mesh[], small: boolean, of: (m: THREE.Mesh) => Span[] = () => []) {
  const groups = new Map<string, { list: THREE.Mesh[]; zones: string[]; wall: boolean }>();
  const mid = new THREE.Vector3();
  const p = new THREE.Vector3();
  const out: THREE.Mesh[] = [];
  for (const m of meshes) {
    const mat = m.material as any;
    const s: Spot | undefined = m.userData.spot;
    if (
      !m.castShadow ||
      !s ||
      mat.transparent ||
      mat.alphaTest > 0 ||
      mat.positionNode ||
      mat.maskNode ||
      mat.maskShadowNode ||
      (m as any).isInstancedMesh
    )
      continue;
    m.castShadow = false;
    if (m.layers.isEnabled(0)) m.layers.set(STILL_LAYER);
    if (s.size < SPECK) continue;
    s.box.getCenter(mid);
    const key = `${s.zones.join()}|${s.size > CELL ? 'large' : [mid.x, mid.y, mid.z].map(v => Math.floor(v / CELL)).join()}`;
    let g = groups.get(key);
    if (!g) groups.set(key, (g = { list: [], zones: s.zones, wall: false }));
    g.list.push(m);
    g.wall ||= s.size > WALL;
  }
  for (const [key, { list, zones, wall }] of groups) {
    const large = key.endsWith('large');
    let points = 0;
    let corners = 0;
    for (const { geometry: g } of list) {
      points += g.attributes.position.count;
      corners += g.index ? g.index.count : g.attributes.position.count;
    }
    const at = new Float32Array(points * 3);
    const index = new Uint32Array(corners);
    const spans: Span[] = [];
    let v = 0;
    let k = 0;
    for (const m of list) {
      for (const s of of(m)) spans.push({ ...s, from: k + s.from, to: k + s.to });
      const { position } = m.geometry.attributes;
      const ix = m.geometry.index;
      const first = v;
      for (let i = 0; i < position.count; i++, v++) {
        p.fromBufferAttribute(position, i).applyMatrix4(m.matrixWorld);
        at[v * 3] = p.x;
        at[v * 3 + 1] = p.y;
        at[v * 3 + 2] = p.z;
      }
      if (ix) for (let i = 0; i < ix.count; i++) index[k++] = first + ix.getX(i);
      else for (let i = 0; i < position.count; i++) index[k++] = first + i;
    }
    const add = (at: Float32Array, index: Uint32Array, layer: number, spans: Span[]) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(at, 3));
      g.setIndex(new THREE.BufferAttribute(index, 1));
      g.computeBoundingBox();
      g.computeBoundingSphere();
      const mesh = new THREE.Mesh(g, dark);
      mesh.name = 'shadows';
      mesh.castShadow = true;
      mesh.layers.set(layer);
      mesh.userData = {
        role: 'shade',
        spans: spans.filter(s => s.to > s.from),
        spot: { zones, box: g.boundingBox!, size: 1e3, pad: 0, wall } satisfies Spot,
      };
      out.push(mesh);
    };
    if (large) {
      add(at, index, SHADE_LAYER, spans);
      continue;
    } // walls and roofs keep every point, so that no light gets through a gap
    const low = new THREE.Vector3(Infinity, Infinity, Infinity);
    for (let i = 0; i < at.length; i += 3) low.min(p.set(at[i], at[i + 1], at[i + 2]));
    (small ? SMALL_MAPS : DETAIL).forEach((step, i) => {
      const q = step ? rough(at, index, low, step, spans) : { at, index, spans };
      if (q.index.length) add(q.at, q.index, SHADE_LAYERS[i], q.spans);
    });
  }
  return out;
}
