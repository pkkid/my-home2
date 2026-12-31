// The raised beds in the yard: how thirsty each one is. Thirsty leaves hang and look duller, and the soil is light and dry. Watered soil is dark. Everything happens in the shader, for all plants of a bed at once.
import { BEDS } from '../../server/yard';
import { toHouse } from './coords';
import { tsl } from './tsl';
const { float, mix, modelWorldMatrix, positionGeometry, step, uniform, vec3, vec4 } = tsl;

const LEAVES = /^(leaf-(basil|herb-fine|lettuce|onion|pea|strawberry)|stem-green|petal-)/;
const SOIL = -0.2; // SOIL: about the height of the soil, z of the house
/** Whether a material belongs to the beds, and what it is there. */
export const grows = (id: string, wind: boolean): '' | 'leaf' | 'soil' =>
  id === 'soil-potting' ? 'soil' : wind && LEAVES.test(id) ? 'leaf' : '';

export class Beds {
  /** 0: fresh, 1: as thirsty as it gets. */
  readonly thirst: any[] = BEDS.map(() => uniform(0));
  /** How thirsty the bed at this point is, and 0 anywhere else. */
  private at(p: any) {
    return BEDS.map(([x0, y0, x1, y1], i) =>
      step(x0 - 0.35, p.x)
        .mul(step(p.x, x1 + 0.35))
        .mul(step(y0 - 0.35, p.y))
        .mul(step(p.y, y1 + 0.35))
        .mul(this.thirst[i]),
    ).reduce((a, b) => a.add(b));
  }
  private get here() {
    return toHouse(modelWorldMatrix.mul(vec4(positionGeometry, 1)).xyz);
  }
  /** How far a point hangs down, in the world. */
  hang(sway: any) {
    const p = this.here.toVar();
    const dry = this.at(p);
    return vec3(0, dry.mul(p.z.sub(SOIL).max(0).mul(0.3).add(sway.x.min(2).mul(0.022))).negate(), 0);
  }
  color(what: 'leaf' | 'soil', c: any) {
    const dry = tsl.varying(this.at(this.here));
    return what === 'leaf' ? c.mul(mix(vec3(1), vec3(0.95, 0.8, 0.5), dry)) : c.mul(mix(float(0.78), float(1.7), dry));
  }
}
