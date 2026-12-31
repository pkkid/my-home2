// The TV: what is on the screen, its sound, and the color of the light it throws into the room. While nobody is in the room
// it shows landscapes that fade into each other. For somebody who watches, it plays a video: YouTube's (stream.ts), or ours.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
const { mix, texture, uniform } = tsl;

const LINEAR = Float32Array.from(
  { length: 256 },
  (_, i) => new THREE.Color().setRGB(i / 255, 0, 0, THREE.SRGBColorSpace).r,
);
const HOLD = 9;
const FADE = 2.5; // seconds a landscape stays, and how long it takes to change
const BLACK = () => {
  const t = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
  t.needsUpdate = true;
  return t;
};

interface Slide {
  map: THREE.Texture;
  color: THREE.Vector3;
}

export class Tv {
  /** Average color of the picture. A white screen is 1. */
  readonly color = new THREE.Vector3();
  on = false;
  /** 1 while the screen is a window in the 3D picture, with a video player behind it. Only shine on the glass is drawn then. */
  readonly hole: any = uniform(0);
  private silent = false;
  private watched = false;
  private covered = false;
  private video = document.createElement('video');
  private film: THREE.VideoTexture;
  private small: CanvasRenderingContext2D;
  private wait = 0;
  private goal = new THREE.Vector3();
  private slides: Promise<Slide>[] = [];
  private names: string[] | null = null;
  private a: Slide = { map: BLACK(), color: new THREE.Vector3() };
  private b: Slide = {
    map: BLACK(),
    color: new THREE.Vector3(),
  }; /* never the same texture: Three.js would merge the two and the fade would be gone */
  private at = 0;
  private clock = 0;
  private busy = false;
  private nodeA: any = null;
  private nodeB: any = null;
  private fade = uniform(1);
  private drift = uniform(new THREE.Vector2());
  private playing = uniform(0);

  /** base: the folder with loop.mp4, slides.json, and the landscapes. */
  constructor(private base: string) {
    const v = this.video;
    v.src = `${base}/loop.mp4`;
    v.loop = v.playsInline = true;
    v.preload = 'none';
    v.crossOrigin = 'anonymous';
    this.film = new THREE.VideoTexture(v);
    this.film.colorSpace = THREE.SRGBColorSpace;
    this.film.minFilter = this.film.magFilter = THREE.LinearFilter;
    this.film.generateMipmaps = false;
    const c = document.createElement('canvas');
    c.width = 16;
    c.height = 9;
    this.small = c.getContext('2d', { willReadFrequently: true })!;
  }

  /** The picture as a color, for coordinates from 0 to 1 over the screen. */
  picture(uv: any) {
    // Every landscape moves in very slowly, so the screen never stands completely still.
    const near = (d: any) => uv.sub(0.5).mul(d.mul(-0.05).add(0.985)).add(0.5);
    this.nodeA = texture(this.a.map, near(this.drift.x));
    this.nodeB = texture(this.b.map, near(this.drift.y));
    return mix(mix(this.nodeA.rgb, this.nodeB.rgb, this.fade), texture(this.film, uv).rgb, this.playing);
  }

  get mute() {
    return this.silent;
  }
  set mute(on: boolean) {
    this.silent = on;
    this.sound();
  }
  /** Somebody is in the room. covered: another player shows on the screen, so ours runs on without sound and colors the light. */
  watch(on: boolean, covered: boolean) {
    if (on === this.watched && covered === this.covered) return;
    this.watched = on;
    this.covered = covered;
    this.hole.value = covered ? 1 : 0;
    this.run();
  }
  private sound() {
    this.video.muted = this.silent || this.covered;
  }

  turn(on: boolean) {
    if (on === this.on) return;
    this.on = on;
    if (on) this.open();
    this.run();
  }
  private run() {
    const { video } = this;
    const play = this.on && this.watched;
    this.sound();
    this.playing.value = play ? 1 : 0;
    this.wait = 0;
    if (!play) {
      video.pause();
      return;
    }
    // Browsers play sound only after the visitor pressed something. Without that the picture still runs.
    video.play().catch(() => {
      video.muted = true;
      video.play().catch(e => {
        if (this.watched) {
          console.warn('The TV picture did not start:', e.message);
          this.playing.value = 0;
        }
      });
    });
  }

  /** The landscapes load only when the TV is first turned on, one ahead of the one that shows. */
  private open() {
    if (!this.names) {
      this.names = [];
      fetch(`${this.base}/slides.json`)
        .then(r => r.json())
        .then(n => {
          this.names = n;
          this.next();
        })
        .catch(e => console.warn('No landscapes for the TV:', e.message));
    }
  }
  private slide(i: number) {
    return (this.slides[i] ??= new THREE.TextureLoader().loadAsync(`${this.base}/${this.names![i]}`).then(map => {
      map.colorSpace = THREE.SRGBColorSpace;
      map.generateMipmaps = true;
      map.minFilter = THREE.LinearMipmapLinearFilter;
      map.anisotropy = 8;
      return { map, color: this.average(map.image as CanvasImageSource, new THREE.Vector3()) };
    }));
  }
  private next() {
    const n = this.names?.length;
    if (!n || this.busy) return;
    this.busy = true;
    this.slide(this.at % n)
      .then(s => {
        this.a = this.b;
        this.b = s;
        if (this.nodeA) {
          this.nodeA.value = this.a.map;
          this.nodeB.value = s.map;
        }
        this.drift.value.set(this.drift.value.y, 0);
        this.fade.value = 0;
        this.clock = 0;
        this.at++;
        this.busy = false;
        this.slide(this.at % n).catch(() => {});
      })
      .catch(() => {
        this.at++;
        this.busy = false;
        this.clock = 0;
      });
  }

  private average(source: CanvasImageSource, to: THREE.Vector3) {
    const { small } = this;
    small.drawImage(source, 0, 0, 16, 9);
    const d = small.getImageData(0, 0, 16, 9).data;
    to.set(0, 0, 0);
    for (let i = 0; i < d.length; i += 4) {
      to.x += LINEAR[d[i]];
      to.y += LINEAR[d[i + 1]];
      to.z += LINEAR[d[i + 2]];
    }
    return to.multiplyScalar(4 / d.length);
  }

  /** Call every frame while it is on. True when the light in the room has to follow. */
  tick(dt: number, distance: number) {
    const v = this.video;
    v.volume = THREE.MathUtils.clamp(0.55 * (2.2 / Math.max(distance, 2.2)) ** 1.4, 0, 1);
    if (this.playing.value) {
      if ((this.wait -= dt) > 0 || v.readyState < 2) return false;
      this.wait = 1 / 20;
      this.average(v, this.goal);
    } else {
      this.clock += dt;
      const d = this.drift.value;
      d.x = Math.min(1.4, d.x + dt / (HOLD + FADE));
      d.y = Math.min(1.4, d.y + dt / (HOLD + FADE));
      if (this.clock > HOLD + FADE) this.next();
      const k = Math.min(1, this.clock / FADE);
      this.fade.value = k * k * (3 - 2 * k);
      if ((this.wait -= dt) > 0) return false;
      this.wait = 1 / 20;
      this.goal.copy(this.a.color).lerp(this.b.color, this.fade.value);
    }
    const before = this.color.clone();
    this.color.lerp(this.goal, 0.35);
    return this.color.distanceTo(before) > 0.0004;
  }
}
