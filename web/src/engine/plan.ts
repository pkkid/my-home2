// Where things are in the house: which room a spot belongs to, where its walls are, and what lies on the other side of a door.
import { type SceneConfig } from './scene';
import * as THREE from 'three/webgpu';
import { type Room, type Pane } from './materials';
import { toThree } from './coords';
import { type World } from './world';

/** The one floor that runs through several rooms, and which room each part of it goes on into, with how much of that room's reflections there are on the line between them. Empty here: rooms in between, such as an open kitchen and its dinette, are one zone in this house. */
const THROUGH = 'floor-plank-dark';
const NEXT: Record<string, [string, number]> = {};
export const GROUND =
  /^(floor-|tile-floor|rug-|mat-(?!desk)|asphalt|ground-|paver|gravel|soil|wood-chips|decking|paint-deck|concrete|rubber-mat|stone-field|leaf-)/;
const NEAR = [
  [0, 0],
  ...[0.05, 0.1].flatMap(d => [
    [d, 0],
    [-d, 0],
    [0, d],
    [0, -d],
  ]),
];
export function within(plan: number[][], x: number, y: number) {
  let hit = false;
  for (let i = 0, j = plan.length - 1; i < plan.length; j = i++) {
    const [ax, ay] = plan[i];
    const [bx, by] = plan[j];
    if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) hit = !hit;
  }
  return hit;
}

export class Plan {
  constructor(readonly world: World) {}
  walls(zone: string) {
    const v = this.world.cfg.probes[zone];
    return this.world.cfg.zones[zone].bounds ?? [v.min.map(x => x - 0.17), v.max.map(x => x + 0.17)];
  }

  get outside() {
    return [...this.world.rooms.values()].find(r => !r.indoor) ?? [...this.world.rooms.values()][0];
  }

  // ------------------------------------------------ putting a room in its place

  /** The room that this floor goes on into. */
  onward(material: string, room: string) {
    const [name, most] = material === THROUGH ? (NEXT[room] ?? []) : [];
    const other = this.world.rooms.get(name ?? '');
    const gap = this.world.cfg.gaps?.find(g => [g.a, g.b].sort().join() === [room, name].sort().join());
    if (!other || !gap) return undefined;
    const a = toThree(gap.corners[0]);
    const b = toThree(gap.corners[1]);
    return {
      room: other,
      at: a.clone().add(b).multiplyScalar(0.5),
      way: toThree(gap.way).multiplyScalar(gap.a === room ? 1 : -1),
      half: a.distanceTo(b) / 2,
      most: most!,
    };
  }

  /** The room that a room of the plan belongs to. */
  roomOf(id: string) {
    return this.world.rooms.get(id) ?? this.world.rooms.get(this.world.cfg.zone_of?.[id] ?? '') ?? this.outside;
  }

  floor(id: string, p: THREE.Vector3) {
    return (
      GROUND.test(id) ||
      !!this.world.cfg.zones[this.zoneAt(p)]?.floors?.some(
        f => Math.abs(p.y - f.low) < 0.08 && within(f.plan, p.x, -p.z),
      )
    );
  }

  /** How far a doorway is open, from 0 to 1. */
  gap(door: string) {
    let k = 0;
    for (const o of this.world.openings) if (o.name === door || o.cfg.id === door) k = Math.max(k, o.open);
    return k;
  }

  // ------------------------------------------------ where things are

  /** Every zone with the box around its floors, so that most of them are ruled out at once. */
  private get plans() {
    return (this.planned ??= Object.entries(this.world.cfg.zones).map(([name, q]) => {
      const p = q.floors?.flatMap(f => f.plan) ?? [];
      const x = p.map(c => c[0]);
      const y = p.map(c => c[1]);
      return {
        name,
        q,
        x0: Math.min(...x) - 0.1,
        x1: Math.max(...x) + 0.1,
        y0: Math.min(...y) - 0.1,
        y1: Math.max(...y) + 0.1,
        top: Math.max(...(q.floors?.map(f => f.high) ?? [])),
      };
    }));
  }
  private planned?: {
    name: string;
    q: SceneConfig['zones'][string];
    x0: number;
    x1: number;
    y0: number;
    y1: number;
    top: number;
  }[];

