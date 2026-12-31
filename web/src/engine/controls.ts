// Keyboard, mouse, and touch. Says where the visitor wants to walk and look, and what they press.
import { on as uses } from '../house';
import * as THREE from 'three/webgpu';
import type { Player } from './player';

export const touch = matchMedia('(pointer: coarse)').matches,
  calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Something in the house with a screen of its own, which gets the keys, the mouse, and fingers while it is used: a PC. */
export interface Taker {
  readonly busy: unknown;
  key(code: string, down: boolean, again?: boolean): boolean;
  release(): void;
  slide(dx: number, dy: number): void;
  press(down: boolean): void;
  point(x: number, y: number, what: 'move' | 'down' | 'up'): void;
  stick(x: number, y: number): void;
}

/** The same with the eyes close to a thing in the house. aim turns the head there, look moves the eyes and returns how wide they see, and line is what the prompt says. */
export interface Closeup extends Taker {
  paused: boolean;
  readonly line: string;
  leave(): void;
  aim(player: Player, dt: number): void;
  look(camera: THREE.PerspectiveCamera, usual: number, dt: number): number | null;
}

/** A pointer for the buttons on the screen, while the visitor holds Tab and the game keeps the mouse. tap: Tab was only pressed. useful: whether there is anything to click right now. roll: the mouse wheel. */
export interface Pointer {
  readonly useful: boolean;
  tap(): void;
  free(on: boolean): void;
  slide(dx: number, dy: number): void;
  press(): void;
  roll(dy: number): void;
}

/** Several of them, of which one at most is used at a time. */
export const takers = (...all: (() => Taker | null)[]): Taker => {
  const now = () => {
    for (const f of all) {
      const t = f();
      if (t?.busy) return t;
    }
    return null;
  };
  return {
    get busy() {
      return now()?.busy;
    },
    key: (c, d, a) => now()?.key(c, d, a) ?? false,
    release: () => now()?.release(),
    slide: (x, y) => now()?.slide(x, y),
    press: d => now()?.press(d),
    point: (x, y, w) => now()?.point(x, y, w),
    stick: (x, y) => now()?.stick(x, y),
  };
};

const HOLD = 250; // how long Tab is down, in ms, before it means the pointer

export class Controls {
  entered = false;
  readonly keys = new Set<string>();
  private pushed = new THREE.Vector2();
  private drag: { id: number; x: number; y: number; moved: number } | null = null;
  private locked = false;
  private wanted = false; // take the mouse at the next walking key, because the browser will not give it without one
  private refused = false;
  /** While held, nothing the visitor presses reaches the game. */
  held = false;
  private hint = document.createElement('div');
  /** Called when the visitor took the mouse back, with Esc or by going to another window. */
  freed = () => {};
  /** Whether the arrow keys walk. */
  arrows = true;
  /** How far the view turns with the mouse. 1 is as usual. */
  fine = 1;

  /** What C does on the mower instead: another view. True if it did. */
  view = () => false;
  taker: Taker | null = null;
  pointer: Pointer | null = null;
  private free = false;
  private get taken() {
    return this.taker?.busy ? this.taker : null;
  }

