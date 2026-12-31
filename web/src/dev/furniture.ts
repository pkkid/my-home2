// Moving furniture (B). Development only, like the notes: see main.ts. Off until the owner turns it on.
// Every piece hangs in a group of its own that carries the difference between where it was built and where it is now. The dev server writes
// new places into house/ and has the light of the room baked again: tools/furniture-plugin.mjs.
import * as THREE from 'three/webgpu';
import type { Controls } from '../engine/controls';
import { STILL_LAYER } from '../engine/camera-layers';
import { toThree } from '../engine/coords';
import { LightTexture, readLight } from '../engine/lightcodec';
import { solidLater, type Player } from '../engine/player';
import type { Spot } from '../engine/sight';
import { moved as shifted } from '../engine/still';
import type { Kept, World } from '../engine/world';

type Place = [x: number, y: number, z: number, turn: number];
interface Piece {
  id: string;
  room: string;
  chunk: string;
  name: string;
  at: Place;
  built: Place;
  size: number[];
  fixed: boolean;
  hangs?: boolean;
  wall?: string;
  on?: string;
  in?: string;
}
/** Which piece every point of a joined shape belongs to, counted from 1. */
interface Joined {
  ids: string[];
  who: Uint16Array;
}
interface Body {
  groups: THREE.Group[];
  meshes: THREE.Mesh[];
}
interface Host {
  world: World;
  player: Player;
  controls: Controls;
  camera: THREE.PerspectiveCamera;
}
export interface Furniture {
  readonly on: boolean;
  /** Something is in the hand. */
  readonly busy: boolean;
  toggle(): void;
  use(clicked: boolean): boolean;
  key(code: string, e: KeyboardEvent): boolean;
  tick(dt: number, ray: THREE.Ray): void;
}

const STYLE = `
#furniture { order: 2; display: grid; gap: 5px; justify-items: center; padding: 9px 16px; border-radius: 11px; background: rgb(24 24 22 / 82%); font-size: 13.5px; pointer-events: none; white-space: nowrap; }
#furniture b { font-weight: 650; font-size: 14.5px; } #furniture span { opacity: .8; } #furniture kbd { font: inherit; font-weight: 650; padding: 0 6px; margin: 0 4px 0 12px; border-radius: 4px; background: rgb(255 255 255 / 18%); } #furniture kbd:first-child { margin-left: 0; }
#furniture small { font-size: 12.5px; opacity: .7; } #furniture[hidden] { display: none; }
#furniture-box { position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; } #furniture-box path { fill: none; stroke-width: 2; stroke: #ffe2b2; opacity: .85; } #furniture-box.tight path { stroke: #ff6a4d; }
body:has(#start:not(.gone)) :is(#furniture, #furniture-box), body.shot :is(#furniture, #furniture-box) { visibility: hidden; } body.furnishing #grab { display: none; }`;
const URL_ = `${import.meta.env.BASE_URL}__furniture`;
const rad = THREE.MathUtils.degToRad;
const UP = new THREE.Vector3(0, 1, 0);
const DOWN = new THREE.Vector3(0, -1, 0);
const SOFT = /bedding|duvet|mattress|throw/;
const spin = ([x, y]: number[], deg: number) => {
  const a = rad(deg);
  const c = Math.cos(a);
  const s = Math.sin(a);
  return [x * c - y * s, x * s + y * c];
};
/** The four corners of a piece on the floor plan. */
const feet = (p: Piece, at = p.at) =>
  [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
  ].map(([x, y]) => {
    const [a, b] = spin([(x * p.size[0]) / 2, (y * p.size[1]) / 2], at[3]);
    return [at[0] + a, at[1] + b];
  });
/** The nearest spot on the outline of a room, and whether the point is inside. */
function edge(plan: number[][], [x, y]: number[]) {
  let inside = false;
  let best = Infinity;
  let near = [x, y];
  plan.forEach((b, i) => {
    const a = plan[(i + plan.length - 1) % plan.length];
    const [ax, ay] = a;
    const [bx, by] = b;
    if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside;
    const l = (bx - ax) ** 2 + (by - ay) ** 2;
    const t = l ? THREE.MathUtils.clamp(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l, 0, 1) : 0;
    const p = [ax + t * (bx - ax), ay + t * (by - ay)];
    const d = Math.hypot(p[0] - x, p[1] - y);
    if (d < best) {
      best = d;
      near = p;
    }
  });
  return { inside, near, far: best };
}
/** Whether two outlines overlap, both with straight sides that bulge outward. */
function overlap(a: number[][], b: number[][]) {
  for (const s of [a, b])
    for (let i = 0; i < s.length; i++) {
      const p = s[i];
      const q = s[(i + 1) % s.length];
      const n = [q[1] - p[1], p[0] - q[0]];
      const l = Math.hypot(n[0], n[1]) || 1;
      const on = (o: number[][]) => o.map(c => (c[0] * n[0] + c[1] * n[1]) / l);
      const A = on(a);
      const B = on(b);
      if (Math.max(...A) < Math.min(...B) + 0.004 || Math.max(...B) < Math.min(...A) + 0.004) return false;
    }
  return true;
}
/** How far an outline has to move until it only touches another one, or null if they do not overlap. */
function aside(a: number[][], b: number[][]) {
  let least = Infinity;
  let by: number[] | null = null;
  for (const s of [a, b])
    for (let i = 0; i < s.length; i++) {
      const p = s[i];
      const q = s[(i + 1) % s.length];
      const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
      const n = [(q[1] - p[1]) / l, (p[0] - q[0]) / l];
      const on = (o: number[][]) => o.map(c => c[0] * n[0] + c[1] * n[1]);
      const A = on(a);
      const B = on(b);
      const up = Math.max(...B) - Math.min(...A);
      const down = Math.max(...A) - Math.min(...B);
      if (up <= 1e-4 || down <= 1e-4) return null;
      const d = Math.min(up, down);
      if (d < least) {
        least = d;
        by = n.map(v => v * (up < down ? up : -down));
      }
    }
  return by;
}
const same = (a: Place, b: Place) => a.every((v, i) => Math.abs(v - b[i]) < 1e-4);

