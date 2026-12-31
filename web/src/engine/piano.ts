// The piano in the living room. Whoever sits down at it can turn the pages of the book on it and play what is in there: the keys, the hands, and the sound all come from the same
// list of notes (media/piano/make.py). Everything in here is loaded only once somebody sits there, so it costs nothing before.
import * as THREE from 'three/webgpu';
import data from '../piano/songs.json';
import notesUrl from '../piano/notes.bin?url';
import type { Around } from './around';
import { NEAR_LAYER } from './camera-layers';
import { toThree } from './coords';
import type { Materials, Room } from './materials';
import { Pianist, down, type Press, type Way } from './pianist';
import { BACK, blackNear, DIP, FRONT, KEY, PITCH, TOP, whiteAt } from './piano-keys';
import type { Sounds } from './sound';
import { moved } from './still';
import type { Usable } from './world';

const PAGES = import.meta.glob<string>('../piano/pages/*.webp', { query: '?url', import: 'default', eager: true });
interface Note extends Press {
  off: number;
  loud: number;
  midi: number;
  side: number;
}
interface Song {
  title: string;
  by: string;
  pages: number;
  length: number;
  turn?: number;
  notes: Note[];
  by_hand: Note[][];
  ways: Way[];
}
const SONGS: Song[] = (data.songs as any[]).map(s => {
  const notes: Note[] = [];
  for (let i = 0; i < s.notes.length; i += 6) {
    const [t, up, off, midi, loud, who] = s.notes.slice(i, i + 6);
    notes.push({
      t: t / 1000,
      up: (t + up) / 1000,
      off: (t + off) / 1000,
      midi,
      loud: loud / 100,
      side: who >> 3,
      finger: who & 7,
      key: KEY.get(midi)!,
    });
  }
  return {
    title: s.title,
    by: s.by,
    pages: s.pages,
    length: s.length,
    turn: s.turn,
    notes,
    by_hand: [0, 1].map(side => notes.filter(n => n.side === side)),
    ways: s.hands.map((w: number[][]) => w.map(([t, x, b]) => [t / 1000, x / 1e4, b / 100])),
  };
});
const FILES = (data.songs as any[]).map(s =>
  Array.from({ length: s.pages }, (_, k) => PAGES[`../piano/pages/${s.id}-${k + 1}.webp`]),
);
const LEAD = 1.5;
const AHEAD = 0.3;
const SAY = 5; // seconds from the start to the first note, how early notes are handed to the sound card, and how often others hear where the music is
const soft = (x: number) => {
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
};

// ------------------------------------------------ the sound

