// The dining table belongs to one game at a time. The service decides which one (SHARED in web/server/visitors.ts). Here is what the games share: the centerpiece makes room for all of them, and the box of the
// game that is out is not in the closet.
import * as THREE from 'three/webgpu';
import type { Choice } from '../engine/choices';
import { reshape } from '../engine/flat';
import type { Usable, World } from '../engine/world';

type Thing = World['carry']['things'][number];

export const TABLE = 'dining-table',
  TRAY = 'dining-tray',
  HIGH = 0.754,
  WIDE = 1.92,
  DEEP = 1.02,
  SURE = 3000;
/** A game that can lie on the table. */
export interface Guest {
  readonly name: string;
  readonly told: { up: boolean; phase: string; seats: { who: number; away: boolean; stand: boolean }[] };
  readonly begun: boolean;
  ask(...m: unknown[]): void;
}
const guests: { game: Guest; box: string }[] = [];
const hidden = new Set<string>();
let bare: boolean | null = null;
export function join(world: World, game: Guest, box: string) {
  guests.push({ game, box });
  const { carry } = world;
  const was = carry.absent;
  carry.absent = t => was(t) || (t.cfg.item === box && hidden.has(box));
}
/** The other game that is out right now. */
export const other = (game: Guest) => guests.find(g => g.game !== game && g.game.told.up)?.game ?? null;
/** Somebody else is playing it. */
export const taken = (game: Guest, me: number) =>
  game.told.phase !== 'over' && game.told.seats.some(s => s.who >= 0 && s.who !== 9 && s.who !== me && !s.away);
/** The button that packs up a game nobody is in the middle of. */
export const packs = (game: Guest, me: number): Choice[] =>
  (game.told.phase !== 'set' && game.told.phase !== 'over') || taken(game, me)
    ? []
    : [['Pack up the game', () => game.ask('down')]];
/** Called by every game all the time. Does something only after a game came out or was packed up. */
export function dress(world: World) {
  if (!world.kept.has('dining') || !world.kept.has('hall')) return;
  const up = guests.some(g => g.game.told.up);
  let any = false;
  if (up !== bare) {
    bare = up;
    any = true;
    for (const [name, o] of world.objects) if (name.startsWith(`${TRAY}/`)) o.visible = !up;
    world.contacts.move(TRAY, up ? null : new THREE.Matrix4());
  }
  for (const { game, box } of guests)
    if (game.told.up !== hidden.has(box)) {
      any = true;
      const { carry } = world;
      const t = carry.things.find(q => q.cfg.item === box) ?? (game.told.up ? world.small.cut(box) : null);
      if (game.told.up) hidden.add(box);
      else hidden.delete(box);
      if (game.told.up && t && carry.held === t) carry.put(null);
    }
  if (any) {
    world.carry.shut();
    reshape();
    world.sky.shadows.touch();
  }
}
const spot = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);
const ROOM = 0.55; // how far around a table the box in the hand still means the table: also over the chairs
/** The box or pouch of a game that somebody brought to its table: in the hand, or lying on it. q: where the visitor looks, seen from the middle of the table. Null if it is not here. */
export function brought(
  world: World,
  item: string,
  q: THREE.Vector3,
  center: THREE.Vector3,
  turn: number,
  wide: number,
  deep: number,
): Thing | null {
  const over = (v: THREE.Vector3, more: number) => Math.abs(v.x) < wide / 2 + more && Math.abs(v.z) < deep / 2 + more;
  const { carry } = world;
  if (carry.held) return carry.held.cfg.item === item && over(q, ROOM) && q.y > -0.8 && q.y < 0.5 ? carry.held : null;
  if (!over(q, 0.02) || q.y < -0.06 || q.y > 0.3) return null;
  const t = carry.things.find(t => t.cfg.item === item && t.holder < 0 && t.put);
  if (!t) return null;
  t.root.getWorldPosition(spot).sub(center).applyAxisAngle(UP, -turn);
  return over(spot, 0.05) && Math.abs(spot.y) < 0.2 ? t : null;
}
/** Puts it away, because the game comes out of it. */
export function emptied(world: World, t: Thing) {
  const { carry } = world;
  if (carry.held !== t) carry.take(t);
  carry.put(null);
}
/** What to say about it as long as no table is close. */
export function tell(world: World, item: string, kind: string, line: string) {
  const { hints } = world.carry;
  const was = hints.get(kind);
  hints.set(kind, t => (t.cfg.item === item ? line : (was?.(t) ?? '')));
}
/** What the box in the hand offers at the table: to set the game up, after packing up the one that lies there. */
export function setUp(world: World, game: Guest, box: Thing, open: () => void, sure: { at: number }): Usable {
  const it = offered(world, game, box, open, sure);
  return box === world.carry.held
    ? it
    : { ...it, also: () => ({ label: `Take ${game.name}`, use: () => world.carry.take(box) }) };
}
function offered(world: World, game: Guest, box: Thing, open: () => void, sure: { at: number }): Usable {
  const there = other(game);
  const go = () => {
    sure.at = 0;
    emptied(world, box);
    if (there) there.ask('down');
    game.ask('up');
    open();
  };
  if (!there) return { label: () => `Set up ${game.name}`, use: go };
  if (taken(there, world.who)) return { label: () => `Somebody plays ${there.name} here`, use: () => {} };
  if (there.begun && there.told.phase !== 'over' && performance.now() > sure.at)
    return {
      label: () => `Pack up ${there.name} first`,
      use: () => {
        sure.at = performance.now() + SURE;
      },
    };
  return {
    label: () => (there.begun ? `Yes, and set up ${game.name}` : `Pack up ${there.name}, set up ${game.name}`),
    use: go,
  };
}
