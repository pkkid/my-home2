// A reflection probe is a small picture of the room in all directions. Shiny surfaces use it.
// It is taken again when a light, a door, or the time of day changes.
import * as THREE from 'three/webgpu';
import { STILL_LAYER } from './camera-layers';
import { tsl } from './tsl';
const {
  Fn,
  float,
  cameraWorldMatrix,
  mix,
  normalView,
  pmremTexture,
  positionViewDirection,
  positionWorld,
  reflect,
  uniform,
  vec3,
  vec4,
} = tsl;

/** A sloped ceiling, in house axes: z meters high at y, and rising toward the front of the house. */
export interface Slope {
  y: number;
  z: number;
  rise: number;
}

export class ReflectionProbe {
  private cube: THREE.CubeRenderTarget;
  private camera: THREE.CubeCamera;
  private pmrem: THREE.PMREMGenerator;
  private filtered: THREE.RenderTarget | null = null;
  readonly size = uniform(new THREE.Vector3(1, 1, 1));
  readonly center = uniform(new THREE.Vector3());
  /** Where the picture was taken, in house axes. */
  readonly eye: any = uniform(new THREE.Vector3());
  private nodes: any[] = [];
  /** The walls and the ceiling, for rooms that have some. */
  readonly box: { mid: any; size: any; center: any; roof: any } | null = null;

  constructor(
    renderer: THREE.WebGPURenderer,
    public name: string,
    eye: THREE.Vector3,
    box: THREE.Box3 | null,
    res = 256,
    slope?: Slope,
  ) {
    this.cube = new THREE.CubeRenderTarget(res, { type: THREE.HalfFloatType, generateMipmaps: false });
    this.camera = new THREE.CubeCamera(0.03, 200, this.cube);
    this.camera.position.copy(eye);
    for (const c of this.camera.children) c.layers.enable(STILL_LAYER);
    this.eye.value.set(eye.x, -eye.z, eye.y);
    this.pmrem = new THREE.PMREMGenerator(renderer as any);
    if (box) {
      box.getSize(this.size.value);
      this.center.value.copy(eye);
      this.box = {
        mid: uniform(box.getCenter(new THREE.Vector3())),
        size: this.size,
        center: this.center,
        roof: uniform(
          slope ? new THREE.Vector2(slope.rise, slope.z + slope.y * slope.rise) : new THREE.Vector2(0, 1e4),
        ),
      };
    }
  }

  /** Takes the next picture from another place. */
  move(eye: THREE.Vector3) {
    this.side = 0;
    this.camera.position.copy(eye);
    this.eye.value.set(eye.x, -eye.z, eye.y);
  }

  /** Takes the whole picture at once. */
  update(renderer: THREE.WebGPURenderer, scene: THREE.Scene) {
    this.side = 0;
    this.camera.update(renderer as any, scene);
    this.develop();
  }
  private side = 0;
  /** Takes one of its six sides, so that no frame has to draw the house seven times. whole: whether nothing was left out, or this side is taken again. Returns true once all are done. */
  step(renderer: THREE.WebGPURenderer, scene: THREE.Scene, whole: () => boolean) {
    const r = renderer as any;
    const c = this.camera as any;
    c.updateMatrixWorld();
    if (c.coordinateSystem !== r.coordinateSystem) {
      c.coordinateSystem = r.coordinateSystem;
      c.updateCoordinateSystem();
    }
    const target = r.getRenderTarget();
    const face = r.getActiveCubeFace();
    const level = r.getActiveMipmapLevel();
    r.setRenderTarget(this.cube, this.side);
    r.render(scene, c.children[this.side]);
    r.setRenderTarget(target, face, level);
    if (!whole() || ++this.side < 6) return false;
    this.side = 0;
    this.develop();
    return true;
  }
  private develop() {
    this.filtered = this.pmrem.fromCubemap(this.cube.texture as any, this.filtered as any) as any;
    for (const n of this.nodes) n.value = this.filtered!.texture;
  }

  get texture() {
    return this.filtered!.texture;
  }

  /** The reflected view ray, in the world. */
  static way(rough: any) {
    const r = reflect(positionViewDirection.negate(), normalView);
    return cameraWorldMatrix.mul(vec4(mix(r, normalView, rough.mul(rough).mul(rough).mul(rough)).normalize(), 0)).xyz;
  }

  /** Light arriving along the reflected view ray, softened by roughness. */
  radiance(rough: any, way: any = ReflectionProbe.way(rough)) {
    const { box } = this;
    const n = pmremTexture(this.texture, box ? boxProject(way, box.mid, box.size, box.center, box.roof) : way, rough);
    this.nodes.push(n);
    return n;
  }
}

/** Bends a reflection so it lines up with the walls and ceiling of the room. */
export const boxProject: any = Fn(([dir, mid, size, eye, slope]: any) => {
  const half = size.mul(0.5);
  const d = dir.normalize().toVar();
  const safe = d
    .abs()
    .max(1e-4)
    .mul(d.greaterThanEqual(0).select(vec3(1), vec3(-1)));
  const t = mid.add(safe.sign().mul(half)).sub(positionWorld).div(safe).toVar();
  const up = d.y.sub(d.z.mul(slope.x));
  const roof = up
    .greaterThan(1e-4)
    .select(slope.y.sub(positionWorld.y).add(positionWorld.z.mul(slope.x)).div(up.max(1e-4)), float(1e6));
  const near = t.x.min(t.y).min(t.z).min(roof).max(0);
  return positionWorld.add(d.mul(near)).sub(eye);
});
