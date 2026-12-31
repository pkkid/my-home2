// The small things of the house: every visitor can take one, carry it around, and put it down somewhere else. There are nearly two hundred of them, and nearly all lie where they belong, so
// they stay joined with the rest of their room (web/tools/squeeze.mjs puts the triangles of each side by side) until somebody takes one. Then it is cut out and becomes a thing like a drink
// or a remote, see carry.ts. Once it is home again, it goes back into its room. What can be taken is listed in asset.json, as "hold".
import * as THREE from 'three/webgpu';
import { STILL_LAYER } from './camera-layers';
import { upright, type CarryConfig, type Thing } from './carry';
import { toThree } from './coords';
import type { Room } from './materials';
import type { Spot } from './sight';
import { moved, steps, touch } from './still';
import type { Usable, World } from './world';

export interface SmallConfig {
  item: string;
  kind: 'thing' | 'book' | 'armful' | 'soft' | 'lying';
  say: string;
  room: string;
  at: number[];
  turn: number;
  height: number;
  chunk: string;
  /** How it leans at home, as a quaternion in the axes of Blender. */
  lean?: number[];
  built?: CarryConfig['built'];
}
/** What belongs to one thing: a part of a joined shape, or all of one of its own. from, to: in its list of corners. low, high: its points. */
interface Piece {
  mesh: THREE.Mesh;
  whole: boolean;
  from: number;
  to: number;
  low: number;
  high: number;
  was: ArrayLike<number> | null;
  mask: number;
}
interface Cut {
  thing: Thing;
  pieces: Piece[];
  meshes: THREE.Mesh[];
  steps: number[];
  room: Room | null;
  idle: number;
  /** Its room was put together anew without it, so it stays by itself. */
  alone?: boolean;
}

const REACH = 1.75;
const REST = 0.35;
const BEHIND = 0.35;
const SETTLED = 1.5; // from how close one can take it, for how long one has to look at it before the hint shows, how far behind it something else may be to come first, and seconds until it goes back into its room
const DOWN = new THREE.Vector3(0, -9999, 0);
const p = new THREE.Vector3();

export class Small {
  private cfgs = new Map<string, SmallConfig>();
  private pieces = new Map<string, Piece[]>();
  private on = new Map<THREE.Object3D, { item: string; low: number; high: number }[]>();
  private cuts = new Map<string, Cut>();
  private ours = new WeakMap<THREE.Object3D, string>();
  private gaze = { item: '', since: 0 };
  private hidden = '';
  constructor(private world: World) {}

  /** Finds the small things in the shapes of a room that has just arrived. */
  learn(list: SmallConfig[], meshes: THREE.Mesh[]) {
    for (const q of list) this.cfgs.set(q.item, q);
    if (!list.length) return;
    for (const mesh of meshes) {
      const index = mesh.geometry.index;
      const { parent } = mesh;
      const own = mesh.userData.cuts;
      const cuts = (own ?? parent?.userData.cuts) as [string, ...number[][]] | undefined;
      if (!index || mesh.userData.role === 'blocker') continue;
      const add = (item: string, from: number, to: number, whole: boolean) => {
        if (to <= from) return;
        let low = Infinity;
        let high = 0;
        if (whole) {
          low = 0;
          high = mesh.geometry.getAttribute('position').count;
        } else
          for (let i = from; i < to; i++) {
            const v = index.array[i];
            if (v < low) low = v;
            if (v >= high) high = v + 1;
          }
        const q: Piece = { mesh, whole, from, to, low, high, was: null, mask: 0 };
        this.pieces.set(item, [...(this.pieces.get(item) ?? []), q]);
        this.on.set(mesh, [...(this.on.get(mesh) ?? []), { item, low, high }]);
      };
      if (cuts) {
        const counts = cuts[
          own ? 1 : 1 + parent!.children.filter(c => (c as THREE.Mesh).isMesh).indexOf(mesh)
        ] as number[];
        let at = 0;
        cuts[0].split(' ').forEach((item, i) => {
          const n = (counts[i] ?? 0) * 3;
          if (this.cfgs.has(item)) add(item, at, at + n, false);
          at += n;
        });
        continue;
      }
      for (let o: THREE.Object3D | null = mesh; o; o = o.parent) {
        const item = String(o.userData.name ?? o.name).split('/')[0];
        if (this.cfgs.has(item)) {
          add(item, 0, index.count, true);
          break;
        }
      }
    }
  }
  /** Which triangles of a mesh belong to things that can be taken, for the joined shadows of the room. */
  spans = (mesh: THREE.Mesh) =>
    (this.on.get(mesh) ?? []).map(({ item }) => {
      const q = this.pieces.get(item)!.find(q => q.mesh === mesh)!;
      return { item, from: q.from, to: q.to };
    });
  knows(item: string) {
    return this.cfgs.has(item);
  }
  /** The small thing at this point of a mesh. */
  item(o: THREE.Object3D, vertex: number) {
    return this.ours.get(o) ?? this.on.get(o)?.find(q => vertex >= q.low && vertex < q.high)?.item ?? null;
  }

