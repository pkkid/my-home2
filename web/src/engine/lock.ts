// The number lock on the doors of the shed, and the yellow note that says how to open it. The rules are in web/server/lock.ts. Without the service this page runs them by itself.
import * as THREE from 'three/webgpu';
import { HIDINGS, Lock, type LockTold } from '../../server/lock';
import { Around } from './around';
import { TIP } from './chess-table';
import { calm, touch, type Taker } from './controls';
import { toThree } from './coords';
import { reshape } from './flat';
import type { Opening } from './openings';
import type { Player } from './player';
import { tsl } from './tsl';
import type { Usable, World } from './world';
const { texture, uniform, uv, vec2, vec3 } = tsl;

const Y = new THREE.Vector3(0, 1, 0);
const X = new THREE.Vector3(1, 0, 0);
const TENTH = Math.PI / 5;
const FAR = 0.25;
const FOV = 34;
const LEAN = 0.6;
const q0 = new THREE.Quaternion(); // how close the eyes come to the lock, how much they see there, and how long that takes
export const LOCKED = 'Locked. The code is on a yellow note somewhere in the house';
const APART = 0.01;
const FRONT = 0.0125;
const OPEN = 0.0092;
const DIGIT = (2 * Math.PI * FRONT) / 10;
const STILL = 5; // of assets/padlock-dial-3, in meters: from wheel to wheel, their radius, half the height of the window they show in, and from number to number along the rim. STILL: a press that moved less than so many pixels is a click
interface Part {
  o: THREE.Object3D;
  at: THREE.Vector3;
  turn: THREE.Quaternion;
}

export class ShedLock implements Taker {
  /** Talks to the service. Null while there is none. */
  link: ((code: number[]) => void) | null = null;
  paused = false;
  private own = new Lock();
  private told: LockTold = this.own.told();
  private parts = new Map<string, Part>();

  private center = new THREE.Vector3();
  private out = new THREE.Vector3(1, 0, 0);
  private at: number[] = [0, 0, 0];
  private shown = [0, 0, 0];
  private wheel_ = 0;
  private on = false;
  private near = 0;
  private spring = 0;
  private leaving = 0;
  private drag: { x: number; y: number; from: number; far: number } | null = null;
  private rest = 0;
  private shut = true;
  private rolled = 0;
  /** The pointer of the mouse, in pixels of the page. */
  private cursor = new THREE.Vector2();
  private tip = document.createElement('div');
  private pointed = false;
  private camera: THREE.PerspectiveCamera | null = null;
  private frame = new Frame();
  readonly note = new Note(this);
  constructor(readonly world: World) {
    this.tip.id = 'locktip';
    this.tip.hidden = true;
    this.tip.innerHTML = TIP;
    this.tip.setAttribute('aria-hidden', 'true');
    document.body.append(this.tip);
    addEventListener(
      'wheel',
      e => {
        if (!this.on || this.paused || this.leaving || this.drag) return;
        this.rolled = Math.sign(e.deltaY) === Math.sign(this.rolled) ? this.rolled + e.deltaY : e.deltaY;
        if (Math.abs(this.rolled) < 30) return;
        this.turn(this.rolled < 0 ? -1 : 1);
        this.rolled = 0;
      },
      { passive: true },
    ); // a touchpad sends many small ones
  }
  /** Which one is being turned: 0 to 2, from the left. */
  private get wheel() {
    return this.wheel_;
  }
  private set wheel(n: number) {
    if (n === this.wheel_) return;
    this.wheel_ = n;
    if (this.on) this.world.sounds.play('click', this.center, 2.3, 0.16);
  }

  get code() {
    return this.told.code;
  }
  get place() {
    return HIDINGS[this.told.place];
  }
  get open() {
    return this.told.open;
  }
  /** Whether the doors of the shed stay shut for whoever stands in front of them. From inside they always open. */
  get bars() {
    return this.parts.size > 0 && !this.told.open && this.world.plan.zoneAt(this.world.eyes.position) !== 'shed';
  }
  hear(told: LockTold) {
    if (!told || !Array.isArray(told.code)) return;
    const was = this.told;
    this.told = told;
    if (told.open && !was.open) this.world.sounds.play('unlatch', this.center, 1.3, 2);
    if (!told.open && was.open) this.at = [0, 0, 0];
    if (told.place !== was.place || told.code.join() !== was.code.join()) this.note.fresh();
  }
  /** The service is gone: this page goes on with what it last heard. */
  lost() {
    this.link = null;
    this.own.load({ ...this.told });
  }
  /** Another code, the note somewhere else, and the lock closed, for a visitor without the service. */
  start() {
    const { mower } = this.world;
    this.own.start(!!mower?.riding || this.world.plan.zoneAt(this.world.eyes.position) === 'shed');
    this.hear(this.own.told());
  }

