// Finds what is in the middle of the view. All still objects of a room share one search tree, so looking around costs next to nothing.
import * as THREE from 'three/webgpu';
import type { MeshBVH } from 'three-mesh-bvh';
import { join, search, searchLater } from './search';
import { sink } from './small';

/** vertex: a corner of the triangle that was hit, counted within its mesh. normal: which way the surface faces there, or the other way. */
export interface Seen {
  normal: THREE.Vector3;
  vertex: number;
  object: THREE.Object3D;
  point: THREE.Vector3;
  distance: number;
}
/** Everything near one spot, for many looks at once. moving: it was hit on something that is not part of the still house. */
export interface Nearby {
  aim(
    from: THREE.Vector3,
    way: THREE.Vector3,
    far: number,
  ): { object: THREE.Object3D; moving: boolean; point: THREE.Vector3; distance: number } | null;
}
interface Part {
  mesh: THREE.Mesh;
  bvh: MeshBVH;
}
interface Group {
  root: THREE.Object3D;
  meshes: THREE.Mesh[];
  still: ReturnType<typeof tree> | null;
  moving: Part[];
}

function tree(meshes: THREE.Mesh[], own: boolean) {
  const { points, index, who, starts } = join(meshes, own ? 'own' : undefined);
  return { bvh: search(points, index), who, starts };
}
/** The same for all still things of a room, built beside the picture. */
export async function treeLater(meshes: THREE.Mesh[]) {
  const { points, index, who, starts } = join(meshes);
  return { bvh: await searchLater(points, index), who, starts };
}

export class Picker {
  /** Things nobody can point at now, such as what they hold. */
  readonly skip = new Set<THREE.Object3D>();
  /** Single things to look through, such as furniture that is being moved. */
  without: ((o: THREE.Object3D, vertex: number) => boolean) | null = null;
  private groups: Group[] = [];
  private inv = new THREE.Matrix4();
  private local = new THREE.Ray();

  /** root: while it is hidden, nothing in it is found. */
  add(
    root: THREE.Object3D,
    meshes: THREE.Mesh[],
    moving: THREE.Mesh[],
    still = meshes.length ? tree(meshes, false) : null,
  ) {
    this.groups.push({ root, meshes, still, moving: moving.map(mesh => ({ mesh, bvh: tree([mesh], true).bvh })) });
  }

  remove(root: THREE.Object3D) {
    const i = this.groups.findIndex(g => g.root === root);
    if (i >= 0) this.groups.splice(i, 1);
    this.skip.delete(root);
  }
  /** Looks through some points of a mesh from now on, or no longer. */
  hole(mesh: THREE.Mesh, low: number, high: number, on: boolean) {
    for (const g of this.groups) {
      const w = g.still ? g.meshes.indexOf(mesh) : -1;
      if (w >= 0)
        sink(
          g.still!.bvh.geometry.getAttribute('position') as THREE.BufferAttribute,
          g.still!.starts[w],
          mesh,
          low,
          high,
          on,
          mesh.matrixWorld,
        );
      for (const m of g.moving)
        if (m.mesh === mesh)
          sink(m.bvh.geometry.getAttribute('position') as THREE.BufferAttribute, 0, mesh, low, high, on, null);
    }
  }

  /** After still things of a room were moved. */
  async again(root: THREE.Object3D) {
    const g = this.groups.find(g => g.root === root);
    if (g?.meshes.length) g.still = await treeLater(g.meshes);
  }

  /** After the shape of a moving mesh changed. */
  refresh(mesh: THREE.Mesh) {
    for (const g of this.groups)
      for (const m of g.moving)
        if (m.mesh === mesh) {
          const to = m.bvh.geometry.getAttribute('position') as THREE.BufferAttribute;
          const from = mesh.geometry.getAttribute('position');
          const v = new THREE.Vector3();
          for (let i = 0; i < from.count; i++) {
            v.fromBufferAttribute(from as any, i);
            to.setXYZ(i, v.x, v.y, v.z);
          }
          m.bvh.refit();
        }
  }

  /** Gathers what is in a box, so that asking for many rays there costs little. */
  near(box: THREE.Box3): Nearby {
    const still: Group[] = [];
    const moving: { mesh: THREE.Mesh; bvh: MeshBVH; back: THREE.Matrix4 }[] = [];
    const ball = new THREE.Sphere();
    const all = new THREE.Box3();
    const ray = new THREE.Ray();
    const local = new THREE.Ray();
    for (const g of this.groups) {
      if (!g.root.visible || this.skip.has(g.root)) continue;
      if (g.still && g.still.bvh.getBoundingBox(all).intersectsBox(box)) still.push(g);
      for (const { mesh, bvh } of g.moving)
        if (
          mesh.visible &&
          box.intersectsSphere(bvh.getBoundingBox(all).getBoundingSphere(ball).applyMatrix4(mesh.matrixWorld))
        )
          moving.push({ mesh, bvh, back: mesh.matrixWorld.clone().invert() });
    }
    return {
      aim: (from, way, far) => {
        ray.origin.copy(from);
        ray.direction.copy(way);
        let best = far;
        let found: ReturnType<Nearby['aim']> = null;
        for (const g of still) {
          const h = g.still!.bvh.raycastFirst(ray, THREE.DoubleSide, 0, best);
          if (h && h.distance < best) {
            best = h.distance;
            found = { object: g.meshes[g.still!.who[h.face!.a]], moving: false, point: h.point, distance: best };
          }
        }
        for (const { mesh, bvh, back } of moving) {
          const h = bvh.raycastFirst(local.copy(ray).applyMatrix4(back), THREE.DoubleSide);
          if (!h) continue;
          const p = h.point.applyMatrix4(mesh.matrixWorld);
          const d = p.distanceTo(from);
          if (d < best) {
            best = d;
            found = { object: mesh, moving: true, point: p, distance: d };
          }
        }
        return found;
      },
    };
  }

  /** The nearest thing along a ray, up to `far` meters away. */
  aim(ray: THREE.Ray, far: number): Seen | null {
    let best = far;
    let found: Seen | null = null;
    for (const g of this.groups) {
      if (!g.root.visible || this.skip.has(g.root)) continue;
      const h = !g.still
        ? null
        : this.without
          ? g.still.bvh
              .raycast(ray, THREE.DoubleSide, 0, best)
              .filter(h => {
                const a = h.face!.a;
                const w = g.still!.who[a];
                return !this.without!(g.meshes[w], a - g.still!.starts[w]);
              })
              .sort((a, b) => a.distance - b.distance)[0]
          : g.still.bvh.raycastFirst(ray, THREE.DoubleSide, 0, best);
      if (h && h.distance < best) {
        best = h.distance;
        const a = h.face!.a;
        const w = g.still!.who[a];
        found = {
          object: g.meshes[w],
          vertex: a - g.still!.starts[w],
          normal: h.face!.normal.clone(),
          point: h.point,
          distance: best,
        };
      }
      for (const { mesh, bvh } of g.moving) {
        if (!mesh.visible || this.without?.(mesh, 0)) continue;
        const q = bvh.raycastFirst(
          this.local.copy(ray).applyMatrix4(this.inv.copy(mesh.matrixWorld).invert()),
          THREE.DoubleSide,
        );
        if (!q) continue;
        const p = q.point.applyMatrix4(mesh.matrixWorld);
        const d = p.distanceTo(ray.origin);
        if (d < best) {
          best = d;
          found = {
            object: mesh,
            vertex: q.face!.a,
            normal: q.face!.normal.clone().transformDirection(mesh.matrixWorld),
            point: p,
            distance: d,
          };
        }
      }
    }
    return found;
  }
}
