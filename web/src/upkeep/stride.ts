// How the walker in the craft room answers the feet of whoever trains on it. A is a step with the left foot, D one with the right, in turn. The heavy wheel inside gets up to speed slowly:
// steps that are much faster than it turns slip, and without steps, or with slow ones, it drags and comes to a stop. No drawing in here, so stride.test.mjs can try it.
export const MILES = 6.9,
  TOP = 1.45; // miles in an hour for one turn in a second, and the most turns in a second: together 10 miles an hour
const SLACK = 1.9;
const EASY = 0.45;
const PUSH = 0.5;
const DRAG = 0.05;
const AIR = 0.2;
const SAID = 2.2; // SLACK: how much faster than the wheel feet may be. EASY: a wheel that stands counts as this fast, or nobody could start

export class Stride {
  /** Turns in a second. */
  speed = 0;
  /** Miles in this visit. Getting off only pauses them. */
  miles = 0;
  /** Seconds in motion for them. */
  time = 0;
  /** Quarters of a mile so far, and how long the last whole mile took, in seconds of motion. */
  quarters = 0;
  mile = 0;
  private from = 0;
  /** How much it struggles, 0 to 1. */
  struggle = 0;
  /** What to tell the visitor, or nothing. */
  say = '';
  private side = 0;
  private since = 9;
  private said = 0;
  start() {
    this.speed = this.struggle = this.side = this.said = 0;
    this.say = '';
    this.since = 9;
  }
  /** One step: -1 left, 1 right. */
  step(side: number) {
    if (side === this.side) {
      this.tell('The other foot now', 0.35);
      this.speed *= 0.94;
      return false;
    }
    const pace = 1 / (2 * Math.max(0.12, Math.min(2.5, this.since)));
    const first = this.since > 2.5;
    this.side = side;
    this.since = 0;
    if (first) {
      this.speed = Math.max(this.speed, 0.16);
      return true;
    }
    if (pace > Math.max(this.speed, EASY) * SLACK) {
      this.tell('Too fast. Build up slowly', 1);
      this.speed *= 0.93;
      return false;
    }
    this.speed = Math.min(TOP, this.speed + Math.max(0, pace - this.speed) * PUSH + 0.03);
    return true;
  }
  private tell(say: string, much: number) {
    this.say = say;
    this.said = SAID;
    this.struggle = Math.max(this.struggle, much);
  }
  /** Returns true when another quarter of a mile is done. */
  tick(dt: number) {
    this.since += dt;
    const late = this.speed > 0.05 && this.since > 0.95 / Math.max(this.speed, 0.35);
    if (late) this.tell(this.speed > 0.3 ? 'Too slow. Keep stepping' : 'Almost standing still', 0.55);
    this.speed = Math.max(0, this.speed - (DRAG + this.speed * AIR) * dt * (late ? 2.4 : 1));
    this.struggle *= Math.exp(-2.2 * dt);
    if (this.speed > 0.02) {
      this.miles += (this.mph / 3600) * dt;
      this.time += dt;
    } else this.speed = 0;
    if ((this.said -= dt) <= 0) this.say = '';
    if (this.miles * 4 < this.quarters + 1) return false;
    if (!(++this.quarters % 4)) {
      this.mile = this.time - this.from;
      this.from = this.time;
    }
    return true;
  }
  get mph() {
    return this.speed * MILES;
  }
}