  build(parts: string[], find: (n: string) => THREE.Object3D, at: number[]) {
    const leaf = this.world.openings.find(o => /^shed-door-left/.test(o.cfg.id)) ?? null;
    const door = leaf?.parts[0].object;
    for (const n of parts) {
      const o = find(n);
      door?.attach(o);
      this.parts.set(n.split('/').pop()!, { o, at: o.position.clone(), turn: o.quaternion.clone() });
      o.traverse(m => {
        m.userData.lively = true;
      });
    }
    this.world.scene.add(this.frame.root);
    this.center.copy(toThree(at));
    this.center.y -= 0.056;
    const it: Usable = {
      label: () => (this.open ? 'The lock is open' : 'Turn the numbers of the lock'),
      use: () => {
        if (!this.open) this.enter();
      },
    };
    for (const { o } of this.parts.values()) this.world.useOf(o, () => (this.open ? null : it));
    reshape();
  }

  // ------------------------------------------------ at the lock

  enter() {
    const { carry } = this.world;
    if (this.on || !this.parts.size) return;
    if (carry.held) this.world.putting.aside();
    this.wheel_ = 0;
    this.on = true;
    this.leaving = this.rolled = 0;
    this.pointed = !touch;
    this.cursor.set(innerWidth / 2, innerHeight * 0.66);
  }
  leave() {
    this.on = false;
    this.leaving = 0;
    this.drag = null;
    this.rest = 0;
  }
  get busy(): ShedLock | null {
    return this.on ? this : null;
  }
  private turn(by: number) {
    this.at[this.wheel] = (this.at[this.wheel] + by + 10) % 10;
    this.world.sounds.play('click', this.center, 1.7, 0.5);
    if (this.at.join() !== this.told.code.join()) return;
    this.leaving = calm ? 0.8 : 1.3;
    if (this.link) this.link(this.at);
    else if (this.own.try(this.at)) this.hear(this.own.told());
  }
  key(code: string, down: boolean) {
    if (this.paused || code === 'Escape' || /^(Key[MT]|F\d+)$/.test(code)) return false;
    if (!down || this.leaving) return true;
    if (code === 'KeyA' || code === 'ArrowLeft') this.wheel = (this.wheel + 2) % 3;
    else if (code === 'KeyD' || code === 'ArrowRight') this.wheel = (this.wheel + 1) % 3;
    else if (code === 'KeyW' || code === 'ArrowUp') this.turn(1);
    else if (code === 'KeyS' || code === 'ArrowDown') this.turn(-1);
    else if (/^(KeyQ|KeyE|Space)$/.test(code)) this.leave();
    return true;
  }
  release() {
    this.drag = null;
    this.rest = 0;
  }
  stick(x: number, y: number) {
    if (Math.hypot(x, y) > 0.5) this.leave();
  }
  /** What is at a place on the screen: how far to the side of the middle wheel, in wheels, and how high above the middle of the window, in numbers. */
  private spot(x: number, y: number) {
    const { camera, center, out } = this;
    if (!camera) return null;
    camera.updateMatrixWorld();
    const r = new THREE.Raycaster();
    r.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), camera);
    const face = center.clone().addScaledVector(out, FRONT);
    const p = r.ray.intersectPlane(new THREE.Plane().setFromNormalAndCoplanarPoint(out, face), new THREE.Vector3());
    if (!p) return null;
    p.sub(face);
    return { side: p.dot(new THREE.Vector3().crossVectors(Y, out)) / APART, high: p.y / DIGIT };
  }
  /** Takes hold of the wheel below the pointer, or of the nearest one. */
  private grab(x: number, y: number) {
    const s = this.spot(x, y);
    if (s) this.wheel = THREE.MathUtils.clamp(Math.round(s.side), -1, 1) + 1;
    this.drag = { x, y, from: this.at[this.wheel], far: 0 };
  }
  /** The wheel follows the pointer: pulled down, the number above comes to the middle. */
  private pull(x: number, y: number) {
    const d = this.drag;
    if (!d) return;
    d.far = Math.max(d.far, Math.abs(y - d.y), Math.abs(x - d.x));
    if (d.far < STILL) return;
    const step = (DIGIT / (2 * (FAR - FRONT) * Math.tan((FOV * Math.PI) / 360))) * innerHeight;
    const by = (y - d.y) / step;
    const whole = Math.round(by);
    this.rest = by - whole;
    for (let k = 0; k < 10; k++) {
      const left = ((((d.from + whole - this.at[this.wheel] + 5) % 10) + 10) % 10) - 5;
      if (!left) return;
      this.turn(Math.sign(left));
      if (this.leaving) {
        this.release();
        return;
      }
    }
  }
  /** Lets go. Without having moved it was a click, and the number that was clicked comes to the middle. */
  private let(x: number, y: number) {
    const d = this.drag;
    this.release();
    if (!d || d.far >= STILL) return;
    const s = this.spot(x, y);
    if (s && Math.abs(s.high) > 0.5) this.turn(s.high > 0 ? 1 : -1);
  }
  /** The mouse, while the game has it. */
  slide(dx: number, dy: number) {
    if (this.paused || this.leaving) return;
    const { cursor: c } = this;
    c.set(THREE.MathUtils.clamp(c.x + dx, 2, innerWidth - 6), THREE.MathUtils.clamp(c.y + dy, 2, innerHeight - 8));
    this.pointed = true;
    if (this.drag) {
      this.pull(c.x, c.y);
      return;
    }
    const s = this.spot(c.x, c.y);
    if (s && Math.abs(s.side) < 1.6 && Math.abs(s.high) < 2.6)
      this.wheel = Math.round(THREE.MathUtils.clamp(s.side, -1, 1)) + 1;
  }
  press(down: boolean) {
    if (this.paused || this.leaving) return;
    if (down) this.grab(this.cursor.x, this.cursor.y);
    else this.let(this.cursor.x, this.cursor.y);
  }
  /** A finger, or a mouse the browser did not give away. */
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (this.paused || this.leaving) return;
    if (!touch) {
      this.cursor.set(x, y);
      this.pointed = true;
    }
    if (what === 'down') this.grab(x, y);
    else if (what === 'move') this.pull(x, y);
    else this.let(x, y);
  }
  get line() {
    const n = this.at.map((d, i) => (i === this.wheel ? `<b>[${d}]</b>` : `${d}`)).join(' ');
    return this.leaving
      ? ''
      : touch
        ? `${n}<small>Pull a wheel up or down, or tap a number</small>`
        : `<span>${n}</span><kbd>Mouse</kbd>pull a wheel<kbd>A D</kbd>which wheel<kbd>W S</kbd>turn<kbd>Q</kbd>step back`;
  }

  aim(player: Player, dt: number) {
    if (!this.on) return;
    const yaw = Math.atan2(this.out.x, this.out.z);
    const way = this.center.clone().sub(player.camera.position);
    const pitch = calm || this.near > 0.98 ? 0 : Math.atan2(way.y, Math.hypot(way.x, way.z)) * (1 - this.near);
    const k = calm ? 1 : 1 - Math.exp(-dt * 8);
    player.yaw += Math.atan2(Math.sin(yaw - player.yaw), Math.cos(yaw - player.yaw)) * k;
    player.pitch += (pitch - player.pitch) * k;
    player.halt();
  }
  look(player: Player, camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    void player;
    this.camera = camera;
    this.near = calm ? +this.on : THREE.MathUtils.clamp(this.near + (this.on ? dt : -dt) / LEAN, 0, 1);
    if (!this.near) return null;
    const k = this.near * this.near * (3 - 2 * this.near);
    camera.position.lerp(this.center.clone().addScaledVector(this.out, FAR), k);
    return THREE.MathUtils.lerp(usual, FOV, k);
  }

  tick(dt: number) {
    if (!this.parts.size) return;
    if (this.leaving && (this.leaving -= dt) <= 0) this.leave();
    const { parts, told } = this;
    const moves: Part[] = [];
    for (let i = 0; i < 3; i++) {
      const goal = this.at[i] + (i === this.wheel ? this.rest : 0);
      const d = ((((goal - this.shown[i] + 5) % 10) + 10) % 10) - 5;
      const w = parts.get(`wheel-${i + 1}`)!;
      if (Math.abs(d) < 1e-4) continue;
      this.shown[i] += Math.sign(d) * Math.min(Math.abs(d), dt * (this.drag ? 30 : 12));
      w.o.quaternion.copy(w.turn).multiply(q0.setFromAxisAngle(X, this.shown[i] * TENTH));
      moves.push(w);
    }
    const goal = told.open ? 1 : 0;
    if (this.spring !== goal || this.shut) {
      this.shut = false;
      this.spring += Math.sign(goal - this.spring) * Math.min(Math.abs(goal - this.spring), dt / 0.35);
      const s = parts.get('shackle')!;
      const b = parts.get('bolt')!;
      const k = this.spring;
      s.o.position.copy(s.at).addScaledVector(Y, 0.013 * Math.min(1, k * 2));
      s.o.quaternion.copy(s.turn).multiply(q0.setFromAxisAngle(Y, 1.5 * Math.max(0, k * 2 - 1)));
      b.o.position.copy(b.at).addScaledVector(X, -0.05 * k);
      moves.push(s, b);
    }
    for (const p of moves) p.o.updateMatrixWorld(true);
    this.note.tick(dt);
    const ready = this.on && !this.leaving && this.near > 0.6;
    this.frame.tick(dt, ready, this.center, this.out, this.wheel, this.world.putting.outline.light.value, !!this.drag);
    const hide = !ready || touch || !this.pointed;
    if (this.tip.hidden !== hide) this.tip.hidden = hide;
    if (!hide) this.tip.style.transform = `translate(${this.cursor.x}px, ${this.cursor.y}px)`;
  }
}