/** Plays recorded notes, softer ones duller, in a room with a little echo. */
class Strings {
  private buffers: { midi: number; buffer: AudioBuffer }[] = [];
  private into: GainNode;
  private at: PannerNode;
  private going = new Set<AudioBufferSourceNode>();
  private hush: GainNode;
  constructor(
    readonly ctx: AudioContext,
    out: AudioNode,
    p: THREE.Vector3,
  ) {
    this.into = ctx.createGain();
    this.into.gain.value = 2.1;
    this.hush = ctx.createGain();
    this.hush.connect(this.into);
    this.at = ctx.createPanner();
    const a = this.at;
    a.panningModel = 'equalpower';
    a.distanceModel = 'inverse';
    a.refDistance = 1.3;
    a.rolloffFactor = 1.1;
    a.positionX.value = p.x;
    a.positionY.value = p.y;
    a.positionZ.value = p.z;
    const n = Math.floor(ctx.sampleRate * 1.7);
    const echo = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = echo.getChannelData(c);
      let y = 0;
      for (let i = 0; i < n; i++) {
        const t = i / ctx.sampleRate;
        y += (Math.random() * 2 - 1 - y) * (0.32 - 0.14 * t);
        d[i] = t < 0.011 ? 0 : y * Math.exp(-t / 0.3);
      }
    }
    const room = ctx.createConvolver();
    const wet = ctx.createGain();
    room.buffer = echo;
    wet.gain.value = 0.22;
    this.into.connect(a).connect(out);
    a.connect(room).connect(wet).connect(out);
  }
  async load() {
    const r = await fetch(notesUrl);
    if (!r.ok) throw new Error(`${r.status}`);
    const all = await r.arrayBuffer();
    this.buffers = await Promise.all(
      (data.recorded as number[][]).map(async ([midi, from, size]) => ({
        midi,
        buffer: trim(this.ctx, await this.ctx.decodeAudioData(all.slice(from, from + size))),
      })),
    );
  }
  get ready() {
    return this.buffers.length > 0;
  }
  /** when, off: in the time of the sound card. */
  strike(n: Note, when: number, off: number) {
    if (!this.ready) return;
    const { ctx } = this;
    const b = this.buffers.reduce((a, q) => (Math.abs(q.midi - n.midi) < Math.abs(a.midi - n.midi) ? q : a));
    const source = ctx.createBufferSource();
    const dull = ctx.createBiquadFilter();
    const gain = ctx.createGain();
    const late = Math.max(0, ctx.currentTime - when);
    source.buffer = b.buffer;
    source.playbackRate.value = 2 ** ((n.midi - b.midi) / 12);
    dull.type = 'lowpass';
    dull.Q.value = 0.3;
    dull.frequency.value = Math.min(12000, 500 + 5200 * n.loud ** 1.2 + 2.2 * 440 * 2 ** ((n.midi - 69) / 12));
    const v = 0.95 * n.loud ** 1.55;
    gain.gain.setValueAtTime(v, Math.max(when, ctx.currentTime));
    gain.gain.setTargetAtTime(0, Math.max(off, when + 0.05), n.midi > 88 ? 0.7 : 0.085);
    source.connect(dull).connect(gain).connect(this.hush);
    source.start(Math.max(when, ctx.currentTime), late * source.playbackRate.value);
    source.stop(off + (n.midi > 88 ? 3 : 0.7));
    this.going.add(source);
    source.onended = () => {
      this.going.delete(source);
      gain.disconnect();
    };
  }
  /** The dampers fall on all strings. */
  stop() {
    const t = this.ctx.currentTime;
    this.hush.gain.setTargetAtTime(0, t, 0.09);
    for (const s of this.going) s.stop(t + 0.8);
    this.hush = this.ctx.createGain();
    this.hush.connect(this.into);
  } // the next piece gets its own
}
/** The packing puts a moment of silence in front. */
function trim(ctx: AudioContext, b: AudioBuffer) {
  const d = b.getChannelData(0);
  let i = 0;
  while (i < d.length && Math.abs(d[i]) < 0.004) i++;
  i = Math.max(0, i - 32);
  if (!i) return b;
  const out = ctx.createBuffer(1, d.length - i, b.sampleRate);
  out.copyToChannel(d.slice(i), 0);
  return out;
}

// ------------------------------------------------ the keys

