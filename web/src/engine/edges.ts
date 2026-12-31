// Smooth edges against bright light. The graphics card averages the samples of an edge before the picture gets its screen colors, so the edge
// between a dark window frame and a sunlit yard, a hundred times brighter, stays a staircase. Here everything in the house is drawn with
// bright light squeezed together, and spread out again after the averaging.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
const { float, max, uniform, vec4 } = tsl;

/** More gives smoother edges against the sun, less keeps a bright yard behind tinted glass truer. */
const SQUEEZE = 0.3;
const YARD = 0.7;
const EYE = 1.5;

/** How strongly bright light is squeezed: now (0 while light is measured, as for a reflection probe), in the last picture, and the brightness a yard behind glass has on the squeezed scale. */
const press = uniform(0);
const pressed = uniform(0);
const seen = uniform(0);
const top = (c: any) => max(c.r, c.g, c.b);
const squeeze = (c: any) => c.div(top(c).max(0).mul(press).add(1));
/** The true light of a picture that was drawn squeezed. by: how strongly, if it was not the last picture of the house. least: where the end of the scale is, below which stored numbers are too coarse to tell. */
export const spread = (c: any, by: any = pressed, least = 1e-3) => c.div(top(c).max(0).mul(by).oneMinus().max(least));
export const pressing = () => press.value;
/** How strongly the last picture was squeezed. */
export const wasPressed = () => pressed.value;

/** How much darker bright light behind colored glass is shown. */
export const dimmed = (bright: any) => float(1).div(top(bright).max(0).mul(press).mul(EYE).add(1));
/** For glass that colors what stands behind it: the factor for the squeezed picture, so that the light behind comes out times tint. bright: about how bright it is there.
 *  A daylit yard is so much brighter than the room that every color would end up white, so the brighter it is, the darker the glass gets, as an eye would see it. */
export const through = (tint: any, bright: any) => {
  const b = top(bright).max(0).mul(press).toVar();
  const t = tint.mul(dimmed(bright)).toVar();
  return t.mul(b.add(1)).div(top(t).mul(b).add(1));
};

const plain = (THREE.NodeMaterial.prototype as any).setupOutput;
(THREE.NodeMaterial.prototype as any).setupOutput = function (builder: any, node: any) {
  const c = plain.call(this, builder, node);
  if (builder.object?.isQuadMesh || this.isShadowPassMaterial || this.isTint) return c;
  if (!this.transparent || this.blending !== THREE.NormalBlending)
    return tsl.Fn(() => {
      const v = c.toVar();
      return vec4(squeeze(v.rgb), v.a);
    })();
  // Mixing squeezed light is only right for one brightness of what lies behind. For glass that is a yard that looks well lit through it, for the rest a floor.
  return tsl.Fn(() => {
    const v = c.toVar();
    const a = v.a.clamp(0, 1).toVar();
    const through = a.oneMinus();
    const behind = this.isGlass ? seen.div(through.add(seen).max(1e-4)).min(0.85) : seen.mul(0.25);
    const b = through.div(a.mul(behind).oneMinus()).oneMinus().toVar();
    return vec4(squeeze(v.rgb.mul(a)).div(b.max(1e-5)), b);
  })();
};
/** Draws the house squeezed, so that what looks white at this exposure is near the end of the scale. */
export function squeezed(exposure: number, draw: () => void) {
  press.value = pressed.value = SQUEEZE * exposure;
  seen.value = SQUEEZE * YARD;
  draw();
  press.value = seen.value = 0;
}
