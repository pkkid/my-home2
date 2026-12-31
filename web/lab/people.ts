// Test page for the people: all four in neutral light, doing what visitors do. Open /lab/people.html while `pnpm dev` runs. Drag turns the view, the wheel comes closer.
// ?webgl uses the fallback. Scripts use window.lab for pictures and measurements.
import * as THREE from 'three/webgpu';
import { MIRROR_LAYER, NEAR_LAYER, PERSON_LAYER } from '../src/engine/camera-layers';
import { toHouse } from '../src/engine/coords';
import type { ProbeVolume } from '../src/engine/layers';
import type { Room } from '../src/engine/materials';
import { Output } from '../src/engine/output';
import {
  HIDING,
  PEOPLE,
  People,
  type Person,
  type PersonId,
  type PersonState,
  type Stance,
} from '../src/engine/people';
import { ReflectionProbe } from '../src/engine/reflections';
import { SunShadows } from '../src/engine/shadows';
import { bytes } from '../src/engine/files';
import { tsl } from '../src/engine/tsl';
const { dot, max, mix, normalWorld, positionWorldDirection, reflector, smoothstep, uniform, vec3, vec4 } = tsl;

// ------------------------------------------------ light

interface Panel {
  to: number[];
  size: number;
  glow: number[];
}
interface Light {
  top: number[];
  side: number[];
  floor: number[];
  panels: Panel[];
  sun?: { to: number[]; glow: number[] };
  exposure: number;
}
/** Made-up light: soft panels around the person. Colors are plain numbers, brightest about 10. */
const LIGHTS: Record<string, Light> = {
  studio: {
    top: [0.95, 0.97, 1],
    side: [0.62, 0.64, 0.68],
    floor: [0.34, 0.33, 0.32],
    panels: [
      { to: [0.75, 0.65, 0.95], size: 0.5, glow: [5.4, 5.2, 4.9] },
      { to: [-0.9, 0.35, 0.5], size: 0.35, glow: [1.6, 1.7, 1.9] },
      { to: [-0.5, 0.6, -1], size: 0.3, glow: [3.4, 3.5, 3.7] },
    ],
    exposure: 0.72,
  },
  window: {
    top: [0.34, 0.32, 0.29],
    side: [0.26, 0.24, 0.22],
    floor: [0.16, 0.13, 0.1],
    panels: [{ to: [1, 0.12, 0.25], size: 0.42, glow: [7, 7.6, 8.6] }],
    exposure: 1.0,
  },
  sun: {
    top: [0.75, 1.05, 1.7],
    side: [0.95, 1.05, 1.2],
    floor: [0.5, 0.52, 0.36],
    panels: [],
    sun: { to: [0.7, 0.85, 0.65], glow: [7.6, 7.1, 6.2] },
    exposure: 0.4,
  },
};
const unit = (v: number[]) => {
  const l = Math.hypot(...v);
  return v.map(x => x / l);
};
const shine = (l: Light, d: number[]) => {
  const up = d[1];
  const a = up > 0 ? up : 0;
  const b = up < 0 ? Math.min(1, -up * 2.5) : 0;
  const c = [0, 1, 2].map(k => (l.side[k] + (l.top[k] - l.side[k]) * a) * (1 - b) + l.floor[k] * b);
  for (const p of l.panels) {
    const t = unit(p.to);
    const x = d[0] * t[0] + d[1] * t[1] + d[2] * t[2];
    const w = THREE.MathUtils.smoothstep(x, Math.cos(p.size * 1.15), Math.cos(p.size * 0.9));
    p.glow.forEach((g, k) => {
      c[k] += g * w;
    });
  }
  return c;
};
/** The same light as nine colors, in house axes, the way the light probes of the house keep it. */
function harmonics(l: Light) {
  const out = new Float32Array(27);
  const n = 64;
  for (let i = 0; i < n; i++)
    for (let j = 0; j < 2 * n; j++) {
      const a = ((i + 0.5) / n) * Math.PI;
      const b = ((j + 0.5) / n) * Math.PI;
      const s = Math.sin(a);
      const d = [s * Math.cos(b), Math.cos(a), s * Math.sin(b)];
      const w = s * (Math.PI / n) ** 2;
      const c = shine(l, d);
      const x = d[0];
      const y = -d[2];
      const z = d[1];
      const f = [
        0.282095,
        0.488603 * y,
        0.488603 * z,
        0.488603 * x,
        1.092548 * x * y,
        1.092548 * y * z,
        0.315392 * (3 * z * z - 1),
        1.092548 * x * z,
        0.546274 * (x * x - y * y),
      ];
      const A = [Math.PI, 2.0944, 2.0944, 2.0944, 0.7854, 0.7854, 0.7854, 0.7854, 0.7854];
      for (let q = 0; q < 9; q++) for (let k = 0; k < 3; k++) out[q * 3 + k] += c[k] * f[q] * A[q] * w;
    }
  return out;
}

