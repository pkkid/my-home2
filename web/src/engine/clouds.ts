// Now and then a small cloud passes in front of the sun: its light goes most of the way, shadows pale, and then it breaks through again.
// The light in the light maps stays as it is. The whole picture gets a little darker instead, and the sun is held back by the rest, so nothing has to be put together anew.
import * as THREE from 'three/webgpu';
import type { Sky } from './sky';

const SUN = 0.2;
const ALL = 0.8; // what is left behind the thickest part: of the sun, and of the sky with all light that the sun sends around corners
const FIRST = [80, 170];
const WAIT = [150, 340];
const IN = [4, 6.5];
const STAY = [6, 15];
const GONE = 0.7; // seconds. GONE: when the time of day changes
const between = ([a, b]: number[]) => a + Math.random() * (b - a);
const soft = (k: number) => k * k * (3 - 2 * k);

export class Clouds {
  /** How thick the cloud is, from 0 to 1. */
  private k = 0;
  private until = between(FIRST);
  private phase: 'clear' | 'comes' | 'stays' | 'goes' = 'clear';
  private take = 5;
  private thick = 1;
  constructor(private sky: Sky) {}
  /** How bright everything is under it. */
  get overcast() {
    return THREE.MathUtils.lerp(1, ALL, soft(this.k) * this.thick);
  }
  /** Lets one come now. */
  come() {
    this.phase = 'comes';
    this.take = between(IN);
    this.thick = 0.75 + Math.random() * 0.25;
  }

  /** open: the sun shines, and the time of day is not changing. */
  tick(dt: number, open: boolean) {
    if (!open) {
      if (this.phase !== 'clear' || this.k) {
        this.k = Math.max(0, this.k - dt / GONE);
        this.shade();
        if (!this.k) this.clear();
      }
      return;
    }
    if (this.phase === 'clear') {
      if ((this.until -= dt) < 0) this.come();
      return;
    }
    if (this.phase === 'comes') {
      this.k = Math.min(1, this.k + dt / this.take);
      if (this.k === 1) {
        this.phase = 'stays';
        this.until = between(STAY);
      }
    } else if (this.phase === 'stays') {
      if ((this.until -= dt) < 0) {
        this.phase = 'goes';
        this.take = between(IN) * 0.8;
      }
      return;
    } else {
      this.k = Math.max(0, this.k - dt / this.take);
      if (!this.k) this.clear();
    }
    this.shade();
  }
  private clear() {
    this.phase = 'clear';
    this.until = between(WAIT);
  }
  private shade() {
    const k = soft(this.k) * this.thick;
    this.sky.veil(THREE.MathUtils.lerp(1, SUN, k) / THREE.MathUtils.lerp(1, ALL, k));
  }
}
