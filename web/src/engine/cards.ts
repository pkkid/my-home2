// Far trees: photographs of grown trees on flat cards that turn toward the viewer, lit by the live sun and sky.
import * as THREE from 'three/webgpu';
import type { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { load } from './files';
import { foliage } from './plants';
import { tsl } from './tsl';
import type { Room } from './materials';
import type { Sky } from './sky';
import type { Wind } from './wind';
const {
  Fn,
  attribute,
  cameraPosition,
  clamp,
  dot,
  float,
  fwidth,
  mix,
  mx_noise_float,
  normalize,
  positionGeometry,
  positionWorld,
  sin,
  sqrt,
  texture,
  varying,
  vec2,
  vec3,
} = tsl;

/** trees: x, y, z, size, which card, tone from 0 to 1. House axes. */
export interface CardConfig {
  set: string;
  trees: number[][];
}

export class Cards {
  readonly group = new THREE.Group();

  static async load(base: string, cfg: CardConfig, loader: KTX2Loader, sky: Sky, room: Room, wind: Wind) {
    const at = `${base}/${cfg.set}`;
    const [info, color, shape] = await Promise.all([
      load(`${at}/cards.json`).then(r => r.json()),
      loader.loadAsync(`${at}/color.ktx2`),
      loader.loadAsync(`${at}/shape.ktx2`),
    ]);
    for (const t of [color, shape]) {
      t.anisotropy = 4;
    }
    return new Cards(cfg, info, color, shape, sky, room, wind);
  }

  constructor(
    cfg: CardConfig,
    info: { width: number; height: number; sink: number; cards: { top: number; base: number; radius: number }[] },
    color: THREE.Texture,
    shape: THREE.Texture,
    sky: Sky,
    room: Room,
    wind: Wind,
  ) {
    const n = info.cards.length;
    const trees = cfg.trees;
    const spot = new Float32Array(trees.length * 4);
    const look = new Float32Array(trees.length * 2);
    const box = new THREE.Box3();
    trees.forEach(([x, y, z, size, card, tone], i) => {
      spot.set([x, z, -y, size], i * 4);
      look.set([card, tone], i * 2);
      box.expandByPoint(new THREE.Vector3(x, z, -y));
    });
    const g = new THREE.InstancedBufferGeometry();
    const { width: w, height: h, sink } = info;
    g.setAttribute(
      'position',
      new THREE.Float32BufferAttribute([-w / 2, -sink, 0, w / 2, -sink, 0, w / 2, h - sink, 0, -w / 2, h - sink, 0], 3),
    );
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('spot', new THREE.InstancedBufferAttribute(spot, 4));
    g.setAttribute('look', new THREE.InstancedBufferAttribute(look, 2));
    g.instanceCount = trees.length;
    g.boundingSphere = box.expandByScalar(24).getBoundingSphere(new THREE.Sphere());
    const m: any = new THREE.NodeMaterial();
    const s = attribute('spot', 'vec4');
    const kind = attribute('look', 'vec2');
    m.side = THREE.DoubleSide;
    m.name = cfg.set;
    const toward = Fn(() => {
      const d = cameraPosition.sub(s.xyz);
      return normalize(vec3(d.x, 0, d.z));
    })();
    const right = vec3(toward.z, 0, toward.x.negate());
    const rise = clamp(positionGeometry.y.div(h), 0, 1);
    const gust = wind.strength(s.xz);
    const own = s.x.mul(1.7).add(s.z.mul(2.3));
    m.positionNode = Fn(() => {
      const p = positionGeometry.mul(s.w);
      const sway = rise
        .mul(rise)
        .mul(gust)
        .mul(sin(wind.time.mul(0.9).add(own)).mul(0.5).add(0.5))
        .mul(0.13);
      return s.xyz.add(right.mul(p.x.add(sway))).add(vec3(0, p.y, 0));
    })();
    const cell = varying(kind.x);
    const tone = varying(kind.y);
    const out = varying(toward);
    const across = varying(right);
    const phase = varying(own);
    const air = varying(gust);
    const plain = varying(vec2(positionGeometry.x.div(w).add(0.5), positionGeometry.y.add(sink).div(h)));
    // Branches stir on their own: the picture itself moves a few centimeters, in patches.
    const t = wind.time;
    const stir = vec2(
      sin(t.mul(1.7).add(plain.y.mul(23)).add(phase)).add(sin(t.mul(2.9).add(plain.x.mul(31)).add(plain.y.mul(17)))),
      sin(t.mul(1.3).add(plain.x.mul(27)).add(phase.mul(2))),
    )
      .mul(air)
      .mul(vec2(0.0022, 0.001))
      .mul(plain.y);
    const p = plain.add(stir);
    const at = vec2(p.x.clamp(0.002, 0.998).add(cell).div(n), p.y.oneMinus());
    const c = texture(color, at);
    const q = texture(shape, at);
    const a = c.a.sub(0.5).div(fwidth(c.a).max(0.0001)).add(0.5).clamp(0, 1);
    m.fragmentNode = Fn(() => {
      tsl.Discard(a.lessThan(0.2));
      const nx = q.r.mul(2).sub(1);
      const ny = q.g.mul(2).sub(1);
      const nz = sqrt(clamp(float(1).sub(nx.mul(nx)).sub(ny.mul(ny)), 0.02, 1));
      const N = normalize(
        normalize(across)
          .mul(nx)
          .add(vec3(0, ny, 0))
          .add(normalize(out).mul(nz)),
      );
      const open = q.b.pow(1.4);
      const warm = tone.sub(0.5);
      // Bark in the woods is gray, and darker than the trees near the house.
      const bark = c.r.div(c.g.max(0.001)).smoothstep(1.02, 1.16);
      const skin = mix(c.rgb, vec3(0.74, 0.7, 0.64).mul(c.g), bark);
      const lit = foliage(sky, room, {
        color: skin.mul(tone.mul(0.34).add(0.83)).mul(vec3(warm.mul(0.22).add(1), 1, warm.mul(-0.2).add(1))),
        normal: N,
        open,
        thick: float(0.3),
        seen: open.mul(1.25).min(1),
        gloss: 0.4,
      });
      const haze = float(1).sub(s.xyz.sub(cameraPosition).length().mul(-0.0009).exp()); // moist spring air between the trees
      return tsl.vec4(mix(lit.rgb, sky.air, haze), a);
    })();
    m.alphaToCoverage = true;
    m.transparent = false;
    const mesh = new THREE.Mesh(g, m);
    mesh.castShadow = false;
    mesh.userData.role = 'plant';
    this.group.add(mesh);
    // Flat cards would throw flat shadows. Plain rounded crowns, which nobody sees, throw them instead.
    // Sun comes through a real crown in patches, more toward its rim,
    // and in leaf-sized ones, because visitors walk up to the trees behind the neighbors' fences.
    const shade: any = new THREE.MeshBasicNodeMaterial({ colorWrite: false, depthWrite: false });
    const spots = positionWorld.mul(1.15);
    const rim = tsl.abs(dot(normalize(positionGeometry), sky.shadows.uDir));
    shade.maskShadowNode = mx_noise_float(spots)
      .mul(0.7)
      .add(mx_noise_float(spots.mul(2.7)).mul(0.6))
      .add(mx_noise_float(spots.mul(7)).mul(0.8))
      .greaterThan(rim.oneMinus().pow(1.5).mul(1.6).sub(0.32));
    if (info.cards.every(c => c.top < 9)) return; // thickets stand in the shade of the trees
    const crowns = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), shade, trees.length);
    const k = new THREE.Matrix4();
    trees.forEach(([x, y, z, size, card], i) => {
      const c = info.cards[card];
      crowns.setMatrixAt(
        i,
        k
          .makeScale(c.radius * size * 0.9, ((c.top - c.base) / 2) * size * 0.92, c.radius * size * 0.9)
          .setPosition(x, z + ((c.top + c.base) / 2) * size, -y),
      );
    });
    crowns.castShadow = true;
    crowns.userData.role = 'plant';
    crowns.computeBoundingSphere();
    this.group.add(crowns);
  }
}