/** The keys are part of the joined shapes of the room. Their points are looked up once and then moved where they are. */
class Keys {
  private of = new Map<
    number,
    {
      mesh: THREE.Mesh;
      at: THREE.BufferAttribute;
      ids: Uint32Array;
      rest: Float32Array;
      share: Float32Array;
      runs: [number, number][];
    }[]
  >();
  private now = new Map<number, number>();
  private up = new THREE.Vector3();
  constructor(meshes: THREE.Mesh[], stage: THREE.Object3D) {
    const back = stage.matrixWorld.clone().invert();
    const m = new THREE.Matrix4();
    const p = new THREE.Vector3();
    const pivot = BACK + 0.12;
    const reach = pivot - FRONT;
    for (const mesh of meshes) {
      const id = (mesh.material as THREE.Material).userData.id ?? (mesh.material as THREE.Material).name;
      const white = id === 'plastic-ivory-gloss';
      if (!white && id !== 'plastic-black-satin') continue;
      const at = mesh.geometry.getAttribute('position') as THREE.BufferAttribute;
      if ((at as any).isInterleavedBufferAttribute || !(at.array instanceof Float32Array)) {
        console.warn('The keys of the piano cannot move');
        continue;
      }
      m.multiplyMatrices(back, mesh.matrixWorld);
      this.up.set(0, 1, 0).transformDirection(m.clone().invert());
      const found = new Map<number, number[]>();
      for (let i = 0; i < at.count; i++) {
        p.fromBufferAttribute(at, i).applyMatrix4(m);
        const x = p.x;
        const y = -p.z;
        const z = p.y;
        if (Math.abs(x) > 26 * PITCH || y < FRONT - 0.002 || y > BACK + 0.002 || z < TOP - 0.03 || z > TOP + 0.014)
          continue;
        const k = white ? whiteAt(x) : blackNear(x);
        if (!k || (!white && Math.abs(k.x - x) > 0.0072)) continue;
        const l = found.get(k.midi);
        if (l) l.push(i);
        else found.set(k.midi, [i]);
      }
      for (const [midi, ids] of found) {
        const rest = new Float32Array(ids.length * 3);
        const share = new Float32Array(ids.length);
        const runs: [number, number][] = [];
        ids.forEach((v, i) => {
          p.fromBufferAttribute(at, v);
          rest.set([p.x, p.y, p.z], i * 3);
          share[i] = (DIP * (pivot + p.applyMatrix4(m).z)) / reach;
          const r = runs.at(-1);
          if (r && v - r[1] < 40) r[1] = v;
          else runs.push([v, v]);
        });
        this.of.set(midi, [...(this.of.get(midi) ?? []), { mesh, at, ids: Uint32Array.from(ids), rest, share, runs }]);
      }
    }
  }
  get found() {
    return [...this.of].map(([midi, l]) => [
      midi,
      l.reduce((s, q) => s + q.ids.length, 0),
      l.reduce((s, q) => s + q.runs.length, 0),
    ]);
  }
  depth(midi: number) {
    return this.now.get(midi) ?? 0;
  }
  /** Brings every key where it belongs. Only those that moved cost anything. */
  set(goal: Map<number, number>) {
    for (const midi of new Set([...this.now.keys(), ...goal.keys()])) {
      const d = Math.round((goal.get(midi) ?? 0) * 200) / 200;
      if (d === (this.now.get(midi) ?? 0)) continue;
      if (d) this.now.set(midi, d);
      else this.now.delete(midi);
      for (const { mesh, at, ids, rest, share, runs } of this.of.get(midi) ?? []) {
        const a = at.array as Float32Array;
        const { x, y, z } = this.up;
        for (let i = 0; i < ids.length; i++) {
          const s = -share[i] * d;
          const o = ids[i] * 3;
          a[o] = rest[i * 3] + x * s;
          a[o + 1] = rest[i * 3 + 1] + y * s;
          a[o + 2] = rest[i * 3 + 2] + z * s;
        }
        for (const [from, to] of runs) at.addUpdateRange(from * 3, (to - from + 1) * 3);
        at.needsUpdate = true;
        moved(mesh);
      }
    }
  }
}

// ------------------------------------------------ the book

const W = 0.2265;
const H = 0.3;
const GAP = 0.0032;
const LEAN = (11.5 * Math.PI) / 180;
const ACROSS = 18;
const UP = 3; // from assets/sheet-music-open/build.py
/** How far the open page stands off the back cover. */
const swell = (s: number, t: number, z: number) =>
  (s < 0 ? 0.0085 : 0.011) * (1 - 0.42 * Math.exp(-t * 9)) +
  0.0035 * Math.sin(Math.PI * Math.min(1, t * 1.25)) * (0.8 + 0.2 * z) +
  0.0045 * t ** 5 * (s > 0 ? z ** 2 : 0.5 * z + 0.3 * (1 - z));
/** The book was leaned back and then put in the middle. */
const [SY, SZ] = (() => {
  const c = Math.cos(LEAN);
  const s = Math.sin(LEAN);
  const ys: number[] = [];
  const zs: number[] = [];
  const put = (y: number, z: number) => {
    ys.push(y * c + z * s);
    zs.push(z * c - y * s);
  };
  for (const side of [-1, 1])
    for (let i = 0; i <= 14; i++)
      for (let k = 0; k <= 3; k++) {
        put(-swell(side, i / 14, k / 3), (k / 3) * H);
        put(-0.0022, (k / 3) * H);
      }
  for (const y of [0, -0.002]) for (const z of [-0.0012, H + 0.0015]) put(y, z);
  for (let k = 0; k < 6; k++) {
    const a = ((-35 + 50 * k) * Math.PI) / 180;
    for (const z of [0.01, H - 0.01]) put(-0.0062 - 0.0074 * Math.sin(a), z);
  }
  return [-(Math.min(...ys) + Math.max(...ys)) / 2, -Math.min(...zs)];
})();

