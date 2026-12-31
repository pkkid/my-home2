// Plain small things for the chores outdoors, made here from a few numbers: a bucket, a garbage bin, dry leaves, weeds. They wear the materials of the house, so nothing has to be loaded for them.
import * as THREE from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { CarryConfig, Thing } from '../engine/carry';
import { reshape } from '../engine/flat';
import { toThree } from '../engine/coords';
import type { Room } from '../engine/materials';
import type { World } from '../engine/world';

/** How large one picture of a material is, in meters. The rest are plain colors, or leaves with one picture each. */
const SIZE: Record<string, number[]> = {
  'shingle-architectural-charcoal': [2.288, 1.144],
  'soil-potting': [0.12, 0.12],
  'soil-mulch': [0.62, 0.346],
  'steel-galvanized': [0.2, 0.2],
  'plastic-graphite': [0.08, 0.08],
  'lacquer-black-gloss': [0.7, 0.7],
  'seagrass-weaver': [0.1, 0.1],
  'leather-white-shoe': [0.12, 0.12],
  'berry-strawberry': [0.03, 0.035],
};
export const at = (x: number, y: number, z: number, rx = 0, ry = 0, rz = 0, s = 1) =>
  new THREE.Matrix4().compose(
    new THREE.Vector3(x, y, z),
    new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, 'YXZ')),
    new THREE.Vector3(s, s, s),
  );
/** The same numbers for the same thing every time. */
export const dice = (seed: number) => () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

/** A turned shape: radius and height, from the bottom up. */
export const turned = (line: [number, number][], sides = 24) =>
  new THREE.LatheGeometry(
    line.map(([r, y]) => new THREE.Vector2(Math.max(r, 1e-4), y)),
    sides,
  );
export const box = (x: number, y: number, z: number) => new THREE.BoxGeometry(x, y, z);
/** A box that is wider at the top. */
export const tapered = (x0: number, z0: number, x1: number, z1: number, h: number) => {
  const g = new THREE.BoxGeometry(1, h, 1, 1, 1, 1).translate(0, h / 2, 0);
  const p = g.getAttribute('position');
  for (let i = 0; i < p.count; i++) {
    const top = p.getY(i) > h / 2;
    p.setX(i, p.getX(i) * (top ? x1 : x0));
    p.setZ(i, p.getZ(i) * (top ? z1 : z0));
  }
  g.computeVertexNormals();
  return g;
};
export const wire = (points: number[][], r: number, sides = 6, closed = false) =>
  new THREE.TubeGeometry(
    new THREE.CatmullRomCurve3(
      points.map(p => new THREE.Vector3(...p)),
      closed,
    ),
    points.length * 4,
    r,
    sides,
    closed,
  );
/** A leaf that lies along z, seen from both sides. droop: how far its tip hangs. fold: how high its edges stand. */
export function leaf(long: number, wide: number, droop = 0.2, fold = 0.2) {
  const p: number[] = [];
  const uv: number[] = [];
  const index: number[] = [];
  const N = 5;
  for (let i = 0; i <= N; i++) {
    const t = i / N;
    const w = (wide / 2) * Math.sin(Math.PI * Math.min(1, 0.12 + 0.88 * t)) ** 0.7;
    const y = long * (0.25 * t - (droop + 0.25) * t * t);
    for (const s of [-1, 0, 1]) {
      p.push(s * w, y + Math.abs(s) * w * fold, long * t);
      uv.push(0.5 + s * 0.45, 0.04 + 0.92 * t);
    }
  }
  for (let i = 0; i < N; i++)
    for (const k of [0, 1]) {
      const a = i * 3 + k;
      index.push(a, a + 3, a + 1, a + 1, a + 3, a + 4);
    }
  const one = new THREE.BufferGeometry();
  one.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  one.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  one.setIndex(index);
  one.computeVertexNormals();
  const two = one.clone();
  const i = two.index!;
  for (let k = 0; k < i.count; k += 3) {
    const a = i.getX(k);
    i.setX(k, i.getX(k + 1));
    i.setX(k + 1, a);
  }
  const n = two.getAttribute('normal');
  for (let k = 0; k < n.count; k++) n.setXYZ(k, -n.getX(k), -n.getY(k), -n.getZ(k));
  return mergeGeometries([one, two])!;
}

