// Videos on the TV, in YouTube's own player. Every time the TV is turned on, it picks one of the channels of its room and one of the videos that channel
// posted within the last year. The player lies behind the 3D picture, which has a hole
// exactly where the screen can be seen, so pillows and lamps pass in front of it. Shine on the glass is drawn over it.
// YouTube is contacted only once a visitor turns the TV on. If the player does not start, our own animation plays instead.
import * as THREE from 'three/webgpu';
import { listing, longOnes, merge, recent, ROOMS, type Listing } from '../../server/channels';

const W = 1280;
const H = 720;
const HOST = 'https://www.youtube-nocookie.com';
const TRIES = 6; // so many videos in a row may fail before our own animation plays

/** What can be watched: the list that came with the site, and whatever newer list the service has. Asked for only once a TV is on. */
let known: Promise<Listing | null> | null = null;
const programme = () =>
  (known ??= Promise.all([
    import('../channels.json').then(m => listing(m.default)),
    fetch('./channels', { signal: AbortSignal.timeout(2500) })
      .then(r => (r.ok ? r.json() : null))
      .then(listing)
      .catch(() => null),
  ])
    .then(([a, b]) => merge(a, b))
    .catch(() => null));
const any = <T>(from: T[]) => from[Math.floor(Math.random() * from.length)];

export class Stream {
  /** The player has a picture. */
  playing = false;
  failed = false;
  /** The part of the view the screen takes up, from 0 to 1: left, top, right, bottom. */
  readonly box = new THREE.Vector4(1, 1, 0, 0);
  /** The channel that is on. */
  channel = '';
  private tries = 0;
  private turn = 0;
  private seen = new Set<string>();
  private broken = false;
  private frame: HTMLIFrameElement | null = null;
  private wait = 0;
  private told = -1;
  private quiet = false;
  private held = false;
  private open = false;
  private map = new THREE.Matrix4();
  private flat = new THREE.Matrix4();
  private corners: THREE.Vector3[];

  /** screen: the flat front of the TV. room: whose channels it has, or null for none. */
  constructor(
    private screen: THREE.Mesh,
    private room: string | null,
  ) {
    this.failed = this.broken = room === null;
    screen.geometry.computeBoundingBox();
    const b = screen.geometry.boundingBox!;
    const z = b.max.z;
    this.flat.set(
      (b.max.x - b.min.x) / W,
      0,
      0,
      b.min.x,
      0,
      -(b.max.y - b.min.y) / H,
      0,
      b.max.y,
      0,
      0,
      1,
      z,
      0,
      0,
      0,
      1,
    );
    this.corners = [0.03, 0.5, 0.97].flatMap(u =>
      [0.03, 0.5, 0.97].map(
        v => new THREE.Vector3(THREE.MathUtils.lerp(b.min.x, b.max.x, u), THREE.MathUtils.lerp(b.min.y, b.max.y, v), z),
      ),
    );
    addEventListener('message', e => {
      if (e.origin === HOST && e.source === this.frame?.contentWindow) this.hear(e.data);
    });
  }

  /** Points spread over the screen, to test whether all of it is in view. */
  get points() {
    return this.corners.map(c => c.clone().applyMatrix4(this.screen.matrixWorld));
  }

  private hear(data: unknown) {
    let m: any;
    try {
      m = JSON.parse(String(data));
    } catch {
      return;
    }
    if (m.event === 'onError') {
      this.skip(`error ${m.info}`);
      return;
    }
    const state = m.event === 'onStateChange' ? m.info : m.info?.playerState;
    if (state === 1) {
      this.playing = true;
      this.tries = 0;
    } else if (state === 0 && this.playing) void this.play(this.channel);
  }
  private send(func: string, ...args: unknown[]) {
    if (this.open) this.frame?.contentWindow?.postMessage(JSON.stringify({ event: 'command', func, args }), HOST);
  }

  /** A video of this channel, or of one the room did not just show. In the list of long videos YouTube keeps itself if ours knows nothing about a channel. */
  private async choose(channel?: string): Promise<{ id: string } | { list: string; index: number }> {
    const all = await programme();
    const of = (c: string) => recent(all?.channels[c]).map(v => v[0]);
    const room = ROOMS[this.room!] ?? ROOMS.living;
    const can = room.filter(c => !all?.channels[c] || of(c).length);
    const others = can.filter(c => c !== this.channel);
    this.channel = channel ?? any(others.length ? others : can.length ? can : room);
    const ids = of(this.channel);
    if (!ids.length) return { list: longOnes(this.channel), index: Math.floor(Math.random() * 5) };
    let fresh = ids.filter(id => !this.seen.has(id));
    if (!fresh.length) {
      for (const id of ids) this.seen.delete(id);
      fresh = ids;
    }
    const id = any(fresh);
    this.seen.add(id);
    return { id };
  }
  /** Something else in the player that is already there. */
  private async play(channel?: string) {
    const turn = ++this.turn;
    this.playing = this.held = false;
    this.wait = 0;
    const v = await this.choose(channel);
    if (turn !== this.turn || !this.frame) return;
    if ('id' in v) this.send('loadVideoById', v.id);
    else this.send('loadPlaylist', { list: v.list, listType: 'playlist', index: v.index });
  }
  /** Another channel of this room. */
  next() {
    if (this.frame) {
      this.tries = 0;
      void this.play();
    }
  }
  /** This one does not play: removed, or not allowed on other sites. */
  private skip(why: string) {
    if (++this.tries < TRIES) {
      void this.play();
      return;
    }
    console.warn('No video plays on the TV:', why);
    this.failed = true;
    this.stop();
  }