  /** What one can do with the thing in the middle of the view. Doors, seats, and switches right behind it come first. */
  offer(
    o: THREE.Object3D,
    vertex: number,
    at: THREE.Vector3,
    behind: (o: THREE.Object3D, at: THREE.Vector3) => Usable | null,
  ): Usable | null {
    const { carry, picker, eyes } = this.world;
    const item = this.item(o, vertex);
    if (!item) return null;
    const now = performance.now() / 1000;
    const { gaze } = this;
    if (gaze.item !== item || now - gaze.since > 1e3) {
      gaze.item = item;
      gaze.since = now;
    }
    const eye = eyes.getWorldPosition(new THREE.Vector3());
    const far = eye.distanceTo(at);
    const way = at.clone().sub(eye).normalize();
    const was = picker.without;
    this.hidden = item;
    picker.without = (q, v) => !!was?.(q, v) || this.item(q, v) === this.hidden;
    const s = picker.aim(new THREE.Ray(eye, way), far + BEHIND);
    picker.without = was;
    const back = s && !this.item(s.object, s.vertex) ? behind(s.object, s.point) : null;
    const cfg = this.cfgs.get(item)!;
    const t = this.cuts.get(item)?.thing;
    const take =
      carry.held || carry.busy || far > REACH || (t && (t.holder >= 0 || !t.root.visible))
        ? null
        : {
            label: `Take ${/^[A-Z][a-z]/.test(cfg.say) ? '' : 'the '}${cfg.say}`,
            use: () => {
              const t = this.cut(item);
              if (t) carry.take(t);
            },
          };
    if (back) return { ...back, also: () => back.also?.() ?? take };
    return (
      take && {
        label: () => take.label,
        use: take.use,
        reach: REACH + 0.05,
        silent: () => performance.now() / 1000 - gaze.since < REST,
      }
    );
  }

