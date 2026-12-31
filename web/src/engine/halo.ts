// The soft shimmer around clear bulbs: glass and eye spread the light of a filament that is much too bright to look at. One small flat glow per bulb that always faces the eye,
// all bulbs of a lamp in one draw. It costs nothing while the lamp is off.
import * as THREE from 'three/webgpu';
import { glare } from './fire';
import { tsl } from './tsl';
const { attribute, cameraPosition, exp, float, normalize, own, smoothstep, varying, vec3 } = tsl;

/** Where the bulbs of a mesh are, in the world. Filaments of one bulb are never farther apart than a hand. */
function bulbs(mesh: THREE.Mesh) {
  const p = mesh.geometry.getAttribute('position');
  const v = new THREE.Vector3();
  const all: { box: THREE.Box3 }[] = [];
  mesh.updateWorldMatrix(true, false);
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld);
    const near = all.find(b => b.box.distanceToPoint(v) < 0.1);
    if (near) near.box.expandByPoint(v);
    else all.push({ box: new THREE.Box3(v.clone(), v.clone()) });
  }
  return all.map(b => b.box.getCenter(new THREE.Vector3()));
}

export class Halo {
  readonly mesh: THREE.Mesh;
  private color = own(new THREE.Vector3());
  private middle = new THREE.Vector3();
  private level = 0;
  constructor(name: string, from: THREE.Mesh[], reach: number) {
    const spots = from.flatMap(bulbs);
    const at: number[] = [];
    const corner: number[] = [];
    const index: number[] = [];
    spots.forEach((s, i) => {
      for (const [x, y] of [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, 1],
      ]) {
        at.push(s.x, s.y, s.z);
        corner.push(x, y);
      }
      index.push(...[0, 1, 2, 0, 2, 3].map(k => k + i * 4));
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    g.setAttribute('corner', new THREE.Float32BufferAttribute(corner, 2));
    g.setIndex(index);
    g.computeBoundingSphere();
    g.boundingSphere!.radius += reach;
    g.computeBoundingBox();
    g.boundingBox!.expandByScalar(reach);
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
    });
    const q = attribute('corner', 'vec2');
    const spot = attribute('position', 'vec3');
    const way = normalize(cameraPosition.sub(spot));
    const side = normalize(vec3(way.z, 0, way.x.negate()).add(vec3(1e-5, 0, 0)));
    const up = way.cross(side);
    m.positionNode = spot.add(side.mul(q.x).add(up.mul(q.y)).mul(reach)).add(way.mul(0.03)) as any;
    const far = varying(q).length();
    const inner = exp(far.mul(far).mul(-34));
    const outer = exp(far.mul(-5.5)).mul(0.16);
    m.colorNode = this.color.mul(glare).mul(inner.add(outer).mul(smoothstep(1, 0.55, far))) as any;
    m.opacityNode = float(1) as any;
    this.middle.copy(g.boundingSphere!.center);
    this.mesh = new THREE.Mesh(g, m);
    this.mesh.name = `halo ${name}`;
    this.mesh.castShadow = this.mesh.receiveShadow = false;
    this.mesh.visible = false;
    this.mesh.userData.lively = true;
  }
  /** How much somebody there sees by this light and not by the moon, from 0 to 1. Eyes that got used to it see colors, also where little of it falls. */
  near(eye: THREE.Vector3) {
    return Math.min(1, this.level) * THREE.MathUtils.smoothstep(-eye.distanceTo(this.middle), -8, -3.5);
  }
  /** r, g, b: the color of the lamp times how far it is turned up. A filament glows deeper than what it lights. */
  shine(r: number, g: number, b: number) {
    this.color.value.set(r, g * 0.8, b * 0.55).multiplyScalar(0.02);
    this.level = g;
    this.mesh.visible = g > 0.002;
  }
}