/** Shows which wheel is being turned: a bright frame around it with an arrow above and below, and a shade over the other two. */
class Frame {
  readonly root = new THREE.Group();
  private light: any = uniform(1);
  private shown: any = uniform(0);
  private strong: any = uniform(0);
  private at = 0;
  private shades: THREE.Mesh[] = [];
  constructor() {
    const W = 0.005;
    const H = OPEN + 0.0004;
    const T = 0.0011;
    const flat = (g: THREE.BufferGeometry, color: any, opacity: any, far: number) => {
      const m: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
      m.colorNode = color;
      m.opacityNode = opacity.mul(this.shown);
      m.fog = false;
      m.name = 'lock-frame';
      const o = new THREE.Mesh(g, m);
      o.position.z = far;
      o.renderOrder = 5;
      o.userData.lively = true;
      this.root.add(o);
      return o;
    };
    const box = (w: number, h: number, r: number, s: THREE.Path) => {
      s.moveTo(-w + r, -h)
        .lineTo(w - r, -h)
        .quadraticCurveTo(w, -h, w, -h + r)
        .lineTo(w, h - r)
        .quadraticCurveTo(w, h, w - r, h)
        .lineTo(-w + r, h)
        .quadraticCurveTo(-w, h, -w, h - r)
        .lineTo(-w, -h + r)
        .quadraticCurveTo(-w, -h, -w + r, -h);
      return s;
    };
    const ring = box(W + T, H + T, 0.0022, new THREE.Shape()) as THREE.Shape;
    ring.holes.push(box(W, H, 0.0013, new THREE.Path()));
    const arrow = (k: number) =>
      new THREE.Shape(
        [
          [-0.0034, H + 0.003],
          [0.0034, H + 0.003],
          [0, H + 0.0066],
        ].map(([x, y]) => new THREE.Vector2(x * k, y * k)),
      );
    const warm = vec3(1, 0.56, 0.06).mul(this.light).mul(this.strong.mul(0.5).add(1.1));
    flat(new THREE.ShapeGeometry([ring, arrow(1), arrow(-1)]), warm, tsl.float(1), 0.0006);
    this.shades = [0, 1, 2].map(() => {
      const o = flat(new THREE.PlaneGeometry(APART * 0.98, 2 * OPEN), vec3(0, 0, 0), tsl.float(0.5), 0.0003);
      o.renderOrder = 4;
      return o;
    });
    this.root.visible = false;
    this.root.name = 'lock-frame';
  }
  tick(
    dt: number,
    on: boolean,
    center: THREE.Vector3,
    out: THREE.Vector3,
    wheel: number,
    light: number,
    held: boolean,
  ) {
    this.shown.value = calm ? +on : THREE.MathUtils.damp(this.shown.value, +on, 12, dt);
    this.strong.value = THREE.MathUtils.damp(this.strong.value, +held, 14, dt);
    if (this.root.visible !== this.shown.value > 0.01) this.root.visible = this.shown.value > 0.01;
    if (!this.root.visible) return;
    this.light.value = light;
    this.at = calm ? wheel : THREE.MathUtils.damp(this.at, wheel, 22, dt);
    const side = new THREE.Vector3().crossVectors(Y, out);
    this.root.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(side, Y, out));
    this.root.position
      .copy(center)
      .addScaledVector(out, FRONT)
      .addScaledVector(side, (this.at - 1) * APART);
    this.shades.forEach((o, i) => {
      o.position.x = (i - this.at) * APART;
      o.visible = i !== wheel;
    });
    this.root.updateMatrixWorld(true);
  }
}

