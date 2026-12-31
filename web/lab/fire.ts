// The flames alone, to work on their look: ?logs or ?bar, &webgl, &day
import * as THREE from 'three/webgpu';
import { burn, Fire, type FireConfig } from '../src/engine/fire';
const q = new URLSearchParams(location.search);
const canvas = document.querySelector('canvas')!;
const day = q.has('day');
const logs = q.has('logs');
const renderer = new THREE.WebGPURenderer({ canvas, antialias: true, forceWebGL: q.has('webgl') });
await renderer.init();
renderer.setSize(innerWidth, innerHeight, false);
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = Number(q.get('exposure') ?? 1);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(38, innerWidth / innerHeight, 0.05, 50);
scene.background = new THREE.Color(day ? 0x9fae9a : 0x050505);
scene.add(new THREE.HemisphereLight(0xffffff, 0x888888, day ? 3 : 0.25));
const cfg: FireConfig = logs
  ? { say: 'fireplace', at: [0, 0, 0], turn: 0, size: [0.62, 0.3, 0.44], rows: 0.1, tall: 0.95 }
  : { say: 'fire pit', at: [0, 0, 0], turn: 0, size: [0.64, 0.2, 0.34], rows: 0, tall: 0.9 };
const dark = new THREE.MeshStandardMaterial({ color: 0x2b2522, roughness: 0.9 });
const put = (g: THREE.BufferGeometry, x: number, y: number, z: number, r = 0) => {
  const m = new THREE.Mesh(g, dark);
  m.position.set(x, y, z);
  m.rotation.set(0, r, Math.PI / 2);
  scene.add(m);
};
if (logs) {
  put(new THREE.CylinderGeometry(0.047, 0.05, 0.5, 20), 0, 0.06, 0.075);
  put(new THREE.CylinderGeometry(0.05, 0.047, 0.5, 20), 0, 0.06, -0.07);
  put(new THREE.CylinderGeometry(0.04, 0.045, 0.4, 20), -0.02, 0.15, 0.0, 0.25);
} else
  for (let i = 0; i < 130; i++)
    put(
      new THREE.IcosahedronGeometry(0.02 + 0.008 * Math.sin(i * 7), 1),
      (((i * 0.618) % 1) - 0.5) * 0.74,
      -0.012,
      (((i * 0.381) % 1) - 0.5) * 0.34,
      i,
    );
const fire = new Fire('test', cfg, { play() {}, hold() {} } as any);
scene.add(fire.mesh);
const from = (q.get('eye') ?? (logs ? '0.25,0.75,1.6' : '0.5,0.55,1.1')).split(',').map(Number);
camera.position.set(from[0], from[1], from[2]);
camera.lookAt(0, 0.13, 0);
(window as any).step = (s: number) => {
  for (let t = 0; t < s; t += 1 / 60) {
    burn(1 / 60);
    fire.tick(1 / 60, true, true, false);
  }
  renderer.render(scene, camera);
};
(window as any).step(1);
(window as any).ready = true;
if (!q.has('still')) renderer.setAnimationLoop(() => (window as any).step(1 / 61));
