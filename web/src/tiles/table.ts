// The box of the tile game. ../dining/box.ts has what it can do, and web/server/steeple-table.ts keeps the game.
import { NAME } from '../../server/steeple';
import type { SteepleTold } from '../../server/steeple-table';
import { Box } from '../dining/box';
import type { World } from '../engine/world';
import type { Game } from './game';

export const BOX = 'closet-foyer-left-game';
const EMPTY: SteepleTold = {
  up: false,
  seats: [],
  phase: 'set',
  laid: [],
  hand: -1,
  left: 0,
  aside: [],
  first: 0,
  turn: -1,
  slow: false,
};

export class TileTable extends Box<SteepleTold, Game> {
  constructor(world: World) {
    super(world, NAME, BOX, 'armful', EMPTY);
  }
  protected async make() {
    const { Game } = await import('./game');
    return new Game(this);
  }
  get begun() {
    return this.told.laid.length > 0;
  }
}
