// People in windows and black screens. The reflection probe of a room is taken while it is empty, and a pane is no mirror that draws the whole house again. So in front of one, only the people are
// drawn once more, from behind the pane, and the shine of the glass shows them. One pane at a time is enough: the nearest one in which anybody can be seen.
import * as THREE from 'three/webgpu';
import { PEOPLE_LAYER } from './camera-layers';
import { tsl } from './tsl';
const { abs, cameraPosition, dot, length, mix, positionWorld, screenUV, step, texture, uniform } = tsl;

/** A flat piece of glass. both: people on either side see themselves in it. */
interface Pane {
  way: THREE.Vector3;
  far: number;
  box: THREE.Box3;
  both: boolean;
  mesh: THREE.Mesh;
}
const FAR = 5;
const BESIDE = 0.06;
const SPAN = 0.45;
const CLEAR = 3; // how far from the glass, from which part of a double pane to the other, and how far next to a pane somebody still shows, in meters. CLEAR: how much stronger than real glass it shows people, who are hard to find in it otherwise
const v0 = new THREE.Vector3();
const v1 = new THREE.Vector3();
const v2 = new THREE.Vector3();
const v3 = new THREE.Vector3();
const view = new THREE.Frustum();
const m4 = new THREE.Matrix4();

export class Ghost {
  private panes: Pane[] = [];
  private readonly target: THREE.RenderTarget;
  private readonly camera = new THREE.PerspectiveCamera();
  private readonly size = new THREE.Vector2();
  private on = uniform(0);
  private plane = uniform(new THREE.Vector4());
  private eye = uniform(new THREE.Vector3());
  constructor(
    readonly enabled: boolean,
    private sharp: number,
  ) {
    this.target = new THREE.RenderTarget(4, 4, { type: THREE.HalfFloatType, samples: enabled ? 4 : 0 });
    this.target.texture.name = 'people in glass';
    this.camera.layers.set(PEOPLE_LAYER);
    this.camera.matrixAutoUpdate = false;
  }

  /** Finds the flat upright panes in a shape that stands still. */
  learn(mesh: THREE.Mesh, both: boolean) {
    if (!this.enabled) return;
    const { geometry: g, matrixWorld: M } = mesh;
    const p = g.getAttribute('position');
    const i = g.index;
    const n = i ? i.count : p.count;
    const found: Pane[] = [];
    for (let k = 0; k < n; k += 3) {
      const [a, b, c] = [v0, v1, v2].map((v, j) =>
        v.fromBufferAttribute(p as THREE.BufferAttribute, i ? i.getX(k + j) : k + j).applyMatrix4(M),
      );
      const way = new THREE.Vector3().crossVectors(v3.copy(b).sub(a), c.clone().sub(a));
      if (way.length() < 0.002) continue;
      way.normalize();
      if (Math.abs(way.y) > 0.02) continue;
      if (both && (Math.abs(way.x) > 0.7 ? way.x : way.z) < 0) way.negate();
      const far = way.dot(a);
      const box = new THREE.Box3().setFromPoints([a, b, c]);
      const same = found.find(
        q => q.way.dot(way) > 0.9998 && Math.abs(q.far - far) < 0.03 && q.box.distanceToPoint(a) < 0.3,
      );
      if (same) same.box.union(box);
      else found.push({ way, far, box, both, mesh });
    }
    this.panes.push(
      ...found.filter(q => {
        const s = q.box.getSize(new THREE.Vector3());
        return s.y > 0.2 && Math.hypot(s.x, s.z) > 0.2;
      }),
    );
  }

  /** What a pane shows instead of the empty room. Only for the visitor's own view, whose picture this is. */
  over(shine: any) {
    if (!this.enabled) return shine;
    const p = this.plane;
    const mine = step(abs(dot(positionWorld, p.xyz).sub(p.w)), BESIDE)
      .mul(step(length(cameraPosition.sub(this.eye)), 0.005))
      .mul(this.on);
    const seen = texture(this.target.texture, screenUV.flipX()).level(0).toVar();
    const much = seen.a.mul(mine);
    return mix(shine, seen.rgb.div(seen.a.max(1e-3)).mul(CLEAR), much);
  }

