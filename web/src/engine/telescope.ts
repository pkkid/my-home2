// The telescope in the living room. At night it shows the stars (stars/heaven.ts, loaded only when somebody looks). By day it shows what is outside the window, larger.
import * as THREE from 'three/webgpu';
import type { Finds } from '../stars/finds';
import type { Heaven } from '../stars/heaven';
import { toHouse3, toThree } from './coords';
import type { Player, Seat } from './player';
import type { Usable, World } from './world';

import { on } from '../house';

const ID = 'telescope';
const RAD = Math.PI / 180;
const EYE = [-0.15, -0.17, 0.98]; // EYE: where the eye goes, from the foot of the telescope, before it is turned
const YARD = { narrow: 5, wide: 24, side: 34, low: -3, high: 34, sun: 13 }; // by day: how much of the view it shows, how far it turns from the way of the window, and how far it stays away from the sun, in degrees
const STARS = { narrow: 0.2, wide: 40, low: 7, high: 87 };
const FADE = 0.28;

export class Telescope {
  /** Somebody looks through it, or is about to. */
  on = false;
  private shows: 'sky' | 'yard' | null = null;
  private black = 0;
  private wait = 0;
  private missed = 0;
  private since = 0;
  private time = '';
  private seat: Seat | null = null;
  private player: Player | null = null;
  private heaven: Heaven | null = null;
  private finds: Finds | null = null;
  private opening: Promise<void> | null = null;
  private base: { yaw: number; pitch: number } | null = null;
  private fingers = new Map<number, [number, number]>();
  private apart = 0;
  /** Where it looks and where it is on the way to, for both skies. up, side: in degrees. It stays as it was left. */
  private views = {
    sky: { now: { up: 42, side: 133, fov: 40 }, to: { up: 42, side: 133, fov: 40 }, fresh: true },
    yard: { now: { up: 9, side: 0, fov: 20 }, to: { up: 9, side: 0, fov: 20 }, fresh: true },
  };
  private cover = document.createElement('div');
  private label = document.createElement('span');
  private said = '';

  constructor(private world: World) {
    this.cover.id = 'scope';
    this.cover.hidden = true;
    this.cover.append(document.createElement('i'), this.label);
    this.label.setAttribute('role', 'status');
    (document.getElementById('dot') ?? document.body.lastElementChild)?.before(this.cover);
    addEventListener(
      'wheel',
      e => {
        if (!this.on || !document.getElementById('start')?.classList.contains('gone')) return;
        e.preventDefault();
        this.zoom(Math.exp(THREE.MathUtils.clamp(e.deltaY * (e.deltaMode ? 30 : 1), -160, 160) * 0.0016));
      },
      { passive: false },
    );
    const lift = (e: PointerEvent) => {
      if (this.fingers.delete(e.pointerId)) this.apart = 0;
    };
    addEventListener('pointerup', lift);
    addEventListener('pointercancel', lift);
    addEventListener('pointerdown', e => {
      if (this.on && e.pointerType === 'touch' && (e.target as HTMLElement).id === 'view')
        this.fingers.set(e.pointerId, [e.clientX, e.clientY]);
    });
    addEventListener('pointermove', e => {
      const f = this.fingers.get(e.pointerId);
      if (!f) return;
      f[0] = e.clientX;
      f[1] = e.clientY;
      if (this.fingers.size !== 2) return;
      const [a, b] = [...this.fingers.values()];
      const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (this.apart) this.zoom(this.apart / Math.max(20, d));
      this.apart = d;
    });
  }

  /** Nothing of the house has to be drawn now. */
  get dark() {
    return this.shows === 'sky';
  }
  /** The picture is black, so everything may jump. */
  get blind() {
    return this.on && this.black >= 1;
  }
  /** What can be done at the eyepiece. It is said only at first, so that nothing hides the view. */
  get action(): Usable {
    return { label: () => 'Step back', use: () => this.player?.leave(), silent: () => this.since > 7 };
  }

