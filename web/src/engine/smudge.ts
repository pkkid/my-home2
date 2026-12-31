// Dirt on somebody who has not washed for a while: smudges on clothes, arms, and hands. It is a few lines in the materials that everybody already has, the same for all, and only its numbers differ. So
// it shows in mirrors, to the others, and on the visitor's own arms, and nobody needs a shader of their own.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
const { abs, dot, float, mix, own, positionGeometry, sin, smoothstep, vec3 } = tsl;

const MUD = [0.075, 0.05, 0.028];
const SIZE = 21;
const SOON = 1.2; // its color in linear light, how small the spots are, and how fast they come and go

export class Smudge {
  /** 0 to 3, see `dirt` in needs.ts, and whether the hands were washed meanwhile. */
  step = 0;
  clean = false;
  private much: any = own(0);
  private hands: any = own(0);
  private wrist: any = own(new THREE.Vector3(9, 9, 9));
  private way: any = own(new THREE.Vector3(1, 0, 0));
  private seed: any;
  constructor(seed: number) {
    this.seed = own(seed);
  }
  /** Where the right hand begins while the body is at rest, and which way it goes from there. */
  arm(elbow: THREE.Vector3, wrist: THREE.Vector3) {
    this.wrist.value.copy(wrist);
    this.way.value.copy(wrist).sub(elbow).normalize();
  }
  tick(dt: number) {
    for (const [n, to] of [
      [this.much, this.step / 3],
      [this.hands, this.clean ? 0 : this.step / 3],
    ] as const)
      if (n.value !== to) n.value = Math.abs(n.value - to) < 0.004 ? to : THREE.MathUtils.damp(n.value, to, SOON, dt);
  }
  /** The color of a surface with the dirt on it. part: how much of it can get dirty. arm: it is an arm, whose hand has a number of its own. */
  over(color: any, part: any = float(1), arm = false) {
    const p = positionGeometry.mul(SIZE).add(this.seed).toVar();
    const a = p.add(sin(p.yzx.mul(1.3).add(1.7)).mul(0.9)).toVar();
    const b = a.add(sin(a.zxy.mul(2.3)).mul(0.45)).toVar();
    const s = sin(b).toVar();
    const spots = s.x.mul(s.y).add(s.y.mul(s.z)).add(s.z.mul(s.x)).toVar();
    const fine = sin(b.yzx.mul(7.1))
      .dot(sin(b.zxy.mul(5.3)))
      .mul(0.2);
    const at = arm ? dot(vec3(abs(positionGeometry.x), positionGeometry.yz).sub(this.wrist), this.way) : null;
    const much = at ? mix(this.much, this.hands, smoothstep(-0.03, 0.01, at)) : this.much;
    const from = mix(float(1.45), float(-0.1), much).toVar();
    return mix(
      color,
      vec3(...MUD),
      smoothstep(
        from,
        from.add(0.42),
        spots.add(fine).add(
          sin(p.yzx.mul(0.21))
            .x.mul(sin(p.zxy.mul(0.17)).y)
            .mul(0.7),
        ),
      )
        .mul(smoothstep(0, 0.12, much))
        .mul(0.78)
        .mul(part),
    );
  }
}
