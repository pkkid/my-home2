// The patio umbrella opens: cloth, ribs, and struts swing around the hub, which rises as the upper pole slides out of the lower one. The asset says where every
// point is once it is open (attribute _open, measured from the hub: assets/patio-umbrella-red/build.py). Only while it moves are the points worked out again.
import * as THREE from 'three/webgpu';

/** How far the ribs stay behind the cloth on the way, in radians, so that they never poke through its folds. */
const BEHIND = 0.13;
interface Piece {
  mesh: THREE.Mesh;
  /** For every point: how far from the hub, how far up from straight down, and which way, each closed and what is added until it is open. */
  way: Float32Array;
  shut: Float32Array;
  open: Float32Array;
  at: THREE.BufferAttribute;
  normal: THREE.BufferAttribute;
  behind: number;
}

export class Unfold {
  private pieces: Piece[] = [];
  private last = -1;
  constructor(
    meshes: THREE.Mesh[],
    private rise: number,
    behind: boolean,
  ) {
    for (const mesh of meshes) {
      const old = mesh.geometry;
      const P = old.getAttribute('position');
      const N = old.getAttribute('normal');
      const O = old.getAttribute('_open');
      const g = old.clone();
      const n = P.count;
      const way = new Float32Array(n * 6);
      const shut = new Float32Array(n * 3);
      const end = new Float32Array(n * 3);
      const TAU = Math.PI * 2;
      if (!O) continue;
      for (let i = 0; i < n; i++) {
        const x = P.getX(i);
        const y = P.getY(i);
        const z = P.getZ(i);
        const a = O.getX(i);
        const b = O.getZ(i);
        const c = -O.getY(i);
        const far = Math.hypot(x, y, z);
        const up = Math.atan2(Math.hypot(x, z), -y);
        const turn = Math.atan2(z, x);
        const by = Math.atan2(c, a) - turn; // the file's own numbers keep Blender's axes
        way.set(
          [
            far,
            Math.hypot(a, b, c) - far,
            up,
            Math.atan2(Math.hypot(a, c), -b) - up,
            turn,
            by - TAU * Math.round(by / TAU),
          ],
          i * 6,
        );
        shut.set([N.getX(i), N.getY(i), N.getZ(i)], i * 3);
        end.set([a, b, c], i * 3);
      }
      const at = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
      const normal = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
      at.setUsage(THREE.DynamicDrawUsage);
      normal.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('position', at);
      g.setAttribute('normal', normal);
      g.deleteAttribute('_open');
      mesh.geometry = g;
      this.pieces.push({
        mesh,
        way,
        shut,
        open: smooth(end, g.index!, shut, P),
        at,
        normal,
        behind: behind ? BEHIND : 0,
      });
    }
    this.place(0);
    for (const {
      mesh: { geometry: g },
      way,
    } of this.pieces) {
      let far = 0;
      for (let i = 0; i < way.length; i += 6) far = Math.max(far, way[i], way[i] + way[i + 1]);
      g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, rise / 2, 0), far + rise / 2);
      g.boundingBox = new THREE.Box3(new THREE.Vector3(-1.45, -far, -1.45), new THREE.Vector3(1.45, rise + 0.1, 1.45));
    } // closed and open
  }
  get meshes() {
    return this.pieces.map(p => p.mesh);
  }

  /** k: 0 closed, 1 open. */
  place(k: number) {
    if (k === this.last) return;
    this.last = k;
    const lag = 4 * k * (1 - k);
    for (const { way, shut, open, at, normal, behind } of this.pieces) {
      const p = at.array as Float32Array;
      const n = normal.array as Float32Array;
      const back = lag * behind;
      for (let i = 0, w = 0; i < p.length; i += 3, w += 6) {
        const far = way[w] + way[w + 1] * k;
        const up = Math.max(0, way[w + 2] + way[w + 3] * k - (way[w + 3] > 0.3 ? back : 0));
        const turn = way[w + 4] + way[w + 5] * k;
        const out = far * Math.sin(up);
        p[i] = out * Math.cos(turn);
        p[i + 1] = this.rise * k - far * Math.cos(up);
        p[i + 2] = out * Math.sin(turn);
        const x = shut[i] + (open[i] - shut[i]) * k;
        const y = shut[i + 1] + (open[i + 1] - shut[i + 1]) * k;
        const z = shut[i + 2] + (open[i + 2] - shut[i + 2]) * k;
        const l = Math.hypot(x, y, z) || 1;
        n[i] = x / l;
        n[i + 1] = y / l;
        n[i + 2] = z / l;
      }
      at.needsUpdate = normal.needsUpdate = true;
    }
  }
}

/** Which way the surface looks once it is open. Points that lie in one spot and looked the same way before still do. */
function smooth(
  at: Float32Array,
  index: THREE.BufferAttribute,
  shut: Float32Array,
  was: THREE.BufferAttribute | THREE.InterleavedBufferAttribute,
) {
  const n = at.length / 3;
  const sums = new Map<string, THREE.Vector3>();
  const out = new Float32Array(at.length);
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const c = new THREE.Vector3();
  const spots: THREE.Vector3[] = [];
  const cut = (v: number, k: number) => Math.round(v * k);
  for (let i = 0; i < n; i++) {
    const key = [
      cut(was.getX(i), 1e4),
      cut(was.getY(i), 1e4),
      cut(was.getZ(i), 1e4),
      cut(shut[i * 3], 8),
      cut(shut[i * 3 + 1], 8),
      cut(shut[i * 3 + 2], 8),
    ].join();
    let s = sums.get(key);
    if (!s) sums.set(key, (s = new THREE.Vector3()));
    spots.push(s);
  }
  for (let i = 0; i < index.count; i += 3) {
    const [p, q, r] = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
    a.fromArray(at, p * 3);
    b.fromArray(at, q * 3).sub(a);
    c.fromArray(at, r * 3).sub(a);
    b.cross(c);
    for (const v of new Set([spots[p], spots[q], spots[r]])) v.add(b);
  }
  spots.forEach((s, i) => {
    a.copy(s)
      .normalize()
      .toArray(out, i * 3);
  });
  return out;
}
