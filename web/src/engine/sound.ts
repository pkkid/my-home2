// Every sound that is not the TV or the piano. Many are made from numbers (noises.ts), some are recordings (sounds/README.md). Nothing is made or loaded in a frame:
// a helper makes them, and the recordings come once the visitor walks.
import * as THREE from 'three/webgpu';
import clips from '../sounds/clips.json';
import around from '../sounds/around.mp3';
import flush from '../sounds/flush.mp3';
import steps from '../sounds/steps.mp3';
import { level, make, type Made } from './noises';

export type Floor = keyof typeof clips.steps.spots;
type Clip = Floor | keyof typeof clips.around.spots;
export type SoundName = Made | Clip | 'flush';
/** How loud. Sounds made from numbers: their highest point. Clips: how loud they are for an ear, so the numbers are lower. */
const LOUD: Record<SoundName, number> = {
  faucet: 0.16,
  tub: 0.3,
  shower: 0.26,
  flush: 0.5,
  click: 0.22,
  crack: 0.5,
  fizz: 0.12,
  sip: 0.25,
  clink: 0.25,
  plink: 0.2,
  clatter: 0.4,
  thud: 0.4,
  whirr: 0.07,
  engine: 0.3,
  starter: 0.32,
  blades: 0.13,
  vacuum: 0.15,
  jet: 0.17,
  pump: 0.12,
  swish: 0.12,
  ice: 0.3,
  pour: 0.2,
  bite: 0.24,
  ignite: 0.4,
  gas: 0.07,
  crackle: 0.3,
  sizzle: 0.2,
  opener: 0.3,
  hum: 0.05,
  cheer: 0.5,
  fanfare: 0.34,
  hooray: 0.3,
  stepper: 0.05,
  whistle: 0.2,
  rung: 0.13,
  rattle: 0.28,
  car: 0.16,
  truck: 0.34,
  hydraulic: 0.13,
  airbrake: 0.26,
  chime: 0.36,
  shake: 0.16,
  cereal: 0.2,
  breaker: 0.4,
  burner: 0.07,
  ratchet: 0.16,
  brushing: 0.13,
  washing: 0.09,
  drying: 0.08,
  ready: 0.16,
  chalk: 0.07,
  creak: 0.2,
  hook: 0.05,
  rush: 0.09,
  lift: 0.3,
  burst: 0.75,
  crackling: 0.3,
  stamp: 0.5,
  pen: 0.1,
  microwave: 0.07,
  warmth: 0.025,
  fan: 0.055,
  pop: 0.3,
  coins: 0.2,
  squeak: 0.14,
  growl: 0.2,
  cough: 0.2,
  yawn: 0.13,
  pant: 0.1,
  buzz: 0.03,
  tinkle: 0.12,
  toot: 0.13,
  leaf: 0.12,
  // Steps, as heard from the feet. The hard floors ring, so they are held back a little.
  wood: 0.03,
  tile: 0.026,
  concrete: 0.026,
  rug: 0.01,
  stairs: 0.034,
  grass: 0.024,
  gravel: 0.032,
  paver: 0.026,
  asphalt: 0.022,
  deck: 0.034,
  hollow: 0.018,
  roof: 0.028,
  unlatch: 0.017,
  latch: 0.032,
  scrape: 0.024,
  roll: 0.011,
  glide: 0.022,
  filter: 0.011,
  fridge: 0.012,
  rings: 0.026,
  drape: 0.02,
  shade: 0.018,
  'blind-up': 0.026,
  'blind-down': 0.026,
  'fridge-open': 0.022,
  'fridge-shut': 0.03,
  'hatch-open': 0.024,
  'hatch-shut': 0.034,
  slider: 0.02,
  lid: 0.026,
  'umbrella-open': 0.03,
  'umbrella-shut': 0.026,
  squirt: 0.016,
  lather: 0.014,
  breeze: 0.022,
  crickets: 0.0035,
  cricket: 0.008,
  robin: 0.013,
  cardinal: 0.012,
  sparrow: 0.011,
  whitethroat: 0.011,
  chickadee: 0.01,
  jay: 0.012,
  dove: 0.012,
};
/** How a sound gets quieter with distance: up to where it stays the same, and how fast it falls from there. */
const FAR: Partial<Record<SoundName, [number, number]>> = {
  engine: [4, 1],
  blades: [3, 1.2],
  vacuum: [1.4, 1.2],
  jet: [1.6, 1.1],
  pump: [1.2, 1.4],
  starter: [4, 1],
  car: [5, 1.1],
  truck: [6, 1],
  hydraulic: [4, 1.1],
  airbrake: [4, 1],
  hook: [1.5, 1.2],
  chime: [3, 0.7],
  filter: [0.5, 2.2],
  buzz: [0.5, 1.8],
  fridge: [0.6, 2.2],
  cricket: [3, 1],
  lift: [18, 1],
  burst: [34, 0.9],
  crackling: [26, 1],
  ...Object.fromEntries(
    ['robin', 'cardinal', 'sparrow', 'whitethroat', 'chickadee', 'jay', 'dove'].map(b => [b, [9, 0.8]]),
  ),
};
/** What sounds outdoors. Walls muffle it, and an open door lets it in. deep: how much of it gets through walls anyway. */
const OUT: Partial<Record<SoundName, number>> = {
  engine: 0.35,
  blades: 0.1,
  jet: 0.12,
  starter: 0.3,
  car: 0.2,
  truck: 0.35,
  hydraulic: 0.15,
  airbrake: 0.15,
  hum: 0,
  hook: 0,
  lift: 0.2,
  burst: 0.55,
  crackling: 0.15,
};
const FILES = { steps, around, flush };
const VOICES = 16;