/** What is on a page: a picture, and which part of its width. */
interface Print {
  map: THREE.Texture;
  from: number;
  to: number;
}
class Page {
  readonly mesh: THREE.Mesh;
  print!: Print;
  private at: THREE.BufferAttribute;
  private uv: THREE.BufferAttribute;
  /** side: -1 for a page that is read on the left, 1 for one on the right. */
  constructor(
    readonly side: number,
    print: Print,
  ) {
    const g = new THREE.BufferGeometry();
    const n = (ACROSS + 1) * (UP + 1);
    const ix: number[] = [];
    this.at = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
    this.uv = new THREE.BufferAttribute(new Float32Array(n * 2), 2);
    g.setAttribute('position', this.at);
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    g.setAttribute('uv', this.uv);
    for (let i = 0; i < ACROSS; i++)
      for (let k = 0; k < UP; k++) {
        const a = i * (UP + 1) + k;
        const b = a + UP + 1;
        ix.push(...(side > 0 ? [a, b, b + 1, a, b + 1, a + 1] : [a, b + 1, b, a, a + 1, b + 1]));
      }
    g.setIndex(ix);
    this.mesh = new THREE.Mesh(g);
    this.mesh.frustumCulled = false;
    this.show(print);
    this.lie(side > 0 ? 0 : 1, 0.0006);
  }
  show(p: Print) {
    this.print = p;
    for (let i = 0; i <= ACROSS; i++)
      for (let k = 0; k <= UP; k++) {
        const t = i / ACROSS;
        const u = this.side > 0 ? t : 1 - t;
        this.uv.setXY(i * (UP + 1) + k, p.from + (p.to - p.from) * u, 1 - k / UP);
      }
    this.uv.needsUpdate = true;
  }
  /** turn: 0 on the right, 1 on the left, and on its way in between. off: how far in front of what lies below. */
  lie(turn: number, off: number) {
    const c = Math.cos(LEAN);
    const s = Math.sin(LEAN);
    const mid = Math.sin(Math.PI * turn);
    for (let k = 0; k <= UP; k++) {
      const z = k / UP;
      for (let i = 0; i <= ACROSS; i++) {
        const t = i / ACROSS;
        const r = GAP + (W - GAP) * t;
        const a = Math.PI * turn + mid * (0.75 * t - 0.28 * (1 - t)) * (turn < 0.5 ? -1 : -0.55) * (0.9 + 0.2 * z);
        const base = swell(1, t, z) * (1 - turn) + swell(-1, t, z) * turn;
        const x = r * Math.cos(a);
        const out = base + off + r * Math.max(0, Math.sin(a));
        this.at.setXYZ(i * (UP + 1) + k, x, z * H * c + out * s + SZ, -(-out * c + z * H * s + SY));
      }
    }
    this.at.needsUpdate = true;
    this.mesh.geometry.computeVertexNormals();
    this.mesh.geometry.getAttribute('normal').needsUpdate = true;
  }
}

/** What the piano needs from the house. */
export interface House {
  scene: THREE.Object3D;
  meshes: THREE.Mesh[];
  placed: Record<string, number[]>;
  materials: Materials;
  sounds: Sounds;
  room: Room;
  light: Around;
  calm: boolean;
}
const place = (o: THREE.Object3D, [x, y, z, turn]: number[]) => {
  o.position.copy(toThree([x, y, z]));
  o.rotation.y = THREE.MathUtils.degToRad(turn);
  o.updateMatrixWorld(true);
};

export class Piano {
  /** This visitor sits at it. Somebody does. */
  mine = false;
  taken = false;
  /** Which song the book is open at. */
  song = 0;
  playing = false;
  time = 0;
  /** Where the player should look, until the visitor looks somewhere else. */
  gaze: number | null = null;
  readonly stage = new THREE.Group();
  private book = new THREE.Group();
  private keys: Keys;
  private pianist!: Pianist;
  private strings: Strings | null = null;
  private from = [0, 0];
  private next = 0;
  private t0 = 0;
  private there = 0;
  private since = 0;
  private told = '';
  private shows = 0;
  private left!: Page;
  private right!: Page;
  private front!: Page;
  private rear!: Page;
  private flip = 1;
  private after: { left: Print; right: Print } | null = null;
  private sheets = new Map<string, Promise<THREE.Texture>>();
  private spread = 0;
  private turning = 0;
  private known = false;
  private lit: THREE.Vector3;
  private seen = 0;

