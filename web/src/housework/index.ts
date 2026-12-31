// The small chores indoors, all in one place. How often each comes back is in web/server/housework.ts.
import type { Chores } from '../chores';
import type { World } from '../engine/world';
import { upkeep } from '../upkeep';
import { yardwork } from '../yard';
import { Aquarium } from './aquarium';
import { Beds } from './beds';
import { Dinner } from './dinner';
import { Dishes } from './dishes';
import { Boiler } from '../engine/boiler';
import { Aquariums } from './fish';
import { Fruit } from './fruit';
import { Laundry } from './laundry';
import { Mail } from '../mail/mail';
import { Meals } from './meals';
import { Houseplants } from './plants';
import { Bathwear } from './bathwear';
import { Washing } from './washing';
import { Wiping } from './wiping';

export interface Work {
  tick(dt: number, eye: { x: number; y: number; z: number }): void;
}

export class Housework {
  readonly all: Work[];
  constructor(world: World, chores: Chores) {
    const plants = new Houseplants(world, chores);
    const dishes = new Dishes(world, chores);
    const fish = new Aquariums(world, chores);
    new Meals(world, dishes);
    this.all = [
      plants,
      fish,
      new Aquarium(world, chores, (o, at) => fish.offer(o, at)),
      dishes,
      new Dinner(world, dishes),
      new Laundry(world, chores),
      new Wiping(world, chores),
      new Beds(world, chores),
      new Fruit(world),
      new Washing(world),
      new Bathwear(world),
      new Boiler(world, chores),
      new Mail(world, chores),
      ...yardwork(world, chores, plants),
      ...upkeep(world, chores),
    ];
  }
  tick(dt: number, eye: { x: number; y: number; z: number }) {
    for (const w of this.all) w.tick(dt, eye);
  }
}
