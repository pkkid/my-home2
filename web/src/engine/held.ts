// Whether the visitor still holds what they pressed to use something: E or the mouse button. A finger only taps, so on phones it goes on by itself until the next tap.
import { touch } from './controls';
export class Held {
  private down = false;
  private since = 0;
  constructor() {
    const up = () => {
      if (!touch || performance.now() - this.since > 50) this.down = false;
    }; // the end of a tap comes in the same moment as its start
    addEventListener('keyup', e => {
      if (e.code === 'KeyE') up();
    });
    for (const e of ['pointerup', 'pointercancel', 'blur']) addEventListener(e, up);
  }
  begin() {
    this.down = true;
    this.since = performance.now();
  }
  get on() {
    return this.down;
  }
}
