// House files use Blender axes (x right, y toward the backyard, z up). Three.js uses y up.
import { Vector3 } from 'three/webgpu';
import { tsl } from './tsl';
export const toThree = (p: number[]) => new Vector3(p[0], p[2], -p[1]);
export const toHouse3 = (p: Vector3) => new Vector3(p.x, -p.z, p.y);
export const toHouse = (n: any) => tsl.vec3(n.x, n.z.negate(), n.y);
/** Where the surface is, in the world. Read inside the triangle even for edge pixels: guessing past
 *  the edge of a thin sliver lands far away, often in the sun, and shows as a bright speck. */
export const surfacePoint: any = tsl
  .varying(tsl.modelWorldMatrix.mul(tsl.positionLocal).xyz)
  .setInterpolation('perspective', 'centroid');
