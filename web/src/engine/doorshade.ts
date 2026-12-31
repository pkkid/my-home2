// The shadow of a room door that stands open. Rooms are baked without it, or the wall behind the door would stay black once it closes. A door is one flat panel, so how much of
// the room it hides from a spot on the wall or the floor can be worked out exactly. It is drawn into the light map of the room, and only when the light is added up anyway,
// so a walk through the house pays nothing for it.
import * as THREE from 'three/webgpu';
import type { Opening } from './openings';
import { tsl } from './tsl';
const {
  Fn,
  acos,
  clamp,
  cross,
  dot,
  float,
  length,
  mix,
  normalWorldGeometry,
  positionWorld,
  smoothstep,
  step,
  texture,
  uniform,
  uv,
  vec3,
  vec4,
  screenUV,
} = tsl;

/** How far the shadow reaches, in meters. */
const REACH = 1.3;
/** Behind the panel it gets dark where it takes more than the first share of the view, and nearly black at the second. Measured on light that was baked with a door and without: the white side of
 * a door gives the room as much light as it takes, so in front of it nothing changes. */
const FROM = 0.5;
const FULL = 0.95;
const DARK = 0.98;

interface Leaf {
  opening: Opening;
  object: THREE.Object3D;
  /** Its flat shape, in its own axes. */
  lo: THREE.Vector3;
  hi: THREE.Vector3;
  thin: 'x' | 'z';
  zone: string;
  around: THREE.Box3;
  scene: THREE.Scene | null;
}

export class DoorShade {
  private leaves = new Map<string, Leaf>();
  private target = new THREE.RenderTarget(4, 4, {
    type: THREE.UnsignedByteType,
    depthBuffer: false,
    generateMipmaps: false,
    minFilter: THREE.NearestFilter,
    magFilter: THREE.NearestFilter,
  });
  private a = [0, 1, 2, 3].map(() => uniform(new THREE.Vector3()));
  private out = uniform(new THREE.Vector3());
  private dark = uniform(0);
  private shift = uniform(new THREE.Vector2());
  private paint = new THREE.NodeMaterial();
  private quad: THREE.QuadMesh;
  private camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  constructor() {
    const m = this.paint;
    m.side = THREE.DoubleSide;
    m.depthTest = m.depthWrite = false;
    m.vertexNode = vec4(uv(1).x.mul(2).sub(1).add(this.shift.x), uv(1).y.mul(-2).add(1).add(this.shift.y), 0, 1);
    m.fragmentNode = Fn(() => {
      const p = positionWorld.toVar();
      const n = normalWorldGeometry.normalize().toVar();
      const r = this.a.map(c => c.sub(p).normalize().toVar());
      const sum = vec3(0).toVar(); // Lambert's formula for light from a flat shape, here for light that it keeps away
      for (let i = 0; i < 4; i++) {
        const u = r[i];
        const v = r[(i + 1) % 4];
        const c = cross(u, v).toVar();
        sum.addAssign(c.div(length(c).max(1e-5)).mul(acos(clamp(dot(u, v), -0.9999, 0.9999))));
      }
      sum.divAssign(2 * Math.PI);
      const side = dot(p.sub(this.a[0]), this.out).toVar();
      const way = sum.mul(mix(1, -1, step(0, dot(sum, this.out).mul(side)))).toVar(); // it points from the spot to the panel
      const l = length(way).toVar();
      const share = l.mul(l).add(dot(way, n)).div(l.add(1)).max(0);
      const middle = this.a[0].add(this.a[2]).mul(0.5);
      const far = length(p.sub(middle).mul(vec3(1, 0.5, 1)));
      const across = float(1).sub(dot(n, this.out).abs()); // the floor behind the door sees the panel with one half and the dark wall with the other
      return vec4(
        vec3(
          float(1)
            .sub(
              smoothstep(FROM, FULL, share.mul(across.add(1)))
                .mul(this.dark)
                .mul(step(side, 0))
                .mul(smoothstep(REACH, REACH * 0.7, far)),
            )
            .clamp(0, 1),
        ),
        1,
      );
    })();
    const q = new THREE.NodeMaterial();
    q.fragmentNode = vec4(vec3(texture(this.target.texture, screenUV).r), 1);
    q.blending = THREE.CustomBlending;
    q.blendSrc = THREE.ZeroFactor;
    q.blendDst = THREE.SrcColorFactor;
    q.depthTest = q.depthWrite = false;
    q.transparent = true;
    this.quad = new THREE.QuadMesh(q);
  }

  /** A door that stood open when it was built. zone: tells which room a place is in. */
  add(o: Opening, zone: (p: THREE.Vector3) => string) {
    const { object } = o.parts[0];
    const box = new THREE.Box3();
    const back = object.matrixWorld.clone().invert();
    const at = new THREE.Matrix4();
    object.traverse(q => {
      const m = q as THREE.Mesh;
      if (!m.isMesh || /handle|hinge|knob/.test(m.name)) return;
      m.geometry.computeBoundingBox();
      box.union(m.geometry.boundingBox!.clone().applyMatrix4(at.multiplyMatrices(back, m.matrixWorld)));
    });
    const s = box.getSize(new THREE.Vector3());
    const mid = box.getCenter(new THREE.Vector3()).applyMatrix4(object.matrixWorld);
    const home = zone(mid);
    const around = box.clone().applyMatrix4(object.matrixWorld).expandByScalar(REACH);
    if (home)
      this.leaves.set(home, {
        opening: o,
        object,
        lo: box.min,
        hi: box.max,
        thin: s.x < s.z ? 'x' : 'z',
        zone: home,
        around,
        scene: null,
      });
  }
  /** What the light map of a room looks like depends on this. Empty: there is no shadow. */
  key(zone: string) {
    const l = this.leaves.get(zone);
    const k = l?.opening.open ?? 0;
    return k > 0.01 ? `door ${k.toFixed(3)}` : '';
  }

