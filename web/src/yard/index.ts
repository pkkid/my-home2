// The chores outdoors besides mowing and washing. How often each comes back, and where things are, is in web/server/yard.ts.
import type { Chores } from '../chores';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';
import type { Houseplants } from '../housework/plants';
import { Ball } from './ball';
import { Cushions } from './cushions';
import { Garden } from './garden';
import { Gutters } from './gutters';
import { GardenHose } from './hose';
import { Leak } from './leak';
import { Propane } from './propane';
import { Trash } from './trash';

export const yardwork = (world: World, chores: Chores, plants: Houseplants): Work[] => [
  new Leak(world, chores),
  new Gutters(world, chores),
  new Ball(world, chores),
  new Garden(world, chores, plants),
  new Trash(world, chores),
  new Propane(world, chores),
  new Cushions(world, chores),
  new GardenHose(world, chores),
];
