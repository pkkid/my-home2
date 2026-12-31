// Live sun shadows. Four square maps around the visitor, from sharp and close to wide
// and far, so walls, mirrors, and reflections all share one set. Edges soften with distance
// from the object that casts them, as they do under the real half-degree-wide sun.
import * as THREE from 'three/webgpu';
import { still } from './still';
import { tsl } from './tsl';
import { toThree } from './coords';
import { PERSON_LAYER, SHADE_LAYER, SHADE_LAYERS } from './camera-layers';
const {
  Fn,
  If,
  Loop,
  abs,
  cos,
  dot,
  float,
  interleavedGradientNoise,
  int,
  ivec2,
  max,
  min,
  normalWorldGeometry,
  positionWorld,
  screenCoordinate,
  sin,
  texture,
  uniform,
  uniformArray,
  vec2,
  vec3,
  vogelDiskSample,
} = tsl;

const HALF = [3, 7.5, 25, 110]; // half the width of each map in meters
const EVERY = [2.4, 2.4, 6, 60];
const EVERY_IN = [4, 4, 9, 90];
const EVERY_SMALL = [4, 4, 9, 90]; // frames between redraws while plants move: outdoors, indoors, and on phones. Never more than one map in a frame, or that frame takes too long
const HURRY = [1, 1, 2, 5]; // the same while something else moves, like a door
const LOW = 0.75; // plants lower than this throw no shadow in the widest map: it would be a few pixels right below them, far away
const AHEAD = 0.68; // maps sit ahead of the visitor, where they are looking
const TOP = 90;
const RANGE = 220; // how far toward the sun casters are caught, and total depth
const SUN = Math.tan(THREE.MathUtils.degToRad(0.53 / 2));

export class SunShadows {
  private target: THREE.RenderTarget;
  private depth: THREE.DepthTexture;
  private cams = HALF.map(h => new THREE.OrthographicCamera(-h, h, h, -h, 0, RANGE));
  private centers = HALF.map(() => new THREE.Vector3(1e9, 0, 0));
  private right = new THREE.Vector3();
  private up = new THREE.Vector3();
  private dir = new THREE.Vector3(0, 1, 0);
  private uRight = uniform(this.right);
  private uUp = uniform(this.up);
  readonly uDir = uniform(this.dir);
  private uCenter = uniformArray(this.centers, 'vec3');
  private material: any;
  private state: any;
  /** Redraw every frame, for scenes where plants move. */
  live = false;
  /** Whether the visitor is indoors, where fewer leaves can be seen. */
  inside = false;
  /** How much more rarely moving plants are drawn, on a computer that has trouble keeping up. */
  rest = 1;
  private dirty = HALF.map(() => true);
  private age = HALF.map(() => 0);
  private all = true;
  private wait = 0;

  constructor(
    private renderer: THREE.WebGPURenderer,
    private res: number,
    private soft: boolean,
  ) {
    this.depth = new (THREE.DepthTexture as any)(
      res,
      res,
      THREE.FloatType,
      undefined,
      undefined,
      undefined,
      undefined,
      undefined,
      undefined,
      undefined,
      HALF.length,
    );
    this.depth.compareFunction = THREE.LessEqualCompare;
    this.depth.minFilter = this.depth.magFilter = THREE.LinearFilter;
    this.depth.name = 'sun depth';
    this.target = new (THREE.RenderTarget as any)(res, res, { count: 0, depth: HALF.length });
    this.target.depthTexture = this.depth;
    for (const c of this.cams) {
      c.coordinateSystem = renderer.coordinateSystem;
      c.matrixAutoUpdate = false;
      c.layers.enable(SHADE_LAYER);
      c.layers.enable(PERSON_LAYER);
      c.userData.sun = true;
      c.updateProjectionMatrix();
    }
    this.cams.forEach((c, i) => c.layers.enable(SHADE_LAYERS[i]));
    const m: any = (this.material = new THREE.NodeMaterial());
    m.isShadowPassMaterial = true;
    m.name = 'sun depth';
    m.fragmentNode = null;
    m.colorNode = tsl.vec4(0, 0, 0, 1);
    m.blending = THREE.NoBlending;
    still(m);
  }