  /** The thing by itself, cut out of its room if it still is a part of it. Null while its room is on its way. */
  cut(item: string): Thing | null {
    const had = this.cuts.get(item);
    if (had) return had.thing;
    const { world } = this;
    const cfg = this.cfgs.get(item);
    const pieces = this.pieces.get(item);
    const kept = cfg && world.kept.get(cfg.chunk);
    if (!cfg || !pieces || !kept) return null;
    const box = new THREE.Group();
    box.name = item;
    kept.group.add(box);
    box.updateWorldMatrix(true, false);
    const back = box.matrixWorld.clone().invert();
    const meshes = pieces.map(q => {
      const { mesh: m } = q;
      const one = new THREE.Mesh(q.whole ? m.geometry : slice(m.geometry, q), m.material);
      const s = m.userData.spot as Spot | undefined;
      const { cuts: _, ...rest } = m.userData;
      one.name = `${item}/cut`;
      one.userData = { ...rest, name: one.name, material: (m.material as THREE.Material).userData.id };
      m.updateWorldMatrix(true, false);
      back.clone().multiply(m.matrixWorld).decompose(one.position, one.quaternion, one.scale);
      one.receiveShadow = m.receiveShadow;
      one.castShadow = m.castShadow || m.layers.isEnabled(STILL_LAYER);
      one.renderOrder = m.renderOrder;
      one.geometry.computeBoundingBox();
      one.geometry.computeBoundingSphere();
      if (s) {
        const b = one.geometry.boundingBox!.clone().applyMatrix4(m.matrixWorld);
        one.userData.spot = { zones: [...s.zones], box: b, size: b.getSize(p).length() / 2, pad: 0 } satisfies Spot;
      }
      box.add(one);
      this.ours.set(one, item);
      return one;
    });
    const made: CarryConfig = { ...cfg, parts: [item] };
    const thing = world.carry.add(made, () => box, kept.group);
    const it: Cut = { thing, pieces, meshes, steps: pieces.map(q => steps(q.mesh)), room: null, idle: 0 };
    this.cuts.set(item, it);
    thing.wear = r => this.wear(it, r, item);
    this.hide(item, cfg.chunk, pieces, true);
    return thing;
  }
  /** It is home again and becomes a part of its room. */
  private join(item: string) {
    const c = this.cuts.get(item)!;
    const { carry, picker, kept } = this.world;
    const i = carry.things.indexOf(c.thing);
    if (i >= 0) carry.things.splice(i, 1);
    picker.remove(c.thing.root);
    c.thing.root.removeFromParent();
    c.meshes.forEach((m, i) => {
      if (!c.pieces[i].whole) m.geometry.dispose();
    });
    this.cuts.delete(item);
    const { chunk } = this.cfgs.get(item)!;
    if (kept.has(chunk)) this.hide(item, chunk, c.pieces, false);
  }
  /** Takes it out of what is drawn, looked at, and bumped into, or puts it back. */
  private hide(item: string, chunk: string, pieces: Piece[], on: boolean) {
    const { picker, kept, sky } = this.world;
    const k = kept.get(chunk)!;
    for (const q of pieces) {
      const { mesh, from, to, low, high } = q;
      if (q.whole) {
        if (on) {
          q.mask = mesh.layers.mask;
          mesh.layers.mask = 0;
        } else mesh.layers.mask = q.mask;
      } else blank(mesh.geometry.index!, from, to, on, q);
      moved(mesh);
      picker.hole(mesh, low, high, on);
      if (k.firm && k.fixed.includes(mesh)) {
        let at = 0;
        for (const m of k.fixed) {
          if (m === mesh) break;
          at += m.geometry.getAttribute('position').count;
        }
        sink(
          k.firm.bvh.geometry.getAttribute('position') as THREE.BufferAttribute,
          at,
          mesh,
          low,
          high,
          on,
          mesh.matrixWorld,
        );
      }
    }
    for (const m of k.shades)
      for (const s of (m.userData.spans ?? []) as {
        item: string;
        from: number;
        to: number;
        was: ArrayLike<number> | null;
      }[])
        if (s.item === item) blank(m.geometry.index!, s.from, s.to, on, s);
    sky.shadows.touch();
  }

  /** At home and in rooms next to its own light, it looks as in its room. Elsewhere it takes the light of the room it is in. */
  private wear(c: Cut, room: Room, item: string) {
    if (c.room === room) return;
    c.room = room;
    const home = this.world.plan.roomOf(this.cfgs.get(item)!.room);
    c.meshes.forEach((m, i) => {
      const own = c.pieces[i].mesh.material as THREE.Material;
      if (room === home) {
        m.material = own;
        moved(m);
        return;
      }
      void this.world.materials
        .get(m.userData.material, { atlas: null, room, tag: m.userData.tend ? item : undefined })
        .then(x => {
          if (c.room !== room) return;
          m.material = x;
          moved(m);
        });
    });
  }
  /** Where a thing went from its place, or null while somebody holds it. Undefined: it is at home. */
  way(item: string) {
    const c = this.cuts.get(item);
    if (!c || (!c.thing.put && c.thing.holder < 0 && c.thing !== this.world.carry.held)) return undefined;
    const { thing: t } = c;
    if (t.holder >= 0 || t === this.world.carry.held) return null;
    return t.root.getWorldPosition(new THREE.Vector3()).sub(t.home.parent.localToWorld(t.home.at.clone()));
  }

  tick(dt: number) {
    const { carry } = this.world;
    for (const [item, c] of this.cuts) {
      const t = c.thing;
      c.pieces.forEach((q, i) => {
        // leaves that droop, and their color
        if (!q.whole) return;
        const n = steps(q.mesh);
        if (n !== c.steps[i]) {
          c.steps[i] = n;
          moved(c.meshes[i]);
        }
        const a = q.mesh.material as any;
        const b = c.meshes[i].material as any;
        if (a !== b && a.color && b.color && !a.color.equals(b.color)) {
          b.color.copy(a.color);
          touch(b);
        }
      });
      if (t.put || t.holder >= 0 || t === carry.held || t.drift || t.hid) {
        c.idle = 0;
        continue;
      }
      if ((c.idle += dt) > SETTLED && !c.alone) this.join(item);
    }
  }
  /** Everything back into its room at once, before furniture is moved by hand. */
  gather() {
    for (const [item, c] of [...this.cuts])
      if (c.thing !== this.world.carry.held && c.thing.holder < 0 && !c.thing.put && !c.alone) this.join(item);
  }

