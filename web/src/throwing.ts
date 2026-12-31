// Q does two things while a visitor holds something that can be thrown: a tap puts it down, and holding it winds up for a throw that goes farther the longer it is held. Phones have a button for the throw.
import { FULL, TAP, wound } from './engine/throws';
import { touch } from './engine/controls';
import type { World } from './engine/world';

export class Throwing {
  /** For how long the key or the button is down, in seconds, or -1. */
  private held = -1;
  private bar = document.createElement('div');
  private button: HTMLButtonElement | null = null;
  private by: 'key' | 'finger' = 'key';
  /** free: whether hands are free for this right now. tap: what a short press does. */
  constructor(
    private world: World,
    private free: () => boolean,
    private tap: () => void,
  ) {
    this.bar.id = 'swing';
    this.bar.append(document.createElement('i'));
    this.bar.hidden = true;
    document.body.append(this.bar);
    addEventListener('keyup', e => {
      if (e.code === 'KeyQ' && this.by === 'key') this.release();
    });
    const stop = () => this.cancel();
    addEventListener('blur', stop);
    document.addEventListener('visibilitychange', stop);
    if (touch) {
      const b = (this.button = document.createElement('button'));
      b.id = 'toss';
      b.textContent = 'Hold to throw';
      b.hidden = true;
      let id = -1;
      b.onpointerdown = e => {
        e.preventDefault();
        if (!this.can) return;
        id = e.pointerId;
        b.setPointerCapture(id);
        this.by = 'finger';
        this.held = TAP;
      };
      b.onpointerup = e => {
        if (e.pointerId === id) this.release();
      };
      b.onpointercancel = stop;
      document.body.append(b);
    }
  }
  /** Whether what is in the hand can be thrown here. */
  get can() {
    return this.free() && this.world.carry.throwable;
  }
  /** The arm is drawn back. */
  get on() {
    return this.held >= TAP;
  }
  /** Q was pressed. True if it waits to see whether it is held. */
  press() {
    if (!this.can) return false;
    this.by = 'key';
    this.held = 0;
    return true;
  }
  private release() {
    const { held } = this;
    if (held < 0) return;
    this.cancel();
    const far = wound(held);
    if (far < 0) this.tap();
    else if (this.can) this.world.carry.hurl(far);
  }
  private cancel() {
    this.held = -1;
    this.world.carry.wind = -1;
  }
  tick(dt: number) {
    if (this.held >= 0) {
      if (!this.can) this.cancel();
      else {
        this.held = Math.min(this.held + dt, TAP + FULL);
        this.world.carry.wind = wound(this.held);
      }
    }
    if (this.bar.hidden === this.on) this.bar.hidden = !this.on;
    if (this.on) (this.bar.firstElementChild as HTMLElement).style.height = `${wound(this.held) * 100}%`;
    if (this.button) {
      const hide = !this.can;
      if (this.button.hidden !== hide) this.button.hidden = hide;
    }
  }
  /** What stands beside the hint for putting it down. */
  get hint() {
    return this.on
      ? touch
        ? ''
        : '<span>Let go to throw it</span>'
      : !this.can || touch
        ? ''
        : '<kbd>Hold Q</kbd>Throw it';
  }
}
