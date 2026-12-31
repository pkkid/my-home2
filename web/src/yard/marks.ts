// Two quiet signs in the yard: a glint on something that got lost, and a softly glowing square on the ground where something heavy belongs.
import * as THREE from 'three/webgpu';
import { NEAR_LAYER } from '../engine/camera-layers';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
const { abs, float, max, uniform, positionLocal, smoothstep, uv, vec3 } = tsl as any;

const EVERY = 2.2;
const FAR = 9;
const HIGH = 0.42;
const WIDE = 0.98; // seconds between two glints, how close somebody has to be to see one, how high the sides of the square are, and how wide it is

/** A small star that lights up now and then, as sun on a shiny edge does. */
export class Glint {
  private mesh: THREE.Mesh;
  private much = uniform(0);
  private bright = uniform(1);
  private t = 0;
  constructor(private world: World) {
    const m: any = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      fog: false,
      blending: THREE.AdditiveBlending,
    });
    const p = uv().mul(2).sub(1);
    const ray = (a: any, b: any) =>
      a
        .mul(a)
        .mul(-420)
        .exp()
        .mul(smoothstep(1, 0, abs(b)).pow(3));
    const r = p.x.mul(p.x).add(p.y.mul(p.y));
    m.name = 'yard-glint';
    m.colorNode = vec3(1, 0.95, 0.84)
      .mul(
        ray(p.x, p.y)
          .add(ray(p.y, p.x))
          .add(r.mul(-60).exp().mul(0.9))
          .add(
            r
              .mul(-9)
              .exp()
              .mul(0.1)
              .mul(smoothstep(1, 0.6, r)),
          ),
      )
      .mul(this.much)
      .mul(this.bright);
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), m);
    this.mesh.name = 'yard-glint';
    this.mesh.layers.set(NEAR_LAYER);
    this.mesh.renderOrder = 6;
    this.mesh.visible = false;
    this.mesh.userData.lively = true;
    world.scene.add(this.mesh);
  }
  /** at: the thing, or null while there is nothing to find. */
  tick(dt: number, at: THREE.Vector3 | null) {
    const { mesh, world } = this;
    const eye = world.eyes;
    const far = at ? eye.position.distanceTo(at) : Infinity;
    if (!at || far > FAR) {
      mesh.visible = false;
      this.t = 0;
      return;
    }
    this.t = (this.t + dt) % EVERY;
    const k = this.t / 0.7;
    const up = k < 1 ? Math.sin(Math.PI * k) ** 2 : 0;
    const much = (world.still_ ? 0.45 : up) * THREE.MathUtils.smoothstep(FAR - far, 0, 1.5);
    mesh.visible = much > 0.01;
    if (!mesh.visible) return;
    this.much.value = much * 1.5;
    this.bright.value = world.putting.outline.light.value;
    mesh.position.copy(at).addScaledVector(eye.position.clone().sub(at).normalize(), 0.12);
    mesh.quaternion.copy(eye.quaternion);
    if (!world.still_) mesh.rotateZ(0.5 * k);
    mesh.scale.setScalar(0.24 + 0.035 * far);
    mesh.updateMatrixWorld(true);
  }
}

/** A square on the ground, with low sides of light that fade upward, so that grass does not hide it. */
export class Square {
  private mesh: THREE.Mesh;
  private much = uniform(0);
  private bright = uniform(1);
  private t = 0;
  constructor(private world: World) {
    const h = WIDE / 2;
    const floor = new THREE.PlaneGeometry(WIDE + 0.5, WIDE + 0.5).rotateX(-Math.PI / 2).translate(0, 0.02, 0);
    const at = [...floor.getAttribute('position').array];
    const index = [...floor.index!.array];
    const c = [
      [-h, -h],
      [h, -h],
      [h, h],
      [-h, h],
    ];
    c.forEach(([x, z], i) => {
      const [u, w] = c[(i + 1) % 4];
      const k = at.length / 3;
      at.push(x, 0.02, z, u, 0.02, w, u, HIGH, w, x, HIGH, z);
      index.push(k, k + 1, k + 2, k, k + 2, k + 3);
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    g.setIndex(index);
    g.computeBoundingSphere();
    const m: any = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      fog: false,
      side: THREE.DoubleSide,
      polygonOffset: true,
      polygonOffsetFactor: -4,
      polygonOffsetUnits: -8,
    });
    const p = positionLocal;
    const edge = max(abs(p.x), abs(p.z)).sub(h);
    const up = smoothstep(0.021, 0.03, p.y);
    const line = edge.mul(edge).mul(-2600).exp();
    const soft = edge.mul(edge).mul(-60).exp();
    const inner = smoothstep(0.01, -0.01, edge);
    m.name = 'yard-square';
    m.colorNode = vec3(1, 0.9, 0.6).mul(this.bright);
    m.opacityNode = tsl
      .mix(
        line.mul(0.75).add(soft.mul(0.3)).add(inner.mul(0.2)),
        float(1)
          .sub(p.y.sub(0.02).div(HIGH - 0.02))
          .clamp(0, 1)
          .pow(2)
          .mul(0.62),
        up,
      )
      .mul(this.much);
    this.mesh = new THREE.Mesh(g, m);
    this.mesh.name = 'yard-square';
    this.mesh.layers.set(NEAR_LAYER);
    this.mesh.renderOrder = 4;
    this.mesh.visible = false;
    this.mesh.userData.lively = true;
    world.scene.add(this.mesh);
  }
  /** at: the middle of the square on the ground, or null for none. */
  tick(dt: number, at: THREE.Vector3 | null, yaw = 0) {
    const { mesh, world } = this;
    if (at) {
      mesh.position.copy(at);
      mesh.rotation.y = yaw;
      mesh.updateMatrixWorld(true);
    }
    this.t += dt;
    this.much.value = THREE.MathUtils.damp(
      this.much.value,
      at ? (world.still_ ? 0.85 : 0.82 + 0.18 * Math.sin(this.t * 2.1)) : 0,
      5,
      dt,
    );
    this.bright.value = world.putting.outline.light.value;
    mesh.visible = this.much.value > 0.01;
  }
}