async function start() {
  const query = new URLSearchParams(location.search);
  const canvas = document.getElementById('view') as HTMLCanvasElement;
  const renderer = new THREE.WebGPURenderer({ canvas, forceWebGL: query.has('webgl') } as any);
  renderer.setPixelRatio(1);
  renderer.setSize(innerWidth, innerHeight, false);
  await renderer.init();
  const lut = await bytes('/data/agx.lut');
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(28, innerWidth / innerHeight, 0.05, 100);
  camera.layers.enable(NEAR_LAYER);
  camera.layers.enable(MIRROR_LAYER);
  const output = new Output(renderer, scene, camera, lut, 4);
  const air = new THREE.Scene();
  const u = (n = 1) => Array.from({ length: n }, () => uniform(new THREE.Vector3())) as any[];
  const [top, side, floor, sunlight] = u(4);
  const to = u(3);
  const glow = u(3);
  const sizes = [0, 1, 2].map(() => uniform(0.3)) as any[];
  const d = positionWorldDirection.normalize();
  const low = d.y.negate().mul(2.5).clamp(0, 1);
  let sky: any = mix(mix(side, top, d.y.max(0)), floor, low);
  to.forEach((t, i) => {
    sky = sky.add(glow[i].mul(smoothstep(sizes[i].mul(1.15).cos(), sizes[i].mul(0.9).cos(), dot(d, t))));
  });
  air.backgroundNode = vec4(sky, 1);
  let sh = harmonics(LIGHTS.studio);
  const nine = u(9);
  const volume = {
    sample: (_x: number, _y: number, _z: number, out = new Float32Array(27)) => {
      out.set(sh);
      return out;
    },
    irradiance: (_: any, n: any) => {
      const c = (i: number) => nine[i];
      const { x, y, z } = n;
      return max(
        vec3(0),
        c(0)
          .mul(0.282095)
          .add(c(1).mul(y.mul(0.488603)))
          .add(c(2).mul(z.mul(0.488603)))
          .add(c(3).mul(x.mul(0.488603)))
          .add(c(4).mul(x.mul(y).mul(1.092548)))
          .add(c(5).mul(y.mul(z).mul(1.092548)))
          .add(c(6).mul(z.mul(z).mul(3).sub(1).mul(0.315392)))
          .add(c(7).mul(x.mul(z).mul(1.092548)))
          .add(c(8).mul(x.mul(x).sub(y.mul(y)).mul(0.546274))),
      );
    },
  } as unknown as ProbeVolume;
  const probe = new ReflectionProbe(renderer, 'studio', new THREE.Vector3(0, 1.2, 0), null, 256);
  const room: Room = {
    name: 'studio',
    indoor: true,
    volume,
    probe,
    lo: uniform(new THREE.Vector3(-99, -99, -99)),
    hi: uniform(new THREE.Vector3(99, 99, 99)),
  };
  const shadows = new SunShadows(renderer, 2048, !query.has('webgl'));
  shadows.live = true;
  const sun: any = new THREE.DirectionalLight(0xffffff, 1);
  sun.colorNode = sunlight.mul(shadows.visibility());
  scene.add(sun, sun.target);
  const plain = (color: number) => {
    const m: any = new THREE.MeshStandardNodeMaterial({ color, roughness: 0.9 });
    m.lightMapNode = volume.irradiance(null, toHouse(normalWorld));
    return m;
  };
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), plain(0x8f8d89));
  ground.rotation.x = -Math.PI / 2;
  scene.add(ground);
  const mist = uniform(new THREE.Vector3()) as any;
  scene.backgroundNode = vec4(mist, 1);
  const light = (name: string) => {
    const l = LIGHTS[name];
    top.value.set(...l.top);
    side.value.set(...l.side);
    floor.value.set(...l.floor);
    [0, 1, 2].forEach(i => {
      const p = l.panels[i];
      glow[i].value.set(...(p?.glow ?? [0, 0, 0]));
      to[i].value.set(...unit(p?.to ?? [0, 1, 0]));
      sizes[i].value = p?.size ?? 0.3;
    });
    sunlight.value.set(...(l.sun?.glow ?? [0, 0, 0]));
    const s = unit(l.sun?.to ?? [0.3, 1, 0.3]);
    sun.position.set(s[0], s[1], s[2]);
    shadows.aim([s[0], -s[2], s[1]]);
    sh = harmonics(l);
    nine.forEach((n, i) => n.value.fromArray(sh, i * 3));
    probe.update(renderer, air);
    output.exposure.value = l.exposure;
    const e = l.side.map(v => v * 0.85);
    mist.value.set(...e);
  };
  light('studio');

  // ------------------------------------------------ people and what they do
  const people = new People('/data/people', renderer, room, 8);
  const cast: { p: Person; s: PersonState; at: THREE.Vector3; way: number; t: number; act: string }[] = [];
  const wanted = (query.get('who')?.split(',') ?? PEOPLE) as PersonId[];
  const box = (w: number, h: number, l: number, x: number, y: number, z: number, color = 0x6b6f78) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, l), plain(color));
    m.position.set(x, y, z);
    m.castShadow = true;
    return m;
  };
  const pillow = (x: number, y: number, z: number) => {
    const p = box(0.62, 0.17, 0.44, x, y, z, 0xb9b7b2);
    p.rotation.x = 0.6;
    return p;
  };
  const props = new THREE.Group();
  scene.add(props);
  const can = new THREE.Group();
  const tin = new THREE.Mesh(new THREE.CylinderGeometry(0.033, 0.033, 0.122, 32), plain(0x3f8f4a));
  tin.position.y = 0.061;
  can.add(tin);
  const remote = new THREE.Group();
  remote.add(box(0.045, 0.02, 0.17, 0, 0.01, 0, 0x222428));
  /** Speed ahead, to the right, the pose, eye height, and how high the seat is. */
  const ACTS: Record<
    string,
    { ahead?: number; side?: number; pose?: Stance; eye?: number; seat?: number; does?: string }
  > = {
    stand: {},
    walk: { ahead: 2.4 },
    stroll: { ahead: 1.2 },
    hurry: { ahead: 4.3 },
    back: { ahead: -2.4 },
    left: { side: -2.4 },
    right: { side: 2.4 },
    'side step': { side: -0.7 },
    diagonal: { ahead: 1.7, side: 1.7 },
    'back and left': { ahead: -1.7, side: -1.7 },
    turn: { does: 'turn' },
    circle: { ahead: 2.4, does: 'circle' },
    'start and stop': { ahead: 2.4, does: 'stops' },
    jump: { does: 'jump' },
    duck: { eye: 0.92 },
    curl: { eye: 0.58 },
    'duck walk': { ahead: 1.15, eye: 0.92 },
    'duck back': { ahead: -1.15, eye: 0.92 },
    'duck side': { side: 1.15, eye: 0.92 },
    creep: { ahead: 0.8, eye: 0.58 },
    'down and up': { does: 'ducks' },
    use: { does: 'use' },
    sip: { does: 'sip' },
    chair: { pose: 'chair', eye: 1.18, seat: 0.47 },
    sofa: { pose: 'chair', eye: 1.16, seat: 0.42 },
    'bar stool': { pose: 'chair', eye: 1.42, seat: 0.695 },
    'sit and stand': { pose: 'chair', eye: 1.18, seat: 0.47, does: 'sits' },
    swing: { pose: 'swing', eye: 1.24, seat: 0.52 },
    rock: { does: 'rock' },
    paper: { does: 'paper' },
    scissors: { does: 'scissors' },
    fist: { does: 'fist' },
    mower: { pose: 'drive', eye: 1.46, seat: 0.72 },
    bed: { pose: 'lie', eye: 1.02, seat: 0.6 },
    crawl: { pose: 'tummy', eye: 0.27, ahead: 0.5 },
    'under a bed': { pose: 'tummy', eye: 0.115 },
    ...Object.fromEntries(HIDING.map(n => [n, { pose: n, eye: 0.5 }])),
  };
  const ride = new THREE.Group();
  let steer = 0;
  let speed = 1;
  let look = 0;
  let tilt = 0;
  let playing = true;
  const act = (name: string, who = cast) => {
    for (const c of who) {
      c.act = name;
      c.t = 0;
    }
    props.clear();
    const a = ACTS[name];
    for (const c of cast) {
      if (!c.p.root.visible) continue;
      const b = ACTS[c.act];
      const { x, z } = c.at;
      if (b.seat && b.pose === 'chair')
        props.add(
          box(0.46, 0.05, 0.44, x, b.seat - 0.025, z - 0.06),
          box(0.05, b.seat, 0.05, x, b.seat / 2, z - 0.06, 0x555555),
        );
      if (b.pose === 'wall') props.add(box(1.0, 2.2, 0.08, x, 1.1, z - 0.2, 0xb7b3aa));
      if (b.pose === 'count') props.add(box(1.0, 2.2, 0.08, x, 1.1, z + 0.46, 0xb7b3aa));
      if (b.pose === 'peek') props.add(box(0.7, 2.2, 0.08, x - 0.29, 1.1, z + 0.4, 0xb7b3aa));
      if (b.pose === 'swing') props.add(box(0.46, 0.03, 0.2, x, b.seat! - 0.015, z - 0.08));
      if (b.pose === 'lie')
        props.add(box(1.0, b.seat!, 2.05, x, b.seat! / 2, z + 0.45), pillow(x, b.seat! + 0.17, z - 0.2));
      if (b.pose === 'drive') {
        props.add(box(0.44, 0.06, 0.4, x, b.seat! - 0.03, z), box(0.9, 0.04, 0.5, x, 0.32, z + 0.5));
        const w = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.014, 12, 40), plain(0x222222));
        w.position.set(x, 0.93, z + 0.37);
        w.rotation.x = -Math.PI / 6 + Math.PI / 2;
        props.add(w);
      }
    }
    void a;
  };
  await Promise.all(
    wanted.map(async (id, i) => {
      const p = await people.load(id, room);
      const at = new THREE.Vector3((i - (wanted.length - 1) / 2) * 1.05, 0, 0);
      p.shine(room);
      scene.add(p.root);
      cast[i] = {
        p,
        at,
        way: Math.PI,
        t: 0,
        act: 'stand',
        s: {
          feet: at.clone(),
          yaw: Math.PI,
          pitch: 0,
          ahead: 0,
          side: 0,
          pose: 'stand',
          eye: 1.65,
          held: '',
          using: false,
        },
      };
    }),
  );
  const tick = (dt: number) => {
    for (const c of cast) {
      const { s, at } = c;
      const a = ACTS[c.act];
      const was = c.t;
      c.t += dt;
      let go = speed;
      let pose: Stance = a.pose ?? 'stand';
      let turn = 0;
      s.using = false;
      s.feet.y = 0;
      if (a.does === 'stops') go *= c.t % 2.6 < 1.5 ? 1 : 0;
      if (a.does === 'circle') c.way += 1.1 * dt;
      if (a.does === 'turn') turn = [0, 40, 100, 100, 190, 20][Math.floor(c.t / 1.3) % 6];
      if (a.does === 'sits') pose = c.t % 5 < 2 ? 'stand' : 'chair';
      if (a.does === 'jump') {
        const t = c.t % 2;
        if (t < 0.639) {
          pose = 'jump';
          s.feet.y = 3.13 * t - 4.9 * t * t;
        }
      }
      if (a.does === 'use' || a.does === 'sip') s.using = Math.floor(was / 2.6) !== Math.floor(c.t / 2.6) || was === 0;
      s.yaw = c.way + ((turn + look) * Math.PI) / 180;
      s.pitch = tilt;
      s.ahead = (a.ahead ?? 0) * go;
      s.side = (a.side ?? 0) * go;
      at.x += (-Math.sin(c.way) * s.ahead + Math.cos(c.way) * s.side) * dt;
      at.z += (-Math.cos(c.way) * s.ahead - Math.sin(c.way) * s.side) * dt;
      if (a.ahead || a.side) s.yaw = c.way + (look * Math.PI) / 180;
      {
        const n = ['rock', 'paper', 'scissors', 'fist'].indexOf(a.does ?? '');
        s.sign = n < 0 ? null : { shape: n % 3, open: n < 3 ? 1 : 0, up: 1, beat: n < 3 ? 0 : 1 };
      }
      s.pose = pose;
      s.eye =
        a.does === 'ducks'
          ? [1.65, 0.92, 0.58][Math.floor(c.t / 1.5) % 3]
          : pose === 'stand' || pose === 'jump'
            ? a.does
              ? 1.65
              : (a.eye ?? 1.65)
            : a.eye!;
      s.way = pose === 'stand' || pose === 'jump' ? undefined : c.way;
      s.feet.x = at.x;
      s.feet.z = at.z;
      if (a.does === 'sits' && pose === 'stand') {
        s.feet.z += 0.6;
      }
      if (pose === 'drive') {
        ride.position.set(at.x, 0, at.z + 0.43);
        ride.updateMatrixWorld();
        steer = Math.sin(c.t * 0.9) * 0.4;
        s.ride = { root: ride, seat: new THREE.Vector3(0, 0.72, -0.43), steer };
      } else s.ride = undefined;
      c.p.update(dt, s);
      c.p.shine(room);
    }
  };

  // ------------------------------------------------ view
  const view = {
    yaw: 0.35,
    high: 1.25,
    far: wanted.length > 1 ? 9 : 5,
    aim: new THREE.Vector3(0, 0.9, 0),
    follow: true,
    free: false,
  };
  let glass: THREE.Mesh | null = null;
  const mirror = (on: boolean) => {
    for (const c of cast) c.p.own(on);
    if (on && !glass) {
      const m = new THREE.MeshBasicNodeMaterial();
      const r = (reflector as any)({ resolutionScale: 1, bounces: false, samples: 4 });
      const b = r.reflector;
      const from = b.getVirtualCamera.bind(b);
      b.getVirtualCamera = (c: THREE.Camera) => {
        const v = from(c);
        v.layers.disable(NEAR_LAYER);
        v.layers.enable(PERSON_LAYER);
        return v;
      };
      m.colorNode = r.rgb.mul(0.92);
      glass = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 2.2), m);
      glass.add(r.target);
      glass.position.set(0, 1.15, -1.6);
      glass.layers.set(MIRROR_LAYER);
      scene.add(glass);
    }
    if (glass) glass.visible = on;
  };
  const frame = () => {
    const mid = new THREE.Vector3();
    for (const c of cast) mid.add(c.at);
    mid.divideScalar(cast.length);
    if (!view.free) {
      const a = view.aim.clone();
      if (view.follow) {
        a.x += mid.x;
        a.z += mid.z;
      }
      camera.position.set(a.x + Math.sin(view.yaw) * view.far, view.high, a.z + Math.cos(view.yaw) * view.far);
      camera.lookAt(a);
    }
    camera.updateMatrixWorld();
    shadows.update(scene, camera);
    output.render();
  };
  const ui = document.getElementById('ui') as HTMLFormElement;
  const field = (n: string) => ui.elements.namedItem(n) as HTMLSelectElement;
  for (const n of ['all', ...PEOPLE]) field('who').add(new Option(n));
  for (const n of Object.keys(ACTS)) field('act').add(new Option(n));
  for (const n of Object.keys(LIGHTS)) field('light').add(new Option(n));
  if (query.has('bare')) ui.classList.add('off');
  const hold = (kind: PersonState['held']) => {
    for (const c of cast) {
      c.s.held = kind;
      c.p.carry(kind === 'drink' ? can : kind === 'remote' ? remote : null, kind || 'drink');
    }
  };
  const home = () =>
    cast.forEach((c, i) => {
      c.at.set((i - (cast.length - 1) / 2) * 1.05, 0, 0);
      c.way = Math.PI;
    });
  ui.onchange = ui.oninput = (e: Event) => {
    const n = (e.target as HTMLInputElement).name;
    if (n === 'act') {
      home();
      act(field('act').value);
    }
    if (n === 'who') {
      cast.forEach(c => {
        c.p.root.visible = ['all', c.p.id].includes(field('who').value);
      });
      const c = cast.find(q => q.p.id === field('who').value);
      view.follow = !c;
      view.aim.x = c ? c.at.x : 0;
      view.far = c ? 4 : 9;
    }
    if (n === 'held') hold(field('held').value as PersonState['held']);
    if (n === 'light') light(field('light').value);
    speed = Number(field('pace').value);
    look = Number(field('look').value);
    if (n === 'mirror') mirror((ui.elements.namedItem('mirror') as HTMLInputElement).checked);
  };
  canvas.onpointermove = e => {
    if (e.buttons) {
      view.yaw -= e.movementX * 0.006;
      view.high = THREE.MathUtils.clamp(view.high + e.movementY * 0.01, 0.1, 5);
    }
  };
  canvas.onwheel = e => {
    view.far = THREE.MathUtils.clamp(view.far * (1 + e.deltaY * 0.001), 0.5, 20);
    view.aim.y = THREE.MathUtils.lerp(1.5, 0.9, THREE.MathUtils.smoothstep(view.far, 1, 4));
  };
  onresize = () => {
    renderer.setSize(innerWidth, innerHeight, false);
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
  };
  let then = performance.now();
  act(query.get('act') ?? 'stand');
  renderer.setAnimationLoop(() => {
    const now = performance.now();
    const dt = Math.min(0.1, (now - then) / 1000);
    then = now;
    if (playing) tick(dt);
    frame();
  });
  Object.assign(window, {
    lab: {
      THREE,
      renderer,
      scene,
      camera,
      cast,
      people,
      view,
      light,
      act,
      hold,
      mirror,
      home,
      tick,
      frame,
      room,
      set: (o: { look?: number; tilt?: number; speed?: number }) => {
        look = o.look ?? look;
        tilt = o.tilt ?? tilt;
        speed = o.speed ?? speed;
      },
      stop() {
        playing = false;
        renderer.setAnimationLoop(null);
      },
      go() {
        playing = true;
      },
    },
  });
}
start().catch(e => {
  console.error(e);
  Object.assign(window, { labError: String(e?.stack ?? e) });
});
