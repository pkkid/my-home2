// Writing with chalk: on the board of the foyer organizer, and on the slate of the dart cabinet while nobody plays there. The eyes go close, and the mouse or a finger moves the chalk.
// Only the visitor who writes sees it. Nothing is sent: the strokes stay in this browser, for as long as the house stays as it was left (web/server/left.ts).
import * as THREE from 'three/webgpu';
import { STAY } from '../../server/left';
import { NEAR_LAYER } from './camera-layers';
import type { Contest } from './contest';
import { calm, touch as fingers } from './controls';
import { surfacePoint, toHouse } from './coords';
import { reshape } from './flat';
import type { Room } from './materials';
import type { Player } from './player';
import { touch } from './still';
import { tsl } from './tsl';
import type { Usable, World } from './world';

const FAR = 0.5;
const REACH = 1.9;
const WALKS = /^Key[WASD]$/;
const UNIT = 5000;
const FELT = 3; // how far the eyes are from the board, from where it can be used, and how many steps of a stroke fit into a meter
const THICK = 0.0032;
const WIPE = 0.034;
const MOST = 9000; // the width of a line and of the eraser in meters, and how many points fit on a board
const COLORS = [
  [0.86, 0.86, 0.83],
  [0.84, 0.66, 0.16],
  [0.27, 0.52, 0.8],
];
const NAMES = ['white', 'yellow', 'blue'];
const IN = [
  [1, 0, 0],
  [0, 1, 0],
  [0, 0, 1],
  [0, 0, 0],
]; // the picture says how much of each chalk is where

/** ink: which chalk, or FELT for the eraser. p: x and y, one after the other, from the upper left. */
interface Line {
  ink: number;
  p: number[];
}
export interface BoardPlace {
  id: string;
  say: string;
  wide: number;
  high: number;
  /** Where it hangs, from the middle, facing out. */
  at: THREE.Vector3;
  turn: THREE.Quaternion;
  room: Room;
  scale: number;
  /** For a board on a door: whether it can be seen now, and what else can be done with the door. */
  open?: () => boolean;
  also?: (at: THREE.Vector3) => Usable | null;
  /** A game that writes its score here. */
  score?: { shown: () => boolean; contest: Contest };
}

/** Noise that stays with the board, because chalk only catches its high spots. share: how much of it is covered. */
const grain = (g: CanvasRenderingContext2D, [r, b, l]: number[], share: number, most: number) => {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const q = c.getContext('2d')!;
  const d = q.createImageData(256, 256);
  const rough = Float32Array.from({ length: 65536 }, () => Math.random());
  for (let i = 0; i < 65536; i++) {
    const x = i & 255;
    const y = i >> 8;
    const v =
      rough[i] * 0.4 +
      rough[(y << 8) | ((x + 1) & 255)] * 0.22 +
      rough[(((y + 1) & 255) << 8) | x] * 0.22 +
      rough[((y >> 2) << 10) | ((x >> 2) << 2)] * 0.16;
    d.data.set(
      [r * 255, b * 255, l * 255, v < 0.24 + share * 0.5 ? most * 255 * (0.75 + 0.25 * rough[65535 - i]) : 0],
      i * 4,
    );
  }
  q.putImageData(d, 0, 0);
  return g.createPattern(c, 'repeat')!;
};