  /** moving: on the way to another time of day, so a step every few frames is enough. */
  aim(direction: number[], moving = false) {
    const d = toThree(direction).normalize();
    if (d.distanceTo(this.dir) < 1e-6 || (moving && this.wait > 0)) return;
    this.wait = 3; // all four maps have to be drawn again at once
    this.dir.copy(d);
    this.right.crossVectors(new THREE.Vector3(0, 1, 0), d).normalize();
    this.up.crossVectors(d, this.right);
    this.all = true;
  }
  touch() {
    this.dirty.fill(true);
  }
  /** The middle of a thing that moves right in front of the visitor all the time, such as the mower under them. The closest map stays with it and is drawn in every frame, or its shadow would jump back and forth on it and beside it. */
  follows: THREE.Vector3 | null = null;
  /** Whether the sun has moved since the maps were drawn. */
  get turned() {
    return this.all;
  }
  /** Whether the sun can reach a thing at all. World knows the windows. */
  reaches: (o: THREE.Object3D) => boolean = () => true;

  private sizes = new WeakMap<THREE.Object3D, number>();
  private size(o: any) {
    let r = this.sizes.get(o);
    if (r !== undefined) return r;
    if (!o.isMesh || o.isInstancedMesh || o.count > 1 || o.geometry.isInstancedBufferGeometry) r = Infinity;
    else {
      if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
      r = o.geometry.boundingSphere.radius * o.matrixWorld.getMaxScaleOnAxis();
    }
    this.sizes.set(o, r!);
    return r!;
  }

  /** Draws the map again that needs it most. all: every map that needs it. Until a map is right again, the next wider one stands in for it. Returns whether it drew. */
  /** While a test skips time, nobody sees the shadows in between. */
  idle = false;

  update(scene: THREE.Scene, camera: THREE.Camera, all = false) {
    if (this.idle) return false;
    const look = camera.getWorldDirection(new THREE.Vector3());
    this.wait--;
    all ||= this.all;
    this.all = false;
    const every = this.res < 2048 ? EVERY_SMALL : this.inside ? EVERY_IN : EVERY;
    const ends = this.centers.map(() => new THREE.Vector3());
    const need = this.centers.map((c, i) => {
      const at = this.follows && !i ? this.follows : camera.position.clone().addScaledVector(look, HALF[i] * AHEAD);
      const e = new THREE.Vector3(at.dot(this.right), at.dot(this.up), at.dot(this.dir));
      const texel = (HALF[i] * 2) / this.res;
      const snap = (v: number) => Math.round(v / texel) * texel;
      const off = Math.hypot(e.x - c.x, e.y - c.y, (e.z - c.z) * 0.1) / HALF[i];
      ends[i].set(snap(e.x), snap(e.y), Math.round(e.z));
      const age = ++this.age[i];
      return Math.max(
        off < 0.04 ? 0 : 1 + off * 10,
        this.dirty[i] ? age / HURRY[i] : 0,
        this.live ? age / every[i] / this.rest : 0,
      );
    });
    const with0 = !!this.follows;
    const most = Math.max(...(with0 ? need.slice(1) : need));
    const one = need.indexOf(most, with0 ? 1 : 0);
    const due = need.map((n, i) => (all ? n > 0 : (i === one && n >= 1) || (with0 && !i)));
    if (!due.includes(true)) return false;
    due.forEach((d, i) => {
      if (d) {
        this.centers[i].copy(ends[i]);
        this.dirty[i] = false;
        this.age[i] = 0;
      }
    });
    const r = this.renderer as any;
    const draw = r.getRenderObjectFunction();
    this.state = (THREE as any).RendererUtils.resetRendererAndSceneState(r, scene, this.state);
    const bg = (scene as any).backgroundNode;
    (scene as any).backgroundNode = null;
    scene.overrideMaterial = this.material;
    const sorted = r.sortObjects;
    r.sortObjects = false;
    let speck = 0;
    let low = 0; // things smaller than a pixel or two of the map throw no shadow anybody could see
    const cast = (object: any, ...rest: any[]) => {
      if (object.castShadow && this.size(object) > speck && (object.userData.tall ?? 1e3) > low && this.reaches(object))
        r.renderObject(object, ...rest);
    };
    r.autoClear = true;
    this.cams.forEach((cam, i) => {
      if (!due[i]) return;
      const c = this.centers[i];
      const p = new THREE.Vector3()
        .addScaledVector(this.right, c.x)
        .addScaledVector(this.up, c.y)
        .addScaledVector(this.dir, c.z + TOP);
      cam.matrixWorld.makeBasis(this.right, this.up, this.dir).setPosition(p);
      cam.matrix.copy(cam.matrixWorld);
      cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
      cam.matrix.decompose(cam.position, cam.quaternion, cam.scale);
      cam.matrixWorldNeedsUpdate = false;
      r.setRenderTarget(this.target, i);
      speck = ((HALF[i] * 2) / this.res) * 1.5;
      low = i === 3 ? LOW : 0;
      r.setRenderObjectFunction(cast);
      r.render(scene, cam);
    });
    r.setRenderObjectFunction(draw);
    r.sortObjects = sorted;
    (scene as any).backgroundNode = bg;
    (THREE as any).RendererUtils.restoreRendererAndSceneState(r, scene, this.state);
    return true;
  }

