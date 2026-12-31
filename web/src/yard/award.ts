// The sign on the front lawn, "Yard of the Month". It stands there from the last chore until everything starts over, for everybody to see.
import * as THREE from 'three/webgpu';
import { solid, type Solid } from '../engine/player';
import { reshape } from '../engine/flat';
import { Around } from '../engine/around';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
import { at, below, box, settle, Shapes, show, turned } from './shapes';
const { texture, uv, vec2 } = tsl;

const SPOT = [3.1, -11.7, -20];
const W = 0.8;
const H = 0.57;
const UP = 0.86; // x, y, and its turn, and then the board and how high its middle is

/** The front of the board, painted by hand. */
function paint(g: CanvasRenderingContext2D, w: number, h: number) {
  const green = '#f7f1df';
  const ground = '#1f4a30';
  const mid = w / 2;
  g.lineJoin = 'round';
  g.fillStyle = ground;
  g.fillRect(0, 0, w, h);
  g.strokeStyle = green;
  g.lineWidth = w * 0.014;
  g.beginPath();
  g.roundRect(w * 0.03, w * 0.03, w * 0.94, h - w * 0.06, w * 0.04);
  g.stroke();
  g.lineWidth = w * 0.004;
  g.beginPath();
  g.roundRect(w * 0.05, w * 0.05, w * 0.9, h - w * 0.1, w * 0.028);
  g.stroke();
  g.textAlign = 'center';
  g.fillStyle = green;
  g.font = `${w * 0.152}px "Suburbia Title", serif`;
  const say = (t: string, y: number, thick: number) => {
    g.lineWidth = w * thick;
    g.strokeText(t, mid, y);
    g.fillText(t, mid, y);
  };
  say('Yard', h * 0.33, 0.007);
  g.font = `${w * 0.062}px "Suburbia Title", serif`;
  say('OF THE', h * 0.465, 0.003);
  g.font = `${w * 0.152}px "Suburbia Title", serif`;
  say('Month', h * 0.67, 0.007);
  for (const s of [-1, 1]) {
    g.lineWidth = w * 0.005;
    g.beginPath();
    g.moveTo(mid + s * w * 0.13, h * 0.442);
    g.lineTo(mid + s * w * 0.3, h * 0.442);
    g.stroke();
  }
  // Three flowers in the grass
  for (const [x, up, color] of [
    [-0.075, 0.105, '#d2603f'],
    [0, 0.14, '#e0a92f'],
    [0.075, 0.1, '#a99ae0'],
  ] as const) {
    const cx = mid + x * w;
    const foot = h * 0.9;
    const cy = foot - up * w * 0.95;
    g.strokeStyle = green;
    g.lineWidth = w * 0.006;
    g.beginPath();
    g.moveTo(cx, foot);
    g.quadraticCurveTo(cx + w * 0.006, (foot + cy) / 2, cx, cy);
    g.stroke();
    g.fillStyle = green;
    for (const s of [-1, 1]) {
      g.beginPath();
      g.ellipse(cx + s * w * 0.017, foot - w * 0.03, w * 0.019, w * 0.007, s * -0.6, 0, 7);
      g.fill();
    }
    g.fillStyle = color;
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * Math.PI * 2;
      g.beginPath();
      g.ellipse(cx + Math.cos(a) * w * 0.017, cy + Math.sin(a) * w * 0.017, w * 0.014, w * 0.0095, a, 0, 7);
      g.fill();
    }
    g.fillStyle = '#f3dc8a';
    g.beginPath();
    g.arc(cx, cy, w * 0.0085, 0, 7);
    g.fill();
  }
  g.fillStyle = green;
  for (let i = 0; i < 46; i++) {
    const x = mid + (i / 45 - 0.5) * w * 0.62;
    const t = w * (0.012 + 0.014 * Math.abs(Math.sin(i * 7.3)));
    g.beginPath();
    g.moveTo(x - w * 0.005, h * 0.9);
    g.lineTo(x + w * 0.004 * Math.sin(i * 3.1), h * 0.9 - t);
    g.lineTo(x + w * 0.005, h * 0.9);
    g.fill();
  }
}

export class Award {
  private root: THREE.Group | null = null;
  private wall: Solid | null = null;
  private asked = false;
  constructor(private world: World) {}
  private async build() {
    const { world } = this;
    const ground = below(world, SPOT[0], SPOT[1], 0.8, 3)?.point.y;
    if (ground === undefined) {
      this.asked = false;
      return;
    }
    const s = new Shapes();
    const P = 'paint-trim-white';
    const root = new THREE.Group();
    root.name = 'yard-award';
    root.position.set(SPOT[0], ground, -SPOT[1]);
    root.rotation.y = THREE.MathUtils.degToRad(SPOT[2]);
    for (const x of [-1, 1])
      s.add(P, box(0.038, UP + H / 2 + 0.16, 0.038), at(x * (W / 2 + 0.019), (UP + H / 2 + 0.06) / 2 - 0.03, 0))
        .add(P, box(0.052, 0.012, 0.052), at(x * (W / 2 + 0.019), UP + H / 2 + 0.114, 0))
        .add(
          P,
          turned(
            [
              [0, 0],
              [0.012, 0.002],
              [0.021, 0.014],
              [0.021, 0.024],
              [0.012, 0.036],
              [0, 0.038],
            ],
            20,
          ),
          at(x * (W / 2 + 0.019), UP + H / 2 + 0.119, 0),
        );
    s.add('metal-green-dark', box(W, H, 0.014), at(0, UP, 0))
      .add(P, box(W, 0.024, 0.03), at(0, UP + H / 2 + 0.012, 0))
      .add(P, box(W, 0.024, 0.03), at(0, UP - H / 2 - 0.012, 0));
    const body = s.group('award');
    root.add(body);
    root.visible = false;
    settle(world, root, world.plan.outside);
    const c = document.createElement('canvas');
    c.width = 1024;
    c.height = Math.round((1024 * H) / W);
    await Promise.all([document.fonts.load('80px "Suburbia Title"')]).catch(() => {});
    paint(c.getContext('2d')!, c.width, c.height);
    const pic = new THREE.CanvasTexture(c);
    pic.colorSpace = THREE.SRGBColorSpace;
    pic.anisotropy = 8;
    pic.generateMipmaps = true;
    pic.minFilter = THREE.LinearMipmapLinearFilter;
    const face = new THREE.Mesh(new THREE.PlaneGeometry(W, H).translate(0, UP, 0.0078));
    face.userData.lively = true;
    const light = new Around(world.plan.outside);
    light.follow(world.plan.outside, root.position);
    const m: any = await world.materials.get('paper-sticky-yellow', {
      atlas: null,
      room: light,
      own: face.uuid,
    } as any);
    m.colorNode = texture(pic, vec2(uv().x, uv().y)).rgb;
    face.material = m;
    face.receiveShadow = true;
    root.add(face);
    root.updateMatrixWorld(true);
    this.wall = {
      ...solid([new THREE.Mesh(new THREE.BoxGeometry(W + 0.08, UP + H, 0.05).translate(0, (UP + H) / 2, 0))], null),
      object: root,
      reach: -1e9,
    };
    world.solids.push(this.wall);
    this.root = root;
    reshape();
  }
  show(on: boolean) {
    if (on && !this.asked) {
      this.asked = true;
      void this.build();
    }
    const { root, wall } = this;
    if (!root || !wall || root.visible === on) return;
    show(this.world, root, on);
    wall.reach = on ? 0.4 : -1e9;
  }
}