  /** What the thing in the middle of the view has to do with the telescope. at: where it was hit. */
  offer(at: THREE.Vector3): Usable | null {
    const p = this.world.cfg.placed?.[ID];
    if (!on.telescope || !p || this.on || this.world.taken(ID)) return null;
    const h = at.y - p[2];
    if (h < 0.03 || h > 1.24 || Math.hypot(at.x - p[0], -at.z - p[1]) > (h > 0.8 ? 0.27 : 0.2)) return null;
    return { label: () => 'Look through the telescope', use: () => this.look(p) };
  }
  private look(p: number[]) {
    const { world } = this;
    const a = p[3] * RAD;
    const turn = (x: number, y: number) =>
      new THREE.Vector3(x * Math.cos(a) - y * Math.sin(a), 0, -(x * Math.sin(a) + y * Math.cos(a)));
    const eye = turn(EYE[0], EYE[1]).add(new THREE.Vector3(p[0], p[2] + EYE[2], -p[1]));
    const camera = world.eyes.position;
    if (world.carry.held) world.putting.aside();
    // Looks along the tube, a little down to the eyepiece. Where the visitor stood is free, so they stay there.
    if (this.views.sky.fresh) {
      const w = turn(1, 0);
      this.views.sky.now.side = this.views.sky.to.side = THREE.MathUtils.euclideanModulo(
        Math.atan2(-w.x, w.z) / RAD,
        360,
      );
    }
    this.on = true;
    this.shows = null;
    this.black = this.wait = this.since = 0;
    this.base = null;
    this.time = world.day.timeName;
    this.seat = {
      id: ID,
      eye,
      way: turn(0, 1),
      stand: new THREE.Vector3(camera.x, p[2], camera.z),
      lying: false,
      stands: true,
    };
    if (world.day.night) this.load();
    world.sit(this.seat, () => this.close());
  }
  private close() {
    this.on = false;
    this.fingers.clear();
    this.apart = 0;
    if (this.shows) this.black = 1;
    this.shows = null;
    this.world.clock?.tick(this.missed);
    this.missed = 0;
  }
  private load() {
    this.opening ??= Promise.all([import('../stars/heaven'), import('../stars/finds')])
      .then(async ([{ Heaven }, { Finds }]) => {
        const m = toHouse3(this.world.sky.sun.position).normalize();
        this.heaven = await Heaven.open(
          this.world.renderer,
          [Math.asin(m.z) / RAD, THREE.MathUtils.euclideanModulo(Math.atan2(-m.x, -m.y) / RAD, 360)],
          this.world.still_,
        );
        this.finds = new Finds(this.cover, this.world.still_, () =>
          this.world.sounds.play('chime', this.world.eyes.position, 1.3, 0.22),
        );
      })
      .catch(e => {
        console.warn('The stars did not load:', (e as Error).message);
        this.opening = null;
        if (this.on) this.player?.leave();
      });
  }

  zoom(by: number) {
    const w = this.world.day.night ? 'sky' : 'yard';
    const { narrow, wide } = w === 'sky' ? STARS : YARD;
    const t = this.views[w].to;
    if (this.on) t.fov = THREE.MathUtils.clamp(t.fov * by, narrow, wide);
  }

