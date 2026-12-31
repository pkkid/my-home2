// The head of the vacuum slides under what is high enough, stops at everything else, and its tube never goes through anything. Run: node web/tools/sweep.test.mjs
import assert from 'node:assert/strict';
import * as THREE from 'three/webgpu';
import { MeshBVH } from 'three-mesh-bvh';
import { FAR, sweep, way } from '../src/engine/sweep.ts';
const LONG = 1.01;
const block = (w, h, d, x, y, z) => ({
  bvh: new MeshBVH(new THREE.BoxGeometry(w, h, d).translate(x, y + h / 2, z)),
  object: null,
  reach: 9,
});
const feet = new THREE.Vector3();
const push = (...s) => sweep(s, feet, 0, FAR, LONG);
const usual = push();
assert.equal(usual.out, FAR);
assert.ok(usual.lean.y > 0.5);
const bed = push(block(3, 0.3, 2, 0, 0.2, -1.8));
assert.ok(bed.out > 0.95, `under a bed it gets to ${bed.out}`);
assert.ok(bed.lean.y < usual.lean.y - 0.05, 'the tube comes down lower');
const low = push(block(3, 0.3, 2, 0, 0.08, -1.8));
assert.ok(low.out > 0.6 && low.out < 0.72, `it stops at a low sofa, ${low.out}`);
const leg = push(block(3, 0.3, 0.04, 0, 0, -0.6), block(3, 0.3, 2, 0, 0.2, -1.8));
assert.ok(leg.out < 0.5, 'nothing behind a board counts');
assert.equal(
  way(feet, 0, 1, (x, z) => z > -0.7),
  false,
);
assert.equal(
  way(feet, 0, 1, () => true),
  true,
);
console.log('ok   the vacuum gets under furniture and not through it');