/** Where a clip lies in its recording, and how much louder it has to be played to be as loud as LOUD says. */
const SPOTS = new Map<string, { file: 'steps' | 'around'; level: number; spots: number[][] }>();
for (const file of ['steps', 'around'] as const)
  for (const [n, spots] of Object.entries(clips[file].spots)) SPOTS.set(n, { file, level: clips[file].level, spots });

/** What is left of a sound behind walls and doors: how loud, and how clear, from 0 to 1. */
export interface Veil {
  loud: number;
  clear: number;
}
const OPEN: Veil = { loud: 1, clear: 1 };
const tone = (clear: number) => 350 * 57 ** THREE.MathUtils.clamp(clear, 0, 1);
interface Playing {
  name: SoundName;
  source: AudioBufferSourceNode;
  gain: GainNode;
  at: PannerNode | null;
  loud: number;
  veil?: { gain: GainNode; tone: BiquadFilterNode };
}

export class Sounds {
  private ctx: AudioContext | null = null;
  private out!: GainNode;
  private made = new Map<string, AudioBuffer>();
  private loops = new Map<string, Playing>();
  private quiet = false;
  private way = new THREE.Vector3();
  private begun = false;
  /** What plays once, and what waits for its sound to arrive. */
  private once = new Set<Playing>();
  private waits = new Map<string, () => void>();
  private last = new Map<string, number>();
  /** How much of a sound outdoors arrives where the visitor is. */
  veil: (at: THREE.Vector3) => Veil = () => OPEN;
  /** For tests: told about everything that starts. */
  told: ((name: SoundName, at: THREE.Vector3 | null, loud: number, veil: Veil) => void) | null = null;

  /** Gets the sound card ready before the walk, because that takes longer than a frame. It stays silent until the visitor pressed something. */
  open() {
    if (this.ctx) return true;
    try {
      this.ctx = new AudioContext();
      this.out = this.ctx.createGain();
      this.out.gain.value = this.quiet ? 0 : 1;
      this.out.connect(this.ctx.destination);
      return true;
    } catch (e) {
      console.warn('No sound:', (e as Error).message);
      return false;
    }
  }
  /** Browsers allow sound only after the visitor pressed something. */
  wake() {
    if (!this.open()) return;
    if (!this.begun) this.begin();
    const ctx = this.ctx!;
    if (ctx.state === 'suspended' && !document.hidden) ctx.resume().catch(() => {});
  }
  /** Makes and loads everything, beside the picture. */
  private begin() {
    this.begun = true;
    for (const [n, url] of Object.entries(FILES)) void this.fetch(n, url);
    const names = Object.keys(LOUD).filter(n => !SPOTS.has(n) && n !== 'flush') as Made[];
    const rate = this.ctx!.sampleRate;
    const alone = () => {
      const next = () => {
        const n = names.find(n => !this.made.has(n));
        if (n) {
          this.keep(n, make(n, rate));
          setTimeout(next, 200);
        }
      };
      next();
    }; // without a helper, one at a time
    if (typeof Worker === 'undefined') {
      alone();
      return;
    }
    try {
      const helper = new Worker(new URL('./sound.worker.ts', import.meta.url), { type: 'module' });
      let left = names.length;
      helper.onmessage = ({ data: { name, a } }) => {
        this.keep(name, a);
        if (!--left) helper.terminate();
      };
      helper.onerror = e => {
        console.warn('sound helper', e.message);
        helper.terminate();
        alone();
      };
      helper.postMessage({ names, rate });
    } catch {
      alone();
    }
  }
  private keep(name: string, a: Float32Array) {
    const b = this.ctx!.createBuffer(1, a.length, this.ctx!.sampleRate);
    b.copyToChannel(a as any, 0);
    this.made.set(name, b);
    this.arrived();
  }
  private arrived() {
    const all = [...this.waits.values()];
    this.waits.clear();
    for (const f of all) f();
  }
  /** For music: where its sound goes, so that muting and the volume are the same for everything. */
  get music() {
    this.wake();
    return this.ctx ? { ctx: this.ctx, out: this.out as AudioNode } : null;
  }
  /** Whether the visitor has pressed something yet, so that sound is allowed. Some browsers allow it earlier, but nothing sounds behind the first screen. */
  get awake() {
    return this.begun && this.ctx?.state === 'running';
  }
  get mute() {
    return this.quiet;
  }
  set mute(on: boolean) {
    this.quiet = on;
    if (this.ctx) this.out.gain.setTargetAtTime(on ? 0 : 1, this.ctx.currentTime, 0.03);
  }
  /** Milliseconds since a sound was last asked for. */
  since(name: SoundName) {
    return performance.now() - (this.asked.get(name) ?? -Infinity);
  }
  private asked = new Map<string, number>();
  /** How many sounds there are now. */
  get voices() {
    return this.once.size + this.loops.size;
  }
  holds(id: string) {
    return this.loops.has(id);
  }
  /** Whether a sound can be played now. */
  has(name: SoundName) {
    return this.made.has(SPOTS.get(name)?.file ?? name);
  }

