// Takes out of a scene what this house does not use (house.ts). The things themselves stay where they are, as ordinary still furniture.
import { on } from '../house';
import type { SceneConfig } from './scene';

export function switched(c: SceneConfig): SceneConfig {
  if (!on.mower) c.mower = undefined;
  if (!on.ladder) c.ladder = undefined;
  if (!on.corn) c.corn = undefined;
  if (!on.darts) c.darts = [];
  if (!on.chores) {
    c.tools = [];
    c.tend = [];
    c.soaps = [];
  }
  if (!on.carry) {
    c.small = [];
    c.carry = c.carry.filter(t => t.kind === 'remote');
  }
  if (!on.tvs) {
    c.tvs = [];
    c.tv = undefined;
    c.lamps = Object.fromEntries(Object.entries(c.lamps).filter(([, l]) => !l.tv));
  }
  const uses: Record<string, boolean> = {
    bar: on.cooking,
    grill: on.cooking,
    snack: on.needs,
    boiler: on.chores,
    panel: on.breakers,
    network: on.breakers,
    lock: on.lock,
    note: on.lock,
  };
  c.does = (c.does ?? []).filter(d => uses[d.what]);
  return c;
}
