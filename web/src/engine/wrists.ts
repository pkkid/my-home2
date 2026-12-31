// The characters were drawn with large hands on thin arms, and up close the wrists looked like twigs (owner). This makes them as thick as a hand of that size needs, clothes included.
import * as THREE from 'three/webgpu';

const MORE = 0.36;
const ABOVE = 0.17;
const BELOW = 0.06; // how much thicker the wrist gets, and how far up the arm and into the hand that fades, in meters
const ARM = /^(fore|foretwist|hand|thumb\d|index\d|middle\d|ring\d|little\d)_([lr])$/;

/** Changes a shape in its rest pose, once. */
export function thicken(m: THREE.SkinnedMesh, g: THREE.BufferGeometry) {
  const p = g.getAttribute('position');
  const J = g.getAttribute('skinIndex');
  const S = g.getAttribute('skinWeight');
  if (!J || !S || g.userData.wrists) return;
  g.userData.wrists = true;
  const { bones, boneInverses } = m.skeleton;
  const at = (n: string) =>
    new THREE.Vector3().setFromMatrixPosition(boneInverses[bones.findIndex(b => b.name === n)].clone().invert());
  const side = bones.map(b => ARM.exec(b.name)?.[2] ?? '');
  const lines = Object.fromEntries(
    ['l', 'r'].map(s => {
      const wrist = at(`hand_${s}`);
      return [
        s,
        {
          wrist,
          way: wrist
            .clone()
            .sub(at(`fore_${s}`))
            .normalize(),
        },
      ];
    }),
  );
  const back = m.bindMatrix.clone().invert();
  const v = new THREE.Vector3();
  const off = new THREE.Vector3();
  for (let i = 0; i < p.count; i++)
    for (const s of ['l', 'r']) {
      let share = 0;
      for (let k = 0; k < 4; k++) if (side[J.getComponent(i, k)] === s) share += S.getComponent(i, k);
      if (share < 0.5) continue;
      const { wrist, way } = lines[s];
      v.fromBufferAttribute(p as THREE.BufferAttribute, i).applyMatrix4(m.bindMatrix);
      const along = off.copy(v).sub(wrist).dot(way);
      const k = 1 - Math.min(1, along < 0 ? -along / ABOVE : along / BELOW);
      if (k <= 0) continue;
      off.addScaledVector(way, -along);
      v.addScaledVector(off, MORE * k * k * (3 - 2 * k)).applyMatrix4(back);
      p.setXYZ(i, v.x, v.y, v.z);
    }
  p.needsUpdate = true;
}

const STEPS = 24;
const WHOLE = /^(arm|uptwist|armtwist|fore|foretwist|hand)_r$/;
/** How thick the right arm of a body is with its clothes, in meters: even steps from the wrist to the elbow, and as many on to the shoulder. The visitor's own arms copy it. */
export function girths(meshes: THREE.SkinnedMesh[]): Float32Array {
  const out = new Float32Array(STEPS * 2 + 1);
  const around: THREE.Vector3[][] = Array.from(out, () => []);
  const v = new THREE.Vector3();
  const { bones, boneInverses } = meshes[0].skeleton;
  const at = (n: string) =>
    new THREE.Vector3().setFromMatrixPosition(boneInverses[bones.findIndex(b => b.name === n)].clone().invert());
  const wrist = at('hand_r');
  const elbow = at('fore_r');
  const shoulder = at('arm_r');
  const fore = elbow.clone().sub(wrist);
  const upper = shoulder.clone().sub(elbow);
  const mine = bones.map(b => WHOLE.test(b.name));
  for (const m of meshes) {
    const p = m.geometry.getAttribute('position');
    const J = m.geometry.getAttribute('skinIndex');
    const S = m.geometry.getAttribute('skinWeight');
    if (!J || !S) continue;
    for (let i = 0; i < p.count; i++) {
      let share = 0;
      for (let k = 0; k < 4; k++) if (mine[J.getComponent(i, k)]) share += S.getComponent(i, k);
      if (share < 0.5) continue;
      v.fromBufferAttribute(p as THREE.BufferAttribute, i).applyMatrix4(m.bindMatrix);
      const a = v.clone().sub(wrist).dot(fore) / fore.lengthSq();
      const b = v.clone().sub(elbow).dot(upper) / upper.lengthSq();
      const t = a < 1 ? a : 1 + Math.max(0, b);
      if (t < -0.02 || t > 2.02) continue;
      around[Math.round(t * STEPS)]?.push(
        v
          .clone()
          .sub(t < 1 ? wrist : elbow)
          .addScaledVector(t < 1 ? fore : upper, -(t < 1 ? a : b)),
      );
    }
  }
  // From the middle of each slice, because bones do not run through it. Where few points are, the neighbors say how thick it is.
  const got = around.map(l => {
    if (l.length < 6) return 0;
    const c = l.reduce((c, q) => c.add(q), new THREE.Vector3()).divideScalar(l.length);
    return l.reduce((n, q) => n + q.distanceTo(c), 0) / l.length;
  });
  for (let i = 0; i < out.length; i++) {
    let sum = 0;
    let w = 0;
    got.forEach((g, k) => {
      if (g) {
        const q = Math.exp(-(((k - i) / 1.8) ** 2)) + 1e-12;
        sum += g * q;
        w += q;
      }
    });
    out[i] = w ? sum / w : 0.045;
  }
  return out;
}
