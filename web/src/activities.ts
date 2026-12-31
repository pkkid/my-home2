// Everything a visitor can be in the middle of, and what it keeps from happening meanwhile. This is the only list of its kind: a new game, ride, or close-up job gets one line here.
// Whatever registers itself as world.closeup is covered already.
import type { Furniture } from './dev/furniture';
import type { World } from './engine/world';
import type { Player } from './engine/player';
import type { Hide } from './hide';
import type { LogBook } from './logbook';
import type { Race } from './race';
import type { Signs } from './signs';
import { training } from './upkeep/elliptical';

/**
 * What can be kept from happening.
 * book: the log book opens by itself. become: the visitor turns into somebody else. woes: low needs show their effects.
 * signs: somebody starts rock, paper, scissors. throw: the thing in the hand can be thrown.
 */
export type Event = 'book' | 'become' | 'woes' | 'signs' | 'throw';

interface Parts {
  world: World;
  player: Player;
  hide: Hide | null;
  signs: Signs | null;
  race: Race | null;
  book: LogBook | null;
  mover: () => Furniture | null;
}

const ALL: Event[] = ['book', 'become', 'woes', 'signs', 'throw'];
const PLAY: Event[] = ['book', 'become', 'woes'];

/** Says whether the visitor is in the middle of something that keeps an event from happening. */
export function activities({ world, player, hide, signs, race, book, mover }: Parts) {
  const list: [on: () => unknown, keeps: Event[]][] = [
    // With a screen of their own, or the eyes close to something
    [() => world.desks.busy, ALL],
    [() => world.headset.on, ALL],
    [() => world.scope.on, ALL],
    [() => world.chess?.busy, ALL],
    [() => world.boards.busy, ALL],
    [() => world.closeup?.busy, ALL],
    [() => world.lock.busy, ALL],
    [() => book?.busy, ['become', 'signs', 'throw']],

    // Games. A place that somebody keeps at the dining table does not count: they are up and about
    [() => hide && !hide.out, ['book', 'become']],
    [() => hide && !hide.idle, ['woes', 'signs']],
    [() => hide?.blind, ['throw']],
    [() => signs && !signs.out, PLAY],
    [() => world.chess?.playing, PLAY],
    [() => world.corn?.playing, PLAY],
    [() => world.corn?.game?.holding, ['signs', 'throw']],
    [() => world.dartroom.darts?.state === 'out', ALL],
    [() => world.dartroom.darts?.contest?.busy, PLAY],
    [() => race?.on, ['woes']],

    // Rides and climbs
    [() => world.mower?.riding, ['become', 'woes', 'signs', 'throw']],
    [() => world.ladder?.busyHere, ALL],
    [() => world.ladder?.mine, ['become', 'woes', 'signs', 'throw']],
    [() => world.ladder?.aloft(player.feet), ['woes']],
    [() => training.on, ['signs']],

    // The hands are busy
    [() => world.recital.piano?.playing, ['book', 'become', 'signs']],
    [() => world.tool, ['become', 'signs', 'throw']],
    [() => world.carry.busy, ['book', 'become', 'signs']],
    [() => world.carry.held, ['become']],
    [() => player.posture, ['signs']],
    [() => mover()?.busy, ['book', 'become', 'signs', 'throw']],
  ];
  return (event: Event) => list.some(([on, keeps]) => keeps.includes(event) && on());
}