class Board {
  readonly mesh: THREE.Mesh;
  lines: Line[] = [];
  points = 0;
  private g: CanvasRenderingContext2D;
  private picture: THREE.CanvasTexture;
  private inks: { core: CanvasPattern; dust: CanvasPattern }[] = [];
  constructor(readonly place: BoardPlace) {
    const { wide, high, scale, room } = place;
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(wide * scale);
    canvas.height = Math.round(high * scale);
    this.g = canvas.getContext('2d', { willReadFrequently: true })!; // by the processor, as in chalk.ts
    this.picture = new THREE.CanvasTexture(canvas);
    this.picture.colorSpace = THREE.NoColorSpace;
    this.picture.anisotropy = 8;
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
    m.name = 'chalk-drawing';
    m.toneMapped = false;
    const t = tsl.texture(this.picture);
    const all = t.r.add(t.g).add(t.b);
    const of = (k: number) => tsl.vec3(...(COLORS[k] as [number, number, number]));
    m.colorNode = room.volume
      .irradiance(toHouse(surfacePoint), toHouse(tsl.normalWorldGeometry))
      .div(Math.PI)
      .mul(of(0).mul(t.r).add(of(1).mul(t.g)).add(of(2).mul(t.b)).div(all.max(0.01)));
    m.opacityNode = all.min(1);
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), m);
    this.mesh.name = `${place.id}-drawing`;
    this.mesh.position.copy(place.at);
    this.mesh.quaternion.copy(place.turn);
    this.mesh.renderOrder = 1;
    this.mesh.visible = false;
    this.load();
  }
  private get key() {
    return `chalk:${this.place.id}`;
  }
  private load() {
    try {
      const s = JSON.parse(localStorage.getItem(this.key) ?? 'null');
      if (!s || !(Date.now() - s.at < STAY)) {
        localStorage.removeItem(this.key);
        return;
      }
      for (const [ink, ...p] of s.lines as number[][])
        if (IN[ink] && p.length > 1 && p.every(Number.isFinite) && this.points < MOST) {
          this.lines.push({ ink, p });
          this.points += p.length / 2;
        }
    } catch {
      this.lines = [];
      this.points = 0;
    }
    if (this.lines.length) {
      this.black();
      for (const l of this.lines) this.draw(l, 0, true);
      this.show();
    }
  }
  /** Also says that somebody was here just now. */
  save() {
    try {
      if (this.lines.length)
        localStorage.setItem(this.key, JSON.stringify({ at: Date.now(), lines: this.lines.map(l => [l.ink, ...l.p]) }));
      else localStorage.removeItem(this.key);
    } catch {
      /* a private window */
    }
  }
  private black() {
    const { g } = this;
    g.fillStyle = '#000';
    g.fillRect(0, 0, g.canvas.width, g.canvas.height);
  }
  private show() {
    this.mesh.visible = this.lines.length > 0;
    this.picture.needsUpdate = true;
    touch(this.mesh.material as THREE.Material);
  }
  wipe() {
    if (!this.lines.length) return;
    this.lines = [];
    this.points = 0;
    this.black();
    this.show();
    this.save();
  }

  begin(ink: number, x: number, y: number) {
    if (!this.lines.length) this.black();
    this.lines.push({ ink, p: [] });
    this.go(x, y);
  }
  /** Goes on with the last line. Returns whether there was room for it. */
  go(x: number, y: number) {
    const l = this.lines.at(-1)!;
    const { p } = l;
    const n = p.length;
    const a = Math.round(x * UNIT);
    const b = Math.round(y * UNIT);
    const least = l.ink === FELT ? 14 : 3;
    if (n && Math.hypot(a - p[n - 2], b - p[n - 1]) < least) return true;
    if (this.points >= MOST) return false;
    p.push(a, b);
    this.points++;
    this.draw(l, p.length / 2 - 1, false);
    this.show();
    return true;
  }
  end() {
    const l = this.lines.at(-1);
    if (!l) return;
    this.draw(l, l.p.length / 2, true);
    this.show();
    this.save();
  }

  /** Draws a line from this point on, in soft curves through the middle between two points. done: up to its end. */
  private draw({ ink, p }: Line, from: number, done: boolean) {
    const { g } = this;
    const k = this.place.scale / UNIT;
    const n = p.length / 2;
    const at = (i: number) => [p[i * 2] * k, p[i * 2 + 1] * k];
    const mid = (i: number) => {
      const a = at(i - 1);
      const b = at(i);
      return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    };
    if (!n) return;
    this.inks[ink] ??=
      ink === FELT
        ? { core: grain(g, IN[FELT], 1, 0.93), dust: grain(g, IN[FELT], 0.35, 0.5) }
        : { core: grain(g, IN[ink], 0.62, 1), dust: grain(g, IN[ink], 0.1, 0.42) };
    g.beginPath();
    if (!from) {
      const a = at(0);
      g.moveTo(a[0], a[1]);
      g.lineTo(a[0] + 0.01, a[1]);
      if (n > 1) {
        const m = mid(1);
        g.lineTo(m[0], m[1]);
      }
    }
    for (let i = Math.max(1, from); i < n; i++) {
      const a = i > 1 ? mid(i - 1) : at(0);
      const c = at(i - 1);
      const b = mid(i);
      g.moveTo(a[0], a[1]);
      g.quadraticCurveTo(c[0], c[1], b[0], b[1]);
    }
    if (done && n > 1) {
      const a = mid(n - 1);
      const b = at(n - 1);
      g.moveTo(a[0], a[1]);
      g.lineTo(b[0], b[1]);
    }
    g.lineCap = g.lineJoin = 'round';
    const wide = (ink === FELT ? WIPE : THICK) * this.place.scale;
    g.strokeStyle = this.inks[ink].dust;
    g.lineWidth = wide * (ink === FELT ? 1.15 : 1.9);
    g.stroke();
    g.strokeStyle = this.inks[ink].core;
    g.lineWidth = wide;
    g.stroke();
  }
}

