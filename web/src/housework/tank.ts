// The front glass of an aquarium: a thin film of algae on it, water that is a little cloudy behind it, and wiping it with a magnet. The eyes go close, and the mouse or a finger moves the magnet. Where it
// was, the glass is clear at once. The glass of both tanks shares one small picture that says where algae are left, and one shader. Clean glass costs nothing.
import * as THREE from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { packed, SQUARES, squares } from '../../server/aquarium.ts';
import { NEAR_LAYER } from '../engine/camera-layers';
import { calm, touch as fingers, type Closeup } from '../engine/controls';
import { reshape } from '../engine/flat';
import type { Player } from '../engine/player';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
import { box, Shapes } from '../yard/shapes';
import { bits, Film, of, share } from './film';
const {
  attribute,
  clamp,
  float,
  mix,
  mx_noise_float,
  normalView,
  positionViewDirection,
  smoothstep,
  texture,
  varying,
  vec2,
  vec3,
} = tsl;

/** The one picture of what is left on the glass, and which part of it belongs to which tank: x, y, width, and height. */
const WIDE = 256;
const HIGH = 152;
const SPOTS = [
  [0, 0, 256, 96],
  [0, 100, 120, 48],
];
const left = new Uint8Array(WIDE * HIGH).fill(255);
const PAD = [0.052, 0.034];
const ROUND = 0.012;
const CLEAR = 38;
const ENOUGH = 0.05;
const TELL = 1.5;
const WALKS = /^Key[WASD]$/; // half the size of the magnet and its round corners in meters, up to which value a square counts as wiped, how much may be left at the end, and seconds between two news
const smoothly = (v: number, a: number, b: number) => {
  const t = THREE.MathUtils.clamp((v - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
/** How much of a film or of cloudy water shows. It becomes visible about when the chore is due, and never gets strong. */
const look = (level: number) => smoothly(level, 0.25, 0.95);

let picture: THREE.DataTexture | null = null;
let made: THREE.Material | null = null;
function glass() {
  if (made) return made;
  picture = new THREE.DataTexture(left, WIDE, HIGH, THREE.RedFormat);
  picture.minFilter = picture.magFilter = THREE.LinearFilter;
  picture.unpackAlignment = 1;
  picture.needsUpdate = true;
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  const size = of('size', new THREE.Vector2(1, 1));
  const at = varying(attribute('uv', 'vec2'));
  const p = at.mul(size).toVar();
  const q = p.add(vec2(of('seed', 0))).toVar();
  const spot = of('spot', new THREE.Vector4(0, 0, 1, 1));
  const area = of('area', new THREE.Vector2(0, 1));
  const there = texture(
    picture,
    spot.xy.add(clamp(vec2(at.x, at.y.sub(area.x).div(area.y.sub(area.x))), 0, 1).mul(spot.zw)),
  ).r;
  const under = (line: any) => smoothstep(line, line.add(0.003), p.y);
  const clouds = mx_noise_float(q.mul(3.1)).mul(0.5).add(0.5).toVar();
  const edge = smoothstep(0.17, 0, p.x.min(size.x.sub(p.x)).min(size.y.sub(p.y))).toVar();
  // Algae grow in soft patches with small round spots, more toward the corners and the gravel. The cloudy water is only as high as the water is now.
  const grown = share(
    smoothstep(0.2, 0.85, clouds)
      .mul(0.21)
      .add(0.15)
      .add(mx_noise_float(q.mul(27)).mul(0.05))
      .add(bits(q, 0.016, 0.0021, 0.45, 311).mul(0.24))
      .add(bits(q, 0.041, 0.0048, 0.4, 877).mul(0.12))
      .add(edge.mul(0.16)),
  );
  const a = grown
    .mul(of('much', 0))
    .mul(there)
    .mul(under(of('top', 0)))
    .toVar();
  const b = mx_noise_float(q.mul(1.7))
    .mul(0.25)
    .add(0.9)
    .mul(0.07)
    .mul(of('cloud', 0))
    .mul(under(of('line', 0)))
    .mul(a.oneMinus())
    .toVar();
  const sum = a.add(b).max(1e-4);
  m.colorNode = mix(vec3(0.17, 0.225, 0.07), vec3(0.31, 0.35, 0.13), clouds)
    .mul(a)
    .add(vec3(0.6, 0.64, 0.5).mul(b))
    .div(sum)
    .mul(of('light', new THREE.Vector3())) as any;
  m.opacityNode = a.add(b) as any;
  m.name = 'tank-film';
  return (made = m);
}

/** Wood and leaves turn the water of the large tank slightly brown, like weak tea. A few panes that stand in the water one behind the other each take a little of the light, so what lies farther back gets more
 *  of the color, and what is close to the glass hardly any. It stays clear. TEA: what is left of the light after all of them. */
const PANES = 7;
const TEA = [0.88, 0.6, 0.38];
export class Tea {
  readonly mesh: THREE.Mesh;
  /** water: the space it fills, in the world. out: where its front is. */
  constructor(water: THREE.Box3, out: THREE.Vector3) {
    const m: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
    const size = water.getSize(new THREE.Vector3());
    const long = Math.abs(out.x) > 0.5;
    const deep = long ? size.x : size.z;
    const slant = normalView.dot(positionViewDirection).abs().max(0.45);
    m.colorNode = vec3(...TEA.map(t => t ** (1 / PANES))).pow(slant.reciprocal());
    m.opacityNode = float(1);
    m.isTint = true;
    m.fog = false;
    m.name = 'tea';
    m.blending = THREE.CustomBlending;
    m.blendSrc = THREE.DstColorFactor;
    m.blendDst = THREE.ZeroFactor;
    m.blendSrcAlpha = THREE.ZeroFactor;
    m.blendDstAlpha = THREE.OneFactor;
    const all = Array.from({ length: PANES }, (_, i) => {
      const g = new THREE.PlaneGeometry((long ? size.z : size.x) - 0.004, 1).translate(
        0,
        0.5,
        deep * (0.5 - (i + 0.5) / PANES),
      );
      return g.rotateY(Math.atan2(out.x, out.z));
    });
    this.mesh = new THREE.Mesh(mergeGeometries(all)!, m);
    this.mesh.name = 'tea';
    this.mesh.position.set((water.min.x + water.max.x) / 2, water.min.y, (water.min.z + water.max.z) / 2);
    this.mesh.scale.y = size.y;
    this.mesh.renderOrder = -5;
    this.mesh.castShadow = this.mesh.receiveShadow = false; // before the glass, so that what it mirrors keeps its color
  }
}

interface Coat {
  much: number;
  cloud: number;
  line: number;
  top: number;
  spot: THREE.Vector4;
  area: THREE.Vector2;
  light: THREE.Vector3;
}
/** The front glass of one tank. */
export class Pane {
  readonly film: Film;
  readonly wide: number;
  readonly high: number;
  /** How large the magnet for it is. */
  readonly pad: number;
  /** Turned like the glass, facing out. */
  readonly turn: THREE.Quaternion;
  readonly middle: THREE.Vector3;
  readonly right: THREE.Vector3;
  private coat: Coat;
  private at: number[];
  private algae = 0;
  private cloud = 0;
  /** water, floor: the height of the water, and from where on the glass can be seen above the rim. */
  constructor(
    world: World,
    readonly i: number,
    mesh: THREE.Mesh,
    zone: string,
    eye: THREE.Vector3,
    readonly water: number,
    floor: number,
  ) {
    const f = (this.film = new Film(world, mesh, 'tank', zone, 80 + i, undefined, { wears: glass(), eye }));
    const up = f.point(0, 0).y;
    const [x, y, w, h] = (this.at = SPOTS[i]);
    const area = new THREE.Vector2(up - water, up - floor).divideScalar(f.size.y);
    this.wide = f.size.x;
    this.high = water - floor;
    this.pad = this.high < 0.3 ? 0.62 : 1;
    this.coat = Object.assign(f.coat, {
      cloud: 0,
      line: up - water,
      top: up - water,
      area,
      spot: new THREE.Vector4((x + 0.5) / WIDE, (y + 0.5) / HIGH, (w - 1) / WIDE, (h - 1) / HIGH),
    }) as unknown as Coat;
    this.right = f.point(1, 0).sub(f.point(0, 0)).normalize();
    this.turn = new THREE.Quaternion().setFromRotationMatrix(
      new THREE.Matrix4().makeBasis(this.right, new THREE.Vector3(0, 1, 0), f.out),
    );
    this.middle = f.point(0.5, 0).setY((water + floor) / 2);
  }
  /** algae, cloud: how much of both there is, from 0 to 1. low: how far the water stands below its place, in meters. */
  show(algae: number, cloud: number, low: number) {
    const { coat, film } = this;
    if (algae < 0.02 && this.algae >= 0.02) this.fresh();
    this.algae = algae;
    this.cloud = cloud;
    coat.much = look(algae);
    coat.cloud = look(cloud);
    coat.line = coat.top + low;
    const on = coat.much > 0.004 || coat.cloud > 0.004;
    if (film.mesh.visible !== on) {
      film.mesh.visible = on;
      reshape();
    }
  }
  get levels() {
    return [this.algae, this.cloud];
  }
  lit() {
    if (this.film.mesh.visible) this.film.lit();
  }
  /** The algae that grow next will be everywhere again. */
  fresh() {
    this.each(0, 0, 1, 1, () => 255);
  }
  /** Changes the picture between two corners, counted from 0 to 1. f gets the place in meters from the upper left. */
  private each(u0: number, v0: number, u1: number, v1: number, f: (x: number, y: number, was: number) => number) {
    const [x, y, w, h] = this.at;
    const from = (k: number, n: number) => Math.max(0, Math.floor(k * n));
    const to = (k: number, n: number) => Math.min(n, Math.ceil(k * n));
    for (let j = from(v0, h); j < to(v1, h); j++)
      for (let i = from(u0, w); i < to(u1, w); i++) {
        const n = (y + j) * WIDE + x + i;
        left[n] = f(((i + 0.5) / w) * this.wide, ((j + 0.5) / h) * this.high, left[n]);
      }
    if (picture) picture.needsUpdate = true;
  }
  /** The magnet moves from one place to another, in meters from the middle. */
  rub(ax: number, ay: number, bx: number, by: number) {
    const { wide, high } = this;
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / 0.012));
    const X = (x: number) => x + wide / 2;
    const Y = (y: number) => high / 2 - y;
    const m = 0.008;
    const [hx, hy] = PAD.map(v => v * this.pad);
    for (let k = 1; k <= n; k++) {
      const x = X(ax + ((bx - ax) * k) / n);
      const y = Y(ay + ((by - ay) * k) / n);
      this.each((x - hx - m) / wide, (y - hy - m) / high, (x + hx + m) / wide, (y + hy + m) / high, (px, py, was) => {
        const dx = Math.max(0, Math.abs(px - x) - hx + ROUND);
        const dy = Math.max(0, Math.abs(py - y) - hy + ROUND);
        return was * smoothly(Math.hypot(dx, dy) - ROUND, -0.004, 0.005);
      });
    }
  }
  /** Which of the coarse squares are wiped, and how much is left on the whole glass. */
  get state() {
    const [cols, rows] = SQUARES[this.i];
    const sum = new Float32Array(cols * rows);
    const many = new Float32Array(cols * rows);
    let all = 0;
    let n = 0;
    this.scan((u, v, was) => {
      const k = Math.floor(v * rows) * cols + Math.floor(u * cols);
      sum[k] += was;
      many[k]++;
      all += was;
      n++;
    });
    return { wiped: Array.from(sum, (s, k) => s / many[k] < CLEAR), left: all / n / 255 };
  }
  private scan(f: (u: number, v: number, was: number) => void) {
    const [x, y, w, h] = this.at;
    for (let j = 0; j < h; j += 2)
      for (let i = 0; i < w; i += 2) f((i + 0.5) / w, (j + 0.5) / h, left[(y + j) * WIDE + x + i]);
  }
  /** Somebody else wiped these squares. */
  hear(own: number[]) {
    const [cols, rows] = SQUARES[this.i];
    const told = squares(own, this.i);
    if (!told.some(Boolean)) return;
    const { wiped } = this.state;
    const w = this.wide / cols;
    const h = this.high / rows;
    const m = 0.03;
    told.forEach((on, k) => {
      if (!on || wiped[k]) return;
      const x = (k % cols) * w;
      const y = Math.floor(k / cols) * h;
      this.each(
        (x - m) / this.wide,
        (y - m) / this.high,
        (x + w + m) / this.wide,
        (y + h + m) / this.high,
        (px, py, was) =>
          was * smoothly(Math.hypot(Math.max(0, x - px, px - x - w), Math.max(0, y - py, py - y - h)), 0, m),
      );
    });
  }
}

/** Wiping one of them. told: some squares are done, or all of it. */
export class Magnet implements Closeup {
  busy = false;
  paused = false;
  private on: Pane | null = null;
  private near = 0;
  private goal = new THREE.Vector2();
  private pad = new THREE.Vector2();
  private down = false;
  private lift = 1;
  private spot = new THREE.Vector3();
  private camera: THREE.PerspectiveCamera | null = null;
  private hand: THREE.Group | null = null;
  private bar = document.createElement('div');
  private gone = 0;
  private rubbed = 0;
  private since = 0;
  private new_ = false;
  private over = 0;
  private side = 0;
  constructor(
    private world: World,
    private told: (i: number, set: [number, number][], all: boolean) => void,
  ) {
    this.bar.id = 'wipes';
    this.bar.hidden = true;
    const b = document.createElement('button');
    b.textContent = 'Step back';
    b.onpointerdown = e => {
      e.preventDefault();
      if (!this.paused) this.leave();
    };
    this.bar.append(b);
    document.body.append(this.bar);
  }
  open(p: Pane) {
    if (this.busy) return;
    this.on = p;
    this.busy = true;
    this.near = this.gone = this.rubbed = this.since = this.over = 0;
    this.new_ = false;
    this.lift = 1;
    this.goal.set(p.wide * 0.2, -p.high * 0.1);
    this.pad.copy(this.goal);
    if (!this.hand) this.make();
    this.page();
  }
  leave() {
    if (!this.busy) return;
    this.release();
    this.tell();
    this.busy = false;
    this.page();
  }
  private page() {
    document.body.classList.toggle('wiping', this.busy);
    this.bar.hidden = !this.busy || !fingers;
  }

  /** The flat hand on the outer half of the magnet. The inner half with its felt follows behind the glass. */
  private make() {
    const { world } = this;
    const light = world.carry.light!;
    const block = (z: number, deep: number, k: number) => {
      const s = new THREE.Shape();
      const [x, y] = [PAD[0] * k, PAD[1] * k];
      const r = ROUND;
      s.moveTo(-x + r, -y);
      s.lineTo(x - r, -y);
      s.quadraticCurveTo(x, -y, x, -y + r);
      s.lineTo(x, y - r);
      s.quadraticCurveTo(x, y, x - r, y);
      s.lineTo(-x + r, y);
      s.quadraticCurveTo(-x, y, -x, y - r);
      s.lineTo(-x, -y + r);
      s.quadraticCurveTo(-x, -y, -x + r, -y);
      return new THREE.ExtrudeGeometry(s, {
        depth: deep - 0.003,
        bevelSize: 0.0015,
        bevelThickness: 0.0015,
        bevelSegments: 2,
        curveSegments: 5,
      }).translate(0, 0, z + 0.0015);
    };
    const s = new Shapes()
      .add('plastic-black-satin', block(0.0035, 0.017, 1))
      .add('plastic-black-satin', block(-0.03, 0.014, 0.94))
      .add('plastic-white', block(-0.0165, 0.0045, 0.96))
      .add('plastic-blue-satin', box(0.05, 0.012, 0.003), new THREE.Matrix4().makeTranslation(0, 0, 0.0215));
    const body = s.group('magnet');
    for (const m of body.children as THREE.Mesh[]) void world.carry.lit(m, m.userData.material, this.on!.middle, light);
    const palm = world.carry.copy('open');
    palm.position.z = 0.04;
    palm.quaternion.setFromRotationMatrix(
      new THREE.Matrix4().makeBasis(
        new THREE.Vector3(1, 0, 0),
        new THREE.Vector3(0, 0, 1),
        new THREE.Vector3(0, -1, 0),
      ),
    );
    palm.name = 'palm';
    this.hand = new THREE.Group();
    this.hand.name = 'magnet-hand';
    this.hand.visible = false;
    this.hand.add(palm, body);
    this.hand.traverse(o => {
      o.layers.set(NEAR_LAYER);
      o.userData.lively = true;
      o.frustumCulled = o.castShadow = o.receiveShadow = false;
    });
    world.scene.add(this.hand);
    world.arms.watch(this.hand);
    reshape();
  }
  private place(dt: number) {
    const { hand, on, pad, world } = this;
    if (!hand) return;
    hand.visible = !!on && this.near > 0.55;
    if (!hand.visible || !on) return;
    const off = !this.touches;
    this.lift += (+off - this.lift) * (1 - Math.exp(-dt * 14));
    const out = on.film.out;
    hand.position
      .copy(on.middle)
      .addScaledVector(on.right, pad.x)
      .addScaledVector(out, this.lift * 0.02 + (1 - this.near) * 0.15);
    hand.position.y += pad.y;
    hand.quaternion.copy(on.turn);
    hand.getObjectByName('magnet')!.scale.set(on.pad, on.pad, 1);
    const palm = hand.getObjectByName('palm')!;
    palm.position.set(-pad.x * 0.09, -0.015, 0.04);
    palm.rotation.set(Math.PI / 2 - 0.1, 0, 0);
    palm.rotateY(-pad.x * 0.5 + THREE.MathUtils.clamp(this.side, -0.18, 0.18));
    hand.updateMatrixWorld(true);
    world.carry.glow(hand.position, dt);
  }
  private get touches() {
    return this.busy && this.near > 0.9 && (!fingers || this.down) && !this.over;
  }

  key(code: string, down: boolean, again = false) {
    if (!down) return true;
    if (/^(Escape|Key[MTRH]|F\d+|Shift.+|Alt.+|Control.+|Meta.+)$/.test(code)) return false;
    if (WALKS.test(code)) {
      this.leave();
      return false;
    }
    if (!again && /^Key[QEG]$/.test(code)) this.leave();
    return true;
  }
  release() {
    this.down = false;
  }
  press(down: boolean) {
    this.down = down;
  }
  slide(dx: number, dy: number) {
    if (!this.on || this.near < 0.6) return;
    const k = (2 * this.far * Math.tan(THREE.MathUtils.degToRad(this.fov) / 2)) / innerHeight;
    this.move(this.goal.x + dx * k, this.goal.y - dy * k);
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (what === 'up') {
      this.release();
      return;
    }
    if (!this.camera || !this.on || !fingers) return;
    const r = new THREE.Raycaster();
    r.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), this.camera);
    const { middle, film, right } = this.on;
    const t = middle.clone().sub(r.ray.origin).dot(film.out) / r.ray.direction.dot(film.out);
    const p = r.ray.at(t, new THREE.Vector3()).sub(middle);
    this.move(p.dot(right), p.y);
    if (what === 'down') {
      this.pad.copy(this.goal);
      this.down = true;
    }
  }
  stick() {
    /* nobody walks meanwhile */
  }
  private move(x: number, y: number) {
    const { wide, high } = this.on!;
    const m = 0.02;
    this.goal.set(
      THREE.MathUtils.clamp(x, m - wide / 2, wide / 2 - m),
      THREE.MathUtils.clamp(y, m - high / 2, high / 2 - m),
    );
  }
  get line() {
    return this.over
      ? '<span>Clear as new</span>'
      : `${this.gone < 0.6 ? `<span>${fingers ? 'Wipe the glass with a finger' : 'Move the mouse to wipe the glass'}</span>` : ''}${fingers ? '' : '<kbd>Q</kbd>Step back'}`;
  }

  aim(player: Player, dt: number) {
    if (!this.busy) return;
    if (player.jumping || player.seated) {
      this.leave();
      return;
    }
    const p = player.camera.position;
    if (!this.near) this.spot.copy(p);
    const c = this.on!.middle;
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
  /** Half of what the eyes have to see, one meter away from them if they were that far, and how far away they are. Upright phones step back for it. */
  private get half() {
    const { wide, high } = this.on!;
    return Math.max(high * 0.68, (wide * 0.57) / (this.camera?.aspect ?? 1.7));
  }
  private get far() {
    return Math.max(this.on!.wide * 0.35 + 0.26, this.half / 0.7);
  }
  private get fov() {
    return THREE.MathUtils.radToDeg(2 * Math.atan(this.half / this.far));
  }
  look(camera: THREE.PerspectiveCamera, usual: number, dt: number) {
    this.camera = camera;
    this.spot.copy(camera.position);
    if (!this.on) return null;
    this.near = calm ? +this.busy : THREE.MathUtils.clamp(this.near + (this.busy ? dt : -dt) / 0.7, 0, 1);
    if (!this.near && !this.busy) {
      this.on = null;
      return null;
    }
    const k = this.near * this.near * (3 - 2 * this.near);
    const { middle, film, turn } = this.on;
    camera.position.lerp(middle.clone().addScaledVector(film.out, this.far), k);
    camera.quaternion.slerp(turn, k);
    return THREE.MathUtils.lerp(usual, this.fov, k);
  }

  /** Says which squares are wiped by now, and whether that was all. */
  private tell() {
    const { on } = this;
    if (!on || !this.new_) return;
    this.new_ = false;
    const { wiped, left } = on.state;
    this.told(on.i, packed(wiped, on.i), left < ENOUGH);
    if (left < ENOUGH && !this.over) {
      this.over = 1e-3;
      this.world.sounds.play('chime', on.middle, 1.5, 0.35);
    }
  }
  tick(dt: number) {
    const { on, pad, goal, world } = this;
    if (on && this.busy) {
      if (this.touches) {
        const x = pad.x;
        const y = pad.y;
        pad.lerp(goal, 1 - Math.exp(-dt * 24));
        const d = Math.hypot(pad.x - x, pad.y - y);
        this.side += (((pad.x - x) / Math.max(dt, 1e-3)) * 0.25 - this.side) * (1 - Math.exp(-dt * 10));
        if (d > 1e-5) {
          on.rub(x, y, pad.x, pad.y);
          this.gone += d;
          this.new_ = true;
          this.rubbed += d;
        }
        if (this.rubbed > 0.2) {
          this.rubbed = 0;
          world.sounds.play('lather', on.middle, 1.5 + 0.25 * Math.random(), 0.5);
        }
      } else if (!this.over) pad.lerp(goal, 1 - Math.exp(-dt * 24));
      if ((this.since += dt) > TELL) {
        this.since = 0;
        this.tell();
      }
      if (this.over && (this.over += dt) > 1.4) this.leave();
    }
    this.place(dt);
  }
}
