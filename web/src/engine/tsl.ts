// The shading language is typed too narrowly for chained swizzles, so use it untyped.
import * as nodes from 'three/tsl';
const { objectGroup, renderGroup, uniform, uniformArray } = nodes as any;
/** Numbers for shaders belong to the picture, not to each thing in it, so still things need no work of their own (see still.ts). own: for numbers that differ from thing to thing. */
export const tsl: any = {
  ...nodes,
  uniform: (...a: any[]) => uniform(...a).setGroup(renderGroup),
  uniformArray: (...a: any[]) => uniformArray(...a).setGroup(renderGroup),
  own: (...a: any[]) => uniform(...a).setGroup(objectGroup),
};