  private constructor(private house: House) {
    place(this.stage, house.placed['piano-upright']);
    this.keys = new Keys(house.meshes, this.stage);
    place(this.book, house.placed['sheet-music']);
    this.book.visible = false;
    house.scene.add(this.stage, this.book);
    this.lit = this.stage.localToWorld(new THREE.Vector3(0, TOP + 0.12, -FRONT + 0.1));
  }
  static async open(house: House) {
    const p = new Piano(house);
    const { materials, light, room } = house;
    const old = (house.meshes.find(m => (m.material as THREE.Material).userData.id === 'paper-sheet-music')?.material ??
      null) as THREE.Material | null;
    const printed = old?.userData.lent?.['map.color']?.() as THREE.Texture | undefined;
    p.pianist = await Pianist.make(id => materials.get(id, { atlas: null, room: light }));
    for (const m of p.pianist.meshes) if (!m.geometry.userData.sleeve) m.layers.set(NEAR_LAYER);
    p.stage.add(p.pianist.root);
    const first = { map: await p.sheet(0, 0), from: 0, to: 1 };
    const was = (half: number): Print => (printed ? { map: printed, from: half * 0.5, to: half * 0.5 + 0.5 } : first);
    p.left = new Page(-1, was(0));
    p.right = new Page(1, was(1));
    p.front = new Page(1, was(1));
    p.rear = new Page(-1, first);
    const all = [p.left, p.right, p.front, p.rear];
    await Promise.all(
      all.map(async (q, i) => {
        q.mesh.material = await materials.get('paper-sheet-music', {
          atlas: null,
          room,
          sheet: { id: `piano-${i}`, now: () => q.print.map },
        });
        q.mesh.name = `sheet-${i}`;
        q.mesh.layers.set(NEAR_LAYER);
        p.book.add(q.mesh);
      }),
    );
    p.front.mesh.visible = p.rear.mesh.visible = false;
    return p;
  }
  /** The piece in the book, in words. */
  private name(i: number) {
    const s = SONGS[i];
    return s.by ? `${s.title} by ${s.by}` : s.title;
  }
  get count() {
    return SONGS.length;
  }

  // ------------------------------------------------ what the player can do

  /** What pressing "use" does while sitting at the keys. */
  get action(): Usable {
    const next = (this.song + 1) % SONGS.length;
    const also = () => ({ label: `Turn to ${SONGS[next].title}`, use: () => this.choose(next) });
    return this.playing
      ? {
          label: () => 'Stop playing',
          use: () => this.stop(),
          silent: () => this.time > 5 && this.time < SONGS[this.song].length,
        }
      : { label: () => `Play ${this.name(this.song)}`, use: () => this.play(), also };
  }
  private choose(i: number) {
    this.song = i;
    this.look(0);
    this.gaze = -0.42;
  }
  play(at = -LEAD) {
    if (this.playing) return;
    const s = SONGS[this.song];
    this.playing = true;
    this.time = at;
    this.since = SAY;
    if (at < 0) this.look(0);
    const now = (n: Note) => n.up < at - 0.2;
    const first = (l: Note[]) => {
      const i = l.findIndex(n => !now(n));
      return i < 0 ? l.length : i;
    };
    this.from = s.by_hand.map(first);
    this.next = s.notes.findIndex(n => n.t >= at - 0.05);
    if (this.next < 0) this.next = s.notes.length;
    if (this.mine) this.gaze = -0.78;
    void this.tune();
    this.t0 = this.strings ? this.strings.ctx.currentTime - at : 0;
  }
  stop() {
    if (!this.playing) return;
    this.playing = false;
    this.strings?.stop();
    this.keys.set(new Map());
    if (this.mine) this.gaze = -0.42;
  }

