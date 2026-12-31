// The computers on the desks. Whoever sits in front of one can switch it on: the view moves close to the monitor, and the keys, the mouse, and
// fingers belong to the PC until they leave it. What it shows (src/pc) is loaded only then and drawn into a picture on the glass of the real monitor.
import * as THREE from 'three/webgpu';
import { calm, touch } from './controls';
import type { Player } from './player';
import type { Shared } from './cooking';
import type { World } from './world';
import type { Desktop } from '../pc/desktop';
import { tsl } from './tsl';
import { SIDE, undevelop } from './undevelop';
const { own, texture, texture3D, uniform, uv, vec3 } = tsl;

/** item: the monitor. seat: whoever sits here can use it. games: what is on it, see src/pc/games.ts. */
interface DeskConfig {
  id: string;
  chunk: string;
  item: string;
  seat: string;
  games: string[];
}
const DESKS: DeskConfig[] = [
  {
    id: 'family-room',
    chunk: 'family-room',
    item: 'family-monitor',
    seat: 'family-office-chair#0',
    games: ['solitaire', 'snake'],
  },
  { id: 'office', chunk: 'office', item: 'office-monitor', seat: 'office-chair-front#0', games: ['mowing', 'gnomes'] },
  {
    id: 'bedroom-a',
    chunk: 'bedroom-a',
    item: 'bedroom-a-monitor',
    seat: 'bedroom-a-gaming-chair#0',
    games: ['minefield', 'epoch'],
  },
  {
    id: 'bedroom-b',
    chunk: 'bedroom-b',
    item: 'bedroom-b-monitor',
    seat: 'bedroom-b-gaming-chair#0',
    games: ['orbital', 'snack', 'laps'],
  },
];
const GLASS = /^screen-black/;
const NEAR = 0.5;
const LIFT = 0.0012; // what a dark screen is made of, how far from the middle of its monitor it can be, and how far in front of it the picture lies, in meters
const HIGH = 570;
const FOV = 48; // about how many pixels a screen is high, and the view from top to bottom while somebody uses it, in degrees
const WALKS = /^Key[WASD]$/;

/** The same for all: how bright white is, so that a screen looks the same by day and by night, and which light gives which color once the picture is developed. */
const white: any = uniform(new THREE.Vector3(1, 1, 1));
let table: ArrayBuffer | null = null;
let range = [0, 1];
const colors: any = new THREE.Data3DTexture(new Uint16Array(SIDE ** 3 * 4) as any, SIDE, SIDE, SIDE);
colors.format = THREE.RGBAFormat;
colors.type = THREE.HalfFloatType;
colors.minFilter = colors.magFilter = THREE.LinearFilter;
colors.unpackAlignment = 1;
colors.needsUpdate = true;
/** lut: the picture table (output.ts). It is turned around when the first PC is switched on. */
export function develop(lut: ArrayBuffer) {
  table = lut;
  const head = new Float32Array(lut, 0, 3);
  range = [head[1], head[2]];
}
function turnAround() {
  if (!table) return;
  const all = undevelop(table);
  const { data } = colors.image;
  for (let i = 0; i < all.length; i++) data[i] = THREE.DataUtils.toHalfFloat(all[i]);
  colors.needsUpdate = true;
  table = null;
}

export class Desk {
  on = false;
  readonly center = new THREE.Vector3();
  readonly out = new THREE.Vector3();
  wide = 0;
  high = 0;
  readonly mesh: THREE.Mesh;
  readonly canvas = document.createElement('canvas');
  pc: Desktop | null = null;
  private map: THREE.CanvasTexture;
  private coming: Promise<void> | null = null;