  constructor(
    private canvas: HTMLCanvasElement,
    private player: Player,
    use: (clicked: boolean) => void,
    press: (code: string, e: KeyboardEvent) => void,
  ) {
    const keys = this.keys;
    addEventListener('keydown', e => {
      if (e.ctrlKey || e.metaKey) {
        keys.clear();
        return;
      } // a Mac never reports keys released under Cmd
      if (!this.entered || this.held) return;
      if (this.taken) {
        if (this.wanted && !e.repeat && !/^(Escape|F\d+)$/.test(e.code)) this.grab();
        if (this.taken.key(e.code, true, e.repeat)) {
          if (/^(Arrow.+|Space|Tab|Enter)$/.test(e.code)) e.preventDefault();
          return;
        }
      }
      if (
        e.code === 'Tab' &&
        !e.altKey &&
        !e.shiftKey &&
        this.pointer &&
        (this.locked || (this.pointer.useful && document.activeElement === canvas))
      ) {
        e.preventDefault();
        if (!e.repeat && !this.tab && !this.free && this.pointer.useful)
          this.tab = window.setTimeout(() => {
            this.tab = 0;
            if (this.locked) this.point(true);
          }, HOLD);
        return;
      }
      if (this.free) {
        if (!e.repeat && /^Key[TM]$/.test(e.code)) press(e.code, e);
        return;
      } // nothing in the house is used meanwhile
      keys.add(e.code);
      if (this.wanted && !e.repeat && /^(Key[WASD]|Arrow.+)$/.test(e.code)) this.grab();
      if (!e.repeat) {
        if (e.code === 'KeyE') use(false);
        else if (e.code === 'Space') player.jump();
        else if (e.code === 'KeyC') this.down();
        else if (e.code === 'KeyX' && uses.games) player.hide();
        else press(e.code, e);
      } else if (!this.arrows && e.code.startsWith('Arrow')) press(e.code, e);
      if (document.activeElement === canvas && (e.code.startsWith('Arrow') || e.code === 'Space')) e.preventDefault();
    });
    addEventListener('keyup', e => {
      if (e.code === 'Tab') {
        if (this.tab) {
          this.untab();
          this.pointer!.tap();
        }
        this.point(false);
      }
      if (e.code === 'KeyC') this.let();
      keys.delete(e.code);
      this.taken?.key(e.code, false);
    });
    const letGo = () => {
      this.untab();
      this.point(false);
      this.let();
      keys.clear();
      this.taken?.release();
      this.drag = null;
    };
    addEventListener('blur', letGo);
    document.addEventListener('visibilitychange', letGo);
    addEventListener('pointercancel', () => {
      this.drag = null;
    });
    this.hint.id = 'grab';
    (document.getElementById('words') ?? document.body).append(this.hint);
    document.addEventListener('pointerlockchange', () => {
      const had = this.locked;
      this.locked = document.pointerLockElement === canvas;
      if (this.locked) {
        this.wanted = this.refused = false;
        this.drag = null;
      } else {
        this.point(false);
        if (had && this.entered && !this.held) this.freed();
      }
      this.tell();
    });
    addEventListener(
      'wheel',
      e => {
        if (this.free) this.pointer!.roll(e.deltaY);
      },
      { passive: true },
    );
    document.addEventListener('pointerlockerror', () => {
      this.refused = true;
      this.tell();
    });
    canvas.addEventListener('contextmenu', e => {
      if (this.taken) e.preventDefault();
    });
    canvas.addEventListener('mousedown', e => {
      if (e.button === 2 && this.locked) this.taken?.key('MouseRight', true);
    });
    canvas.addEventListener('pointerdown', e => {
      if (e.button !== 0 || this.held) return;
      if (this.free) {
        this.pointer!.press();
        return;
      }
      if (this.locked) {
        if (this.taken) this.taken.press(true);
        else use(true);
        return;
      }
      if (this.taken) this.taken.point(e.clientX, e.clientY, 'down');
      this.drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: 0 };
      canvas.setPointerCapture(e.pointerId);
      if (!touch) this.enter();
    }); // dragging is only for touch, and for browsers that refuse to give the mouse
    addEventListener('pointermove', e => {
      const d = this.drag;
      if (this.held) return;
      if (this.free) {
        this.pointer!.slide(e.movementX, e.movementY);
        return;
      }
      if (this.taken) {
        if (this.locked) this.taken.slide(e.movementX, e.movementY);
        else if (d && e.pointerId === d.id) this.taken.point(e.clientX, e.clientY, 'move');
      } else if (this.locked) player.turn(e.movementX * 0.0021 * this.fine, e.movementY * 0.0021 * this.fine);
      else if (d && e.pointerId === d.id && !e.buttons) this.drag = null;
      else if (d && e.pointerId === d.id) {
        const dx = e.clientX - d.x;
        const dy = e.clientY - d.y;
        d.x = e.clientX;
        d.y = e.clientY;
        d.moved += Math.abs(dx) + Math.abs(dy);
        player.turn(dx * 0.0042 * this.fine, dy * 0.0042 * this.fine);
      }
    });
    addEventListener('pointerup', e => {
      const d = this.drag;
      if (this.locked && e.button === 0) this.taken?.press(false);
      if (d && e.pointerId === d.id) {
        if (this.taken) this.taken.point(e.clientX, e.clientY, 'up');
        else if (touch && d.moved < 8) use(true);
        this.drag = null;
      }
    });
    if (touch) {
      this.stick();
      for (const [id, text, act] of [
        ['jump', 'Jump', () => player.jump()],
        ['duck', 'Duck', () => this.down()],
        ['pose', 'Hide', () => player.hide()],
      ] as const) {
        if (id === 'pose' && !uses.games) continue;
        const b = document.createElement('button');
        b.id = id;
        b.textContent = text;
        b.onpointerdown = e => {
          e.preventDefault();
          if (this.entered && !this.held) act();
        };
        if (id === 'duck') b.onpointerup = b.onpointercancel = () => this.let();
        document.body.append(b);
      }
    }
  }

  /** C ducks at once. Whoever keeps holding it goes lower, and then lies down. Pressed again, it gets up from any of them, and holding it does no more then. */
  private down() {
    this.let();
    if (this.view()) return;
    if (!this.player.duck()) return;
    this.lying = [
      [400, () => this.player.lower()],
      [1000, () => this.player.lie()],
    ].map(([ms, go]) =>
      window.setTimeout(() => {
        if (!this.held) (go as () => void)();
      }, ms as number),
    );
  }
  private let() {
    for (const t of this.lying) clearTimeout(t);
    this.lying = [];
  }
  private lying: number[] = [];
  private tab = 0;
  private untab() {
    clearTimeout(this.tab);
    this.tab = 0;
  }

  /** Starts walking: the game takes the mouse, and moving it turns the head. Esc gives it back. */
  enter() {
    this.resume();
    this.grab();
  }

  /** Takes the mouse. Browsers allow it only right after a key or click, and refuse for about a second after Esc. */
  grab(again = 2) {
    if (!touch && !this.locked && !this.held)
      (this.canvas.requestPointerLock() as any)?.catch?.((e: Error) => {
        if (again)
          setTimeout(() => {
            if (this.entered) this.grab(again - 1);
          }, 700);
        else console.warn('The browser did not give the mouse:', e.message);
      });
  }

  /** Says how to look around while the game does not have the mouse. */
  private tell() {
    this.hint.textContent = this.refused
      ? 'Drag to look around, or click again to use the mouse'
      : 'Click to look around with the mouse';
    this.hint.hidden = touch || !this.entered || this.locked || this.held;
  }

  /** Gives the visitor a pointer, or takes it away. They stand still meanwhile. */
  private point(on: boolean) {
    if (on === this.free) return;
    this.free = on;
    if (on) {
      this.let();
      this.keys.clear();
      this.player.halt();
    }
    this.pointer!.free(on);
  }

  hold(on: boolean) {
    this.untab();
    this.point(false);
    this.held = on;
    this.taken?.release();
    this.keys.clear();
    this.drag = null;
    this.pushed.set(0, 0);
    this.player.halt();
    this.tell();
  }

  /** Back in the game without a click, after a reload. The game takes the mouse again at the first step or click. */
  resume() {
    this.entered = this.wanted = true;
    this.tell();
    document.getElementById('start')!.classList.add('gone');
    this.canvas.focus();
  }

  private stick() {
    const s = document.getElementById('stick')!;
    const knob = s.firstElementChild as HTMLElement;
    const pushed = this.pushed;
    s.hidden = false;
    const at = (e: PointerEvent) => {
      const r = s.getBoundingClientRect();
      pushed.set(((e.clientX - r.x) / r.width) * 2 - 1, 1 - ((e.clientY - r.y) / r.height) * 2).clampLength(0, 1);
      knob.style.transform = `translate(${pushed.x * 33}px, ${-pushed.y * 33}px)`;
    };
    s.onpointerdown = e => {
      s.setPointerCapture(e.pointerId);
      at(e);
    };
    s.onpointermove = e => {
      if (s.hasPointerCapture(e.pointerId)) at(e);
    };
    s.onpointerup = s.onpointercancel = () => {
      pushed.set(0, 0);
      knob.style.transform = '';
    };
  }

  /** Passes the wish to move on to the player. Call once per frame. */
  steer() {
    if (touch) document.body.classList.toggle('low', this.player.hides);
    if (this.taken) {
      this.taken.stick(this.pushed.x, this.pushed.y);
      this.player.move.set(0, 0);
      this.player.fast = false;
      return;
    }
    const { keys, pushed, player, arrows } = this;
    const k = (a: string, b: string) => (keys.has(a) || (arrows && keys.has(b)) ? 1 : 0);
    player.move.set(
      k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft') + pushed.x,
      k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown') + pushed.y,
    );
    player.fast = keys.has('ShiftLeft') || keys.has('ShiftRight');
  }
}
