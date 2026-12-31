// Curtains stir a little: from the ceiling fan of their room, as it picks up speed and until it has stopped, and from the breeze when a door to the yard beside them is open.
// All curtains share one list of numbers, and each one only knows its line in it. So they need no shader of their own, and a curtain that hangs still costs nothing.
import * as THREE from 'three/webgpu';
import type { Cover } from './covers';
import type { Pane } from './materials';
import { tsl } from './tsl';
import type { Wind } from './wind';
const { dot, float, int, modelWorldMatrix, positionGeometry, sin, uniformArray, vec2, vec3, vec4 } = tsl;

const LINES = 16;
const FULL = 5.2;
const FAN = 0.013;
const DOOR = 0.024; // FULL: the speed of a fan. FAN, DOOR: how far the lower edge goes, in meters
interface Drape {
  line: number;
  cover: Cover;
  at: THREE.Vector3;
  top: number;
  low: number;
  fan: { speed: number; at: THREE.Vector3 } | null;
  doors: { open: () => number; at: THREE.Vector3 }[];
}

export class Drapes {
  /** What stirs each one: the fan, the breeze, and where it hangs from and ends. Line 0 is for everything that stays still. */
  private lines = Array.from({ length: LINES }, () => new THREE.Vector4(0, 0, 1, 0));
  private list = uniformArray(this.lines, 'vec4');
  private known = new Map<string, number>();
  private all: Drape[] = [];
  rest = false;
  constructor(private wind: Wind) {}

  /** Where a point of the cloth goes, in the axes of its own shape. line: its number in the list. way: out of the window. */
  move(line: any, way: any) {
    const q = this.list.element(int(line)).toVar();
    const at = modelWorldMatrix.mul(vec4(positionGeometry, 1)).xyz.toVar();
    const free = q.z.sub(at.y).div(q.z.sub(q.w).max(0.1)).clamp(0, 1).pow(1.6);
    const along = dot(at.xz, vec2(way.z.negate(), way.x)).toVar();
    const t = this.wind.time;
    const fan = sin(t.mul(2.3).add(along.mul(4.1)))
      .mul(0.3)
      .add(sin(t.mul(3.9).add(along.mul(9.7)).add(at.y.mul(2.2))).mul(0.18))
      .add(0.5);
    const slow = sin(t.mul(0.83).add(along.mul(1.7)))
      .mul(0.32)
      .add(sin(t.mul(1.71).add(along.mul(5.3)).add(at.y.mul(1.4))).mul(0.2))
      .add(0.5);
    const far = q.x.mul(fan).add(q.y.mul(slow)).mul(free);
    const side = vec3(way.z.negate(), float(0), way.x).mul(sin(t.mul(1.37).add(along.mul(3.3))).mul(0.3));
    return positionGeometry.add(this.wind.toLocal(side.sub(way).mul(far))); // into the room, away from the glass
  }

  /** The line for a curtain in front of this window. Both halves share it when they share their cloth. */
  line(pane: Pane) {
    const key = [...pane.low.toArray(), ...pane.high.toArray()].map(v => v.toFixed(2)).join();
    let n = this.known.get(key);
    if (n === undefined) {
      n = this.known.size + 1;
      this.known.set(key, (n = n < LINES ? n : 0));
    }
    pane.line = n;
    return n;
  }
  /** fan: in the same room. doors: to the yard, in the same room. */
  add(cover: Cover, line: number, fan: Drape['fan'], doors: Drape['doors']) {
    if (!line || (!fan && !doors.length)) return;
    const box = new THREE.Box3();
    for (const m of cover.meshes) box.union(m.geometry.boundingBox!.clone().applyMatrix4(m.matrixWorld));
    this.all.push({
      line,
      cover,
      at: box.getCenter(new THREE.Vector3()),
      top: box.max.y - 0.06,
      low: box.min.y,
      fan,
      doors,
    });
  }
  /** Fans push the air a little later than they turn. */
  tick(dt: number) {
    if (this.rest || !this.all.length) return;
    const next = new Map<number, THREE.Vector4>();
    for (const { line, at, top, low, fan, doors } of this.all) {
      const near = (p: THREE.Vector3, full: number, none: number) =>
        1 - THREE.MathUtils.smoothstep(Math.hypot(p.x - at.x, p.z - at.z), full, none);
      const blow = fan ? (Math.max(0, fan.speed - 0.03) / FULL) * (0.3 + 0.7 * near(fan.at, 1.2, 4)) : 0;
      const breeze = doors.reduce((m, d) => Math.max(m, d.open() * near(d.at, 1.2, 4.5)), 0);
      const q = next.get(line);
      next.set(
        line,
        new THREE.Vector4(
          Math.max(q?.x ?? 0, blow * blow * FAN),
          Math.max(q?.y ?? 0, breeze * DOOR),
          Math.max(q?.z ?? -1e3, top),
          Math.min(q?.w ?? 1e3, low),
        ),
      );
    }
    for (const [n, v] of next) {
      const q = this.lines[n];
      const damp = (a: number, b: number) => (Math.abs(a - b) < 1e-5 ? b : THREE.MathUtils.damp(a, b, 0.9, dt));
      q.set(damp(q.x, v.x), damp(q.y, v.y), v.z, v.w);
    }
  }
  /** For tests: how far the lower edge of each one goes, in meters. */
  get much() {
    return this.all.map(d => ({ id: d.cover.cfg.id, fan: this.lines[d.line].x, breeze: this.lines[d.line].y }));
  }
}