  /** Call after the visitor was moved. Returns the field of view to draw the house with, or null to leave it. */
  tick(dt: number, player: Player, camera: THREE.PerspectiveCamera, usual: number): number | null {
    this.player = player;
    const { world } = this;
    const want = world.day.night ? 'sky' : 'yard';
    let fov: number | null = null;
    if (!this.on) this.black = Math.max(0, this.black - dt / 0.4);
    else if (player.settled) {
      this.since += dt;
      if (this.time !== world.day.timeName) {
        this.time = world.day.timeName;
        this.shows = null;
        this.black = 1;
        this.wait = want === 'yard' ? 3.1 : 0.3;
      }
      if (want === 'sky') this.load();
      this.base ??= { yaw: player.yaw, pitch: player.pitch };
      const v = this.views[want];
      const ready = want === 'yard' ? this.since > 0.9 : !!this.heaven;
      // What the mouse or the finger would have turned the head by turns the telescope, slower the closer it looks.
      const dx = player.yaw - this.base.yaw;
      const dy = player.pitch - this.base.pitch;
      const k = v.now.fov / 70 / RAD;
      player.yaw = this.base.yaw;
      player.pitch = this.base.pitch;
      if (this.shows && this.fingers.size < 2 && (dx || dy)) this.turn(want, dx * k, dy * k);
      const s = 1 - Math.exp(-dt * (world.still_ ? 60 : 8));
      const n = v.now;
      const t = v.to;
      n.up += (t.up - n.up) * s;
      n.side += (t.side - n.side) * s;
      n.fov *= (t.fov / n.fov) ** s;
      if (Math.abs(t.side - n.side) + Math.abs(t.up - n.up) < n.fov * 1e-5) {
        n.side = t.side;
        n.up = t.up;
      }
      if (Math.abs(t.fov / n.fov - 1) < 1e-4) n.fov = t.fov;
      if (this.shows) this.black = Math.max(0, this.black - dt / 0.5);
      else {
        this.black = Math.min(1, this.black + dt / FADE);
        if (this.black === 1) {
          if ((this.wait -= dt) < 0 && ready) {
            this.shows = want;
            v.fresh = false;
          }
        }
      }
      if (this.shows === 'sky') {
        this.missed += dt;
        const h = this.heaven!;
        h.alt = n.up;
        h.az = THREE.MathUtils.euclideanModulo(n.side, 360);
        h.fov = n.fov;
      } else if ((want === 'yard' && this.black === 1) || this.shows === 'yard') {
        const w = this.window();
        camera.position.copy(w.at);
        camera.rotation.set(n.up * RAD, w.yaw - n.side * RAD, 0, 'YXZ');
        fov = (n.fov * usual) / 65;
      }
    }
    this.finds?.tick(dt, this.heaven, this.on && this.shows === 'sky' && this.black < 0.5);
    const name = this.shows === 'sky' && this.black < 0.5 ? this.heaven!.name : '';
    if (name !== this.said) {
      this.said = name;
      this.label.textContent = name;
    }
    this.cover.hidden = this.black <= 0 && !this.shows;
    this.cover.classList.toggle('round', !!this.shows);
    (this.cover.firstChild as HTMLElement).style.opacity = this.black.toFixed(3);
    return fov;
  }
  private turn(w: 'sky' | 'yard', dx: number, dy: number) {
    const { to } = this.views[w];
    const old = { ...to };
    to.up = THREE.MathUtils.clamp(to.up + dy, w === 'sky' ? STARS.low : YARD.low, w === 'sky' ? STARS.high : YARD.high);
    to.side -= dx / (w === 'sky' ? Math.max(0.12, Math.cos(to.up * RAD)) : 1);
    if (w === 'sky') return;
    to.side = THREE.MathUtils.clamp(to.side, -YARD.side, YARD.side);
    const sun = this.world.sky.sun.position;
    const a = this.window().yaw - to.side * RAD;
    const c = Math.cos(to.up * RAD);
    if (
      new THREE.Vector3(-Math.sin(a) * c, Math.sin(to.up * RAD), -Math.cos(a) * c).angleTo(sun) <
      YARD.sun * RAD + (to.fov / 2) * RAD
    )
      Object.assign(to, old); // never into the sun
  }
  /** Just outside the window it stands at. From there, neither the glass nor a shade is in the way. */
  private window() {
    const p = this.world.cfg.placed![ID];
    const home = this.world.plan.zoneAt(toThree([p[0], p[1], p[2] + 1]));
    const all = (this.world.cfg.gaps ?? [])
      .filter(g => g.b === 'outside' && g.a === home)
      .map(g => {
        const m = [0, 1, 2].map(i => g.corners.reduce((s, c) => s + c[i], 0) / g.corners.length);
        return { m, way: g.way, far: Math.hypot(m[0] - p[0], m[1] - p[1]) };
      })
      .sort((a, b) => a.far - b.far)[0];
    const { m, way } = all;
    return {
      at: new THREE.Vector3(m[0] + way[0] * 0.45, m[2] + 0.1, -(m[1] + way[1] * 0.45)),
      yaw: Math.atan2(-way[0], way[1]),
    };
  }

  draw(dt: number) {
    this.heaven!.draw(dt);
  }
  /** After the picture: the eyes go back to where the visitor is. */
  back(camera: THREE.Camera) {
    if (this.shows === 'yard' && this.seat) camera.position.copy(this.seat.eye);
  }
}