  /** The zone a point is in: '' outdoors. In a doorway the nearest room counts. */
  zoneAt(p: THREE.Vector3) {
    if (this.world.ladder?.above(p.x, -p.z, p.y)) return '';
    const x = p.x;
    const y = -p.z;
    const z = p.y;
    const all = this.plans.filter(({ q, x0, x1, y0, y1 }) =>
      q.floors ? x >= x0 && x <= x1 && y >= y0 && y <= y1 : q.indoor,
    );
    if (!all.length) return '';
    for (const [dx, dy] of NEAR) {
      for (const { name, q } of all) {
        if (!q.indoor) continue;
        if (q.floors) {
          if (q.floors.some(f => z > f.low - 0.2 && z < f.high + 0.25 && within(f.plan, x + dx, y + dy))) return name;
        } else if (!dx && !dy) {
          const [lo, hi] = this.walls(name);
          if ([x, y, z].every((v, k) => v > lo[k] && v < hi[k])) return name;
        }
      }
      // High above the floor of a room and in no other one: the open space over a staircase, which no plan of a floor covers.
      for (const { name, q, top } of all)
        if (q.floors && z < top && q.floors.some(f => z > f.low && within(f.plan, x + dx, y + dy))) return name;
    }
    return '';
  }

  /** The sides of a room that look outdoors. */
  rim(zone: string) {
    const [lo, hi] = this.walls(zone);
    const floors = this.world.cfg.zones[zone].floors;
    const z = Math.max(lo[2], floors ? Math.min(...floors.map(f => f.low)) : lo[2]) + 1.3;
    const end = { lo: new THREE.Vector2(-1e4, -1e4), hi: new THREE.Vector2(1e4, 1e4) };
    const open = (at: (k: number) => number[]) => {
      let n = 0;
      for (let i = 0; i < 9; i++) {
        const [x, y] = at((i + 0.5) / 9);
        if (!this.zoneAt(new THREE.Vector3(x, z, -y))) n++;
      }
      return n > 4;
    };
    const x = (k: number) => lo[0] + (hi[0] - lo[0]) * k;
    const y = (k: number) => lo[1] + (hi[1] - lo[1]) * k;
    if (open(k => [lo[0] - 0.4, y(k)])) end.lo.x = lo[0];
    if (open(k => [hi[0] + 0.4, y(k)])) end.hi.x = hi[0];
    if (open(k => [x(k), lo[1] - 0.4])) end.lo.y = lo[1];
    if (open(k => [x(k), hi[1] + 0.4])) end.hi.y = hi[1];
    return end;
  }

  /** Whether a piece reaches past the outer wall of its room. */
  juts(mesh: THREE.Mesh, room?: Room) {
    const { rim } = room ?? {};
    if (!rim) return false;
    mesh.geometry.computeBoundingBox();
    const b = mesh.geometry.boundingBox!.clone().applyMatrix4(mesh.matrixWorld);
    return (
      b.min.x < rim.lo.x - 0.01 || b.max.x > rim.hi.x + 0.01 || -b.max.z < rim.lo.y - 0.01 || -b.min.z > rim.hi.y + 0.01
    );
  }

  /** The indoor room around a point. */
  roomAt(p: THREE.Vector3) {
    const z = this.zoneAt(p);
    return z ? this.world.rooms.get(z)! : null;
  }

  /** Whether something as large as the mower may reach into a room. */
  beside(room: string, p: THREE.Vector3) {
    if (!this.world.cfg.zones[room]) return false;
    const [lo, hi] = this.walls(room);
    return p.x > lo[0] - 1.3 && p.x < hi[0] + 1.3 && -p.z > lo[1] - 1.3 && -p.z < hi[1] + 1.3;
  }
  /** Where the mower is: in the shed, or anywhere outside, and in the garage too if it is near. */
  garage = ['outside'];

  /** The windows that a shade or a curtain hangs in front of, as one hole. */
  pane(room: string, way: number[], at: THREE.Vector3, shade = ''): Pane {
    const home = this.world.cfg.zone_of?.[room] ?? room;
    const out = toThree(way);
    const hole = new THREE.Box3();
    for (const g of this.world.cfg.gaps ?? [])
      if ([g.a, g.b].includes(home) && [g.a, g.b].includes('outside') && Math.abs(toThree(g.way).dot(out)) > 0.9) {
        const b = new THREE.Box3().setFromPoints(
          g.corners.map(c => new THREE.Vector3(...(c as [number, number, number]))),
        );
        const d = toThree(b.getCenter(new THREE.Vector3()).toArray()).sub(at).setY(0);
        if (d.length() < 2) hole.union(b);
      }
    if (hole.isEmpty()) hole.set(new THREE.Vector3(-1e3, -1e3, -1e3), new THREE.Vector3(1e3, 1e3, 1e3));
    hole.expandByVector(new THREE.Vector3(...(way.map(v => Math.abs(v)) as [number, number, number])));
    return { way: out, low: hole.min, high: hole.max, shade, rail: new THREE.Vector3(0, 0, 1e3) };
  }
}
