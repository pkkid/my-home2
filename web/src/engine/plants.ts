// Trees, shrubs, and flowers grown by pipeline/grow.py, lit and moved on the GPU.
import * as THREE from 'three/webgpu';
import type { Spot } from './sight';
import { Lender } from './lend';
import { still, stir } from './still';
import type { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { load } from './files';
import { readPlant } from './shapes';
import { tsl } from './tsl';
import { SHADE_LAYER } from './camera-layers';
import { toHouse, toThree } from './coords';
import type { Room } from './materials';
import type { Sky } from './sky';
import type { Sway, Wind } from './wind';
const {
  Fn,
  abs,
  attribute,
  cameraPosition,
  clamp,
  dot,
  faceDirection,
  float,
  max,
  mix,
  modelWorldMatrix,
  normalize,
  positionGeometry,
  normalGeometry,
  positionWorld,
  smoothstep,
  uv,
  varying,
  vec2,
  vec3,
  vec4,
  dFdx,
  dFdy,
  fwidth,
  instanceIndex,
  sign,
  sqrt,
  texture,
  Discard,
} = tsl;

export interface Placement {
  plant: string;
  position: number[];
  rotation?: number;
  scale?: number;
}
interface Info {
  id: string;
  height: number;
  radius: number;
  sway: Sway;
  wood?: { material: string; tris: number; lods?: number[] };
  batches: { name: string; count: number; lods: number[] }[];
  /** Leaves from a picture: see pipeline/grow_trees.py. */
  leafmap?: string;
  under?: number[];
  gloss?: number;
  fill?: number;
  /** Feathery twigs: far away they turn into a veil instead of a solid shape. */
  airy?: boolean;
  /** Meters from the edge of the crown: where the simpler versions begin, and from where to where twigs get fewer, down to which share. */
  steps?: { lod: [number, number]; thin: [number, number, number] };
}
/** turns: how often the shape is drawn. The shape holds twigs of every kind, see `bunch`. */
interface Species {
  info: Info;
  lods: THREE.BufferGeometry[];
  turns: number;
  wood: THREE.BufferGeometry[];
  leaf: THREE.Material;
  bark?: THREE.Material;
}
/** The leaf picture: a small copy first, and the sharp one as soon as it is there. nodes: where materials use it. */
interface Painted {
  color: THREE.Texture;
  shape: THREE.Texture | null;
  nodes: { color: any[]; shape: any[] };
}
interface Share {
  value: number;
}

/** Numbers of one species as uniforms, so that all species share their shaders. */
type Own = (name: string, v: any) => any;
const loose = (info: Info, own: Own) =>
  Object.fromEntries(
    Object.entries(info.sway)
      .filter(([, v]) => v)
      .map(([k, v]) => [k, own(`sway-${k}`, v as number)]),
  ) as Sway;
const stiff = (info: Info, own: Own) => {
  const { leaf, stem, ...rest } = loose(info, own);
  return rest as Sway;
};
/** Rotates a vector by a quaternion. */
export const turn = (q: any, v: any) => v.add(tsl.cross(q.xyz, tsl.cross(q.xyz, v).add(v.mul(q.w))).mul(2));

/** Light on something thin that grows: sky from both sides, sun, sunlight glowing through, and a soft sheen. */
export const foliage: any = (
  sky: Sky,
  room: Room,
  o: { color: any; normal: any; open: any; thick: any; glow?: number; gloss?: number; seen?: any },
) =>
  Fn(() => {
    const at = toHouse(positionWorld).toVar();
    const N = o.normal.toVar();
    const L = sky.shadows.uDir;
    const V = normalize(cameraPosition.sub(positionWorld)).toVar();
    const c = o.color.toVar();
    const through = float(1).sub(o.thick).mul(0.42).toVar();
    const warm = vec3(1.35, 1.25, 0.55);
    // Light bouncing between leaves keeps the inside of a crown green instead of black.
    const open = o.open.toVar();
    const soft = vec3(open)
      .div(vec3(1).sub(c.mul(1.5).min(0.85).mul(float(1).sub(open))))
      .toVar();
    const front = room.volume.irradiance(at, toHouse(N)).mul(soft).toVar();
    const back = room.volume.irradiance(at, toHouse(N.negate())).mul(soft).toVar();
    const sun = sky.light.mul(o.seen ?? sky.shadows.visibility(L, 0.006)).toVar();
    const nl = dot(N, L).toVar();
    const lit = c.mul(float(1).sub(through)).mul(front.add(sun.mul(max(nl, 0))));
    const glow = c
      .mul(warm)
      .mul(through)
      .mul(back.add(sun.mul(max(nl.negate(), 0))))
      .mul(o.glow ?? 1);
    const H = normalize(L.add(V));
    const nh = clamp(dot(N, H), 0, 1);
    const nv = clamp(dot(N, V), 0.05, 1);
    const a2 = 0.0625;
    const dd = nh
      .mul(nh)
      .mul(a2 - 1)
      .add(1);
    const fres = float(0.032).add(
      float(0.968).mul(
        float(1)
          .sub(clamp(dot(V, H), 0, 1))
          .pow(5),
      ),
    );
    const shine = sun
      .mul(max(nl, 0))
      .mul(fres)
      .mul(float(a2).div(dd.mul(dd).mul(Math.PI)))
      .mul(0.25)
      .div(max(mix(nl, 1, 0.3).mul(nv), 0.08));
    const rim = front.mul(float(0.028).add(float(0.22).mul(float(1).sub(nv).pow(5))));
    return vec4(
      lit
        .add(glow)
        .add(rim.mul(o.gloss ?? 1))
        .div(Math.PI)
        .add(shine.mul(o.gloss ?? 1)),
      1,
    );
  })();

/** Twigs in one row of the picture that says where they go. */
const ROW = 512;
/** How often the bunch of a plant is drawn. More often means a smaller bunch. Not all kinds come out even, and what is left over is wasted, so the waste stays small. */
function bunch(info: Info) {
  const all = info.batches;
  const tris = all.reduce((n, b) => n + b.count * b.lods[0], 0);
  let best = 1;
  for (const t of new Set(all.flatMap(b => [1, 2, 3, 4].map(k => Math.ceil(b.count / k))))) {
    const size = all.reduce((n, b) => n + Math.ceil(b.count / t) * b.lods[0], 0);
    if (size * t <= tris * (tris < 1e5 ? 1.5 : 1.12) && t > best) best = t;
  }
  return best;
}

export class Plants {
  readonly group = new THREE.Group();
  private species = new Map<string, Promise<Species>>();
  private standing: {
    s: Species;
    at: THREE.Vector3;
    size: number;
    now: THREE.Mesh;
    next: THREE.Mesh;
    shade: THREE.Mesh;
    wood?: THREE.Mesh;
    share: Share;
    dim: Share;
    level: number;
  }[] = [];
  private pictures = new Map<string, Promise<Painted>>();
  triangles = 0;
  private blurry: (() => Promise<unknown>)[] | null = [];
  /** Loads the sharp leaf pictures, once the visitor can walk. */
  sharpen() {
    const now = this.blurry ?? [];
    this.blurry = null;
    return Promise.all(now.map(f => f()));
  }

  constructor(
    private base: string,
    private sky: Sky,
    private room: Room,
    private wind: Wind,
    private bark: (id: string) => Promise<THREE.Material>,
    private loader?: KTX2Loader,
    private detail = 1,
  ) {}

  private load(id: string) {
    if (!this.species.has(id)) this.species.set(id, this.read(id));
    return this.species.get(id)!;
  }

  private async read(id: string): Promise<Species> {
    const [info, lists] = await Promise.all([
      load(`${this.base}/${id}/plant.json`).then(r => r.json()) as Promise<Info>,
      readPlant(`${this.base}/${id}/plant.bin`),
    ]);
    const get = (k: string) => {
      const { data, size } = lists[k];
      return { data: data.slice(), size };
    }; // several shapes may share their numbers
    const spun = (k: string) => {
      const a = get(k);
      for (let i = 0; i < a.data.length; i += a.size) {
        const y = a.data[i + 1];
        a.data[i + 1] = a.data[i + 2];
        a.data[i + 2] = -y;
      }
      return a;
    }; // house axes to three axes
    // One buffer per shape. WebGPU allows only eight in total.
    const weave = (parts: Record<string, { data: any; size: number }>) => {
      const list = Object.entries(parts);
      const stride = list.reduce((n, [, a]) => n + a.size, 0);
      const count = list[0][1].data.length / list[0][1].size;
      const out = new Float32Array(stride * count);
      let o = 0;
      const made: Record<string, THREE.InterleavedBufferAttribute> = {};
      const buf = new THREE.InterleavedBuffer(out, stride);
      for (const [k, a] of list) {
        for (let i = 0; i < count; i++)
          for (let c = 0; c < a.size; c++) out[i * stride + o + c] = a.data[i * a.size + c];
        made[k] = new THREE.InterleavedBufferAttribute(buf, a.size, o);
        o += a.size;
      }
      return made;
    };
    const shape = (k: string, more: string[]) => {
      const g = new THREE.BufferGeometry();
      const index = get(`${k}.index`);
      for (const [n, a] of Object.entries(
        weave({
          position: spun(`${k}.position`),
          normal: spun(`${k}.normal`),
          uv: get(`${k}.uv`),
          ...Object.fromEntries(more.map(m => [m, get(`${k}.${m}`)])),
        }),
      ))
        g.setAttribute(n, a as any);
      g.setIndex(new THREE.BufferAttribute(index.data, 1));
      return g;
    };
    // A plant has up to twenty kinds of twigs, and every kind in its own draw call costs more time than drawing it. So one shape holds a bunch
    // with some of every kind, more of the common ones, and is drawn many times. Where each twig goes stands in a picture, which holds four colors per twig.
    const total = info.batches.reduce((n, b) => n + b.count, 0);
    const rows = Math.ceil(total / ROW);
    const where = new Float32Array(rows * ROW * 16);
    const turns = bunch(info);
    const starts: number[] = [];
    let start = 0;
    for (const b of info.batches) {
      const [offset, turn, flex, look] = [
        spun(`${b.name}.offset`),
        spun(`${b.name}.turn`),
        get(`${b.name}.flex`),
        get(`${b.name}.look`),
      ];
      starts.push(start);
      for (let i = 0; i < b.count; i++, start++)
        [offset, turn, flex, look].forEach((a, k) => {
          for (let c = 0; c < a.size; c++) where[start * 16 + k * 4 + c] = a.data[i * a.size + c];
        });
    }
    const map = new THREE.DataTexture(where, ROW * 4, rows, THREE.RGBAFormat, THREE.FloatType);
    map.name = `${id} twigs`;
    map.needsUpdate = true;
    const lods = info.batches[0].lods.map((_, lod) => {
      const kinds = info.batches.map((b, i) => {
        const k = `${b.name}.lod${Math.min(lod, b.lods.length - 1)}`;
        return {
          b,
          start: starts[i],
          each: Math.ceil(b.count / turns),
          index: get(`${k}.index`).data,
          parts: {
            position: spun(`${k}.position`),
            normal: spun(`${k}.normal`),
            uv: get(`${k}.uv`),
            color: get(`${k}.color`),
            sway: get(`${k}.sway`),
          } as Record<string, { data: any; size: number }>,
        };
      });
      const points = kinds.reduce((n, q) => n + (q.each * q.parts.position.data.length) / 3, 0);
      const corners = kinds.reduce((n, q) => n + q.each * q.index.length, 0);
      const index = new Uint32Array(corners);
      const slot = new Float32Array(points * 4);
      const all: Record<string, { data: Float32Array; size: number }> = Object.fromEntries(
        Object.entries(kinds[0].parts).map(([k, a]) => [k, { data: new Float32Array(points * a.size), size: a.size }]),
      );
      let v = 0;
      let n = 0;
      for (const { b, start, each, index: ix, parts } of kinds)
        for (let s = 0; s < each; s++) {
          const count = parts.position.data.length / 3;
          for (const [k, a] of Object.entries(parts)) all[k].data.set(a.data, v * a.size);
          for (let i = 0; i < ix.length; i++) index[n++] = v + ix[i];
          for (let i = 0; i < count; i++, v++) {
            slot[v * 4] = start + s;
            slot[v * 4 + 1] = each;
            slot[v * 4 + 2] = (s + 0.5) / b.count;
            slot[v * 4 + 3] = each / b.count;
          }
        }
      const g = new THREE.BufferGeometry();
      for (const [k, a] of Object.entries(weave({ ...all, slot: { data: slot, size: 4 } })))
        g.setAttribute(k, a as any);
      g.setIndex(new THREE.BufferAttribute(points < 65536 ? Uint16Array.from(index) : index, 1));
      return g;
    });
    const s: Species = {
      info,
      lods,
      turns,
      wood: [],
      leaf: this.leafMaterial(info, map, info.leafmap ? await this.picture(info.leafmap) : null),
    };
    if (info.wood) {
      s.wood = ['wood', 'wood.lod1', 'wood.lod2'].filter(k => lists[`${k}.index`]).map(k => shape(k, ['flex']));
      s.bark = await this.barkMaterial(info);
    }
    return s;
  }

  /** Leaves painted on one shared picture, and which way they bend. */
  private picture(name: string) {
    let p = this.pictures.get(name);
    if (p) return p;
    const open = (f: string) =>
      this.loader!.loadAsync(`${this.base}/${name}/${f}.ktx2`).then(t => {
        t.anisotropy = 4;
        return t;
      });
    this.pictures.set(
      name,
      (p = load(`${this.base}/${name}/leaves.json`)
        .then(r => r.json())
        .then(async (has: string[]) => {
          const small = has.includes('leaves-small') ? '-small' : '';
          const [color, shape] = await Promise.all([
            open(`leaves${small}`),
            has.includes('leaves-shape') ? open(`leaves-shape${small}`) : null,
          ]);
          const made: Painted = { color, shape, nodes: { color: [], shape: [] } };
          const sharpen = () =>
            Promise.all(
              (['color', 'shape'] as const).map(async k => {
                const old = made[k];
                if (!old) return;
                const t = await open(k === 'color' ? 'leaves' : 'leaves-shape');
                made[k] = t;
                for (const n of made.nodes[k]) n.value = t;
                stir();
                old.dispose();
              }),
            );
          if (small) {
            if (this.blurry) this.blurry.push(sharpen);
            else sharpen().catch(e => console.warn('Leaves stay soft:', e.message));
          }
          return made;
        })),
    );
    return p;
  }

  private rootAndRise(info: Info, own: Own, local: any) {
    const root = modelWorldMatrix.mul(vec4(0, 0, 0, 1)).xyz;
    return { root, rise: clamp(local.y.div(own('height', info.height)), 0, 1.2) };
  }

  private firsts = new Map<string, THREE.Material>();
  private leafMaterial(info: Info, map: THREE.Texture, painted: Painted | null) {
    const give = new Lender();
    const own: Own = (name, v) => give.number(name, () => v);
    const twigs = give.picture('twigs', () => map);
    const done = () => still(give.settle(m, [info.leafmap, info.airy, !!info.under].join(), this.firsts));
    loose(info, own);
    own('height', info.height);
    own('gloss', info.gloss ?? 1);
    if (info.under) own('under', new THREE.Vector3(...(info.under as [number, number, number]))); // everything has to be known before the shader is written
    const m: any = new THREE.NodeMaterial();
    m.side = THREE.DoubleSide;
    m.shadowSide = THREE.DoubleSide;
    m.name = `${info.id}-leaves`;
    const slot = attribute('slot', 'vec4');
    const turnNo = instanceIndex.toFloat();
    const twig = tsl.int(slot.x.add(slot.y.mul(turnNo)).add(0.5)).toVar();
    const row = twig.div(ROW);
    const first = twig.sub(row.mul(ROW)).mul(4);
    const read = (k: number) => twigs.load(tsl.ivec2(first.add(k), row)).toVar();
    const offset = read(0).xyz;
    const q = read(1);
    const flex = read(2);
    const look = read(3);
    const sway = attribute('sway', 'vec4');
    const share = tsl.own(1).onObjectUpdate(({ object }: any) => object.userData.share?.value ?? 1);
    // When a far plant shows fewer sprigs, each one grows to fill the gap.
    const wide = share.pow(own('fill', -(info.fill ?? 0.45)));
    // Twigs are numbered from 0 to 1 within their kind, and a plant shows those below its share. While it changes to a simpler version, both are drawn: the old
    // one (skip below zero) for the first twigs, the new one for the others. So twigs change one by one.
    const skip = tsl.own(0).onObjectUpdate(({ object }: any) => object.userData.skip ?? 0);
    const rank = slot.z.add(slot.w.mul(turnNo));
    const least = skip.max(0);
    const most = skip.lessThan(0).select(skip.negate(), share).min(1);
    const shown = rank.greaterThanEqual(least).and(rank.lessThan(most)).select(float(1), float(0));
    m.positionNode = Fn(() => {
      const shaped = turn(q, positionGeometry.mul(look.x).mul(wide).mul(shown)).toVar();
      const local = offset.add(shaped).toVar();
      const { root, rise } = this.rootAndRise(info, own, local);
      const facing = modelWorldMatrix.mul(vec4(turn(q, normalGeometry), 0)).xyz;
      return local.add(
        this.wind.toLocal(
          this.wind.move(
            root,
            modelWorldMatrix.mul(vec4(offset, 1)).xyz,
            rise,
            flex,
            sway,
            facing,
            look.w,
            loose(info, own),
          ),
        ),
      );
    })();
    const n = varying(modelWorldMatrix.mul(vec4(turn(q, normalGeometry), 0)).xyz);
    const tone = varying(mix(0.86, 1.14, look.z));
    const open = varying(look.y);
    const way = varying(sway);
    const tint = varying(attribute('color', 'vec3'));
    const t = uv(0);
    const rib = smoothstep(0.07, 0.0, abs(t.x.sub(0.5))).mul(0.22);
    const veins = smoothstep(
      0.75,
      1,
      abs(
        t.y
          .mul(7)
          .sub(abs(t.x.sub(0.5)).mul(5))
          .fract()
          .sub(0.5),
      ).mul(2),
    ).mul(0.1);
    const color = tint.mul(tone).mul(
      float(1).add(
        rib
          .add(veins)
          .mul(float(1).sub(way.w))
          .mul(smoothstep(0, 0.02, way.y)),
      ),
    );
    if (!painted) {
      m.fragmentNode = foliage(this.sky, this.room, {
        color,
        normal: normalize(n).mul(faceDirection),
        open,
        thick: way.w,
      });
      return done();
    }
    // The picture starts at the bottom, textures at the top. Stems have no picture: their uv is below zero.
    const has = t.x.greaterThan(-0.001);
    const at = vec2(t.x.max(0), t.y.max(0).oneMinus());
    const leaf = texture(painted.color, at);
    const c = info.airy ? leaf.bias(-0.7) : leaf;
    const cover = has.select(c.a, float(1));
    painted.nodes.color.push(leaf);
    m.maskShadowNode = cover.greaterThan(info.airy ? 0.35 : 0.5);
    m.alphaToCoverage = true;
    m.transparent = false;
    const bend = painted.shape && texture(painted.shape, at);
    if (bend) painted.nodes.shape.push(bend);
    m.fragmentNode = Fn(() => {
      const edge = cover.sub(0.5).div(fwidth(cover).max(0.0001)).add(0.5).clamp(0, 1);
      const a = (info.airy ? edge.min(cover.mul(1.3)).max(cover.sub(0.12)) : edge).clamp(0, 1).toVar();
      const back = faceDirection.lessThan(0);
      const N = normalize(n).toVar();
      const light = open.toVar();
      const skin = tint
        .mul(tone)
        .mul(has.select(c.rgb, vec3(1)))
        .toVar();
      if (bend) {
        const q = bend;
        const px = dFdx(positionWorld);
        const py = dFdy(positionWorld);
        const ux = dFdx(t);
        const uy = dFdy(t);
        const way2 = sign(ux.x.mul(uy.y).sub(uy.x.mul(ux.y)));
        const right = px.mul(uy.y).sub(py.mul(ux.y)).mul(way2).toVar();
        const up = py.mul(ux.x).sub(px.mul(uy.x)).mul(way2).toVar();
        const x = q.r.mul(2).sub(1);
        const y = q.g.mul(2).sub(1);
        const z = sqrt(clamp(float(1).sub(x.mul(x)).sub(y.mul(y)), 0.04, 1));
        const bent = normalize(
          right
            .div(right.length().max(1e-9))
            .mul(x)
            .add(up.div(up.length().max(1e-9)).mul(y))
            .add(N.mul(z)),
        );
        N.assign(has.select(bent, N));
        light.mulAssign(has.select(q.b, float(1)));
      }
      Discard(a.lessThan(0.15));
      if (info.under)
        skin.mulAssign(
          back.select(own('under', new THREE.Vector3(...(info.under as [number, number, number]))), vec3(1)),
        );
      return vec4(
        foliage(this.sky, this.room, {
          color: skin,
          normal: N.mul(faceDirection),
          open: light,
          thick: way.w,
          gloss: own('gloss', info.gloss ?? 1),
          seen: this.sky.shadows.quick(this.sky.shadows.uDir),
        }).rgb,
        a,
      );
    })();
    return done();
  }

  private async barkMaterial(info: Info) {
    const m: any = (await this.bark(info.wood!.material)).clone();
    const flex = attribute('flex', 'vec4');
    const made: Record<string, any> = {};
    const own: Own = (name, v) => (made[name] ??= tsl.own(v));
    m.positionNode = Fn(() => {
      const { root, rise } = this.rootAndRise(info, own, positionGeometry);
      return positionGeometry.add(
        this.wind.toLocal(
          this.wind.move(
            root,
            modelWorldMatrix.mul(vec4(positionGeometry, 1)).xyz,
            rise,
            flex,
            vec4(0),
            vec3(0),
            float(0),
            stiff(info, own),
          ),
        ),
      );
    })();
    return still(m);
  }

  async add(p: Placement) {
    const s = await this.load(p.plant);
    const at = toThree(p.position);
    const size = p.scale ?? 1;
    const share: Share = { value: 1 };
    const dim: Share = { value: 1 };
    const g = new THREE.Group();
    g.position.copy(at);
    g.rotation.y = THREE.MathUtils.degToRad(p.rotation ?? 0);
    g.scale.setScalar(size);
    const ball = new THREE.Sphere(
      new THREE.Vector3(0, s.info.height / 2, 0),
      Math.hypot(s.info.height / 2, s.info.radius) + 0.3,
    );
    const twigs = (lod: number, use = share) => {
      const geo = new THREE.InstancedBufferGeometry();
      this.dress(geo, s, lod);
      geo.instanceCount = s.turns;
      geo.boundingSphere = ball;
      const mesh = new THREE.Mesh(geo, s.leaf);
      mesh.castShadow = true;
      mesh.userData = { share: use, skip: 0, role: 'plant' };
      g.add(mesh);
      return mesh;
    };
    const now = twigs(0);
    const next = twigs(1);
    const shade = twigs(2, dim);
    shade.layers.set(SHADE_LAYER);
    let wood: THREE.Mesh | undefined;
    if (s.wood.length) {
      for (const w of s.wood) w.boundingSphere = ball;
      wood = new THREE.Mesh(s.wood[0], s.bark!);
      wood.castShadow = true;
      wood.userData.role = 'plant';
      g.add(wood);
    }
    for (const o of g.children) o.userData.tall = s.info.height * size;
    this.group.add(g);
    g.updateMatrixWorld(true);
    const w = s.info.radius * size + 0.3;
    const box = new THREE.Box3(
      new THREE.Vector3(at.x - w, at.y - 0.3, at.z - w),
      new THREE.Vector3(at.x + w, at.y + s.info.height * size + 0.3, at.z + w),
    );
    g.traverse(o => {
      o.userData.spot = { zones: ['outside'], box, size: 1e3, pad: 0 } satisfies Spot;
    });
    this.standing.push({ s, at, size, now, next, shade, wood, share, dim, level: 0 });
  }

  private dress(geo: THREE.InstancedBufferGeometry, s: Species, lod: number) {
    const shape = s.lods[Math.min(lod, s.lods.length - 1)];
    for (const [k, a] of Object.entries(shape.attributes)) geo.setAttribute(k, a as any);
    geo.setIndex(shape.index);
  }

  private crate = new THREE.Box3();
  /** Skips plants nobody can see. Tall trees stay: their shadows reach past the house. */
  cover(hidden: (b: THREE.Box3) => boolean) {
    for (const t of this.standing) {
      const { height, radius } = t.s.info;
      if (height * t.size > 4) continue;
      const w = radius * t.size + 0.3;
      this.crate.min.set(t.at.x - w, t.at.y - 0.3, t.at.z - w);
      this.crate.max.set(t.at.x + w, t.at.y + height * t.size + 0.3, t.at.z + w);
      t.now.parent!.visible = !hidden(this.crate);
    }
  }
  /** Simplifies and thins far plants a few twigs at a time, so nothing pops. */
  update(eye: THREE.Vector3) {
    this.triangles = 0;
    for (const t of this.standing) {
      const { info } = t.s;
      const own = info.steps;
      const {
        lod: [a, b],
        thin: [from, to, least],
      } = own ?? { lod: [5, 22], thin: [12, 72, 0.22] };
      const d =
        Math.max(0, Math.hypot(eye.x - t.at.x, eye.z - t.at.z) - info.radius * t.size) /
        this.detail /
        (own ? 1 : Math.max(0.35, Math.min(1, info.height / 4)));
      // old: share of twigs that still show the old version. It falls over the last third before each step.
      const level = d < a ? 0 : d < b ? 1 : 2;
      const end = level ? b : a;
      const old = level === 2 ? 1 : THREE.MathUtils.clamp((end - d) / (end / 3), 0, 1);
      const share = THREE.MathUtils.clamp(1 - (d - from) / (to - from), least, 1);
      // The sun sees fewer, wider twigs, except right around the visitor, where the shadow of a single leaf shows.
      const fine = (d < 3 && info.height < 12) || d < 1;
      const few = info.leafmap ? 0.4 : 1;
      t.share.value = share;
      t.dim.value = share * few;
      const { now, next, shade } = t;
      const { turns } = t.s;
      const one = now.geometry as THREE.InstancedBufferGeometry;
      const two = next.geometry as THREE.InstancedBufferGeometry;
      const m = share * old;
      const calls = (v: number) => Math.min(turns, Math.max(1, Math.ceil(turns * v)));
      if (level !== t.level) {
        this.dress(one, t.s, level);
        this.dress(two, t.s, Math.min(2, level + 1));
      }
      now.visible = m > 0;
      one.instanceCount = calls(m);
      now.userData.skip = -m;
      next.visible = m < share;
      two.instanceCount = calls(share);
      next.userData.skip = m;
      now.castShadow = next.castShadow = fine;
      shade.castShadow = !fine;
      (shade.geometry as THREE.InstancedBufferGeometry).instanceCount = calls(share * few);
      this.triangles +=
        ((now.visible ? one.instanceCount * one.index!.count : 0) +
          (next.visible ? two.instanceCount * two.index!.count : 0)) /
        3;
      t.level = level;
      if (t.wood) {
        const w = t.s.wood[Math.min(level + (old < 0.5 ? 1 : 0), t.s.wood.length - 1)];
        if (t.wood.geometry !== w) t.wood.geometry = w;
        this.triangles += w.index!.count / 3;
      }
    }
  }
}