  /** Before each picture. people: everybody in the house. */
  draw(
    renderer: THREE.WebGPURenderer,
    scene: THREE.Scene,
    camera: THREE.PerspectiveCamera,
    people: { root: THREE.Object3D; tall: number }[],
  ) {
    this.on.value = 0;
    if (!this.enabled) return;
    const { target } = this;
    renderer.getDrawingBufferSize(this.size).multiplyScalar(this.sharp).round();
    if (target.width !== this.size.x || target.height !== this.size.y)
      target.setSize(this.size.x, this.size.y); /* before anybody is near a pane: all panes hold on to this picture */
    if (!people.length) return;
    const eye = v0.setFromMatrixPosition(camera.matrixWorld);
    const at = new THREE.Vector3();
    view.setFromProjectionMatrix(
      m4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
      camera.coordinateSystem,
    );
    let best: Pane | null = null;
    let least = FAR * 2;
    for (const q of this.panes) {
      const h = q.way.dot(eye) - q.far;
      const near = Math.abs(h);
      if (
        near > FAR ||
        near < 0.05 ||
        (h < 0 && !q.both) ||
        !q.mesh.visible ||
        q.box.distanceToPoint(eye) > FAR ||
        !view.intersectsBox(q.box)
      )
        continue;
      for (const { root, tall } of people) {
        // where the line from the eyes to the mirrored person goes through the glass
        if (!root.visible) continue;
        at.copy(root.position);
        const d = q.way.dot(at) - q.far;
        if (d * h <= 0 || Math.abs(d) > FAR) continue;
        at.y += tall * 0.6;
        at.addScaledVector(q.way, -d)
          .sub(v1.copy(eye).addScaledVector(q.way, -h))
          .multiplyScalar(near / (near + Math.abs(d)))
          .add(v1);
        const far = near + Math.abs(d) + q.box.distanceToPoint(at) * 3;
        if (q.box.distanceToPoint(at) < SPAN + tall * 0.4 && far < least) {
          least = far;
          best = q;
        }
      }
    }
    if (!best) return;
    const { way, far } = best;
    const h = way.dot(eye) - far;
    const { camera: c } = this;
    const hidden: THREE.Object3D[] = [];
    for (const { root } of people)
      if (root.visible && (way.dot(root.position) - far) * h <= 0) {
        root.visible = false;
        hidden.push(root);
      }
    // The visitor's camera in a mirror: the picture comes out turned around, and screenUV.flipX() turns it back.
    const turn = m4.extractRotation(camera.matrixWorld);
    const up = v1.set(0, 1, 0).applyMatrix4(turn).reflect(way);
    const look = v2.set(0, 0, -1).applyMatrix4(turn).reflect(way);
    c.position.copy(eye).addScaledVector(way, -2 * h);
    c.up.copy(up);
    c.lookAt(v3.copy(c.position).add(look));
    c.updateMatrix();
    c.matrixWorld.copy(c.matrix);
    c.matrixWorldInverse.copy(c.matrixWorld).invert();
    c.near = camera.near;
    c.far = 40;
    c.coordinateSystem = camera.coordinateSystem;
    c.projectionMatrix.copy(camera.projectionMatrix);
    c.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    c.userData.mirror = undefined;
    const before = renderer.getRenderTarget();
    const sky = (scene as any).backgroundNode;
    const clear = renderer.getClearColor(new THREE.Color() as any).clone();
    const alpha = renderer.getClearAlpha();
    (scene as any).backgroundNode = null;
    renderer.setClearColor(0x000000, 0);
    renderer.setRenderTarget(target);
    renderer.render(scene, c);
    renderer.setRenderTarget(before);
    (scene as any).backgroundNode = sky;
    renderer.setClearColor(clear, alpha);
    for (const o of hidden) o.visible = true;
    this.plane.value.set(way.x, way.y, way.z, far);
    this.eye.value.setFromMatrixPosition(camera.matrixWorld);
    this.on.value = 1;
  }
}
