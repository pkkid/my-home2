// How the others sound: a little like a cartoon, from where they stand, and duller, quieter, and with more echo the further away they are.
import * as THREE from 'three/webgpu';
import { carries } from './carries';
import type { World } from './world';

const TALKS = 0.012;
const LINGERS = 0.35; // from which level on somebody counts as talking, and for how many seconds after that
/** How loud a voice is now. */
export class Meter {
  private a: AnalyserNode;
  private n = new Float32Array(512);
  private left = 0;
  level = 0;
  constructor(ctx: AudioContext, from: AudioNode) {
    this.a = ctx.createAnalyser();
    this.a.fftSize = 512;
    from.connect(this.a);
  }
  tick(dt: number) {
    this.a.getFloatTimeDomainData(this.n);
    let s = 0;
    for (const v of this.n) s += v * v;
    this.level = Math.sqrt(s / this.n.length);
    this.left = this.level > TALKS ? LINGERS : this.left - dt;
    return this.talks;
  }
  get talks() {
    return this.left > 0;
  }
}

/** A room in which nothing else sounds. One for all voices. */
function hall(ctx: AudioContext) {
  const long = 1.1;
  const n = Math.floor(ctx.sampleRate * long);
  const b = ctx.createBuffer(2, n, ctx.sampleRate);
  const c = ctx.createConvolver();
  for (let k = 0; k < 2; k++) {
    const d = b.getChannelData(k);
    let low = 0;
    for (let i = 0; i < n; i++) {
      const t = i / ctx.sampleRate;
      low += (Math.random() * 2 - 1 - low) * 0.45;
      d[i] = low * Math.exp(-t * 6.5) * Math.min(1, t * 90);
    }
  }
  c.buffer = b;
  return c;
}
/** Bends loud moments a little, which makes a voice warmer and more like a radio play. */
const bend = Float32Array.from({ length: 1025 }, (_, i) => Math.tanh((i / 512 - 1) * 1.9) / Math.tanh(1.9));

class Speaker {
  readonly meter: Meter;
  loud = 0;
  private el = new Audio();
  private nodes: AudioNode[] = [];
  private sway: OscillatorNode;
  private tone: BiquadFilterNode;
  private gain: GainNode;
  private echo: GainNode;
  private at: PannerNode;
  constructor(
    private ctx: AudioContext,
    track: MediaStreamTrack,
    out: AudioNode,
    room: AudioNode,
  ) {
    const stream = new MediaStream([track]);
    this.el.muted = true;
    this.el.srcObject = stream;
    void this.el.play().catch(() => {}); // Chrome gives Web Audio nothing from a connection unless something plays it, too
    const from = ctx.createMediaStreamSource(stream);
    const low = ctx.createBiquadFilter();
    const nose = ctx.createBiquadFilter();
    const warm = ctx.createWaveShaper();
    const twin = ctx.createDelay(0.05);
    const much = ctx.createGain();
    const deep = ctx.createGain();
    const sum = ctx.createGain();
    this.sway = ctx.createOscillator();
    this.tone = ctx.createBiquadFilter();
    this.gain = ctx.createGain();
    this.echo = ctx.createGain();
    this.at = ctx.createPanner();
    this.meter = new Meter(ctx, from);
    low.type = 'highpass';
    low.frequency.value = 140;
    nose.type = 'peaking';
    nose.frequency.value = 1500;
    nose.Q.value = 0.8;
    nose.gain.value = 5;
    warm.curve = bend;
    twin.delayTime.value = 0.016;
    much.gain.value = 0.3;
    deep.gain.value = 0.0022;
    this.sway.frequency.value = 1.7;
    this.tone.type = 'lowpass';
    this.tone.Q.value = 0.5;
    this.gain.gain.value = this.echo.gain.value = 0;
    this.at.panningModel = 'equalpower';
    this.at.rolloffFactor = 0;
    from.connect(low).connect(nose).connect(warm).connect(sum);
    warm.connect(twin).connect(much).connect(sum);
    this.sway.connect(deep).connect(twin.delayTime);
    this.sway.start();
    sum.connect(this.tone);
    this.tone.connect(this.gain).connect(this.at).connect(out);
    this.tone.connect(this.echo).connect(room);
    this.nodes = [from, low, nose, warm, twin, much, deep, sum, this.sway, this.tone, this.gain, this.echo, this.at];
  }
  set(p: THREE.Vector3, loud: number, clear: number, echo: number) {
    const t = this.ctx.currentTime;
    const to = (a: AudioParam, v: number) => a.setTargetAtTime(v, t, 0.07);
    this.loud = loud;
    to(this.gain.gain, loud * 0.9);
    to(this.echo.gain, echo);
    to(this.tone.frequency, Math.min(350 * 57 ** clear, this.ctx.sampleRate / 2.1));
    to(this.at.positionX, p.x);
    to(this.at.positionY, p.y);
    to(this.at.positionZ, p.z);
  }
  end() {
    this.sway.stop();
    for (const n of this.nodes) n.disconnect();
    this.el.srcObject = null;
  }
}

export class Voices {
  private tracks = new Map<string, MediaStreamTrack>();
  private all = new Map<string, Speaker>();
  private room: ConvolverNode | null = null;
  private p = new THREE.Vector3();
  constructor(private world: World) {}
  /** A voice arrived, or ended. */
  hear(page: string, track: MediaStreamTrack | null) {
    this.all.get(page)?.end();
    this.all.delete(page);
    if (track) this.tracks.set(page, track);
    else this.tracks.delete(page);
  }
  /** where: the head of whoever has this page, or null if nobody should hear them. */
  tick(dt: number, ear: THREE.Vector3, where: (page: string) => { x: number; y: number; z: number } | null) {
    const { sounds } = this.world;
    if (!this.tracks.size || !sounds.awake) return;
    for (const [page, track] of this.tracks) {
      let s = this.all.get(page);
      if (!s) {
        const { ctx, out } = sounds.music!;
        if (!this.room) {
          this.room = hall(ctx);
          this.room.connect(out);
        }
        this.all.set(page, (s = new Speaker(ctx, track, out, this.room)));
      }
      s.meter.tick(dt);
      const at = where(page);
      if (!at) {
        s.set(this.p, 0, 0, 0);
        continue;
      }
      this.p.set(at.x, at.y, at.z);
      const c = carries(this.p.distanceTo(ear), sounds.veil(this.p), this.world.plan.zoneAt(this.p) || 'outside');
      s.set(this.p, c.loud, c.clear, c.echo);
    }
  }
  /** Whether this visitor can hear them talk right now. */
  talks(page: string) {
    const s = this.all.get(page);
    return !!s && s.meter.talks && s.loud > 0.02;
  }
  /** For tests. */
  get told() {
    return [...this.all].map(([page, s]) => ({ page, loud: s.loud, level: s.meter.level }));
  }
}