export class Boards {
  /** The visitor writes, and the keys and the mouse belong to the board. */
  busy = false;
  paused = false;
  readonly all: Board[] = [];
  private on: Board | null = null;
  private near = 0;
  private cursor = new THREE.Vector2();
  private down = false;
  private ink = 0;
  private chalk = 0;
  private full = false;
  private wrote = false;
  private still = 0;
  private quick = 0;
  private stamp = 0;
  private camera: THREE.PerspectiveCamera | null = null;
  private spot = new THREE.Vector3();
  private piece: THREE.Group | null = null;
  private felt: THREE.Group | null = null;
  private hand: THREE.Group | null = null;
  private color: THREE.MeshBasicNodeMaterial | null = null;
  private lift = 1;
  private bar = document.createElement('div');
  private drawn = '';

  constructor(private world: World) {
    this.bar.id = 'chalks';
    this.bar.hidden = true;
    document.body.append(this.bar);
    addEventListener('pagehide', () => {
      for (const b of this.all) if (b.lines.length) b.save();
    });
  }
  /** A new board. Returns what is written there, to hang it into the house. */
  add(place: BoardPlace) {
    const b = new Board(place);
    this.all.push(b);
    if (this.all.length === 1)
      this.world.home.told.push(() => {
        this.leave();
        for (const b of this.all) b.wipe();
      });
    this.world.offers.push((_, at) => this.offer(b, at));
    return b.mesh;
  }

  private offer(b: Board, at: THREE.Vector3): Usable | null {
    const { world } = this;
    const { place: p, mesh } = b;
    if (this.busy || world.seated() || world.ladder?.mine || (p.open && !p.open())) return null;
    const q = mesh.worldToLocal(at.clone());
    if (
      Math.abs(q.x) > p.wide / 2 ||
      Math.abs(q.y) > p.high / 2 ||
      Math.abs(q.z) > 0.03 ||
      mesh.worldToLocal(world.eyes.position.clone()).z < 0.1
    )
      return null;
    if (p.score && !p.score.contest.idle) return null;
    const shown = p.score?.shown();
    return {
      label: () => (shown ? 'Wipe the slate and write' : `Write on the ${p.say}`),
      use: () => this.open(b),
      reach: REACH,
      also: () => {
        const u = p.also?.(at);
        return u ? { label: u.label(), use: u.use } : null;
      },
    };
  }

  open(b: Board) {
    if (this.busy) return;
    const { world } = this;
    if (world.carry.held) world.putting.aside();
    b.place.score?.contest.wipe();
    this.on = b;
    this.busy = true;
    this.near = 0;
    this.cursor.set(b.place.wide * 0.12, -b.place.high * 0.08);
    this.lift = 1;
    this.full = this.wrote = false;
    this.ink = this.chalk;
    if (!this.hand) this.make();
    this.tools();
  }
  leave() {
    if (!this.busy) return;
    this.release();
    this.busy = false;
  }

  // ---------------------------------------------- the hand