  constructor(
    readonly cfg: DeskConfig,
    glass: THREE.BufferGeometry,
    private desks: Desks,
  ) {
    const { canvas } = this;
    canvas.width = canvas.height = 4;
    canvas.getContext('2d');
    this.map = this.picture();
    const m: any = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide });
    const shown = texture(this.map, uv());
    const light = texture3D(colors, shown.rgb.mul((SIDE - 1) / SIDE).add(0.5 / SIDE)).level(0).rgb;
    m.colorNode = vec3(2)
      .pow(light.mul(own(range[1] - range[0])).add(own(range[0])))
      .mul(white);
    m.fog = false;
    m.name = 'pc-screen';
    this.node = shown;
    this.mesh = new THREE.Mesh(glass, m);
    this.mesh.name = `${cfg.id}-pc`;
    this.mesh.visible = false;
    this.mesh.userData.lively = true;
    this.measure();
  }
  private node: any;
  /** The size of the canvas must not change after a picture was made of it, so it gets a new one then. */
  private picture() {
    const t = new THREE.CanvasTexture(this.canvas);
    t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.anisotropy = 8;
    t.colorSpace = THREE.NoColorSpace;
    return t;
  }
  private measure() {
    const u = this.mesh.geometry.userData as { center: THREE.Vector3; out: THREE.Vector3; wide: number; high: number };
    this.center.copy(u.center);
    this.out.copy(u.out);
    this.wide = u.wide;
    this.high = u.high;
  }

  /** Loads what the PC shows, the first time it is on. */
  private open() {
    return (this.coming ??= import('../pc/desktop')
      .then(({ Desktop }) => {
        turnAround();
        const high = Math.round(HIGH / 3) * 3;
        const wide = Math.round((high * this.wide) / this.high / 3) * 3;
        this.canvas.width = wide;
        this.canvas.height = high;
        this.map.dispose();
        this.map = this.picture();
        this.node.value = this.map;
        this.pc = new Desktop(this.canvas, this.cfg.games, {
          sounds: this.desks.world.sounds,
          time: () => {
            const { clock } = this.desks.world;
            return clock ? `${clock.digits} ${clock.half}` : '';
          },
          calm,
          touch,
        });
        this.set(this.on, true);
        this.fresh();
      })
      .catch(e => {
        this.coming = null;
        this.on = false;
        this.mesh.visible = false;
        if (this.desks.busy === this) this.desks.leave();
        console.warn('The PC did not start:', (e as Error).message);
      }));
  }
  /** at once: it was on already, so nobody sees it start. */
  set(on: boolean, atOnce = false) {
    this.on = on;
    if (on && !this.pc) {
      void this.open();
      return;
    }
    this.mesh.visible = on;
    this.pc?.power(on, atOnce && this.desks.busy !== this);
    if (on) this.fresh();
  }
  fresh() {
    this.pc?.draw();
    this.map.needsUpdate = true;
  }
  /** Where a ray meets the screen, in pixels of its picture. */
  spot(ray: THREE.Ray): [number, number] | null {
    const hit = new THREE.Raycaster(ray.origin, ray.direction).intersectObject(this.mesh, false)[0];
    if (hit?.uv) return [hit.uv.x * this.canvas.width, (1 - hit.uv.y) * this.canvas.height];
    const p = ray.intersectPlane(
      new THREE.Plane().setFromNormalAndCoplanarPoint(this.out, this.center),
      new THREE.Vector3(),
    );
    if (!p) return null;
    p.sub(this.center);
    const right = new THREE.Vector3(0, 1, 0).cross(this.out).normalize();
    const up = this.out.clone().cross(right);
    return [(p.dot(right) / this.wide + 0.5) * this.canvas.width, (0.5 - p.dot(up) / this.high) * this.canvas.height];
  }
}

export class Desks {
  readonly all: Desk[] = [];
  /** The PC that has the visitor's keys and mouse. */
  busy: Desk | null = null;
  /** The first page or a list is open, so games wait. */
  paused = false;
  private near = 0;
  private buttons: { back: HTMLButtonElement; go: HTMLButtonElement } | null = null;
  private said = '';

