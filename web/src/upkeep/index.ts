// The small chores that keep a house going, and a few things that only do the visitor good. How often each chore comes back is in web/server/upkeep.ts.
import type { Chores } from '../chores';
import type { World } from '../engine/world';
import type { Work } from '../housework/index';
import { Bulb } from './bulb';
import { Coffee } from './coffee';
import { Elliptical } from './elliptical';
import { Grill } from './grill';
import { Hinge } from './hinge';
import { Lint } from './lint';
import { Pillows } from './pillows';
import { Playthings } from './playthings';
import { Porch } from './porch';
import { Printer } from './printer';
import { Reader } from './reader';
import { Snacks } from './snacks';
import { Sodas } from './sodas';
import { Teeth } from './teeth';
import { Toolbox } from './toolbox';

export const upkeep = (world: World, chores: Chores): Work[] => [
  new Lint(world, chores),
  new Grill(world, chores),
  new Porch(world, chores),
  new Sodas(world, chores),
  new Bulb(world, chores),
  new Hinge(world, chores),
  new Coffee(world),
  new Teeth(world),
  new Pillows(world),
  new Elliptical(world),
  new Printer(world),
  new Toolbox(world, chores),
  new Snacks(world),
  new Playthings(world),
  new Reader(world),
];
