// A right hand and the left one that belongs to it.
import * as THREE from 'three/webgpu';
import { leftward } from '../engine/arms';

/** Left and right, both with their origin where the hand holds on. */
export function carryLeft(right: THREE.Group) {
  const left = new THREE.Group();
  const flip = new THREE.Matrix4().makeScale(-1, 1, 1);
  right.updateMatrixWorld(true);
  const back = right.matrixWorld.clone().invert();
  right.traverse(o => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    m.userData.lively = true;
    m.frustumCulled = false;
    const g = leftward(m.geometry.clone().applyMatrix4(back.clone().multiply(m.matrixWorld)).applyMatrix4(flip));
    const i = g.index!;
    for (let k = 0; k < i.count; k += 3) {
      const a = i.getX(k);
      i.setX(k, i.getX(k + 1));
      i.setX(k + 1, a);
    }
    const q = new THREE.Mesh(g, m.material);
    q.layers.mask = m.layers.mask;
    q.userData.lively = true;
    q.frustumCulled = false;
    left.add(q);
  });
  left.name = 'left-hand';
  right.name = 'right-hand';
  return [left, right];
}