  constructor(readonly world: World) {
    if (!touch) return;
    const make = (id: string) => {
      const b = document.createElement('button');
      b.id = id;
      document.body.append(b);
      return b;
    };
    const back = make('pcback');
    const go = make('pcgo');
    this.buttons = { back, go };
    back.onpointerdown = e => {
      e.preventDefault();
      this.back();
    };
    go.onpointerdown = e => {
      e.preventDefault();
      this.busy?.pc?.key('Space', true);
      go.setPointerCapture(e.pointerId);
    };
    go.onpointerup = go.onpointercancel = () => {
      this.busy?.pc?.key('Space', false);
    };
  }

  /** Sets up the PCs of a room that was just loaded. Their screens are cut out of its shapes, so they fit wherever the monitor stands. */
  furnish(
    chunk: string,
    group: THREE.Group,
    meshes: THREE.Mesh[],
    locate: (m: THREE.Mesh, zone: string) => void,
    shared: Map<string, Shared>,
  ) {
    for (const cfg of DESKS) {
      const at = this.world.cfg.placed?.[cfg.item];
      if (cfg.chunk !== chunk || !at) continue;
      const glass = panel(meshes, new THREE.Vector3(at[0], at[2], -at[1]), at[3]);
      if (!glass) {
        console.warn(`${cfg.item} has no screen`);
        continue;
      }
      const desk = new Desk(cfg, glass, this);
      this.all.push(desk);
      group.add(desk.mesh);
      locate(desk.mesh, cfg.chunk);
      shared.set(`pc:${cfg.id}`, {
        start: '0',
        news: () => [+desk.on],
        hear: v => {
          if (!!v[0] !== desk.on && this.busy !== desk) desk.set(!!v[0], true);
        },
      });
    }
  }

  // ------------------------------------------------ using one

  /** What the visitor can do from this seat. */
  offer() {
    const seat = this.world.perch()?.id;
    const desk = this.busy ? null : this.all.find(d => d.cfg.seat === seat);
    if (!desk) return null;
    return {
      label: () => (desk.on ? 'Use the PC' : 'Switch on the PC'),
      use: () => this.enter(desk),
      also: () =>
        desk.on
          ? {
              label: 'Switch it off',
              use: () => {
                this.click(desk);
                desk.set(false);
              },
            }
          : null,
    };
  }
  private click(d: Desk) {
    this.world.sounds.play('click', d.center);
  }
  private room(d: Desk) {
    return this.world.plan.zoneAt(d.center);
  }
  /** Without power every PC goes dark at once. */
  cut() {
    for (const d of this.all)
      if (d.on && !this.world.power.has(this.room(d))) {
        if (this.busy === d) this.leave();
        d.set(false);
      }
  }
  private enter(d: Desk) {
    if (!this.world.power.try(this.room(d))) {
      this.click(d);
      return;
    }
    if (this.world.carry.held) this.world.putting.aside();
    this.busy = d;
    this.near = 0;
    if (!d.on) {
      this.click(d);
      d.set(true);
    }
  }
  /** Looks up from the screen. The PC stays on, and a game ends. */
  leave() {
    const { busy } = this;
    if (!busy) return;
    this.busy = null;
    busy.pc?.quit();
    if (busy.on) busy.fresh();
  }
  /** One step out: from the game to the desktop, and from there back into the room. */
  private back() {
    const { busy } = this;
    if (!busy) return;
    if (busy.pc?.playing) {
      busy.pc.quit();
      busy.fresh();
    } else this.leave();
  }