  /** The player gets up: stops, and takes the hands off the keys. Returns whether they are still in view. */
  lift() {
    if (this.playing) this.stop();
    this.gaze = null;
    this.hurry = this.there > 0;
    return this.hurry;
  }
  private hurry = false;

  /** Gets the sound ready. Browsers allow it only after the visitor pressed something, and that has happened when somebody sits. */
  async tune() {
    if (this.strings) return;
    const m = this.house.sounds.music;
    if (!m) return;
    const s = (this.strings = new Strings(m.ctx, m.out, this.stage.localToWorld(new THREE.Vector3(0, 0.9, 0))));
    this.t0 = m.ctx.currentTime - this.time;
    try {
      await s.load();
    } catch (e) {
      console.warn('The piano has no sound:', (e as Error).message);
      this.strings = null;
    }
  }

  // ------------------------------------------------ the pages

  private sheet(song: number, page: number) {
    const url = FILES[song][page];
    let t = this.sheets.get(url);
    if (!t)
      this.sheets.set(
        url,
        (t = fetch(url)
          .then(r => {
            if (!r.ok) throw new Error(`${r.status}`);
            return r.blob();
          })
          .then(b => createImageBitmap(b))
          .then(b => {
            const m = new THREE.Texture(b);
            m.colorSpace = THREE.SRGBColorSpace;
            m.flipY = false;
            m.anisotropy = 8;
            m.generateMipmaps = true;
            m.minFilter = THREE.LinearMipmapLinearFilter;
            m.needsUpdate = true;
            return m;
          })
          .catch(e => {
            this.sheets.delete(url);
            throw e;
          })),
      );
    return t;
  }
  /** Turns the leaf to these two pages of the song. */
  private look(spread: number) {
    const key = this.song * 10 + spread;
    if (key === this.shows && this.known) return;
    this.shows = key;
    this.known = true;
    this.spread = spread;
    const turn = ++this.turning;
    const { song } = this;
    Promise.all([0, 1].map(k => this.sheet(song, spread * 2 + k)))
      .then(([a, b]) => {
        if (turn !== this.turning) return;
        this.land();
        this.book.visible = true;
        const left = { map: a, from: 0, to: 1 };
        const right = { map: b, from: 0, to: 1 };
        if (this.house.calm) {
          this.left.show(left);
          this.right.show(right);
          return;
        }
        this.front.show(this.right.print);
        this.rear.show(left);
        this.right.show(right);
        this.after = { left, right };
        this.flip = 0;
        this.front.lie(0, 0.0009);
        this.rear.lie(0, 0.0008);
        this.front.mesh.visible = this.rear.mesh.visible = true;
      })
      .catch(e => console.warn('A page of music did not load:', (e as Error).message));
    if (this.mine) void this.sheet((song + 1) % SONGS.length, 0).catch(() => {}); // the next one is there when it is asked for
  }
  private land() {
    if (this.after) this.left.show(this.after.left);
    this.after = null;
    this.flip = 1;
    this.front.mesh.visible = this.rear.mesh.visible = false;
  }

  // ------------------------------------------------ the others in the house

  /** What the others have to know, or null if nothing is new: which song, whether it plays, and how far it is. */
  news(): number[] | null {
    const key = `${this.song},${this.playing}`;
    if (key === this.told && !(this.playing && this.since >= SAY)) return null;
    this.told = key;
    this.since = 0;
    return [this.song, this.playing ? 1 : 0, Math.round(this.time * 100) / 100];
  }
  /** Somebody else sits here and does this. */
  hear([song, on, time]: number[]) {
    if (this.mine || !(song in SONGS)) return;
    if (this.playing && (!on || song !== this.song)) this.stop();
    this.song = song;
    const s = SONGS[song];
    const late = s.turn !== undefined && time > s.turn;
    this.look(late ? 1 : 0);
    if (!on || time > s.length) return;
    if (!this.playing) this.play(time);
    else if (Math.abs(this.time - time) > 0.7) {
      this.stop();
      this.play(time);
    }
  }

  // ------------------------------------------------ every frame

