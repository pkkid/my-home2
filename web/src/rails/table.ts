// The box of the train game. ../dining/box.ts has what it can do, and web/server/rails-table.ts keeps the game.
import { NAME } from '../../server/rails';
import { EMPTY, type RailsTold } from '../../server/rails-table';
import { Box } from '../dining/box';
import type { World } from '../engine/world';
import type { Game } from './game';

export const BOX = 'closet-foyer-left-rails';

export class RailTable extends Box<RailsTold, Game> {
  constructor(world: World) {
    super(world, NAME, BOX, 'lying', EMPTY);
  }
  protected async make() {
    const { Game } = await import('./game');
    return new Game(this);
  }
  get begun() {
    return this.on || this.told.n > 0;
  }
}