  /** Thumb and two fingers, as they hold a dart, with a piece of chalk or the eraser between them. */
  private make() {
    const { world } = this;
    const room = world.carry.light!;
    const lit = (color: THREE.Color) => {
      const m = new THREE.MeshBasicNodeMaterial();
      m.toneMapped = false;
      m.name = 'chalk-held';
      const c = tsl.own(color);
      m.colorNode = room.volume
        .irradiance(toHouse(surfacePoint), toHouse(tsl.normalWorldGeometry))
        .div(Math.PI)
        .mul(c as any);
      (m as any).tint = c;
      return m;
    };
    const group = (...all: [THREE.BufferGeometry, THREE.Material][]) => {
      const g = new THREE.Group();
      for (const [q, m] of all) {
        const o = new THREE.Mesh(q, m);
        o.layers.set(NEAR_LAYER);
        o.frustumCulled = false;
        o.userData.lively = true;
        g.add(o);
      }
      return g;
    };
    const along = (q: THREE.BufferGeometry, z: number) => q.rotateX(Math.PI / 2).translate(0, 0, z);
    this.color = lit(new THREE.Color());
    this.piece = group([
      along(
        new THREE.LatheGeometry(
          [
            [0, 0],
            [0.0022, 0],
            [0.0036, 0.0016],
            [0.004, 0.004],
            [0.004, 0.0785],
            [0.0034, 0.08],
            [0, 0.08],
          ].map(([x, y]) => new THREE.Vector2(x, y)),
          20,
        ),
        0,
      ),
      this.color,
    ]);
    this.felt = group(
      [new THREE.BoxGeometry(0.062, 0.03, 0.012).translate(0, 0, 0.006), lit(new THREE.Color(0.035, 0.035, 0.038))],
      [new THREE.BoxGeometry(0.064, 0.032, 0.007).translate(0, 0, 0.0155), lit(new THREE.Color(0.17, 0.085, 0.04))],
      [along(new THREE.CylinderGeometry(0.0045, 0.0055, 0.046, 18), 0.042), lit(new THREE.Color(0.17, 0.085, 0.04))],
    );
    const fist = world.carry.copy('dart');
    fist.position.z = -0.006;
    fist.traverse(o => {
      o.userData.lively = true;
      o.frustumCulled = false;
    });
    this.hand = new THREE.Group();
    this.hand.name = 'chalk-hand';
    this.hand.visible = false;
    this.hand.add(fist, this.piece, this.felt);
    world.scene.add(this.hand);
    world.arms.watch(this.hand);
    reshape();
  }
  private tools() {
    if (!this.piece) return;
    const felt = this.ink === FELT;
    this.piece.visible = !felt;
    this.felt!.visible = felt;
    if (!felt) (this.color as any).tint.value.setRGB(...(COLORS[this.ink] as [number, number, number]));
  }
  private place(dt: number) {
    const { hand, on, world } = this;
    if (!hand) return;
    hand.visible = !!on && this.busy && this.near > 0.6 && (!fingers || this.down);
    if (!hand.visible || !on) return;
    this.lift += ((this.down ? 0 : 1) - this.lift) * (1 - Math.exp(-dt * 26));
    const { mesh } = on;
    mesh.updateWorldMatrix(true, false);
    hand.position
      .set(this.cursor.x, this.cursor.y, 0.0004 + this.lift * 0.007 + (1 - this.near) * 0.12)
      .applyMatrix4(mesh.matrixWorld);
    mesh.getWorldQuaternion(hand.quaternion);
    const lean = new THREE.Quaternion().setFromEuler(
      new THREE.Euler(0.42 + this.cursor.y * 0.6, 0.45 + this.cursor.x * 0.9, 0, 'YXZ'),
    );
    hand.quaternion.multiply(lean);
    this.felt!.quaternion.copy(lean).invert();
    hand.updateMatrixWorld(true);
    world.carry.glow(hand.position, dt);
  }

  // ---------------------------------------------- keys, mouse, and fingers