  /** A key went down or up. Returns whether it was for the PC. */
  key(code: string, down: boolean, again = false) {
    const { busy } = this;
    const pc = busy?.pc;
    if (!busy || this.paused) return false;
    if (!down) {
      pc?.key(code, false);
      return true;
    }
    if (/^(Escape|Key[MN]|F\d+|Shift.+|Alt.+|Control.+|Meta.+)$/.test(code) && !pc?.wants(code)) return false;
    if (WALKS.test(code) && !pc?.steers) {
      this.leave();
      return false;
    } // getting up works as in every other chair
    if (code === 'KeyQ' || code === 'KeyG') {
      if (!again) this.back();
      return true;
    }
    pc?.key(code, true, again);
    if (pc?.off) this.off();
    return true;
  }
  private off() {
    const { busy } = this;
    if (!busy) return;
    this.click(busy);
    this.leave();
    busy.set(false);
  }
  release() {
    this.busy?.pc?.release();
  }
  /** The mouse moved, while the game has it. */
  slide(dx: number, dy: number) {
    this.busy?.pc?.slide(dx * 1.15, dy * 1.15);
  }
  press(down: boolean) {
    const pc = this.busy?.pc;
    if (!pc || this.paused) return;
    pc.press(down);
    if (pc.off) this.off();
  }
  /** A finger, or a mouse the browser did not give away: a place on the visitor's screen. */
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    const { busy, camera } = this;
    const pc = busy?.pc;
    if (!pc || !camera || this.paused) return;
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), camera);
    const p = busy!.spot(ray.ray);
    if (p) pc.touch(p[0], p[1], what);
    if (pc.off) this.off();
  }
  /** How far the stick is pushed, on phones. */
  stick(x: number, y: number) {
    this.busy?.pc?.stick(x, y);
  }
  private camera: THREE.PerspectiveCamera | null = null;

  /** What the visitor can press now, for the line at the bottom. */
  get keys(): [string, string][] {
    const { busy } = this;
    if (!busy) return [];
    const pc = busy.pc;
    return [
      ...(pc?.hints ?? []),
      ...(touch
        ? []
        : ([
            pc?.playing ? ['Q', 'End the game'] : ['Q', 'Look up'],
            ...(pc?.steers ? [] : [['W A S D', 'Stand up']]),
          ] as [string, string][])),
    ];
  }

  // ------------------------------------------------ every frame

  /** Turns the head toward the screen. Before the player moves. */
  aim(player: Player, dt: number) {
    if (this.busy && player.seatNow?.id !== this.busy.cfg.seat) this.leave();
    const { busy } = this;
    if (!busy || !player.settled) return;
    const { x, z } = busy.out;
    const yaw = Math.atan2(x, z);
    const pitch = Math.asin(THREE.MathUtils.clamp(-busy.out.y, -1, 1));
    const k = calm ? 1 : 1 - Math.exp(-dt * 7);
    player.yaw += Math.atan2(Math.sin(yaw - player.yaw), Math.cos(yaw - player.yaw)) * k;
    player.pitch += (pitch - player.pitch) * k;
    player.tip = 0;
  }
  /** Moves the eyes close to the screen, and says how much of the view is needed for it. After the player moved. */
  look(player: Player, camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    this.camera = camera;
    const { busy } = this;
    this.near = !player.settled ? 0 : calm ? +!!busy : THREE.MathUtils.clamp(this.near + (busy ? dt : -dt) / 0.7, 0, 1);
    const desk = busy ?? this.last;
    if (busy) this.last = busy;
    if (!desk || !this.near) return null;
    const upright = camera.aspect < 1;
    const bars = touch && !upright ? 136 / innerWidth : 0.05;
    const across = 1 - 2 * bars;
    const down = touch && !upright ? 0.9 : 0.86;
    const half = Math.tan((FOV * Math.PI) / 360);
    const k = this.near * this.near * (3 - 2 * this.near);
    const seat = player.seatNow!.eye;
    const most = Math.max(0.3, seat.clone().sub(desk.center).dot(desk.out));
    const far = Math.min(most, Math.max(desk.high / 2 / down, desk.wide / 2 / across / camera.aspect) / half);
    const at = desk.center.clone().addScaledVector(desk.out, far);
    camera.position.lerp(at, k);
    const fov =
      (2 * Math.atan(Math.max(desk.high / 2 / down, desk.wide / 2 / across / camera.aspect) / far) * 180) / Math.PI;
    return THREE.MathUtils.lerp(usual, fov, k);
  }
  private last: Desk | null = null;
  /** exposure, balance: what the camera does to the light, which a screen makes up for. */
  suit(exposure: number, balance: THREE.Vector3) {
    white.value.set(1 / balance.x, 1 / balance.y, 1 / balance.z).divideScalar(exposure);
  }

  tick(dt: number) {
    const { busy, buttons } = this;
    for (const d of this.all) if (d.on && d.pc && (d === busy ? !this.paused : d.pc.waking) && d.pc.tick(dt)) d.fresh();
    const { classList } = document.body;
    const steers = !!busy?.pc?.steers;
    const go = busy?.pc?.button ?? '';
    const text = `${!!busy}${steers}${go}${!!busy?.pc?.playing}`;
    if (text === this.said) return;
    this.said = text;
    classList.toggle('pc', !!busy);
    classList.toggle('steers', steers);
    if (buttons) {
      buttons.back.textContent = busy?.pc?.playing ? 'End game' : 'Look up';
      buttons.go.textContent = go;
      buttons.go.hidden = !go;
    }
  }
}