  // ------------------------------------------------ for moving furniture (src/dev/furniture.ts)

  /** A thing was taken out of a joined shape for good and has a mesh of its own now. */
  split(item: string, from: THREE.Mesh, one: THREE.Mesh) {
    const all = this.pieces.get(item);
    const i = all?.findIndex(q => q.mesh === from) ?? -1;
    if (i < 0) return;
    const high = one.geometry.getAttribute('position').count;
    all![i] = { mesh: one, whole: true, from: 0, to: one.geometry.index!.count, low: 0, high, was: null, mask: 0 };
    this.on.set(
      from,
      this.on.get(from)!.filter(q => q.item !== item),
    );
    this.on.set(one, [{ item, low: 0, high }]);
  }
  /** The home of a thing moved. by: from where it was when the house was built. */
  rehome(item: string, by: THREE.Matrix4) {
    const cfg = this.cfgs.get(item);
    if (!cfg) return;
    const was = (cfg.built ??= { at: cfg.at, turn: cfg.turn, lean: cfg.lean });
    const v = toThree(was.at).applyMatrix4(by);
    const q = new THREE.Quaternion().setFromRotationMatrix(by);
    cfg.at = [v.x, -v.z, v.y];
    cfg.turn = was.turn + THREE.MathUtils.radToDeg(2 * Math.atan2(q.y, q.w));
    if (was.lean) {
      const l = q.multiply(upright(was));
      cfg.lean = [l.w, l.x, -l.z, l.y];
    }
  }
  /** Cut out for good, for something with parts of its own that move. */
  keep(item: string) {
    const t = this.cut(item);
    if (t) this.cuts.get(item)!.alone = true;
    return t;
  }
  /** The shapes of a room were put together anew. */
  rebuilt(chunk: string) {
    for (const [item, c] of this.cuts) if (this.cfgs.get(item)!.chunk === chunk) c.alone = true;
  }
}

/** Triangles without size are never drawn. */
function blank(
  index: THREE.BufferAttribute,
  from: number,
  to: number,
  on: boolean,
  keep: { was: ArrayLike<number> | null },
) {
  const a = index.array as Uint32Array;
  if (on) {
    if (keep.was) return;
    keep.was = a.slice(from, to);
    a.fill(a[from], from, to);
  } else if (keep.was) {
    a.set(keep.was, from);
    keep.was = null;
  }
  index.needsUpdate = true;
}
/** Points of a search tree go far below the ground, or back to where they are on their mesh. The tree itself stays as it is. way: from the mesh to the axes of the tree. */
export function sink(
  to: THREE.BufferAttribute,
  start: number,
  mesh: THREE.Mesh,
  low: number,
  high: number,
  on: boolean,
  way: THREE.Matrix4 | null,
) {
  const from = mesh.geometry.getAttribute('position');
  for (let i = low; i < high; i++) {
    if (on) p.copy(DOWN);
    else {
      p.fromBufferAttribute(from as THREE.BufferAttribute, i);
      if (way) p.applyMatrix4(way);
    }
    to.setXYZ(start + i, p.x, p.y, p.z);
  }
}
/** The points and triangles of one piece, as a shape of its own. */
function slice(g: THREE.BufferGeometry, { from, to, low, high }: Piece) {
  const out = new THREE.BufferGeometry();
  const n = high - low;
  const ix = g.index!.array;
  const index = new (n > 65535 ? Uint32Array : Uint16Array)(to - from);
  for (let i = from; i < to; i++) index[i - from] = ix[i] - low;
  out.setIndex(new THREE.BufferAttribute(index, 1));
  for (const [name, a] of Object.entries(g.attributes) as [string, any][]) {
    const w = a.itemSize;
    const old = a.isInterleavedBufferAttribute ? a.data.array : a.array;
    const step = a.isInterleavedBufferAttribute ? a.data.stride : w;
    const at = a.isInterleavedBufferAttribute ? a.offset : 0;
    const array = new old.constructor(n * w);
    for (let i = 0; i < n; i++) for (let c = 0; c < w; c++) array[i * w + c] = old[(low + i) * step + at + c];
    out.setAttribute(name, new THREE.BufferAttribute(array, w, a.normalized));
  }
  return out;
}