  start() {
    if (this.frame || this.failed) return;
    const turn = ++this.turn;
    this.tries = 0;
    this.wait = 0;
    const f = document.createElement('iframe');
    const q = new URLSearchParams({
      autoplay: '1',
      playsinline: '1',
      controls: '0',
      disablekb: '1',
      fs: '0',
      rel: '0',
      enablejsapi: '1',
      origin: location.origin,
    });
    f.id = 'stream';
    f.title = 'Video on the TV';
    f.width = String(W);
    f.height = String(H);
    f.allow = 'autoplay; encrypted-media';
    f.referrerPolicy = 'strict-origin-when-cross-origin';
    f.onload = () => {
      this.open = true;
      this.told = -1;
      this.quiet = false;
      f.contentWindow?.postMessage(JSON.stringify({ event: 'listening', id: 1, channel: 'widget' }), HOST);
    };
    this.frame = f;
    void this.choose().then(v => {
      if (turn !== this.turn || this.frame !== f) return;
      if ('list' in v) {
        q.set('list', v.list);
        q.set('index', String(v.index));
      }
      f.src = `${HOST}/embed/${'id' in v ? v.id : 'videoseries'}?${q}`;
      document.body.append(f);
    });
    this.told = -1;
    this.quiet = this.held = false;
  }
  /** Off. The next time it is turned on, it tries again, unless nothing ever came from YouTube. */
  off() {
    this.stop();
    this.failed = this.broken;
  }
  stop() {
    if (!this.frame) return;
    this.turn++;
    this.frame.remove();
    this.frame = null;
    this.open = false;
    this.playing = false;
    this.box.set(1, 1, 0, 0);
  }
  /** Pauses while nobody is in the room, and goes on at the same place. */
  hold(on: boolean) {
    if (on !== this.held && this.playing) {
      this.held = on;
      this.send(on ? 'pauseVideo' : 'playVideo');
    }
  }
  /** Brings the player to the front, so that a free mouse can reach it, for example to skip an advertisement. */
  front(on: boolean) {
    this.frame?.classList.toggle('front', on);
  }

  /** Keeps the player on the screen while the visitor moves. */
  tick(dt: number, camera: THREE.PerspectiveCamera, distance: number, mute: boolean) {
    const f = this.frame;
    if (!f) return;
    if (!this.playing && !this.held && (this.wait += dt) > 12) {
      if (this.open && this.tries < 2) {
        this.wait = 0;
        this.skip('it did not start');
        return;
      }
      console.warn('The video player did not start');
      this.failed = this.broken = true;
      this.stop();
      return;
    }
    const w = innerWidth;
    const h = innerHeight;
    const b = this.box.set(1, 1, 0, 0);
    camera.updateMatrixWorld();
    const e = this.map
      .set(w / 2, 0, 0, w / 2, 0, -h / 2, 0, h / 2, 0, 0, 1, 0, 0, 0, 0, 1)
      .multiply(camera.projectionMatrix)
      .multiply(camera.matrixWorldInverse)
      .multiply(this.screen.matrixWorld)
      .multiply(this.flat).elements;
    const away = [
      [0, 0],
      [W, 0],
      [0, H],
      [W, H],
    ].map(([x, y]) => e[3] * x + e[7] * y + e[15]);
    const seen = this.playing && !this.held && away.some(q => q > 0.05);
    f.style.visibility = seen ? 'visible' : 'hidden';
    if (seen) {
      f.style.transform = `matrix3d(${[e[0], e[1], 0, e[3], e[4], e[5], 0, e[7], 0, 0, 1, 0, e[12], e[13], 0, e[15]].map(v => +v.toFixed(9)).join()})`;
      if (away.some(q => q <= 0)) b.set(0, 0, 1, 1);
      else
        [
          [0, 0],
          [W, 0],
          [0, H],
          [W, H],
        ].forEach(([x, y], i) => {
          const u = (e[0] * x + e[4] * y + e[12]) / away[i] / w;
          const v = (e[1] * x + e[5] * y + e[13]) / away[i] / h;
          b.set(Math.min(b.x, u), Math.min(b.y, v), Math.max(b.z, u), Math.max(b.w, v));
        });
      b.x -= 0.002;
      b.y -= 0.002;
      b.z += 0.002;
      b.w += 0.002;
    }
    const loud = Math.round(55 * (2.2 / Math.max(distance, 2.2)) ** 1.4);
    if (loud !== this.told) {
      this.told = loud;
      this.send('setVolume', loud);
    }
    if (mute !== this.quiet) {
      this.quiet = mute;
      this.send(mute ? 'mute' : 'unMute');
    }
  }
}
