// Cuts something out of the joined shapes of a room, so that it can move. It keeps the light that was baked for it. As long as it stands in its place, the joined shapes are drawn as they are.
import * as THREE from 'three/webgpu';
import { reshape } from '../engine/flat';
import { moved } from '../engine/still';
import type { World } from '../engine/world';

export class Cutout {
  readonly group = new THREE.Group();
  private cut: { mesh: THREE.Mesh; index: THREE.BufferAttribute; at: number[]; was: number[] }[] = [];
  private out = false;
  /** space: everything that lies in it as a whole belongs to the thing. at: its origin. */
  constructor(
    private world: World,
    chunk: string,
    space: THREE.Box3,
    at: THREE.Vector3,
  ) {
    const kept = world.kept.get(chunk)!;
    const v = new THREE.Vector3();
    const n = new THREE.Matrix3();
    this.group.position.copy(at);
    this.group.visible = false;
    kept.group.add(this.group);
    this.group.updateMatrixWorld(true);
    const back = this.group.matrixWorld.clone().invert();
    for (const mesh of new Set([...kept.meshes, ...kept.shades])) {
      const g = mesh.geometry;
      const { index } = g;
      if (!index || mesh.userData.role === 'blocker') continue;
      mesh.updateWorldMatrix(true, false);
      if (!g.boundingBox) g.computeBoundingBox();
      if (!g.boundingBox!.clone().applyMatrix4(mesh.matrixWorld).intersectsBox(space)) continue;
      const pos = g.getAttribute('position');
      const ix = index.array;
      const known = new Int8Array(pos.count);
      const has = (i: number) =>
        (known[i] ||= space.containsPoint(
          v.fromBufferAttribute(pos as THREE.BufferAttribute, i).applyMatrix4(mesh.matrixWorld),
        )
          ? 1
          : -1) > 0;
      const mine: number[] = [];
      const spots: number[] = [];
      for (let i = 0; i < ix.length; i += 3)
        if (has(ix[i]) && has(ix[i + 1]) && has(ix[i + 2])) {
          mine.push(ix[i], ix[i + 1], ix[i + 2]);
          spots.push(i, i + 1, i + 2);
        }
      if (!mine.length) continue;
      this.cut.push({ mesh, index, at: spots, was: mine });
      if (!kept.meshes.includes(mesh)) continue;
      const to = back.clone().multiply(mesh.matrixWorld);
      const seen = new Map<number, number>();
      const list = mine.map(q => {
        let k = seen.get(q);
        if (k === undefined) seen.set(q, (k = seen.size));
        return k;
      });
      const one = new THREE.BufferGeometry();
      n.getNormalMatrix(to);
      for (const [name, a] of Object.entries(g.attributes) as [string, THREE.BufferAttribute][]) {
        const size = a.itemSize;
        const data = new Float32Array(seen.size * size);
        let k = 0;
        for (const q of seen.keys()) {
          if (name === 'position' || name === 'normal') {
            v.fromBufferAttribute(a, q);
            if (name === 'position') v.applyMatrix4(to);
            else v.applyMatrix3(n).normalize();
            v.toArray(data, k);
          } else for (let c = 0; c < size; c++) data[k + c] = a.getComponent(q, c);
          k += size;
        }
        one.setAttribute(name, new THREE.BufferAttribute(data, size));
      }
      one.setIndex(list);
      one.computeBoundingBox();
      one.computeBoundingSphere();
      const m = new THREE.Mesh(one, mesh.material);
      m.name = 'cutout';
      m.userData = { ...mesh.userData, name: m.name, lively: true, spot: undefined, spans: undefined, cuts: undefined };
      m.castShadow = m.receiveShadow = true;
      m.renderOrder = mesh.renderOrder;
      this.group.add(m);
      m.updateMatrixWorld(true);
    }
  }
  /** Whether it is drawn by itself. */
  apart(on: boolean) {
    if (on === this.out) return;
    this.out = on;
    for (const { mesh, index, at, was } of this.cut) {
      at.forEach((i, k) => index.setX(i, on ? 0 : was[k]));
      index.needsUpdate = true;
      moved(mesh);
    }
    this.group.visible = on;
    this.world.sky.shadows.touch();
    reshape();
  }
}