  key(code: string, down: boolean, again = false) {
    if (!down) return true;
    if (/^(Escape|Key[MTRH]|F\d+|Shift.+|Alt.+|Control.+|Meta.+)$/.test(code)) return false;
    if (WALKS.test(code)) {
      this.leave();
      return false;
    }
    if (again) return true;
    if (/^Key[QEG]$/.test(code)) this.leave();
    else if (code === 'KeyF' || code === 'MouseRight') this.swap();
    else if (code === 'KeyC') this.next();
    else if (code === 'KeyX' || code === 'Delete') this.clean();
    return true;
  }
  private swap() {
    this.release();
    this.ink = this.ink === FELT ? this.chalk : FELT;
    this.tools();
  }
  private next() {
    this.release();
    this.ink = this.chalk = this.ink === FELT ? this.chalk : (this.chalk + 1) % COLORS.length;
    this.tools();
  }
  private clean() {
    this.release();
    if (!this.on?.lines.length) return;
    this.on.wipe();
    this.full = false;
    this.world.sounds.play('chalk', this.on.mesh.getWorldPosition(new THREE.Vector3()), 0.34, 0.8);
  }
  release() {
    if (!this.down) return;
    this.down = false;
    this.on!.end();
    this.hush();
  }
  private hush() {
    this.world.sounds.hold('chalk', 'chalk', null, false);
  }
  slide(dx: number, dy: number) {
    if (!this.on || this.near < 0.6) return;
    const k = this.scale / innerHeight;
    this.move(this.cursor.x + dx * k, this.cursor.y - dy * k);
  }
  press(down: boolean) {
    if (!down) {
      this.release();
      return;
    }
    if (this.down || !this.on || this.near < 0.6) return;
    const { x, y } = this.cursor;
    const { wide, high } = this.on.place;
    this.down = this.wrote = true;
    this.full = false;
    this.on.begin(this.ink, x + wide / 2, high / 2 - y);
    this.quick = 0;
    this.world.sounds.play('click', this.at, this.ink === FELT ? 0.6 : 1.7, 0.16);
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (what === 'up') {
      this.release();
      return;
    }
    if (!this.camera || !this.on || (!fingers && what === 'move')) return;
    const r = new THREE.Raycaster();
    r.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), this.camera);
    const { mesh, place: p } = this.on;
    const ray = r.ray.applyMatrix4(mesh.matrixWorld.clone().invert());
    const t = -ray.origin.z / ray.direction.z;
    const q = ray.at(t, new THREE.Vector3());
    if (what === 'down' && (Math.abs(q.x) > p.wide / 2 + 0.01 || Math.abs(q.y) > p.high / 2 + 0.01)) return;
    this.move(q.x, q.y);
    if (what === 'down') this.press(true);
  }
  stick() {
    /* nobody walks meanwhile */
  }
  private get at() {
    return this.on!.mesh.localToWorld(new THREE.Vector3(this.cursor.x, this.cursor.y, 0));
  }
  private get scale() {
    return 2 * FAR * Math.tan(THREE.MathUtils.degToRad(this.fov) / 2);
  }
  private move(x: number, y: number) {
    const { wide, high } = this.on!.place;
    const m = 0.002;
    const a = THREE.MathUtils.clamp(x, m - wide / 2, wide / 2 - m);
    const b = THREE.MathUtils.clamp(y, m - high / 2, high / 2 - m);
    this.quick += Math.hypot(a - this.cursor.x, b - this.cursor.y);
    this.cursor.set(a, b);
    if (this.down && !this.on!.go(a + wide / 2, high / 2 - b)) {
      this.release();
      this.full = true;
    }
  }

  // ---------------------------------------------- what the page says

  private get actions(): [string, string, () => void][] {
    const felt = this.ink === FELT;
    const all: [string, string, () => void][] = [['F', felt ? 'Take the chalk' : 'Take the eraser', () => this.swap()]];
    if (!felt) all.push(['C', `Take the ${NAMES[(this.chalk + 1) % COLORS.length]} chalk`, () => this.next()]);
    if (this.on?.lines.length) all.push(['X', 'Wipe it clean', () => this.clean()]);
    all.push(['Q', 'Step back', () => this.leave()]);
    return all;
  }
  get line() {
    const say = this.full
      ? 'The board is full'
      : this.wrote
        ? ''
        : fingers
          ? 'Draw with a finger'
          : 'Hold the mouse button to write';
    return `${say ? `<span>${say}</span>` : ''}${fingers ? '' : this.actions.map(([k, what]) => `<kbd>${k}</kbd>${what}`).join('')}`;
  }
  private buttons() {
    document.body.classList.toggle('chalking', this.busy);
    if (!fingers) return;
    const acts = this.busy ? this.actions : [];
    const key = acts.map(a => a[1]).join();
    if (key === this.drawn) return;
    this.drawn = key;
    this.bar.hidden = !acts.length;
    this.bar.replaceChildren(
      ...acts.map(([, what], i) => {
        const b = document.createElement('button');
        b.textContent = what;
        b.onpointerdown = e => {
          e.preventDefault();
          if (!this.paused) this.actions[i]?.[2]();
        };
        return b;
      }),
    );
  }

  // ---------------------------------------------- every frame

  /** The head turns to the board, so that the visitor looks at it afterwards. */
  aim(player: Player, dt: number) {
    if (!this.busy) return;
    if (player.jumping || player.seated) {
      this.leave();
      return;
    }
    const p = player.camera.position;
    if (!this.near) this.spot.copy(p);
    const c = this.on!.mesh.getWorldPosition(new THREE.Vector3());
    const x = c.x - this.spot.x;
    const z = c.z - this.spot.z;
    if (Math.hypot(x, z) < 0.05) return;
    const k = calm ? 1 : 1 - Math.exp(-dt * 6);
    const yaw = Math.atan2(-x, -z);
    const pitch = Math.atan2(c.y - this.spot.y, Math.hypot(x, z));
    player.yaw += Math.atan2(Math.sin(yaw - player.yaw), Math.cos(yaw - player.yaw)) * k;
    player.pitch += (pitch - player.pitch) * k;
    player.tip = 0;
  }
  private get fov() {
    const { wide, high } = this.on!.place;
    const aspect = this.camera?.aspect ?? 1.7;
    return THREE.MathUtils.radToDeg(2 * Math.atan(Math.max(high * 0.66, (wide * 0.6) / aspect) / FAR));
  }
  /** Moves the eyes to the board. After the player moved. */
  look(camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    this.camera = camera;
    this.spot.copy(camera.position);
    if (!this.on) return null;
    this.near = calm ? +this.busy : THREE.MathUtils.clamp(this.near + (this.busy ? dt : -dt) / 0.7, 0, 1);
    if (!this.near && !this.busy) {
      this.on = null;
      return null;
    }
    const { mesh } = this.on;
    const k = this.near * this.near * (3 - 2 * this.near);
    mesh.updateWorldMatrix(true, false);
    camera.position.lerp(mesh.localToWorld(new THREE.Vector3(0, 0, FAR)), k);
    camera.quaternion.slerp(mesh.getWorldQuaternion(new THREE.Quaternion()), k);
    return THREE.MathUtils.lerp(usual, this.fov, k);
  }
  tick(dt: number) {
    const { on, world } = this;
    for (const b of this.all)
      if (b.place.score?.shown() && b.lines.length) {
        if (on === b) this.leave();
        b.wipe();
      }
    if (this.busy && ((on!.place.open && !on!.place.open()) || (on!.place.score && !on!.place.score.contest.idle)))
      this.leave();
    if (this.down) {
      const v = this.quick / Math.max(dt, 1e-3);
      this.still += ((v > 0.004 ? Math.min(1, 0.25 + v * 1.8) : 0) - this.still) * (1 - Math.exp(-dt * 22));
      world.sounds.hold('chalk', 'chalk', this.at, true);
      world.sounds.tune(
        'chalk',
        this.at,
        (this.ink === FELT ? 0.34 : 0.9) + Math.min(0.35, v * 0.5),
        this.still * (this.ink === FELT ? 0.6 : 1),
        0.03,
      );
    } else this.still = 0;
    this.quick = 0;
    if ((this.stamp += dt) > 60) {
      this.stamp = 0;
      for (const b of this.all) if (b.lines.length) b.save();
    }
    this.place(dt);
    this.buttons();
  }
}
