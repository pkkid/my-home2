// The living room's TV console with the headset on its middle shelf, for trying Block Party without the house. `node tools/party-lab.mjs` gets the models ready.
import * as THREE from 'three/webgpu';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { gripping, WEAR, wearing, type Lying } from '../src/vr/wear';
interface Mat {
  color?: string;
  roughness?: number;
  metallic?: number;
  normal?: number;
  size?: [number, number];
  files: Partial<Record<'color' | 'normal' | 'roughness', string>>;
}
const HOME = '/data/lab';
const SHELF = 0.385;
const EYES = new THREE.Vector3(0.05, 1.02, 0.98);
const LOOK = new THREE.Vector3(0.02, 0.47, 0);

export class Shelf {
  busy = false;
  private k = 0;
  private way = 0;
  private done: (() => void) | null = null;
  private dark: (k: number) => void = () => {};
  private calm = false;
  private last = 0;
  private things: { o: THREE.Object3D; from: Lying; side: number }[] = [];
  private constructor(
    private r: THREE.WebGPURenderer,
    private scene: THREE.Scene,
    private camera: THREE.PerspectiveCamera,
  ) {}
  static async make(canvas: HTMLCanvasElement) {
    const r = new THREE.WebGPURenderer({ canvas, antialias: true });
    await r.init();
    r.toneMapping = THREE.AgXToneMapping;
    r.toneMappingExposure = 1.15;
    r.shadowMap.enabled = true;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(48, 1, 0.01, 30);
    const pm = new THREE.PMREMGenerator(r);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.03).texture;
    scene.environmentIntensity = 0.42;
    scene.background = new THREE.Color('#aeb7b4');
    const mats: Record<string, Mat> = await (await fetch(`${HOME}/materials.json`)).json();
    const tex = new THREE.TextureLoader();
    const made = new Map<string, THREE.Material>();
    const pic = async (f: string | undefined, color = false) => {
      if (!f) return null;
      const t = await tex.loadAsync(`${HOME}/${f}`);
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = 8;
      if (color) t.colorSpace = THREE.SRGBColorSpace;
      return t;
    };
    await Promise.all(
      Object.entries(mats).map(async ([n, m]) => {
        const [map, normalMap, roughnessMap] = await Promise.all([
          pic(m.files.color, true),
          pic(m.files.normal),
          pic(m.files.roughness),
        ]);
        made.set(
          n,
          new THREE.MeshStandardMaterial({
            color: m.color ?? '#ffffff',
            roughness: roughnessMap ? 1 : (m.roughness ?? 0.6),
            metalness: m.metallic ?? 0,
            map,
            normalMap,
            roughnessMap,
            normalScale: new THREE.Vector2(m.normal ?? 1, m.normal ?? 1),
          }),
        );
      }),
    );
    const load = async (id: string) => {
      const { scene: g } = await new GLTFLoader().loadAsync(`${HOME}/${id}.glb`);
      g.traverse(o => {
        if (o instanceof THREE.Mesh) {
          o.material = made.get((o.material as THREE.Material).name) ?? o.material;
          o.castShadow = o.receiveShadow = true;
        }
      });
      return g;
    };
    const [headset, right, left, console_, media, books] = await Promise.all(
      [
        'vr-headset-white',
        'vr-controller-white',
        'vr-controller-white-left',
        'tv-console-barn',
        'media-box-dark',
        'books-row-three',
      ].map(load),
    );
    scene.add(headset, right, left, console_, media, books);
    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(8, 8),
      new THREE.MeshStandardMaterial({ color: '#6b4226', roughness: 0.5 }),
    );
    const wall = new THREE.Mesh(
      new THREE.PlaneGeometry(8, 4),
      new THREE.MeshStandardMaterial({ color: '#aeb7b4', roughness: 0.95 }),
    );
    floor.rotation.x = -Math.PI / 2;
    wall.position.set(0, 2, -0.24);
    floor.receiveShadow = wall.receiveShadow = true;
    scene.add(floor, wall);
    const sun = new THREE.DirectionalLight('#fff0dc', 2.6);
    sun.position.set(-1.3, 1.9, 2.4);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -1.2, right: 1.2, top: 1.2, bottom: -1.2, near: 0.1, far: 7 });
    sun.shadow.bias = -0.0002;
    sun.shadow.normalBias = 0.004;
    sun.shadow.radius = 4;
    scene.add(sun);
    const s = new Shelf(r, scene, camera);
    const put = (o: THREE.Object3D, x: number, z: number, turn: number, side: number) => {
      o.position.set(x, SHELF, z);
      o.rotation.y = turn;
      if (side < 2) s.things.push({ o, from: { at: o.position.clone(), turn: o.quaternion.clone() }, side });
    };
    put(headset, 0.022, 0.03, -0.16, 0);
    put(right, 0.235, 0.06, 2.75, 1);
    put(left, 0.36, 0.03, 2.45, -1);
    put(media, -0.275, 0, 0, 9);
    put(books, -0.36, 0, 0, 9);
    books.position.y = 0.082;
    camera.position.copy(EYES);
    camera.lookAt(LOOK);
    return s;
  }
  private run(way: number, calm: boolean, dark: (k: number) => void) {
    this.busy = true;
    this.way = way;
    this.calm = calm;
    this.dark = dark;
    this.last = 0;
    return new Promise<void>(f => {
      this.done = f;
    });
  }
  /** dark: told how dark it gets. */
  wear(calm: boolean, dark: (k: number) => void) {
    this.k = 0;
    return this.run(1, calm, dark);
  }
  takeOff(calm: boolean, dark: (k: number) => void) {
    this.k = 1;
    return this.run(-1, calm, dark);
  }
  frame(ms: number) {
    const { r, camera } = this;
    const w = innerWidth;
    const h = innerHeight;
    const size = r.getSize(new THREE.Vector2());
    if (size.x !== w || size.y !== h) {
      r.setPixelRatio(Math.min(devicePixelRatio, 2));
      r.setSize(w, h, false);
      camera.aspect = w / h;
      camera.fov = w < h ? 66 : 48;
      camera.updateProjectionMatrix();
    }
    if (this.busy) {
      const dt = this.last ? Math.min(0.05, (ms - this.last) / 1000) : 0;
      this.last = ms;
      this.k = Math.min(1, Math.max(0, this.k + (this.way * dt) / (this.calm ? 0.4 : WEAR)));
      let dark = this.calm ? this.k : 0;
      if (!this.calm)
        for (const { o, from, side } of this.things)
          if (side) gripping(this.k, o, from, camera, side);
          else dark = wearing(this.k, o, from, camera);
      this.dark(dark);
      if (this.k === (this.way > 0 ? 1 : 0)) {
        this.busy = false;
        const f = this.done;
        this.done = null;
        f?.();
      }
    }
    r.render(this.scene, camera);
  }
}