/** Shapes gathered by their material. */
export class Shapes {
  private all = new Map<string, THREE.BufferGeometry[]>();
  add(material: string, g: THREE.BufferGeometry, m?: THREE.Matrix4) {
    const own = SIZE[material];
    if (own) spread(g, own);
    if (m) g.applyMatrix4(m);
    for (const n of Object.keys(g.attributes)) if (!/^(position|normal|uv)$/.test(n)) g.deleteAttribute(n);
    this.all.set(material, [...(this.all.get(material) ?? []), g]);
    return this;
  }
  /** One mesh for every material. The name of its first material says what it wears later. */
  meshes() {
    return [...this.all].map(([id, list]) => {
      const m = new THREE.Mesh(
        mergeGeometries(list.every(g => g.index) ? list : list.map(g => (g.index ? g.toNonIndexed() : g)))!,
        new THREE.MeshBasicMaterial({ name: id }),
      );
      m.userData.lively = true;
      m.userData.material = id;
      m.castShadow = m.receiveShadow = true;
      return m;
    });
  }
  group(name: string) {
    const g = new THREE.Group();
    g.name = name;
    const all = this.meshes();
    if (all.length) g.add(...all);
    return g;
  }
}
/** Lays the picture of a material onto a shape from the side each part faces. */
function spread(g: THREE.BufferGeometry, [u, v]: number[]) {
  const p = g.getAttribute('position');
  const n = g.getAttribute('normal');
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    const [x, y, z] = [Math.abs(n.getX(i)), Math.abs(n.getY(i)), Math.abs(n.getZ(i))];
    const [a, b] = y >= x && y >= z ? [p.getX(i), p.getZ(i)] : x > z ? [p.getZ(i), p.getY(i)] : [p.getX(i), p.getY(i)];
    uv[i * 2] = a / u;
    uv[i * 2 + 1] = b / v;
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}

/** Dresses a shape in the light of a room and puts it into the house. It is there once its materials have come. */
export function settle(world: World, g: THREE.Object3D, room: Room) {
  world.scene.add(g);
  g.traverse(o => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || !m.userData.material) return;
    m.visible = false;
    void world.materials.get(m.userData.material, { atlas: null, room }).then(x => {
      m.material = x;
      m.visible = true;
      reshape();
    });
  });
  return g;
}
/** Something made here that visitors can take. parts: its shapes, around its own origin. grip and slots as in carry.ts. */
export function carried(
  world: World,
  cfg: Omit<CarryConfig, 'parts'>,
  parts: THREE.Object3D[],
  take: (t: Thing) => boolean = () => true,
): Thing {
  const { carry } = world;
  const own = new Map(parts.map(o => [o.name, o]));
  const g = new THREE.Group();
  g.position.copy(toThree(cfg.at));
  g.rotation.y = THREE.MathUtils.degToRad(cfg.turn);
  g.add(...parts);
  g.updateMatrixWorld(true);
  const t = carry.add({ ...cfg, parts: [...own.keys()] }, n => own.get(n) ?? world.objects.get(n)!, world.scene as any);
  carry.home(t);
  if (!t.kind.prop)
    world.offers.push(o => {
      for (let q = o; q; q = q.parent)
        if (q === t.root) return take(t) ? { label: () => `Take the ${cfg.say}`, use: () => carry.take(t) } : null;
      return null;
    });
  return t;
}
/** Shows or hides something. */
export function show(world: World, g: THREE.Object3D, on: boolean) {
  if (g.visible === on) return;
  g.visible = on;
  reshape();
  world.sky.shadows.touch();
}

/** The height of the ground, floor, or roof below a point, by its picture. only: what counts, by the name of its material. */
export function below(world: World, x: number, y: number, z: number, far = 3, only?: RegExp) {
  const { picker } = world;
  const was = picker.without;
  if (only) picker.without = o => !only.test(((o as THREE.Mesh).material as THREE.Material)?.userData?.id ?? '');
  const s = picker.aim(new THREE.Ray(new THREE.Vector3(x, z, -y), new THREE.Vector3(0, -1, 0)), far);
  picker.without = was;
  return s;
}