  /** Everything of the room close to the door, as shapes that are cheap to draw. */
  private near(l: Leaf, meshes: Iterable<THREE.Mesh>) {
    const scene = new THREE.Scene();
    const box = new THREE.Box3();
    const p = new THREE.Vector3();
    scene.matrixWorldAutoUpdate = false;
    for (const m of meshes) {
      const g = m.geometry;
      const at = g.getAttribute('position');
      const index = g.index;
      if (!index || !g.getAttribute('uv1') || !g.getAttribute('normal')) continue;
      if (!g.boundingBox) g.computeBoundingBox();
      if (!box.copy(g.boundingBox!).applyMatrix4(m.matrixWorld).intersectsBox(l.around)) continue;
      const some: number[] = [];
      const within = new Uint8Array(at.count);
      for (let i = 0; i < at.count; i++)
        if (l.around.containsPoint(p.fromBufferAttribute(at, i).applyMatrix4(m.matrixWorld))) within[i] = 1;
      for (let i = 0; i < index.count; i += 3) {
        const a = index.getX(i);
        const b = index.getX(i + 1);
        const c = index.getX(i + 2);
        if (within[a] || within[b] || within[c] || this.crosses(at, a, b, c, m.matrixWorld, l.around))
          some.push(a, b, c);
      }
      if (!some.length) continue;
      const n = new THREE.BufferGeometry();
      for (const k of ['position', 'normal', 'uv1']) n.setAttribute(k, g.getAttribute(k));
      n.setIndex(some);
      const q = new THREE.Mesh(n, this.paint);
      q.matrixAutoUpdate = q.matrixWorldAutoUpdate = false;
      q.matrix.copy(m.matrixWorld);
      q.matrixWorld.copy(m.matrixWorld);
      q.frustumCulled = false;
      scene.add(q);
    }
    return scene;
  }
  private corners = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  private tri = new THREE.Triangle();
  /** A wall is two large triangles, with all corners far from the door. */
  private crosses(
    at: THREE.BufferAttribute | THREE.InterleavedBufferAttribute,
    a: number,
    b: number,
    c: number,
    m: THREE.Matrix4,
    box: THREE.Box3,
  ) {
    const [p, q, r] = this.corners;
    p.fromBufferAttribute(at, a);
    q.fromBufferAttribute(at, b);
    r.fromBufferAttribute(at, c);
    if (p.distanceToSquared(q) + q.distanceToSquared(r) < 0.02) return false;
    p.applyMatrix4(m);
    q.applyMatrix4(m);
    r.applyMatrix4(m);
    this.tri.set(p, q, r);
    return box.intersectsTriangle(this.tri);
  }

  /** Darkens a light map that was just added up. meshes: everything that map lies on. */
  draw(renderer: THREE.WebGPURenderer, zone: string, light: THREE.RenderTarget, meshes: () => Iterable<THREE.Mesh>) {
    const l = this.leaves.get(zone);
    if (!l || !this.key(zone)) return;
    l.scene ??= this.near(l, meshes());
    if (!l.scene.children.length) return;
    const { lo, hi, thin, object, opening } = l;
    const w = thin === 'z' ? 'x' : 'z';
    const mid = (lo[thin] + hi[thin]) / 2;
    const k = opening.open;
    const size = light.width;
    [
      [lo, lo],
      [hi, lo],
      [hi, hi],
      [lo, hi],
    ].forEach(([a, b], i) => {
      const v = this.a[i].value as THREE.Vector3;
      v[w] = a[w];
      v.y = b.y;
      v[thin] = mid;
      v.applyMatrix4(object.matrixWorld);
    });
    // out points to the side the door comes from: away from the wall behind it, toward the doorway.
    const p = opening.parts[0];
    const turned = p.axis.y * p.travel;
    const n = this.out.value as THREE.Vector3;
    const arm = new THREE.Vector3().subVectors(this.a[1].value, this.a[0].value);
    const hinge = object.getWorldPosition(new THREE.Vector3());
    if (hinge.distanceToSquared(this.a[1].value) < hinge.distanceToSquared(this.a[0].value)) arm.negate();
    n.set(arm.z, 0, -arm.x)
      .normalize()
      .multiplyScalar(turned > 0 ? -1 : 1);
    this.dark.value = DARK * THREE.MathUtils.smoothstep(k, 0, 0.3) * THREE.MathUtils.lerp(0.6, 1, k * k); // half open, the wall behind it still sees some of the room
    if (this.target.width !== size) this.target.setSize(size, size);
    const auto = renderer.autoClear;
    const color = renderer.getClearColor(new THREE.Color() as any).clone();
    const alpha = renderer.getClearAlpha();
    renderer.setRenderTarget(this.target);
    renderer.autoClear = false;
    renderer.setClearColor(0xffffff, 1);
    renderer.clear();
    // First a little to all sides, so that the edges of every piece reach as far as those of the light, then exactly.
    for (const [x, y] of [
      [-1, -1],
      [1, -1],
      [-1, 1],
      [1, 1],
      [0, 0],
    ]) {
      this.shift.value.set((x * 2) / size, (y * 2) / size);
      renderer.render(l.scene, this.camera);
    }
    renderer.setRenderTarget(light);
    this.quad.render(renderer);
    renderer.autoClear = auto;
    renderer.setClearColor(color, alpha);
  }
}