  /** How much of the sun a point can see, 0 to 1. Pass the sun's own direction as the normal for leaves. */
  visibility = (normal: any = normalWorldGeometry, bias = 0.002) => this.sample(normal, float(bias));
  /** The same with a few plain lookups. On leaves nobody sees the difference, and there are a great many of them. */
  quick = (normal: any, bias = 0.006) => this.rough(normal, float(bias));
  private lookup = (soft: () => boolean): any =>
    Fn(([normal, bias]: any) => {
      const n = normal.toVar();
      const N: any = vec3(dot(n, this.uRight), dot(n, this.uUp), dot(n, this.uDir)).toVar();
      const lit = float(1).toVar();
      const p = vec3(
        dot(positionWorld, this.uRight),
        dot(positionWorld, this.uUp),
        dot(positionWorld, this.uDir),
      ).toVar();
      const noise = interleavedGradientNoise(screenCoordinate.xy).toVar();
      // The sharpest map that covers this point. Noise hides the seam between maps.
      const k = int(-1).toVar();
      const half = float(1).toVar();
      const c = vec3(0).toVar();
      for (let i = HALF.length - 1; i >= 0; i--) {
        const at = this.uCenter.element(i);
        const q = abs(p.xy.sub(at.xy));
        If(max(q.x, q.y).lessThan(float(HALF[i]).mul(noise.mul(0.08).add(0.88))), () => {
          k.assign(i);
          half.assign(HALF[i]);
          c.assign(at);
        });
      }
      If(k.greaterThanEqual(0), () => {
        const texel = half.mul(2 / this.res).toVar();
        const q = p.xy.sub(c.xy).toVar();
        // The surface is a plane, so each sample is compared with the plane at that spot, not at the center.
        const slope = N.xy.div(max(N.z, 0.12)).negate().toVar();
        const base = c.z
          .add(TOP)
          .sub(p.z)
          .sub(texel.mul(min(slope.length(), 3).mul(0.7).add(0.7)))
          .sub(bias)
          .toVar();
        const uvAt = (o: any) => {
          const u = q.add(o).div(half).mul(0.5).add(0.5);
          return vec2(u.x, u.y.oneMinus());
        };
        // The limit stops light from leaking through thin things such as doors at grazing angles.
        const limit = texel.mul(2).add(0.012);
        const refAt = (o: any) => base.sub(dot(slope, o).clamp(limit.negate(), limit)).div(RANGE);
        const phi = noise.mul(Math.PI * 2).toVar();
        const radius = texel.mul(1.8).toVar();
        const blocked = float(1).toVar();
        if (soft()) {
          const wide = max(texel.mul(2), float(SUN * 22)).toVar();
          const sum = float(0).toVar();
          const count = float(0).toVar();
          // Close casters matter only near the center, so most samples go there.
          Loop({ start: int(0), end: int(18), type: 'int', condition: '<' }, ({ i }: any) => {
            const r = float(i).add(0.5).div(18).pow(1.5).mul(wide).toVar();
            const a = float(i).mul(2.399963).add(phi);
            const o = vec2(cos(a), sin(a)).mul(r).toVar();
            const z = texture(this.depth)
              .load(ivec2(uvAt(o).mul(this.res)))
              .depth(k).r;
            const gap = refAt(o).sub(z).mul(RANGE).toVar();
            If(gap.mul(SUN).add(texel.mul(1.5)).greaterThan(r).and(gap.greaterThan(0)), () => {
              sum.addAssign(gap);
              count.addAssign(1);
            });
          });
          If(count.lessThan(0.5), () => {
            blocked.assign(0);
          }).Else(() => {
            radius.assign(max(radius, min(sum.div(count).mul(SUN), wide)));
          });
        }
        If(blocked.greaterThan(0.5), () => {
          const taps = soft() ? 16 : 6;
          const sum = float(0).toVar();
          Loop({ start: int(0), end: int(taps), type: 'int', condition: '<' }, ({ i }: any) => {
            const o = vogelDiskSample(i, int(taps), phi).mul(radius).toVar();
            sum.addAssign(texture(this.depth, uvAt(o)).depth(k).compare(refAt(o)));
          });
          lit.assign(sum.div(taps));
        });
      });
      return lit;
    });
  private sample = this.lookup(() => this.soft);
  private rough = this.lookup(() => false);
}