/** Cuts the glass of one monitor out of the shapes of a room, as a sheet of its own just in front of it. at, turn: where the monitor stands. */
function panel(meshes: THREE.Mesh[], at: THREE.Vector3, turn: number) {
  const a = THREE.MathUtils.degToRad(turn);
  const out = new THREE.Vector3(Math.sin(a), 0, Math.cos(a));
  const P: THREE.Vector3[] = [];
  const v = [0, 1, 2].map(() => new THREE.Vector3());
  const mid = new THREE.Vector3(); // a monitor is built looking along -Y, which is +Z here
  for (const m of meshes) {
    if (!GLASS.test((m.material as THREE.Material).userData?.id ?? '')) continue;
    const { index } = m.geometry;
    const p = m.geometry.getAttribute('position');
    const n = index ? index.count : p.count;
    for (let i = 0; i < n; i += 3) {
      v.forEach((q, k) =>
        q.fromBufferAttribute(p as any, index ? index.getX(i + k) : i + k).applyMatrix4(m.matrixWorld),
      );
      mid.copy(v[0]).add(v[1]).add(v[2]).divideScalar(3);
      if (Math.hypot(mid.x - at.x, mid.z - at.z) < NEAR && mid.y > at.y && mid.y < at.y + 0.7)
        P.push(...v.map(q => q.clone()));
    }
  }
  if (!P.length) return null;
  // Which way it really looks: monitors can lean back a little
  const sum = new THREE.Vector3();
  for (let i = 0; i < P.length; i += 3) {
    const c = P[i + 1]
      .clone()
      .sub(P[i])
      .cross(P[i + 2].clone().sub(P[i]));
    if (c.dot(out) < 0) c.negate();
    sum.add(c);
  }
  out.copy(sum.normalize());
  const right = new THREE.Vector3(0, 1, 0).cross(out).normalize();
  const up = out.clone().cross(right);
  const X = P.map(p => p.dot(right));
  const Y = P.map(p => p.dot(up));
  const Z = P.map(p => p.dot(out));
  const [x0, x1, y0, y1] = [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)];
  const z = (Math.min(...Z) + Math.max(...Z)) / 2;
  const g = new THREE.BufferGeometry();
  g.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(
      P.flatMap(p => p.clone().addScaledVector(out, LIFT).toArray()),
      3,
    ),
  );
  g.setAttribute(
    'normal',
    new THREE.Float32BufferAttribute(
      P.flatMap(() => out.toArray()),
      3,
    ),
  );
  g.setAttribute(
    'uv',
    new THREE.Float32BufferAttribute(
      P.flatMap((_, i) => [(X[i] - x0) / (x1 - x0), (Y[i] - y0) / (y1 - y0)]),
      2,
    ),
  );
  g.userData = {
    out: out.clone(),
    wide: x1 - x0,
    high: y1 - y0,
    center: new THREE.Vector3()
      .addScaledVector(right, (x0 + x1) / 2)
      .addScaledVector(up, (y0 + y1) / 2)
      .addScaledVector(out, z),
  };
  return g;
}
