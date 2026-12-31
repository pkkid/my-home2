// Hundreds of materials are built the same way and differ only in their numbers, pictures, and room. three.js would still write a shader for
// each of them, which takes a few milliseconds every time, twice per material, and gives the same text again. Here the first one of a
// kind writes the shader with blanks in it, and the others lend it their own things when they are drawn.
import * as THREE from 'three/webgpu';
import { cubeTexture } from 'three/tsl';
import type { ProbeVolume } from './layers';
import { irradiance } from './layers';
import type { Room } from './materials';
import { boxProject, ReflectionProbe } from './reflections';
import { tsl } from './tsl';
const { float, materialEnvRotation, own, texture, texture3D } = tsl;

type Lent = Record<string, () => any>;

export class Lender {
  /** Lets every material write its own shader, to check that borrowed ones say the same. */
  static alone = false;
  /** What this material puts into the blanks. */
  readonly things: Lent = {};
  /** What came out in the end. */
  material: THREE.Material | null = null;
  private nodes = new Map<string, any>();
  private closed = false;

  private blank(name: string, get: () => any, make: (first: any) => any) {
    let n = this.nodes.get(name);
    if (n) return n;
    if (this.closed) throw new Error(`${name} is lent too late`);
    this.things[name] = get;
    n = make(get());
    n.onObjectUpdate(({ material, renderer }: any) =>
      (material.userData.lent ?? renderer._currentSourceMaterial.userData.lent)[name](),
    );
    this.nodes.set(name, n);
    return n; // the maps of the sun use a material of their own
  }
  /** A number, a color, or a direction. */
  number(name: string, get: () => any) {
    return this.blank(name, get, first => own(first));
  }
  /** A picture. It must not merge with others that happen to show the same at first. */
  picture(name: string, get: () => THREE.Texture, at: any = null) {
    return this.blank(name, get, first => {
      const n = texture(first, at);
      n.mergeable = false;
      return n;
    });
  }

  /** A room whose light and reflections are lent. */
  room(name: string, r: Room): Room {
    const number = (n: string, node: any) => this.number(`${name}.${n}`, () => node.value);
    const v = r.volume;
    const p = r.probe;
    const volume = {
      irradiance: (at: any, n: any, even?: any) =>
        irradiance(
          {
            min: number('min', v.min),
            max: number('max', v.max),
            count: number('count', v.count),
            map: this.blank(
              `${name}.map`,
              () => v.map,
              first => {
                const n = texture3D(first);
                n.mergeable = false;
                return n;
              },
            ),
          },
          at,
          n,
          even,
        ),
    };
    const probe = {
      radiance: (rough: any, way: any = ReflectionProbe.way(rough)) => {
        const { box } = p;
        const dir = box
          ? boxProject(
              way,
              number('mid', box.mid),
              number('size', box.size),
              number('eye', box.center),
              number('roof', box.roof),
            )
          : way;
        const cube = this.blank(
          `${name}.probe`,
          () => p.texture,
          first => {
            const n: any = cubeTexture(first as any);
            n.mergeable = false;
            return n;
          },
        );
        const sharp = float(rough).clamp();
        return cube.sample(materialEnvRotation.mul(dir)).level(
          this.number(`${name}.dull`, () => (p.texture as any).mipmaps.length - 1)
            .mul(sharp)
            .mul(float(2).sub(sharp)),
        ).rgb; // as in three's PMREMNode
      },
    };
    return {
      name,
      indoor: r.indoor,
      volume: volume as unknown as ProbeVolume,
      probe: probe as unknown as ReflectionProbe,
      lo: number('lo', r.lo),
      hi: number('hi', r.hi),
      rim: r.rim && {
        lo: this.number(`${name}.rim.lo`, () => r.rim!.lo),
        hi: this.number(`${name}.rim.hi`, () => r.rim!.hi),
      },
    };
  }

  /** The material itself, or a cheap one that borrows the shader of the first of its kind. kind: everything that changes the text of the shader. */
  settle(m: THREE.Material, kind: string, first: Map<string, THREE.Material>) {
    return (this.material = this.finish(m, kind, first));
  }
  private finish(m: THREE.Material, kind: string, first: Map<string, THREE.Material>): THREE.Material {
    this.closed = true;
    kind += `|${Object.keys(this.things)}`;
    m.userData.lent = this.things;
    if (Lender.alone) return m;
    const model = first.get(kind);
    if (!model) {
      first.set(kind, m);
      return m;
    }
    const q: any = new (THREE as any).NodeMaterialInstance(model);
    const from: any = m;
    delete q.reflection;
    q.isNodeMaterial = true; // or three goes through all nodes of every thing to find out whether they are its own
    for (const k of ['name', 'roughness', 'metalness', 'color']) if (k in from) q[k] = from[k];
    q.userData = m.userData;
    return q;
  }
}