export async function start(host: Host): Promise<Furniture> {
  const { world, player, controls, camera } = host;
  const answer = await fetch(URL_);
  if (!answer.ok) throw new Error((await answer.json()).error);
  const data = (await answer.json()) as {
    pieces: Piece[];
    rooms: Record<string, { plan: number[][]; z: number }>;
    stamps: Record<string, string>;
    lights: { atlas: string; layer: string; key: string }[];
  };
  const all = new Map(data.pieces.map(p => [p.id, p]));
  const bodies = new Map<string, Body>();
  const ready = new Set<string>();
  const joined = new Map<THREE.Mesh, Joined>();
  const parts = new Map<string, Promise<void>>();
  const fits = (atlas: string) => data.stamps[atlas] === (world.cfg as any).stamps?.[atlas];
  document.head.append(Object.assign(document.createElement('style'), { textContent: STYLE }));
  const hud = document.createElement('div');
  hud.id = 'furniture';
  hud.hidden = true;
  hud.setAttribute('role', 'status');
  document.getElementById('words')!.append(hud);
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  svg.id = 'furniture-box';
  svg.append(line);
  document.body.append(svg);
  let light = '';
  let trouble = '';
  let on = false;

  // ------------------------------------------------ pieces and their shapes

  /** Gives every piece of a room that has arrived its own group. The meshes keep their places in it. */
  const gather = (chunk: string, kept: Kept) => {
    ready.add(chunk);
    const mine = data.pieces.filter(p => p.chunk === chunk);
    const of = new Map<string, THREE.Object3D[]>();
    const item = (o: THREE.Object3D) => String(o.userData.name ?? o.name).split('/')[0];
    kept.group.traverse(o => {
      const id = item(o);
      if (all.has(id) && (!o.parent || item(o.parent) !== id)) of.set(id, [...(of.get(id) ?? []), o]);
    });
    for (const p of mine) {
      const body: Body = { groups: [], meshes: [] };
      bodies.set(p.id, body);
      for (const o of of.get(p.id) ?? []) {
        if (o.parent && all.has(item(o.parent))) continue; // food in the door of the fridge goes along by itself
        let g = body.groups.find(g => g.parent === o.parent);
        if (!g) {
          g = new THREE.Group();
          g.name = 'piece';
          o.parent!.add(g);
          body.groups.push(g);
        }
        g.add(o);
        const thing = world.carry.things.find(t => t.root === o);
        if (thing) thing.home.parent = g;
      }
      for (const g of body.groups)
        g.traverse(o => {
          if ((o as THREE.Mesh).isMesh) body.meshes.push(o as THREE.Mesh);
        });
    }
    const moved = mine.filter(p => !same(p.at, p.built));
    if (moved.length)
      void sort(chunk).then(() => {
        for (const p of moved) {
          loosen(p);
          set(p);
        }
        return settle(chunk);
      });
  };
  /** Finds out which piece every point of the joined shapes of a room belongs to. */
  const sort = (chunk: string) => {
    let p = parts.get(chunk);
    if (!p)
      parts.set(
        chunk,
        (p = fetch(`${URL_}/pieces/${chunk}`)
          .then(async r => {
            if (!r.ok) throw new Error('The house has to be packed again before joined furniture can move');
            const named = new Map<string, THREE.Object3D>();
            world.kept.get(chunk)!.group.traverse(o => {
              named.set(String(o.userData.name ?? o.name), o);
            });
            for (const [name, { ids, parts }] of Object.entries(
              (await r.json()) as Record<string, { ids: string[]; parts: string[] }>,
            )) {
              const o = named.get(name);
              const meshes = !o
                ? []
                : (o as THREE.Mesh).isMesh
                  ? [o as THREE.Mesh]
                  : (o.children.filter(m => (m as THREE.Mesh).isMesh) as THREE.Mesh[]);
              parts.forEach((text, i) => {
                const m = meshes[i];
                if (!m || !text) return;
                const who = new Uint16Array(Uint8Array.from(atob(text), c => c.charCodeAt(0)).buffer);
                if (who.length !== m.geometry.getAttribute('position').count)
                  throw new Error(`${name} is from another build`);
                joined.set(m, { ids, who });
              });
            }
          })
          .catch(e => {
            trouble = e.message;
            console.error(e);
          })),
      );
    return p;
  };
  /** Takes a piece out of the shapes it was joined with. */
  const part = (p: Piece) => {
    const kept = world.kept.get(p.chunk)!;
    const body = bodies.get(p.id)!;
    for (const m of [...kept.meshes]) {
      const j = joined.get(m);
      const k = j ? j.ids.indexOf(p.id) + 1 : 0;
      if (!k) continue;
      const g = m.geometry;
      const ix = g.index!.array;
      const { who } = j!;
      const mine: number[] = [];
      const rest = ix.slice();
      const to = new Map<number, number>();
      for (let i = 0; i < ix.length; i += 3)
        if (who[ix[i]] === k) {
          mine.push(ix[i], ix[i + 1], ix[i + 2]);
          rest[i + 1] = rest[i + 2] = ix[i];
        }
      if (!mine.length) continue; // triangles without size stay in its place, because small.ts knows the others by their number
      const small = new THREE.BufferGeometry();
      const index = mine.map(v => {
        let n = to.get(v);
        if (n === undefined) to.set(v, (n = to.size));
        return n;
      });
      const from = [...to.keys()];
      small.setIndex(
        to.size > 65535 ? new THREE.Uint32BufferAttribute(index, 1) : new THREE.Uint16BufferAttribute(index, 1),
      );
      for (const [name, a] of Object.entries(g.attributes) as [string, THREE.BufferAttribute][]) {
        const n = a.itemSize;
        const old = a.array as Float32Array;
        const array = new (old.constructor as any)(from.length * n);
        from.forEach((v, i) => {
          for (let c = 0; c < n; c++)
            array[i * n + c] = (a as any).isInterleavedBufferAttribute
              ? (a as any).data.array[v * (a as any).data.stride + (a as any).offset + c]
              : old[v * n + c];
        });
        small.setAttribute(name, new THREE.BufferAttribute(array, n, a.normalized));
      }
      g.setIndex(new THREE.BufferAttribute(rest, 1));
      const one = new THREE.Mesh(small, m.material);
      const s = m.userData.spot as Spot | undefined;
      one.name = `${p.id}/part`;
      one.userData = { ...m.userData, name: one.name };
      one.castShadow = m.castShadow || m.layers.isEnabled(STILL_LAYER);
      one.receiveShadow = m.receiveShadow;
      one.layers.mask = m.layers.mask;
      one.renderOrder = m.renderOrder;
      one.position.copy(m.position);
      one.quaternion.copy(m.quaternion);
      one.scale.copy(m.scale);
      let hang = body.groups.find(q => q.parent === m.parent);
      if (!hang) {
        hang = new THREE.Group();
        hang.name = 'piece';
        m.parent!.add(hang);
        body.groups.push(hang);
      }
      hang.add(one);
      hang.updateMatrixWorld(true);
      small.computeBoundingBox();
      small.computeBoundingSphere();
      if (s) {
        const box = small.boundingBox!.clone().applyMatrix4(one.matrixWorld);
        one.userData.spot = { ...s, box, size: box.getSize(new THREE.Vector3()).length() / 2 } satisfies Spot;
      }
      body.meshes.push(one);
      kept.meshes.push(one);
      world.small.split(p.id, m, one);
      for (const list of [kept.still, kept.fixed, ...world.view.insides.values()]) if (list.includes(m)) list.push(one);
      one.visible = m.visible;
    }
  };
  /** The way from where a piece was built to where it is. */
  const way = (p: Piece, m = new THREE.Matrix4()) => {
    const q = new THREE.Quaternion().setFromAxisAngle(UP, rad(p.at[3] - p.built[3]));
    const a = toThree(p.built.slice(0, 3)).applyQuaternion(q);
    return m.compose(toThree(p.at.slice(0, 3)).sub(a), q, new THREE.Vector3(1, 1, 1));
  };
  const rests = new Map<THREE.Vector3, THREE.Vector3>();
  const rest = (v: THREE.Vector3) => {
    let r = rests.get(v);
    if (!r) rests.set(v, (r = v.clone()));
    return r;
  };
  /** Puts a piece where it is said to be, and with it the places people sit on it. */
  const set = (p: Piece) => {
    const m = way(p);
    const b = bodies.get(p.id);
    if (!b) return;
    for (const g of b.groups) {
      m.decompose(g.position, g.quaternion, g.scale);
      g.updateMatrixWorld(true);
    }
    for (const o of b.meshes) shifted(o);
    world.contacts.move(p.id, m);
    world.small.rehome(p.id, m);
    for (const a of world.anchors)
      if (a.item === p.id) {
        for (const v of a.points) {
          const r = rest(v);
          v.copy(r).applyMatrix4(m);
        }
        for (const v of a.ways) {
          const r = rest(v);
          v.copy(r).transformDirection(m);
        }
      }
    for (const t of world.cfg.tvs)
      if (t.screen.startsWith(`${p.id}/`)) {
        const c = t as any;
        c.center0 ??= c.center;
        c.way0 ??= c.way;
        const v = toThree(c.center0).applyMatrix4(m);
        t.center = [v.x, -v.z, v.y];
        t.way = spin(c.way0, p.at[3] - p.built[3]).concat(c.way0.slice(2));
      }
    for (const { bed, eyes } of world.beds)
      if (bed.cfg.item === p.id || bed.cfg.parts.some((n: string) => n.startsWith(`${p.id}/`) && /base/.test(p.id))) {
        bed.moved = m.clone();
        const mid = rest(bed.middle);
        bed.middle.copy(mid).applyMatrix4(m);
        for (const s of eyes) bed.carry(s.rest, s.eye);
      }
    for (const s of world.shoals) if (b.meshes.length && s.item === p.id) s.at.copy(rest(s.at)).applyMatrix4(m);
  };
  /** Still things of a room are joined for speed. A piece that moves has to stand alone again. */
  const loose = new Set<THREE.Mesh>();
  const hidden = (o: THREE.Object3D, vertex: number) => {
    if (loose.has(o as THREE.Mesh) || fresh.has(o as THREE.Mesh)) return true;
    const j = joined.get(o as THREE.Mesh);
    return !!j && apart.has(j.ids[j.who[vertex] - 1]);
  };
  /** Pieces that were taken out, and those whose new place cannot be looked at yet. */
  const apart = new Set<string>();
  const fresh = new Set<THREE.Mesh>();
  const loosen = (p: Piece) => {
    if (!apart.has(p.id)) {
      part(p);
      apart.add(p.id);
    }
    world.picker.without = hidden;
    for (const m of bodies.get(p.id)?.meshes ?? []) {
      const s = m.userData.spot as Spot | undefined;
      if (loose.has(m) || !s || s.pad) continue;
      loose.add(m);
      fresh.add(m);
      s.pad = 0.02;
      if (m.layers.isEnabled(STILL_LAYER)) {
        m.layers.set(0);
        m.castShadow = true;
      }
    }
  };
  /** The same for the shadows of the whole room, without what is loose. */
  const shadows = (kept: Kept) => {
    const list = [...kept.inner, ...kept.still];
    for (const m of list) if (m.layers.isEnabled(STILL_LAYER)) m.castShadow = true;
    for (const m of kept.shades) {
      m.removeFromParent();
      m.geometry.dispose();
    }
    kept.shades = world.cfg.gaps ? world.shade(list.filter(m => !loose.has(m))) : [];
    if (kept.shades.length) kept.group.add(...kept.shades);
  };
  let turn = 0;
  /** After a move: shadows, what stops visitors, and what they can look at. */
  const settle = async (chunk: string) => {
    const kept = world.kept.get(chunk)!;
    const mine = ++turn;
    kept.group.updateMatrixWorld(true);
    const back = kept.meshes.filter(m => loose.has(m));
    for (const m of back) {
      const s = m.userData.spot as Spot;
      s.pad = 0;
      m.geometry.boundingBox ?? m.geometry.computeBoundingBox();
      s.box.copy(m.geometry.boundingBox!).applyMatrix4(m.matrixWorld);
      loose.delete(m);
    }
    shadows(kept);
    world.stir();
    world.dirty = true;
    world.small.rebuilt(chunk);
    const [firm] = await Promise.all([
      kept.fixed.length ? solidLater(kept.fixed) : null,
      world.picker.again(kept.group),
    ]);
    if (mine !== turn && grip) return;
    const i = kept.firm ? world.solids.indexOf(kept.firm) : -1;
    if (firm) {
      if (i >= 0) world.solids[i] = firm;
      else world.solids.push(firm);
      kept.firm = firm;
    }
    for (const m of back) if (!loose.has(m)) fresh.delete(m);
    if (!fresh.size) world.picker.without = null;
  };

  // ------------------------------------------------ taking and putting down

  const floor = (p: Piece) => data.rooms[p.room]?.z ?? 0;
  const under = (p: Piece) => p.at[2] - floor(p) < 0.03;
  const top = (p: Piece) => p.at[2] + p.size[2];
  /** What a piece stands on, if it is not the floor. */
  const support = (p: Piece) => {
    if (under(p) || p.hangs) return null;
    if (p.on) return all.get(p.on) ?? null;
    const below = data.pieces.filter(
      q =>
        q !== p &&
        !q.in &&
        !q.hangs &&
        q.chunk === p.chunk &&
        q.at[2] <= p.at[2] + 0.01 &&
        top(q) > p.at[2] - 0.05 &&
        edge(feet(q), p.at).inside,
    );
    const off = (q: Piece) => Math.abs(top(q) - p.at[2]);
    const wide = (q: Piece) => q.size[0] * q.size[1];
    return below.sort((a, b) => (off(a) < 0.04 ? 0 : 1) - (off(b) < 0.04 ? 0 : 1) || wide(b) - wide(a))[0] ?? null; // the top of a desk rather than the chair below it
  };
  /** Drawers and cabinets can hold up the top of a desk. Chairs only stand below it. */
  const HOLDS = /drawer|cabinet|pedestal|trestle/i;
  const holds = (o: Piece) => under(o) && !o.fixed && !o.hangs && o.size[2] > 0.3 && HOLDS.test(`${o.id} ${short(o)}`);
  /** Everything that goes along: what stands or lies on it, what is in it, and the drawers that hold up a desk. */
  const along = (p: Piece) => {
    const out = [p];
    const mine = data.pieces.filter(o => o.chunk === p.chunk);
    for (let i = 0; i < out.length; i++)
      for (const o of mine)
        if (
          !out.includes(o) &&
          (o.in
            ? o.in === out[i].id
            : support(o) === out[i] ||
              (under(out[i]) && holds(o) && Math.abs(top(o) - top(out[i])) < 0.05 && edge(feet(out[i]), o.at).inside))
        )
          out.push(o);
    return out;
  };
  /** The piece at this point of a mesh. */
  const owner = (at: THREE.Object3D, vertex: number) => {
    const j = joined.get(at as THREE.Mesh);
    const own = j?.ids[j.who[vertex] - 1];
    for (let o: THREE.Object3D | null = at; o; o = o.parent) {
      const p = all.get(own ?? String(o.userData.name ?? o.name).split('/')[0]);
      if (p) return p;
    }
    return null;
  };
  type How = 'floor' | 'top' | 'wall';
  interface Grip {
    piece: Piece;
    all: Piece[];
    from: Place[];
    how: How;
    to: Place;
    far: number;
    drop: number;
    lean: number;
    offset: number[];
    slack: number;
    near: Set<Piece>;
    tight: Piece | null;
    hand: boolean;
    idle: number;
  }
  let grip: Grip | null = null;
  let aimed: Piece | null = null;
  const history: { piece: Piece; at: Place }[][] = [];
  const ray = new THREE.Ray();
  const house = (v: THREE.Vector3) => [v.x, -v.z, v.y];
  /** The spot on the wall in the middle of the view. */
  const onWall = (p: Piece, at: Place) => {
    const n = p.wall ? (/left|right/.test(p.wall) ? [1, 0] : [0, 1]) : spin([0, 1], at[3]);
    const hit = ray.intersectPlane(
      new THREE.Plane().setFromNormalAndCoplanarPoint(toThree([...n, 0]), toThree(at.slice(0, 3))),
      new THREE.Vector3(),
    );
    return hit && hit.distanceTo(ray.origin) < 7 ? house(hit) : null;
  };
  /** The spot on the floor. Looking up or level would move it to the horizon, so the way to look down is bent a little. */
  const onFloor = (g: Pick<Grip, 'drop' | 'lean'>) => {
    const d = ray.direction;
    const flat = Math.hypot(d.x, d.z) || 1e-6;
    const low = Math.max(rad(3), Math.atan2(-d.y, flat) + g.lean);
    const far = Math.min(7, Math.max(0.25, g.drop / Math.tan(low)));
    return [ray.origin.x + (d.x / flat) * far, -(ray.origin.z + (d.z / flat) * far)];
  };

  /** The spot on a level surface at this height. */
  const onTop = (z: number) => {
    const hit = ray.intersectPlane(new THREE.Plane(UP, -z), new THREE.Vector3());
    return hit && hit.distanceTo(ray.origin) < 5 ? house(hit) : null;
  };
  /** Where a visitor left something that is not at home: its place there, as in the layout files. */
  const stray = (p: Piece): Place | null => {
    const t = world.carry.things.find(t => t.cfg.item === p.id);
    if (!t?.put || t.put[0] !== 1) return null;
    const [, x, y, z, yaw] = t.put;
    const o = t.home.parent.localToWorld(t.home.at.clone());
    const turn = (yaw * 180) / Math.PI - t.cfg.turn - (world.small.knows(p.id) ? 0 : p.at[3] - p.built[3]);
    const [a, b] = spin([p.at[0] - o.x, p.at[1] + o.z], turn);
    return [x + a, -z + b, y + (t.lies ?? t.foot).low, p.at[3] + turn];
  };
  /** These things are a part of their room again before it is taken apart. What visitors left on them goes home too. */
  const tidyUp = (list: Piece[]) => {
    for (const t of [...world.carry.things]) {
      if (!t.put || t === world.carry.held) continue;
      const at = t.put[0] === 1 ? [t.put[1], -t.put[3]] : null;
      if (
        list.some(
          p =>
            p.id === t.cfg.item ||
            (at &&
              !p.hangs &&
              !p.in &&
              t.put![2] > p.at[2] + 0.02 &&
              t.put![2] < top(p) + 0.1 &&
              edge(feet(p), at).inside),
        )
      )
        world.carry.home(t);
    }
    world.small.gather();
  };

  const grab = (piece: Piece, seen: THREE.Vector3, hand: boolean) => {
    if (grip) return;
    trouble = '';
    if (world.carry.held) {
      trouble = 'Put down what is in your hand first';
      return;
    }
    const group = along(piece);
    const from = group.map(p => [...p.at] as Place);
    const off = stray(piece);
    if (off && !piece.hangs) {
      const plan = data.rooms[piece.room]?.plan;
      if (Math.abs(off[2] - floor(piece)) > 2.6 || (plan && !edge(plan, off).inside)) {
        trouble = `This belongs in another room (${piece.room}). Carry it back there first`;
        return;
      }
      piece.at = off;
    }
    const how: How = piece.hangs
      ? 'wall'
      : world.small.knows(piece.id) && !piece.fixed
        ? 'top'
        : under(piece)
          ? 'floor'
          : support(piece)
            ? 'top'
            : 'wall';
    const to = [...piece.at] as Place;
    piece.at = [...from[0]] as Place;
    tidyUp(group);
    const d = ray.direction;
    const look = Math.atan2(-d.y, Math.hypot(d.x, d.z));
    const lean = Math.max(0, rad(14) - look);
    const far = Math.hypot(seen.x - ray.origin.x, seen.z - ray.origin.z);
    const drop = Math.max(0.1, far * Math.tan(look + lean));
    grip = {
      piece,
      all: group,
      from,
      how,
      to: from[0],
      far,
      lean,
      drop,
      offset: [0, 0, 0],
      slack: 0,
      near: new Set(),
      tight: null,
      hand,
      idle: 0,
    };
    const spot = how === 'wall' ? (off ? null : onWall(piece, to)) : how === 'top' ? onTop(to[2]) : onFloor(grip);
    if (spot) grip.offset = [to[0] - spot[0], to[1] - spot[1], how === 'wall' ? to[2] - spot[2] : 0];
    const plan = data.rooms[piece.room]?.plan;
    if (plan)
      for (const c of feet(piece)) {
        const e = edge(plan, c);
        if (!e.inside) grip.slack = Math.max(grip.slack, e.far);
      }
    for (const q of rivals()) grip.near.add(q);
    for (const p of group) loosen(p);
    if (off) move(to);
    shadows(world.kept.get(piece.chunk)!);
    world.stir();
  };
  /** Pieces that are in the way. A chair may well stand under a table, so what overlapped at the start does not count. */
  const rivals = () => {
    const g = grip!;
    const plan = feet(g.piece);
    const low = g.piece.at[2] + 0.02;
    const high = top(g.piece) - 0.02;
    return data.pieces.filter(
      q =>
        q.chunk === g.piece.chunk &&
        !q.in &&
        !g.all.includes(q) &&
        !g.near.has(q) &&
        q.size[2] > 0.03 &&
        g.piece.size[2] > 0.03 &&
        q.at[2] < high &&
        top(q) > low &&
        overlap(plan, feet(q)),
    );
  };
  /** Something small that stands on something else. */
  const little = (p: Piece | null | undefined) =>
    !!p && !p.in && !p.hangs && !under(p) && Math.max(p.size[0], p.size[1]) < 0.7 && p.size[2] > 0.03;
  /** Small things may touch, but not stand in each other. Returns false if there is no room. */
  const room = (g: Grip, to: Place) => {
    if (g.how !== 'top' || g.piece.size[2] <= 0.03) return true;
    const low = to[2] + 0.02;
    const high = to[2] + g.piece.size[2] - 0.02;
    const others = data.pieces.filter(
      q =>
        q.chunk === g.piece.chunk &&
        !g.all.includes(q) &&
        !g.near.has(q) &&
        little(q) &&
        q.at[2] < high &&
        top(q) > low &&
        Math.hypot(q.at[0] - to[0], q.at[1] - to[1]) < 1.2 &&
        !stray(q),
    );
    for (let k = 0; k < 6; k++) {
      let any = false;
      for (const q of others) {
        const by = aside(feet(g.piece, to), feet(q));
        if (by) {
          to[0] += by[0];
          to[1] += by[1];
          any = true;
        }
      }
      if (!any) return true;
    }
    return false;
  };
  /** Moves what is in the hand, and everything on it. */
  const move = (to: Place) => {
    const g = grip!;
    const plan = data.rooms[g.piece.room]?.plan;
    if (plan && g.how !== 'wall')
      for (let i = 0; i < 4; i++) {
        let worst = g.slack + 1e-4;
        let by = [0, 0];
        for (const c of feet(g.piece, to)) {
          const e = edge(plan, c);
          if (!e.inside && e.far > worst) {
            worst = e.far;
            const k = 1 - g.slack / e.far;
            by = [(e.near[0] - c[0]) * k, (e.near[1] - c[1]) * k];
          }
        }
        to[0] += by[0];
        to[1] += by[1];
      }
    if (plan && g.how === 'wall') {
      const e = edge(plan, to);
      if (!e.inside && e.far > 0.3) return;
      to[2] = Math.min(Math.max(to[2], floor(g.piece) + (g.piece.wall ? g.piece.size[2] / 2 : 0)), floor(g.piece) + 5);
    }
    if (!room(g, to)) return;
    if (to.every((v, i) => Math.abs(v - g.to[i]) < 1e-5)) return;
    g.to = to;
    const [base] = g.from;
    const turn = to[3] - base[3];
    g.all.forEach((p, i) => {
      const f = g.from[i];
      const [x, y] = spin([f[0] - base[0], f[1] - base[1]], turn);
      p.at = [to[0] + x, to[1] + y, to[2] + f[2] - base[2], f[3] + turn];
      set(p);
    });
    g.tight = rivals()[0] ?? null;
    world.sky.shadows.touch();
  };
  const post = (body: object) =>
    fetch(URL_, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(async r => {
        if (!r.ok) throw new Error((await r.json()).error);
        trouble = '';
      })
      .catch(e => {
        trouble = `Not saved: ${e.message}`;
        console.error(e);
      });
  const tidy = (p: Place) =>
    p.map((v, i) => +(i < 3 ? v : ((((v + 180) % 360) + 360) % 360) - 180).toFixed(i < 3 ? 3 : 1)) as Place;
  /** Writes new places down. The light follows. */
  const save = (list: Piece[], before: Place[]) => {
    const changed = list.filter((p, i) => !same(p.at, before[i]));
    if (!changed.length) return;
    for (const p of changed) {
      const from = before[list.indexOf(p)];
      const t = tidy(p.at);
      if (Math.abs(p.at[3] - from[3]) < 1e-3) t[3] = from[3];
      p.at = t;
      set(p);
    }
    void post({ moves: Object.fromEntries(changed.filter(p => !p.in).map(p => [p.id, p.at])), ...near() });
    light = 'New light is on its way';
  };
  const release = (back = false) => {
    const g = grip;
    if (!g) return;
    if (back) {
      g.all.forEach((p, i) => {
        p.at = g.from[i];
        set(p);
      });
    } else {
      save(g.all, g.from);
      if (!same(g.piece.at, g.from[0])) history.push(g.all.map((piece, i) => ({ piece, at: g.from[i] })));
    }
    grip = null;
    void settle(g.piece.chunk);
  };
  const undo = () => {
    if (grip) {
      release(true);
      return;
    }
    if (world.carry.held || !history.length) return;
    const step = history.pop()!;
    const list = step.map(s => s.piece);
    tidyUp(list);
    for (const { piece, at } of step) {
      loosen(piece);
      piece.at = [...at] as Place;
      set(piece);
    }
    void post({ moves: Object.fromEntries(list.filter(p => !p.in).map(p => [p.id, p.at])), ...near() });
    light = 'New light is on its way';
    void settle(list[0].chunk);
  };
  const rotate = (deg: number) => {
    const g = grip;
    if (!g || g.how === 'wall') return;
    move([g.to[0], g.to[1], g.to[2], g.to[3] + deg]);
  };
  /** One centimeter in the direction that is closest to where the visitor looks. */
  const nudge = (code: string, by: number) => {
    const g = grip!;
    if (g.how === 'wall') {
      const [x, y] = g.piece.wall ? (/left|right/.test(g.piece.wall) ? [0, 1] : [1, 0]) : spin([1, 0], g.to[3]);
      const right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion);
      const s = Math.sign(right.x * x - right.z * y) || 1;
      const k = code === 'ArrowRight' ? by : code === 'ArrowLeft' ? -by : 0;
      step([x * k * s, y * k * s, code === 'ArrowUp' ? by : code === 'ArrowDown' ? -by : 0]);
      return;
    }
    const d = ray.direction;
    const a = Math.abs(d.x) > Math.abs(d.z) ? [Math.sign(d.x), 0] : [0, -Math.sign(d.z)];
    const r = [a[1], -a[0]];
    const f =
      code === 'ArrowUp' ? a : code === 'ArrowDown' ? [-a[0], -a[1]] : code === 'ArrowRight' ? r : [-r[0], -r[1]];
    step([f[0] * by, f[1] * by, 0]);
  };
  const step = (by: number[]) => {
    const g = grip!;
    g.offset = g.offset.map((v, i) => v + by[i]);
    g.idle = 0;
    if (!g.hand) move([g.to[0] + by[0], g.to[1] + by[1], g.to[2] + by[2], g.to[3]]);
  };

  /** Follows the view. */
  const carry = () => {
    const g = grip!;
    if (g.how === 'wall') {
      const s = onWall(g.piece, g.from[0]);
      if (s) move([s[0] + g.offset[0], s[1] + g.offset[1], s[2] + g.offset[2], g.to[3]]);
      return;
    }
    if (g.how === 'floor') {
      const s = onFloor(g);
      move([s[0] + g.offset[0], s[1] + g.offset[1], g.to[2], g.to[3]]);
      return;
    }
    // Small things beside it do not catch the view, and it stays below the spot where it was picked up.
    const { picker } = world;
    const was = picker.without;
    picker.without = (o, v) => !!was?.(o, v) || little(owner(o, v));
    try {
      const seen = picker.aim(ray, 5);
      if (!seen) return;
      for (const back of [0, 0.06, 0.14]) {
        // onto the surface in the middle of the view. The edge of a table means the table
        const p = seen.point.clone().addScaledVector(ray.direction, back);
        const level = (x: number, z: number) =>
          [
            [0, 0],
            [0.03, 0],
            [-0.03, 0],
            [0, 0.03],
            [0, -0.03],
          ].reduce((y: number | null, [a, b], i) => {
            const q =
              y === null && i
                ? null
                : picker.aim(new THREE.Ray(new THREE.Vector3(x + a, seen.point.y + 0.2, z + b), DOWN), 0.26);
            return q && (!i || Math.abs(q.point.y - y!) < 0.008) ? (y ?? q.point.y) : null;
          }, null);
        const y = level(p.x, p.z);
        if (y === null) continue;
        const at = ray.intersectPlane(new THREE.Plane(UP, -y), new THREE.Vector3()) ?? p;
        if (at.distanceTo(p) > 0.6) at.copy(p);
        for (const k of [1, 0.6, 0.3, 0]) {
          const x = at.x + g.offset[0] * k;
          const z = at.z - g.offset[1] * k;
          const h = level(x, z);
          if (h !== null && Math.abs(h - y) < 0.008) {
            move([x, -z, h, g.to[3]]);
            return;
          }
        } // near an edge it comes closer to the middle of the view
      }
    } finally {
      picker.without = was;
    }
  };

  // ------------------------------------------------ light

  const near = () => {
    const zone = world.where;
    const chunk = world.cfg.zones[zone]?.indoor ? world.cfg.zones[zone].chunk : undefined;
    return {
      chunk: chunk && data.pieces.some(p => p.chunk === chunk) ? chunk : undefined,
      first: [`day-${world.day.timeName}`, ...world.day.lit.map(l => `lamp-${l}`)],
    };
  };
  const file = (atlas: string, layer: string, key: string) => `${URL_}/light/${atlas}/${layer}.light?${key}`;
  /** Rooms that come later load the new light at once. Those that are here change over. */
  const first = new Map<string, string>();
  const take = async (atlas: string, layer: string, key: string) => {
    const list = world.cfg.baked.atlases[atlas];
    if (!fits(atlas) || !list?.[layer]) return;
    const url = file(atlas, layer, key);
    const was = list[layer];
    if (!first.has(`${atlas} ${layer}`)) first.set(`${atlas} ${layer}`, was);
    list[layer] = `../../__furniture/light/${atlas}/${layer}.light?${key}`;
    if (world.light.atlases.get(atlas)?.has(layer)) {
      try {
        world.light.relight(atlas, layer, new LightTexture(await readLight(url)));
      } catch (e) {
        list[layer] = was;
        console.error(e);
      }
    }
  };
  /** Everything stands where it was built again, so the light of the last bake is right. */
  const back = async (atlas: string) => {
    for (const [k, file] of [...first]) {
      const [a, layer] = k.split(' ');
      if (a !== atlas) continue;
      first.delete(k);
      world.cfg.baked.atlases[a][layer] = file;
      if (world.light.atlases.get(a)?.has(layer))
        world.light.relight(a, layer, new LightTexture(await readLight(`${world.loading.dir}/${file}`)));
    }
  };
  import.meta.hot!.on('furniture:light', (m: any) => {
    if (m.back) {
      light = 'The light is as it was';
      void back(m.back);
      return;
    }
    if (m.key) {
      void take(m.atlas, m.layer, m.key);
      return;
    }
    light =
      m.state === 'memory'
        ? 'New light has to wait: too little free memory'
        : m.state === 'starting'
          ? 'Getting the light ready'
          : m.state === 'ready'
            ? 'The light is ready'
            : m.state === 'warming'
              ? m.first > 0
                ? `Getting the light ready: ${m.first} to go`
                : 'The light is ready'
              : m.state === 'working'
                ? m.first > 0
                  ? `New light: ${m.first} to go`
                  : m.left
                    ? `New light is in. ${m.left} other lamps and times to go`
                    : 'New light is in'
                : '';
  });
  const moved = data.pieces.some(p => !same(p.at, p.built));
  if (moved) for (const l of data.lights) void take(l.atlas, l.layer, l.key);
  let told = '';
  let wait = 0;
  /** The dev server prepares the light of the room the visitor is in. */
  const tellRoom = (dt: number) => {
    const n = near();
    const now = n.chunk ? JSON.stringify(n) : '';
    if (!now || now === told) {
      wait = 0;
      return;
    }
    if ((wait += dt) < 2) return;
    told = now;
    wait = 0;
    void post(n);
  };

  // ------------------------------------------------ what the visitor sees

  const corners = [
    [-1, -1, 0],
    [1, -1, 0],
    [1, 1, 0],
    [-1, 1, 0],
    [-1, -1, 1],
    [1, -1, 1],
    [1, 1, 1],
    [-1, 1, 1],
  ];
  const sides = [
    [0, 1],
    [1, 2],
    [2, 3],
    [3, 0],
    [4, 5],
    [5, 6],
    [6, 7],
    [7, 4],
    [0, 4],
    [1, 5],
    [2, 6],
    [3, 7],
  ];
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const outline = (p: Piece | null) => {
    if (!p) {
      line.setAttribute('d', '');
      return;
    }
    const deep = p.wall && /left|right/.test(p.wall) ? 90 : 0;
    const low = p.wall ? -p.size[2] / 2 : 0;
    const at = corners.map(([x, y, z]) => {
      const [u, v] = spin([(x * p.size[0]) / 2, (y * p.size[1]) / 2], p.at[3] + deep);
      return toThree([p.at[0] + u, p.at[1] + v, p.at[2] + low + z * p.size[2]]).applyMatrix4(camera.matrixWorldInverse);
    });
    const out: string[] = [];
    for (const [i, j] of sides) {
      a.copy(at[i]);
      b.copy(at[j]);
      const n = -0.05;
      if (a.z > n && b.z > n) continue;
      if (a.z > n) a.lerp(b, (n - a.z) / (b.z - a.z));
      if (b.z > n) b.lerp(a, (n - b.z) / (a.z - b.z));
      const s = [a, b].map(v => {
        v.applyMatrix4(camera.projectionMatrix);
        return `${(((v.x + 1) / 2) * innerWidth).toFixed(1)} ${(((1 - v.y) / 2) * innerHeight).toFixed(1)}`;
      });
      out.push(`M${s[0]}L${s[1]}`);
    }
    line.setAttribute('d', out.join(''));
    svg.classList.toggle('tight', !!grip?.tight);
  };
  /** Descriptions go on after the first comma. */
  const short = (p: Piece) => p.name.split(/[,(]| with /)[0].trim();
  let said = '';
  const keys = (...k: [string, string][]) => `<span>${k.map(([a, b]) => `<kbd>${a}</kbd>${b}`).join('')}</span>`;
  const show = () => {
    const p = grip?.piece ?? aimed;
    const g = grip;
    const more = g && g.all.length > 1 ? ` and what is on it` : '';
    const title = !p
      ? 'Moving furniture is on'
      : `${short(p)[0].toUpperCase()}${short(p).slice(1)}${more}${g?.tight ? `, into the ${short(g.tight).toLowerCase()}` : p.fixed ? ' is part of the house' : ''}`;
    const how = g?.hand
      ? keys(
          ['Click', 'put down'],
          ...(g.how === 'wall' ? [] : ([['Wheel or R', 'turn']] as [string, string][])),
          ['Arrows', '1 cm'],
          ['Shift', 'finer'],
          ['Q', 'put back'],
        )
      : p && !p.fixed
        ? keys(
            ['Click', 'pick up'],
            ['Arrows', '1 cm'],
            ['Wheel or R', 'turn'],
            ...(history.length ? ([['Ctrl+Z', 'undo']] as [string, string][]) : []),
            ['B', 'done'],
          )
        : keys(...(history.length ? ([['Ctrl+Z', 'undo']] as [string, string][]) : []), ['B', 'done']);
    const html = `<b></b>${how}<small></small>`;
    if (html + title + (trouble || light) === said) return;
    said = html + title + (trouble || light);
    hud.innerHTML = html;
    hud.querySelector('b')!.textContent = title;
    hud.querySelector('small')!.textContent = trouble || light;
  };
  /** The piece in the middle of the view. Bedding belongs to its bed. */
  const find = () => {
    const seen = controls.entered && !player.seated ? world.picker.aim(ray, 6) : null;
    let p = seen && owner(seen.object, seen.vertex);
    if (p) {
      if (p.in) p = all.get(p.in) ?? p;
      for (let q = p; SOFT.test(q.id); ) {
        const s = support(q);
        if (!s || s === q) break;
        p = q = s;
      }
      return { piece: p, point: seen!.point };
    }
    return { piece: null, point: null };
  };
  let spot: THREE.Vector3 | null = null;
  let fine = false;
  /** Turns what is in the hand, or what the visitor looks at. */
  const spinBy = (deg: number) => {
    if (!grip) {
      if (!aimed || aimed.fixed || !spot) return;
      grab(aimed, spot, false);
    }
    if (!grip) return;
    grip.idle = 0;
    rotate(deg);
  };
  addEventListener(
    'wheel',
    e => {
      if (!on || controls.held || !controls.entered || (!e.deltaY && !e.deltaX)) return;
      e.preventDefault();
      spinBy(Math.sign(e.deltaY || e.deltaX) * (e.shiftKey ? 1 : 5));
    },
    { passive: false },
  ); // with Shift, some browsers scroll sideways
  addEventListener('keydown', e => {
    if (
      on &&
      !e.repeat &&
      !e.shiftKey &&
      !e.altKey &&
      (e.ctrlKey || e.metaKey) &&
      e.code === 'KeyZ' &&
      controls.entered &&
      !controls.held
    ) {
      e.preventDefault();
      undo();
    }
  });
  addEventListener('blur', () => {
    fine = false;
  });
  for (const type of ['keydown', 'keyup'] as const)
    addEventListener(type, e => {
      fine = e.shiftKey;
    });

  const api: Furniture = {
    get on() {
      return on;
    },
    get busy() {
      return !!grip?.hand;
    },
    toggle() {
      on = !on;
      if (!on) {
        release();
        told = '';
        void post({ chunk: null });
      }
      hud.hidden = !on;
      controls.arrows = !on;
      controls.fine = 1;
      document.body.classList.toggle('furnishing', on);
      outline(null);
      if (on) light = '';
    },
    use(clicked) {
      if (!on) return false;
      if (grip?.hand) {
        release();
        return true;
      }
      if (!clicked) return false;
      if (grip) release();
      if (aimed && !aimed.fixed && spot) grab(aimed, spot, true);
      return true;
    },
    key(code, e) {
      if (code === 'KeyB') {
        api.toggle();
        return true;
      }
      if (!on) return false;
      if (code.startsWith('Arrow')) {
        if (!grip && aimed && !aimed.fixed && spot) grab(aimed, spot, false);
        if (grip) nudge(code, e.shiftKey ? 0.001 : 0.01);
        return true;
      }
      if (e.repeat) return false;
      if (code === 'KeyR' && (grip || (aimed && !aimed.fixed))) {
        spinBy(e.shiftKey ? 1 : 15);
        return true;
      }
      if (code === 'KeyQ' && grip) {
        release(true);
        return true;
      }
      return !!grip?.hand && /^Key[FGR]$/.test(code);
    },
    tick(dt, view) {
      for (const [chunk, kept] of world.kept) if (!ready.has(chunk)) gather(chunk, kept);
      if (!on) return;
      ray.copy(view);
      controls.fine = fine && grip?.hand ? 0.2 : 1;
      if (grip?.hand) carry();
      else if (grip) {
        if ((grip.idle += dt) > 1.2) release();
      } else {
        const f = find();
        aimed = f.piece;
        spot = f.point;
        const c = near().chunk;
        if (c && ready.has(c)) void sort(c);
      }
      const p = grip?.piece ?? (aimed?.fixed ? null : aimed);
      const off = p && !grip ? stray(p) : null;
      outline(off ? { ...p!, at: off } : p);
      show();
      tellRoom(dt);
    },
  };
  return api;
}
