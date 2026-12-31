// Sealed with Wax: its velvet pouch. ../dining/box.ts has what it can do, and web/server/letters-table.ts keeps the game.
import { NAME } from '../../server/letters';
import type { LettersTold } from '../../server/letters-table';
import { Box } from '../dining/box';
import type { World } from '../engine/world';
import type { Game } from './game';

export const POUCH = 'closet-foyer-left-pouch';
const EMPTY: LettersTold = {
  up: false,
  seats: [],
  phase: 'set',
  round: 0,
  n: 0,
  players: [],
  log: [],
  won: [],
  left: 0,
  aside: false,
  spare: [],
  first: 0,
  turn: -1,
  goal: 0,
  slow: false,
};

export class CardTable extends Box<LettersTold, Game> {
  constructor(world: World) {
    super(world, NAME, POUCH, 'thing', EMPTY);
  }
  protected async make() {
    const { Game } = await import('./game');
    return new Game(this);
  }
  get begun() {
    return this.told.n > 0;
  }
}