  private async fetch(name: string, url: string) {
    try {
      const b = await this.ctx!.decodeAudioData(await (await fetch(url)).arrayBuffer());
      if (name === 'flush') b.copyToChannel(level(b.getChannelData(0)) as any, 0);
      this.made.set(name, b);
      this.arrived();
    } catch (e) {
      console.warn('A sound did not load:', (e as Error).message);
    }
  }
  /** at: null for what is all around. */
  private start(name: SoundName, at: THREE.Vector3 | null, again: boolean, rate = 1, veil?: Veil): Playing | null {
    const clip = SPOTS.get(name);
    const buffer = this.made.get(clip?.file ?? name);
    if (!buffer) return null;
    const ctx = this.ctx!;
    const source = ctx.createBufferSource();
    const gain = ctx.createGain();
    const loud = LOUD[name] / (clip?.level ?? 1);
    let end: AudioNode = gain;
    let p: PannerNode | null = null;
    let screen: Playing['veil'];
    source.buffer = buffer;
    source.loop = again;
    source.playbackRate.value = rate;
    gain.gain.value = loud;
    source.connect(gain);
    if (veil || name in OUT) {
      const { loud: l, clear } = veil ?? this.veiled(name, at!);
      const g = ctx.createGain();
      const f = ctx.createBiquadFilter();
      f.type = 'lowpass';
      f.Q.value = 0.5;
      f.frequency.value = Math.min(tone(clear), ctx.sampleRate / 2.1);
      g.gain.value = l;
      end = end.connect(f).connect(g);
      screen = { gain: g, tone: f };
    }
    if (at) {
      p = ctx.createPanner();
      p.panningModel = 'equalpower';
      p.distanceModel = 'inverse';
      [p.refDistance, p.rolloffFactor] = FAR[name] ?? [0.9, 1.5];
      p.positionX.value = at.x;
      p.positionY.value = at.y;
      p.positionZ.value = at.z;
      end = end.connect(p);
    }
    end.connect(this.out);
    return { name, source, gain, at: p, loud, veil: screen };
  }
  private veiled(name: SoundName, at: THREE.Vector3): Veil {
    const v = this.veil(at);
    const k = OUT[name] ?? 0;
    return { loud: v.loud ** (1 - k), clear: v.clear };
  }
  private begins(p: Playing, again: boolean) {
    const c = SPOTS.get(p.name);
    if (!c) {
      p.source.start(0, again ? Math.random() * 2 : 0);
      return;
    }
    let k = Math.floor(Math.random() * c.spots.length);
    if (c.spots.length > 1 && k === this.last.get(p.name)) k = (k + 1) % c.spots.length;
    this.last.set(p.name, k);
    const [from, long] = c.spots[k]; // never the same take twice in a row
    if (again) {
      p.source.loopStart = from;
      p.source.loopEnd = from + long;
      p.source.start(0, from + Math.random() * long);
    } else p.source.start(0, from, long);
  }
  /** Plays a sound once. veil: how much of it gets here, for what is not in the same room. */
  play(name: SoundName, at: THREE.Vector3, rate = 1, loud = 1, veil?: Veil) {
    this.asked.set(name, performance.now());
    if (!this.begun) return;
    this.wake();
    const { ctx } = this;
    if (!ctx) return;
    if (!this.has(name)) {
      const spot = at.clone();
      const t = performance.now();
      const key = `${name} once`;
      const late = () => {
        if (performance.now() - t > 400) return;
        if (this.has(name)) this.play(name, spot, rate, loud, veil);
        else this.waits.set(key, late);
      };
      this.waits.set(key, late);
      return;
    }
    if (this.once.size >= VOICES || (ctx.state !== 'running' && this.once.size > 2)) return; // what starts before sound is allowed would all come at once
    const p = this.start(name, at, false, rate, veil);
    if (!p) return;
    p.gain.gain.value *= loud;
    this.once.add(p);
    p.source.onended = () => {
      this.once.delete(p);
      for (const n of [p.source, p.gain, p.veil?.tone, p.veil?.gain, p.at]) n?.disconnect();
    };
    this.begins(p, false);
    this.told?.(name, at, p.gain.gain.value, veil ?? OPEN);
  }
  /** Starts or stops a sound that goes on. at: null for what is all around. */
  hold(id: string, name: SoundName, at: THREE.Vector3 | null, on: boolean, veil?: Veil) {
    if (!on) this.waits.delete(id);
    const now = this.loops.get(id);
    if (on === !!now) return;
    if (now) {
      const t = this.ctx!.currentTime;
      now.gain.gain.setTargetAtTime(0, t, 0.12);
      now.source.stop(t + 0.8);
      this.loops.delete(id);
      return;
    }
    if (this.begun) this.wake();
    if (!this.has(name)) {
      const spot = at && at.clone();
      this.waits.set(id, () => this.hold(id, name, spot, true, veil));
      return;
    }
    const p = this.start(name, at, true, 1, veil);
    if (!p) return;
    p.gain.gain.value = 0;
    p.gain.gain.setTargetAtTime(p.loud, this.ctx!.currentTime, 0.15);
    this.begins(p, true);
    this.loops.set(id, p);
    this.told?.(name, at, p.loud, veil ?? OPEN);
  }
  /** Changes a sound that is going on: where it is, how fast it runs, and how loud it is. */
  tune(id: string, at: THREE.Vector3 | null, rate = 1, loud = 1, soon = 0.1) {
    const now = this.loops.get(id);
    if (!now) return;
    const t = this.ctx!.currentTime;
    if (now.at && at) {
      now.at.positionX.value = at.x;
      now.at.positionY.value = at.y;
      now.at.positionZ.value = at.z;
    }
    now.source.playbackRate.setTargetAtTime(rate, t, 0.08);
    now.gain.gain.setTargetAtTime(now.loud * loud, t, soon);
  }
  /** Doors opened or closed, or the visitor went to another room. Without an id: everything outdoors that has a place. */
  cover(id?: string, veil?: Veil) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    const set = (p: Playing, v: Veil) => {
      p.veil!.gain.gain.setTargetAtTime(v.loud, t, 0.12);
      p.veil!.tone.frequency.setTargetAtTime(Math.min(tone(v.clear), this.ctx!.sampleRate / 2.1), t, 0.12);
    };
    if (id) {
      const p = this.loops.get(id);
      if (p?.veil && veil) set(p, veil);
      return;
    }
    for (const p of this.loops.values())
      if (p.veil && p.at && p.name in OUT)
        set(p, this.veiled(p.name, at.set(p.at.positionX.value, p.at.positionY.value, p.at.positionZ.value)));
  }
  /** Ears follow the eyes. */
  hear(camera: THREE.Camera) {
    if (!this.ctx) return;
    const l = this.ctx.listener;
    const p = camera.position;
    camera.getWorldDirection(this.way);
    if (l.positionX) {
      l.positionX.value = p.x;
      l.positionY.value = p.y;
      l.positionZ.value = p.z;
      l.forwardX.value = this.way.x;
      l.forwardY.value = this.way.y;
      l.forwardZ.value = this.way.z;
      l.upX.value = 0;
      l.upY.value = 1;
      l.upZ.value = 0;
    } else {
      (l as any).setPosition(p.x, p.y, p.z);
      (l as any).setOrientation(this.way.x, this.way.y, this.way.z, 0, 1, 0);
    } // Firefox
  }
}
const at = new THREE.Vector3();
