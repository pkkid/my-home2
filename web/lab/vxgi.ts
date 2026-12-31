// Experiment: the test room lit by live voxel bounce light only, with no baked layers.
// The addon has no sky light, so a glowing panel in the window stands in for the sky.
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { vxgi } from 'three/addons/lighting/vxgi/VXGINode.js';
import { traa } from 'three/addons/tsl/display/TRAANode.js';
import { bytes } from '../src/engine/files';
import { tsl } from '../src/engine/tsl';
import { toThree } from '../src/engine/coords';
const {
  Fn,
  clamp,
  diffuseColor,
  float,
  log2,
  max,
  mrt,
  normalView,
  output,
  packNormalToRGB,
  unpackRGBToNormal,
  pass,
  texture3D,
  uniform,
  vec3,
  vec4,
  velocity,
  sample,
} = tsl;
const q = new URLSearchParams(location.search);
const res = Number(q.get('res') ?? 256);

async function start() {
  const canvas = document.getElementById('view') as HTMLCanvasElement;
  const renderer: any = new THREE.WebGPURenderer({ canvas } as any);
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  await renderer.init();
  const cfg = await (await fetch('/data/calibration/scene.json')).json();
  const lut = await bytes('/data/agx.lut');
  const scene = new THREE.Scene();
  const gltf = await new GLTFLoader().loadAsync('/data/calibration/scene.glb');
  const lamps: Record<string, THREE.MeshStandardMaterial[]> = {};
  const cache = new Map<string, THREE.Material>();
  const loader = new KTX2Loader().detectSupport(renderer);
  const jobs: Promise<void>[] = [];
  const gone: THREE.Object3D[] = [];
  gltf.scene.traverse((o: any) => {
    if (o.isMesh)
      jobs.push(
        (async () => {
          const u = o.userData.role ? o.userData : o.parent.userData;
          const id = o.material.name;
          const key = `${id}|${u.lamp ?? ''}`;
          if (u.role === 'glass' || u.role === 'blocker') {
            gone.push(o);
            return;
          }
          if (!cache.has(key)) {
            const m = new THREE.MeshStandardMaterial();
            cache.set(key, m);
            const s = await (await fetch(`/data/materials/${id}/material.json`)).json();
            m.color.set(s.color ?? '#fff');
            m.roughness = s.roughness ?? 0.6;
            m.metalness = 0;
            if (s.packed?.includes('color')) {
              const t = await loader.loadAsync(`/data/materials/${id}/color.ktx2`);
              t.wrapS = t.wrapT = THREE.RepeatWrapping;
              m.map = t;
            }
            if (u.lamp) (lamps[u.lamp] ??= []).push(m);
          }
          o.material = cache.get(key);
          o.castShadow = o.receiveShadow = true;
        })(),
      );
  });
  await Promise.all(jobs);
  gone.forEach(o => o.removeFromParent());
  scene.add(gltf.scene);
  scene.updateMatrixWorld(true);
  const sun = new THREE.DirectionalLight(0xffffff, 1);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 60 });
  sun.shadow.bias = -0.0005;
  sun.shadow.normalBias = 0.02;
  scene.add(sun, sun.target);
  // The panel fills the window opening, just outside the glass, and faces in.
  const win = cfg.lab?.window ?? { min: [0.17, 0.92], max: [1.63, 2.08], y: -0.1 };
  const panel = new THREE.Mesh(
    new THREE.PlaneGeometry(win.max[0] - win.min[0], win.max[1] - win.min[1]),
    new THREE.MeshStandardMaterial({ color: 0, emissive: 0xffffff }),
  );
  panel.rotation.y = Math.PI;
  panel.position.copy(toThree([(win.min[0] + win.max[0]) / 2, win.y, (win.min[1] + win.max[1]) / 2]));
  scene.add(panel);
  const camera: any = new THREE.PerspectiveCamera(65, innerWidth / innerHeight, 0.05, 100);
  const exposure = uniform(1);
  const sp: any = (pass as any)(scene, camera);
  sp.setMRT(mrt({ output, diffuse: diffuseColor, normal: packNormalToRGB(normalView), velocity }));
  const color = sp.getTextureNode('output');
  const diffuse = sp.getTextureNode('diffuse');
  const depth = sp.getTextureNode('depth');
  const normals = sp.getTextureNode('normal');
  const gi: any = vxgi(
    depth,
    sample((uv: any) => unpackRGBToNormal(normals.sample(uv))),
    scene,
    camera,
    res,
  );
  gi.volume.bounces = 2;
  gi.coneCount.value = 4;
  const i = cfg.probes.interior;
  gi.volume.bounds = new THREE.Box3().setFromPoints([
    toThree([i.min[0] - 0.3, i.min[1] - 0.4, -0.2]),
    toThree([i.max[0] + 0.3, i.max[1] + 0.3, i.max[2] + 0.3]),
  ]);
  const lit = vec4(color.rgb.add(diffuse.rgb.mul(gi.getGINode().rgb).div(Math.PI)), 1);
  const smooth = traa(lit, depth, sp.getTextureNode('velocity'), camera);
  const [n, lo, hi] = new Float32Array(lut, 0, 4);
  const table: any = new THREE.Data3DTexture(new Uint8Array(lut, 16) as any, n, n, n);
  table.type = THREE.UnsignedByteType;
  table.minFilter = table.magFilter = THREE.LinearFilter;
  table.needsUpdate = true;
  const pipe: any = new (THREE as any).RenderPipeline(renderer);
  pipe.outputColorTransform = false;
  pipe.outputNode = Fn(() => {
    const c = max(smooth.rgb.mul(exposure), vec3(2 ** lo));
    const t = clamp(
      log2(c)
        .sub(lo)
        .div(hi - lo),
      0,
      1,
    );
    return vec4(texture3D(table, t.mul((n - 1) / n).add(0.5 / n)).level(0).rgb, float(1));
  })();
  (window as any).lab = {
    THREE,
    renderer,
    frame() {
      pipe.render();
    },
    play() {},
    world: { plants: {}, grass: {} },
    async shot(name: string, time: string, on: string[]) {
      const c = cfg.cameras[name];
      const t = cfg.times[time];
      const sky = await (await fetch(`/data/materials/${t.sky}/material.json`)).json();
      const yaw = THREE.MathUtils.degToRad(t.yaw);
      const [x, y, z] = sky.sun.direction;
      camera.fov = c.fov;
      camera.position.copy(toThree(c.eye));
      camera.lookAt(toThree(c.target));
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      sun.position.copy(
        toThree([x * Math.cos(yaw) - y * Math.sin(yaw), x * Math.sin(yaw) + y * Math.cos(yaw), z]).multiplyScalar(25),
      );
      const e = sky.sun.irradiance.map((v: number) => v * t.scale);
      const m = Math.max(...e);
      sun.color.setRGB(e[0] / m, e[1] / m, e[2] / m);
      sun.intensity = m;
      const s = sky.sky_irradiance_up.map((v: number) => (v * t.scale) / Math.PI);
      const k = Math.max(...s);
      const pm = panel.material as THREE.MeshStandardMaterial;
      pm.emissive.setRGB(s[0] / k, s[1] / k, s[2] / k);
      pm.emissiveIntensity = k;
      for (const [l, ms] of Object.entries(lamps))
        for (const mm of ms) {
          mm.emissive.set(cfg.lamps[l].color);
          mm.emissiveIntensity = on.includes(l) ? cfg.lamps[l].radiance * 1.4 : 0;
        }
      gi.volume.needsUpdate = true;
      exposure.value = t.exposure.in;
      renderer.setAnimationLoop(null);
      for (let f = 0; f < 90; f++) {
        pipe.render();
        await new Promise(r => requestAnimationFrame(r));
      }
    },
  };
}
start().catch(e => {
  console.error(e);
  (window as any).labError = String(e?.stack ?? e);
});