/** Lays a picture once over the sheet, seen from above. The packed house has no texture coordinates for materials without pictures. */
function spread(g: THREE.BufferGeometry) {
  g.computeBoundingBox();
  const { min, max } = g.boundingBox!;
  const p = g.attributes.position;
  const at = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    at[i * 2] = (p.getX(i) - min.x) / (max.x - min.x);
    at[i * 2 + 1] = (p.getZ(i) - min.z) / (max.z - min.z);
  }
  g.setAttribute('uv', new THREE.BufferAttribute(at, 2));
}

/** The note itself. It lies in one of eight places, and comes close to be read. */
class Note {
  private root = new THREE.Group();
  private mesh: THREE.Mesh | null = null;
  private light: Around | null = null;
  private picture: THREE.CanvasTexture;
  private g: CanvasRenderingContext2D;
  private glow: any = uniform(0);
  private k = 0;
  private reading = false;
  private from = new THREE.Vector3();
  private home = { p: new THREE.Vector3(), q: new THREE.Quaternion() };
  private drawer: Opening | null = null;
  private stale = true;
  private drawn = '';
  constructor(private lock: ShedLock) {
    const c = document.createElement('canvas');
    c.width = c.height = 256;
    this.g = c.getContext('2d')!;
    this.picture = new THREE.CanvasTexture(c);
    this.picture.colorSpace = THREE.SRGBColorSpace;
    this.picture.anisotropy = 8;
    this.root.name = 'shed-note';
  }
  fresh() {
    this.stale = true;
    this.reading = false;
  }
  get open() {
    return this.reading;
  }
  async build(o: THREE.Object3D) {
    const { world } = this.lock;
    const mesh = (o as THREE.Mesh).isMesh ? (o as THREE.Mesh) : (o.children[0] as THREE.Mesh);
    o.updateWorldMatrix(true, false);
    this.root.position.setFromMatrixPosition(o.matrixWorld);
    world.scene.add(this.root);
    this.root.attach(o);
    o.position.set(0, 0, 0);
    o.quaternion.identity();
    this.mesh = mesh;
    spread(mesh.geometry);
    mesh.userData.lively = true;
    mesh.castShadow = false;
    mesh.frustumCulled = false;
    const spot = world.plan.outside;
    this.light = new Around(spot);
    const m: any = await world.materials.get('paper-sticky-yellow', {
      atlas: null,
      room: this.light,
      own: mesh.uuid,
    } as any);
    const ink = texture(this.picture, vec2(uv().x, uv().y.oneMinus())).rgb;
    m.colorNode = ink;
    m.emissiveNode = ink.mul(this.glow);
    mesh.material = m;
    const proxy = new THREE.Mesh(
      new THREE.BoxGeometry(0.1, 0.03, 0.1).translate(0, 0.008, 0),
      new THREE.MeshBasicMaterial(),
    );
    proxy.layers.disableAll();
    proxy.name = 'shed-note-aim';
    this.root.add(proxy);
    world.aimAt(proxy, () =>
      this.reading || this.k > 0 || !this.shows
        ? null
        : { label: () => 'Read the note', use: () => this.read(), reach: 2.2 },
    );
    this.stale = true;
    reshape();
  }
  private get shows() {
    return !this.drawer || this.drawer.t > 0.15;
  }
  private read() {
    this.reading = true;
    this.from.copy(this.lock.world.eyes.position);
    this.lock.world.sounds.play('rug', this.home.p, 1.5, 1.4);
  }
  shut() {
    this.reading = false;
  }
  private write() {
    const { g } = this;
    const text = this.lock.code.join(' ');
    if (this.drawn === text) return;
    const font = '"Suburbia Hand", cursive';
    void document.fonts.load(`80px ${font}`).then(() => {
      this.drawn = text;
      g.fillStyle = '#f2dc55';
      g.fillRect(0, 0, 256, 256);
      const s = g.createLinearGradient(0, 0, 0, 60);
      s.addColorStop(0, 'rgb(150 120 20 / 16%)');
      s.addColorStop(1, 'rgb(150 120 20 / 0%)');
      g.fillStyle = s;
      g.fillRect(0, 0, 256, 60);
      g.fillStyle = '#26334f';
      g.textAlign = 'center';
      g.save();
      g.translate(128, 0);
      g.rotate(-0.045);
      g.font = `74px ${font}`;
      g.fillText('Shed', -4, 108);
      g.font = `92px ${font}`;
      g.fillText(text, 2, 200);
      g.restore();
      this.picture.needsUpdate = true;
    });
  }
  private place() {
    const h = this.lock.place;
    if (!h) return;
    const { world } = this.lock;
    this.drawer = h.drawer ? (world.openings.find(o => o.cfg.id.startsWith(h.drawer!)) ?? null) : null;
    if (h.drawer && !this.drawer) return;
    this.stale = false;
    this.write();
    this.home.p.copy(toThree(h.at));
    this.home.q.setFromAxisAngle(Y, THREE.MathUtils.degToRad(h.turn));
    const zone = world.plan.zoneAt(this.home.p.clone().setY(this.home.p.y + 0.3)) || 'outside';
    if (this.mesh) {
      world.view.include(zone in world.cfg.zones ? zone : 'outside', this.mesh);
      if (this.mesh.userData.spot) this.mesh.userData.spot.pad = 0.05;
    }
    this.zone = zone;
  }
  private zone = '';
  tick(dt: number) {
    if (!this.mesh || !this.light) return;
    if (this.stale) this.place();
    if (this.stale) return;
    const { world } = this.lock;
    const eye = world.eyes;
    if (this.reading && eye.position.distanceTo(this.from) > 0.35) this.reading = false;
    this.k = THREE.MathUtils.clamp(this.k + (this.reading ? dt : -dt) / (calm ? 0.01 : 0.45), 0, 1);
    const s = this.k * this.k * (3 - 2 * this.k);
    const home = this.home.p.clone();
    const { drawer } = this;
    if (drawer) {
      const p = drawer.parts[0];
      home.addScaledVector(
        p.axis.clone().applyQuaternion(p.object.getWorldQuaternion(new THREE.Quaternion())),
        p.travel * drawer.open,
      );
    }
    const far = home.distanceTo(eye.position);
    this.root.visible = (this.shows || this.k > 0) && far < 14;
    if (!this.root.visible) return;
    const at = new THREE.Vector3(0, -0.005, -0.21).applyQuaternion(eye.quaternion).add(eye.position);
    const face = eye.quaternion.clone().multiply(q0.setFromAxisAngle(X, Math.PI / 2));
    this.root.position.lerpVectors(home, at, s);
    this.root.quaternion.slerpQuaternions(this.home.q, face, s);
    this.root.updateMatrixWorld(true);
    this.glow.value = 0.42 * s * world.putting.outline.light.value;
    const room = world.plan.roomAt(this.root.position) ?? world.plan.outside;
    this.light.follow(room, this.root.position, dt);
    const spot = this.mesh.userData.spot;
    if (spot) spot.zones = this.k > 0 ? [world.plan.zoneAt(eye.position) || 'outside', this.zone] : [this.zone];
  }
}