  /** Where a wrist is in the house while somebody plays. */
  wrists(): THREE.Vector3[] | null {
    return this.playing || this.there > 0.4
      ? [0, 1].map(i => {
          const v = this.pianist.wrist(i, new THREE.Vector3());
          return this.stage.localToWorld(new THREE.Vector3(v.x, v.z, -v.y));
        })
      : null;
  }
  /** eye: the visitor. Returns whether anything moved. */
  tick(dt: number, eye: THREE.Vector3) {
    const s = SONGS[this.song];
    const { calm } = this.house;
    this.since += dt;
    if (this.playing && !this.taken) this.stop();
    if (this.mine && !this.known) {
      this.look(0);
      this.gaze = -0.42;
      void this.tune();
    }
    if (!this.mine) this.gaze = null;
    this.book.visible = this.known && eye.distanceTo(this.book.position) < 12 && !!this.left.print;
    if (this.flip < 1) {
      this.flip = Math.min(1, this.flip + dt / 0.85);
      const k = soft(this.flip);
      this.front.lie(k, 0.0009);
      this.rear.lie(k, 0.0008);
      if (this.flip === 1) this.land();
    }
    const goal = this.playing && this.mine && this.time < s.length ? 1 : 0;
    if (goal || !this.there) this.hurry = false;
    if (this.there !== goal)
      this.there = Math.min(
        1,
        Math.max(0, this.there + (Math.sign(goal - this.there) * dt) / (calm ? 0.05 : this.hurry ? 0.35 : 0.95)),
      );
    if (this.there > 0) this.house.light.follow(this.house.room, this.lit, this.there < 0.1 ? Infinity : dt);
    if (!this.playing) {
      if (this.there > 0 || this.pianist.root.visible)
        this.pianist.play(dt, this.time, s.ways, s.by_hand, this.from, soft(this.there), calm);
      return;
    }

    // The sound card keeps the time. After a break, such as another tab, the music goes on where it was.
    const { strings } = this;
    this.time += dt;
    if (strings && strings.ctx.state === 'running') {
      const real = strings.ctx.currentTime - this.t0;
      if (Math.abs(real - this.time) > 0.5) this.t0 += real - this.time;
      else this.time += (real - this.time) * Math.min(1, dt * 6);
    }
    while (this.next < s.notes.length && s.notes[this.next].t < this.time + AHEAD) {
      const n = s.notes[this.next++];
      if (strings?.ctx.state === 'running') strings.strike(n, this.t0 + n.t, this.t0 + n.off);
    }
    const seen = (this.seen = this.time - (strings ? (strings.ctx as any).outputLatency || 0 : 0));
    const keys = new Map<number, number>();
    this.from = this.from.map((i, h) => {
      const l = s.by_hand[h];
      while (i < l.length && l[i].up < seen - 3) i++;
      return i;
    });
    s.by_hand.forEach((l, h) => {
      for (let i = this.from[h]; i < l.length && l[i].t < seen + 0.1; i++) {
        const d = down(l[i], seen);
        if (d > 0) keys.set(l[i].midi, Math.max(d, keys.get(l[i].midi) ?? 0));
      }
    });
    this.keys.set(keys);
    if (s.turn !== undefined && this.time > s.turn && this.spread === 0) this.look(1);
    if (this.mine || this.there > 0) this.pianist.play(dt, seen, s.ways, s.by_hand, this.from, soft(this.there), calm);
    else this.follow(seen);
    if (this.time > s.length + 0.6) this.stop();
  }
  /** Somebody else plays: their own hands are at the keys, so only the wrists are needed. */
  private follow(t: number) {
    this.pianist.glance(t, SONGS[this.song].ways);
  }
  /** For tests. */
  get state() {
    const s = SONGS[this.song];
    return {
      song: this.song,
      playing: this.playing,
      time: this.time,
      title: s.title,
      length: s.length,
      there: this.there,
      keys: this.keys.found,
      sound: !!this.strings?.ready,
      flip: this.flip,
      spread: this.spread,
    };
  }
  check() {
    const s = SONGS[this.song];
    const t = this.seen;
    return {
      misses: this.pianist.misses(t, s.by_hand),
      down: s.notes.filter(n => t > n.t + 0.03 && t < n.up - 0.03).map(n => this.keys.depth(n.midi)),
      due: s.notes.filter(n => t > n.t + 0.03 && t < n.up - 0.03).length,
    };
  }
}
