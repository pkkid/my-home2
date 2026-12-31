// How sound gets through the house. It goes the same ways as a visitor: through doorways and open doors. Closed doors, windows, and walls muffle it.
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import type { Gap } from './sight';
import type { Veil } from './sound';

/** What gets through a doorway, an open door to the yard, a closed door, and a wall or a window. */
const WAY: Veil = { loud: 0.85, clear: 0.9 };
const AJAR: Veil = { loud: 0.65, clear: 0.95 };
const DOOR: Veil = { loud: 0.22, clear: 0.4 };
const PANE: Veil = { loud: 0.2, clear: 0.3 };
const WALL: Veil = { loud: 0.06, clear: 0.15 };
export interface Heard extends Veil {
  /** How long the way is up to the last doorway. */
  far: number;
}

export class Hearing {
  private ways = new Map<string, { gap: Gap; to: string; mid: THREE.Vector3 }[]>();
  private from = new Map<string, Heard>();
  private key = '';
  private eye = new THREE.Vector3(1e9, 0, 0);
  /** open: how far a hole is open, from 0 to 1. A doorway without a door is always open, a window never. */
  constructor(
    gaps: Gap[],
    private open: (gap: Gap) => number,
  ) {
    for (const gap of gaps) {
      const mid = toThree(gap.corners.reduce((s, c) => s.map((v, k) => v + c[k] / gap.corners.length), [0, 0, 0]));
      for (const [a, b] of [
        [gap.a, gap.b],
        [gap.b, gap.a],
      ])
        this.ways.set(a, [...(this.ways.get(a) ?? []), { gap, to: b, mid }]);
    }
  }
  /** Works out what can be heard from here. True if that changed. */
  listen(ear: THREE.Vector3, zone: string) {
    const state: string[] = [zone];
    for (const [z, list] of this.ways) for (const w of list) if (w.gap.a === z) state.push(this.open(w.gap).toFixed(1));
    const key = state.join();
    if (key === this.key && ear.distanceToSquared(this.eye) < 0.25) return false;
    this.key = key;
    this.eye.copy(ear);
    const { from } = this;
    const at = new Map([[zone, ear.clone()]]);
    const left = new Set([zone]);
    from.clear();
    from.set(zone, { loud: 1, clear: 1, far: 0 });
    while (left.size) {
      const next = [...left].reduce((a, b) => (from.get(b)!.loud > from.get(a)!.loud ? b : a));
      left.delete(next);
      const here = from.get(next)!;
      const spot = at.get(next)!;
      for (const { gap, to, mid } of this.ways.get(next) ?? []) {
        const k = Math.sqrt(this.open(gap));
        const out = to === 'outside' || next === 'outside';
        const shut = out ? PANE : DOOR;
        const full = out ? AJAR : WAY;
        const loud = here.loud * THREE.MathUtils.lerp(shut.loud, full.loud, k);
        if (loud <= (from.get(to)?.loud ?? 0)) continue;
        from.set(to, {
          loud,
          clear: here.clear * THREE.MathUtils.lerp(shut.clear, full.clear, k),
          far: here.far + spot.distanceTo(mid),
        });
        at.set(to, mid);
        left.add(to);
      }
    }
    return true;
  }
  /** What arrives from a room or from outdoors. */
  of(zone: string): Heard {
    const h = this.from.get(zone || 'outside');
    return h && h.loud > WALL.loud ? h : { ...WALL, far: 0 };
  }
}
