// What the games at the dining table share while the eyes are over the board: moving the table below the pointer, and saying what the others did.
import * as THREE from 'three/webgpu';
import { calm, touch } from '../engine/controls';
import './reach.css';

const SLACK = touch ? 9 : 5; // pixels. Whoever moves less than that while the button is down meant a click

/** Hold and drag moves the table, the wheel or two fingers bring it closer, and a pointer at the edge of the screen pushes it along. */
export class Reach {
  /** How far the table was moved, in meters, and how much closer it is than usual. */
  readonly pan = new THREE.Vector2();
  zoom = 1;
  private far = -1;
  private fingers = new Map<number, [number, number]>();
  private pinch = 0;
  /** live: the eyes are over this board. */
  constructor(live: () => boolean, closer: (by: number) => void, roll: (dy: number) => boolean) {
    addEventListener(
      'wheel',
      e => {
        if (live() && !roll(e.deltaY)) closer(Math.exp(-e.deltaY * 0.0012));
      },
      { passive: true },
    );
    if (!touch) return;
    addEventListener(
      'pointerdown',
      e => {
        if (live()) {
          this.fingers.set(e.pointerId, [e.clientX, e.clientY]);
          this.pinch = 0;
        }
      },
      true,
    );
    for (const n of ['pointerup', 'pointercancel'])
      addEventListener(
        n,
        e => {
          this.fingers.delete((e as PointerEvent).pointerId);
          this.pinch = 0;
        },
        true,
      );
    addEventListener(
      'pointermove',
      e => {
        if (!live() || !this.fingers.has(e.pointerId)) return;
        this.fingers.set(e.pointerId, [e.clientX, e.clientY]);
        if (this.fingers.size !== 2) return;
        const [a, b] = [...this.fingers.values()];
        const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (this.pinch) closer(d / this.pinch);
        this.pinch = d;
        this.far = -1;
      },
      true,
    );
  }
  home() {
    this.pan.set(0, 0);
    this.zoom = 1;
  }
  /** The button went down over the table. */
  start() {
    if (this.fingers.size < 2) this.far = 0;
  }
  /** It came up again. True: that was a click. */
  end() {
    const { far } = this;
    this.far = -1;
    return far >= 0 && far <= SLACK;
  }
  stop() {
    this.far = -1;
    this.fingers.clear();
  }
  /** The pointer moved. k: meters on the table for one pixel. flat: how far the eyes are from looking straight down, as the sine of their angle. */
  drag(dx: number, dy: number, k: number, flat: number) {
    if (this.far < 0 || this.fingers.size > 1) return;
    this.far += Math.hypot(dx, dy);
    if (this.far <= SLACK) return;
    this.pan.x -= dx * k;
    this.pan.y -= (dy * k) / flat;
  }
  /** s: how far in this moment. */
  push(p: THREE.Vector2, s: number, edge = 12) {
    if (p.x < edge) this.pan.x -= s;
    if (p.x > innerWidth - edge) this.pan.x += s;
    if (p.y < edge) this.pan.y -= s;
    if (p.y > innerHeight - edge) this.pan.y += s;
  }
  /** What is below the pointer stays there. at: that spot, seen from where the eyes look when nothing was moved. */
  closer(by: number, at: { x: number; y: number } | null, least: number, most: number) {
    const was = this.zoom;
    this.zoom = THREE.MathUtils.clamp(was * by, least, most);
    const k = 1 - was / this.zoom;
    if (at) {
      this.pan.x += (at.x - this.pan.x) * k;
      this.pan.y += (at.y - this.pan.y) * k;
    }
    if (this.zoom <= 1 && by < 1) this.pan.multiplyScalar(0.7);
  }
  within(x: number, y: number) {
    this.pan.x = THREE.MathUtils.clamp(this.pan.x, -x, x);
    this.pan.y = THREE.MathUtils.clamp(this.pan.y, -y, y);
  }
}

/** What the others did, one thing after the other, in the middle of the picture and long enough to read. */
export class Story {
  private el = document.createElement('div');
  private queue: { text: string; color: string; picture: string }[] = [];
  private t = 0;
  private long = 0;
  constructor() {
    this.el.className = 'tablestory';
    this.el.hidden = true;
    this.el.setAttribute('role', 'status');
    document.body.append(this.el);
  }
  /** color: of whoever did it. picture: a small one beside the words. */
  tell(text: string, color = '#33302b', picture = '') {
    this.queue.push({ text, color, picture });
  }
  /** Something is still being told. The computers wait for that. */
  get busy() {
    return this.long > 0 || this.queue.length > 0;
  }
  clear() {
    this.queue = [];
    this.long = 0;
    this.el.hidden = true;
  }
  tick(dt: number, on: boolean) {
    if (!on) {
      if (this.busy) this.clear();
      return;
    }
    this.t += dt;
    const more = this.queue.length;
    if (this.long && this.t < this.long * (more > 1 ? 0.55 : more ? 0.8 : 1)) return;
    const next = this.queue.shift();
    if (!next) {
      if (this.long) this.clear();
      return;
    }
    this.t = 0;
    this.long = Math.min(5.5, 1.5 + next.text.length * 0.042);
    this.el.style.setProperty('--c', next.color);
    this.el.replaceChildren();
    if (next.picture) {
      const i = new Image();
      i.src = next.picture;
      i.alt = '';
      this.el.append(i);
    }
    const p = document.createElement('p');
    p.textContent = next.text;
    this.el.append(p);
    this.el.hidden = false;
    if (!calm)
      this.el.animate(
        [
          { opacity: 0, transform: 'translateY(8px)' },
          { opacity: 1, transform: 'none' },
        ],
        { duration: 220, easing: 'ease-out' },
      );
  }
}
