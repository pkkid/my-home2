// Keeps the walk smooth on slower computers: when frames take too long, the picture is drawn a little smaller, as long as that helps.
const STEPS = [1, 0.87, 0.75, 0.65, 0.55];
const SLOW = 1 / 50;
const SPAN = 1.6; // SLOW: more than this for a frame is too long, in seconds. SPAN: how long it watches before it decides

export class Pace {
  private step = 0;
  private time = 0;
  private frames = 0;
  private longest = 0;
  private before = 0;
  private rest = 4;
  private settled = false;
  /** set: draws at this share of the full resolution. stuck: the walk stays slow whatever the resolution. */
  constructor(
    private set: (share: number) => void,
    private stuck: () => void = () => {},
  ) {}
  get share() {
    return STEPS[this.step];
  }

  /** Call for every frame with its real length in seconds. busy: while something loads, slow frames say nothing about the computer. */
  tick(dt: number, busy: boolean) {
    if (this.settled || busy || dt > 0.25) {
      this.time = this.frames = this.longest = 0;
      return;
    } // a hidden tab, or a hitch
    if (this.rest > 0) {
      this.rest -= dt;
      return;
    }
    this.time += dt;
    this.frames++;
    this.longest = Math.max(this.longest, dt);
    if (this.time < SPAN) return;
    const mean = (this.time - this.longest) / Math.max(1, this.frames - 1);
    this.time = this.frames = this.longest = 0;
    if (this.before && mean > this.before * 0.94) {
      this.step--;
      this.set(this.share);
      this.settled = true;
      this.stuck();
      return;
    } // a smaller picture did not help, so something else is slow. Back to the sharper one
    this.before = 0;
    if (mean <= SLOW) return;
    if (this.step === STEPS.length - 1) {
      this.settled = true;
      this.stuck();
      return;
    }
    this.before = mean;
    this.step++;
    this.rest = 0.6;
    this.set(this.share);
  }
}
